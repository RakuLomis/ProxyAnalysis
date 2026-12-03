"""Unit, numerical equivalence, and strict data-hygiene tests for Q5 FR ablation."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import numpy as np
import pytest
import torch

from eval.proxytracer_ptt_full import common as c, field_codec, graphs
from eval.proxytracer_ptt_full.full_model import build_model, canonical_batch
from eval.proxytracer_ptt_full.schedules import ReadCapability
from eval.proxytracer_ptt_q3.model import encode_packet_repr
from eval.proxytracer_ptt_bn1.normalization import apply_fixed_statistics, statistics_from_encoded_batches
from eval.proxytracer_ptt_bn1_p3.fit import assert_fixed_buffers, fixed_buffers

from eval.proxytracer_ptt_q5_fr_ablation.data import (
    AuditedRawStore,
    _encode_side_packets_to_gpu,
    build_group_donor,
    load_vless_rosters,
    precompact_microbatches,
)
from eval.proxytracer_ptt_q5_fr_ablation.features_fr import (
    extract_fr_representation_inputs,
    fit_fr_scaler,
    fit_robust_stat_scaler,
    transform_fr_records,
    transform_robust_stat,
)
from eval.proxytracer_ptt_q5_fr_ablation.model import (
    FRSequenceEncoder,
    build_q5_model,
    encode_chunk_from_precompacted,
)


def test_precompacted_ptt_exact_equivalence():
    """Pre-compacted PTT forward must match q3.encode_packet_repr up to 1e-6."""
    rosters = load_vless_rosters()
    store = AuditedRawStore(rosters)
    dom_scope = rosters['scopes']['S1-DOM-vless-1']
    train_ids = tuple(dom_scope['train'][:4])
    cap = ReadCapability('Full-SUP', train_ids)
    rows = [rosters['byid'][sid] for sid in train_ids]
    pkgs = [store.get_ptt(sid, 'post', cap, 'B', 'train') for sid in train_ids]

    codec = field_codec.fit({sid: pkg for sid, pkg in zip(train_ids, pkgs)}, list(train_ids))
    batches = []
    for sid, pkg in zip(train_ids, pkgs):
        v, p, o = field_codec.transform(pkg['records'], codec, device='cuda:0')
        batches.append((sid, dict(field_values=v, presence=p, observed=o)))
    bn_stats = statistics_from_encoded_batches(batches, codec, list(train_ids))

    with tempfile.TemporaryDirectory() as tmp:
        cfg, vocab = field_codec.write_model_files(codec, Path(tmp))
        torch.manual_seed(1234)
        model = build_model(cfg, vocab, graphs.build_graphs(), 5, device='cuda:0')
        apply_fixed_statistics(model, bn_stats)
        model.eval()

        enc = _encode_side_packets_to_gpu(pkgs, codec, torch.device('cuda:0'))
        precomp = precompact_microbatches(enc, model, microbatch=512)

        with torch.no_grad():
            out_precomp = torch.cat(
                [encode_chunk_from_precompacted(model, ch, None) for ch in precomp['chunks']], dim=0
            )
            ref_parts = []
            for ch in precomp['chunks']:
                s, e = ch['start'], ch['stop']
                batch = canonical_batch(
                    model,
                    {k: v[s:e] for k, v in enc['field_values'].items()},
                    enc['presence'][s:e],
                )
                ref_parts.append(encode_packet_repr(model, batch))
            out_ref = torch.cat(ref_parts, dim=0)

        max_diff = float((out_precomp - out_ref).abs().max().item())
        assert max_diff < 1e-6, f'precompacted mismatch: {max_diff}'


def test_robust_stat_scaler_tames_o1_outlier():
    """O1 length.all.p99=4194B (+288.03 SD under mean/std) must be bounded (<7.0) under RobustStatScaler."""
    q4_cache = c.ROOT / 'outputs/proxytracer-ptt-full/q4/run-01/stat-cache'
    train_raw = []
    for d in sorted(q4_cache.iterdir()):
        rp = d / 'post/raw.json'
        if rp.exists():
            train_raw.append(json.loads(rp.read_text('utf-8'))['raw178'])
    assert len(train_raw) == 90
    train_arr = np.asarray(train_raw, dtype=np.float64)
    scaler = fit_robust_stat_scaler(train_arr)

    # Construct test vector copying row 0 except setting length.all.p99 (idx 27) = 4194.0
    outlier = train_arr[:1].copy()
    outlier[0, 27] = 4194.0
    z_out = transform_robust_stat(outlier, scaler)
    assert np.isfinite(z_out).all()
    assert abs(float(z_out[0, 27])) < 7.0


def test_fr_sequence_extraction_and_mask_invariance():
    """FR extractor handles ordering, scaling, and padding invariance cleanly."""
    ts = np.array([1000, 3000, 2000, 5000, 8000, 9000], dtype=np.int64) * 1000
    ords = np.array([1, 3, 2, 4, 5, 6], dtype=np.int64)
    dirs = np.array([1, -1, 1, -1, 1, 1], dtype=np.int64)
    plen = np.array([100, 500, 200, 0, 300, 400], dtype=np.int64)  # packet ord 4 has 0 payload -> filtered
    rec = extract_fr_representation_inputs(ts, ords, dirs, plen)
    # Ordered positive packets: (ord1,+1,100), (ord2,+1,200), (ord3,-1,500), (ord5,+1,300), (ord6,+1,400) -> 3 FR runs!
    assert rec['n_runs'] == 3
    assert int(rec['fine_mask'].sum()) == 3
    assert rec['fine_seq'][0, 0] == 1.0 and rec['fine_seq'][1, 0] == -1.0 and rec['fine_seq'][2, 0] == 1.0

    scaler = fit_fr_scaler([rec, rec])
    scaled = transform_fr_records([rec], scaler)
    assert np.all(scaled['fine_seq'][0, ~scaled['fine_mask'][0]] == 0.0)

    # Verify FRSequenceEncoder ignores arbitrary values in masked padding positions
    enc = FRSequenceEncoder(64).cuda().eval()
    fs = torch.tensor(scaled['fine_seq']).cuda()
    fm = torch.tensor(scaled['fine_mask']).cuda()
    ms = torch.tensor(scaled['macro_seq']).cuda()
    gf = torch.tensor(scaled['global_fr']).cuda()

    fs_noisy = fs.clone()
    fs_noisy[:, 3:, :] = 99.0
    with torch.no_grad():
        y1 = enc(fs, fm, ms, gf)
        y2 = enc(fs_noisy, fm, ms, gf)
    assert float((y1 - y2).abs().max().item()) < 1e-6


def test_shortcut_removed_and_read_hygiene_enforced():
    """Verify no stat_direct attribute exists and pre reads are blocked on S/val/test."""
    rosters = load_vless_rosters()
    store = AuditedRawStore(rosters)
    dom_scope = rosters['scopes']['S1-DOM-vless-1']
    train_ids = tuple(dom_scope['train'][:4])
    val_ids = tuple(dom_scope['test'][:2])

    cap_sup = ReadCapability('Full-SUP', train_ids, val_ids)
    with pytest.raises(ValueError, match='pre is restricted|forbidden pre read'):
        store.get_ptt(train_ids[0], 'pre', cap_sup, 'B', 'train')

    cap_p = ReadCapability('Full-P', train_ids, val_ids)
    with pytest.raises(ValueError, match='pre is restricted|forbidden pre read'):
        store.get_w_features(val_ids[0], 'pre', cap_p, 'A', 'validation')

    # Verify build_q5_model has no stat_direct shortcut
    pkgs = [store.get_ptt(sid, 'post', cap_sup, 'B', 'train') for sid in train_ids]
    codec = field_codec.fit({sid: pkg for sid, pkg in zip(train_ids, pkgs)}, list(train_ids))
    batches = [(sid, dict(zip(('field_values', 'presence', 'observed'),
                             field_codec.transform(pkg['records'], codec, device='cuda:0'))))
               for sid, pkg in zip(train_ids, pkgs)]
    bn_stats = statistics_from_encoded_batches(batches, codec, list(train_ids))
    with tempfile.TemporaryDirectory() as tmp:
        for variant in ('V0_fr', 'V1_ptt_stat', 'V2_ptt_fr', 'V3_ptt_fr_stat'):
            m = build_q5_model(variant, 5, codec, bn_stats, Path(tmp) / variant)
            assert not hasattr(m, 'stat_direct')
            assert not any('stat_direct' in n for n, _ in m.named_parameters())


def test_group_donor_derangement():
    rows = [
        dict(content_id='u1', session_id='a1'),
        dict(content_id='u1', session_id='a2'),
        dict(content_id='u2', session_id='b1'),
        dict(content_id='u2', session_id='b2'),
        dict(content_id='u2', session_id='b3'),
    ]
    donor = build_group_donor(rows)
    assert donor == [1, 0, 3, 4, 2]
