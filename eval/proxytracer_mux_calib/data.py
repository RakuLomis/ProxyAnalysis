"""Zero-leakage Audited Store for 6-Protocol Decoupled Mux Calibration."""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from . import MAX_CONNS

ROOT = Path(__file__).resolve().parents[2]
MUX_INVENTORY_PATH = ROOT / 'outputs/proxytracer-ptt-full/mux-calib/cache/inventory.json'


def _require(ok: bool, message: str) -> None:
    if not bool(ok):
        raise ValueError('Mux data: ' + message)


def _sha256_file(path: Path) -> str:
    h = sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


class AuditedMuxCalibStore:
    """Strictly enforces physical role & zero-post boundaries across all 6 protocols."""

    def __init__(self, inv_path: Path = MUX_INVENTORY_PATH):
        self.inv = json.loads(inv_path.read_text(encoding='utf-8'))
        self.visits: list[dict] = list(self.inv['visits'])
        self.byid: dict[str, dict] = {v['session_id']: dict(v) for v in self.visits}
        self.entries: dict[str, dict] = dict(self.inv['entries'])
        self._cache: dict[tuple[str, str], dict] = {}
        self.models_sealed = False

        self.zero_post_class_post_train_reads = 0
        self.cal_label_reads = 0
        self.pre_test_reads = 0
        self.test_post_reads = 0
        self.counts: dict[str, int] = defaultdict(int)

    def seal_models(self) -> None:
        self.models_sealed = True

    def _load(self, sid: str, side: str) -> dict:
        key = (sid, side)
        if key in self._cache:
            return self._cache[key]
        ekey = f'{sid}:{side}'
        _require(ekey in self.entries, f'missing cache entry {ekey}')
        entry = self.entries[ekey]
        p = ROOT / entry['file']['path']
        _require(_sha256_file(p) == entry['file']['sha256'], f'sha256 mismatch: {ekey}')
        with np.load(p) as d:
            if side == 'pre':
                rec = dict(
                    conn_feat=np.asarray(d['conn_feat'], dtype=np.float32),
                    conn_mask=np.asarray(d['conn_mask'], dtype=bool),
                    visit_vec=np.asarray(d['visit_vec'], dtype=np.float32),
                    pre_to_post_raw=np.asarray(d['pre_to_post_raw'], dtype=np.int16),
                    n_total_conns=int(d['n_total_conns']),
                )
            else:
                rec = dict(
                    conn_ptr=np.asarray(d['conn_ptr'], dtype=np.int32),
                    t_rel_ns=np.asarray(d['t_rel_ns'], dtype=np.int64),
                    ord_arr=np.asarray(d['ord_arr'], dtype=np.int32),
                    dir_arr=np.asarray(d['dir_arr'], dtype=np.int8),
                    bytes_arr=np.asarray(d['bytes_arr'], dtype=np.uint16),
                    burst_spec=np.asarray(d['burst_spec'], dtype=np.float32),
                    n_raw_carriers=int(d['n_raw_carriers']),
                )
        self._cache[key] = rec
        return rec

    def get_registry_pre(self, sid: str) -> dict:
        meta = self.byid[sid]
        if int(meta['repetition']) == 2 or meta['cohort'] != 'detailed':
            self.pre_test_reads += 1
            raise ValueError(f'SECURITY: illegal registry pre read for {sid}')
        self.counts['registry_pre'] += 1
        d = self._load(sid, 'pre')
        return dict(
            conn_feat=d['conn_feat'].copy(),
            conn_mask=d['conn_mask'].copy(),
            visit_vec=d['visit_vec'].copy(),
            n_total_conns=int(d['n_total_conns']),
        )

    def get_calibration_pair(self, sid: str, *, forbidden_domains: set[str] | frozenset[str]) -> dict:
        meta = self.byid[sid]
        if str(meta['domain']) in forbidden_domains:
            self.zero_post_class_post_train_reads += 1
            raise ValueError(f'SECURITY: calibration touched zero-post domain {meta["domain"]} ({sid})')
        _require(int(meta['repetition']) != 2, f'SECURITY: rep2 forbidden for calibration ({sid})')
        self.counts['cal_pair'] += 1
        pre_d = self._load(sid, 'pre')
        post_d = self._load(sid, 'post')
        return dict(
            conn_feat_pre=pre_d['conn_feat'].copy(),
            conn_mask_pre=pre_d['conn_mask'].copy(),
            visit_vec_pre=pre_d['visit_vec'].copy(),
            pre_to_post_raw=pre_d['pre_to_post_raw'].copy(),
            n_total_conns_pre=int(pre_d['n_total_conns']),
            conn_ptr_post=post_d['conn_ptr'].copy(),
            t_rel_ns_post=post_d['t_rel_ns'].copy(),
            ord_arr_post=post_d['ord_arr'].copy(),
            dir_arr_post=post_d['dir_arr'].copy(),
            bytes_arr_post=post_d['bytes_arr'].copy(),
            burst_spec_post=post_d['burst_spec'].copy(),
            n_raw_carriers_post=int(post_d['n_raw_carriers']),
        )

    def get_sealed_test_post(self, sid: str) -> dict:
        if not self.models_sealed:
            raise ValueError('SECURITY: cannot read test_post before seal_models()')
        meta = self.byid[sid]
        _require(int(meta['repetition']) == 2, f'SECURITY: test_post must be rep2 ({sid})')
        self.counts['test_post'] += 1
        self.test_post_reads += 1
        d = self._load(sid, 'post')
        return dict(
            conn_ptr=d['conn_ptr'].copy(),
            t_rel_ns=d['t_rel_ns'].copy(),
            ord_arr=d['ord_arr'].copy(),
            dir_arr=d['dir_arr'].copy(),
            bytes_arr=d['bytes_arr'].copy(),
            burst_spec=d['burst_spec'].copy(),
            n_raw_carriers=int(d['n_raw_carriers']),
        )

    def audit_summary(self) -> dict:
        return dict(
            zero_post_class_post_train_reads=int(self.zero_post_class_post_train_reads),
            cal_label_reads=int(self.cal_label_reads),
            pre_test_reads=int(self.pre_test_reads),
            test_post_reads=int(self.test_post_reads),
            models_sealed=bool(self.models_sealed),
            counts={k: int(v) for k, v in sorted(self.counts.items())},
        )
