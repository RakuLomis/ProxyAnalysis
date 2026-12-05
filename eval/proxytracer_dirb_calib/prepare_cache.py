"""Resumable, compact (< 3 MB) Pre forward-wave cache extractor for the 438 non-rep2 Pre visits."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd  # noqa: F401
import pyarrow.parquet as pq  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src'))

from proxy_analysis.extend_calibration.audit import fs_path, read
from proxy_analysis.extend_calibration.common_window import prepare_scope
from eval.proxytracer_mux_calib.data import MUX_INVENTORY_PATH
from eval.proxytracer_mux_calib.features_mux import pack_grouped_events
from eval.proxytracer_mux_calib.prepare_cache import _extract_side_grouped
from eval.proxytracer_ptt_v2plus_expand.prepare_cache import EXTEND_RAW_ROOT

from . import assert_disk_budget
from .features_wave import extract_forward_mux_wave

DIRB_ROOT = ROOT / 'outputs/proxytracer-ptt-full/dirb-calib'
CACHE_DIR = DIRB_ROOT / 'cache'


def _sha256_file(path: Path) -> str:
    h = sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _extract_pre_wave_worker(task: dict) -> dict:
    sid = task['session_id']
    proto = task['protocol']
    items_dir = Path(task['items_dir'])
    assert bool(task['need_pre']) and int(task['repetition']) != 2, f'SECURITY: illegal pre extraction for {sid}'

    mp = items_dir / f'{sid}_pre_wave_meta.json'
    npzp = items_dir / f'{sid}_pre_wave.npz'
    if mp.exists() and npzp.exists():
        m = json.loads(mp.read_text(encoding='utf-8'))
        if m.get('passed') is True and _sha256_file(npzp) == m['file']['sha256']:
            return m

    base = fs_path(EXTEND_RAW_ROOT / task['manifest_relative']).parent
    manifest = read(base / 'manifest.json')
    flows = read(base / 'analysis/flow-index.json')['items']
    win, excl = prepare_scope(base, manifest, flows)
    sel = []
    for f in flows:
        sem = f.get('proxy_semantics') or {}
        p = sem.get('protocol')
        if p == 'ss':
            p = 'shadowsocks'
        b = f.get('carrier_binding') or {}
        if (
            f.get('egress_outcome') == 'proxy'
            and p == proto
            and b.get('carrier_id')
            and f.get('post_flow_disposition') == 'with_post_flow'
            and f['conn_id'] not in excl
        ):
            sel.append(f)
    if not sel:
        raise ValueError(f'No proxy flows for {sid}')

    pre_grouped = _extract_side_grouped(base, win, sel, 'pre')
    pre_pack, _ = pack_grouped_events(pre_grouped)
    wave = extract_forward_mux_wave(
        pre_pack['conn_ptr'], pre_pack['t_rel_ns'], pre_pack['ord_arr'], pre_pack['dir_arr'], pre_pack['bytes_arr'],
    )
    np.savez_compressed(
        npzp,
        wave_vec=wave['wave_vec'],
        wave_seq=wave['wave_seq'],
        wave_mask=wave['wave_mask'],
    )
    meta = dict(
        passed=True,
        cohort=task['cohort'],
        session_id=sid,
        protocol=proto,
        domain=task['domain'],
        repetition=int(task['repetition']),
        file=dict(
            path=npzp.relative_to(ROOT).as_posix(),
            sha256=_sha256_file(npzp),
            bytes=int(npzp.stat().st_size),
        ),
    )
    mp.write_text(json.dumps(meta, indent=2), encoding='utf-8')
    return meta


def prepare_all(*, workers: int = 6) -> dict:
    assert_disk_budget(DIRB_ROOT)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    mux_inv = json.loads(MUX_INVENTORY_PATH.read_text(encoding='utf-8'))
    pre_visits = [v for v in mux_inv['visits'] if bool(v['need_pre']) and int(v['repetition']) != 2]
    assert len(pre_visits) == 438, f'expected 438 need_pre visits (336 Detailed + 102 Broad15), got {len(pre_visits)}'

    items_dir = CACHE_DIR / 'items'
    items_dir.mkdir(parents=True, exist_ok=True)
    tasks = [dict(items_dir=str(items_dir), **v) for v in pre_visits]

    started = time.perf_counter()
    entries = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(_extract_pre_wave_worker, t) for t in tasks]
        for idx, fut in enumerate(as_completed(futures), 1):
            entries.append(fut.result())
            if idx % 100 == 0 or idx == len(tasks):
                print(f'[DirB Pre-Wave Cache] {idx}/{len(tasks)} ready ({time.perf_counter() - started:.1f}s)', flush=True)

    entries.sort(key=lambda x: (x['cohort'], x['protocol'], x['domain'], x['repetition'], x['session_id']))
    total_bytes = sum(e['file']['bytes'] for e in entries)
    free_gb, used_mb = assert_disk_budget(DIRB_ROOT)

    inv = dict(
        passed=True,
        seconds=round(time.perf_counter() - started, 2),
        pre_wave_visits=len(entries),
        cache_payload_mb=round(total_bytes / (1024.0 ** 2), 2),
        dirb_root_used_mb=round(used_mb, 2),
        workspace_free_gb=round(free_gb, 2),
        entries={e['session_id']: e for e in entries},
    )
    (CACHE_DIR / 'inventory_pre_wave.json').write_text(json.dumps(inv, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'[DirB Cache Done] {len(entries)} Pre waves, cache={inv["cache_payload_mb"]:.2f} MB, '
          f'F: free={free_gb:.2f} GB ({inv["seconds"]}s)', flush=True)
    return inv


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=6)
    args = parser.parse_args()
    prepare_all(workers=max(1, min(8, int(args.workers))))


if __name__ == '__main__':
    main()
