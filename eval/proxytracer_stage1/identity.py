"""Audit cross-repeat physical post identity, supplementing archived evidence."""

from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import sys
import time

from . import run, splits


ROOT = run.ROOT
BASE = ROOT/'outputs/extend-calibration-20260930/run-01/extraction-03'
OLD = BASE/'isolation-01'


def _scan(item):
    sys.path.insert(0, str(ROOT/'src'))
    from proxy_analysis.extend_calibration.audit import file_hash, fs_path, path_identity, read
    from proxy_analysis.extend_calibration.extraction_v3 import reverse
    from proxy_analysis.extend_calibration.forensic import flow_tuple
    from proxy_analysis.parsing import PcapNgReader, decode_packet
    from proxy_analysis.parsing.packet_decoder import _strip_link_header

    sid, entity, hashes = item
    raw = fs_path(ROOT/entity['raw_post'])
    home = raw.parent.parent
    splits.require(raw.name == 'phys.pcap' and raw.parent.name == 'raw', 'only registered physical post capture')
    source = run.read(BASE/'sessions'/sid/'complete.json')
    scope = run.read(BASE/'sessions'/sid/'scope.json')
    index = home/'analysis/flow-index.json'
    splits.require(file_hash(raw) == entity['raw_hashes']['post'] == source['input_hashes']['raw/phys.pcap']
                   and file_hash(index) == source['input_hashes']['analysis/flow-index.json'],
                   'post capture or side index changed')
    selected = set(scope['selected_logical_ids'])
    wanted = set(hashes)
    mapping = {}
    for f in read(index)['items']:
        if f['conn_id'] not in selected:
            continue
        for path in f['carrier_binding'].get('physical_paths') or [f['post_flow']]:
            h = path_identity(path)
            if h in wanted:
                key = flow_tuple(path)
                for k, direction in ((key, 1), (reverse(key), -1)):
                    splits.require(k not in mapping or mapping[k] == (h, direction),
                                   'ambiguous registered post path direction')
                    mapping[k] = h, direction
    splits.require({h for h, _ in mapping.values()} == wanted, 'missing registered post path')
    syn, packets, observed = defaultdict(set), set(), defaultdict(int)
    a, b = entity['post_window_ns']
    for rec in PcapNgReader(raw):
        packet = decode_packet(rec.link_type, rec.packet_data)
        key = (packet.transport_protocol, packet.ip_src, packet.src_port, packet.ip_dst, packet.dst_port)
        match = mapping.get(key)
        if match is None:
            continue
        h, direction = match
        flags = packet.tcp_flags_raw or 0
        if direction == 1 and packet.transport_protocol == 'tcp' and flags & 2 and not flags & 16:
            syn[h].add(sha256(f'{h}:{packet.tcp_seq}'.encode()).hexdigest())
        if not a <= rec.timestamp_ns < b:
            continue
        if packet.transport_protocol == 'tcp':
            observed[h] += 1
        if ((packet.transport_payload_len or 0) > 0 and packet.decode_status == 'ok'
                and not (packet.ip_fragment_offset or packet.ip_more_fragments)):
            ip = _strip_link_header(rec.link_type, rec.packet_data)
            if packet.ip_total_len is not None and len(ip) >= packet.ip_total_len:
                packets.add(sha256(ip[:packet.ip_total_len]).digest())
    return sid, syn, packets, sorted(h for h in wanted if observed[h] and not syn[h])


def audit(data, out):
    import pyarrow.parquet as pq

    start = time.monotonic()
    visits = {v['session_id']: v for v in data['visits']}
    entities = data['entities']
    targets = data['post_path_audit']['targets']
    groups = {sid: (row['repetition'], row['fold']) for sid, row in visits.items()}
    syn_owner, packet_owner = {}, {}
    conflicts = {'syn': set(), 'packet': set()}
    packet_count = 0

    def bind(owners, value, sid, kind):
        if value in owners:
            old = owners[value]
            if groups[sid] != groups[old]:
                conflicts[kind].add(tuple(sorted((old, sid))))
        else:
            owners[value] = sid

    for sid in sorted(visits):
        info = entities[sid]['old_post_evidence']
        expected = OLD/'sessions'/f'{sid}.json'
        splits.require(ROOT/info['path'] == expected, 'exact archived SYN evidence roster')
        old = run.read(run.checked(dict(path=info['path'], sha256=info['observed_sha256'])))
        for row in old['syn']:
            if row['side'] == 'post':
                bind(syn_owner, row['syn_signature'], sid, 'syn')
        # Archived audit fingerprints are opaque digests; the archive did not
        # save side per packet. No old capture or pre tensor is opened here.
        column = pq.read_table(OLD/'packets'/f'{sid}.parquet', columns=['packet_hash']).column(0)
        packet_count += len(column)
        for value in column.to_pylist():
            bind(packet_owner, value, sid, 'packet')

    work = [(sid, entities[sid], hashes) for sid, hashes in sorted(targets.items()) if hashes]
    unknown, new_count = {}, 0
    with ProcessPoolExecutor(max_workers=4) as pool:
        for n, (sid, syn, packets, unresolved) in enumerate(pool.map(_scan, work, chunksize=1), 1):
            for signatures in syn.values():
                for sig in signatures:
                    bind(syn_owner, sig, sid, 'syn')
            for value in packets:
                bind(packet_owner, value, sid, 'packet')
            new_count += len(packets)
            if unresolved:
                unknown[sid] = unresolved
            if n % 10 == 0 or n == len(work):
                run.put(out/'progress.json', dict(processed=n, total=len(work)), new=False)
                print(f'ProxyTracer post identity {n}/{len(work)}', flush=True)
    return dict(passed=not any(conflicts.values()), stages=['S1', 'S2', 'S3'],
                scanned_post_captures=len(work), supplemental_path_sessions=sum(len(w[2]) for w in work),
                archived_packet_fingerprints=packet_count, supplemental_packet_fingerprints=new_count,
                conflicts={k: sorted(v) for k, v in conflicts.items()}, tcp_paths_without_observed_syn=unknown,
                limitation='post-only selected-path supplemental scan; historical packet digests lack side tags; '
                           'no complete TCP-birth proof for paths with no observed SYN',
                pre_raw_captures_opened=0, seconds=time.monotonic()-start)
