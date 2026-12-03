"""Stage A consistency pretraining, Stage B two-speed fine-tuning, and LR baselines."""
from __future__ import annotations

from collections import Counter
from time import perf_counter

import pandas  # noqa: F401 -- preserve certified native load order
import pyarrow  # noqa: F401
import numpy as np
import torch

from eval.proxytracer_ptt_full.contract import EXPERT_FIELDS, FIELDS
from eval.proxytracer_ptt_full.losses import contrastive_loss, weighted_ce
from eval.proxytracer_ptt_full.schedules import stage_a_schedule, stage_b_schedule
from eval.proxytracer_ptt_full.ssl_views import make_ssl_masks
from eval.proxytracer_ptt_full.trainer import _restore_buffers, _restore_rng, _snapshot_buffers, _snapshot_rng
from eval.proxytracer_ptt_q4_f1_nr2.pooling import SegmentPlan
from eval.proxytracer_ptt_bn1.normalization import validate_fixed_statistics
from eval.proxytracer_ptt_bn1_p3.fit import assert_fixed_buffers, fixed_buffers
from eval.proxytracer_baseline import features as stat_features, linear as b1_linear
from eval.proxytracer_stage1.splits import weights as class_weights

from .data import precompact_microbatches
from .features_fr import CONSISTENT_FINE_CHANNELS, SENSITIVE_FINE_CHANNELS
from .model import (
    ConsistencyTransport,
    build_q5_model,
    encode_chunk_from_precompacted,
)

STAGE_A_STEPS = 50
STAGE_B_EPOCHS = 55
WARMUP_EPOCHS = 15
LR_LAMBDAS = (1e-4, 1e-3, 2.5e-3, 1e-2, 1e-1)


def _require(ok, message):
    if not bool(ok):
        raise ValueError('Q5 trainer: ' + message)


def _targets_for_rows(rows, classes, label_key, device):
    contents = sorted({r['content_id'] for r in rows})
    y, ce_mass = class_weights(rows, classes, label_key)
    _, ssl_mass = class_weights(rows, contents, 'url')
    codes = {cid: i for i, cid in enumerate(contents)}
    return (
        torch.tensor(y, device=device, dtype=torch.long),
        torch.tensor(ce_mass, device=device, dtype=torch.float32),
        torch.tensor(ssl_mass, device=device, dtype=torch.float32),
        torch.tensor([codes[r['content_id']] for r in rows], device=device, dtype=torch.long),
    )


def _augment_fr(fr_dict, generator, *, apply_mask=True):
    if not apply_mask:
        return fr_dict
    fine = fr_dict['fine_seq'].clone()
    mask = fr_dict['fine_mask']
    # Drop proxy-sensitive packetization channels (6, 7) aggressively (p=0.30)
    # and consistent byte/gap channels (1..5) lightly (p=0.10), keeping sign ch 0 intact.
    b, l, _ = fine.shape
    drop_cons = torch.rand((b, l, len(CONSISTENT_FINE_CHANNELS)), device=fine.device, generator=generator) < 0.10
    fine[:, :, CONSISTENT_FINE_CHANNELS] = fine[:, :, CONSISTENT_FINE_CHANNELS].masked_fill(drop_cons, 0.0)
    drop_sens = torch.rand((b, l, len(SENSITIVE_FINE_CHANNELS)), device=fine.device, generator=generator) < 0.30
    fine[:, :, SENSITIVE_FINE_CHANNELS] = fine[:, :, SENSITIVE_FINE_CHANNELS].masked_fill(drop_sens, 0.0)
    fine = fine * mask.to(fine.dtype).unsqueeze(-1)
    return dict(
        fine_seq=fine,
        fine_mask=mask,
        macro_seq=fr_dict['macro_seq'],
        global_fr=fr_dict['global_fr'],
    )


def _augment_stat(stat_tensor, generator, *, apply_mask=True):
    if not apply_mask:
        return stat_tensor
    keep = torch.rand(stat_tensor.shape, device=stat_tensor.device, generator=generator) >= 0.10
    return stat_tensor * keep.to(stat_tensor.dtype)


def _select_fr(fr_dict, idx):
    return {k: v[idx] for k, v in fr_dict.items()}


def _pool_ptt_two_pass(model, precompacted, ssl_mask, *, record_replay=False, records=None, view_idx=0):
    """Forward PTT chunks without retaining packet graphs (pass 1) or with replay state."""
    device = next(model.parameters()).device
    plan = precompacted['plan']
    pool_all = plan.accumulator()
    pool_up = plan.accumulator()
    pool_down = plan.accumulator()
    for c_idx, chunk in enumerate(precompacted['chunks']):
        s, e = chunk['start'], chunk['stop']
        if record_replay and records is not None:
            records.append(dict(
                view=view_idx,
                chunk_idx=c_idx,
                buffers=_snapshot_buffers(model.ptt_backbone),
                rng=_snapshot_rng(device),
            ))
        mask_chunk = None if ssl_mask is None else {k: v[s:e] for k, v in ssl_mask.items()}
        pkt = encode_chunk_from_precompacted(model.ptt_backbone, chunk, mask_chunk)
        pkt_dir = model.dir_adapter.forward_packet_direction(pkt, chunk['direction_idx'])
        pool_all.add(pkt_dir, chunk['w_all'], s, e)
        pool_up.add(pkt_dir, chunk['w_up'], s, e)
        pool_down.add(pkt_dir, chunk['w_down'], s, e)
    return pool_all.finish(), pool_up.finish(), pool_down.finish()


def _replay_ptt_backward(model, precompacted, ssl_mask, records, grad_all, grad_up, grad_down, view_idx):
    device = next(model.parameters()).device
    final_buffers = _snapshot_buffers(model.ptt_backbone)
    final_rng = _snapshot_rng(device)
    try:
        for rec in records:
            if rec['view'] != view_idx:
                continue
            chunk = precompacted['chunks'][rec['chunk_idx']]
            s, e = chunk['start'], chunk['stop']
            _restore_buffers(model.ptt_backbone, rec['buffers'])
            _restore_rng(rec['rng'], device)
            mask_chunk = None if ssl_mask is None else {k: v[s:e] for k, v in ssl_mask.items()}
            pkt = encode_chunk_from_precompacted(model.ptt_backbone, chunk, mask_chunk)
            pkt_dir = model.dir_adapter.forward_packet_direction(pkt, chunk['direction_idx'])
            vop = chunk['visit_of_packet']
            target_grad = (
                grad_all[vop] * chunk['w_all'][:, None]
                + grad_up[vop] * chunk['w_up'][:, None]
                + grad_down[vop] * chunk['w_down'][:, None]
            )
            torch.autograd.backward(pkt_dir, target_grad.to(pkt_dir.dtype))
    finally:
        _restore_buffers(model.ptt_backbone, final_buffers)
        _restore_rng(final_rng, device)


def _visit_packet_slices(encoded_ptt):
    """Precompute contiguous packet [lo, hi) and connection [c_lo, c_hi) bounds per visit."""
    vop = encoded_ptt['visit_of_packet'].cpu().numpy()
    cv = encoded_ptt['connection_to_visit'].cpu().numpy()
    n_visits = encoded_ptt['n_visits']
    pkt_bounds = []
    conn_bounds = []
    for v in range(n_visits):
        pm = np.flatnonzero(vop == v)
        cm = np.flatnonzero(cv == v)
        pkt_bounds.append((int(pm[0]), int(pm[-1]) + 1))
        conn_bounds.append((int(cm[0]), int(cm[-1]) + 1))
    return pkt_bounds, conn_bounds


def _slice_precompacted_subset(encoded_ptt, indices_list, bounds_cache, model_template, microbatch=4096):
    """Slice an encoded_ptt dictionary in exact indices_list order so SegmentPlan is contiguous."""
    device = encoded_ptt['presence'].device
    pkt_bounds, conn_bounds = bounds_cache
    ci = encoded_ptt['connection_index']
    d_idx = encoded_ptt['direction_idx']
    presence = encoded_ptt['presence']
    observed = encoded_ptt['observed']
    fvals = encoded_ptt['field_values']

    pkt_idx_parts, sub_ci_parts, sub_cv_list = [], [], []
    conn_offset = 0
    for new_v, old_v in enumerate(indices_list):
        p_lo, p_hi = pkt_bounds[old_v]
        c_lo, c_hi = conn_bounds[old_v]
        pkt_idx_parts.append(torch.arange(p_lo, p_hi, device=device, dtype=torch.long))
        sub_ci_parts.append((ci[p_lo:p_hi] - c_lo) + conn_offset)
        n_c = c_hi - c_lo
        sub_cv_list.extend([new_v] * n_c)
        conn_offset += n_c

    pkt_idx = torch.cat(pkt_idx_parts, dim=0)
    sub_ci = torch.cat(sub_ci_parts, dim=0)
    sub_cv = torch.tensor(sub_cv_list, dtype=torch.long, device=device)
    sub_d = d_idx[pkt_idx]
    n_sub = len(indices_list)
    from .data import _directional_visit_weights
    w_all, w_up, w_down = _directional_visit_weights(sub_ci, sub_cv, sub_d, n_sub)
    sub_enc = dict(
        field_values={k: v[pkt_idx] for k, v in fvals.items()},
        presence=presence[pkt_idx],
        observed=observed[pkt_idx],
        direction_idx=sub_d,
        connection_index=sub_ci,
        connection_to_visit=sub_cv,
        visit_of_packet=sub_cv[sub_ci],
        w_all=w_all,
        w_up=w_up,
        w_down=w_down,
        n_visits=n_sub,
    )
    return precompact_microbatches(sub_enc, model_template, microbatch=microbatch)


def run_stage_a(bundle, variant, arm, tmp_dir, *, seed=20261112, steps=STAGE_A_STEPS,
                lr=5e-4, weight_decay=1e-4, clip_norm=5.0):
    """Run 2-view Stage A pretraining (PT, G, or P) with cosine schedule. Shared across DOM5 & URL30."""
    _require(arm in ('Full-PostSSL', 'Full-G', 'Full-P'), f'invalid Stage A arm: {arm}')
    started = perf_counter()
    device = torch.device('cuda:0')
    train_rows = bundle['train_rows']

    model = build_q5_model(variant, 5, bundle['codec'], bundle['bn_stats'], tmp_dir, seed=seed, device=str(device))
    model.head.requires_grad_(False)
    before_buffers = fixed_buffers(model.ptt_backbone) if model.use_ptt else None

    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(int(seed) + 200000)
        transport = ConsistencyTransport(model.fusion_dim, use_fr_aux=(model.use_fr and model.fusion_dim > 64)).to(device)

    params = [p for p in model.backbone_parameters() if p.requires_grad] + list(transport.parameters())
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

    backbone_state = {
        k: v.detach().cpu().clone()
        for k, v in model.state_dict().items()
        if not k.startswith(('head.', 'ptt_backbone.aggregator.'))
    }
    return dict(
        variant=variant,
        arm=arm,
        seed=seed,
        steps=steps,
        first_loss=losses[0],
        final_loss=losses[-1],
        seconds=perf_counter() - started,
        backbone_state=backbone_state,
    )


def run_stage_b(bundle, variant, arm, task_key, tmp_dir, *, init_asset=None, seed=20261112,
                epochs=STAGE_B_EPOCHS, warmup_epochs=WARMUP_EPOCHS):
    """Run Stage B post-only supervised training / cached head-warmup + two-speed fine-tuning."""
    started = perf_counter()
    device = torch.device('cuda:0')
    train_rows = bundle['train_rows']
    classes = bundle['dom_classes'] if task_key == 'DOM' else bundle['url_classes']
    label_key = 'domain' if task_key == 'DOM' else 'url'

    model = build_q5_model(variant, len(classes), bundle['codec'], bundle['bn_stats'], tmp_dir, seed=seed, device=str(device))
    if init_asset is not None:
        current = model.state_dict()
        current.update(init_asset['backbone_state'])
        model.load_state_dict(current, strict=True)
        if model.use_ptt:
            validate_fixed_statistics(model.ptt_backbone, bundle['bn_stats'])
    model.reset_head(seed + (1000 if task_key == 'DOM' else 2000))
    before_buffers = fixed_buffers(model.ptt_backbone) if model.use_ptt else None

    y_all, ce_mass_all, _, _ = _targets_for_rows(train_rows, classes, label_key, device)
    schedule = stage_b_schedule(train_rows, int(seed) + 410000, epochs)
    bounds_cache = _visit_packet_slices(bundle['train_post']['ptt']) if model.use_ptt else None

    losses = []
    z_frozen_all = None
    if init_asset is not None:
        # Phase B1: Precompute frozen eval backbone representations ONCE for fast exact warmup
        model.eval()
        with torch.no_grad():
            if model.use_ptt:
                full_pc = precompact_microbatches(bundle['train_post']['ptt'], model.ptt_backbone, microbatch=bundle['microbatch'])
                t_all, t_up, t_down = _pool_ptt_two_pass(model, full_pc, None, record_replay=False)
                h_ptt_all = model.dir_adapter.combine_pooled(t_all, t_up, t_down)
                del full_pc
            else:
                h_ptt_all = None
            fr_all = bundle['train_post']['fr'] if model.use_fr else None
            st_all = bundle['train_post']['robust_stat'] if model.use_stat else None
            z_frozen_all, _ = model.fuse(h_ptt_all, fr_all, st_all)
            z_frozen_all = z_frozen_all.detach()

        for p in model.backbone_parameters():
            p.requires_grad_(False)
        for p in model.head.parameters():
            p.requires_grad_(True)
        opt_warmup = torch.optim.AdamW(model.head.parameters(), lr=3e-4, weight_decay=1e-3)
        opt_joint = None
    else:
        for p in model.parameters():
            p.requires_grad_(True)
        if model.use_ptt:
            model.ptt_backbone.aggregator.requires_grad_(False)
        opt_warmup = None
        opt_joint = torch.optim.AdamW(
            [p for p in model.parameters() if p.requires_grad],
            lr=1.5e-4, weight_decay=1e-3,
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
                {'params': [p for p in model.backbone_parameters() if p.requires_grad], 'lr': 0.5e-4},
                {'params': list(model.head.parameters()), 'lr': 1.5e-4},
            ], weight_decay=1e-3)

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
                bundle['train_post']['ptt'], idx_list, bounds_cache, model.ptt_backbone, microbatch=bundle['microbatch']
            )
            with torch.no_grad():
                t_all, t_up, t_down = _pool_ptt_two_pass(model, sub_pc, None, record_replay=True, records=records, view_idx=0)
            dt = tuple(t.detach().requires_grad_() for t in (t_all, t_up, t_down))
            h_ptt = model.dir_adapter.combine_pooled(*dt)
        else:
            h_ptt = None

        fr_in = _select_fr(bundle['train_post']['fr'], sel) if model.use_fr else None
        st_in = bundle['train_post']['robust_stat'][sel] if model.use_stat else None
        z, _ = model.fuse(h_ptt, fr_in, st_in)
        logits = model.classify(z)
        loss = weighted_ce(logits, y, mass)
        _require(torch.isfinite(loss), f'non-finite Stage B loss at epoch {ep}')
        loss.backward()

        if model.use_ptt:
            g_all, g_up, g_down = (t.grad.detach().clone() for t in dt)
            _replay_ptt_backward(model, sub_pc, None, records, g_all, g_up, g_down, 0)

        trainable = [p for grp in optimizer.param_groups for p in grp['params'] if p.grad is not None]
        torch.nn.utils.clip_grad_norm_(trainable, 5.0, error_if_nonfinite=True)
        optimizer.step()
        if model.use_ptt:
            assert_fixed_buffers(model.ptt_backbone, before_buffers, bundle['bn_stats'])
        losses.append(float(loss.detach().item()))

    return model, dict(
        variant=variant,
        arm=arm,
        task=task_key,
        epochs=epochs,
        updates=len(schedule),
        first_loss=losses[0],
        final_loss=losses[-1],
        seconds=perf_counter() - started,
    )


@torch.no_grad()
def predict_post_model(model, bundle, split_name):
    """Evaluate strictly on post split ('train' or 'eval'). Never accesses pre."""
    _require(split_name in ('train', 'eval'), 'invalid eval split')
    side_data = bundle['train_post'] if split_name == 'train' else bundle['eval_post']
    rows = bundle['train_rows'] if split_name == 'train' else bundle['eval_rows']
    model.eval()
    if model.use_ptt:
        precomp = precompact_microbatches(side_data['ptt'], model.ptt_backbone, microbatch=bundle['microbatch'])
        t_all, t_up, t_down = _pool_ptt_two_pass(model, precomp, None, record_replay=False)
        h_ptt = model.dir_adapter.combine_pooled(t_all, t_up, t_down)
    else:
        h_ptt = None
    fr_in = side_data['fr'] if model.use_fr else None
    st_in = side_data['robust_stat'] if model.use_stat else None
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


def fit_eval_lr_fold(train_rows, train_x64, eval_rows, eval_x64, classes, label_key, lam):
    """Fit exact CUDA64 multinomial LR with class-balanced weights on pre-scaled features."""
    device = torch.device('cuda:0')
    y_raw, ce_raw = class_weights(train_rows, classes, label_key)
    y_tr = torch.tensor(y_raw, device=device, dtype=torch.long)
    m_tr = torch.tensor(ce_raw, device=device, dtype=torch.float64)
    z_tr = torch.as_tensor(train_x64, device=device, dtype=torch.float64)
    z_ev = torch.as_tensor(eval_x64, device=device, dtype=torch.float64)
    state, audit = b1_linear.fit(z_tr, y_tr, m_tr, len(classes), lam)
    logits = (z_ev @ state['weight'].T + state['bias']).cpu()
    probs = logits.softmax(dim=-1)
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
        for r, lg, pr in zip(eval_rows, logits.tolist(), probs.tolist())
    ], audit


def orig_stat_scale_transform(train_raw178, eval_raw178):
    """Original B1/Q4 mean/std (0.001 floor, no clipping) standardization in FP64."""
    x_tr = stat_features.transforms(train_raw178)
    x_ev = stat_features.transforms(eval_raw178)
    mu = x_tr.mean(axis=0)
    std = x_tr.std(axis=0, ddof=0)
    scale = np.where(std == 0.0, 1.0, np.maximum(std, 1e-3))
    return (x_tr - mu) / scale, (x_ev - mu) / scale
