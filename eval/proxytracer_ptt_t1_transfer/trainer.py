"""Stage A cross-protocol consistency pretraining, L2-SP Stage B adaptation, and frozen probes."""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import random
from time import perf_counter

import pandas  # noqa: F401 -- preserve certified native load order
import pyarrow  # noqa: F401
import numpy as np
import torch

from eval.proxytracer_ptt_full.contract import EXPERT_FIELDS, FIELDS
from eval.proxytracer_ptt_full.losses import contrastive_loss, weighted_ce
from eval.proxytracer_ptt_full.schedules import stage_b_schedule
from eval.proxytracer_ptt_full.ssl_views import make_ssl_masks
from eval.proxytracer_ptt_bn1.normalization import validate_fixed_statistics
from eval.proxytracer_ptt_bn1_p3.fit import assert_fixed_buffers, fixed_buffers
from eval.proxytracer_ptt_q5_fr_ablation.data import precompact_microbatches
from eval.proxytracer_ptt_q5_fr_ablation.model import (
    ConsistencyTransport,
    build_q5_model,
)
from eval.proxytracer_ptt_q5_fr_ablation.trainer import (
    LR_LAMBDAS,
    _augment_fr,
    _augment_stat,
    _pool_ptt_two_pass,
    _replay_ptt_backward,
    _select_fr,
    _slice_precompacted_subset,
    _targets_for_rows,
    _visit_packet_slices,
)
from eval.proxytracer_baseline import linear as b1_linear
from eval.proxytracer_stage1.splits import weights as class_weights

STAGE_A_STEPS = 50


def _require(ok, message):
    if not bool(ok):
        raise ValueError('T1 trainer: ' + message)


def _codec_digest(codec, bn_stats):
    payload = json.dumps(dict(codec=codec, bn_stats=bn_stats), sort_keys=True, separators=(',', ':')).encode('utf-8')
    return sha256(payload).hexdigest()


class TemplateModelPool:
    """Cache compiled Q5FusionModel skeletons per (variant, num_classes, codec_digest) for fast cloning."""

    def __init__(self, tmp_root, device='cuda:0'):
        self.tmp_root = Path(tmp_root)
        self.tmp_root.mkdir(parents=True, exist_ok=True)
        self.device = torch.device(device)
        self._cache = {}

    def acquire(self, variant, num_classes, codec, bn_stats, *, init_asset=None, model_seed=20261112,
                head_seed=None, reuse_cached=False):
        """Return an initialized Q5FusionModel on GPU without rebuilding PyG skeletons when cached."""
        key = (variant, int(num_classes), _codec_digest(codec, bn_stats) if variant != 'V0_fr' else 'no_ptt')
        if key not in self._cache or (init_asset is None and not reuse_cached):
            # For scratch models (init_asset is None), build directly so seed sets exact fresh initial weights
            sub_dir = self.tmp_root / f'{variant}_{num_classes}_{key[2][:12]}'
            old_tqdm = os.environ.get('TQDM_DISABLE')
            os.environ['TQDM_DISABLE'] = '1'
            try:
                model = build_q5_model(
                    variant, num_classes, codec, bn_stats, sub_dir, seed=model_seed, device=str(self.device)
                )
            finally:
                if old_tqdm is None:
                    os.environ.pop('TQDM_DISABLE', None)
                else:
                    os.environ['TQDM_DISABLE'] = old_tqdm
            if key not in self._cache and variant != 'V0_fr':
                self._cache[key] = model
        else:
            model = self._cache[key]

        if init_asset is not None:
            current = model.state_dict()
            for k, v in init_asset['backbone_state'].items():
                _require(k in current, f'missing backbone key {k}')
                current[k].copy_(v.to(device=self.device, dtype=current[k].dtype))
            model.load_state_dict(current, strict=True)
            if model.use_ptt:
                validate_fixed_statistics(model.ptt_backbone, bn_stats)

        # Always restore clean trainability state regardless of previous caller
        for p in model.parameters():
            p.requires_grad_(True)
        if model.use_ptt:
            model.ptt_backbone.aggregator.requires_grad_(False)

        if head_seed is not None:
            model.reset_head(int(head_seed))
        return model


def extract_backbone_state(model):
    """Clone all trainable + fixed backbone buffers excluding task head and unused upstream aggregator."""
    return {
        k: v.detach().cpu().clone()
        for k, v in model.state_dict().items()
        if not k.startswith(('head.', 'ptt_backbone.aggregator.'))
    }


def _unique_trainable_backbone_params(model):
    seen = set()
    params = []
    for p in model.backbone_parameters():
        if p.requires_grad and id(p) not in seen:
            seen.add(id(p))
            params.append(p)
    return params


def _l2sp_anchors_from_model(model):
    anchors = []
    for p in _unique_trainable_backbone_params(model):
        anchors.append((p, p.detach().clone()))
    return anchors


def _t1_stage_b_schedule(rows, seed, epochs, max_batch=30):
    """Generate deterministic epoch-complete Stage B batches for K in {5, 10, 30, 60} and S3 (n=96)."""
    n = len(rows)
    if n == 60 and len({r['content_id'] for r in rows}) == 30:
        return stage_b_schedule(rows, int(seed), epochs, expected_urls=30)

    rng = random.Random(int(seed))
    batches = []
    if n <= max_batch:
        for epoch in range(epochs):
            idx = list(range(n))
            rng.shuffle(idx)
            batches.append(dict(epoch=epoch, batch=0, indices=idx, mass_multiplier=1.0))
        return batches

    # URL-stratified scheduling when n > max_batch (e.g., S3 n=96 = 24 URLs x 4 reps):
    # each batch takes 1 visit per URL so equal-class mass_multiplier = float(n_batches) sums to 1.0.
    by_content = defaultdict(list)
    for i, r in enumerate(rows):
        by_content[r['content_id']].append(i)
    sorted_cids = sorted(by_content)
    counts = {len(by_content[c]) for c in sorted_cids}
    _require(len(counts) == 1, f'equal reps per URL required for stratified >30 batching, got {counts}')
    reps_per_url = next(iter(counts))
    for epoch in range(epochs):
        shuffled = {}
        for c_id in sorted_cids:
            vals = list(by_content[c_id])
            rng.shuffle(vals)
            shuffled[c_id] = vals
        for b_i in range(reps_per_url):
            idx = [shuffled[c_id][b_i] for c_id in sorted_cids]
            batches.append(dict(
                epoch=epoch,
                batch=b_i,
                indices=idx,
                mass_multiplier=float(reps_per_url),
            ))
    return batches


def run_source_stage_a(pool, bundle, variant, arm, *, seed=20261112, steps=STAGE_A_STEPS,
                       lr=5e-4, weight_decay=1e-4, clip_norm=5.0):
    """Run 2-view Stage A pretraining strictly on Source A (60 visits, two-pass PTT)."""
    _require(arm in ('Full-PostSSL', 'Full-G', 'Full-P'), f'invalid Stage A arm: {arm}')
    started = perf_counter()
    device = torch.device('cuda:0')
    train_rows = bundle['train_rows']

    model = pool.acquire(variant, 5, bundle['codec'], bundle['bn_stats'], model_seed=seed)
    model.head.requires_grad_(False)
    before_buffers = fixed_buffers(model.ptt_backbone) if model.use_ptt else None

    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(int(seed) + 200000)
        transport = ConsistencyTransport(model.fusion_dim, use_fr_aux=(model.use_fr and model.fusion_dim > 64)).to(device)

    backbone_params = _unique_trainable_backbone_params(model)
    params = backbone_params + list(transport.parameters())
    optimizer = torch.optim.AdamW(params, lr=lr, weight_decay=weight_decay)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=steps, eta_min=5e-5)

    _, _, ssl_mass, url_codes = _targets_for_rows(train_rows, bundle['dom_classes'], 'domain', device)
    donor_tensor = torch.tensor(bundle['group_donor'], device=device, dtype=torch.long) if arm == 'Full-G' else None

    post_precomp = precompact_microbatches(bundle['train_post']['ptt'], model.ptt_backbone, microbatch=bundle['microbatch']) if model.use_ptt else None
    pre_precomp = precompact_microbatches(bundle['train_pre']['ptt'], model.ptt_backbone, microbatch=bundle['microbatch']) if (model.use_ptt and arm in ('Full-P', 'Full-G')) else None

    rng_aug = torch.Generator(device=device).manual_seed(int(seed) + 300000)
    losses = []

    if arm == 'Full-PostSSL':
        sides_data = (bundle['train_post'], bundle['train_post'])
        precomps = (post_precomp, post_precomp)
        apply_res = False
    else:
        sides_data = (bundle['train_pre'], bundle['train_post'])
        precomps = (pre_precomp, post_precomp)
        apply_res = True

    for step in range(steps):
        model.train()
        model.head.eval()
        transport.train()
        optimizer.zero_grad(set_to_none=True)

        ssl_masks = []
        for v_idx, sd in enumerate(sides_data):
            if model.use_ptt:
                m = make_ssl_masks(sd['ptt']['observed'], FIELDS, EXPERT_FIELDS,
                                   seed=int(seed) + 300000, view_id=f'A-s{step}-v{v_idx}')
                ssl_masks.append({f: m['field_mask'][:, fi] for fi, f in enumerate(FIELDS)})
            else:
                ssl_masks.append(None)

        records = []
        if model.use_ptt:
            with torch.no_grad():
                pooled_triples = [
                    _pool_ptt_two_pass(model, pc, sm, record_replay=True, records=records, view_idx=v_idx)
                    for v_idx, (pc, sm) in enumerate(zip(precomps, ssl_masks))
                ]
            detached_triples = [tuple(t.detach().requires_grad_() for t in triple) for triple in pooled_triples]
            h_ptts = [model.dir_adapter.combine_pooled(*triple) for triple in detached_triples]
        else:
            detached_triples = None
            h_ptts = [None, None]

        z_views, hfr_views = [], []
        for v_idx, sd in enumerate(sides_data):
            fr_in = _augment_fr(sd['fr'], rng_aug, apply_mask=True) if model.use_fr else None
            st_in = _augment_stat(sd['robust_stat'], rng_aug, apply_mask=True) if model.use_stat else None
            zv, hfrv = model.fuse(h_ptts[v_idx], fr_in, st_in)
            z_views.append(zv)
            hfr_views.append(hfrv)

        q_m, k_m, q_proj, delta = transport.forward_main(z_views[0], z_views[1], apply_residual=apply_res)
        loss = contrastive_loss(q_m, k_m, url_codes, ssl_mass, temperature=0.2,
                                donor=donor_tensor if arm == 'Full-G' else None)
        if delta is not None:
            rel_pen = ((delta.pow(2).sum(-1) / (q_proj.detach().pow(2).sum(-1) + 1e-6)) * ssl_mass).sum()
            loss = loss + 0.05 * rel_pen
        if transport.use_fr_aux:
            q_f, k_f, q_f_proj, delta_f = transport.forward_fr(hfr_views[0], hfr_views[1], apply_residual=apply_res)
            l_fr = contrastive_loss(q_f, k_f, url_codes, ssl_mass, temperature=0.2,
                                    donor=donor_tensor if arm == 'Full-G' else None)
            if delta_f is not None:
                rel_pen_f = ((delta_f.pow(2).sum(-1) / (q_f_proj.detach().pow(2).sum(-1) + 1e-6)) * ssl_mass).sum()
                l_fr = l_fr + 0.05 * rel_pen_f
            loss = loss + 0.5 * l_fr

        _require(torch.isfinite(loss), f'non-finite Stage A loss at step {step}')
        loss.backward()

        if model.use_ptt:
            for v_idx in range(2):
                g_all, g_up, g_down = (t.grad.detach().clone() for t in detached_triples[v_idx])
                _replay_ptt_backward(model, precomps[v_idx], ssl_masks[v_idx], records, g_all, g_up, g_down, v_idx)

        torch.nn.utils.clip_grad_norm_(params, float(clip_norm), error_if_nonfinite=True)
        optimizer.step()
        scheduler.step()
        if model.use_ptt:
            assert_fixed_buffers(model.ptt_backbone, before_buffers, bundle['bn_stats'])
        losses.append(float(loss.detach().item()))

    return dict(
        variant=variant,
        source_protocol=bundle['protocol'],
        arm=arm,
        seed=seed,
        steps=steps,
        first_loss=losses[0],
        final_loss=losses[-1],
        seconds=perf_counter() - started,
        backbone_state=extract_backbone_state(model),
    )


def run_t1_stage_b(pool, train_rows, post_data_dict, codec, bn_stats, classes, label_key, *,
                   variant, init_asset=None, seed=20261112, head_seed=None,
                   warmup_epochs=15, joint_epochs=35, lr_warmup=3e-4, wd_warmup=1e-3,
                   lr_backbone=5e-5, lr_head=1.5e-4, wd_joint=1e-3, l2sp_alpha=0.0,
                   microbatch=4096):
    """Unified Stage B fine-tuning (or scratch supervised) for K=0 on A_post and K in {5,10,30} on B_post."""
    started = perf_counter()
    device = torch.device('cuda:0')
    head_seed = (seed + (1000 if label_key == 'domain' else 2000)) if head_seed is None else int(head_seed)

    model = pool.acquire(
        variant, len(classes), codec, bn_stats,
        init_asset=init_asset, model_seed=seed, head_seed=head_seed,
    )
    before_buffers = fixed_buffers(model.ptt_backbone) if model.use_ptt else None

    y_raw, ce_raw = class_weights(train_rows, classes, label_key)
    y_all = torch.tensor(y_raw, device=device, dtype=torch.long)
    ce_mass_all = torch.tensor(ce_raw, device=device, dtype=torch.float32)

    total_epochs = (warmup_epochs + joint_epochs) if init_asset is not None else joint_epochs
    schedule = _t1_stage_b_schedule(train_rows, int(seed) + 410000, total_epochs)
    bounds_cache = _visit_packet_slices(post_data_dict['ptt']) if model.use_ptt else None
    single_full_pc = precompact_microbatches(post_data_dict['ptt'], model.ptt_backbone, microbatch=microbatch) if (model.use_ptt and len(train_rows) <= 30) else None

    l2sp_anchors = _l2sp_anchors_from_model(model) if (init_asset is not None and l2sp_alpha > 0.0) else None
    losses = []

    if init_asset is not None:
        # Phase B1: Precompute frozen eval features once for fast head warmup
        model.eval()
        with torch.no_grad():
            if model.use_ptt:
                pc_all = single_full_pc if single_full_pc is not None else precompact_microbatches(post_data_dict['ptt'], model.ptt_backbone, microbatch=microbatch)
                t_all, t_up, t_down = _pool_ptt_two_pass(model, pc_all, None, record_replay=False)
                h_ptt_all = model.dir_adapter.combine_pooled(t_all, t_up, t_down)
                if single_full_pc is None:
                    del pc_all
            else:
                h_ptt_all = None
            fr_all = post_data_dict['fr'] if model.use_fr else None
            st_all = post_data_dict['robust_stat'] if model.use_stat else None
            z_frozen_all, _ = model.fuse(h_ptt_all, fr_all, st_all)
            z_frozen_all = z_frozen_all.detach()

        for p in model.backbone_parameters():
            p.requires_grad_(False)
        for p in model.head.parameters():
            p.requires_grad_(True)
        opt_warmup = torch.optim.AdamW(model.head.parameters(), lr=lr_warmup, weight_decay=wd_warmup)
        opt_joint = None
    else:
        for p in model.parameters():
            p.requires_grad_(True)
        if model.use_ptt:
            model.ptt_backbone.aggregator.requires_grad_(False)
        z_frozen_all = None
        opt_warmup = None
        opt_joint = torch.optim.AdamW(
            _unique_trainable_backbone_params(model) + list(model.head.parameters()),
            lr=lr_head, weight_decay=wd_joint,
        )

    for b in schedule:
        ep = b['epoch']
        is_warmup = (init_asset is not None) and (ep < warmup_epochs)
        if (init_asset is not None) and (ep == warmup_epochs) and (opt_joint is None):
            for p in model.backbone_parameters():
                p.requires_grad_(True)
            if model.use_ptt:
                model.ptt_backbone.aggregator.requires_grad_(False)
            opt_joint = torch.optim.AdamW([
                {'params': _unique_trainable_backbone_params(model), 'lr': lr_backbone},
                {'params': list(model.head.parameters()), 'lr': lr_head},
            ], weight_decay=wd_joint)

        optimizer = opt_warmup if is_warmup else opt_joint
        idx_list = b['indices']
        sel = torch.tensor(idx_list, device=device, dtype=torch.long)
        mass = ce_mass_all[sel] * float(b['mass_multiplier'])
        y = y_all[sel]

        if is_warmup:
            model.eval()
            model.head.train()
            optimizer.zero_grad(set_to_none=True)
            logits = model.classify(z_frozen_all[sel])
            loss = weighted_ce(logits, y, mass)
            _require(torch.isfinite(loss), f'non-finite Stage B warmup loss at epoch {ep}')
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.head.parameters(), 5.0, error_if_nonfinite=True)
            optimizer.step()
            losses.append(float(loss.detach().item()))
            continue

        model.train()
        optimizer.zero_grad(set_to_none=True)
        records = []
        if model.use_ptt:
            sub_pc = _slice_precompacted_subset(
                post_data_dict['ptt'], idx_list, bounds_cache, model.ptt_backbone, microbatch=microbatch
            )
            with torch.no_grad():
                t_all, t_up, t_down = _pool_ptt_two_pass(model, sub_pc, None, record_replay=True, records=records, view_idx=0)
            dt = tuple(t.detach().requires_grad_() for t in (t_all, t_up, t_down))
            h_ptt = model.dir_adapter.combine_pooled(*dt)
        else:
            h_ptt = None

        fr_in = _select_fr(post_data_dict['fr'], sel) if model.use_fr else None
        st_in = post_data_dict['robust_stat'][sel] if model.use_stat else None
        z, _ = model.fuse(h_ptt, fr_in, st_in)
        logits = model.classify(z)
        loss = weighted_ce(logits, y, mass)
        if l2sp_anchors:
            l2_pen = sum((p - p0).pow(2).sum() for p, p0 in l2sp_anchors)
            loss = loss + 0.5 * float(l2sp_alpha) * l2_pen

        _require(torch.isfinite(loss), f'non-finite Stage B loss at epoch {ep}')
        loss.backward()

        if model.use_ptt:
            g_all, g_up, g_down = (t.grad.detach().clone() for t in dt)
            _replay_ptt_backward(model, sub_pc, None, records, g_all, g_up, g_down, 0)

        trainable = [p for grp in optimizer.param_groups for p in grp['params'] if p.grad is not None]
        torch.nn.utils.clip_grad_norm_(trainable, 5.0, error_if_nonfinite=True)
        optimizer.step()
        if model.use_ptt:
            assert_fixed_buffers(model.ptt_backbone, before_buffers, bn_stats)
        losses.append(float(loss.detach().item()))

    full_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    return dict(
        variant=variant,
        epochs=total_epochs,
        first_loss=losses[0],
        final_loss=losses[-1],
        seconds=perf_counter() - started,
        backbone_state=extract_backbone_state(model),
        full_state=full_state,
    )


@torch.no_grad()
def predict_from_checkpoint(pool, checkpoint_state, codec, bn_stats, classes, rows, post_data_dict,
                            *, variant, microbatch=4096):
    """Evaluate a sealed Stage B checkpoint on strictly post-side rows."""
    device = torch.device('cuda:0')
    model = pool.acquire(variant, len(classes), codec, bn_stats, reuse_cached=True)
    model.load_state_dict({k: v.to(device=device) for k, v in checkpoint_state.items()}, strict=True)
    if model.use_ptt:
        validate_fixed_statistics(model.ptt_backbone, bn_stats)
    model.eval()
    if model.use_ptt:
        precomp = precompact_microbatches(post_data_dict['ptt'], model.ptt_backbone, microbatch=microbatch)
        t_all, t_up, t_down = _pool_ptt_two_pass(model, precomp, None, record_replay=False)
        h_ptt = model.dir_adapter.combine_pooled(t_all, t_up, t_down)
    else:
        h_ptt = None
    fr_in = post_data_dict['fr'] if model.use_fr else None
    st_in = post_data_dict['robust_stat'] if model.use_stat else None
    z, _ = model.fuse(h_ptt, fr_in, st_in)
    logits = model.classify(z)
    probs = logits.double().softmax(dim=-1)
    return [
        dict(
            session_id=r['session_id'],
            content_id=r['content_id'],
            repetition=r['repetition'],
            domain=r['domain'],
            url=r['url'],
            logits=lg,
            probabilities=pr,
        )
        for r, lg, pr in zip(rows, logits.double().cpu().tolist(), probs.cpu().tolist())
    ]


@torch.no_grad()
def extract_frozen_embeddings(pool, backbone_state, codec, bn_stats, post_data_dict,
                              *, variant, microbatch=4096):
    """Extract L2-normalized FP64 representations for exact Linear Probe (LP) evaluations."""
    device = torch.device('cuda:0')
    model = pool.acquire(variant, 5, codec, bn_stats, init_asset=dict(backbone_state=backbone_state))
    model.eval()
    if model.use_ptt:
        precomp = precompact_microbatches(post_data_dict['ptt'], model.ptt_backbone, microbatch=microbatch)
        t_all, t_up, t_down = _pool_ptt_two_pass(model, precomp, None, record_replay=False)
        h_ptt = model.dir_adapter.combine_pooled(t_all, t_up, t_down)
    else:
        h_ptt = None
    fr_in = post_data_dict['fr'] if model.use_fr else None
    st_in = post_data_dict['robust_stat'] if model.use_stat else None
    z, _ = model.fuse(h_ptt, fr_in, st_in)
    z64 = z.to(torch.float64)
    z_norm = z64 / z64.norm(dim=-1, keepdim=True).clamp_min(1e-12)
    return z_norm.cpu().numpy()


def fit_lr_weights_fp64(train_rows, train_x64, classes, label_key, lam):
    """Solve exact ridge multinomial LR in CPU FP64 via SciPy L-BFGS-B (40x faster than small-batch CUDA64 LBFGS)."""
    from scipy.optimize import minimize

    x = np.asarray(train_x64, dtype=np.float64)
    _require(x.ndim == 2 and len(x) == len(train_rows) and np.isfinite(x).all(), 'finite FP64 LR features')
    y_raw, ce_raw = class_weights(train_rows, classes, label_key)
    y_np = np.asarray(y_raw, dtype=np.int64)
    m_np = np.asarray(ce_raw, dtype=np.float64)
    n, d = x.shape
    k = len(classes)
    lam_f = float(lam)
    row_idx = np.arange(n)

    def _obj_grad(theta_flat):
        theta = theta_flat.reshape(k, d + 1)
        w = theta[:, :-1]
        b = theta[:, -1]
        logits = x @ w.T + b
        logits -= logits.max(axis=1, keepdims=True)
        exp_l = np.exp(logits)
        sum_exp = exp_l.sum(axis=1, keepdims=True)
        probs = exp_l / sum_exp
        log_p = logits - np.log(sum_exp)
        ce = -float(np.sum(m_np * log_p[row_idx, y_np]))
        reg = lam_f * float(np.sum(w * w))
        res = probs
        res[row_idx, y_np] -= 1.0
        res *= m_np[:, None]
        g_w = res.T @ x + 2.0 * lam_f * w
        g_b = res.sum(axis=0)
        return ce + reg, np.concatenate([g_w, g_b[:, None]], axis=1).ravel()

    res = minimize(
        _obj_grad,
        np.zeros(k * (d + 1), dtype=np.float64),
        jac=True,
        method='L-BFGS-B',
        options=dict(ftol=1e-15, gtol=1e-9, maxiter=3000, maxcor=30),
    )
    theta = res.x.reshape(k, d + 1)
    w_sol = theta[:, :-1].copy()
    b_sol = theta[:, -1].copy()
    max_grad = float(np.max(np.abs(res.jac)))
    _require(np.isfinite(w_sol).all() and np.isfinite(b_sol).all() and max_grad <= 1e-5,
             f'LR solver failed to converge: max_grad={max_grad}')
    return dict(
        weight=torch.from_numpy(w_sol),
        bias=torch.from_numpy(b_sol),
        lam=lam_f,
        objective=float(res.fun),
        max_gradient=max_grad,
    )


def fit_eval_lr_probe(train_rows, train_x64, eval_rows, eval_x64, classes, label_key, lam):
    """Fit exact FP64 multinomial LR probe on pre-normalized features using splits.weights."""
    sol = fit_lr_weights_fp64(train_rows, train_x64, classes, label_key, lam)
    z_ev = np.asarray(eval_x64, dtype=np.float64)
    logits = z_ev @ sol['weight'].numpy().T + sol['bias'].numpy()
    logits_shift = logits - logits.max(axis=1, keepdims=True)
    exp_l = np.exp(logits_shift)
    probs = exp_l / exp_l.sum(axis=1, keepdims=True)
    preds = [
        dict(
            session_id=r['session_id'],
            content_id=r['content_id'],
            repetition=r['repetition'],
            domain=r['domain'],
            url=r['url'],
            logits=lg,
            probabilities=pr,
        )
        for r, lg, pr in zip(eval_rows, logits.tolist(), probs.tolist())
    ]
    return preds, dict(objective=sol['objective'], max_gradient=sol['max_gradient'])


def select_lr_lambda_cv(train_rows, train_x64, classes, label_key, fold_assignments):
    """Select best lambda strictly inside training rows using provided fold IDs (no test access)."""
    from eval.proxytracer_ptt_q5_fr_ablation.scoring import score_predictions

    unique_folds = sorted(set(fold_assignments))
    if len(unique_folds) < 2:
        return 1e-1, {}

    by_lam = {}
    for lam in LR_LAMBDAS:
        oof = []
        for f in unique_folds:
            tr_idx = [i for i, fv in enumerate(fold_assignments) if fv != f]
            va_idx = [i for i, fv in enumerate(fold_assignments) if fv == f]
            preds, _ = fit_eval_lr_probe(
                [train_rows[i] for i in tr_idx], train_x64[tr_idx],
                [train_rows[i] for i in va_idx], train_x64[va_idx],
                classes, label_key, lam,
            )
            oof.extend(preds)
        sc = score_predictions(oof, classes, label_key)
        by_lam[str(lam)] = dict(macro_f1=sc['macro_f1'], ce=sc['ce'])
    best_lam = max(LR_LAMBDAS, key=lambda l: (by_lam[str(l)]['macro_f1'], -by_lam[str(l)]['ce'], l))
    return best_lam, by_lam
