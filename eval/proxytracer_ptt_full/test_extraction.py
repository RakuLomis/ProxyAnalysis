"""Self-generated capture tests: no dataset paths or real payloads are read."""
from pathlib import Path
import struct
import tempfile
import unittest

from .extract_fields import extract, FIELDS
from .tls_stream import StrictTLSStream


def _temporary_directory():
    root = Path(__file__).resolve().parents[2]/'outputs/proxytracer-ptt-full/synthetic-tests'
    root.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=root)


def hello_record():
    body = b'\x03\x03'+b'\x42'*32+b'\x00'+b'\x00\x02\x13\x01'+b'\x01\x00'+b'\x00\x00'
    hello = b'\x01'+len(body).to_bytes(3, 'big')+body
    return b'\x16\x03\x03'+len(hello).to_bytes(2, 'big')+hello


def application_record():
    return b'\x17\x03\x03\x00\x04test'


def tcp_packet(*, seq=100, flags=0x18, payload=b'', options=b'', ipv6=False):
    options += b'\x00'*((-len(options)) % 4)
    tcp = struct.pack('!HHIIHHHH', 42000, 443, seq, 0, ((20+len(options))//4 << 12) | flags,
                      65535, 0, 0)+options+payload
    if ipv6:
        return struct.pack('!IHBB', 6 << 28, len(tcp), 6, 64)+b'\x20\x01'+b'\x00'*14+b'\x20\x02'+b'\x00'*14+tcp
    return struct.pack('!BBHHHBBH4s4s', 0x45, 0, 20+len(tcp), 7, 0x4000, 64, 6, 0,
                       b'\x0a\x00\x00\x01', b'\x01\x01\x01\x01')+tcp


def write_pcap(path, packets):
    with Path(path).open('wb') as stream:
        stream.write(struct.pack('<IHHIIII', 0xa1b23c4d, 2, 4, 0, 0, 65535, 101))
        for i, packet in enumerate(packets):
            stream.write(struct.pack('<IIII', 1, i*1000, len(packet), len(packet)))
            stream.write(packet)


def write_pcapng(path, packets):
    def block(kind, body):
        size = 12+len(body)
        return struct.pack('<II', kind, size)+body+struct.pack('<I', size)
    data = block(0x0a0d0d0a, struct.pack('<IHHq', 0x1a2b3c4d, 1, 0, -1))
    options = struct.pack('<HH', 9, 1)+b'\x09\x00\x00\x00'+struct.pack('<HH', 0, 0)
    data += block(1, struct.pack('<HHI', 101, 0, 65535)+options)
    for ordinal, packet in enumerate(packets, 1):
        body = struct.pack('<IIIII', 0, 0, ordinal*123, len(packet), len(packet))
        data += block(6, body+packet+b'\x00'*((-len(packet)) % 4))
    Path(path).write_bytes(data)


class StrictStreamTests(unittest.TestCase):
    def test_split_retransmission_out_of_order_and_source(self):
        stream = StrictTLSStream()
        raw = hello_record()+application_record()
        self.assertEqual(stream.feed(seq=99, payload=b'', ordinal=1, timestamp_ns=100, syn=True), [])
        self.assertEqual(stream.feed(seq=100+10, payload=raw[10:], ordinal=2, timestamp_ns=200), [])
        records = stream.feed(seq=100, payload=raw[:10], ordinal=3, timestamp_ns=300)
        self.assertEqual([r['content_type'] for r in records], [22, 23])
        self.assertTrue(all(r['complete_ordinal'] == 3 for r in records))
        self.assertEqual({s['ordinal'] for s in records[0]['source_intervals']}, {2, 3})
        self.assertEqual(records[0]['first_ns'], 200)
        self.assertEqual(stream.feed(seq=100, payload=raw, ordinal=4, timestamp_ns=400), [])
        self.assertEqual(stream.finish()['status'], 'complete_syntax_prefix')
        self.assertEqual(stream.finish()['retransmitted_bytes'], len(raw))

    def test_no_syn_gap_and_no_resynchronization(self):
        stream = StrictTLSStream()
        self.assertEqual(stream.feed(seq=1, payload=hello_record(), ordinal=1, timestamp_ns=1), [])
        self.assertEqual(stream.finish()['status'], 'missing_syn_origin')
        stream = StrictTLSStream()
        stream.feed(seq=99, payload=b'', ordinal=1, timestamp_ns=1, syn=True)
        self.assertEqual(stream.feed(seq=100, payload=b'xxxxx'+hello_record(), ordinal=2, timestamp_ns=2), [])
        self.assertEqual(stream.finish()['status'], 'not_tls_prefix_no_resynchronization')
        stream = StrictTLSStream()
        stream.feed(seq=99, payload=b'', ordinal=1, timestamp_ns=1, syn=True)
        stream.feed(seq=100, payload=hello_record()[:2], ordinal=2, timestamp_ns=2)
        stream.feed(seq=103, payload=hello_record()[3:], ordinal=3, timestamp_ns=3)
        self.assertEqual(stream.finish()['status'], 'gap_after_contiguous_prefix')

    def test_overlap_conflict_and_wrap(self):
        stream = StrictTLSStream()
        stream.feed(seq=0xfffffffe, payload=b'', ordinal=1, timestamp_ns=1, syn=True)
        raw = hello_record()
        records = stream.feed(seq=0xffffffff, payload=raw, ordinal=2, timestamp_ns=2)
        self.assertEqual(len(records), 1)
        self.assertEqual(stream.feed(seq=0, payload=b'bad', ordinal=3, timestamp_ns=3), [])
        self.assertEqual(stream.finish()['status'], 'overlap_content_conflict')

    def test_handshake_spans_records_and_preserves_message_sources(self):
        handshake = hello_record()[5:]
        first = b'\x16\x03\x03\x00\x02'+handshake[:2]
        rest = handshake[2:]
        second = b'\x16\x03\x03'+len(rest).to_bytes(2, 'big')+rest
        stream = StrictTLSStream()
        stream.feed(seq=99, payload=b'', ordinal=1, timestamp_ns=1, syn=True)
        self.assertEqual(stream.feed(seq=100, payload=first, ordinal=2, timestamp_ns=2), [])
        records = stream.feed(seq=100+len(first), payload=second, ordinal=3, timestamp_ns=3)
        self.assertEqual(len(records), 2)
        provenance = records[1]['handshake_provenance'][0]
        self.assertEqual({p['ordinal'] for p in provenance['source_intervals']}, {2, 3})
        self.assertEqual(sum(p['end']-p['start'] for p in provenance['source_intervals']), len(handshake))


class ExtractionTests(unittest.TestCase):
    def test_ipv4_zero_missing_mask_options_and_multiple_records(self):
        with _temporary_directory() as directory:
            path = Path(directory)/'synthetic.pcap'
            raw = hello_record()+application_record()
            options = b'\x02\x04\x05\xb4\x03\x03\x07\x04\x02'
            write_pcap(path, [tcp_packet(seq=99, flags=2, options=options),
                              tcp_packet(payload=raw[:11]), tcp_packet(seq=111, payload=raw[11:]),
                              tcp_packet(payload=raw)])
            result = extract(path, original_w_ordinals={2, 3, 4})
        self.assertTrue(result['summary']['passed'])
        self.assertEqual(len(result['records']), 4)
        self.assertEqual(len(result['tls_records']), 2)
        first = result['records'][0]['values']
        self.assertIn('tcp.len', first)
        self.assertEqual(first['tcp.len'], 0)
        self.assertNotIn('tls.record.length', first)
        self.assertEqual(first['tcp.options.mss_val'], 1460)
        self.assertEqual(first['tcp.options.wscale.shift'], 7)
        self.assertEqual(first['tcp.options.sack_perm'], 1)
        self.assertEqual(result['records'][2]['values']['tls.record.content_type'], 22)
        self.assertNotIn('tls.record.length', result['records'][3]['values'])
        self.assertFalse(result['records'][0]['is_original_W_member'])
        self.assertTrue(result['records'][1]['is_original_W_member'])
        for row in result['records']:
            self.assertLessEqual(set(row['values']), set(FIELDS))
            self.assertTrue(all(isinstance(value, int) for value in row['values'].values()))
        text = str(result)
        self.assertNotIn('10.0.0.1', text)
        self.assertNotIn('42000', text)

    def test_ipv6_mapping_and_scope_direction(self):
        with _temporary_directory() as directory:
            path = Path(directory)/'synthetic.pcap'
            write_pcap(path, [tcp_packet(seq=99, flags=2, ipv6=True), tcp_packet(ipv6=True, payload=hello_record())])
            allowed = {('tcp', '2001::', 42000, '2002::', 443): -1}
            result = extract(path, eligible_connections=allowed, window_ns=(1_000_000_000, 1_000_002_000))
        self.assertEqual(len(result['records']), 2)
        self.assertTrue(result['summary']['passed'])
        self.assertEqual(result['records'][0]['direction'], -1)
        values = result['records'][1]['values']
        self.assertEqual(values['ip.version'], 6)
        self.assertEqual(values['ip.hdr_len'], 40)
        self.assertEqual(values['ip.len'], 60+len(hello_record()))
        self.assertNotIn('ip.flags', values)

    def test_lifecycle_epoch_and_scope_reject(self):
        with _temporary_directory() as directory:
            path = Path(directory)/'synthetic.pcap'
            write_pcap(path, [tcp_packet(seq=99, flags=2), tcp_packet(flags=4), tcp_packet(seq=299, flags=2)])
            result = extract(path)
            rejected = extract(path, eligible_connections=set())
        self.assertEqual(result['summary']['connections'], 2)
        self.assertNotEqual(result['records'][0]['conn_key'], result['records'][2]['conn_key'])
        self.assertEqual(rejected['records'], [])

    def test_prefix_outside_window_only_completes_inside(self):
        with _temporary_directory() as directory:
            path = Path(directory)/'synthetic.pcap'
            raw = hello_record()+application_record()
            write_pcap(path, [tcp_packet(seq=99, flags=2), tcp_packet(payload=raw[:11]),
                              tcp_packet(seq=111, payload=raw[11:]), tcp_packet(payload=raw)])
            result = extract(path, window_ns=(1_000_002_000, 1_000_003_000))
        self.assertEqual(len(result['records']), 1)
        self.assertEqual(result['records'][0]['ordinal'], 3)
        self.assertEqual(len(result['tls_records']), 2)
        self.assertEqual(result['records'][0]['values']['tls.record.content_type'], 22)
        self.assertEqual({p['ordinal'] for p in result['tls_records'][0]['source_intervals']}, {2, 3})
        self.assertEqual(result['summary']['counts']['selected_context_packets'], 3)

    def test_pcapng_integer_time_and_guard(self):
        calls = []
        with _temporary_directory() as directory:
            path = Path(directory)/'synthetic.pcapng'
            write_pcapng(path, [tcp_packet(seq=99, flags=2), tcp_packet(payload=hello_record())])
            result = extract(path, guard=lambda: calls.append(True))
        self.assertEqual([r['ordinal'] for r in result['records']], [1, 2])
        self.assertEqual([r['timestamp_ns'] for r in result['records']], [123, 246])
        self.assertEqual(len(calls), 3)
        self.assertEqual(len(result['tls_records']), 1)

    def test_ipv4_fragment_completion_and_unfilled_gap(self):
        packet = tcp_packet(payload=hello_record())
        transport = packet[20:]
        def fragment(offset, more, body):
            return struct.pack('!BBHHHBBH4s4s', 0x45, 0, 20+len(body), 7,
                               (0x2000 if more else 0)+offset//8, 64, 6, 0,
                               b'\x0a\x00\x00\x01', b'\x01\x01\x01\x01')+body
        first, second = fragment(0, True, transport[:24]), fragment(24, False, transport[24:])
        with _temporary_directory() as directory:
            path = Path(directory)/'synthetic.pcap'
            write_pcap(path, [tcp_packet(seq=99, flags=2), first, second])
            result = extract(path)
            write_pcap(path, [tcp_packet(seq=99, flags=2), first])
            incomplete = extract(path)
        self.assertTrue(result['summary']['passed'])
        self.assertEqual([r['ordinal'] for r in result['records']], [1, 3])
        self.assertEqual(result['summary']['counts']['ipv4_reassembled_datagrams'], 1)
        self.assertEqual(len(result['tls_records']), 1)
        self.assertFalse(incomplete['summary']['passed'])
        self.assertIn('ipv4:incomplete_datagrams', incomplete['summary']['hard_failures'])


if __name__ == '__main__':
    unittest.main()
