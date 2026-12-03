"""Anti-short-circuit Q5 fusion models: Directional PTT-Full + FRSequenceEncoder + RobustStatEncoder."""
from __future__ import annotations

import pandas  # noqa: F401 -- preserve certified native load order
import pyarrow  # noqa: F401
import torch
from torch import nn
from torch.nn import functional as F

from eval.proxytracer_ptt_full import field_codec, graphs
from eval.proxytracer_ptt_full.full_model import build_model
from eval.proxytracer_ptt_bn1.normalization import apply_fixed_statistics, validate_fixed_statistics
from eval.proxytracer_ptt_q3.model import _encoder_contract, encode_packet_repr
from eval.proxytracer_ptt_q4_f1_nr2.pooling import SegmentPlan

from .features_fr import FINE_CHANNELS, GLOBAL_DIM, MACRO_CHANNELS

VARIANTS = ('V0_fr', 'V1_ptt_stat', 'V2_ptt_fr', 'V3_ptt_fr_stat')


def _require(ok, message):
    if not bool(ok):
        raise ValueError('Q5 model: ' + message)


class FRSequenceEncoder(nn.Module):
    """Multi-resolution 1D-CNN + Masked Attention pooling over FR direction runs (64d)."""

    def __init__(self, out_dim=64):
        super().__init__()
        self.fine_conv1 = nn.Sequential(
            nn.Conv1d(FINE_CHANNELS, 48, kernel_size=5, padding=2),
            nn.GroupNorm(8, 48),
            nn.GELU(),
        )
        self.fine_conv2 = nn.Sequential(
            nn.Conv1d(48, 48, kernel_size=5, dilation=2, padding=4),
            nn.GroupNorm(8, 48),
            nn.GELU(),
        )
        self.fine_attn = nn.Conv1d(48, 1, kernel_size=1)
        self.macro_conv = nn.Sequential(
            nn.Conv1d(MACRO_CHANNELS, 32, kernel_size=3, padding=1),
            nn.GroupNorm(8, 32),
            nn.GELU(),
            nn.Conv1d(32, 32, kernel_size=3, padding=1),
            nn.GroupNorm(8, 32),
            nn.GELU(),
        )
        self.proj = nn.Sequential(
            nn.Linear(48 * 3 + 32 * 2 + GLOBAL_DIM, 128),
            nn.LayerNorm(128),
            nn.GELU(),
            nn.Dropout(0.2),
            nn.Linear(128, out_dim),
            nn.LayerNorm(out_dim),
        )

    def forward(self, fine_seq, fine_mask, macro_seq, global_fr):
        _require(fine_seq.ndim == 3 and fine_seq.shape[-1] == FINE_CHANNELS, 'fine_seq shape')
        _require(fine_mask.shape == fine_seq.shape[:2] and fine_mask.dtype == torch.bool, 'fine_mask shape')
        mask_f = fine_mask.to(fine_seq.dtype).unsqueeze(1)  # (B, 1, L)
        x_in = fine_seq.transpose(1, 2) * mask_f
        x_fine = self.fine_conv1(x_in) * mask_f
        x_fine = self.fine_conv2(x_fine) * mask_f

        denom = mask_f.sum(dim=-1).clamp_min(1.0)
        fine_mean = x_fine.sum(dim=-1) / denom
        fine_max = x_fine.masked_fill(~fine_mask.unsqueeze(1), -1e9).max(dim=-1).values
        # Guard edge case if mask is empty
        has_any = fine_mask.any(dim=-1, keepdim=True)
        fine_max = torch.where(has_any, fine_max, torch.zeros_like(fine_max))

        attn_logits = self.fine_attn(x_fine).squeeze(1)  # (B, L)
        attn_logits = attn_logits.masked_fill(~fine_mask, -1e9)
        attn_w = F.softmax(attn_logits, dim=-1).unsqueeze(1) * mask_f
        fine_attn = (x_fine * attn_w).sum(dim=-1)

        x_macro = self.macro_conv(macro_seq.transpose(1, 2))
        macro_mean = x_macro.mean(dim=-1)
        macro_max = x_macro.max(dim=-1).values

        fused = torch.cat([fine_mean, fine_max, fine_attn, macro_mean, macro_max, global_fr], dim=-1)
        return self.proj(fused)


class DirectionalPTTAdapter(nn.Module):
    """Add direction embedding + [all, up, down] pooling on top of 128d PTT packet repr."""

    def __init__(self, dim=128):
        super().__init__()
        self.dir_emb = nn.Embedding(2, dim)
        nn.init.zeros_(self.dir_emb.weight)
        self.dir_proj = nn.Sequential(
            nn.Linear(dim * 3, dim),
            nn.LayerNorm(dim),
            nn.LeakyReLU(),
        )
        self.out_norm = nn.LayerNorm(dim)

    def forward_packet_direction(self, packet_repr, direction_idx):
        return packet_repr + self.dir_emb(direction_idx)

    def combine_pooled(self, h_all, h_up, h_down):
        return self.out_norm(h_all + self.dir_proj(torch.cat([h_all, h_up, h_down], dim=-1)))


class RobustStatEncoder(nn.Module):
    """Normalized bottleneck encoder for robust-scaled STAT178."""

    def __init__(self, in_dim=178, out_dim=64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, out_dim),
            nn.LayerNorm(out_dim),
            nn.LeakyReLU(),
        )

    def forward(self, x):
        return self.net(x)


class Q5FusionModel(nn.Module):
    """Shortcut-free modular fusion architecture supporting V0..V3 ablations."""

    def __init__(self, variant, num_classes, *, ptt_backbone=None, seed=20261112):
        super().__init__()
        _require(variant in VARIANTS, f'unknown variant: {variant}')
        self.variant = variant
        self.num_classes = int(num_classes)
        self.use_ptt = variant in ('V1_ptt_stat', 'V2_ptt_fr', 'V3_ptt_fr_stat')
        self.use_fr = variant in ('V0_fr', 'V2_ptt_fr', 'V3_ptt_fr_stat')
        self.use_stat = variant in ('V1_ptt_stat', 'V3_ptt_fr_stat')

        if self.use_ptt:
            _require(ptt_backbone is not None, 'PTT backbone required for variant ' + variant)
            self.ptt_backbone = ptt_backbone
            with torch.random.fork_rng(devices=[]):
                torch.random.default_generator.manual_seed(int(seed) + 11113)
                self.dir_adapter = DirectionalPTTAdapter(128)
        else:
            self.ptt_backbone = None
            self.dir_adapter = None

        if self.use_fr:
            with torch.random.fork_rng(devices=[]):
                torch.random.default_generator.manual_seed(int(seed) + 22229)
                self.fr_encoder = FRSequenceEncoder(64)
        else:
            self.fr_encoder = None

        if self.use_stat:
            with torch.random.fork_rng(devices=[]):
                torch.random.default_generator.manual_seed(int(seed) + 33331)
                self.stat_encoder = RobustStatEncoder(178, 64)
        else:
            self.stat_encoder = None

        self.fusion_dim = (128 if self.use_ptt else 0) + (64 if self.use_fr else 0) + (64 if self.use_stat else 0)
        self.reset_head(seed)

    def reset_head(self, seed):
        device = next(self.parameters()).device
        with torch.random.fork_rng(devices=[]):
            torch.random.default_generator.manual_seed(int(seed) + 44449)
            self.head = nn.Sequential(
                nn.LayerNorm(self.fusion_dim),
                nn.Linear(self.fusion_dim, 256),
                nn.LeakyReLU(),
                nn.Dropout(0.3),
                nn.Linear(256, self.num_classes),
            ).to(device=device, dtype=torch.float32)
        return self.head

    def backbone_parameters(self):
        params = []
        if self.ptt_backbone is not None:
            for name, p in self.ptt_backbone.named_parameters():
                if not name.startswith('aggregator.'):
                    params.append(p)
        for mod in (self.dir_adapter, self.fr_encoder, self.stat_encoder):
            if mod is not None:
                params.extend(mod.parameters())
        return params

    def fuse(self, h_ptt=None, fr_inputs=None, stat_inputs=None):
        parts = []
        h_fr = None
        if self.use_ptt:
            _require(h_ptt is not None, 'missing h_ptt')
            parts.append(h_ptt)
        if self.use_fr:
            _require(fr_inputs is not None, 'missing fr_inputs')
            h_fr = self.fr_encoder(
                fr_inputs['fine_seq'],
                fr_inputs['fine_mask'],
                fr_inputs['macro_seq'],
                fr_inputs['global_fr'],
            )
            parts.append(h_fr)
        if self.use_stat:
            _require(stat_inputs is not None, 'missing stat_inputs')
            parts.append(self.stat_encoder(stat_inputs))
        z = torch.cat(parts, dim=-1) if len(parts) > 1 else parts[0]
        return z, h_fr

    def classify(self, fusion_repr):
        return self.head(fusion_repr)


class ConsistencyTransport(nn.Module):
    """Stage A projector + zero-initialized residual predictor for pre->post consistency."""

    def __init__(self, fusion_dim, *, use_fr_aux=False):
        super().__init__()
        self.projector = nn.Sequential(nn.Linear(fusion_dim, 128), nn.ReLU(), nn.Linear(128, 64))
        self.residual = nn.Sequential(nn.Linear(64, 128), nn.ReLU(), nn.Linear(128, 64))
        nn.init.zeros_(self.residual[-1].weight)
        nn.init.zeros_(self.residual[-1].bias)

        self.use_fr_aux = bool(use_fr_aux)
        if self.use_fr_aux:
            self.fr_projector = nn.Sequential(nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 64))
            self.fr_residual = nn.Sequential(nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 64))
            nn.init.zeros_(self.fr_residual[-1].weight)
            nn.init.zeros_(self.fr_residual[-1].bias)
        else:
            self.fr_projector = None
            self.fr_residual = None

    def forward_main(self, z_query, z_key, *, apply_residual=True):
        q_proj = self.projector(z_query)
        k_proj = self.projector(z_key)
        if apply_residual:
            delta = self.residual(q_proj)
            return q_proj + delta, k_proj, q_proj, delta
        return q_proj, k_proj, q_proj, None

    def forward_fr(self, h_fr_query, h_fr_key, *, apply_residual=True):
        _require(self.use_fr_aux, 'fr_aux not enabled')
        q_proj = self.fr_projector(h_fr_query)
        k_proj = self.fr_projector(h_fr_key)
        if apply_residual:
            delta = self.fr_residual(q_proj)
            return q_proj + delta, k_proj, q_proj, delta
        return q_proj, k_proj, q_proj, None


def encode_chunk_from_precompacted(ptt_backbone, chunk, ssl_mask_chunk=None):
    """Exact equivalent of eval.proxytracer_ptt_q3.model.encode_packet_repr using precompacted Data."""
    _encoder_contract(ptt_backbone)
    device = next(ptt_backbone.parameters()).device
    presence = chunk['presence']
    batch_size = chunk['batch_size']
    embeddings = []
    for index, name in enumerate(ptt_backbone.gnn_expert_names):
        data = chunk['expert_data'][name]
        if data is not None:
            physical, active = chunk['expert_physical'][name]
            if ssl_mask_chunk is not None:
                masks = [ssl_mask_chunk[f][active] for f in physical]
                data.ssl_field_mask = torch.stack(masks, 1)
                data.ssl_field_mask_names = physical
            elif hasattr(data, 'ssl_field_mask'):
                delattr(data, 'ssl_field_mask')
                delattr(data, 'ssl_field_mask_names')
            sub, _ = ptt_backbone.experts[name](data)
            if active.numel() < batch_size:
                embedding = ptt_backbone._zero_embedding(batch_size, device)
                embedding.index_copy_(0, active, sub)
            else:
                embedding = sub
        else:
            embedding = ptt_backbone._zero_embedding(batch_size, device)
        embeddings.append(embedding * presence[:, index].unsqueeze(-1))
    expert_weights = torch.sigmoid(ptt_backbone.gating_network(torch.cat(embeddings, dim=1))) * presence
    representation = torch.sum(torch.stack(embeddings, dim=1) * expert_weights.unsqueeze(-1), dim=1)
    return representation


def pool_ptt_directional(model, precompacted, ssl_field_mask=None):
    """Pool directional PTT visit representation [all, up, down] -> 128d using ordered FP64 sums."""
    plan = precompacted['plan']
    pool_all = plan.accumulator()
    pool_up = plan.accumulator()
    pool_down = plan.accumulator()
    for chunk in precompacted['chunks']:
        s, e = chunk['start'], chunk['stop']
        mask_chunk = None if ssl_field_mask is None else {k: v[s:e] for k, v in ssl_field_mask.items()}
        pkt = encode_chunk_from_precompacted(model.ptt_backbone, chunk, mask_chunk)
        pkt_dir = model.dir_adapter.forward_packet_direction(pkt, chunk['direction_idx'])
        pool_all.add(pkt_dir, chunk['w_all'], s, e)
        pool_up.add(pkt_dir, chunk['w_up'], s, e)
        pool_down.add(pkt_dir, chunk['w_down'], s, e)
    return model.dir_adapter.combine_pooled(pool_all.finish(), pool_up.finish(), pool_down.finish())


def build_q5_model(variant, num_classes, codec, bn_stats, tmp_dir, *, seed=20261112, device='cuda:0'):
    """Build Q5FusionModel with FixedPopulationBatchNorm1d when PTT is enabled."""
    device = torch.device(device)
    _require(torch.cuda.is_available() and device.type == 'cuda', 'CUDA required')
    ptt_backbone = None
    if variant in ('V1_ptt_stat', 'V2_ptt_fr', 'V3_ptt_fr_stat'):
        cfg, vocab = field_codec.write_model_files(codec, tmp_dir)
        with torch.random.fork_rng(devices=[device]):
            torch.random.default_generator.manual_seed(int(seed))
            ptt_backbone = build_model(cfg, vocab, graphs.build_graphs(), num_classes, device=str(device))
        # Freeze unused upstream classifier head on ptt_backbone permanently
        ptt_backbone.aggregator.requires_grad_(False)
        apply_fixed_statistics(ptt_backbone, bn_stats, freeze_affine=False)
        validate_fixed_statistics(ptt_backbone, bn_stats)
    model = Q5FusionModel(variant, num_classes, ptt_backbone=ptt_backbone, seed=seed).to(device=device, dtype=torch.float32)
    return model
