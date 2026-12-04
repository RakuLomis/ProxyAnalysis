"""Stage A Hybrid-PG-SupCon pretraining, Stage B Proto-CoFT, and sealed evaluation for V2Plus."""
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
from torch.nn import functional as F

from eval.proxytracer_ptt_full.contract import EXPERT_FIELDS, FIELDS
from eval.proxytracer_ptt_full.losses import contrastive_loss, weighted_ce
from eval.proxytracer_ptt_full.ssl_views import make_ssl_masks
from eval.proxytracer_ptt_bn1.normalization import validate_fixed_statistics
from eval.proxytracer_ptt_bn1_p3.fit import assert_fixed_buffers, fixed_buffers
from eval.proxytracer_ptt_q5_fr_ablation.data import precompact_microbatches
from eval.proxytracer_ptt_q5_fr_ablation.trainer import (
    _pool_ptt_two_pass,
    _replay_ptt_backward,
    _slice_precompacted_subset,
    _targets_for_rows,
    _visit_packet_slices,
)
from eval.proxytracer_ptt_t1_transfer.trainer import (
    _l2sp_anchors_from_model,
    _t1_stage_b_schedule,
    _unique_trainable_backbone_params,
    extract_backbone_state,
)
from eval.proxytracer_stage1.splits import weights as class_weights

from .data import slice_v2plus_side
from .features_v2plus import (
    HEAD_CONSISTENT_CH,
    HEAD_SENSITIVE_CH,
    INV_DIST_INDICES,
    MACRO_CONSISTENT_CH,
    MACRO_SENSITIVE_CH,
    POOL_CONSISTENT_CH,
    POOL_SENSITIVE_CH,
    SENS_DIST_INDICES,
)
from .model import (
    HybridConsistencyTransport,
    build_v2plus_model,
)

STAGE_A_STEPS = 40


def _require(ok, message):
    if not bool(ok):
        raise ValueError('V2Plus trainer: ' + message)


def _codec_digest(codec, bn_stats):
    payload = json.dumps(dict(codec=codec, bn_stats=bn_stats), sort_keys=True, separators=(',', ':')).encode('utf-8')
    return sha256(payload).hexdigest()


class V2PlusModelPool:
    """Cache compiled V2PlusModel skeletons per (variant, num_classes, codec_digest) for fast reuse."""

    def __init__(self, tmp_root, device='cuda:0'):
        self.tmp_root = Path(tmp_root)
        self.tmp_root.mkdir(parents=True, exist_ok=True)
        self.device = torch.device(device)
        self._cache = {}

    def acquire(self, variant, num_classes, codec, bn_stats, *, init_asset=None, model_seed=20261112,
                head_seed=None, reuse_cached=False):
        key = (variant, int(num_classes), _codec_digest(codec, bn_stats) if variant == 'V2Plus' else 'no_ptt')
        if key not in self._cache or (init_asset is None and not reuse_cached):
            sub_dir = self.tmp_root / f'{variant}_{num_classes}_{key[2][:12]}'
            old_tqdm = os.environ.get('TQDM_DISABLE')
            os.environ['TQDM_DISABLE'] = '1'
            try:
                model = build_v2plus_model(
                    variant, num_classes, codec, bn_stats, sub_dir, seed=model_seed, device=str(self.device)
                )
            finally:
                if old_tqdm is None:
                    os.environ.pop('TQDM_DISABLE', None)
                else:
                    os.environ['TQDM_DISABLE'] = old_tqdm
            if key not in self._cache and variant == 'V2Plus':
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

        for p in model.parameters():
            p.requires_grad_(True)
        if model.use_ptt:
            model.ptt_backbone.aggregator.requires_grad_(False)

        if head_seed is not None:
            model.reset_head(int(head_seed))
        return model


def _augment_v2plus(v2p_dict, generator, *, apply_mask=True):
    """Asymmetric channel masking: heavy p=0.35 on sensitive packetization channels, p=0.10 on invariant channels."""
    if not apply_mask:
        return v2p_dict
    head_seq = v2p_dict['head_seq'].clone()
    head_mask = v2p_dict['head_mask']
    b, lh, _ = head_seq.shape
    drop_hc = torch.rand((b, lh, len(HEAD_CONSISTENT_CH)), device=head_seq.device, generator=generator) < 0.10
    head_seq[:, :, HEAD_CONSISTENT_CH] = head_seq[:, :, HEAD_CONSISTENT_CH].masked_fill(drop_hc, 0.0)
    drop_hs = torch.rand((b, lh, len(HEAD_SENSITIVE_CH)), device=head_seq.device, generator=generator) < 0.35
    head_seq[:, :, HEAD_SENSITIVE_CH] = head_seq[:, :, HEAD_SENSITIVE_CH].masked_fill(drop_hs, 0.0)
    head_seq = head_seq * head_mask.to(head_seq.dtype).unsqueeze(-1)

    pool_seq = v2p_dict['pool_seq'].clone()
    pool_mask = v2p_dict['pool_mask']
    _, lp, _ = pool_seq.shape
    drop_pc = torch.rand((b, lp, len(POOL_CONSISTENT_CH)), device=pool_seq.device, generator=generator) < 0.10
    pool_seq[:, :, POOL_CONSISTENT_CH] = pool_seq[:, :, POOL_CONSISTENT_CH].masked_fill(drop_pc, 0.0)
    drop_ps = torch.rand((b, lp, len(POOL_SENSITIVE_CH)), device=pool_seq.device, generator=generator) < 0.35
    pool_seq[:, :, POOL_SENSITIVE_CH] = pool_seq[:, :, POOL_SENSITIVE_CH].masked_fill(drop_ps, 0.0)
    pool_seq = pool_seq * pool_mask.to(pool_seq.dtype).unsqueeze(-1)

    macro_seq = v2p_dict['macro_seq'].clone()
    _, lm, _ = macro_seq.shape
    drop_mc = torch.rand((b, lm, len(MACRO_CONSISTENT_CH)), device=macro_seq.device, generator=generator) < 0.10
    macro_seq[:, :, MACRO_CONSISTENT_CH] = macro_seq[:, :, MACRO_CONSISTENT_CH].masked_fill(drop_mc, 0.0)
    drop_ms = torch.rand((b, lm, len(MACRO_SENSITIVE_CH)), device=macro_seq.device, generator=generator) < 0.35
    macro_seq[:, :, MACRO_SENSITIVE_CH] = macro_seq[:, :, MACRO_SENSITIVE_CH].masked_fill(drop_ms, 0.0)

    dist_vec = v2p_dict['dist_vec'].clone()
    drop_dc = torch.rand((b, len(INV_DIST_INDICES)), device=dist_vec.device, generator=generator) < 0.10
    dist_vec[:, INV_DIST_INDICES] = dist_vec[:, INV_DIST_INDICES].masked_fill(drop_dc, 0.0)
    drop_ds = torch.rand((b, len(SENS_DIST_INDICES)), device=dist_vec.device, generator=generator) < 0.35
    dist_vec[:, SENS_DIST_INDICES] = dist_vec[:, SENS_DIST_INDICES].masked_fill(drop_ds, 0.0)

    return dict(
        head_seq=head_seq,
        head_mask=head_mask,
        pool_seq=pool_seq,
        pool_mask=pool_mask,
        macro_seq=macro_seq,
        dist_vec=dist_vec,
    )


def _select_v2plus(v2p_dict, sel):
    return {k: v[sel] for k, v in v2p_dict.items()}


def supcon_loss(proj, labels, mass, *, temperature=0.2):
    """Multi-positive weighted supervised contrastive loss (excludes self; zero loss for singleton rows)."""
    n = proj.shape[0]
    _require(n > 1 and labels.shape == (n,) and mass.shape == (n,), 'valid supcon tensors')
    z = F.normalize(proj, dim=-1, eps=1e-8)
    sim = (z @ z.T) / float(temperature)
    eye = torch.eye(n, device=proj.device, dtype=torch.bool)
    pos_mask = (labels[:, None] == labels[None, :]) & (~eye)
    logits = sim.masked_fill(eye, -torch.inf)
    log_denom = torch.logsumexp(logits, dim=1, keepdim=True)
    log_prob = logits - log_denom
    pos_count = pos_mask.sum(dim=1)
    safe_prob = torch.where(pos_mask, log_prob, torch.zeros_like(log_prob))
    per_row = -safe_prob.sum(dim=1) / pos_count.clamp_min(1).to(proj.dtype)
    valid = pos_count > 0
    return (mass * torch.where(valid, per_row, torch.zeros_like(per_row))).sum()


def _rel_pen(delta, q_proj, mass):
    if delta is None:
        return 0.0
    return ((delta.pow(2).sum(-1) / (q_proj.detach().pow(2).sum(-1) + 1e-6)) * mass).sum()


def run_v2plus_stage_a(pool, bundle, variant, arm, *, seed=20261112, steps=STAGE_A_STEPS,
                       lr=6e-4, weight_decay=1e-4, clip_norm=5.0,
                       beta_g=0.35, beta_sup=0.25):
    """Stage A pretraining supporting M1 (Full-P, Full-PostSSL, Full-G) and M2/M3 (Hybrid-PG-SupCon, Post-PT-SupCon)."""
    valid_arms = ('Full-P', 'Full-PostSSL', 'Full-G', 'Hybrid-PG-SupCon', 'Post-PT-SupCon')
    _require(arm in valid_arms, f'invalid Stage A arm: {arm}')
    started = perf_counter()
    device = torch.device('cuda:0')
    train_rows = bundle['train_rows']

    model = pool.acquire(variant, 5, bundle['codec'], bundle['bn_stats'], model_seed=seed)
    model.head.requires_grad_(False)
    before_buffers = fixed_buffers(model.ptt_backbone) if model.use_ptt else None

    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(int(seed) + 200000)
        transport = HybridConsistencyTransport(model.fusion_dim).to(device)

    params = _unique_trainable_backbone_params(model) + list(transport.parameters())
    optimizer = torch.optim.AdamW(params, lr=lr, weight_decay=weight_decay)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=steps, eta_min=5e-5)

    y_dom, dom_mass, ssl_mass, url_codes = _targets_for_rows(train_rows, bundle['dom_classes'], 'domain', device)
    uses_donor = arm in ('Full-G', 'Hybrid-PG-SupCon')
    donor_tensor = torch.tensor(bundle['group_donor'], device=device, dtype=torch.long) if uses_donor else None

    post_precomp = precompact_microbatches(bundle['train_post']['ptt'], model.ptt_backbone, microbatch=bundle['microbatch']) if model.use_ptt else None
    pre_side = arm in ('Full-P', 'Full-G', 'Hybrid-PG-SupCon')
    pre_precomp = precompact_microbatches(bundle['train_pre']['ptt'], model.ptt_backbone, microbatch=bundle['microbatch']) if (model.use_ptt and pre_side) else None

    rng_aug = torch.Generator(device=device).manual_seed(int(seed) + 300000)
    losses = []

    if pre_side:
        sides_data = (bundle['train_pre'], bundle['train_post'])
        precomps = (pre_precomp, post_precomp)
    else:
        sides_data = (bundle['train_post'], bundle['train_post'])
        precomps = (post_precomp, post_precomp)

    for step in range(steps):
        model.train()
        model.head.eval()
        transport.train()
        optimizer.zero_grad(set_to_none=True)

        ssl_masks = []
        for v_idx in range(2):
            if model.use_ptt:
                sd = sides_data[v_idx]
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

        z_views, hfr_views, hd_views = [], [], []
        for v_idx, sd in enumerate(sides_data):
            v2p_in = _augment_v2plus(sd['v2plus'], rng_aug, apply_mask=True)
            zv, hfrv, hdv = model.fuse(h_ptts[v_idx], v2p_in)
            z_views.append(zv)
            hfr_views.append(hfrv)
            hd_views.append(hdv)

        loss = 0.0
        if arm == 'Full-PostSSL':
            qm, km, _, _ = transport.forward_main(z_views[0], z_views[1], mode='P', apply_residual=False)
            qf, kf, _, _ = transport.forward_fr(hfr_views[0], hfr_views[1], mode='P', apply_residual=False)
            qd, kd, _, _ = transport.forward_dist(hd_views[0], hd_views[1], mode='P', apply_residual=False)
            loss = (
                contrastive_loss(qm, km, url_codes, ssl_mass, temperature=0.2)
                + 0.35 * contrastive_loss(qf, kf, url_codes, ssl_mass, temperature=0.2)
                + 0.35 * contrastive_loss(qd, kd, url_codes, ssl_mass, temperature=0.2)
            )
        elif arm == 'Full-P':
            qm, km, qmp, dm = transport.forward_main(z_views[0], z_views[1], mode='P', apply_residual=True)
            qf, kf, qfp, df = transport.forward_fr(hfr_views[0], hfr_views[1], mode='P', apply_residual=True)
            qd, kd, qdp, dd = transport.forward_dist(hd_views[0], hd_views[1], mode='P', apply_residual=True)
            loss = (
                contrastive_loss(qm, km, url_codes, ssl_mass, temperature=0.2) + 0.05 * _rel_pen(dm, qmp, ssl_mass)
                + 0.35 * (contrastive_loss(qf, kf, url_codes, ssl_mass, temperature=0.2) + 0.05 * _rel_pen(df, qfp, ssl_mass))
                + 0.35 * (contrastive_loss(qd, kd, url_codes, ssl_mass, temperature=0.2) + 0.05 * _rel_pen(dd, qdp, ssl_mass))
            )
        elif arm == 'Full-G':
            qm, km, qmp, dm = transport.forward_main(z_views[0], z_views[1], mode='G', apply_residual=True)
            qf, kf, qfp, df = transport.forward_fr(hfr_views[0], hfr_views[1], mode='G', apply_residual=True)
            qd, kd, qdp, dd = transport.forward_dist(hd_views[0], hd_views[1], mode='G', apply_residual=True)
            loss = (
                contrastive_loss(qm, km, url_codes, ssl_mass, temperature=0.2, donor=donor_tensor) + 0.05 * _rel_pen(dm, qmp, ssl_mass)
                + 0.35 * (contrastive_loss(qf, kf, url_codes, ssl_mass, temperature=0.2, donor=donor_tensor) + 0.05 * _rel_pen(df, qfp, ssl_mass))
                + 0.35 * (contrastive_loss(qd, kd, url_codes, ssl_mass, temperature=0.2, donor=donor_tensor) + 0.05 * _rel_pen(dd, qdp, ssl_mass))
            )
        elif arm == 'Hybrid-PG-SupCon':
            # P term + beta_g * G term (shared pre/post PTT forwards!) + beta_sup * SupCon on A_post
            qmp_out, kmp, qmp_raw, dmp = transport.forward_main(z_views[0], z_views[1], mode='P', apply_residual=True)
            qfp_out, kfp, qfp_raw, dfp = transport.forward_fr(hfr_views[0], hfr_views[1], mode='P', apply_residual=True)
            qdp_out, kdp, qdp_raw, ddp = transport.forward_dist(hd_views[0], hd_views[1], mode='P', apply_residual=True)
            l_p = (
                contrastive_loss(qmp_out, kmp, url_codes, ssl_mass, temperature=0.2) + 0.05 * _rel_pen(dmp, qmp_raw, ssl_mass)
                + 0.35 * (contrastive_loss(qfp_out, kfp, url_codes, ssl_mass, temperature=0.2) + 0.05 * _rel_pen(dfp, qfp_raw, ssl_mass))
                + 0.35 * (contrastive_loss(qdp_out, kdp, url_codes, ssl_mass, temperature=0.2) + 0.05 * _rel_pen(ddp, qdp_raw, ssl_mass))
            )
            qmg_out, kmg, qmg_raw, dmg = transport.forward_main(z_views[0], z_views[1], mode='G', apply_residual=True)
            qfg_out, kfg, qfg_raw, dfg = transport.forward_fr(hfr_views[0], hfr_views[1], mode='G', apply_residual=True)
            qdg_out, kdg, qdg_raw, ddg = transport.forward_dist(hd_views[0], hd_views[1], mode='G', apply_residual=True)
            l_g = (
                contrastive_loss(qmg_out, kmg, url_codes, ssl_mass, temperature=0.2, donor=donor_tensor) + 0.05 * _rel_pen(dmg, qmg_raw, ssl_mass)
                + 0.35 * (contrastive_loss(qfg_out, kfg, url_codes, ssl_mass, temperature=0.2, donor=donor_tensor) + 0.05 * _rel_pen(dfg, qfg_raw, ssl_mass))
                + 0.35 * (contrastive_loss(qdg_out, kdg, url_codes, ssl_mass, temperature=0.2, donor=donor_tensor) + 0.05 * _rel_pen(ddg, qdg_raw, ssl_mass))
            )
            l_sup = supcon_loss(transport.sup_proj(z_views[1]), y_dom, dom_mass, temperature=0.2)
            loss = l_p + float(beta_g) * l_g + float(beta_sup) * l_sup
        elif arm == 'Post-PT-SupCon':
            qm, km, _, _ = transport.forward_main(z_views[0], z_views[1], mode='P', apply_residual=False)
            qf, kf, _, _ = transport.forward_fr(hfr_views[0], hfr_views[1], mode='P', apply_residual=False)
            qd, kd, _, _ = transport.forward_dist(hd_views[0], hd_views[1], mode='P', apply_residual=False)
            l_pt = (
                contrastive_loss(qm, km, url_codes, ssl_mass, temperature=0.2)
                + 0.35 * contrastive_loss(qf, kf, url_codes, ssl_mass, temperature=0.2)
                + 0.35 * contrastive_loss(qd, kd, url_codes, ssl_mass, temperature=0.2)
            )
            l_sup = supcon_loss(transport.sup_proj(z_views[1]), y_dom, dom_mass, temperature=0.2)
            loss = (1.0 + float(beta_g)) * l_pt + float(beta_sup) * l_sup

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


@torch.no_grad()
def _compute_frozen_z(model, post_data_dict, microbatch=4096):
    model.eval()
    if model.use_ptt:
        pc = precompact_microbatches(post_data_dict['ptt'], model.ptt_backbone, microbatch=microbatch)
        t_all, t_up, t_down = _pool_ptt_two_pass(model, pc, None, record_replay=False)
        h_ptt = model.dir_adapter.combine_pooled(t_all, t_up, t_down)
    else:
        h_ptt = None
    z, _, _ = model.fuse(h_ptt, post_data_dict['v2plus'])
    return z.detach()


def run_v2plus_target_ft(pool, train_rows, post_data_dict, codec, bn_stats, classes, label_key, *,
                         variant, init_asset=None, use_proto_init=True, seed=20261112, head_seed=None,
                         warmup_epochs=15, joint_epochs=35, lr_warmup=3e-4, wd_warmup=1e-3,
                         lr_backbone=5e-5, lr_head=1.5e-4, wd_joint=1e-3, l2sp_alpha=0.0,
                         microbatch=4096):
    """Standard Stage B target-only FT (used for M1, M2, K=0, K=90 single-proto, and B-SUP scratch)."""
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
    l2sp_anchors = _l2sp_anchors_from_model(model) if (init_asset is not None and l2sp_alpha > 0.0) else None

    losses = []
    if init_asset is not None:
        z_frozen_all = _compute_frozen_z(model, post_data_dict, microbatch=microbatch)
        if use_proto_init:
            model.head.init_from_prototypes(z_frozen_all, y_all, ce_mass_all, scale_init=8.0)
        for p in model.backbone_parameters():
            p.requires_grad_(False)
        for p in model.head.parameters():
            p.requires_grad_(True)
        opt_warmup = torch.optim.AdamW(model.head.parameters(), lr=lr_warmup, weight_decay=wd_warmup)
        opt_joint = None
    else:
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
            _require(torch.isfinite(loss), f'non-finite Stage B warmup loss at ep {ep}')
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

        z, _, _ = model.fuse(h_ptt, _select_v2plus(post_data_dict['v2plus'], sel))
        logits = model.classify(z)
        loss = weighted_ce(logits, y, mass)
        if l2sp_anchors:
            loss = loss + 0.5 * float(l2sp_alpha) * sum((p - p0).pow(2).sum() for p, p0 in l2sp_anchors)
        _require(torch.isfinite(loss), f'non-finite Stage B joint loss at ep {ep}')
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


def _source_balanced_batches(source_rows, classes, label_key, *, seed=0):
    """Build exact 30-visit URL-complete source sub-batches (rep 3 and rep 4) covering all 30 URLs with exact 1/C class mass."""
    rng = random.Random(int(seed))
    out = []
    reps = sorted({r['repetition'] for r in source_rows})
    for rep in reps:
        idx = [i for i, r in enumerate(source_rows) if r['repetition'] == rep]
        if idx:
            rng.shuffle(idx)
            out.append(idx)
    return out


def precompute_coft_source_batches(source_rows, source_post, ptt_backbone=None, *, microbatch=4096, device='cuda:0'):
    """Pre-slice & pre-compact rep3/rep4 source sub-batches once per source protocol (depends only on codec)."""
    dev = torch.device(device)
    idx_lists = _source_balanced_batches(source_rows, None, 'domain', seed=int(20261112) + 777)
    out = []
    for idx in idx_lists:
        sel = torch.tensor(idx, device=dev, dtype=torch.long)
        if ptt_backbone is not None:
            sd = slice_v2plus_side(source_post, idx, device=dev)
            spc = precompact_microbatches(sd['ptt'], ptt_backbone, microbatch=microbatch)
            out.append((idx, sel, sd, spc))
        else:
            out.append((idx, sel, None, None))
    return out


def run_v2plus_proto_coft(pool, source_rows, source_post, target_rows, target_post,
                          codec, bn_stats, classes, label_key, *, variant, init_asset,
                          alpha_target=0.5, seed=20261112, warmup_steps=20, joint_steps=8,
                          lr_warmup=1e-3, wd_warmup=1e-2, lr_backbone=3.5e-5, lr_head=1.5e-4,
                          wd_joint=1e-3, l2sp_alpha=0.05, microbatch=4096, cached_src_batches=None):
    """Improvement 3 (M3): Prototype Head Init + Deployment-Balanced Source-Target Co-FT with L2-SP."""
    started = perf_counter()
    device = torch.device('cuda:0')
    head_seed = seed + (1000 if label_key == 'domain' else 2000)

    model = pool.acquire(
        variant, len(classes), codec, bn_stats,
        init_asset=init_asset, model_seed=seed, head_seed=head_seed,
    )
    before_buffers = fixed_buffers(model.ptt_backbone) if model.use_ptt else None

    ys_raw, ms_raw = class_weights(source_rows, classes, label_key)
    yt_raw, mt_raw = class_weights(target_rows, classes, label_key)
    y_src = torch.tensor(ys_raw, device=device, dtype=torch.long)
    m_src = torch.tensor(ms_raw, device=device, dtype=torch.float32)
    y_tgt = torch.tensor(yt_raw, device=device, dtype=torch.long)
    m_tgt = torch.tensor(mt_raw, device=device, dtype=torch.float32)

    z_src_frozen = _compute_frozen_z(model, source_post, microbatch=microbatch)
    z_tgt_frozen = _compute_frozen_z(model, target_post, microbatch=microbatch)

    # Deployment-weighted prototype head initialization
    z_comb = torch.cat([z_src_frozen, z_tgt_frozen], dim=0)
    y_comb = torch.cat([y_src, y_tgt], dim=0)
    m_comb = torch.cat([(1.0 - alpha_target) * m_src, alpha_target * m_tgt], dim=0)
    model.head.init_from_prototypes(z_comb, y_comb, m_comb, scale_init=8.0)

    l2sp_anchors = _l2sp_anchors_from_model(model)

    # Phase 1: Frozen-backbone Co-Warmup
    for p in model.backbone_parameters():
        p.requires_grad_(False)
    for p in model.head.parameters():
        p.requires_grad_(True)
    opt_w = torch.optim.AdamW(model.head.parameters(), lr=lr_warmup, weight_decay=wd_warmup)
    losses = []
    for st in range(warmup_steps):
        model.eval()
        model.head.train()
        opt_w.zero_grad(set_to_none=True)
        loss_s = weighted_ce(model.classify(z_src_frozen), y_src, m_src)
        loss_t = weighted_ce(model.classify(z_tgt_frozen), y_tgt, m_tgt)
        loss = (1.0 - alpha_target) * loss_s + alpha_target * loss_t
        _require(torch.isfinite(loss), f'non-finite CoFT warmup loss at step {st}')
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.head.parameters(), 5.0, error_if_nonfinite=True)
        opt_w.step()
        losses.append(float(loss.detach().item()))

    # Phase 2: Joint L2-SP Co-FT pairing balanced source sub-batches with full target batch
    for p in model.backbone_parameters():
        p.requires_grad_(True)
    if model.use_ptt:
        model.ptt_backbone.aggregator.requires_grad_(False)
    opt_j = torch.optim.AdamW([
        {'params': _unique_trainable_backbone_params(model), 'lr': lr_backbone},
        {'params': list(model.head.parameters()), 'lr': lr_head},
    ], weight_decay=wd_joint)

    if cached_src_batches is not None:
        src_prepared = cached_src_batches
    else:
        src_prepared = precompute_coft_source_batches(
            source_rows, source_post, model.ptt_backbone if model.use_ptt else None,
            microbatch=microbatch, device=device,
        )
    t_sub = target_post
    t_pc = precompact_microbatches(t_sub['ptt'], model.ptt_backbone, microbatch=microbatch) if model.use_ptt else None

    for st in range(joint_steps):
        model.train()
        opt_j.zero_grad(set_to_none=True)
        _, sb_sel, s_d, s_pc = src_prepared[st % len(src_prepared)]
        ys_b = y_src[sb_sel]
        ms_b = m_src[sb_sel] * (1.0 / float(m_src[sb_sel].sum().item()))

        if model.use_ptt:
            rec_s, rec_t = [], []
            with torch.no_grad():
                ts_all, ts_up, ts_dn = _pool_ptt_two_pass(model, s_pc, None, record_replay=True, records=rec_s, view_idx=0)
                tt_all, tt_up, tt_dn = _pool_ptt_two_pass(model, t_pc, None, record_replay=True, records=rec_t, view_idx=0)
            dts = tuple(t.detach().requires_grad_() for t in (ts_all, ts_up, ts_dn))
            dtt = tuple(t.detach().requires_grad_() for t in (tt_all, tt_up, tt_dn))
            hs_ptt = model.dir_adapter.combine_pooled(*dts)
            ht_ptt = model.dir_adapter.combine_pooled(*dtt)
            s_v2p = s_d['v2plus']
            t_v2p = t_sub['v2plus']
        else:
            hs_ptt, ht_ptt = None, None
            s_v2p = _select_v2plus(source_post['v2plus'], sb_sel)
            t_v2p = target_post['v2plus']

        zs, _, _ = model.fuse(hs_ptt, s_v2p)
        zt, _, _ = model.fuse(ht_ptt, t_v2p)
        loss_s = weighted_ce(model.classify(zs), ys_b, ms_b)
        loss_t = weighted_ce(model.classify(zt), y_tgt, m_tgt)
        l2_pen = sum((p - p0).pow(2).sum() for p, p0 in l2sp_anchors)
        loss = (1.0 - alpha_target) * loss_s + alpha_target * loss_t + 0.5 * float(l2sp_alpha) * l2_pen
        _require(torch.isfinite(loss), f'non-finite CoFT joint loss at step {st}')
        loss.backward()

        if model.use_ptt:
            gs = tuple(t.grad.detach().clone() for t in dts)
            gt = tuple(t.grad.detach().clone() for t in dtt)
            _replay_ptt_backward(model, s_pc, None, rec_s, *gs, 0)
            _replay_ptt_backward(model, t_pc, None, rec_t, *gt, 0)

        trainable = [p for grp in opt_j.param_groups for p in grp['params'] if p.grad is not None]
        torch.nn.utils.clip_grad_norm_(trainable, 5.0, error_if_nonfinite=True)
        opt_j.step()
        if model.use_ptt:
            assert_fixed_buffers(model.ptt_backbone, before_buffers, bn_stats)
        losses.append(float(loss.detach().item()))

    full_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    return dict(
        variant=variant,
        steps=warmup_steps + joint_steps,
        first_loss=losses[0],
        final_loss=losses[-1],
        seconds=perf_counter() - started,
        backbone_state=extract_backbone_state(model),
        full_state=full_state,
    )


@torch.no_grad()
def predict_v2plus_from_checkpoint(pool, checkpoint_state, codec, bn_stats, classes, rows, post_data_dict,
                                   *, variant, microbatch=4096):
    device = torch.device('cuda:0')
    model = pool.acquire(variant, len(classes), codec, bn_stats, reuse_cached=True)
    model.load_state_dict({k: v.to(device=device) for k, v in checkpoint_state.items()}, strict=True)
    if model.use_ptt:
        validate_fixed_statistics(model.ptt_backbone, bn_stats)
    model.eval()
    z = _compute_frozen_z(model, post_data_dict, microbatch=microbatch)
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
def extract_v2plus_frozen_embeddings(pool, backbone_state, codec, bn_stats, post_data_dict,
                                     *, variant, microbatch=4096):
    model = pool.acquire(variant, 5, codec, bn_stats, init_asset=dict(backbone_state=backbone_state))
    z = _compute_frozen_z(model, post_data_dict, microbatch=microbatch).to(torch.float64)
    z_norm = z / z.norm(dim=-1, keepdim=True).clamp_min(1e-12)
    return z_norm.cpu().numpy()
