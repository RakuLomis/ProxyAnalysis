"""Zero-leakage Audited Dual-View Store for Direction B (ConnWaterfall + ForwardMuxWave)."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from eval.proxytracer_mux_calib.data import AuditedMuxCalibStore, MUX_INVENTORY_PATH

from .features_wave import extract_forward_mux_wave

ROOT = Path(__file__).resolve().parents[2]
DIRB_PRE_INV_PATH = ROOT / 'outputs/proxytracer-ptt-full/dirb-calib/cache/inventory_pre_wave.json'


def _sha256_file(path: Path) -> str:
    h = sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


class AuditedDirBCalibStore(AuditedMuxCalibStore):
    """Enforces all Mux security checks while returning both Canonical View I & ForwardMux Wave View II."""

    def __init__(
        self,
        mux_inv_path: Path = MUX_INVENTORY_PATH,
        dirb_inv_path: Path = DIRB_PRE_INV_PATH,
    ):
        super().__init__(mux_inv_path)
        self.dirb_inv = json.loads(dirb_inv_path.read_text(encoding='utf-8'))
        self.pre_wave_entries: dict[str, dict] = dict(self.dirb_inv['entries'])
        self._wave_pre_cache: dict[str, dict] = {}
        self._wave_post_cache: dict[str, dict] = {}

    def _load_pre_wave(self, sid: str) -> dict:
        if sid in self._wave_pre_cache:
            return self._wave_pre_cache[sid]
        meta = self.byid[sid]
        if int(meta['repetition']) == 2:
            self.pre_test_reads += 1
            raise ValueError(f'SECURITY: illegal rep2 pre wave read for {sid}')
        entry = self.pre_wave_entries[sid]
        p = ROOT / entry['file']['path']
        if _sha256_file(p) != entry['file']['sha256']:
            raise ValueError(f'DirB pre wave sha256 mismatch: {sid}')
        with np.load(p) as d:
            rec = dict(
                wave_vec=np.asarray(d['wave_vec'], dtype=np.float32),
                wave_seq=np.asarray(d['wave_seq'], dtype=np.float32),
                wave_mask=np.asarray(d['wave_mask'], dtype=bool),
            )
        self._wave_pre_cache[sid] = rec
        return rec

    def _load_post_wave(self, sid: str, post_pack: dict) -> dict:
        if sid in self._wave_post_cache:
            return self._wave_post_cache[sid]
        w = extract_forward_mux_wave(
            post_pack['conn_ptr'], post_pack['t_rel_ns'], post_pack['ord_arr'], post_pack['dir_arr'], post_pack['bytes_arr'],
        )
        self._wave_post_cache[sid] = w
        return w

    def get_registry_pre(self, sid: str) -> dict:
        rec = super().get_registry_pre(sid)
        w = self._load_pre_wave(sid)
        rec['wave_vec'] = w['wave_vec'].copy()
        rec['wave_seq'] = w['wave_seq'].copy()
        rec['wave_mask'] = w['wave_mask'].copy()
        return rec

    def get_calibration_pair(self, sid: str, *, forbidden_domains: set[str] | frozenset[str]) -> dict:
        rec = super().get_calibration_pair(sid, forbidden_domains=forbidden_domains)
        wp = self._load_pre_wave(sid)
        wq = self._load_post_wave(sid, dict(
            conn_ptr=rec['conn_ptr_post'],
            t_rel_ns=rec['t_rel_ns_post'],
            ord_arr=rec['ord_arr_post'],
            dir_arr=rec['dir_arr_post'],
            bytes_arr=rec['bytes_arr_post'],
        ))
        rec['wave_vec_pre'] = wp['wave_vec'].copy()
        rec['wave_seq_pre'] = wp['wave_seq'].copy()
        rec['wave_mask_pre'] = wp['wave_mask'].copy()
        rec['wave_vec_post'] = wq['wave_vec'].copy()
        rec['wave_seq_post'] = wq['wave_seq'].copy()
        rec['wave_mask_post'] = wq['wave_mask'].copy()
        return rec

    def get_sealed_test_post(self, sid: str) -> dict:
        rec = super().get_sealed_test_post(sid)
        wq = self._load_post_wave(sid, rec)
        rec['wave_vec'] = wq['wave_vec'].copy()
        rec['wave_seq'] = wq['wave_seq'].copy()
        rec['wave_mask'] = wq['wave_mask'].copy()
        return rec
