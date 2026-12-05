"""Resumable, disk-bounded PCAP-to-demux cache extractor across all 6 protocols (SS/VLESS/Trojan/VMess/AnyTLS/Hysteria2)."""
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
from eval.proxytracer_waterfall_pilot.prepare_cache import _group_positive_records_by_conn

from . import ALL_PROTOCOLS, COUSIN_DOMAINS, DIRECT_DOMAINS_DETAILED, MAX_CONNS, STREAM_PROTOCOLS, assert_disk_budget
from .features_mux import build_subflow_waterfall, extract_burst_spectrum, pack_grouped_events

MUX_ROOT = ROOT / 'outputs/proxytracer-ptt-full/mux-calib'
CACHE_DIR = MUX_ROOT / 'cache'


def _require(ok: bool, message: str) -> None:
    if not bool(ok):
        raise ValueError('Mux cache: ' + message)


def _sha256_file(path: Path) -> str:
    h = sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _tuple_hashes(ft: dict) -> list[str]:
    net = ft.get('network')
    if net not in ('tcp', 'udp'):
        return []
    ct = v1.connection_tuple(net, ft['src_ip'], ft['src_port'], ft['dst_ip'], ft['dst_port'])
    if net == 'tcp':
        return [sha256(repr((0, 0, ct, epoch)).encode()).hexdigest() for epoch in (0, 1, 2)]
    return [sha256(repr(('udp', 0, 0, ct)).encode()).hexdigest()]


def _map_pre_flows_to_post_slots(base: Path, sel: list[dict], cids_pre: list[str], cids_post: list[str]) -> np.ndarray:
    """Map kept Pre slot (0..N_pre-1) -> observed Post raw carrier slot (0..N_post_raw-1), or -1 if unmatched."""
    pre_ck_to_flow: dict[str, int] = {}
    for idx, f in enumerate(sel):
        for h in _tuple_hashes(f['pre_flow']):
            pre_ck_to_flow[h] = idx

    post_ck_to_slot = {ck: slot for slot, ck in enumerate(cids_post)}

    # Also resolve carrier_id -> carrier_paths from bounded trace snapshot for Hysteria2 / multi-path AnyTLS
    cid_to_post_slots: dict[str, list[int]] = defaultdict(list)
    sel_cids = {f['carrier_binding']['carrier_id'] for f in sel}
    summary = read(base / 'analysis/summary.json')
    snap = summary['trace_snapshot']['traces'][0]
    causal = set(snap.get('causal_tail_event_seqs', []))
    with (base / 'raw/mihomo-trace.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            if '"carrier_id"' not in line:
                continue
            ev = json.loads(line)
            seq = ev.get('event_seq')
            if not isinstance(seq, int) or not (seq <= snap['cutoff_event_seq'] or seq in causal):
                continue
            cid = ev.get('carrier_id')
            if cid not in sel_cids:
                continue
            for p in ev.get('carrier_paths', []):
                for h in _tuple_hashes(p):
                    if h in post_ck_to_slot and post_ck_to_slot[h] not in cid_to_post_slots[cid]:
                        cid_to_post_slots[cid].append(post_ck_to_slot[h])

    flow_to_post_slot: dict[int, int] = {}
    for idx, f in enumerate(sel):
        b = f['carrier_binding']
        cid = b['carrier_id']
        matched_slot = None
        for pt in (b.get('physical_paths') or [f['post_flow']]):
            for h in _tuple_hashes(pt):
                if h in post_ck_to_slot:
                    matched_slot = post_ck_to_slot[h]
                    break
            if matched_slot is not None:
                break
        if matched_slot is None and cid_to_post_slots.get(cid):
            matched_slot = cid_to_post_slots[cid][0]
        if matched_slot is None and len(cids_post) == 1:
            matched_slot = 0
        if matched_slot is not None:
            flow_to_post_slot[idx] = int(matched_slot)

    out = np.full(MAX_CONNS, -1, dtype=np.int16)
    for pre_slot, ck in enumerate(cids_pre[:MAX_CONNS]):
        fidx = pre_ck_to_flow.get(ck)
        if fidx is not None and fidx in flow_to_post_slot:
            out[pre_slot] = np.int16(flow_to_post_slot[fidx])
    return out


def _extract_side_grouped(base: Path, win: dict, sel: list[dict], side: str) -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    dm = _build_direction_map(base, sel, side)
    pcap_path = base / 'raw' / ('tun.pcap' if side == 'pre' else 'phys.pcap')
    res = extract_fields_v2.extract(
        pcap_path,
        eligible_connections=dm,
        window_ns=(win['start_ns'], win['end_ns']),
        tcp_control_policy='zero_window_probe_v1',
    )
    _require(res['summary']['passed'] is True, f'extract_fields_v2 failed on {base}/{side}')
    return _group_positive_records_by_conn(res['records'])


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
        npzp = items_dir / f'{sid}_{s}_mux.npz'
        if not (mp.exists() and npzp.exists()):
            cached_ok = False
            break
        m = json.loads(mp.read_text(encoding='utf-8'))
        if m.get('passed') is not True or _sha256_file(npzp) != m['file']['sha256']:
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

    post_grouped = _extract_side_grouped(base, win, sel, 'post')
    post_pack, cids_post = pack_grouped_events(post_grouped)
    post_burst_spec = extract_burst_spectrum(
        post_pack['conn_ptr'], post_pack['t_rel_ns'], post_pack['ord_arr'], post_pack['dir_arr'], post_pack['bytes_arr'],
    )

    pre_to_post_raw = np.full(MAX_CONNS, -1, dtype=np.int16)
    out_metas = []
    if need_pre:
        pre_grouped = _extract_side_grouped(base, win, sel, 'pre')
        pre_pack, cids_pre = pack_grouped_events(pre_grouped)
        pre_wf = build_subflow_waterfall(
            pre_pack['conn_ptr'], pre_pack['t_rel_ns'], pre_pack['ord_arr'], pre_pack['dir_arr'], pre_pack['bytes_arr'], None,
        )
        pre_to_post_raw = _map_pre_flows_to_post_slots(base, sel, cids_pre, cids_post)
        pre_npz = items_dir / f'{sid}_pre_mux.npz'
        np.savez_compressed(
            pre_npz,
            conn_feat=pre_wf['conn_feat'],
            conn_mask=pre_wf['conn_mask'],
            visit_vec=pre_wf['visit_vec'],
            pre_to_post_raw=pre_to_post_raw,
            n_total_conns=np.int32(len(cids_pre)),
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
            n_total_conns=int(len(cids_pre)),
            n_paired_conns=int(np.count_nonzero(pre_to_post_raw >= 0)),
            file=dict(
                path=pre_npz.relative_to(ROOT).as_posix(),
                sha256=_sha256_file(pre_npz),
                bytes=int(pre_npz.stat().st_size),
            ),
        )
        (items_dir / f'{sid}_pre_meta.json').write_text(json.dumps(m_pre, indent=2), encoding='utf-8')
        out_metas.append(m_pre)

    post_npz = items_dir / f'{sid}_post_mux.npz'
    np.savez_compressed(
        post_npz,
        conn_ptr=post_pack['conn_ptr'],
        t_rel_ns=post_pack['t_rel_ns'],
        ord_arr=post_pack['ord_arr'],
        dir_arr=post_pack['dir_arr'],
        bytes_arr=post_pack['bytes_arr'],
        burst_spec=post_burst_spec,
        n_raw_carriers=np.int32(len(cids_post)),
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
        n_raw_carriers=int(len(cids_post)),
        file=dict(
            path=post_npz.relative_to(ROOT).as_posix(),
            sha256=_sha256_file(post_npz),
            bytes=int(post_npz.stat().st_size),
        ),
    )
    (items_dir / f'{sid}_post_meta.json').write_text(json.dumps(m_post, indent=2), encoding='utf-8')
    out_metas.insert(0, m_post)
    return out_metas


def build_six_protocol_cohort() -> tuple[list[dict], list[dict]]:
    eg = pd.read_parquet(ENTITY_GRAPH_PATH)
    eg4 = eg[eg['protocol'].isin(STREAM_PROTOCOLS)]
    shared4 = int((eg4.groupby('entity_key')['session_id'].nunique() > 1).sum())
    _require(shared4 == 0, f'expected 0 shared carriers in {STREAM_PROTOCOLS}, got {shared4}')

    sessions = pd.read_parquet(SESSIONS_PATH)
    det = sessions[
        (sessions['dataset_role'] == 'detailed')
        & (sessions['protocol'].isin(ALL_PROTOCOLS))
        & (~sessions['domain'].isin(DIRECT_DOMAINS_DETAILED))
    ].copy()
    _require(len(det) == 420 and det['domain'].nunique() == 14, f'expected Detailed-420/14, got {len(det)}/{det["domain"].nunique()}')
    det_dom14 = set(det['domain'].unique())
    excluded_cal_doms = det_dom14 | COUSIN_DOMAINS

    sites_broad = yaml.safe_load(SITES_BROAD_YAML.read_text(encoding='utf-8'))['sites']
    url2meta = {s['url']: s for s in sites_broad}
    bv = pq.read_table(BROAD_VISITS_PATH).to_pylist()
    proxy_urls = {r['url'] for r in bv if r['route'] == 'proxy_success'}

    brd = sessions[
        (sessions['dataset_role'] == 'broad')
        & (sessions['protocol'].isin(ALL_PROTOCOLS))
        & (sessions['url'].isin(proxy_urls))
    ].copy()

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
            need_pre=bool(int(r.repetition) != 2),  # NEVER extract rep2 Pre!
        ))

    broad15 = []
    for r in brd.sort_values(['protocol', 'url', 'session_id']).itertuples():
        bm = url2meta[str(r.url)]
        dom = str(bm['domain'])
        if dom in excluded_cal_doms:
            continue
        broad15.append(dict(
            cohort='broad_disjoint15',
            session_id=str(r.session_id),
            protocol=str(r.protocol),
            domain=dom,
            content_id=f'broad::{bm["page_type"]}',
            url=str(r.url),
            repetition=int(r.repetition),
            manifest_relative=str(r.manifest_relative),
            need_pre=True,
        ))
    _require(len(broad15) == 102 and len({v['domain'] for v in broad15}) == 15,
             f'expected 102 Broad-Disjoint-15 visits (17 x 6), got {len(broad15)}')
    visits.extend(broad15)

    items_dir = CACHE_DIR / 'items'
    items_dir.mkdir(parents=True, exist_ok=True)
    tasks = [dict(items_dir=str(items_dir), **v) for v in visits]
    return visits, tasks


def prepare_all(*, workers: int = 6) -> dict:
    assert_disk_budget(MUX_ROOT)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    visits, tasks = build_six_protocol_cohort()
    started = time.perf_counter()
    entries = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(_extract_visit_worker, t) for t in tasks]
        for idx, fut in enumerate(as_completed(futures), 1):
            entries.extend(fut.result())
            if idx % 100 == 0 or idx == len(tasks):
                print(f'[Mux Cache] {idx}/{len(tasks)} visits ({len(entries)} sides) ready ({time.perf_counter() - started:.1f}s)', flush=True)

    entries.sort(key=lambda x: (x['cohort'], x['protocol'], x['domain'], x['repetition'], x['session_id'], x['side']))
    total_bytes = sum(e['file']['bytes'] for e in entries)
    free_gb, used_mb = assert_disk_budget(MUX_ROOT)

    inv = dict(
        passed=True,
        seconds=round(time.perf_counter() - started, 2),
        visits_count=len(visits),
        total_sides=len(entries),
        cache_payload_mb=round(total_bytes / (1024.0 ** 2), 2),
        mux_root_used_mb=round(used_mb, 2),
        workspace_free_gb=round(free_gb, 2),
        visits=visits,
        entries={f'{e["session_id"]}:{e["side"]}': e for e in entries},
    )
    (CACHE_DIR / 'inventory.json').write_text(json.dumps(inv, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'[Mux Cache Done] {len(entries)} sides, cache={inv["cache_payload_mb"]:.2f} MB, '
          f'F: free={free_gb:.2f} GB ({inv["seconds"]}s)', flush=True)
    return inv


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=6)
    args = parser.parse_args()
    prepare_all(workers=max(1, min(8, int(args.workers))))


if __name__ == '__main__':
    main()
