"""Unit tests for ProxyTracer-V2+ multi-domain / multi-URL expansion."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import pandas  # noqa: F401
import pyarrow.parquet as pq
import numpy as np
import pytest
import torch

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src'))

from eval.proxytracer_ptt_full.schedules import ReadCapability
from eval.proxytracer_ptt_v2plus_expand.data import ExpandedV2PlusStore, build_flexible_donor
from eval.proxytracer_ptt_v2plus_expand.prepare_cache import extract_single_visit_side
from eval.proxytracer_ptt_v2plus_expand.trainer_expand import (
    _expand_stage_b_schedule,
    load_ckpt_gz,
    save_ckpt_gz,
)


def test_single_pass_extractor_matches_sealed_content_bit_for_bit():
    sid = '00c0f349-34b0-4e35-8dd3-854d8f371763'
    p0 = json.loads((ROOT / 'outputs/proxytracer-ptt-full/run-01/p0/inventory.json').read_text(encoding='utf-8'))
    row = next(r for r in p0['visits'] if r['session_id'] == sid)
    cap = p0['captures'][sid]
    rel = (Path(cap['post']['path']).relative_to('Datasets/extend').parent.parent / 'manifest.json').as_posix()

    ext = extract_single_visit_side(rel, sid, row['protocol'], 'post')

    cert_sel = json.loads(
        (ROOT / f'outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/cache/{sid}/post/selected.json').read_text(encoding='utf-8')
    )['records']
    assert [(r['ordinal'], r['direction'], r['values']) for r in ext['selected']['records']] == [
        (r['ordinal'], r['direction'], r['values']) for r in cert_sel
    ]

    wev = pq.read_table(ROOT / f'outputs/extend-calibration-20260930/run-01/extraction-03/sessions/{sid}/post-W-events.parquet')
    assert ext['n_pos_events'] == wev.num_rows
    from eval.proxytracer_baseline import features as stat_features
    ref178 = stat_features.from_arrays(
        wev['timestamp_ns'].to_numpy(),
        wev['raw_packet_ordinal'].to_numpy(),
        wev['direction'].to_numpy(),
        wev['payload_bytes'].to_numpy(),
    )
    assert np.allclose(ext['v2p']['raw178'], ref178, rtol=0.0, atol=1e-12)


def test_build_flexible_donor_and_schedule():
    rows_url = [
        {'content_id': 'u1', 'domain': 'd1', 'repetition': 3, 'session_id': 's1'},
        {'content_id': 'u1', 'domain': 'd1', 'repetition': 4, 'session_id': 's2'},
        {'content_id': 'u2', 'domain': 'd2', 'repetition': 3, 'session_id': 's3'},
        {'content_id': 'u2', 'domain': 'd2', 'repetition': 4, 'session_id': 's4'},
    ]
    d_url = build_flexible_donor(rows_url, mode='url')
    assert d_url == [1, 0, 3, 2]

    rows_dom_singleton = [
        {'content_id': 'u1', 'domain': 'd1', 'repetition': 1, 'session_id': 'a'},
        {'content_id': 'u2', 'domain': 'd1', 'repetition': 1, 'session_id': 'b'},
        {'content_id': 'u3', 'domain': 'd2', 'repetition': 1, 'session_id': 'c'},
    ]
    d_ds = build_flexible_donor(rows_dom_singleton, mode='domain_or_self')
    assert d_ds == [1, 0, 2]
    with pytest.raises(ValueError):
        build_flexible_donor(rows_dom_singleton, mode='domain')

    # Small batch (<=45) and multi-rep batch (>45)
    sch14 = _expand_stage_b_schedule(
        [{'repetition': 3, 'domain': f'd{i}', 'content_id': f'u{i}'} for i in range(14)], seed=1, epochs=3
    )
    assert len(sch14) == 3 and all(b['mass_multiplier'] == 1.0 and len(b['indices']) == 14 for b in sch14)

    rows78 = [
        {'repetition': rep, 'domain': f'd{i % 14}', 'content_id': f'u{i}'}
        for rep in (3, 4) for i in range(39)
    ]
    sch78 = _expand_stage_b_schedule(rows78, seed=2, epochs=2)
    assert len(sch78) == 4 and all(b['mass_multiplier'] == 2.0 and len(b['indices']) == 39 for b in sch78)


def test_store_hygiene_and_fp16_gzip_checkpoint(tmp_path):
    ckpt_path = tmp_path / 'sample.pt.gz'
    payload = dict(
        variant='V2Plus',
        backbone_state={
            'w': torch.randn(16, 16, dtype=torch.float32),
            'norm.running_mean': torch.tensor([1.2345], dtype=torch.float32),
            'cnt': torch.tensor(5, dtype=torch.int64),
        },
    )
    nbytes = save_ckpt_gz(ckpt_path, payload)
    assert nbytes > 0 and nbytes < 4096
    loaded = load_ckpt_gz(ckpt_path)
    assert loaded['variant'] == 'V2Plus'
    assert loaded['backbone_state']['w'].dtype == torch.float16
    assert loaded['backbone_state']['norm.running_mean'].dtype == torch.float32
    assert torch.equal(loaded['backbone_state']['norm.running_mean'], payload['backbone_state']['norm.running_mean'])
    assert loaded['backbone_state']['cnt'].dtype == torch.int64

    inv_path = ROOT / 'outputs/proxytracer-ptt-full/v2plus-expand/cache/inventory.json'
    if inv_path.exists():
        store = ExpandedV2PlusStore(inv_path)
        det_rep2 = next(v for v in store.expand_visits if v['cohort'] == 'detailed' and v['repetition'] == 2)
        cap_tr = ReadCapability('Full-P', (det_rep2['session_id'],), (), (), models_sealed=False)
        with pytest.raises(ValueError):
            store.get_v2plus_features(det_rep2['session_id'], 'pre', cap_tr, 'B', 'train', 'target_train')
        cap_te = ReadCapability('Full-SUP', (), (), (det_rep2['session_id'],), models_sealed=False)
        with pytest.raises(ValueError):
            store.get_ptt(det_rep2['session_id'], 'post', cap_te, 'B', 'test', 'target_test')
