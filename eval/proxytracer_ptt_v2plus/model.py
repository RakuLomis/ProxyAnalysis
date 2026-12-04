"""Shortcut-free V2Plus model: PTT_Dir128 + FRPlus64 + DistBottleneck64 + PrototypeResidualHead."""
from __future__ import annotations

import math

import pandas  # noqa: F401 -- preserve certified native load order
import pyarrow  # noqa: F401
import torch
from torch import nn
from torch.nn import functional as F

from eval.proxytracer_ptt_full import field_codec, graphs
from eval.proxytracer_ptt_full.full_model import build_model
from eval.proxytracer_ptt_bn1.normalization import apply_fixed_statistics, validate_fixed_statistics
from eval.proxytracer_ptt_q5_fr_ablation.model import DirectionalPTTAdapter

from .features_v2plus import DIST_DIM, HEAD_CHANNELS, MACRO_CHANNELS, POOL_CHANNELS

VARIANTS = ('V2Plus', 'FRPlus_only')


def _require(ok, message):
    if not bool(ok):
        raise ValueError('V2Plus model: ' + message)


def _masked_1d_branch(seq, mask, conv1, conv2, attn_layer):
    """Run masked Conv1d blocks + [mean, max, attn] pooling with strict zero-leak at masked positions."""
    mask_f = mask.to(seq.dtype).unsqueeze(1)  # (B, 1, L)
    x = conv1(seq.transpose(1, 2) * mask_f) * mask_f
    x = conv2(x) * mask_f
    denom = mask_f.sum(dim=-1).clamp_min(1.0)
    v_mean = x.sum(dim=-1) / denom
    has_any = mask.any(dim=-1, keepdim=True)
    v_max = x.masked_fill(~mask.unsqueeze(1), -1e9).max(dim=-1).values
    v_max = torch.where(has_any, v_max, torch.zeros_like(v_max))
    attn_logits = attn_layer(x).squeeze(1).masked_fill(~mask, -1e9)
    attn_w = F.softmax(attn_logits, dim=-1).unsqueeze(1) * mask_f
    v_attn = (x * attn_w).sum(dim=-1)
    return torch.cat([v_mean, v_max, v_attn], dim=-1)


class FRPlusSequenceEncoder(nn.Module):
    """Multi-scale Head-256 + anti-aliased Pool-256 + Macro-64 sequence encoder (64d)."""

    def __init__(self, out_dim=64):
        super().__init__()
        self.head_conv1 = nn.Sequential(nn.Conv1d(HEAD_CHANNELS, 48, kernel_size=5, padding=2), nn.GroupNorm(8, 48), nn.GELU())
        self.head_conv2 = nn.Sequential(nn.Conv1d(48, 48, kernel_size=5, dilation=2, padding=4), nn.GroupNorm(8, 48), nn.GELU())
        self.head_attn = nn.Conv1d(48, 1, kernel_size=1)

        self.pool_conv1 = nn.Sequential(nn.Conv1d(POOL_CHANNELS, 48, kernel_size=5, padding=2), nn.GroupNorm(8, 48), nn.GELU())
        self.pool_conv2 = nn.Sequential(nn.Conv1d(48, 48, kernel_size=5, dilation=2, padding=4), nn.GroupNorm(8, 48), nn.GELU())
        self.pool_attn = nn.Conv1d(48, 1, kernel_size=1)

        self.macro_conv = nn.Sequential(
            nn.Conv1d(MACRO_CHANNELS, 48, kernel_size=3, padding=1),
            nn.GroupNorm(8, 48),
            nn.GELU(),
            nn.Conv1d(48, 48, kernel_size=3, padding=1),
            nn.GroupNorm(8, 48),
            nn.GELU(),
        )
        # 48*3 (head) + 48*3 (pool) + 48*2 (macro) = 384
        self.proj = nn.Sequential(
            nn.Linear(384, 128),
            nn.LayerNorm(128),
            nn.GELU(),
            nn.Dropout(0.2),
            nn.Linear(128, out_dim),
            nn.LayerNorm(out_dim),
        )

    def forward(self, head_seq, head_mask, pool_seq, pool_mask, macro_seq):
        v_head = _masked_1d_branch(head_seq, head_mask, self.head_conv1, self.head_conv2, self.head_attn)
        v_pool = _masked_1d_branch(pool_seq, pool_mask, self.pool_conv1, self.pool_conv2, self.pool_attn)
        x_macro = self.macro_conv(macro_seq.transpose(1, 2))
        v_macro = torch.cat([x_macro.mean(dim=-1), x_macro.max(dim=-1).values], dim=-1)
        return self.proj(torch.cat([v_head, v_pool, v_macro], dim=-1))


class DistBottleneckEncoder(nn.Module):
    """Non-shortcut bottleneck encoder over robust-scaled 178-d distribution vector (64d)."""

    def __init__(self, in_dim=DIST_DIM, out_dim=64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, 128),
            nn.LayerNorm(128),
            nn.GELU(),
            nn.Dropout(0.2),
            nn.Linear(128, out_dim),
            nn.LayerNorm(out_dim),
        )

    def forward(self, dist_vec):
        return self.net(dist_vec)


class PrototypeResidualHead(nn.Module):
    """Normalized residual cosine/linear head initialized cleanly from weighted class prototypes."""

    def __init__(self, in_dim, num_classes, *, scale_init=8.0):
        super().__init__()
        self.in_norm = nn.LayerNorm(in_dim)
        self.adapter = nn.Sequential(
            nn.Linear(in_dim, in_dim),
            nn.GELU(),
            nn.Dropout(0.2),
            nn.Linear(in_dim, in_dim),
        )
        nn.init.zeros_(self.adapter[-1].weight)
        nn.init.zeros_(self.adapter[-1].bias)
        self.classifier = nn.Linear(in_dim, int(num_classes))
        self.raw_scale = nn.Parameter(torch.tensor(math.log(float(scale_init)), dtype=torch.float32))
        self.prototype_mode = True

    @torch.no_grad()
    def init_from_prototypes(self, z_tensor, y_tensor, mass_tensor, *, scale_init=8.0):
        """Initialize classifier rows as L2-normalized class prototypes on normalized LayerNorm features."""
        u = F.normalize(self.in_norm(z_tensor), dim=-1, eps=1e-8)
        k = self.classifier.out_features
        protos = []
        for c_idx in range(k):
            mask = y_tensor == c_idx
            _require(bool(mask.any()), f'empty prototype class {c_idx}')
            w = mass_tensor[mask].unsqueeze(-1)
            mu = (u[mask] * w).sum(dim=0) / w.sum().clamp_min(1e-12)
            protos.append(F.normalize(mu, dim=0, eps=1e-8))
        self.classifier.weight.copy_(torch.stack(protos, dim=0))
        self.classifier.bias.zero_()
        nn.init.zeros_(self.adapter[-1].weight)
        nn.init.zeros_(self.adapter[-1].bias)
        self.raw_scale.fill_(math.log(float(scale_init)))
        self.prototype_mode = True

    def forward(self, z):
        u = F.normalize(self.in_norm(z), dim=-1, eps=1e-8)
        h = F.normalize(u + self.adapter(u), dim=-1, eps=1e-8)
        scale = self.raw_scale.exp().clamp(1.0, 20.0)
        return self.classifier(h) * scale


class V2PlusModel(nn.Module):
    """Shortcut-free V2Plus fusion architecture (PTT_Dir128 + FRPlus64 + Dist64 = 256d, or FRPlus_only 128d)."""

    def __init__(self, variant, num_classes, *, ptt_backbone=None, seed=20261112):
        super().__init__()
        _require(variant in VARIANTS, f'unknown variant: {variant}')
        self.variant = variant
        self.num_classes = int(num_classes)
        self.use_ptt = (variant == 'V2Plus')
        self.use_fr = True
        self.use_stat = False  # No STAT178 legacy flag; uses self.dist_encoder cleanly

        if self.use_ptt:
            _require(ptt_backbone is not None, 'PTT backbone required for V2Plus')
            self.ptt_backbone = ptt_backbone
            with torch.random.fork_rng(devices=[]):
                torch.random.default_generator.manual_seed(int(seed) + 11113)
                self.dir_adapter = DirectionalPTTAdapter(128)
        else:
            self.ptt_backbone = None
            self.dir_adapter = None

        with torch.random.fork_rng(devices=[]):
            torch.random.default_generator.manual_seed(int(seed) + 22229)
            self.fr_encoder = FRPlusSequenceEncoder(64)

        with torch.random.fork_rng(devices=[]):
            torch.random.default_generator.manual_seed(int(seed) + 33331)
            self.dist_encoder = DistBottleneckEncoder(DIST_DIM, 64)

        self.fusion_dim = (128 if self.use_ptt else 0) + 64 + 64
        self.reset_head(seed)

    def reset_head(self, seed):
        device = next(self.parameters()).device
        with torch.random.fork_rng(devices=[]):
            torch.random.default_generator.manual_seed(int(seed) + 44449)
            self.head = PrototypeResidualHead(self.fusion_dim, self.num_classes, scale_init=8.0).to(
                device=device, dtype=torch.float32
            )
        return self.head

    def backbone_parameters(self):
        seen = set()
        params = []
        if self.ptt_backbone is not None:
            for name, p in self.ptt_backbone.named_parameters():
                if not name.startswith('aggregator.') and id(p) not in seen:
                    seen.add(id(p))
                    params.append(p)
        for mod in (self.dir_adapter, self.fr_encoder, self.dist_encoder):
            if mod is not None:
                for p in mod.parameters():
                    if id(p) not in seen:
                        seen.add(id(p))
                        params.append(p)
        return params

    def fuse(self, h_ptt=None, v2plus_inputs=None):
        _require(v2plus_inputs is not None, 'missing v2plus_inputs')
        h_fr = self.fr_encoder(
            v2plus_inputs['head_seq'],
            v2plus_inputs['head_mask'],
            v2plus_inputs['pool_seq'],
            v2plus_inputs['pool_mask'],
            v2plus_inputs['macro_seq'],
        )
        h_dist = self.dist_encoder(v2plus_inputs['dist_vec'])
        if self.use_ptt:
            _require(h_ptt is not None, 'missing h_ptt')
            z = torch.cat([h_ptt, h_fr, h_dist], dim=-1)
        else:
            z = torch.cat([h_fr, h_dist], dim=-1)
        return z, h_fr, h_dist

    def classify(self, fusion_repr):
        return self.head(fusion_repr)


class HybridConsistencyTransport(nn.Module):
    """Stage A projectors + zero-init P/G residual transports + SupCon projector."""

    def __init__(self, fusion_dim):
        super().__init__()
        self.main_proj = nn.Sequential(nn.Linear(fusion_dim, 128), nn.ReLU(), nn.Linear(128, 64))
        self.res_main_p = nn.Sequential(nn.Linear(64, 128), nn.ReLU(), nn.Linear(128, 64))
        self.res_main_g = nn.Sequential(nn.Linear(64, 128), nn.ReLU(), nn.Linear(128, 64))

        self.fr_proj = nn.Sequential(nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 64))
        self.res_fr_p = nn.Sequential(nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 64))
        self.res_fr_g = nn.Sequential(nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 64))

        self.dist_proj = nn.Sequential(nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 64))
        self.res_dist_p = nn.Sequential(nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 64))
        self.res_dist_g = nn.Sequential(nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 64))

        self.sup_proj = nn.Sequential(nn.Linear(fusion_dim, 128), nn.ReLU(), nn.Linear(128, 64))

        for res in (self.res_main_p, self.res_main_g, self.res_fr_p, self.res_fr_g, self.res_dist_p, self.res_dist_g):
            nn.init.zeros_(res[-1].weight)
            nn.init.zeros_(res[-1].bias)

    def _project_branch(self, proj, res, z_q, z_k, *, apply_residual=True):
        qp = proj(z_q)
        kp = proj(z_k)
        if apply_residual:
            delta = res(qp)
            return qp + delta, kp, qp, delta
        return qp, kp, qp, None

    def forward_main(self, z_q, z_k, *, mode='P', apply_residual=True):
        res = self.res_main_g if mode == 'G' else self.res_main_p
        return self._project_branch(self.main_proj, res, z_q, z_k, apply_residual=apply_residual)

    def forward_fr(self, h_q, h_k, *, mode='P', apply_residual=True):
        res = self.res_fr_g if mode == 'G' else self.res_fr_p
        return self._project_branch(self.fr_proj, res, h_q, h_k, apply_residual=apply_residual)

    def forward_dist(self, d_q, d_k, *, mode='P', apply_residual=True):
        res = self.res_dist_g if mode == 'G' else self.res_dist_p
        return self._project_branch(self.dist_proj, res, d_q, d_k, apply_residual=apply_residual)


def build_v2plus_model(variant, num_classes, codec, bn_stats, tmp_dir, *, seed=20261112, device='cuda:0'):
    """Build shortcut-free V2PlusModel with FixedPopulationBatchNorm1d when PTT is enabled."""
    dev = torch.device(device)
    _require(torch.cuda.is_available() and dev.type == 'cuda', 'CUDA required')
    ptt_backbone = None
    if variant == 'V2Plus':
        cfg, vocab = field_codec.write_model_files(codec, tmp_dir)
        with torch.random.fork_rng(devices=[dev]):
            torch.random.default_generator.manual_seed(int(seed))
            ptt_backbone = build_model(cfg, vocab, graphs.build_graphs(), num_classes, device=str(dev))
        ptt_backbone.aggregator.requires_grad_(False)
        apply_fixed_statistics(ptt_backbone, bn_stats, freeze_affine=False)
        validate_fixed_statistics(ptt_backbone, bn_stats)
    return V2PlusModel(variant, num_classes, ptt_backbone=ptt_backbone, seed=seed).to(device=dev, dtype=torch.float32)
