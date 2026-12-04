"""Compact PCAP-to-waterfall cache extractor for Detailed-280 and Broad-Shared14 (< 20 MB total)."""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src'))

from proxy_analysis.extend_calibration.audit import fs_path, read
from proxy_analysis.extend_calibration.common_window import prepare_scope
from eval.proxytracer_ptt_full import extract_fields as v1, extract_fields_v2
from eval.proxytracer_ptt_v2plus_expand.prepare_cache import (
    BROAD_VISITS_PATH,
    ENTITY_GRAPH_PATH,
    EXTEND_RAW_ROOT,
    SESSIONS_PATH,
    SITES_BROAD_YAML,
    _build_direction_map,
)

from . import DIRECT_DOMAINS_DETAILED, PROTOCOLS, assert_disk_budget
from .features_waterfall import extract_waterfall_from_grouped_events

PILOT_ROOT = ROOT / 'outputs/proxytracer-ptt-full/waterfall-pilot'
CACHE_DIR = PILOT_ROOT / 'cache'


def _require(ok: bool, message: str) -> None:
    if not bool(ok):
        raise ValueError('Waterfall cache: ' + message)


def _sha256_file(path: Path) -> str:
    h = sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _group_positive_records_by_conn(records: list[dict]) -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        if int(r['payload_bytes']) > 0:
            grouped[r['conn_key']].append(r)
    out = {}
    for ck, recs in grouped.items():
        t = np.asarray([int(r['timestamp_ns']) for r in recs], dtype=np.int64)
        o = np.asarray([int(r['ordinal']) for r in recs], dtype=np.int64)
        d = np.asarray([int(r['direction']) for r in recs], dtype=np.int64)
        b = np.asarray([int(r['payload_bytes']) for r in recs], dtype=np.int64)
        out[ck] = (t, o, d, b)
    return out


def _flow_hash_to_index_map(selected_flows: list[dict], side: str) -> dict[str, int]:
    """Map extract_fields conn_key hash -> flow_index (epoch in {0,1,2}) ONLY for source_train pre/post pairing."""
    out: dict[str, int] = {}
    for idx, f in enumerate(selected_flows):
        tuples = [f['pre_flow']] if side == 'pre' else (f['carrier_binding'].get('physical_paths') or [f['post_flow']])
        for ft in tuples:
            net = ft['network']
            ct = v1.connection_tuple(net, ft['src_ip'], ft['src_port'], ft['dst_ip'], ft['dst_port'])
            if net == 'tcp':
                for epoch in (0, 1, 2):
                    out[sha256(repr((0, 0, ct, epoch)).encode()).hexdigest()] = idx
            elif net == 'udp':
                out[sha256(repr(('udp', 0, 0, ct)).encode()).hexdigest()] = idx
    return out


def _extract_side_arrays(base: Path, win: dict, selected_flows: list[dict], side: str) -> tuple[dict, dict[str, int]]:
    dm = _build_direction_map(base, selected_flows, side)
    pcap_path = base / 'raw' / ('tun.pcap' if side == 'pre' else 'phys.pcap')
    res = extract_fields_v2.extract(
        pcap_path,
        eligible_connections=dm,
        window_ns=(win['start_ns'], win['end_ns']),
        tcp_control_policy='zero_window_probe_v1',
    )
    _require(res['summary']['passed'] is True, f'extract_fields_v2 failed on {base}/{side}')
    grouped = _group_positive_records_by_conn(res['records'])
    wf = extract_waterfall_from_grouped_events(grouped)
    return wf, _flow_hash_to_index_map(selected_flows, side)


def _extract_visit_worker(task: dict) -> list[dict]:
    sid = task['session_id']
    proto = task['protocol']
    items_dir = Path(task['items_dir'])
    need_pre = bool(task['need_pre'])

    sides = ('post', 'pre') if need_pre else ('post',)
    cached_ok = True
    metas = {}
    for s in sides:
        mp = items_dir / f'{sid}_{s}_meta.json'
        npzp = items_dir / f'{sid}_{s}_wf.npz'
        if not (mp.exists() and npzp.exists()):
            cached_ok = False
            break
        m = json.loads(mp.read_text(encoding='utf-8'))
        if m.get('passed') is not True or _sha256_file(npzp) != m['wf']['sha256']:
            cached_ok = False
            break
        metas[s] = m
    if cached_ok:
        return [metas[s] for s in sides]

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
    _require(bool(sel), f'no proxy flows for {sid}')

    post_wf, post_h2f = _extract_side_arrays(base, win, sel, 'post')
    pair_idx = np.zeros((0, 2), dtype=np.int16)
    out_metas = []

    if need_pre:
        pre_wf, pre_h2f = _extract_side_arrays(base, win, sel, 'pre')
        pre_flow_to_slot = {}
        for slot_idx, ck in enumerate(pre_wf['kept_conn_ids']):
            if ck in pre_h2f:
                pre_flow_to_slot[pre_h2f[ck]] = slot_idx
        pairs = []
        for post_slot, ck in enumerate(post_wf['kept_conn_ids']):
            fidx = post_h2f.get(ck)
            if fidx is not None and fidx in pre_flow_to_slot:
                pairs.append((pre_flow_to_slot[fidx], post_slot))
        if pairs:
            pair_idx = np.asarray(pairs, dtype=np.int16)

        pre_npz = items_dir / f'{sid}_pre_wf.npz'
        np.savez_compressed(
            pre_npz,
            conn_feat=pre_wf['conn_feat'],
            conn_mask=pre_wf['conn_mask'],
            agg_feat=pre_wf['agg_feat'],
            raw178=pre_wf['raw178'],
            pair_idx=pair_idx,
            n_total_conns=np.int32(pre_wf['n_total_conns']),
            n_kept_conns=np.int32(pre_wf['n_kept_conns']),
        )
        m_pre = dict(
            passed=True,
            cohort=task['cohort'],
            session_id=sid,
            side='pre',
            protocol=proto,
            domain=task['domain'],
            content_id=task['content_id'],
            url=task['url'],
            repetition=int(task['repetition']),
            n_total_conns=int(pre_wf['n_total_conns']),
            n_kept_conns=int(pre_wf['n_kept_conns']),
            n_paired_conns=int(len(pair_idx)),
            wf=dict(
                path=pre_npz.relative_to(ROOT).as_posix(),
                sha256=_sha256_file(pre_npz),
                bytes=int(pre_npz.stat().st_size),
            ),
        )
        (items_dir / f'{sid}_pre_meta.json').write_text(json.dumps(m_pre, indent=2), encoding='utf-8')
        out_metas.append(m_pre)

    post_npz = items_dir / f'{sid}_post_wf.npz'
    np.savez_compressed(
        post_npz,
        conn_feat=post_wf['conn_feat'],
        conn_mask=post_wf['conn_mask'],
        agg_feat=post_wf['agg_feat'],
        raw178=post_wf['raw178'],
        pair_idx=pair_idx,
        n_total_conns=np.int32(post_wf['n_total_conns']),
        n_kept_conns=np.int32(post_wf['n_kept_conns']),
    )
    m_post = dict(
        passed=True,
        cohort=task['cohort'],
        session_id=sid,
        side='post',
        protocol=proto,
        domain=task['domain'],
        content_id=task['content_id'],
        url=task['url'],
        repetition=int(task['repetition']),
        n_total_conns=int(post_wf['n_total_conns']),
        n_kept_conns=int(post_wf['n_kept_conns']),
        n_paired_conns=int(len(pair_idx)),
        wf=dict(
            path=post_npz.relative_to(ROOT).as_posix(),
            sha256=_sha256_file(post_npz),
            bytes=int(post_npz.stat().st_size),
        ),
    )
    (items_dir / f'{sid}_post_meta.json').write_text(json.dumps(m_post, indent=2), encoding='utf-8')
    out_metas.insert(0, m_post)
    return out_metas


def build_pilot_cohort() -> tuple[list[dict], list[dict]]:
    eg = pd.read_parquet(ENTITY_GRAPH_PATH)
    eg4 = eg[eg['protocol'].isin(PROTOCOLS)]
    shared_cnt = int((eg4.groupby('entity_key')['session_id'].nunique() > 1).sum())
    _require(shared_cnt == 0, f'expected 0 shared carriers in {PROTOCOLS}, got {shared_cnt}')

    sessions = pd.read_parquet(SESSIONS_PATH)
    det = sessions[
        (sessions['dataset_role'] == 'detailed')
        & (sessions['protocol'].isin(PROTOCOLS))
        & (~sessions['domain'].isin(DIRECT_DOMAINS_DETAILED))
    ].copy()
    _require(len(det) == 280 and det['domain'].nunique() == 14, 'expected Detailed-280 / 14 domains')
    det_dom14 = set(det['domain'].unique())

    sites_broad = yaml.safe_load(SITES_BROAD_YAML.read_text(encoding='utf-8'))['sites']
    url2meta_b = {s['url']: s for s in sites_broad}
    bv = pq.read_table(BROAD_VISITS_PATH).to_pylist()
    proxy_sids_b = {
        r['session_id']
        for r in bv
        if r['route'] == 'proxy_success' and r['protocol'] in PROTOCOLS
    }
    brd = sessions[sessions['session_id'].isin(proxy_sids_b)].copy()

    visits = []
    for r in det.sort_values(['protocol', 'domain', 'repetition', 'session_id']).itertuples():
        visits.append(dict(
            cohort='detailed',
            session_id=str(r.session_id),
            protocol=str(r.protocol),
            domain=str(r.domain),
            content_id=f'detailed::{r.domain}',
            url=str(r.url),
            repetition=int(r.repetition),
            manifest_relative=str(r.manifest_relative),
            need_pre=bool(int(r.repetition) != 2),
        ))

    broad_shared = []
    for r in brd.sort_values(['protocol', 'url', 'session_id']).itertuples():
        bm = url2meta_b[str(r.url)]
        dom = str(bm['domain'])
        if dom not in det_dom14:
            continue
        broad_shared.append(dict(
            cohort='broad_shared14',
            session_id=str(r.session_id),
            protocol=str(r.protocol),
            domain=dom,
            content_id=f'broad::{bm["page_type"]}',
            url=str(r.url),
            repetition=int(r.repetition),
            manifest_relative=str(r.manifest_relative),
            need_pre=False,  # Cross-day held-out test set: NEVER extract pre!
        ))
    _require(len(broad_shared) == 88, f'expected 88 Broad-Shared14 visits, got {len(broad_shared)}')
    visits.extend(broad_shared)

    items_dir = CACHE_DIR / 'items'
    items_dir.mkdir(parents=True, exist_ok=True)
    tasks = [dict(items_dir=str(items_dir), **v) for v in visits]
    return visits, tasks


def prepare_all(*, workers: int = 6) -> dict:
    assert_disk_budget(PILOT_ROOT)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    visits, tasks = build_pilot_cohort()
    started = time.perf_counter()
    entries = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(_extract_visit_worker, t) for t in tasks]
        for idx, fut in enumerate(as_completed(futures), 1):
            entries.extend(fut.result())
            if idx % 75 == 0 or idx == len(tasks):
                print(f'[Waterfall Cache] {idx}/{len(tasks)} visits ({len(entries)} sides) ready ({time.perf_counter() - started:.1f}s)', flush=True)

    entries.sort(key=lambda x: (x['cohort'], x['protocol'], x['domain'], x['repetition'], x['session_id'], x['side']))
    total_bytes = sum(e['wf']['bytes'] for e in entries)
    free_gb, used_mb = assert_disk_budget(PILOT_ROOT)

    det_paired = [e for e in entries if e['cohort'] == 'detailed' and e['side'] == 'post' and e['repetition'] != 2]
    mean_pair_ratio = float(np.mean([e['n_paired_conns'] / max(1, e['n_kept_conns']) for e in det_paired]))

    inv = dict(
        passed=True,
        seconds=time.perf_counter() - started,
        detailed_visits=sum(1 for v in visits if v['cohort'] == 'detailed'),
        broad_shared14_visits=sum(1 for v in visits if v['cohort'] == 'broad_shared14'),
        total_sides=len(entries),
        mean_paired_conn_ratio=round(mean_pair_ratio, 4),
        cache_payload_mb=round(total_bytes / (1024.0 ** 2), 2),
        pilot_root_used_mb=round(used_mb, 2),
        workspace_free_gb=round(free_gb, 2),
        visits=visits,
        entries={f'{e["session_id"]}:{e["side"]}': e for e in entries},
    )
    (CACHE_DIR / 'inventory.json').write_text(json.dumps(inv, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'[Waterfall Cache] Done: {len(entries)} sides, cache={inv["cache_payload_mb"]:.2f} MB, '
          f'paired_ratio={mean_pair_ratio*100:.1f}%, F: free={free_gb:.2f} GB', flush=True)
    return inv


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=6)
    args = parser.parse_args()
    prepare_all(workers=max(1, min(8, int(args.workers))))


if __name__ == '__main__':
    main()
