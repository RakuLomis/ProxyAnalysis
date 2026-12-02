"""TCP+UDP observation revision; the frozen v1 TCP parser stays unchanged.

UDP contributes only the six registered IP fields.  Its transport length and
identity are audit metadata, never fabricated TCP/TLS values or a sixth expert.
"""
from collections import Counter
from hashlib import sha256

from proxy_analysis.extend_calibration.reassembly import StrictIPv4
from proxy_analysis.parsing import decode_packet
from proxy_analysis.parsing.packet_decoder import _strip_link_header

from . import extract_fields as v1


SCHEMA_VERSION = 'PTT-Full-IDFree-v2'
EXTRACTOR_VERSION = 'TCPUDP-native-two-pass-1'
FIELDS = v1.FIELDS
IP_FIELDS = FIELDS[:6]


def _udp(pcap_path, *, eligible_connections, window_ns, original_w_ordinals, guard):
    if eligible_connections is not None and not any(key[0] == 'udp' for key in eligible_connections):
        return [], dict(counts={}, hard_failures=[], ipv4_fragment_stats={},
                        ipv4_fragment_provenance=[], skipped_no_eligible_UDP=True)
    eligible = eligible_connections
    addresses = None if eligible is None else {(key[1], key[3]) for key in eligible if key[0] == 'udp'}
    rows, counts, hard = [], Counter(), set()
    fragments = StrictIPv4()
    for raw in v1._records(pcap_path):
        guard()
        counts['UDP_pass_raw_packets'] += 1
        if window_ns is not None and not window_ns[0] <= raw.timestamp_ns < window_ns[1]:
            counts['UDP_outside_window'] += 1
            continue
        record = raw
        packet = decode_packet(record.link_type, record.packet_data)
        if packet.ip_protocol != 17:
            continue
        if addresses is not None and (packet.ip_src, packet.ip_dst) not in addresses:
            counts['UDP_outside_carrier_addresses'] += 1
            continue
        fragment = bool(packet.ip_fragment_offset or packet.ip_more_fragments)
        if fragment:
            if packet.ip_version == 4:
                record = fragments.feed(record, _strip_link_header(record.link_type, record.packet_data))
                if record is None:
                    continue
                counts['UDP_ipv4_reassembled_datagrams'] += 1
                packet = decode_packet(record.link_type, record.packet_data)
            else:
                counts['UDP_unsupported_ipv6_fragments'] += 1
                hard.add('UDP_unsupported_ipv6_fragments')
                continue
        if packet.transport_protocol != 'udp' or packet.decode_status != 'ok':
            counts['UDP_undecodable'] += 1
            hard.add('UDP_selected_addresses_undecodable')
            continue
        key = ('udp', packet.ip_src, packet.src_port, packet.ip_dst, packet.dst_port)
        canonical = v1.connection_tuple(*key)
        direction, basis = v1._direction(eligible, key, canonical)
        if direction is None:
            counts['UDP_outside_carrier_scope'] += 1
            continue
        counts['UDP_selected_packets'] += 1
        ip = _strip_link_header(record.link_type, record.packet_data)
        if record.captured_len < record.original_len or len(ip) < packet.ip_total_len:
            counts['UDP_selected_truncation'] += 1
            hard.add('UDP_selected_truncation')
            continue
        actual = packet.ip_total_len-packet.ip_header_len
        if actual != packet.udp_length:
            counts['UDP_declared_length_mismatch'] += 1
            hard.add('UDP_declared_length_mismatch')
            continue
        values = dict(zip(IP_FIELDS, (packet.ip_version, packet.ip_header_len,
                                     packet.ip_total_len, None, packet.ip_fragment_offset,
                                     packet.ip_protocol)))
        if packet.ip_version == 4:
            values['ip.flags'] = int.from_bytes(ip[6:8], 'big') >> 13
        else:
            del values['ip.flags']
        if not set(values) <= set(IP_FIELDS) or any(not isinstance(value, int) or value < 0
                                                   for value in values.values()):
            raise ValueError('UDP may contribute only observed, nonnegative integer IP fields')
        identity = ('udp', record.section_index, record.interface_id, canonical)
        rows.append(dict(ordinal=record.packet_ordinal, timestamp_ns=record.timestamp_ns,
                         conn_key=sha256(repr(identity).encode()).hexdigest(),
                         direction=direction, direction_basis=basis, network='udp',
                         payload_bytes=packet.transport_payload_len,
                         transport_payload_bytes=packet.transport_payload_len, values=values,
                         is_original_W_member=(record.packet_ordinal in original_w_ordinals)
                         if original_w_ordinals is not None else None))
        counts['UDP_payload_bytes'] += packet.transport_payload_len
    guard()
    hard.update('UDP_ipv4:'+reason for reason in fragments.finish())
    return rows, dict(counts=dict(counts), hard_failures=sorted(hard),
                     ipv4_fragment_stats=dict(fragments.stats),
                     ipv4_fragment_provenance=fragments.provenance, skipped_no_eligible_UDP=False)


def extract(pcap_path, *, eligible_connections=None, window_ns=None,
            original_w_ordinals=None, guard=lambda: None, tcp_control_policy=None):
    """Frozen v1 TCP projection plus IP-only UDP, with a single parent pool.

    Carrier keys/directions, window and one-based ordinals follow v1 exactly.
    The caller samples the merged records once; this module never gives UDP
    a separate packet budget or fills absent TCP/TLS fields with real zeros.
    """
    ordinals = None if original_w_ordinals is None else set(original_w_ordinals)
    tcp = v1.extract(pcap_path, eligible_connections=eligible_connections, window_ns=window_ns,
                     original_w_ordinals=ordinals, guard=guard, tcp_control_policy=tcp_control_policy)
    for row in tcp['records']:
        row['network'] = 'tcp'
        row['payload_bytes'] = row['values']['tcp.len']
        row['transport_payload_bytes'] = row['values']['tcp.len']
    udp, udp_summary = _udp(pcap_path, eligible_connections=eligible_connections, window_ns=window_ns,
                            original_w_ordinals=ordinals, guard=guard)
    rows = sorted([*tcp['records'], *udp], key=lambda row: (row['timestamp_ns'], row['ordinal']))
    seen = [row['ordinal'] for row in rows]
    if len(set(seen)) != len(seen):
        raise ValueError('one datagram ordinal was counted more than once across TCP and UDP')
    counts = dict(tcp['summary']['counts'])
    counts.update(udp_summary['counts'])
    hard = [*tcp['summary']['hard_failures'], *udp_summary['hard_failures']]
    matched = {row['ordinal'] for row in rows if row['is_original_W_member']}
    missing = None if ordinals is None else sorted(ordinals-matched)
    if missing:
        hard.append('original_W_members_not_fully_accounted')
    summary = dict(tcp['summary'])
    summary.update(schema_version=SCHEMA_VERSION, extractor_version=EXTRACTOR_VERSION,
        field_names=list(FIELDS), counts=counts,
        records=len(rows), connections=len({row['conn_key'] for row in rows}),
        tcp_rows=len(tcp['records']), udp_rows=len(udp),
        tcp_payload_bytes=sum(row['payload_bytes'] for row in tcp['records']),
        udp_payload_bytes=sum(row['payload_bytes'] for row in udp),
        original_W_requested_rows=None if ordinals is None else len(ordinals),
        matched_W_TCP_rows=sum(bool(row['is_original_W_member']) for row in tcp['records']),
        matched_W_UDP_rows=sum(bool(row['is_original_W_member']) for row in udp),
        matched_W_rows=len(matched), original_W_missing_ordinals=missing,
        raw_capture_passes=1+int(not udp_summary['skipped_no_eligible_UDP']),
        UDP_summary=udp_summary, hard_failures=sorted(set(hard)), passed=not hard,
        observation='full registered TCP+UDP datagrams; UDP activates only the IP expert',
        udp_identity='capture-local canonical five-tuple, no TCP lifecycle assumptions',
        raw_payload_persisted=False)
    return dict(records=rows, tls_records=tcp['tls_records'], summary=summary)
