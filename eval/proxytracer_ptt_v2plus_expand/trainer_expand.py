"""Generalized Stage A/B trainer with ultra-compact FP16+gzip checkpointing for expanded cohorts."""
from __future__ import annotations

from collections import defaultdict
import gzip
import io
import json
from pathlib import Path
import random
from time import perf_counter

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import numpy as np
import torch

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
    _unique_trainable_backbone_params,
    extract_backbone_state,
)
from eval.proxytracer_ptt_v2plus.data import slice_v2plus_side
from eval.proxytracer_ptt_v2plus.model import HybridConsistencyTransport
from eval.proxytracer_ptt_v2plus.trainer import (
    STAGE_A_STEPS,
    V2PlusModelPool,
    _augment_v2plus,
    _compute_frozen_z,
    _rel_pen,
    _select_v2plus,
    supcon_loss,
)
from eval.proxytracer_stage1.splits import weights as class_weights

from . import assert_disk_budget
from .data import EXPAND_CACHE_INV

EXPAND_OUT_ROOT = EXPAND_CACHE_INV.parent.parent


def _require(ok: bool, message: str) -> None:
    if not bool(ok):
        raise ValueError('V2Plus-Expand trainer: ' + message)


def save_ckpt_gz(path: Path, payload: dict, *, fp16_keys: tuple[str, ...] = ('backbone_state', 'full_state')) -> int:
    """Save compact gzip-compressed float16 tensor checkpoint after checking disk budget."""
    assert_disk_budget(EXPAND_OUT_ROOT)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    compact = {}
    for k, v in payload.items():
        if k in fp16_keys and isinstance(v, dict):
            compact[k] = {
                tk: (
                    tv.half().cpu()
                    if (
                        torch.is_tensor(tv)
                        and torch.is_floating_point(tv)
                        and tv.numel() > 64
                        and not tk.endswith(('running_mean', 'running_var'))
                    )
                    else (tv.cpu() if torch.is_tensor(tv) else tv)
                )
                for tk, tv in v.items()
            }
        else:
            compact[k] = v
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode='wb', compresslevel=5) as gz:
        torch.save(compact, gz)
    data = buf.getvalue()
    path.write_bytes(data)
    assert_disk_budget(EXPAND_OUT_ROOT)
    return len(data)


def load_ckpt_gz(path: Path) -> dict:
    with gzip.open(Path(path), 'rb') as gz:
        return torch.load(gz, map_location='cpu', weights_only=False)


def _expand_stage_b_schedule(rows: list[dict], seed: int, epochs: int, *, max_batch: int = 45) -> list[dict]:
    """Deterministic Stage B batch schedule handling n in {9, 14, 19, 28, 39, 41, 56, 78} cleanly."""
    n = len(rows)
    rng = random.Random(int(seed))
    batches = []
    if n <= max_batch:
        for epoch in range(epochs):
            idx = list(range(n))
            rng.shuffle(idx)
            batches.append(dict(epoch=epoch, batch=0, indices=idx, mass_multiplier=1.0))
        return batches

    by_rep = defaultdict(list)
    for i, r in enumerate(rows):
        by_rep[int(r['repetition'])].append(i)
    reps = sorted(by_rep)
    _require(len(reps) >= 2 and all(len(by_rep[rep]) <= max_batch for rep in reps),
             f'unexpected rep batch counts for n={n}: { {k: len(v) for k, v in by_rep.items()} }')
    sizes = {len(by_rep[rep]) for rep in reps}
    _require(len(sizes) == 1, f'unequal rep batch sizes: {sizes}')
    n_batches = len(reps)
    for epoch in range(epochs):
        rep_order = list(reps)
        rng.shuffle(rep_order)
        for b_i, rep in enumerate(rep_order):
            idx = list(by_rep[rep])
            rng.shuffle(idx)
            batches.append(dict(
                epoch=epoch,
                batch=b_i,
                indices=idx,
                mass_multiplier=float(n_batches),
            ))
    return batches


def _source_balanced_subbatches(source_rows: list[dict], *, seed: int = 0) -> list[list[int]]:
    """Split Source A rows by repetition (or full batch if R=1) for Proto-CoFT joint updates."""
    rng = random.Random(int(seed))
    by_rep = defaultdict(list)
    for i, r in enumerate(source_rows):
        by_rep[int(r['repetition'])].append(i)
    out = []
    for rep in sorted(by_rep):
        idx = list(by_rep[rep])
        rng.shuffle(idx)
        out.append(idx)
    return out


def run_expand_stage_a(pool: V2PlusModelPool, bundle: dict, variant: str, arm: str, *,
                       seed: int = 20261112, steps: int = STAGE_A_STEPS, lr: float = 6e-4,
                       weight_decay: float = 1e-4, clip_norm: float = 5.0,
                       beta_g: float = 0.35, beta_sup: float = 0.25) -> dict:
    """Stage A pretraining over an arbitrary expanded class roster."""
    valid_arms = ('Full-P', 'Full-PostSSL', 'Full-G', 'Hybrid-PG-SupCon', 'Post-PT-SupCon')
    _require(arm in valid_arms, f'invalid Stage A arm: {arm}')
    started = perf_counter()
    device = torch.device('cuda:0')
    train_rows = bundle['train_rows']
    classes = bundle['classes']

    model = pool.acquire(variant, len(classes), bundle['codec'], bundle['bn_stats'], model_seed=seed)
    model.head.requires_grad_(False)
    before_buffers = fixed_buffers(model.ptt_backbone) if model.use_ptt else None

    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(int(seed) + 200000)
        transport = HybridConsistencyTransport(model.fusion_dim).to(device)

    params = _unique_trainable_backbone_params(model) + list(transport.parameters())
    optimizer = torch.optim.AdamW(params, lr=lr, weight_decay=weight_decay)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=steps, eta_min=5e-5)

    y_dom, dom_mass, ssl_mass, url_codes = _targets_for_rows(train_rows, classes, 'domain', device)
    uses_domain_group = bundle.get('donor_mode', 'url') in ('domain', 'domain_or_self')
    g_codes = y_dom if uses_domain_group else url_codes
    g_mass = dom_mass if uses_domain_group else ssl_mass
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
                                   seed=int(seed) + 300000, view_id=f'AX-s{step}-v{v_idx}')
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
                contrastive_loss(qm, km, g_codes, g_mass, temperature=0.2, donor=donor_tensor) + 0.05 * _rel_pen(dm, qmp, g_mass)
                + 0.35 * (contrastive_loss(qf, kf, g_codes, g_mass, temperature=0.2, donor=donor_tensor) + 0.05 * _rel_pen(df, qfp, g_mass))
                + 0.35 * (contrastive_loss(qd, kd, g_codes, g_mass, temperature=0.2, donor=donor_tensor) + 0.05 * _rel_pen(dd, qdp, g_mass))
            )
        elif arm == 'Hybrid-PG-SupCon':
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
                contrastive_loss(qmg_out, kmg, g_codes, g_mass, temperature=0.2, donor=donor_tensor) + 0.05 * _rel_pen(dmg, qmg_raw, g_mass)
                + 0.35 * (contrastive_loss(qfg_out, kfg, g_codes, g_mass, temperature=0.2, donor=donor_tensor) + 0.05 * _rel_pen(dfg, qfg_raw, g_mass))
                + 0.35 * (contrastive_loss(qdg_out, kdg, g_codes, g_mass, temperature=0.2, donor=donor_tensor) + 0.05 * _rel_pen(ddg, qdg_raw, g_mass))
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


def run_expand_target_ft(pool: V2PlusModelPool, train_rows: list[dict], post_data_dict: dict,
                         codec: dict, bn_stats: dict, classes: list[str], label_key: str, *,
                         variant: str, init_asset: dict | None = None, use_proto_init: bool = True,
                         seed: int = 20261112, head_seed: int | None = None,
                         warmup_epochs: int = 15, joint_epochs: int = 35, lr_warmup: float = 3e-4,
                         wd_warmup: float = 1e-3, lr_backbone: float = 5e-5, lr_head: float = 1.5e-4,
                         wd_joint: float = 1e-3, l2sp_alpha: float = 0.0, microbatch: int = 4096) -> dict:
    """Target-FT (warmup + joint FT) supporting any expanded class roster and batch count."""
    started = perf_counter()
    device = torch.device('cuda:0')
    head_seed = (seed + (1000 if label_key == 'domain' else 2000)) if head_seed is None else int(head_seed)

    model = pool.acquire(variant, len(classes), codec, bn_stats, init_asset=init_asset, model_seed=seed, head_seed=head_seed)
    before_buffers = fixed_buffers(model.ptt_backbone) if model.use_ptt else None

    y_raw, ce_raw = class_weights(train_rows, classes, label_key)
    y_all = torch.tensor(y_raw, device=device, dtype=torch.long)
    ce_mass_all = torch.tensor(ce_raw, device=device, dtype=torch.float32)

    total_epochs = (warmup_epochs + joint_epochs) if init_asset is not None else joint_epochs
    schedule = _expand_stage_b_schedule(train_rows, int(seed) + 410000, total_epochs)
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
            loss = weighted_ce(model.classify(z_frozen_all[sel]), y, mass)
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
        loss = weighted_ce(model.classify(z), y, mass)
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
        full_state=full_state,
    )


def precompute_expand_coft_source(source_rows: list[dict], source_post: dict, ptt_backbone=None, *,
                                  microbatch: int = 4096, device: str = 'cuda:0') -> list[tuple]:
    dev = torch.device(device)
    idx_lists = _source_balanced_subbatches(source_rows, seed=20261112 + 777)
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


def run_expand_proto_coft(pool: V2PlusModelPool, source_rows: list[dict], source_post: dict,
                          target_rows: list[dict], target_post: dict,
                          codec: dict, bn_stats: dict, classes: list[str], label_key: str, *,
                          variant: str, init_asset: dict, alpha_target: float = 0.5,
                          seed: int = 20261112, warmup_steps: int = 20, joint_steps: int = 8,
                          lr_warmup: float = 1e-3, wd_warmup: float = 1e-2, lr_backbone: float = 3.5e-5,
                          lr_head: float = 1.5e-4, wd_joint: float = 1e-3, l2sp_alpha: float = 0.05,
                          microbatch: int = 4096, cached_src_batches: list[tuple] | None = None) -> dict:
    """Proto-CoFT for arbitrary expanded class rosters and target shots."""
    started = perf_counter()
    device = torch.device('cuda:0')
    head_seed = seed + (1000 if label_key == 'domain' else 2000)

    model = pool.acquire(variant, len(classes), codec, bn_stats, init_asset=init_asset, model_seed=seed, head_seed=head_seed)
    before_buffers = fixed_buffers(model.ptt_backbone) if model.use_ptt else None

    ys_raw, ms_raw = class_weights(source_rows, classes, label_key)
    yt_raw, mt_raw = class_weights(target_rows, classes, label_key)
    y_src = torch.tensor(ys_raw, device=device, dtype=torch.long)
    m_src = torch.tensor(ms_raw, device=device, dtype=torch.float32)
    y_tgt = torch.tensor(yt_raw, device=device, dtype=torch.long)
    m_tgt = torch.tensor(mt_raw, device=device, dtype=torch.float32)

    z_src_frozen = _compute_frozen_z(model, source_post, microbatch=microbatch)
    z_tgt_frozen = _compute_frozen_z(model, target_post, microbatch=microbatch)

    z_comb = torch.cat([z_src_frozen, z_tgt_frozen], dim=0)
    y_comb = torch.cat([y_src, y_tgt], dim=0)
    m_comb = torch.cat([(1.0 - alpha_target) * m_src, alpha_target * m_tgt], dim=0)
    model.head.init_from_prototypes(z_comb, y_comb, m_comb, scale_init=8.0)

    l2sp_anchors = _l2sp_anchors_from_model(model)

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

    for p in model.backbone_parameters():
        p.requires_grad_(True)
    if model.use_ptt:
        model.ptt_backbone.aggregator.requires_grad_(False)
    opt_j = torch.optim.AdamW([
        {'params': _unique_trainable_backbone_params(model), 'lr': lr_backbone},
        {'params': list(model.head.parameters()), 'lr': lr_head},
    ], weight_decay=wd_joint)

    src_prepared = (
        cached_src_batches if cached_src_batches is not None
        else precompute_expand_coft_source(source_rows, source_post, model.ptt_backbone if model.use_ptt else None, microbatch=microbatch, device=str(device))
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
        full_state=full_state,
    )
