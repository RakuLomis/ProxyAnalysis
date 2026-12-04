"""Connection-Waterfall Set-Transformer Encoder with Dual-Level Pre<->Post predictors."""
from __future__ import annotations

import torch
from torch import nn
from torch.nn import functional as F

from eval.proxytracer_ptt_v2plus.features_v2plus import INV_DIST_INDICES, SENS_DIST_INDICES

from . import D_AGG, D_CONN_INV, D_CONN_SENS


class WaterfallEncoder(nn.Module):
    """Perm-aware Masked Transformer over connection waterfall + visit aggregate/dist bottleneck."""

    def __init__(self, hidden: int = 64, n_layers: int = 2, nhead: int = 4, dropout: float = 0.15):
        super().__init__()
        self.hidden = hidden
        self.conn_inv_mlp = nn.Sequential(
            nn.Linear(D_CONN_INV, 64),
            nn.LayerNorm(64),
            nn.GELU(),
            nn.Linear(64, 48),
            nn.GELU(),
        )
        self.conn_sens_bn = nn.Sequential(
            nn.Dropout(0.25),
            nn.Linear(D_CONN_SENS, 8),
            nn.LayerNorm(8),
            nn.GELU(),
        )
        self.conn_proj = nn.Linear(48 + 8, hidden)
        enc_layer = nn.TransformerEncoderLayer(
            d_model=hidden,
            nhead=nhead,
            dim_feedforward=hidden * 2,
            dropout=dropout,
            activation='gelu',
            batch_first=True,
            norm_first=True,
        )
        self.transformer = nn.TransformerEncoder(enc_layer, num_layers=n_layers)
        self.attn_score = nn.Sequential(
            nn.Linear(hidden, 32),
            nn.Tanh(),
            nn.Linear(32, 1),
        )
        self.conn_out_proj = nn.Sequential(
            nn.Linear(hidden, hidden),
            nn.LayerNorm(hidden),
        )

        agg_in_dim = D_AGG + len(INV_DIST_INDICES)
        self.agg_inv_mlp = nn.Sequential(
            nn.Linear(agg_in_dim, 96),
            nn.LayerNorm(96),
            nn.GELU(),
            nn.Dropout(0.15),
            nn.Linear(96, 64),
            nn.GELU(),
        )
        self.dist_sens_bn = nn.Sequential(
            nn.Dropout(0.25),
            nn.Linear(len(SENS_DIST_INDICES), 16),
            nn.LayerNorm(16),
            nn.GELU(),
            nn.Linear(16, 12),
            nn.GELU(),
        )
        # Fusion: mean(64) + max(64) + attn(64) + agg_inv(64) + dist_sens(12) = 268
        self.visit_fusion = nn.Sequential(
            nn.Linear(hidden * 3 + 64 + 12, 128),
            nn.LayerNorm(128),
            nn.GELU(),
            nn.Dropout(0.15),
            nn.Linear(128, hidden),
        )

    def encode(self, side_batch: dict[str, torch.Tensor]) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        cf = side_batch['conn_feat']  # [B, C, 28]
        cm = side_batch['conn_mask']  # [B, C] bool
        inv_c = cf[..., :D_CONN_INV]
        sens_c = cf[..., D_CONN_INV:]
        tok_in = torch.cat([self.conn_inv_mlp(inv_c), self.conn_sens_bn(sens_c)], dim=-1)
        tok = self.conn_proj(tok_in)

        # Prevent empty all-padded attention crash
        safe_mask = cm.clone()
        empty = ~safe_mask.any(dim=1)
        if empty.any():
            safe_mask[empty, 0] = True
        tok = self.transformer(tok, src_key_padding_mask=~safe_mask)
        tok_z = F.normalize(self.conn_out_proj(tok), dim=-1, eps=1e-6)

        m_f = cm.unsqueeze(-1).float()
        mean_p = (tok * m_f).sum(dim=1) / torch.clamp(m_f.sum(dim=1), min=1.0)
        masked_for_max = tok.masked_fill(~safe_mask.unsqueeze(-1), -1e9)
        max_p = masked_for_max.max(dim=1).values
        max_p = torch.where(empty.unsqueeze(-1), torch.zeros_like(max_p), max_p)

        logits_a = self.attn_score(tok).squeeze(-1).masked_fill(~safe_mask, -1e9)
        w_a = torch.softmax(logits_a, dim=1)
        attn_p = (tok * w_a.unsqueeze(-1)).sum(dim=1)

        agg_vec = self.agg_inv_mlp(side_batch['agg_inv'])
        sens_vec = self.dist_sens_bn(side_batch['dist_sens'])
        raw_z = self.visit_fusion(torch.cat([mean_p, max_p, attn_p, agg_vec, sens_vec], dim=-1))
        z = F.normalize(raw_z, dim=-1, eps=1e-6)
        return z, tok_z, cm


class ResidualPredictor(nn.Module):
    """Zero-init residual predictor mapping target-post or source-pre into aligned metric space."""

    def __init__(self, dim: int = 64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(dim, dim),
            nn.LayerNorm(dim),
            nn.GELU(),
            nn.Linear(dim, dim),
        )
        nn.init.zeros_(self.net[-1].weight)
        nn.init.zeros_(self.net[-1].bias)

    def forward(self, z: torch.Tensor) -> torch.Tensor:
        return F.normalize(z + self.net(z), dim=-1, eps=1e-6)


class WaterfallTransferModel(nn.Module):
    """Complete Waterfall backbone + head + connection/visit predictors."""

    def __init__(self, num_classes: int, hidden: int = 64):
        super().__init__()
        self.encoder = WaterfallEncoder(hidden=hidden)
        self.conn_pred = ResidualPredictor(hidden)
        self.visit_pred = ResidualPredictor(hidden)
        self.head = nn.Linear(hidden, num_classes)

    def forward_post(self, side_batch: dict[str, torch.Tensor]) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        z, tok_z, cm = self.encoder.encode(side_batch)
        logits = self.head(z)
        return logits, z, tok_z

    def encode_pre_for_align(self, side_batch: dict[str, torch.Tensor]) -> tuple[torch.Tensor, torch.Tensor]:
        z_pre, tok_pre, _ = self.encoder.encode(side_batch)
        return self.visit_pred(z_pre), self.conn_pred(tok_pre)
