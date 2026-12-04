"""Resumable, disk-bounded single-pass PCAP extractor for Detailed-280 and Broad-164 cohorts."""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
import gzip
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
from eval.proxytracer_ptt_full import common as c, extract_fields_v2, packet_sampler
from eval.proxytracer_ptt_full.contract import FIELDS
from eval.proxytracer_ptt_v2plus.features_v2plus import extract_v2plus_inputs

from . import DIRECT_DOMAINS_DETAILED, PROTOCOLS, assert_disk_budget

EXTEND_RAW_ROOT = ROOT / 'Datasets/extend'
SESSIONS_PATH = ROOT / 'outputs/extend-calibration-20260930/run-01/sessions.parquet'
ENTITY_GRAPH_PATH = ROOT / 'outputs/extend-calibration-20260930/run-01/entity-graph.parquet'
BROAD_VISITS_PATH = ROOT / 'outputs/url64-flow-transfer-extend/run-01/broad-visits.parquet'
SITES_BROAD_YAML = ROOT / 'Datasets/extend/TrafficTracer-latest-three-20260929-metadata/target-configs/sites.yaml'
EXPAND_ROOT = ROOT / 'outputs/proxytracer-ptt-full/v2plus-expand'
CACHE_DIR = EXPAND_ROOT / 'cache'


def _require(ok: bool, message: str) -> None:
    if not bool(ok):
        raise ValueError('V2Plus-Expand cache: ' + message)


def _sha256_file(path: Path) -> str:
    h = sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _build_direction_map(base: Path, selected_flows: list[dict], side: str) -> dict[tuple, int]:
    mapping: dict[tuple, set[int]] = defaultdict(set)

    def add(fl: dict) -> None:
        key = (fl.get('network'), fl.get('src_ip'), fl.get('src_port'), fl.get('dst_ip'), fl.get('dst_port'))
        if key[0] not in ('tcp', 'udp'):
            return
        _require(all(v is not None and v != '' for v in key), f'incomplete carrier tuple on {side}')
        mapping[key].add(1)
        mapping[(key[0], key[3], key[4], key[1], key[2])].add(-1)

    for f in selected_flows:
        if side == 'pre':
            add(f['pre_flow'])
        else:
            for p in f['carrier_binding'].get('physical_paths') or [f['post_flow']]:
                add(p)

    if side == 'post':
        cids = {f['carrier_binding']['carrier_id'] for f in selected_flows}
        summary = read(base / 'analysis/summary.json')
        snapshots = summary.get('trace_snapshot', {}).get('traces', [])
        _require(len(snapshots) == 1 and snapshots[0].get('barrier_verified'), f'unverified trace snapshot in {base}')
        snap = snapshots[0]
        causal = set(snap.get('causal_tail_event_seqs', []))
        trace_path = base / 'raw/mihomo-trace.jsonl'
        with trace_path.open(encoding='utf-8') as stream:
            for line in stream:
                if '"carrier_id"' not in line:
                    continue
                ev = json.loads(line)
                seq = ev.get('event_seq')
                if not isinstance(seq, int) or not (seq <= snap['cutoff_event_seq'] or seq in causal):
                    continue
                if ev.get('carrier_id') not in cids:
                    continue
                for p in ev.get('carrier_paths', []):
                    add(p)
                if ev.get('post_flow'):
                    add(ev['post_flow'])

    _require(bool(mapping) and all(len(v) == 1 for v in mapping.values()),
             f'ambiguous client-relative direction mapping on {side}')
    return {k: next(iter(v)) for k, v in mapping.items()}


def extract_single_visit_side(manifest_relative: str, session_id: str, expected_protocol: str,
                              side: str, *, raw_root: Path = EXTEND_RAW_ROOT) -> dict:
    """Extract lossless V2+ arrays and 512-packet PTT records for one authorized visit side."""
    _require(side in ('pre', 'post'), f'invalid side {side}')
    base = fs_path(Path(raw_root) / manifest_relative).parent
    manifest = read(base / 'manifest.json')
    flows = read(base / 'analysis/flow-index.json')['items']
    win, excl = prepare_scope(base, manifest, flows)

    selected_flows = []
    for f in flows:
        sem = f.get('proxy_semantics') or {}
        proto = sem.get('protocol')
        if proto == 'ss':
            proto = 'shadowsocks'
        b = f.get('carrier_binding') or {}
        if (
            f.get('egress_outcome') == 'proxy'
            and proto == expected_protocol
            and b.get('carrier_id')
            and f.get('post_flow_disposition') == 'with_post_flow'
            and f['conn_id'] not in excl
        ):
            selected_flows.append(f)
    _require(bool(selected_flows), f'no selected proxy flows for {session_id}/{side}')

    dir_map = _build_direction_map(base, selected_flows, side)
    pcap_path = base / 'raw' / ('tun.pcap' if side == 'pre' else 'phys.pcap')
    res = extract_fields_v2.extract(
        pcap_path,
        eligible_connections=dir_map,
        window_ns=(win['start_ns'], win['end_ns']),
        tcp_control_policy='zero_window_probe_v1',
    )
    _require(res['summary']['passed'] is True,
             f"extract_fields_v2 failed for {session_id}/{side}: {res['summary'].get('hard_failures')}")

    records = res['records']
    _require(bool(records), f'empty extracted records for {session_id}/{side}')

    pos = [r for r in records if r['payload_bytes'] > 0]
    _require(bool(pos), f'no positive payload events for {session_id}/{side}')
    t = np.asarray([r['timestamp_ns'] for r in pos], dtype=np.int64)
    o = np.asarray([r['ordinal'] for r in pos], dtype=np.int64)
    d = np.asarray([r['direction'] for r in pos], dtype=np.int64)
    b = np.asarray([r['payload_bytes'] for r in pos], dtype=np.int64)
    v2p = extract_v2plus_inputs(t, o, d, b)

    groups = defaultdict(list)
    for idx, rec in enumerate(records):
        groups[rec['conn_key']].append(idx)
    samp = packet_sampler.select_parent_packets(groups, budget=512)
    chosen = [records[i] for i in samp['indices']]
    _require({r['conn_key'] for r in chosen} == set(groups),
             f'all connections must be represented in PTT sample for {session_id}/{side}')

    selected_pkg = dict(
        records=chosen,
        session_id=session_id,
        side=side,
        raw_rows=len(records),
        connections=len(groups),
        fields=list(FIELDS),
    )
    return dict(
        v2p=v2p,
        selected=selected_pkg,
        start_ns=int(win['start_ns']),
        end_ns=int(win['end_ns']),
        n_pos_events=int(len(pos)),
    )


def _extract_worker(task: dict) -> dict:
    sid = task['session_id']
    side = task['side']
    items_dir = Path(task['items_dir'])
    npz_path = items_dir / f'{sid}_{side}_v2p.npz'
    ptt_path = items_dir / f'{sid}_{side}_ptt.json.gz'
    meta_path = items_dir / f'{sid}_{side}_meta.json'

    if meta_path.exists() and npz_path.exists() and ptt_path.exists():
        saved = json.loads(meta_path.read_text(encoding='utf-8'))
        if (
            saved.get('passed') is True
            and _sha256_file(npz_path) == saved['v2p']['sha256']
            and _sha256_file(ptt_path) == saved['ptt']['sha256']
        ):
            return saved

    extracted = extract_single_visit_side(
        task['manifest_relative'], sid, task['protocol'], side,
    )
    v2p = extracted['v2p']
    np.savez_compressed(
        npz_path,
        head_seq=np.asarray(v2p['head_seq'], dtype=np.float64),
        head_mask=np.asarray(v2p['head_mask'], dtype=bool),
        pool_seq=np.asarray(v2p['pool_seq'], dtype=np.float64),
        pool_mask=np.asarray(v2p['pool_mask'], dtype=bool),
        macro_seq=np.asarray(v2p['macro_seq'], dtype=np.float64),
        raw178=np.asarray(v2p['raw178'], dtype=np.float64),
        n_runs=np.int64(v2p['n_runs']),
        n_packets=np.int64(extracted['n_pos_events']),
    )
    with gzip.open(ptt_path, 'wt', encoding='utf-8') as gz:
        json.dump(extracted['selected'], gz, separators=(',', ':'))

    meta = dict(
        passed=True,
        cohort=task['cohort'],
        session_id=sid,
        side=side,
        protocol=task['protocol'],
        domain=task['domain'],
        content_id=task['content_id'],
        url=task['url'],
        repetition=int(task['repetition']),
        start_ns=extracted['start_ns'],
        end_ns=extracted['end_ns'],
        n_pos_events=extracted['n_pos_events'],
        selected_packets=len(extracted['selected']['records']),
        connections=extracted['selected']['connections'],
        v2p=dict(
            path=npz_path.relative_to(ROOT).as_posix(),
            sha256=_sha256_file(npz_path),
            bytes=int(npz_path.stat().st_size),
        ),
        ptt=dict(
            path=ptt_path.relative_to(ROOT).as_posix(),
            sha256=_sha256_file(ptt_path),
            bytes=int(ptt_path.stat().st_size),
        ),
    )
    meta_path.write_text(json.dumps(meta, indent=2), encoding='utf-8')
    return meta


def build_cohorts_and_tasks() -> tuple[list[dict], list[dict]]:
    """Build exact Detailed-280 and Broad-164 visit rosters with zero shared carriers."""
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
    _require(len(det) == 280 and det['domain'].nunique() == 14,
             f'expected 280 Detailed proxy visits / 14 domains, got {len(det)} / {det["domain"].nunique()}')

    sites_broad = yaml.safe_load(SITES_BROAD_YAML.read_text(encoding='utf-8'))['sites']
    url2meta_b = {s['url']: s for s in sites_broad}
    bv = pq.read_table(BROAD_VISITS_PATH).to_pylist()
    proxy_sids_b = {
        r['session_id']
        for r in bv
        if r['route'] == 'proxy_success' and r['protocol'] in PROTOCOLS
    }
    brd = sessions[sessions['session_id'].isin(proxy_sids_b)].copy()
    _require(len(brd) == 164 and brd['url'].nunique() == 41,
             f'expected 164 Broad proxy visits / 41 URLs, got {len(brd)} / {brd["url"].nunique()}')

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
        ))

    for r in brd.sort_values(['protocol', 'url', 'session_id']).itertuples():
        bm = url2meta_b[str(r.url)]
        visits.append(dict(
            cohort='broad',
            session_id=str(r.session_id),
            protocol=str(r.protocol),
            domain=str(bm['domain']),
            content_id=f'broad::{bm["page_type"]}',
            url=str(r.url),
            repetition=int(r.repetition),
            manifest_relative=str(r.manifest_relative),
        ))

    items_dir = CACHE_DIR / 'items'
    items_dir.mkdir(parents=True, exist_ok=True)
    tasks = []
    for v in visits:
        # Held-out Detailed rep2 is strictly post-only (pre is never extracted!)
        sides = ('post',) if (v['cohort'] == 'detailed' and v['repetition'] == 2) else ('post', 'pre')
        for side in sides:
            tasks.append(dict(items_dir=str(items_dir), side=side, **v))
    return visits, tasks


def prepare_all(*, workers: int = 6) -> dict:
    assert_disk_budget(EXPAND_ROOT)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    visits, tasks = build_cohorts_and_tasks()
    started = time.perf_counter()
    entries = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(_extract_worker, t) for t in tasks]
        for idx, fut in enumerate(as_completed(futures), 1):
            entries.append(fut.result())
            if idx % 100 == 0 or idx == len(tasks):
                print(f'[V2+ Expand Cache] {idx}/{len(tasks)} sides ready ({time.perf_counter() - started:.1f}s)', flush=True)

    entries.sort(key=lambda x: (x['cohort'], x['protocol'], x['domain'], x['repetition'], x['session_id'], x['side']))
    total_bytes = sum(e['v2p']['bytes'] + e['ptt']['bytes'] for e in entries)
    free_gb, used_mb = assert_disk_budget(EXPAND_ROOT)

    inv = dict(
        passed=True,
        seconds=time.perf_counter() - started,
        detailed_visits=sum(1 for v in visits if v['cohort'] == 'detailed'),
        broad_visits=sum(1 for v in visits if v['cohort'] == 'broad'),
        total_sides=len(entries),
        cache_payload_mb=round(total_bytes / (1024.0 ** 2), 2),
        expand_root_used_mb=round(used_mb, 2),
        workspace_free_gb=round(free_gb, 2),
        visits=visits,
        entries={f'{e["session_id"]}:{e["side"]}': e for e in entries},
    )
    inv_path = CACHE_DIR / 'inventory.json'
    inv_path.write_text(json.dumps(inv, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'[V2+ Expand Cache] Sealed inventory: {len(entries)} sides, '
          f'cache={inv["cache_payload_mb"]:.1f} MB, F: free={free_gb:.2f} GB', flush=True)
    return inv


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=6)
    args = parser.parse_args()
    prepare_all(workers=max(1, min(8, int(args.workers))))


if __name__ == '__main__':
    main()
