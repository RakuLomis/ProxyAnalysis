"""Read-only W transport accounting for the 24 authorized F1 pilot visits.

This does not widen Full-TCP input, rebuild caches, fit models, or read any
validation/test pre.  Numerical reads are restricted to the sealed pilot's
S2-DOM-pooled-1, inner-repeat-2 training members on the two approved sides.
"""
from collections import Counter, defaultdict
import json
import time

import pyarrow.parquet as pq

from proxy_analysis.extend_calibration.reassembly import NormalizedReader
from proxy_analysis.parsing import decode_packet

from . import common as c


DESTINATION = c.OUT/'diagnostics/pilot-transport-W-coverage.json'
PER_SIDE = c.OUT/'diagnostics/pilot-transport-W-coverage'
SIDES = ('post', 'pre')


def _mapping(book, row, side, clock, reads):
    """The original W carrier roster, including UDP, used only for auditing."""
    captures = book['captures'][row['session_id']]
    complete_ref, scope_ref = captures['complete'], captures['scope']
    complete = c.read(c.ROOT/complete_ref['path'], complete_ref['sha256'])
    scope = c.read(c.ROOT/scope_ref['path'], scope_ref['sha256'])
    home = (c.ROOT/captures[side]['path']).parent.parent
    hashes = complete['input_hashes']
    def metadata(relative):
        clock.guard()
        path = home/relative
        value = c.read(path, hashes[relative])
        reads.append(dict(kind='authenticated_metadata', path=path.relative_to(c.ROOT).as_posix(),
                          sha256=hashes[relative], session_id=row['session_id'], side=side))
        return value
    index = metadata('analysis/flow-index.json')
    selected = set(scope['selected_logical_ids'])
    flows = [flow for flow in index['items'] if flow['conn_id'] in selected]
    c.require(len(flows) == len(selected), 'exact frozen logical carrier roster')
    mapping = defaultdict(set)
    def add(flow):
        key = (flow.get('network'), flow.get('src_ip'), flow.get('src_port'),
               flow.get('dst_ip'), flow.get('dst_port'))
        if key[0] not in ('tcp', 'udp'):
            return
        c.require(all(value is not None and value != '' for value in key), 'complete audit transport tuple')
        mapping[key].add(1)
        mapping[(key[0], key[3], key[4], key[1], key[2])].add(-1)
    for flow in flows:
        if side == 'pre':
            add(flow['pre_flow'])
        else:
            for path in flow['carrier_binding'].get('physical_paths') or [flow['post_flow']]:
                add(path)
    if side == 'post':
        summary = metadata('analysis/summary.json')
        snapshots = summary.get('trace_snapshot', {}).get('traces', [])
        c.require(len(snapshots) == 1 and snapshots[0].get('barrier_verified'), 'verified trace barrier')
        snapshot = snapshots[0]
        causal = set(snapshot.get('causal_tail_event_seqs', []))
        path = home/'raw/mihomo-trace.jsonl'
        c.require(c.file_hash(path, clock.guard) == hashes['raw/mihomo-trace.jsonl'], 'unchanged trace metadata')
        reads.append(dict(kind='authenticated_trace_metadata', path=path.relative_to(c.ROOT).as_posix(),
                          sha256=hashes['raw/mihomo-trace.jsonl'], session_id=row['session_id'], side=side))
        with c.fs(path).open(encoding='utf-8') as stream:
            for line in stream:
                if '"carrier_id"' not in line:
                    continue
                event = json.loads(line)
                sequence = event.get('event_seq')
                if (not isinstance(sequence, int) or
                        not (sequence <= snapshot['cutoff_event_seq'] or sequence in causal) or
                        event.get('carrier_id') not in scope['carriers']):
                    continue
                for flow in event.get('carrier_paths', []):
                    add(flow)
                if event.get('post_flow'):
                    add(event['post_flow'])
    c.require(mapping and all(len(values) == 1 for values in mapping.values()),
              'one signed direction per audit transport tuple')
    return {key: next(iter(values)) for key, values in mapping.items()}


def _one(book, row, side, p1_endpoint, authority, clock):
    started = time.perf_counter()
    sid = row['session_id']
    capture = book['captures'][sid][side]
    endpoint = p1_endpoint[sid, side]
    c.require(endpoint['input'] == capture and endpoint['window'] == [row['start_ns'], row['end_ns']],
              'P1 cached endpoint matches exact capture and window')
    cache_ref = endpoint['files']['raw_fields']
    c.require(c.file_hash(c.ROOT/cache_ref['path'], clock.guard) == cache_ref['sha256'], 'sealed TCP field table')
    cached = pq.ParquetFile(c.fs(c.ROOT/cache_ref['path'])).read(
        columns=['ordinal', 'timestamp_ns', 'direction', 'is_original_W_member', 'tcp.len']).to_pylist()
    tcp_rows = {int(value['ordinal']): value for value in cached}
    c.require(len(tcp_rows) == len(cached), 'no duplicate TCP datagram ordinals')
    relative = f'outputs/extend-calibration-20260930/run-01/extraction-03/sessions/{sid}/{side}-W-events.parquet'
    w_hash = authority[relative]
    c.require(c.file_hash(c.ROOT/relative, clock.guard) == w_hash, 'sealed old W values')
    table = pq.ParquetFile(c.fs(c.ROOT/relative)).read(
        columns=['raw_packet_ordinal', 'timestamp_ns', 'direction', 'payload_bytes']).to_pylist()
    old = {int(value['raw_packet_ordinal']): value for value in table}
    c.require(len(old) == len(table), 'one old W event per raw/datagram ordinal')
    reads = [dict(kind='sealed_W_events', path=relative, sha256=w_hash, session_id=sid, side=side),
             dict(kind='sealed_TCP_field_cache', **cache_ref, session_id=sid, side=side)]
    mapping = _mapping(book, row, side, clock, reads)
    path = c.ROOT/capture['path']
    c.require(c.file_hash(path, clock.guard) == capture['sha256'], 'registered raw capture bytes')
    reads.append(dict(kind='authorized_raw_capture', **capture, session_id=sid, side=side,
                      arm='Full-P', split='train', scope_id='S2-DOM-pooled-1', inner_repeat=2,
                      validation_pre_reads=0, outer_test_pre_reads=0))
    reader = NormalizedReader(path, row['start_ns'], row['end_ns'], {(key[1], key[3]) for key in mapping})
    counts, payload, mismatch = Counter(), Counter(), Counter()
    seen = set()
    for record in reader:
        clock.guard()
        in_window = row['start_ns'] <= record.timestamp_ns < row['end_ns']
        packet = decode_packet(record.link_type, record.packet_data)
        network = packet.transport_protocol or packet.decode_status
        if in_window:
            counts['observed_window_'+network] += 1
        if record.packet_ordinal not in old:
            continue
        event = old[record.packet_ordinal]
        c.require(record.packet_ordinal not in seen, 'one normalized packet per W event')
        seen.add(record.packet_ordinal)
        counts['W_'+network] += 1
        payload['W_'+network] += int(event['payload_bytes'])
        key = (packet.transport_protocol, packet.ip_src, packet.src_port, packet.ip_dst, packet.dst_port)
        mismatch['timestamp'] += int(record.timestamp_ns != event['timestamp_ns'])
        mismatch['payload_length'] += int(packet.transport_payload_len != event['payload_bytes'])
        mismatch['outside_frozen_window'] += int(not in_window)
        mismatch['not_TCP_or_UDP'] += int(network not in ('tcp', 'udp'))
        mismatch['outside_frozen_carrier'] += int(key not in mapping)
        if key in mapping:
            mismatch['direction'] += int(mapping[key] != event['direction'])
        if network == 'tcp':
            mismatch['W_TCP_missing_from_new_cache'] += int(record.packet_ordinal not in tcp_rows)
            if record.packet_ordinal in tcp_rows:
                new = tcp_rows[record.packet_ordinal]
                mismatch['cache_timestamp'] += int(new['timestamp_ns'] != event['timestamp_ns'])
                mismatch['cache_payload_length'] += int(new['tcp.len'] != event['payload_bytes'])
                mismatch['cache_direction'] += int(new['direction'] != event['direction'])
                mismatch['cache_W_flag'] += int(not new['is_original_W_member'])
        elif network == 'udp':
            mismatch['UDP_present_as_TCP_cache_row'] += int(record.packet_ordinal in tcp_rows)
    mismatch['W_ordinal_not_observed'] = len(set(old)-seen)
    mismatch['TCP_cache_W_member_not_in_W'] = sum(bool(row['is_original_W_member']) and ordinal not in old
                                                for ordinal, row in tcp_rows.items())
    total_bytes = sum(payload.values())
    passed = not any(mismatch.values()) and counts['W_tcp']+counts['W_udp'] == len(old)
    return dict(session_id=sid, protocol=row['protocol'], content_id=row['content_id'], side=side,
                passed=passed, W_events=len(old), W_payload_bytes=total_bytes,
                counts=dict(counts), payload_bytes=dict(payload), mismatch=dict(mismatch),
                TCP_cache_packets=len(cached), TCP_payload_event_fraction=counts['W_tcp']/len(old),
                TCP_payload_byte_fraction=payload['W_tcp']/total_bytes if total_bytes else None,
                UDP_payload_event_fraction=counts['W_udp']/len(old),
                UDP_payload_byte_fraction=payload['W_udp']/total_bytes if total_bytes else None,
                normalized_fragment_stats=dict(reader.reassembly.stats),
                reads=reads, seconds=time.perf_counter()-started)


def run():
    clock = c.Clock()
    started = time.perf_counter()
    if c.fs(DESTINATION).exists():
        report = c.read(DESTINATION)
        c.require(report['passed'] and len(report['results']) == 48, 'existing diagnostic final seal')
        return report
    p0 = c.read(c.OUT/'p0/complete.json')
    book = c.read(c.ROOT/p0['files']['inventory']['path'], p0['files']['inventory']['sha256'])
    pilot = c.read(c.ROOT/p0['files']['pilot']['path'], p0['files']['pilot']['sha256'])
    p1 = c.read(c.OUT/'p1/complete.json')
    c.require(p0['passed'] and p1['passed'] and pilot['scope_id'] == 'S2-DOM-pooled-1'
              and pilot['inner_repeat'] == 2 and len(pilot['visits']) == 24, 'sealed authorized 24-visit pilot')
    endpoint = {(r['session_id'], r['side']): r for r in p1['results']}
    c.require(len(endpoint) == 48 and set(endpoint) == {(r['session_id'], side) for r in pilot['visits'] for side in SIDES},
              'only 48 sealed pilot sides')
    scope = next(s for s in book['scopes'] if s['id'] == pilot['scope_id'])
    c.require(all(r['session_id'] in scope['train'] and r['session_id'] not in scope['test']
                  and r['repetition'] != pilot['inner_repeat'] for r in pilot['visits']), 'all are legal fitting members')
    authority_name = 'outputs/extend-calibration-20260930/run-01/extraction-03/evidence-review-01/audit.json'
    old = c.read(c.ROOT/authority_name, book['sources'][authority_name])
    authority = {k.replace('\\', '/'): value for k, value in old['inputs'].items()}
    results, members = [], []
    for row in pilot['visits']:
        for side in SIDES:
            clock.guard()
            partial = PER_SIDE/row['session_id']/(side+'.json')
            if c.fs(partial).exists():
                value = c.read(partial)
                c.require(value['session_id'] == row['session_id'] and value['side'] == side,
                          'same partial diagnostic identity')
            else:
                value = _one(book, row, side, endpoint, authority, clock)
                c.put(partial, value)
            members.append(c.desc(partial))
            results.append(value)
            print(json.dumps(dict(done=len(results), sides=48, session_id=row['session_id'],side=side,
                                  passed=value['passed'], W_TCP=value['counts'].get('W_tcp',0),
                                  W_UDP=value['counts'].get('W_udp',0)), separators=(',', ':')), flush=True)
    aggregate = defaultdict(lambda: Counter())
    for value in results:
        target = aggregate[value['protocol'], value['side']]
        target.update(sides=1, W_events=value['W_events'], W_payload_bytes=value['W_payload_bytes'],
                      TCP_cache_packets=value['TCP_cache_packets'])
        for network in ('tcp', 'udp'):
            target['W_'+network+'_events'] += value['counts'].get('W_'+network, 0)
            target['W_'+network+'_payload_bytes'] += value['payload_bytes'].get('W_'+network, 0)
    deployment_summary = []
    for (protocol, side), counts in sorted(aggregate.items()):
        deployment_summary.append(dict(protocol=protocol, side=side, **dict(counts),
            TCP_payload_event_fraction=counts['W_tcp_events']/counts['W_events'],
            TCP_payload_byte_fraction=counts['W_tcp_payload_bytes']/counts['W_payload_bytes']))
    report = dict(passed=all(value['passed'] for value in results), results=results,
        deployment_summary=deployment_summary, members=members, source=c.desc(__file__),
        authority=dict(p0=c.desc(c.OUT/'p0/complete.json'), p1=c.desc(c.OUT/'p1/complete.json'),
                       W_evidence=dict(path=authority_name, sha256=book['sources'][authority_name])),
        scope_id=pilot['scope_id'], inner_repeat=2, arm='Full-P', split='train', visits=24, sides=48,
        actual_outer_test_reads=0, validation_pre_reads=0, other_session_capture_reads=0,
        model_fits=0, cache_or_extractor_mutations=0, diagnostic_seconds=time.perf_counter()-started,
        cumulative_activity_seconds=clock.activity(),
        interpretation='Exact W accounting by observed transport; does not widen frozen Full-TCP input.')
    c.put(DESTINATION, report)
    return report


if __name__ == '__main__':
    result = run()
    print(json.dumps(dict(passed=result['passed'], sides=result['sides'],
                         deployment_summary=result['deployment_summary'],
                         diagnostic_seconds=result['diagnostic_seconds']), indent=2), flush=True)
