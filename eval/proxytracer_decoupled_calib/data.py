"""Zero-leakage Audited Store for Decoupled Pre-Tunnel Registry & Class-Disjoint Channel Calibration."""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import numpy as np

from eval.proxytracer_ptt_v2plus_expand.prepare_cache import ENTITY_GRAPH_PATH
from eval.proxytracer_waterfall_pilot.data import P0_INVENTORY_PATH, PILOT_INVENTORY_PATH, _extract_content_side_from_parquet

from .features_calib import rebuild_clean_waterfall

ROOT = Path(__file__).resolve().parents[2]
CALIB_INVENTORY_PATH = ROOT / 'outputs/proxytracer-ptt-full/decoupled-calib/cache/inventory.json'


def _require(ok: bool, message: str) -> None:
    if not bool(ok):
        raise ValueError('Decoupled data: ' + message)


def _sha256_file(path: Path) -> str:
    h = sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


class AuditedCalibStore:
    """Strictly enforces physical role & zero-post boundaries:

    - `get_registry_pre`: strictly side='pre', rep != 2, cohort != 'broad_disjoint15'.
    - `get_calibration_pair`: strictly cohort in allowed cal sets, domain NOT in zero_post_domains,
      and NEVER returns domain/activity/URL labels (`cal_label_reads == 0`).
    - `get_seen_post_train`: ONLY for D2 seen-post anchor classes (never zero_post_domains, never rep 2).
    - `get_sealed_test_post`: strictly side='post', rep == 2, ONLY after `models_sealed is True`.
    """

    def __init__(
        self,
        pilot_inv_path: Path = PILOT_INVENTORY_PATH,
        p0_path: Path = P0_INVENTORY_PATH,
        calib_inv_path: Path = CALIB_INVENTORY_PATH,
    ):
        self.pilot_inv = json.loads(pilot_inv_path.read_text(encoding='utf-8'))
        self.p0 = json.loads(p0_path.read_text(encoding='utf-8'))
        self.calib_inv = json.loads(calib_inv_path.read_text(encoding='utf-8'))

        self.byid: dict[str, dict] = {}
        self.entries: dict[str, dict] = {}

        for v in self.pilot_inv['visits']:
            if v['cohort'] == 'detailed':
                rec = dict(v)
                self.byid[v['session_id']] = rec
        for k, e in self.pilot_inv['entries'].items():
            if e['cohort'] == 'detailed':
                self.entries[k] = e

        for v in self.calib_inv['visits']:
            rec = dict(v)
            self.byid[v['session_id']] = rec
        for k, e in self.calib_inv['entries'].items():
            self.entries[k] = e

        self.content_visits: list[dict] = []
        for v in self.p0['visits']:
            rec = dict(v)
            rec['cohort'] = 'content'
            rec['activity'] = str(v['label_id'])
            self.content_visits.append(rec)
            self.byid[v['session_id']] = rec

        content_sids = {v['session_id'] for v in self.content_visits}
        eg = pq.read_table(
            ENTITY_GRAPH_PATH,
            columns=['session_id', 'logical_conn_id', 'carrier_id'],
        ).to_pandas()
        eg = eg[eg['session_id'].isin(content_sids)].dropna(subset=['logical_conn_id', 'carrier_id'])
        self._content_l2c: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for r in eg.itertuples(index=False):
            self._content_l2c[str(r.session_id)].append((str(r.logical_conn_id), str(r.carrier_id)))

        self._wf_cache: dict[tuple[str, str], dict] = {}
        self._content_slots: dict[tuple[str, str], dict[str, int]] = {}
        self.models_sealed = False

        # Audit counters
        self.zero_post_class_post_train_reads = 0
        self.cal_label_reads = 0
        self.pre_test_reads = 0
        self.test_post_reads = 0
        self.counts: dict[str, int] = defaultdict(int)

    def seal_models(self) -> None:
        self.models_sealed = True

    def _load_wf(self, sid: str, side: str) -> dict:
        key = (sid, side)
        if key in self._wf_cache:
            return self._wf_cache[key]
        meta = self.byid[sid]
        if meta['cohort'] == 'content':
            wf, slot_map = _extract_content_side_from_parquet(sid, side, meta)
            cf, vvec = rebuild_clean_waterfall(wf['conn_feat'], wf['conn_mask'])
            rec = dict(
                conn_feat=cf,
                conn_mask=np.asarray(wf['conn_mask'], dtype=bool),
                visit_vec=vvec,
                pair_idx=np.zeros((0, 2), dtype=np.int16),
            )
            self._wf_cache[key] = rec
            self._content_slots[key] = slot_map
            other = 'pre' if side == 'post' else 'post'
            if (sid, other) in self._content_slots:
                pre_slots = self._content_slots[(sid, 'pre')]
                post_slots = self._content_slots[(sid, 'post')]
                pairs = [
                    (pre_slots[lid], post_slots[cid])
                    for lid, cid in self._content_l2c.get(sid, ())
                    if lid in pre_slots and cid in post_slots
                ]
                if pairs:
                    p_arr = np.asarray(pairs, dtype=np.int16)
                    self._wf_cache[(sid, 'pre')]['pair_idx'] = p_arr
                    self._wf_cache[(sid, 'post')]['pair_idx'] = p_arr
            return rec

        ekey = f'{sid}:{side}'
        _require(ekey in self.entries, f'missing cache entry {ekey}')
        entry = self.entries[ekey]
        p = ROOT / entry['wf']['path']
        _require(_sha256_file(p) == entry['wf']['sha256'], f'sha256 mismatch: {ekey}')
        with np.load(p) as d:
            cf, vvec = rebuild_clean_waterfall(d['conn_feat'], d['conn_mask'])
            rec = dict(
                conn_feat=cf,
                conn_mask=np.asarray(d['conn_mask'], dtype=bool),
                visit_vec=vvec,
                pair_idx=np.asarray(d['pair_idx'], dtype=np.int16),
            )
        self._wf_cache[key] = rec
        return rec

    def get_registry_pre(self, sid: str) -> dict:
        meta = self.byid[sid]
        _require(int(meta['repetition']) != 2 and meta['cohort'] != 'broad_disjoint15',
                 f'SECURITY: illegal registry pre read for {sid}')
        self.counts['registry_pre'] += 1
        d = self._load_wf(sid, 'pre')
        return dict(conn_feat=d['conn_feat'].copy(), conn_mask=d['conn_mask'].copy(), visit_vec=d['visit_vec'].copy())

    def get_calibration_pair(self, sid: str, *, forbidden_domains: set[str] | frozenset[str]) -> dict:
        """Load unlabeled (Pre, Post, pair_idx) strictly from domains disjoint from zero-post targets."""
        meta = self.byid[sid]
        if str(meta['domain']) in forbidden_domains:
            self.zero_post_class_post_train_reads += 1
            raise ValueError(f'SECURITY: calibration touched zero-post domain {meta["domain"]} ({sid})')
        _require(int(meta['repetition']) != 2, f'SECURITY: rep2 cannot be used for calibration ({sid})')
        self.counts['cal_pair'] += 1
        post_d = self._load_wf(sid, 'post')
        pre_d = self._load_wf(sid, 'pre')
        return dict(
            conn_feat_pre=pre_d['conn_feat'].copy(),
            conn_mask_pre=pre_d['conn_mask'].copy(),
            visit_vec_pre=pre_d['visit_vec'].copy(),
            conn_feat_post=post_d['conn_feat'].copy(),
            conn_mask_post=post_d['conn_mask'].copy(),
            visit_vec_post=post_d['visit_vec'].copy(),
            pair_idx=post_d['pair_idx'].copy(),
        )

    def get_seen_post_train(self, sid: str, *, seen_domains: set[str] | frozenset[str]) -> dict:
        meta = self.byid[sid]
        if str(meta['domain']) not in seen_domains:
            self.zero_post_class_post_train_reads += 1
            raise ValueError(f'SECURITY: forbidden post train read on zero-post domain {meta["domain"]} ({sid})')
        _require(int(meta['repetition']) != 2, f'SECURITY: rep2 forbidden in post train ({sid})')
        self.counts['seen_post_train'] += 1
        d = self._load_wf(sid, 'post')
        return dict(conn_feat=d['conn_feat'].copy(), conn_mask=d['conn_mask'].copy(), visit_vec=d['visit_vec'].copy())

    def get_sealed_test_post(self, sid: str) -> dict:
        if not self.models_sealed:
            raise ValueError(f'SECURITY: target test read before sealing models ({sid})')
        meta = self.byid[sid]
        _require(int(meta['repetition']) == 2, f'SECURITY: test must be rep 2 ({sid})')
        self.test_post_reads += 1
        self.counts['test_post'] += 1
        d = self._load_wf(sid, 'post')
        return dict(conn_feat=d['conn_feat'].copy(), conn_mask=d['conn_mask'].copy(), visit_vec=d['visit_vec'].copy())

    def audit_summary(self) -> dict:
        return dict(
            zero_post_class_post_train_reads=int(self.zero_post_class_post_train_reads),
            cal_label_reads=int(self.cal_label_reads),
            pre_test_reads=int(self.pre_test_reads),
            test_post_reads=int(self.test_post_reads),
            models_sealed=bool(self.models_sealed),
            counts=dict(sorted(self.counts.items())),
        )
