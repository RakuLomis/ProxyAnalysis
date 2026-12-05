"""Model-agnostic classifiers + frozen-head latent burst-deconv & Sinkhorn set-token adapter."""
from __future__ import annotations

import copy

import numpy as np
from sklearn.preprocessing import RobustScaler
import torch
from torch import nn
from torch.nn import functional as F

from eval.proxytracer_decoupled_calib.models import (
    DeepWaterfallClassifier,
    ExtraTreesWFClassifier,
    LinearLRClassifier,
    _set_seed,
)

from . import D_BURST_SPEC

__all__ = [
    'LinearLRClassifier',
    'ExtraTreesWFClassifier',
    'MuxLatentDeconvAdapter',
    'MuxDeepWaterfallClassifier',
]


class MuxLatentDeconvAdapter(nn.Module):
    """Frozen-head Post->Pre latent adapter fusing Waterfall embedding with multi-scale burst spectrum."""

    def __init__(self, dim: int = 64, d_burst: int = D_BURST_SPEC):
        super().__init__()
        self.z_net = nn.Sequential(nn.Linear(dim, dim), nn.LayerNorm(dim), nn.GELU(), nn.Linear(dim, dim))
        nn.init.zeros_(self.z_net[-1].weight)
        nn.init.zeros_(self.z_net[-1].bias)

        self.b_net = nn.Sequential(nn.Linear(d_burst, 64), nn.LayerNorm(64), nn.GELU(), nn.Linear(64, dim))
        nn.init.zeros_(self.b_net[-1].weight)
        nn.init.zeros_(self.b_net[-1].bias)

    def forward(self, z: torch.Tensor, burst_s: torch.Tensor | None = None) -> torch.Tensor:
        out = z + self.z_net(z)
        if burst_s is not None:
            out = out + self.b_net(burst_s)
        return F.normalize(out, dim=-1, eps=1e-6)


class _TokenResidualAdapter(nn.Module):
    def __init__(self, dim: int = 64):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(dim, dim), nn.LayerNorm(dim), nn.GELU(), nn.Linear(dim, dim))
        nn.init.zeros_(self.net[-1].weight)
        nn.init.zeros_(self.net[-1].bias)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return F.normalize(x + self.net(x), dim=-1, eps=1e-6)


def _byte_weighted_set_ot_loss(
    tok_pre: torch.Tensor,
    cm_pre: torch.Tensor,
    cf_pre_raw: torch.Tensor,
    tok_hat: torch.Tensor,
    cm_post: torch.Tensor,
    cf_post_raw: torch.Tensor,
    temp: float = 0.20,
) -> torch.Tensor:
    """Orderless, cardinality-invariant bidirectional soft-OT token alignment loss (supports 1:1 and N:M mux)."""
    losses = []
    for b in range(tok_pre.shape[0]):
        mp = cm_pre[b]
        mq = cm_post[b]
        if int(mp.sum()) < 1 or int(mq.sum()) < 1:
            continue
        zp = tok_pre[b, mp]
        zq = tok_hat[b, mq]
        wp = torch.softmax(cf_pre_raw[b, mp, 2].clamp(min=0.0) * 0.5, dim=0)
        wq = torch.softmax(cf_post_raw[b, mq, 2].clamp(min=0.0) * 0.5, dim=0)
        sim = zq @ zp.T  # [N_q, N_p]
        # Soft nearest-neighbor coverage in both directions (Post->Pre purity & Pre->Post recall)
        pi_q2p = torch.softmax(sim / temp, dim=1)
        pi_p2q = torch.softmax(sim.T / temp, dim=1)
        l_q2p = (wq * (1.0 - (pi_q2p * sim).sum(dim=1))).sum()
        l_p2q = (wp * (1.0 - (pi_p2q * sim.T).sum(dim=1))).sum()
        losses.append(0.5 * (l_q2p + l_p2q))
    return torch.stack(losses).mean() if losses else tok_pre.new_zeros(())


class MuxDeepWaterfallClassifier(DeepWaterfallClassifier):
    """Exact same Pre backbone/head as Stage-3, upgraded with MuxLatentDeconvAdapter & Soft-OT token alignment."""

    def __init__(self, num_classes: int, *, seed: int = 20261112, device: str = 'cuda:0'):
        super().__init__(num_classes, seed=seed, device=device)
        self.b_sc: RobustScaler | None = None
        self.mux_adapter: MuxLatentDeconvAdapter | None = None

    def clone_with_mux_adapter(
        self,
        cal_pre_items: list[dict],
        cal_post_cal_items: list[dict],
        *,
        mode: str,
        use_burst: bool = True,
        steps: int = 75,
    ) -> 'MuxDeepWaterfallClassifier':
        cloned = copy.deepcopy(self)
        adapt_modes = ('Visit-Paired-Carrier', 'Conn1to1-Dual-Paired', 'SubflowSplit-Paired', 'Demux-Dual-Paired', 'Unpaired-Shuffled')
        if mode not in adapt_modes or not cal_pre_items:
            return cloned

        _set_seed(self.seed)
        cloned.backbone.eval()
        cloned.head.eval()
        for p in cloned.backbone.parameters():
            p.requires_grad_(False)
        for p in cloned.head.parameters():
            p.requires_grad_(False)

        use_burst_branch = bool(use_burst and mode in ('Demux-Dual-Paired', 'Unpaired-Shuffled'))
        b_arr = np.stack([it['burst_spec'] for it in cal_post_cal_items], axis=0)
        if use_burst_branch:
            cloned.b_sc = RobustScaler().fit(b_arr)
            b_t = torch.as_tensor(np.clip(cloned.b_sc.transform(b_arr), -10.0, 10.0).astype(np.float32), device=cloned.device)
        else:
            b_t = None

        visit_ad = MuxLatentDeconvAdapter(64, D_BURST_SPEC).to(cloned.device)
        tok_ad = _TokenResidualAdapter(64).to(cloned.device)
        ad_params = list(visit_ad.z_net.parameters()) + (list(visit_ad.b_net.parameters()) if use_burst_branch else [])
        params = ad_params + (
            list(tok_ad.parameters()) if mode in ('Conn1to1-Dual-Paired', 'SubflowSplit-Paired', 'Demux-Dual-Paired', 'Unpaired-Shuffled') else []
        )
        opt = torch.optim.AdamW(params, lr=1e-3, weight_decay=2e-3)

        pre_cf, pre_cm, pre_vv = cloned._to_tensors(cal_pre_items)
        post_cf, post_cm, post_vv = cloned._to_tensors(cal_post_cal_items)
        raw_cf_pre = torch.as_tensor(np.stack([it['conn_feat'] for it in cal_pre_items], axis=0), device=cloned.device)
        raw_cf_post = torch.as_tensor(np.stack([it['conn_feat'] for it in cal_post_cal_items], axis=0), device=cloned.device)

        pre_perm = torch.arange(len(cal_pre_items), device=cloned.device)
        if mode == 'Unpaired-Shuffled':
            rng = np.random.default_rng(self.seed)
            pre_perm = torch.as_tensor(rng.permutation(len(cal_pre_items)), dtype=torch.long, device=cloned.device)

        with torch.no_grad():
            z_pre_tgt, tok_pre_tgt = cloned.backbone(pre_cf, pre_cm, pre_vv)

        n = len(cal_pre_items)
        bs = min(32, n)
        visit_ad.train()
        tok_ad.train()
        for _ in range(steps):
            idx = torch.arange(n, device=cloned.device) if n <= bs else torch.randperm(n, device=cloned.device)[:bs]
            p_idx = pre_perm[idx]
            with torch.no_grad():
                z_q, tok_q = cloned.backbone(post_cf[idx], post_cm[idx], post_vv[idx])
            opt.zero_grad(set_to_none=True)
            z_hat = visit_ad(z_q, b_t[idx] if b_t is not None else None)
            zp = z_pre_tgt[p_idx]
            l_cos = (1.0 - (z_hat * zp).sum(dim=-1)).mean()
            sim = (z_hat @ zp.T) / 0.15
            lbl = torch.arange(len(idx), device=cloned.device)
            l_nce = 0.5 * (F.cross_entropy(sim, lbl) + F.cross_entropy(sim.T, lbl))
            loss = l_cos + 0.25 * l_nce
            if mode in ('Conn1to1-Dual-Paired', 'SubflowSplit-Paired', 'Demux-Dual-Paired', 'Unpaired-Shuffled'):
                tok_hat = tok_ad(tok_q)
                l_ot = _byte_weighted_set_ot_loss(
                    tok_pre_tgt[p_idx], pre_cm[p_idx], raw_cf_pre[p_idx],
                    tok_hat, post_cm[idx], raw_cf_post[idx],
                )
                loss = loss + 0.35 * l_ot
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 2.0)
            opt.step()

        visit_ad.eval()
        cloned.mux_adapter = visit_ad
        return cloned

    def predict_proba(self, items: list[dict]) -> np.ndarray:
        self.backbone.eval()
        self.head.eval()
        cf, cm, vv = self._to_tensors(items)
        with torch.no_grad():
            z, _ = self.backbone(cf, cm, vv)
            if self.mux_adapter is not None:
                b_t = None
                if self.b_sc is not None and 'burst_spec' in items[0]:
                    b_arr = np.stack([it['burst_spec'] for it in items], axis=0)
                    b_t = torch.as_tensor(np.clip(self.b_sc.transform(b_arr), -10.0, 10.0).astype(np.float32), device=self.device)
                z = self.mux_adapter(z, b_t)
            logits = self.logit_scale * self.head(z) / torch.clamp(self.head.weight.norm(dim=1).unsqueeze(0), min=1e-4)
            return torch.softmax(logits, dim=-1).cpu().numpy().astype(np.float64)
