"""Native fixed-field extraction for PTT-Full-IDFree-v1.

The returned numerical dictionaries contain only the 29 registered fields.
Connection identities and timestamps are separate audit metadata.  Callers
remain responsible for authenticating file access and the frozen carrier set.
"""
from collections import Counter
from collections.abc import Mapping
from hashlib import sha256
from pathlib import Path
import struct

from proxy_analysis.parsing import PcapNgReader, decode_packet
from proxy_analysis.parsing.pcapng import CaptureRecord
from proxy_analysis.parsing.packet_decoder import _strip_link_header
from proxy_analysis.extend_calibration.reassembly import StrictIPv4
from proxy_analysis.pathutils import filesystem_path

from .tls_stream import StrictTLSStream, TLS_FIELDS


SCHEMA_VERSION = 'PTT-Full-IDFree-v1-native-1'
FIELDS = (
    'ip.version', 'ip.hdr_len', 'ip.len', 'ip.flags', 'ip.frag_offset', 'ip.proto',
    'tcp.len', 'tcp.hdr_len', 'tcp.flags', 'tcp.window_size_value', 'tcp.urgent_pointer',
    'tcp.options.mss_val', 'tcp.options.wscale.shift', 'tcp.options.sack_perm',
    *TLS_FIELDS,
)
assert len(FIELDS) == 29 and len(set(FIELDS)) == 29


def reverse_tuple(key):
    return key[0], key[3], key[4], key[1], key[2]


def connection_tuple(network, src, sport, dst, dport):
    """Capture-local unordered key for audit, never a numerical feature."""
    a, b = sorted(((str(src), int(sport)), (str(dst), int(dport))))
    return str(network), a[0], a[1], b[0], b[1]


def _records(path):
    path = Path(path)
    with open(filesystem_path(path), 'rb') as stream:
        magic = stream.read(4)
        stream.seek(0)
        if magic == b'\x0a\x0d\x0d\x0a':
            yield from PcapNgReader(stream)
            return
        formats = {b'\xd4\xc3\xb2\xa1': ('<', 1000), b'\xa1\xb2\xc3\xd4': ('>', 1000),
                   b'\x4d\x3c\xb2\xa1': ('<', 1), b'\xa1\xb2\x3c\x4d': ('>', 1)}
        if magic not in formats:
            raise ValueError('unsupported capture format')
        endian, resolution = formats[magic]
        header = stream.read(24)
        if len(header) != 24:
            raise ValueError('truncated PCAP header')
        link_type = struct.unpack(endian+'I', header[20:24])[0] & 0xffff
        ordinal = 0
        while True:
            header = stream.read(16)
            if not header:
                return
            if len(header) != 16:
                raise ValueError('truncated PCAP packet header')
            seconds, ticks, captured, original = struct.unpack(endian+'IIII', header)
            data = stream.read(captured)
            if len(data) != captured:
                raise ValueError('truncated PCAP packet body')
            ordinal += 1
            yield CaptureRecord(0, 0, link_type, ordinal, seconds*1_000_000_000+ticks*resolution,
                                captured, original, data)


def _direction(eligible, key, canonical):
    if eligible is None:
        return (1 if key == canonical else -1), 'canonical_endpoint_audit_only'
    if key not in eligible:
        return None, None
    if not isinstance(eligible, Mapping):
        return (1 if key == canonical else -1), 'canonical_endpoint_audit_only'
    value = eligible[key]
    if isinstance(value, int) and value in (-1, 1):
        return value, 'authenticated_carrier_client_relative'
    if isinstance(value, (set, frozenset, list, tuple)):
        directions = {int(item[1]) for item in value if isinstance(item, (list, tuple)) and len(item) == 2}
        if len(directions) == 1 and next(iter(directions)) in (-1, 1):
            return next(iter(directions)), 'authenticated_carrier_client_relative'
    raise ValueError('carrier mapping must provide one unambiguous signed direction')


def _tcp_options(raw):
    values, audit = {}, Counter()
    offset = 0
    while offset < len(raw):
        kind = raw[offset]
        if kind == 0:
            break
        if kind == 1:
            offset += 1
            continue
        if offset+2 > len(raw):
            audit['malformed_tcp_options'] += 1
            break
        length = raw[offset+1]
        if length < 2 or offset+length > len(raw):
            audit['malformed_tcp_options'] += 1
            break
        body = raw[offset+2:offset+length]
        if kind == 2 and length == 4:
            values.setdefault('tcp.options.mss_val', int.from_bytes(body, 'big'))
        elif kind == 3 and length == 3:
            values.setdefault('tcp.options.wscale.shift', body[0])
        elif kind == 4 and length == 2:
            values.setdefault('tcp.options.sack_perm', 1)
        elif kind == 8 and length == 10:
            audit['tcp_timestamp_present'] += 1
        offset += length
    return values, audit


def _scalar(value):
    if isinstance(value, (tuple, list)):
        return int(value[0]) if value else None
    return int(value)


def extract(pcap_path, *, eligible_connections=None, window_ns=None,
            original_w_ordinals=None, guard=lambda: None, tcp_control_policy=None):
    """Read an authorized capture and project the frozen carrier/window scope.

    eligible_connections: directed five-tuples ``('tcp',src,sport,dst,dport)``
    or a mapping from them to client-relative +/-1.  None means all TCP.
    Ordinals are one-based, exactly like the project's PcapNgReader.
    """
    if window_ns is not None and not (len(window_ns) == 2 and window_ns[0] < window_ns[1]):
        raise ValueError('window must be a nonempty half-open nanosecond interval')
    if tcp_control_policy is not None:
        from .tcp_control import POLICY, ZeroWindowProbeObserver
        if tcp_control_policy != POLICY:
            raise ValueError('unregistered TCP control interpretation policy')
    eligible = eligible_connections
    w_ordinals = None if original_w_ordinals is None else set(original_w_ordinals)
    result, tls_rows, counts, states = [], [], Counter(), {}
    stream_audits = []
    control_audits = []
    def finish_control(state):
        observer = state.get('control')
        if observer is None:
            return
        replay_control(state, observer.finish())
        control_audits.append(dict(conn_key=state['conn_key'], in_window=state['in_window'], **observer.audit()))

    def replay_control(state, packets):
        for held in packets:
            stream = state['streams'][held['direction']]
            parsed = stream.feed(**{key: value for key, value in held.items() if key != 'direction'})
            if parsed:
                raise ValueError('a provisional old-byte control candidate unexpectedly introduced new TLS records')
    fragments = StrictIPv4()
    fragment_window_seen = False
    eligible_addresses = None if eligible is None else {(key[1], key[3]) for key in eligible}
    for raw_record in _records(pcap_path):
        guard()
        counts['raw_packets'] += 1
        in_window = window_ns is None or window_ns[0] <= raw_record.timestamp_ns < window_ns[1]
        if not in_window:
            counts['outside_window'] += 1
        record = raw_record
        packet = decode_packet(record.link_type, record.packet_data)
        fragment = bool(packet.ip_fragment_offset or packet.ip_more_fragments)
        if fragment:
            if eligible_addresses is not None and (packet.ip_src, packet.ip_dst) not in eligible_addresses:
                counts['unselected_fragments'] += 1
                continue
            fragment_window_seen |= in_window
            if packet.ip_version == 4:
                record = fragments.feed(record, _strip_link_header(record.link_type, record.packet_data))
                if record is None:
                    continue
                counts['ipv4_reassembled_datagrams'] += 1
                packet = decode_packet(record.link_type, record.packet_data)
            else:
                counts['unsupported_ipv6_fragments' if in_window else 'context_unsupported_ipv6_fragments'] += 1
                continue
        if packet.decode_status == 'failed':
            counts['decode_failures'] += 1
        if packet.transport_protocol != 'tcp' or packet.decode_status != 'ok':
            counts['non_tcp_or_undecodable'] += 1
            continue
        key = ('tcp', packet.ip_src, packet.src_port, packet.ip_dst, packet.dst_port)
        canonical = connection_tuple(*key)
        direction, direction_basis = _direction(eligible, key, canonical)
        if direction is None:
            counts['outside_carrier_scope'] += 1
            continue
        counts['selected_tcp_packets'] += 1
        counts['selected_in_window' if in_window else 'selected_context_packets'] += 1
        ip = _strip_link_header(record.link_type, record.packet_data)
        if record.captured_len < record.original_len or len(ip) < packet.ip_total_len:
            counts['selected_truncated_packets' if in_window else 'context_truncated_packets'] += 1
            continue
        offset = packet.ip_header_len+packet.transport_header_len
        payload = ip[offset:packet.ip_total_len]
        if len(payload) != packet.transport_payload_len:
            raise ValueError('transport payload byte count is inconsistent')
        flags = int(packet.tcp_flags_raw)
        canonical_direction = 1 if key == canonical else -1
        state_key = record.section_index, record.interface_id, canonical
        state = states.get(state_key)
        initial_syn = bool(flags & 2 and not flags & 16)
        new_epoch = state is None or (initial_syn and (state['closed'] or
            (canonical_direction in state['syn'] and state['syn'][canonical_direction] != packet.tcp_seq)))
        if new_epoch:
            if state is not None:
                finish_control(state)
                for old_direction, stream in state['streams'].items():
                    audit = stream.finish()
                    counts['tls_status:'+audit['status']] += 1
                    stream_audits.append(dict(conn_key=state['conn_key'], in_window=state['in_window'],
                                             canonical_direction=old_direction, **audit))
            epoch = 0 if state is None else state['epoch']+1
            conn_key = sha256(repr((*state_key, epoch)).encode()).hexdigest()
            state = dict(epoch=epoch, conn_key=conn_key, syn={}, closed=False, streams={}, in_window=False)
            if tcp_control_policy is not None:
                state['control'] = ZeroWindowProbeObserver()
            states[state_key] = state
        state['in_window'] |= in_window
        if flags & 2:
            state['syn'][canonical_direction] = packet.tcp_seq
        values = {'ip.version': packet.ip_version, 'ip.hdr_len': packet.ip_header_len,
                  'ip.len': packet.ip_total_len, 'ip.frag_offset': packet.ip_fragment_offset,
                  'ip.proto': packet.ip_protocol, 'tcp.len': packet.transport_payload_len,
                  'tcp.hdr_len': packet.transport_header_len, 'tcp.flags': flags,
                  'tcp.window_size_value': packet.tcp_window_raw,
                  'tcp.urgent_pointer': packet.tcp_urgent_pointer}
        # IPv6 has no IPv4 flags word.  Its absence remains a missing field;
        # total length/header length/protocol have explicit normalized meaning.
        if packet.ip_version == 4:
            values['ip.flags'] = int.from_bytes(ip[6:8], 'big') >> 13
        options, option_audit = _tcp_options(packet.tcp_options_raw or b'')
        values.update(options)
        counts.update(option_audit if in_window else {'context_'+key: value for key, value in option_audit.items()})
        stream = state['streams'].setdefault(canonical_direction, StrictTLSStream())
        feed_current = True
        if tcp_control_policy is not None:
            decision = state['control'].observe(direction=canonical_direction, seq=packet.tcp_seq,
                ack=packet.tcp_ack, flags=flags, window=packet.tcp_window_raw,
                payload=payload, ordinal=record.packet_ordinal, timestamp_ns=record.timestamp_ns)
            replay_control(state, decision['replay'])
            feed_current = decision['feed_current']
        parsed = (stream.feed(seq=packet.tcp_seq, payload=payload, ordinal=record.packet_ordinal,
                              timestamp_ns=record.timestamp_ns, syn=bool(flags & 2)) if feed_current else [])
        visible = [item for item in parsed if in_window and item['complete_ordinal'] == record.packet_ordinal]
        for item in visible:
            item.update(conn_key=state['conn_key'], direction=direction)
            tls_rows.append(item)
        if visible:
            earliest = min(visible, key=lambda item: item['byte_start'])
            values.update({'tls.record.content_type': earliest['content_type'],
                           'tls.record.version': earliest['version'], 'tls.record.length': earliest['length']})
            handshakes = [h for item in visible for h in item['handshakes']]
            if handshakes:
                for field, value in handshakes[0].items():
                    scalar = _scalar(value)
                    if scalar is not None:
                        values[field] = scalar
        if not set(values) <= set(FIELDS) or any(not isinstance(v, int) or v < 0 for v in values.values()):
            raise ValueError('only nonnegative integer values of the registered 29 fields are admissible')
        if in_window:
            result.append(dict(ordinal=record.packet_ordinal, timestamp_ns=record.timestamp_ns,
                           conn_key=state['conn_key'], direction=direction, direction_basis=direction_basis,
                           values=values, is_original_W_member=(record.packet_ordinal in w_ordinals)
                           if w_ordinals is not None else None))
        if flags & 5:
            state['closed'] = True
    guard()
    for state in states.values():
        finish_control(state)
        for direction, stream in state['streams'].items():
            audit = stream.finish()
            counts['tls_status:'+audit['status']] += 1
            stream_audits.append(dict(conn_key=state['conn_key'], in_window=state['in_window'],
                                     canonical_direction=direction, **audit))
    fragment_failures = fragments.finish()
    hard = [name for name in ('unsupported_ipv6_fragments', 'selected_truncated_packets',
                              'malformed_tcp_options') if counts[name]]
    if fragment_window_seen:
        hard.extend('ipv4:'+name for name in fragment_failures)
    hard.extend('tls:'+audit['status'] for audit in stream_audits
                if audit['in_window'] and audit['status'] in ('overlap_content_conflict', 'pending_byte_budget_exceeded',
                                       'payload_before_syn_origin_or_sequence_span_ambiguous',
                                       'multiple_syn_origins_in_direction'))
    summary = dict(schema_version=SCHEMA_VERSION, field_names=list(FIELDS), counts=dict(counts),
                   records=len(result), connections=len({row['conn_key'] for row in result}),
                   tls_records=len(tls_rows), tls_streams=stream_audits,
                   ipv4_fragment_stats=dict(fragments.stats),
                   ipv4_fragment_provenance=fragments.provenance,
                   hard_failures=sorted(set(hard)), passed=not hard,
                   ordinal_base=1, numerical_identity_fields=0,
                   ipv6_contract='total bytes includes fixed header; header length includes extension headers; flags absent',
                   raw_payload_persisted=False)
    if tcp_control_policy is not None:
        summary['TCP_control_policy'] = tcp_control_policy
        summary['TCP_control_audits'] = control_audits
    return dict(records=result, tls_records=tls_rows, summary=summary)
