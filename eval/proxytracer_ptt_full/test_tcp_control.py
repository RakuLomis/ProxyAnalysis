"""Synthetic header/state checks for the finite control-probe parser revision."""
from pathlib import Path
import struct
import unittest

from .extract_fields_v2 import extract
from .tcp_control import POLICY, ZeroWindowProbeObserver
from .test_extraction import (_temporary_directory, tcp_packet, write_pcap,
                              hello_record, application_record)


def wire(*, seq, ack=0, flags=16, window=65535, payload=b'', reverse=False):
    packet = bytearray(tcp_packet(seq=seq, flags=flags, payload=payload))
    packet[28:32] = struct.pack('!I', ack & 0xffffffff)
    packet[34:36] = struct.pack('!H', window)
    if reverse:
        packet[12:16], packet[16:20] = packet[16:20], packet[12:16]
        packet[20:22], packet[22:24] = packet[22:24], packet[20:22]
    return bytes(packet)


def fixture(*, initial_window=0, confirming_window=0, confirm=True,
            probe=b'\x7f', probe_offset=-1, initial_seq=100, resume=True):
    origin = (initial_seq+1) & 0xffffffff
    body = hello_record()
    end = (origin+len(body)) & 0xffffffff
    packets = [wire(seq=initial_seq, flags=2),
               wire(seq=500, ack=origin, flags=18, reverse=True),
               wire(seq=origin, ack=501, flags=24, payload=body),
               wire(seq=501, ack=end, reverse=True, window=initial_window),
               wire(seq=(end+probe_offset) & 0xffffffff, ack=501, payload=probe)]
    if confirm:
        packets.append(wire(seq=501, ack=end, reverse=True, window=confirming_window))
    if resume:
        packets.extend([wire(seq=501, ack=end, reverse=True, window=10),
                        wire(seq=end, ack=501, flags=24, payload=application_record())])
    return packets


class ProbePolicyTests(unittest.TestCase):
    def run_capture(self, packets, *, policy=POLICY):
        with _temporary_directory() as directory:
            path = Path(directory)/'control-synthetic.pcap'
            write_pcap(path, packets)
            return extract(path, tcp_control_policy=policy)

    def audits(self, result):
        return result['summary'].get('TCP_control_audits', [])

    def confirmed(self, result):
        return sum(a['counts'].get('confirmed_probes', 0) for a in self.audits(result))

    def test_confirmed_probe_preserves_fields_and_W_and_continues_TLS(self):
        packets = fixture()
        legacy = self.run_capture(packets, policy=None)
        result = self.run_capture(packets)
        self.assertIn('tls:overlap_content_conflict', legacy['summary']['hard_failures'])
        self.assertTrue(result['summary']['passed'])
        self.assertEqual(self.confirmed(result), 1)
        self.assertEqual([r['values']['tcp.len'] for r in result['records']],
                         [r['values']['tcp.len'] for r in legacy['records']])
        self.assertEqual(result['records'][4]['values']['tcp.len'], 1)
        self.assertEqual(len(result['records']), len(legacy['records']))
        self.assertEqual(len(result['tls_records']), 2)
        events = [e for a in self.audits(result) for e in a['events']]
        event = next(e for e in events if e['operation'] == 'zero_window_probe_confirmed')
        self.assertEqual((event['prior_ACK_ordinal'], event['probe_ordinal'], event['confirming_ACK_ordinal']), (4, 5, 6))
        self.assertTrue(any(e['operation'] == 'post_probe_data_resumption' for e in events))
        self.assertFalse(event['payload_value_used_for_qualification'])

    def test_default_v2_retains_legacy_conflict_gate(self):
        result = self.run_capture(fixture(), policy=None)
        self.assertFalse(result['summary']['passed'])
        self.assertNotIn('TCP_control_audits', result['summary'])

    def test_unconfirmed_candidate_replays_original_conflict_at_capture_end(self):
        result = self.run_capture(fixture(confirm=False, resume=False))
        self.assertFalse(result['summary']['passed'])
        self.assertIn('tls:overlap_content_conflict', result['summary']['hard_failures'])
        self.assertEqual(self.confirmed(result), 0)
        self.assertEqual(sum(a['counts'].get('replayed_candidates', 0) for a in self.audits(result)), 1)

    def test_nonzero_window_before_probe_is_not_exempted(self):
        result = self.run_capture(fixture(initial_window=10))
        self.assertFalse(result['summary']['passed'])
        self.assertEqual(self.confirmed(result), 0)

    def test_nonzero_confirming_window_replays_original_conflict(self):
        result = self.run_capture(fixture(confirming_window=10))
        self.assertFalse(result['summary']['passed'])
        self.assertEqual(self.confirmed(result), 0)

    def test_true_multibyte_overlap_is_still_rejected(self):
        result = self.run_capture(fixture(probe=b'\x7f\x7f', probe_offset=-2))
        self.assertIn('tls:overlap_content_conflict', result['summary']['hard_failures'])
        self.assertEqual(self.confirmed(result), 0)

    def test_one_byte_new_data_is_never_suppressed(self):
        # A new byte at ACK, unlike a probe at ACK-1, starts a partial record.
        result = self.run_capture(fixture(probe=b'\x17', probe_offset=0, confirm=False, resume=False))
        self.assertTrue(result['summary']['passed'])
        self.assertEqual(self.confirmed(result), 0)
        self.assertTrue(any(s['status'] == 'partial_record_or_unvalidated_hello'
                            for s in result['summary']['tls_streams']))

    def test_wrap_uses_modular_sequence_rules(self):
        result = self.run_capture(fixture(initial_seq=0xfffffff0))
        self.assertTrue(result['summary']['passed'])
        self.assertEqual(self.confirmed(result), 1)

    def test_zero_payload_ACK_is_not_a_probe(self):
        result = self.run_capture(fixture(probe=b''))
        self.assertTrue(result['summary']['passed'])
        self.assertEqual(self.confirmed(result), 0)

    def test_new_epoch_cannot_reuse_old_zero_window_advertisement(self):
        packets = fixture()
        packets.extend([wire(seq=1000, flags=2), wire(seq=2000, ack=1001, flags=18, reverse=True),
                        wire(seq=1001, ack=2001, flags=24, payload=hello_record())])
        result = self.run_capture(packets)
        self.assertTrue(result['summary']['passed'])
        self.assertEqual(len(self.audits(result)), 2)
        self.assertEqual(self.audits(result)[-1]['counts'].get('probe_candidates', 0), 0)

    def test_byte_value_does_not_define_the_probe(self):
        self.assertEqual(self.confirmed(self.run_capture(fixture(probe=b'\x00'))), 1)
        self.assertEqual(self.confirmed(self.run_capture(fixture(probe=b'\xff'))), 1)


if __name__ == '__main__':
    unittest.main()
