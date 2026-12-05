"""Canonical View II (ForwardMuxWave) classifiers + Frozen-Head Wave Adapter + Unified Router."""
from __future__ import annotations

import copy

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import RobustScaler
import torch
from torch import nn
from torch.nn import functional as F

from eval.proxytracer_decoupled_calib.models import (
    ZeroInitResidualAdapter,
    _predict_full_probs,
    _set_seed,
)
from eval.proxytracer_mux_calib.models_mux import _byte_weighted_set_ot_loss

from . import D_WAVE_TOK, D_WAVE_VEC, MAX_WAVES


class WaveLinearLRClassifier:
    def __init__(self, num_classes: int, seed: int = 20261112, c_reg: float = 0.5):
        self.num_classes = num_classes
        self.scaler = RobustScaler()
        self.clf = LogisticRegression(C=c_reg, max_iter=1500, class_weight='balanced', random_state=seed)

    def fit(self, items: list[dict], y: np.ndarray) -> 'WaveLinearLRClassifier':
        x = np.stack([it['wave_vec'] for it in items], axis=0)
        xs = np.clip(self.scaler.fit_transform(x), -10.0, 10.0)
        self.clf.fit(xs, y)
        return self

    def predict_proba(self, items: list[dict]) -> np.ndarray:
        x = np.stack([it['wave_vec'] for it in items], axis=0)
        xs = np.clip(self.scaler.transform(x), -10.0, 10.0)
        return _predict_full_probs(self.clf, xs, self.num_classes)


class WaveExtraTreesClassifier:
    def __init__(self, num_classes: int, seed: int = 20261112):
        self.num_classes = num_classes
        self.scaler = RobustScaler()
        self.clf = ExtraTreesClassifier(
            n_estimators=400, max_features='sqrt', class_weight='balanced', random_state=seed, n_jobs=4,
        )

    def fit(self, items: list[dict], y: np.ndarray) -> 'WaveExtraTreesClassifier':
        x = np.stack([it['wave_vec'] for it in items], axis=0)
        xs = np.clip(self.scaler.fit_transform(x), -10.0, 10.0)
        self.clf.fit(xs, y)
        return self

    def predict_proba(self, items: list[dict]) -> np.ndarray:
        x = np.stack([it['wave_vec'] for it in items], axis=0)
        xs = np.clip(self.scaler.transform(x), -10.0, 10.0)
        return _predict_full_probs(self.clf, xs, self.num_classes)


class ForwardWaveBackbone(nn.Module):
    """Pre-LN Transformer over chronological downlink macro-waves [32, 12] + 84-d wave_vec."""

    def __init__(self, hidden: int = 64, nhead: int = 4, n_layers: int = 2):
        super().__init__()
        self.tok_in = nn.Sequential(
            nn.Linear(D_WAVE_TOK, 48),
            nn.LayerNorm(48),
            nn.GELU(),
            nn.Linear(48, hidden),
        )
        enc_layer = nn.TransformerEncoderLayer(
            d_model=hidden, nhead=nhead, dim_feedforward=hidden * 2,
            dropout=0.15, activation='gelu', batch_first=True, norm_first=True,
        )
        self.transformer = nn.TransformerEncoder(enc_layer, num_layers=n_layers)
        self.attn_score = nn.Sequential(nn.Linear(hidden, 32), nn.Tanh(), nn.Linear(32, 1))
        self.wave_mlp = nn.Sequential(
            nn.Linear(D_WAVE_VEC, 96),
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

    def forward(self, ws: torch.Tensor, wm: torch.Tensor, wv: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        tok = self.tok_in(ws)
        safe = wm.clone()
        empty = ~safe.any(dim=1)
        if empty.any():
            safe[empty, 0] = True
        tok = self.transformer(tok, src_key_padding_mask=~safe)
        tok_z = F.normalize(self.tok_norm(tok), dim=-1, eps=1e-6)

        mf = wm.unsqueeze(-1).float()
        mean_p = (tok * mf).sum(dim=1) / torch.clamp(mf.sum(dim=1), min=1.0)
        max_p = tok.masked_fill(~safe.unsqueeze(-1), -1e9).max(dim=1).values
        max_p = torch.where(empty.unsqueeze(-1), torch.zeros_like(max_p), max_p)
        w_a = torch.softmax(self.attn_score(tok).squeeze(-1).masked_fill(~safe, -1e9), dim=1)
        attn_p = (tok * w_a.unsqueeze(-1)).sum(dim=1)

        wf = self.wave_mlp(wv)
        z = F.normalize(self.fusion(torch.cat([mean_p, max_p, attn_p, wf], dim=-1)), dim=-1, eps=1e-6)
        return z, tok_z


class DeepWaveTransformerClassifier:
    """ForwardMuxWave Transformer trained strictly on Pre; optional frozen-head latent adapter on C_p."""

    def __init__(self, num_classes: int, *, seed: int = 20261112, device: str = 'cuda:0'):
        self.num_classes = num_classes
        self.seed = seed
        self.device = torch.device(device)
        self.t_sc: dict = {}
        self.w_sc = RobustScaler()
        self.backbone = ForwardWaveBackbone().to(self.device)
        self.head = nn.Linear(64, num_classes).to(self.device)
        self.logit_scale = 12.0
        self.adapter: ZeroInitResidualAdapter | None = None

    def _fit_scalers(self, items: list[dict]) -> None:
        rows = np.concatenate([it['wave_seq'][it['wave_mask']] for it in items], axis=0)
        med = np.median(rows, axis=0).astype(np.float32)
        iqr = (np.quantile(rows, 0.75, axis=0) - np.quantile(rows, 0.25, axis=0)).astype(np.float32)
        std = np.std(rows, axis=0).astype(np.float32)
        scale = np.where(iqr > 1e-6, iqr, np.where(std > 1e-6, std, 1.0)).astype(np.float32)
        self.t_sc = dict(med=med, scale=scale)
        self.w_sc.fit(np.stack([it['wave_vec'] for it in items], axis=0))

    def _to_tensors(self, items: list[dict]) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        n = len(items)
        ws = np.zeros((n, MAX_WAVES, D_WAVE_TOK), dtype=np.float32)
        wm = np.zeros((n, MAX_WAVES), dtype=bool)
        wv = np.clip(self.w_sc.transform(np.stack([it['wave_vec'] for it in items], axis=0)), -10.0, 10.0).astype(np.float32)
        med, sc = self.t_sc['med'], self.t_sc['scale']
        for i, it in enumerate(items):
            m = it['wave_mask']
            wm[i] = m
            s = np.clip((it['wave_seq'] - med) / sc, -10.0, 10.0)
            s[~m] = 0.0
            ws[i] = s
        return (
            torch.as_tensor(ws, device=self.device),
            torch.as_tensor(wm, device=self.device),
            torch.as_tensor(wv, device=self.device),
        )

    def fit(self, items: list[dict], y: np.ndarray, *, steps: int = 160, batch_size: int = 64) -> 'DeepWaveTransformerClassifier':
        _set_seed(self.seed)
        self._fit_scalers(items)
        ws_all, wm_all, wv_all = self._to_tensors(items)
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
            z, _ = self.backbone(ws_all[idx], wm_all[idx], wv_all[idx])
            logits = self.logit_scale * self.head(z) / torch.clamp(self.head.weight.norm(dim=1).unsqueeze(0), min=1e-4)
            loss = F.cross_entropy(logits, y_t[idx], weight=cls_w, label_smoothing=0.05)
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

    def clone_with_wave_adapter(
        self,
        cal_pre_items: list[dict],
        cal_post_eq_items: list[dict],
        *,
        mode: str,
        steps: int = 60,
    ) -> 'DeepWaveTransformerClassifier':
        cloned = copy.deepcopy(self)
        if mode not in ('ForwardMux-PairedEq', 'ForwardMux-Shuffled') or not cal_pre_items:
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
        params = list(visit_ad.parameters()) + list(tok_ad.parameters())
        opt = torch.optim.AdamW(params, lr=1e-3, weight_decay=2e-3)

        pre_ws, pre_wm, pre_wv = cloned._to_tensors(cal_pre_items)
        post_ws, post_wm, post_wv = cloned._to_tensors(cal_post_eq_items)
        # Re-use col 0 (log1p dn bytes) wrapped in dummy 28-d slice col 2 for _byte_weighted_set_ot_loss
        n_cal = len(cal_pre_items)
        raw_pre_w = torch.zeros((n_cal, MAX_WAVES, 3), device=cloned.device)
        raw_post_w = torch.zeros((n_cal, MAX_WAVES, 3), device=cloned.device)
        raw_pre_w[:, :, 2] = torch.as_tensor(np.stack([it['wave_seq'][:, 0] for it in cal_pre_items]), device=cloned.device)
        raw_post_w[:, :, 2] = torch.as_tensor(np.stack([it['wave_seq'][:, 0] for it in cal_post_eq_items]), device=cloned.device)

        pre_perm = torch.arange(n_cal, device=cloned.device)
        if mode == 'ForwardMux-Shuffled':
            rng = np.random.default_rng(self.seed)
            pre_perm = torch.as_tensor(rng.permutation(n_cal), dtype=torch.long, device=cloned.device)

        with torch.no_grad():
            z_pre_tgt, tok_pre_tgt = cloned.backbone(pre_ws, pre_wm, pre_wv)

        bs = min(32, n_cal)
        visit_ad.train()
        tok_ad.train()
        for _ in range(steps):
            idx = torch.arange(n_cal, device=cloned.device) if n_cal <= bs else torch.randperm(n_cal, device=cloned.device)[:bs]
            p_idx = pre_perm[idx]
            with torch.no_grad():
                z_q, tok_q = cloned.backbone(post_ws[idx], post_wm[idx], post_wv[idx])
            opt.zero_grad(set_to_none=True)
            z_hat = visit_ad(z_q)
            zp = z_pre_tgt[p_idx]
            l_cos = (1.0 - (z_hat * zp).sum(dim=-1)).mean()
            sim = (z_hat @ zp.T) / 0.15
            lbl = torch.arange(len(idx), device=cloned.device)
            l_nce = 0.5 * (F.cross_entropy(sim, lbl) + F.cross_entropy(sim.T, lbl))
            tok_hat = tok_ad(tok_q)
            l_ot = _byte_weighted_set_ot_loss(
                tok_pre_tgt[p_idx], pre_wm[p_idx], raw_pre_w[p_idx],
                tok_hat, post_wm[idx], raw_post_w[idx],
            )
            loss = l_cos + 0.25 * l_nce + 0.35 * l_ot
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 2.0)
            opt.step()

        visit_ad.eval()
        cloned.adapter = visit_ad
        return cloned

    def predict_proba(self, items: list[dict]) -> np.ndarray:
        self.backbone.eval()
        self.head.eval()
        ws, wm, wv = self._to_tensors(items)
        with torch.no_grad():
            z, _ = self.backbone(ws, wm, wv)
            if self.adapter is not None:
                z = self.adapter(z)
            logits = self.logit_scale * self.head(z) / torch.clamp(self.head.weight.norm(dim=1).unsqueeze(0), min=1e-4)
            return torch.softmax(logits, dim=-1).cpu().numpy().astype(np.float64)
