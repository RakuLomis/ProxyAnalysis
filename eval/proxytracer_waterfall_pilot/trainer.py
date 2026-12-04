"""Dual-level Pre<->Post Contrastive + Proto-CoFT Trainer for Connection-Waterfall LOPO Pilot."""
from __future__ import annotations

import copy
import random

import numpy as np
import torch
from torch.nn import functional as F

from .data import slice_wf_side
from .model import WaterfallTransferModel


def _set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _augment_post_view(side_batch: dict[str, torch.Tensor], drop_prob: float = 0.12, noise_std: float = 0.08) -> dict[str, torch.Tensor]:
    """Perturb post-only connection view for PT-SupCon baseline (packetization jitter + minor conn drop)."""
    cf = side_batch['conn_feat'].clone()
    cm = side_batch['conn_mask'].clone()
    if drop_prob > 0:
        keep = torch.rand_like(cm.float()) > drop_prob
        # Never drop slot 0 to guarantee >=1 connection stays active
        keep[:, 0] = True
        cm = cm & keep
        cf = cf * cm.unsqueeze(-1).float()
    if noise_std > 0:
        cf = cf + torch.randn_like(cf) * noise_std * cm.unsqueeze(-1).float()
    return dict(
        conn_feat=cf,
        conn_mask=cm,
        agg_inv=side_batch['agg_inv'] + torch.randn_like(side_batch['agg_inv']) * (0.5 * noise_std),
        dist_sens=side_batch['dist_sens'] + torch.randn_like(side_batch['dist_sens']) * noise_std,
    )


def _visit_infonce_and_group(
    q: torch.Tensor,
    k: torch.Tensor,
    y: torch.Tensor,
    *,
    temp: float = 0.18,
    group_weight: float = 0.35,
) -> torch.Tensor:
    """Symmetric exact Pre<->Post InfoNCE (same visit positive) + same-class prototype/group pull."""
    sim = (q @ k.T) / temp
    idx = torch.arange(q.shape[0], device=q.device)
    l_p = 0.5 * (F.cross_entropy(sim, idx) + F.cross_entropy(sim.T, idx))
    if group_weight <= 0.0:
        return l_p
    # Group consistency: pull each pre/post pair toward same-label visits in batch
    same_y = (y.unsqueeze(1) == y.unsqueeze(0)).float()
    eye = torch.eye(q.shape[0], device=q.device)
    same_no_self = same_y * (1.0 - eye)
    has_other = same_no_self.sum(dim=1) > 0
    if not has_other.any():
        return l_p
    log_probs = F.log_softmax(sim - 1e9 * eye, dim=1)
    weights = same_no_self / torch.clamp(same_no_self.sum(dim=1, keepdim=True), min=1.0)
    l_g = -(weights[has_other] * log_probs[has_other]).sum(dim=1).mean()
    return l_p + group_weight * l_g


def _supcon_loss(z: torch.Tensor, y: torch.Tensor, *, temp: float = 0.15) -> torch.Tensor:
    """Supervised contrastive loss over L2-normalized visit embeddings z."""
    B = z.shape[0]
    if B < 2:
        return z.new_zeros(())
    sim = (z @ z.T) / temp
    eye = torch.eye(B, device=z.device)
    mask_pos = (y.unsqueeze(1) == y.unsqueeze(0)).float() * (1.0 - eye)
    valid = mask_pos.sum(dim=1) > 0
    if not valid.any():
        return z.new_zeros(())
    sim_masked = sim - 1e9 * eye
    log_prob = F.log_softmax(sim_masked, dim=1)
    loss_i = -(mask_pos[valid] * log_prob[valid]).sum(dim=1) / mask_pos[valid].sum(dim=1)
    return loss_i.mean()


def connection_token_infonce(
    tok_q: torch.Tensor,
    tok_k: torch.Tensor,
    pair_idx: torch.Tensor,
    pair_mask: torch.Tensor,
    *,
    temp: float = 0.15,
    max_tokens: int = 512,
) -> torch.Tensor:
    """Exact 1-to-1 Connection-Token InfoNCE across matched (pre_slot, post_slot) tokens in batch."""
    # pair_idx: [B, M, 2], pair_mask: [B, M]
    b_idx, m_idx = torch.nonzero(pair_mask, as_tuple=True)
    if b_idx.numel() < 4:
        return tok_q.new_zeros(())
    if b_idx.numel() > max_tokens:
        perm = torch.randperm(b_idx.numel(), device=b_idx.device)[:max_tokens]
        b_idx = b_idx[perm]
        m_idx = m_idx[perm]
    pre_slots = pair_idx[b_idx, m_idx, 0]
    post_slots = pair_idx[b_idx, m_idx, 1]
    q_tok = F.normalize(tok_q[b_idx, pre_slots], dim=-1, eps=1e-6)
    k_tok = F.normalize(tok_k[b_idx, post_slots], dim=-1, eps=1e-6)
    logits = (q_tok @ k_tok.T) / temp
    labels = torch.arange(q_tok.shape[0], device=logits.device)
    return 0.5 * (F.cross_entropy(logits, labels) + F.cross_entropy(logits.T, labels))


def _class_balanced_weights(y: torch.Tensor, n_cls: int) -> torch.Tensor:
    counts = torch.bincount(y, minlength=n_cls).float().clamp(min=1.0)
    w = counts.sum() / (float(n_cls) * counts)
    return w


def run_stage_a_waterfall(
    source_bundle: dict,
    *,
    arm: str,
    num_classes: int,
    seed: int,
    steps: int = 160,
    batch_size: int = 64,
    lr: float = 1e-3,
    weight_decay: float = 5e-4,
    device: str = 'cuda:0',
) -> dict:
    """Train Multi-Source Stage A Waterfall model (`A-SUP`, `PT-SupCon`, `Visit-PG-SupCon`, `Dual-PG-SupCon`)."""
    _set_seed(seed)
    dev = torch.device(device)
    model = WaterfallTransferModel(num_classes=num_classes).to(dev)
    model.train()

    post_all = source_bundle['train_post']
    pre_all = source_bundle['train_pre']
    y_all = source_bundle['y']
    n_train = int(y_all.shape[0])
    cls_w = _class_balanced_weights(y_all, num_classes)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=lr * 0.1)

    for step in range(steps):
        if n_train <= batch_size:
            idx = torch.arange(n_train, device=dev)
        else:
            idx = torch.randperm(n_train, device=dev)[:batch_size]
        idx_np = idx.detach().cpu().numpy()
        pb = slice_wf_side(post_all, idx_np)
        yb = y_all[idx]

        opt.zero_grad(set_to_none=True)
        logits, z_post, tok_post = model.forward_post(pb)
        ce = F.cross_entropy(logits, yb, weight=cls_w, label_smoothing=0.05)

        if arm == 'A-SUP':
            loss = ce
        elif arm == 'PT-SupCon':
            pv = _augment_post_view(pb)
            _, z_aug, _ = model.forward_post(pv)
            l_pt = _visit_infonce_and_group(z_aug, z_post, yb, group_weight=0.0)
            l_sc = _supcon_loss(z_post, yb)
            loss = 0.50 * ce + 0.50 * l_pt + 0.35 * l_sc
        elif arm in ('Visit-PG-SupCon', 'Dual-PG-SupCon'):
            qb = slice_wf_side(pre_all, idx_np)
            z_pre_pred, tok_pre_pred = model.encode_pre_for_align(qb)
            l_pg = _visit_infonce_and_group(z_pre_pred, z_post, yb, group_weight=0.35)
            l_sc = _supcon_loss(z_post, yb)
            if arm == 'Dual-PG-SupCon':
                l_conn = connection_token_infonce(tok_pre_pred, tok_post, pb['pair_idx'], pb['pair_mask'])
                loss = 0.50 * ce + 0.55 * l_pg + 0.35 * l_sc + 0.35 * l_conn
            else:
                loss = 0.50 * ce + 0.55 * l_pg + 0.35 * l_sc
        else:
            raise ValueError(f'Unknown Stage A arm: {arm}')

        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
        opt.step()
        sched.step()

    # Build source prototypes on frozen encoder for Proto-CoFT residual bias transfer
    model.eval()
    with torch.no_grad():
        logits_all, z_all, _ = model.forward_post(post_all)
        protos = torch.zeros(num_classes, z_all.shape[1], device=dev)
        for c in range(num_classes):
            m = y_all == c
            if m.any():
                protos[c] = F.normalize(z_all[m].mean(dim=0), dim=-1, eps=1e-6)
        src_head_w = model.head.weight.detach().clone()
        src_head_b = model.head.bias.detach().clone()

    state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    return dict(
        arm=arm,
        num_classes=num_classes,
        state=state,
        source_protos=protos.cpu(),
        src_head_w=src_head_w.cpu(),
        src_head_b=src_head_b.cpu(),
        scaler=source_bundle['scaler'],
    )


def fit_stage_b_state(
    stage_a_ckpt: dict | None,
    source_bundle: dict,
    target_train_bundle: dict | None,
    *,
    arm: str,
    mode: str,
    seed: int,
    ft_steps: int = 80,
    lr: float = 5e-4,
    device: str = 'cuda:0',
) -> dict:
    """Fit Stage B (`ZeroShot` / `Proto-CoFT` / `Target-FT` / `B-SUP`) in RAM and seal state dict before test reads."""
    _set_seed(seed)
    dev = torch.device(device)
    num_classes = len(source_bundle['classes'])
    model = WaterfallTransferModel(num_classes=num_classes).to(dev)

    if arm == 'B-SUP':
        assert target_train_bundle is not None
        tb_post = target_train_bundle['post']
        tb_y = target_train_bundle['y']
        cls_w = _class_balanced_weights(tb_y, num_classes)
        opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-3)
        model.train()
        for _ in range(ft_steps):
            opt.zero_grad(set_to_none=True)
            logits, _, _ = model.forward_post(tb_post)
            loss = F.cross_entropy(logits, tb_y, weight=cls_w, label_smoothing=0.05)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
            opt.step()
        return dict(num_classes=num_classes, state={k: v.detach().cpu().clone() for k, v in model.state_dict().items()})

    assert stage_a_ckpt is not None
    if target_train_bundle is None or mode == 'ZeroShot':
        return dict(num_classes=num_classes, state=copy.deepcopy(stage_a_ckpt['state']))

    model.load_state_dict({k: v.to(dev) for k, v in stage_a_ckpt['state'].items()})
    tb_post = target_train_bundle['post']
    tb_y = target_train_bundle['y']
    src_post = source_bundle['train_post']
    src_y = source_bundle['y']

    anchor = {name: p.detach().clone() for name, p in model.encoder.named_parameters()}
    l2sp_coef = 2e-2 if mode == 'Proto-CoFT' else 1e-2

    if mode == 'Proto-CoFT':
        with torch.no_grad():
            model.eval()
            _, z_tgt, _ = model.forward_post(tb_post)
            src_protos = stage_a_ckpt['source_protos'].to(dev)
            tgt_protos = src_protos.clone()
            for c in range(num_classes):
                m = tb_y == c
                if m.any():
                    tgt_protos[c] = F.normalize(0.45 * src_protos[c] + 0.55 * z_tgt[m].mean(dim=0), dim=-1, eps=1e-6)
            proto_scale = float(stage_a_ckpt['src_head_w'].norm(dim=1).mean().item())
            model.head.weight.data.copy_(0.55 * stage_a_ckpt['src_head_w'].to(dev) + 0.45 * proto_scale * tgt_protos)
            model.head.bias.data.copy_(0.55 * stage_a_ckpt['src_head_b'].to(dev))

        opt = torch.optim.AdamW([
            {'params': model.encoder.parameters(), 'lr': lr * 0.6, 'weight_decay': 5e-4},
            {'params': model.head.parameters(), 'lr': lr * 2.0, 'weight_decay': 5e-4},
        ])
        n_src = int(src_y.shape[0])
        src_bs = min(48, n_src)
        cls_w_tgt = _class_balanced_weights(tb_y, num_classes)
        cls_w_src = _class_balanced_weights(src_y, num_classes)
        model.train()
        for _ in range(ft_steps):
            opt.zero_grad(set_to_none=True)
            logits_t, z_t, _ = model.forward_post(tb_post)
            loss_t = F.cross_entropy(logits_t, tb_y, weight=cls_w_tgt, label_smoothing=0.05)

            s_idx = torch.randperm(n_src, device=dev)[:src_bs].detach().cpu().numpy()
            sb = slice_wf_side(src_post, s_idx)
            sy = src_y[s_idx]
            logits_s, z_s, _ = model.forward_post(sb)
            loss_s = F.cross_entropy(logits_s, sy, weight=cls_w_src, label_smoothing=0.05)
            loss_sc = _supcon_loss(torch.cat([z_t, z_s], dim=0), torch.cat([tb_y, sy], dim=0))
            l2sp = sum(((p - anchor[name]) ** 2).sum() for name, p in model.encoder.named_parameters())

            loss = 0.65 * loss_t + 0.35 * loss_s + 0.20 * loss_sc + l2sp_coef * l2sp
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
            opt.step()

    elif mode == 'Target-FT':
        opt = torch.optim.AdamW([
            {'params': model.encoder.parameters(), 'lr': lr, 'weight_decay': 5e-4},
            {'params': model.head.parameters(), 'lr': lr * 2.5, 'weight_decay': 5e-4},
        ])
        cls_w_tgt = _class_balanced_weights(tb_y, num_classes)
        model.train()
        for _ in range(ft_steps):
            opt.zero_grad(set_to_none=True)
            logits_t, _, _ = model.forward_post(tb_post)
            l2sp = sum(((p - anchor[name]) ** 2).sum() for name, p in model.encoder.named_parameters())
            loss = F.cross_entropy(logits_t, tb_y, weight=cls_w_tgt, label_smoothing=0.05) + l2sp_coef * l2sp
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
            opt.step()
    else:
        raise ValueError(f'Unknown Stage B mode: {mode}')

    return dict(num_classes=num_classes, state={k: v.detach().cpu().clone() for k, v in model.state_dict().items()})


def eval_frozen_state(frozen_ckpt: dict, test_bundles: list[dict], *, device: str = 'cuda:0') -> list[np.ndarray]:
    """Evaluate a sealed CPU state dict strictly AFTER models_sealed=True."""
    dev = torch.device(device)
    model = WaterfallTransferModel(num_classes=int(frozen_ckpt['num_classes'])).to(dev)
    model.load_state_dict({k: v.to(dev) for k, v in frozen_ckpt['state'].items()})
    model.eval()
    with torch.no_grad():
        return [torch.softmax(model.forward_post(tb['post'])[0], dim=-1).cpu().numpy() for tb in test_bundles]
