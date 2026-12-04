"""Extract dual-side paired Waterfall cache ONLY for the 15 apex-disjoint Broad calibration domains (~1.2 MB)."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from pathlib import Path
import sys
import time

import pandas as pd
import pyarrow.parquet as pq
import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src'))

from eval.proxytracer_ptt_v2plus_expand.prepare_cache import (
    BROAD_VISITS_PATH,
    ENTITY_GRAPH_PATH,
    SESSIONS_PATH,
    SITES_BROAD_YAML,
)
from eval.proxytracer_waterfall_pilot.prepare_cache import _extract_visit_worker

from . import COUSIN_DOMAINS, DIRECT_DOMAINS_DETAILED, PROTOCOLS, assert_disk_budget

CALIB_ROOT = ROOT / 'outputs/proxytracer-ptt-full/decoupled-calib'
CACHE_DIR = CALIB_ROOT / 'cache'


def _require(ok: bool, message: str) -> None:
    if not bool(ok):
        raise ValueError('Decoupled calib cache: ' + message)


def build_broad_disjoint_cohort() -> tuple[list[dict], list[dict]]:
    """Build exact 68-visit (17 URLs across 15 domains x 4 protos) dual-side calibration cohort."""
    eg = pd.read_parquet(ENTITY_GRAPH_PATH)
    eg4 = eg[eg['protocol'].isin(PROTOCOLS)]
    shared_cnt = int((eg4.groupby('entity_key')['session_id'].nunique() > 1).sum())
    _require(shared_cnt == 0, f'expected 0 shared carriers in {PROTOCOLS}, got {shared_cnt}')

    sessions = pd.read_parquet(SESSIONS_PATH)
    det_dom14 = set(
        sessions[
            (sessions['dataset_role'] == 'detailed')
            & (sessions['protocol'].isin(PROTOCOLS))
            & (~sessions['domain'].isin(DIRECT_DOMAINS_DETAILED))
        ]['domain'].unique()
    )
    _require(len(det_dom14) == 14, 'expected 14 Detailed proxy domains')
    excluded_doms = det_dom14 | COUSIN_DOMAINS

    sites_broad = yaml.safe_load(SITES_BROAD_YAML.read_text(encoding='utf-8'))['sites']
    url2meta = {s['url']: s for s in sites_broad}
    bv = pq.read_table(BROAD_VISITS_PATH).to_pylist()
    proxy_sids = {
        r['session_id']
        for r in bv
        if r['route'] == 'proxy_success' and r['protocol'] in PROTOCOLS
    }
    brd = sessions[sessions['session_id'].isin(proxy_sids)].copy()

    visits = []
    for r in brd.sort_values(['protocol', 'url', 'session_id']).itertuples():
        bm = url2meta[str(r.url)]
        dom = str(bm['domain'])
        if dom in excluded_doms:
            continue
        visits.append(dict(
            cohort='broad_disjoint15',
            session_id=str(r.session_id),
            protocol=str(r.protocol),
            domain=dom,
            content_id=f'broad::{bm["page_type"]}',
            url=str(r.url),
            repetition=int(r.repetition),
            manifest_relative=str(r.manifest_relative),
            need_pre=True,  # Strictly unlabeled channel calibration domains (100% disjoint from 14 target domains)
        ))

    n_doms = len({v['domain'] for v in visits})
    _require(len(visits) == 68 and n_doms == 15,
             f'expected 68 Broad-Disjoint visits across 15 domains, got {len(visits)} / {n_doms}')

    items_dir = CACHE_DIR / 'items'
    items_dir.mkdir(parents=True, exist_ok=True)
    tasks = [dict(items_dir=str(items_dir), **v) for v in visits]
    return visits, tasks


def prepare_all(*, workers: int = 6) -> dict:
    assert_disk_budget(CALIB_ROOT)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    visits, tasks = build_broad_disjoint_cohort()
    started = time.perf_counter()
    entries = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(_extract_visit_worker, t) for t in tasks]
        for fut in as_completed(futures):
            entries.extend(fut.result())

    entries.sort(key=lambda x: (x['protocol'], x['domain'], x['url'], x['session_id'], x['side']))
    total_bytes = sum(e['wf']['bytes'] for e in entries)
    free_gb, used_mb = assert_disk_budget(CALIB_ROOT)

    post_entries = [e for e in entries if e['side'] == 'post']
    pair_ratio = float(sum(e['n_paired_conns'] for e in post_entries)) / float(max(1, sum(e['n_kept_conns'] for e in post_entries)))

    inv = dict(
        passed=True,
        seconds=round(time.perf_counter() - started, 2),
        visits_count=len(visits),
        domains=sorted({v['domain'] for v in visits}),
        total_sides=len(entries),
        mean_paired_conn_ratio=round(pair_ratio, 4),
        cache_payload_mb=round(total_bytes / (1024.0 ** 2), 2),
        calib_root_used_mb=round(used_mb, 2),
        workspace_free_gb=round(free_gb, 2),
        visits=visits,
        entries={f'{e["session_id"]}:{e["side"]}': e for e in entries},
    )
    (CACHE_DIR / 'inventory.json').write_text(json.dumps(inv, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'[Decoupled Calib Cache] {len(entries)} sides, {len(inv["domains"])} disjoint domains, '
          f'paired={pair_ratio*100:.1f}%, cache={inv["cache_payload_mb"]:.2f} MB, F: free={free_gb:.2f} GB ({inv["seconds"]}s)',
          flush=True)
    return inv


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=6)
    args = parser.parse_args()
    prepare_all(workers=max(1, min(8, int(args.workers))))


if __name__ == '__main__':
    main()
