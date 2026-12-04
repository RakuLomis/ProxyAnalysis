"""Unit tests for clean waterfall features, calibrators, 3 classifiers, and hard anti-leakage guards."""
from __future__ import annotations

import pandas  # noqa: F401
import pyarrow.parquet  # noqa: F401
import numpy as np
import pytest
import torch

from eval.proxytracer_ptt_v2plus_expand import DIRECT_DOMAINS_DETAILED

from . import D_CONN, D_VISIT_VEC, MAX_CONNS
from .calibrators import CALIB_MODES, PostToPreCalibrator
from .data import AuditedCalibStore, CALIB_INVENTORY_PATH
from .features_calib import rebuild_clean_waterfall
from .models import DeepWaterfallClassifier, ExtraTreesWFClassifier, LinearLRClassifier


def _fake_item(rng: np.random.Generator, shift: float = 0.0, n_c: int = 8) -> dict:
    cf = np.zeros((MAX_CONNS, D_CONN), dtype=np.float32)
    cm = np.zeros(MAX_CONNS, dtype=bool)
    cm[:n_c] = True
    cf[:n_c, 0] = rng.uniform(4.0, 8.0, size=n_c) + shift
    cf[:n_c, 1] = rng.uniform(6.0, 12.0, size=n_c) + shift
    cf[:n_c, 6] = np.sort(rng.uniform(0.0, 5.0, size=n_c))
    cf[:n_c, 8] = rng.uniform(0.5, 4.0, size=n_c)
    cf[:n_c, 10] = rng.uniform(0.7, 3.0, size=n_c)
    cf_clean, vv = rebuild_clean_waterfall(cf, cm)
    return dict(conn_feat=cf_clean, conn_mask=cm, visit_vec=vv)


def test_calibrators_and_three_classifiers_smoke():
    rng = np.random.default_rng(7)
    r_pre, y = [], []
    for cls_i in range(3):
        for _ in range(6):
            r_pre.append(_fake_item(rng, shift=float(cls_i)))
            y.append(cls_i)
    y_arr = np.asarray(y, dtype=np.int64)

    cal_pairs = []
    for cls_i in range(3):
        pre = _fake_item(rng, shift=float(cls_i))
        post = dict(conn_feat=pre['conn_feat'].copy(), conn_mask=pre['conn_mask'].copy())
        post['conn_feat'][post['conn_mask'], :2] += 0.6
        cf_q, vv_q = rebuild_clean_waterfall(post['conn_feat'], post['conn_mask'])
        pairs = np.stack([np.arange(8), np.arange(8)], axis=-1).astype(np.int16)
        cal_pairs.append(dict(
            conn_feat_pre=pre['conn_feat'], conn_mask_pre=pre['conn_mask'], visit_vec_pre=pre['visit_vec'],
            conn_feat_post=cf_q, conn_mask_post=post['conn_mask'], visit_vec_post=vv_q, pair_idx=pairs,
        ))

    lr = LinearLRClassifier(3).fit(r_pre, y_arr)
    et = ExtraTreesWFClassifier(3).fit(r_pre, y_arr)
    dp = DeepWaterfallClassifier(3, device='cpu').fit(r_pre, y_arr, steps=10, batch_size=8)

    for mode in CALIB_MODES:
        cal = PostToPreCalibrator(mode).fit(cal_pairs, r_pre_sample=r_pre)
        te_items = cal.transform_batch(cal_pairs[:2], side_prefix='_post')
        assert len(te_items) == 2 and te_items[0]['visit_vec'].shape == (D_VISIT_VEC,)
        for clf in (lr, et, dp):
            p = clf.predict_proba(te_items)
            assert p.shape == (2, 3) and np.allclose(p.sum(axis=1), 1.0, atol=1e-4)

    pre_cal_items = [dict(conn_feat=p['conn_feat_pre'], conn_mask=p['conn_mask_pre'], visit_vec=p['visit_vec_pre']) for p in cal_pairs]
    post_cal_items = PostToPreCalibrator('Dual-Paired').fit(cal_pairs).transform_batch(cal_pairs, side_prefix='_post')
    dp_adapt = dp.clone_with_latent_adapter(pre_cal_items, post_cal_items, mode='Dual-Paired', steps=6)
    p2 = dp_adapt.predict_proba(post_cal_items)
    assert p2.shape == (3, 3) and np.all(np.isfinite(p2))


def test_store_hard_security_guards():
    if not CALIB_INVENTORY_PATH.exists():
        pytest.skip('decoupled-calib inventory not yet generated')
    store = AuditedCalibStore()
    new9 = {v['domain'] for v in store.pilot_inv['visits'] if v['cohort'] == 'detailed'} - {v['domain'] for v in store.content_visits}
    det_new_rep3 = next(v for v in store.pilot_inv['visits'] if v['cohort'] == 'detailed' and v['domain'] in new9 and v['repetition'] == 3)
    det_new_rep2 = next(v for v in store.pilot_inv['visits'] if v['cohort'] == 'detailed' and v['domain'] in new9 and v['repetition'] == 2)

    with pytest.raises(ValueError, match='SECURITY'):
        store.get_calibration_pair(det_new_rep3['session_id'], forbidden_domains=new9)
    with pytest.raises(ValueError, match='SECURITY'):
        store.get_seen_post_train(det_new_rep3['session_id'], seen_domains={v['domain'] for v in store.content_visits})
    with pytest.raises(ValueError, match='SECURITY'):
        store.get_sealed_test_post(det_new_rep2['session_id'])
    with pytest.raises(ValueError, match='SECURITY'):
        store.get_registry_pre(det_new_rep2['session_id'])
    assert not (new9 & DIRECT_DOMAINS_DETAILED)
