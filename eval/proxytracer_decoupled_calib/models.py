"""Three model-agnostic downstream classifiers (`Linear-LR`, `ExtraTrees`, `Deep-Transformer`) + latent adapter."""
from __future__ import annotations

import copy
import random

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import RobustScaler
import torch
from torch import nn
from torch.nn import functional as F

from . import D_CONN, D_CONN_INV, D_VISIT_VEC, MAX_CONNS


def _set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _predict_full_probs(clf, x: np.ndarray, num_classes: int) -> np.ndarray:
    p = clf.predict_proba(x)
    if p.shape[1] == num_classes:
        return p.astype(np.float64)
    full = np.full((len(x), num_classes), 1e-6, dtype=np.float64)
    for j, c in enumerate(clf.classes_):
        full[:, int(c)] = p[:, j]
    full /= full.sum(axis=1, keepdims=True)
    return full


class LinearLRClassifier:
    def __init__(self, num_classes: int, seed: int = 20261112, c_reg: float = 0.5):
        self.num_classes = num_classes
        self.scaler = RobustScaler()
        self.clf = LogisticRegression(C=c_reg, max_iter=1500, class_weight='balanced', random_state=seed)

    def fit(self, items: list[dict], y: np.ndarray) -> 'LinearLRClassifier':
        x = np.stack([it['visit_vec'] for it in items], axis=0)
        xs = np.clip(self.scaler.fit_transform(x), -10.0, 10.0)
        self.clf.fit(xs, y)
        return self

    def predict_proba(self, items: list[dict]) -> np.ndarray:
        x = np.stack([it['visit_vec'] for it in items], axis=0)
        xs = np.clip(self.scaler.transform(x), -10.0, 10.0)
        return _predict_full_probs(self.clf, xs, self.num_classes)


class ExtraTreesWFClassifier:
    def __init__(self, num_classes: int, seed: int = 20261112):
        self.num_classes = num_classes
        self.scaler = RobustScaler()
        self.clf = ExtraTreesClassifier(
            n_estimators=400, max_features='sqrt', class_weight='balanced', random_state=seed, n_jobs=4,
        )

    def fit(self, items: list[dict], y: np.ndarray) -> 'ExtraTreesWFClassifier':
        x = np.stack([it['visit_vec'] for it in items], axis=0)
        xs = np.clip(self.scaler.fit_transform(x), -10.0, 10.0)
        self.clf.fit(xs, y)
        return self

    def predict_proba(self, items: list[dict]) -> np.ndarray:
        x = np.stack([it['visit_vec'] for it in items], axis=0)
        xs = np.clip(self.scaler.transform(x), -10.0, 10.0)
        return _predict_full_probs(self.clf, xs, self.num_classes)


class WaterfallPreBackbone(nn.Module):
    """Set-Transformer over 28-d connection waterfall + 86-d visit summary."""

    def __init__(self, hidden: int = 64, nhead: int = 4, n_layers: int = 2):
        super().__init__()
        self.conn_inv = nn.Sequential(
            nn.Linear(D_CONN_INV, 64),
            nn.LayerNorm(64),
            nn.GELU(),
            nn.Linear(64, 48),
            nn.GELU(),
        )
        self.conn_sens = nn.Sequential(
            nn.Dropout(0.25),
            nn.Linear(D_CONN - D_CONN_INV, 8),
            nn.LayerNorm(8),
            nn.GELU(),
        )
        self.tok_in = nn.Linear(56, hidden)
        enc_layer = nn.TransformerEncoderLayer(
            d_model=hidden, nhead=nhead, dim_feedforward=hidden * 2,
            dropout=0.15, activation='gelu', batch_first=True, norm_first=True,
        )
        self.transformer = nn.TransformerEncoder(enc_layer, num_layers=n_layers)
        self.attn_score = nn.Sequential(nn.Linear(hidden, 32), nn.Tanh(), nn.Linear(32, 1))
        self.visit_mlp = nn.Sequential(
            nn.Linear(D_VISIT_VEC, 96),
            nn.LayerNorm(96),
            nn.GELU(),
            nn.Dropout(0.15),
            nn.Linear(96, hidden),
            nn.GELU(),
        )
        self.fusion = nn.Sequential(
            nn.Linear(hidden * 4, 128),
            nn.LayerNorm(128),
            nn.GELU(),
            nn.Dropout(0.15),
            nn.Linear(128, hidden),
        )
        self.tok_norm = nn.LayerNorm(hidden)

    def forward(self, cf: torch.Tensor, cm: torch.Tensor, vv: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        tok = self.tok_in(torch.cat([self.conn_inv(cf[..., :D_CONN_INV]), self.conn_sens(cf[..., D_CONN_INV:])], dim=-1))
        safe = cm.clone()
        empty = ~safe.any(dim=1)
        if empty.any():
            safe[empty, 0] = True
        tok = self.transformer(tok, src_key_padding_mask=~safe)
        tok_z = F.normalize(self.tok_norm(tok), dim=-1, eps=1e-6)

        mf = cm.unsqueeze(-1).float()
        mean_p = (tok * mf).sum(dim=1) / torch.clamp(mf.sum(dim=1), min=1.0)
        max_p = tok.masked_fill(~safe.unsqueeze(-1), -1e9).max(dim=1).values
        max_p = torch.where(empty.unsqueeze(-1), torch.zeros_like(max_p), max_p)
        w_a = torch.softmax(self.attn_score(tok).squeeze(-1).masked_fill(~safe, -1e9), dim=1)
        attn_p = (tok * w_a.unsqueeze(-1)).sum(dim=1)

        vf = self.visit_mlp(vv)
        z = F.normalize(self.fusion(torch.cat([mean_p, max_p, attn_p, vf], dim=-1)), dim=-1, eps=1e-6)
        return z, tok_z


class ZeroInitResidualAdapter(nn.Module):
    def __init__(self, dim: int = 64):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(dim, dim), nn.LayerNorm(dim), nn.GELU(), nn.Linear(dim, dim))
        nn.init.zeros_(self.net[-1].weight)
        nn.init.zeros_(self.net[-1].bias)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return F.normalize(x + self.net(x), dim=-1, eps=1e-6)


def _in_visit_conn_infonce(tok_pre: torch.Tensor, tok_post: torch.Tensor, pair_idx: torch.Tensor,
                           cf_pre_raw: torch.Tensor, temp: float = 0.15) -> torch.Tensor:
    """In-visit byte-weighted connection alignment: no cross-visit false negatives across shared CDN domains!"""
    losses = []
    for b in range(len(pair_idx)):
        pi = pair_idx[b]
        if len(pi) < 3:
            continue
        p_s = torch.as_tensor(pi[:, 0], dtype=torch.long, device=tok_pre.device)
        q_s = torch.as_tensor(pi[:, 1], dtype=torch.long, device=tok_pre.device)
        zp = tok_pre[b, p_s]
        zq = tok_post[b, q_s]
        # Weight connections by traffic importance log1p(total_bytes) inside that visit
        w_bytes = cf_pre_raw[b, p_s, 2].clamp(min=0.0)
        weights = torch.softmax(w_bytes * 0.5, dim=0)
        sim = (zq @ zp.T) / temp
        lbl = torch.arange(len(pi), device=tok_pre.device)
        l_row = 0.5 * (F.cross_entropy(sim, lbl, reduction='none') + F.cross_entropy(sim.T, lbl, reduction='none'))
        losses.append((weights * l_row).sum())
    return torch.stack(losses).mean() if losses else tok_pre.new_zeros(())


class DeepWaterfallClassifier:
    """Pre-registered Deep Set-Transformer classifier + optional frozen-head Post->Pre latent adapter."""

    def __init__(self, num_classes: int, *, seed: int = 20261112, device: str = 'cuda:0'):
        self.num_classes = num_classes
        self.seed = seed
        self.device = torch.device(device)
        self.c_sc: dict = {}
        self.v_sc = RobustScaler()
        self.backbone = WaterfallPreBackbone().to(self.device)
        self.head = nn.Linear(64, num_classes).to(self.device)
        self.logit_scale = 12.0
        self.adapter: ZeroInitResidualAdapter | None = None

    def _fit_scalers(self, items: list[dict]) -> None:
        rows = np.concatenate([it['conn_feat'][it['conn_mask']] for it in items], axis=0)
        med = np.median(rows, axis=0).astype(np.float32)
        iqr = (np.quantile(rows, 0.75, axis=0) - np.quantile(rows, 0.25, axis=0)).astype(np.float32)
        std = np.std(rows, axis=0).astype(np.float32)
        scale = np.where(iqr > 1e-6, iqr, np.where(std > 1e-6, std, 1.0)).astype(np.float32)
        self.c_sc = dict(med=med, scale=scale)
        self.v_sc.fit(np.stack([it['visit_vec'] for it in items], axis=0))

    def _to_tensors(self, items: list[dict]) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        n = len(items)
        cf = np.zeros((n, MAX_CONNS, D_CONN), dtype=np.float32)
        cm = np.zeros((n, MAX_CONNS), dtype=bool)
        vv = np.clip(self.v_sc.transform(np.stack([it['visit_vec'] for it in items], axis=0)), -10.0, 10.0).astype(np.float32)
        med, sc = self.c_sc['med'], self.c_sc['scale']
        for i, it in enumerate(items):
            m = it['conn_mask']
            cm[i] = m
            s = np.clip((it['conn_feat'] - med) / sc, -10.0, 10.0)
            s[~m] = 0.0
            cf[i] = s
        return (
            torch.as_tensor(cf, device=self.device),
            torch.as_tensor(cm, device=self.device),
            torch.as_tensor(vv, device=self.device),
        )

    def fit(self, items: list[dict], y: np.ndarray, *, steps: int = 150, batch_size: int = 64) -> 'DeepWaterfallClassifier':
        _set_seed(self.seed)
        self._fit_scalers(items)
        cf_all, cm_all, vv_all = self._to_tensors(items)
        y_t = torch.as_tensor(y, dtype=torch.long, device=self.device)
        counts = torch.bincount(y_t, minlength=self.num_classes).float().clamp(min=1.0)
        cls_w = counts.sum() / (float(self.num_classes) * counts)

        params = list(self.backbone.parameters()) + list(self.head.parameters())
        opt = torch.optim.AdamW(params, lr=1e-3, weight_decay=5e-4)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=1e-4)
        n = len(items)
        self.backbone.train()
        self.head.train()
        for _ in range(steps):
            idx = torch.arange(n, device=self.device) if n <= batch_size else torch.randperm(n, device=self.device)[:batch_size]
            opt.zero_grad(set_to_none=True)
            z, _ = self.backbone(cf_all[idx], cm_all[idx], vv_all[idx])
            logits = self.logit_scale * self.head(z) / torch.clamp(self.head.weight.norm(dim=1).unsqueeze(0), min=1e-4)
            loss = F.cross_entropy(logits, y_t[idx], weight=cls_w, label_smoothing=0.05)
            # Mild SupCon term on Pre embedding
            yb = y_t[idx]
            eye = torch.eye(len(yb), device=self.device)
            pos = (yb.unsqueeze(1) == yb.unsqueeze(0)).float() * (1.0 - eye)
            has_pos = pos.sum(dim=1) > 0
            if has_pos.any():
                sim = (z @ z.T) / 0.15 - 1e9 * eye
                l_sc = -(pos[has_pos] * F.log_softmax(sim[has_pos], dim=1)).sum(dim=1) / pos[has_pos].sum(dim=1)
                loss = loss + 0.25 * l_sc.mean()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 2.0)
            opt.step()
            sched.step()
        self.backbone.eval()
        self.head.eval()
        return self

    def clone_with_latent_adapter(self, cal_pre_items: list[dict], cal_post_cal_items: list[dict], *,
                                  mode: str, steps: int = 60) -> 'DeepWaterfallClassifier':
        """Clone classifier keeping Pre backbone + classifier head 100% frozen; fit latent adapter strictly on C_p."""
        cloned = copy.deepcopy(self)
        if mode not in ('Visit-Paired', 'Dual-Paired') or not cal_pre_items:
            return cloned

        _set_seed(self.seed)
        cloned.backbone.eval()
        cloned.head.eval()
        for p in cloned.backbone.parameters():
            p.requires_grad_(False)
        for p in cloned.head.parameters():
            p.requires_grad_(False)

        visit_ad = ZeroInitResidualAdapter(64).to(cloned.device)
        tok_ad = ZeroInitResidualAdapter(64).to(cloned.device)
        params = list(visit_ad.parameters()) + (list(tok_ad.parameters()) if mode == 'Dual-Paired' else [])
        opt = torch.optim.AdamW(params, lr=1e-3, weight_decay=1e-3)

        pre_cf, pre_cm, pre_vv = cloned._to_tensors(cal_pre_items)
        post_cf, post_cm, post_vv = cloned._to_tensors(cal_post_cal_items)
        with torch.no_grad():
            z_pre_tgt, tok_pre_tgt = cloned.backbone(pre_cf, pre_cm, pre_vv)
        raw_cf_pre = torch.as_tensor(np.stack([it['conn_feat'] for it in cal_pre_items], axis=0), device=cloned.device)
        pairs = [it.get('pair_idx', np.zeros((0, 2), dtype=np.int16)) for it in cal_post_cal_items]

        n = len(cal_pre_items)
        bs = min(32, n)
        visit_ad.train()
        tok_ad.train()
        for _ in range(steps):
            idx = torch.arange(n, device=cloned.device) if n <= bs else torch.randperm(n, device=cloned.device)[:bs]
            with torch.no_grad():
                z_q, tok_q = cloned.backbone(post_cf[idx], post_cm[idx], post_vv[idx])
            opt.zero_grad(set_to_none=True)
            z_hat = visit_ad(z_q)
            zp = z_pre_tgt[idx]
            l_cos = (1.0 - (z_hat * zp).sum(dim=-1)).mean()
            sim = (z_hat @ zp.T) / 0.15
            lbl = torch.arange(len(idx), device=cloned.device)
            l_nce = 0.5 * (F.cross_entropy(sim, lbl) + F.cross_entropy(sim.T, lbl))
            loss = l_cos + 0.25 * l_nce
            if mode == 'Dual-Paired':
                tok_hat = tok_ad(tok_q)
                sub_pairs = [pairs[int(j)] for j in idx.cpu().tolist()]
                l_conn = _in_visit_conn_infonce(tok_pre_tgt[idx], tok_hat, sub_pairs, raw_cf_pre[idx])
                loss = loss + 0.35 * l_conn
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 2.0)
            opt.step()

        visit_ad.eval()
        cloned.adapter = visit_ad
        return cloned

    def predict_proba(self, items: list[dict]) -> np.ndarray:
        self.backbone.eval()
        self.head.eval()
        cf, cm, vv = self._to_tensors(items)
        with torch.no_grad():
            z, _ = self.backbone(cf, cm, vv)
            if self.adapter is not None:
                z = self.adapter(z)
            logits = self.logit_scale * self.head(z) / torch.clamp(self.head.weight.norm(dim=1).unsqueeze(0), min=1e-4)
            return torch.softmax(logits, dim=-1).cpu().numpy().astype(np.float64)
