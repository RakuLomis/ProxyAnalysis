"""Synthetic-only validation of the independently registered TCP+UDP input."""
from pathlib import Path
import struct
import unittest

from . import extract_fields as v1
from .extract_fields_v2 import extract, IP_FIELDS
from .test_extraction import (_temporary_directory, tcp_packet, write_pcap,
                              write_pcapng, hello_record)


def udp_packet(payload=b'', *, ipv6=False):
    udp = struct.pack('!HHHH', 42000, 443, 8+len(payload), 0)+payload
    if ipv6:
        return struct.pack('!IHBB', 6 << 28, len(udp), 17, 64)+b'\x20\x01'+b'\x00'*14+b'\x20\x02'+b'\x00'*14+udp
    return struct.pack('!BBHHHBBH4s4s', 0x45, 0, 20+len(udp), 7, 0x4000, 64, 17, 0,
                       b'\x0a\x00\x00\x01', b'\x01\x01\x01\x01')+udp


class TCPUDPExtractionTests(unittest.TestCase):
    def test_udp_zero_payload_has_real_IP_zero_but_no_TCP_or_TLS(self):
        with _temporary_directory() as directory:
            path = Path(directory)/'v2-synthetic.pcap'
            write_pcap(path, [udp_packet()])
            result = extract(path, original_w_ordinals=set())
        self.assertTrue(result['summary']['passed'])
        row = result['records'][0]
        self.assertEqual(row['network'], 'udp')
        self.assertEqual(row['payload_bytes'], 0)
        self.assertEqual(set(row['values']), set(IP_FIELDS))
        self.assertEqual(row['values']['ip.frag_offset'], 0)
        self.assertEqual(row['values']['ip.len'], 28)
        self.assertNotIn('tcp.len', row['values'])
        self.assertFalse(row['is_original_W_member'])
        self.assertEqual(result['tls_records'], [])

    def test_tcp_and_udp_same_endpoints_are_distinct_and_W_replays(self):
        raw = hello_record()
        with _temporary_directory() as directory:
            path = Path(directory)/'v2-synthetic.pcapng'
            write_pcapng(path, [tcp_packet(seq=99, flags=2), udp_packet(b'abcd'),
                                tcp_packet(payload=raw), udp_packet(b'123456')])
            original = v1.extract(path, original_w_ordinals={2, 3, 4})
            result = extract(path, original_w_ordinals={2, 3, 4})
        self.assertTrue(result['summary']['passed'])
        self.assertFalse(original['summary']['hard_failures'])
        self.assertEqual(result['summary']['tcp_rows'], 2)
        self.assertEqual(result['summary']['udp_rows'], 2)
        self.assertEqual([row['ordinal'] for row in result['records']], [1, 2, 3, 4])
        self.assertNotEqual(result['records'][0]['conn_key'], result['records'][1]['conn_key'])
        self.assertEqual(result['records'][1]['conn_key'], result['records'][3]['conn_key'])
        self.assertEqual(result['summary']['matched_W_rows'], 3)
        self.assertEqual(result['summary']['matched_W_TCP_rows'], 1)
        self.assertEqual(result['summary']['matched_W_UDP_rows'], 2)
        self.assertEqual(result['summary']['original_W_missing_ordinals'], [])
        self.assertEqual(result['summary']['udp_payload_bytes'], 10)
        self.assertEqual(result['tls_records'], original['tls_records'])
        for new, old in zip([r for r in result['records'] if r['network'] == 'tcp'], original['records']):
            self.assertEqual(new['values'], old['values'])
        W = [row for row in result['records'] if row['is_original_W_member']]
        self.assertEqual([(r['ordinal'], r['payload_bytes']) for r in W], [(2, 4), (3, len(raw)), (4, 6)])

    def test_ipv6_carrier_window_and_signed_direction(self):
        with _temporary_directory() as directory:
            path = Path(directory)/'v2-synthetic.pcap'
            write_pcap(path, [udp_packet(b'pre', ipv6=True), udp_packet(b'inside', ipv6=True),
                              udp_packet(b'after', ipv6=True)])
            mapping = {('udp', '2001::', 42000, '2002::', 443): -1}
            result = extract(path, eligible_connections=mapping,
                             window_ns=(1_000_001_000, 1_000_002_000), original_w_ordinals={2})
        self.assertTrue(result['summary']['passed'])
        self.assertEqual(len(result['records']), 1)
        row = result['records'][0]
        self.assertEqual((row['ordinal'], row['direction']), (2, -1))
        self.assertEqual(row['values']['ip.version'], 6)
        self.assertEqual(row['values']['ip.len'], 54)
        self.assertEqual(row['values']['ip.proto'], 17)
        self.assertNotIn('ip.flags', row['values'])

    def test_TCP_only_scope_does_not_silently_open_UDP(self):
        with _temporary_directory() as directory:
            path = Path(directory)/'v2-synthetic.pcap'
            write_pcap(path, [udp_packet(b'not authorized')])
            mapping = {('tcp', '10.0.0.1', 42000, '1.1.1.1', 443): 1}
            result = extract(path, eligible_connections=mapping)
        self.assertEqual(result['records'], [])
        self.assertEqual(result['summary']['raw_capture_passes'], 1)

    def test_missing_W_members_is_explicit_failure(self):
        with _temporary_directory() as directory:
            path = Path(directory)/'v2-synthetic.pcap'
            write_pcap(path, [udp_packet(b'one')])
            result = extract(path, original_w_ordinals={1, 2})
        self.assertFalse(result['summary']['passed'])
        self.assertEqual(result['summary']['original_W_missing_ordinals'], [2])

    def test_UDP_fragments_are_completed_without_padding(self):
        original = udp_packet(b'abcdefgh12345678')
        transport = original[20:]
        def fragment(offset, more, body):
            return struct.pack('!BBHHHBBH4s4s', 0x45, 0, 20+len(body), 7,
                               (0x2000 if more else 0)+offset//8, 64, 17, 0,
                               b'\x0a\x00\x00\x01', b'\x01\x01\x01\x01')+body
        first = fragment(0, True, transport[:16])
        second = fragment(16, False, transport[16:])
        with _temporary_directory() as directory:
            path = Path(directory)/'v2-synthetic.pcap'
            write_pcap(path, [first, second])
            result = extract(path, original_w_ordinals={2})
            write_pcap(path, [first])
            broken = extract(path)
        self.assertTrue(result['summary']['passed'])
        self.assertEqual(result['records'][0]['ordinal'], 2)
        self.assertEqual(result['records'][0]['payload_bytes'], 16)
        self.assertEqual(len(result['records']), 1)
        self.assertFalse(broken['summary']['passed'])
        self.assertEqual(broken['records'], [])


if __name__ == '__main__':
    unittest.main()
