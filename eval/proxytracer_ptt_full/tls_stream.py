"""Strict capture-origin TCP/TLS observation, with first-byte provenance.

Payload is held transiently for overlap verification and never returned.  There
is no port heuristic, padding, or scan for a later TLS-looking byte sequence.
"""
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
import importlib.util
from pathlib import Path
import sys


_UPSTREAM = (Path(__file__).resolve().parents[2] / 'models/traffic_encoder' /
             'utils/pcap_extract/tls_parser.py')
_MODULE_NAME = '_proxytracer_f1_frozen_upstream_tls_parser'


def _parser_class():
    # The upstream module uses only stdlib.  Do not import its top-level
    # models/utils packages, which collide with the host repository.
    if _MODULE_NAME not in sys.modules:
        spec = importlib.util.spec_from_file_location(_MODULE_NAME, _UPSTREAM)
        if spec is None or spec.loader is None:
            raise ImportError('frozen PTT TLS parser is unavailable')
        module = importlib.util.module_from_spec(spec)
        sys.modules[_MODULE_NAME] = module
        spec.loader.exec_module(module)
    return sys.modules[_MODULE_NAME].TLSStreamParser


TLS_FIELDS = (
    'tls.record.content_type', 'tls.record.version', 'tls.record.length',
    'tls.handshake.type', 'tls.handshake.length', 'tls.handshake.version',
    'tls.handshake.session_id_length', 'tls.handshake.cipher_suites_length',
    'tls.handshake.ciphersuite', 'tls.handshake.comp_methods_length',
    'tls.handshake.comp_method', 'tls.handshake.extensions_length',
    'tls.handshake.extension.type', 'tls.handshake.sig_hash_alg_len',
    'tls.handshake.sig_hash_alg',
)


@dataclass(frozen=True)
class Piece:
    start: int
    data: bytes
    ordinal: int
    time_ns: int

    @property
    def end(self):
        return self.start + len(self.data)


class StrictTLSStream:
    """One direction in one independently identified TCP connection epoch."""

    def __init__(self, *, max_pending_bytes=1_048_576):
        self.origin = None
        self.cursor = 0
        self.starts = []
        self.pieces = []
        self.parser = None
        self.buffer = bytearray()
        self.buffer_start = 0
        self.record_index = 0
        self.status = 'missing_syn_origin'
        self.failed = False
        self.max_pending_bytes = int(max_pending_bytes)
        self.retransmitted_bytes = 0
        self.conflicting_overlaps = 0
        self.hello_established = False
        self.deferred = []
        self.handshake_sources = []
        self.handshake_received = 0
        self.handshake_consumed = 0

    def _fail(self, reason):
        self.failed, self.status = True, reason
        self.buffer.clear()
        self.deferred.clear()

    def _insert(self, start, data, ordinal, time_ns):
        end = start + len(data)
        first = max(0, bisect_right(self.starts, start) - 1)
        overlaps = []
        for piece in self.pieces[first:]:
            if piece.start >= end:
                break
            if piece.end <= start:
                continue
            lo, hi = max(start, piece.start), min(end, piece.end)
            if data[lo-start:hi-start] != piece.data[lo-piece.start:hi-piece.start]:
                self.conflicting_overlaps += 1
                self._fail('overlap_content_conflict')
                return
            overlaps.append((lo, hi))
            self.retransmitted_bytes += hi-lo
        cursor, novel = start, []
        for lo, hi in overlaps:
            if lo > cursor:
                novel.append((cursor, lo))
            cursor = max(cursor, hi)
        if cursor < end:
            novel.append((cursor, end))
        for lo, hi in novel:
            position = bisect_left(self.starts, lo)
            self.starts.insert(position, lo)
            self.pieces.insert(position, Piece(lo, data[lo-start:hi-start], ordinal, time_ns))

    def _source(self, start, end):
        result = []
        index = max(0, bisect_right(self.starts, start)-1)
        for piece in self.pieces[index:]:
            if piece.start >= end:
                break
            lo, hi = max(start, piece.start), min(end, piece.end)
            if lo < hi:
                result.append(dict(start=lo, end=hi, ordinal=piece.ordinal, timestamp_ns=piece.time_ns))
        return result

    def feed(self, *, seq, payload, ordinal, timestamp_ns, syn=False):
        if self.failed:
            return []
        if syn:
            origin = (int(seq)+1) & 0xffffffff
            if self.origin is not None and self.origin != origin:
                self._fail('multiple_syn_origins_in_direction')
                return []
            self.origin, self.status = origin, 'contiguous_prefix'
        if not payload:
            return []
        if self.origin is None:
            # Do not guess that the first captured payload begins a stream.
            self.status = 'missing_syn_origin'
            return []
        wire_start = (int(seq)+int(bool(syn))) & 0xffffffff
        start = ((wire_start-self.origin+(1 << 31)) % (1 << 32))-(1 << 31)
        if start < 0:
            self._fail('payload_before_syn_origin_or_sequence_span_ambiguous')
            return []
        self._insert(start, bytes(payload), int(ordinal), int(timestamp_ns))
        if self.failed:
            return []
        while True:
            index = bisect_left(self.starts, self.cursor)
            if index >= len(self.pieces) or self.pieces[index].start != self.cursor:
                break
            piece = self.pieces[index]
            self.buffer.extend(piece.data)
            self.cursor = piece.end
        pending = sum(len(p.data) for p in self.pieces[bisect_left(self.starts, self.cursor):])
        if pending > self.max_pending_bytes:
            self._fail('pending_byte_budget_exceeded')
            return []
        if self.parser is None and len(self.buffer) >= 5:
            module = sys.modules.get(_MODULE_NAME)
            if module is None:
                _parser_class()
                module = sys.modules[_MODULE_NAME]
            if self.buffer[0] != 22 or not module.looks_like_tls_record(self.buffer):
                self._fail('not_tls_prefix_no_resynchronization')
                return []
            self.parser = module.TLSStreamParser(max_buffer_bytes=self.max_pending_bytes)
        out = []
        while self.parser is not None and len(self.buffer) >= 5:
            module = sys.modules[_MODULE_NAME]
            if not module.looks_like_tls_record(self.buffer):
                self._fail('invalid_record_header_no_resynchronization')
                return out
            length = int.from_bytes(self.buffer[3:5], 'big')
            size = 5+length
            if len(self.buffer) < size:
                break
            raw = bytes(self.buffer[:size])
            del self.buffer[:size]
            start, end = self.buffer_start, self.buffer_start+size
            self.buffer_start = end
            parsed = self.parser.feed(raw)
            if self.parser.malformed or self.parser.truncated or len(parsed) != 1:
                self._fail('malformed_or_unsupported_tls_handshake')
                return out
            record = parsed[0]
            sources = self._source(start, end)
            if not sources:
                raise ValueError('record provenance is empty')
            # No addresses, SNI, random bytes, certificates or application
            # content leave this module, including in the provenance table.
            if record.content_type == 22:
                for source in self._source(start+5, end):
                    count = source['end']-source['start']
                    self.handshake_sources.append(dict(source, logical_start=self.handshake_received,
                                                       logical_end=self.handshake_received+count))
                    self.handshake_received += count
            handshakes, handshake_provenance = [], []
            for handshake in record.handshakes:
                fields = {'tls.handshake.type': handshake.handshake_type,
                          'tls.handshake.length': handshake.length}
                fields.update({name: value for name, value in handshake.field_values().items()
                               if name in TLS_FIELDS})
                handshakes.append(fields)
                lo, hi = self.handshake_consumed, self.handshake_consumed+4+handshake.length
                hs_sources = []
                for source in self.handshake_sources:
                    a, b = max(lo, source['logical_start']), min(hi, source['logical_end'])
                    if a < b:
                        hs_sources.append(dict(start=source['start']+a-source['logical_start'],
                                               end=source['start']+b-source['logical_start'],
                                               ordinal=source['ordinal'], timestamp_ns=source['timestamp_ns']))
                if sum(p['end']-p['start'] for p in hs_sources) != hi-lo:
                    raise ValueError('handshake source coverage is incomplete')
                handshake_provenance.append(dict(logical_start=lo, logical_end=hi,
                    source_intervals=hs_sources, first_ns=min(p['timestamp_ns'] for p in hs_sources),
                    complete_ns=int(timestamp_ns), complete_ordinal=int(ordinal)))
                self.handshake_consumed = hi
                self.handshake_sources = [source for source in self.handshake_sources
                                          if source['logical_end'] > hi]
                if not self.hello_established:
                    if handshake.handshake_type not in (1, 2) or 'tls.handshake.version' not in fields:
                        self._fail('initial_hello_not_validated')
                        return out
                    self.hello_established = True
            item = dict(record_index=self.record_index, byte_start=start, byte_end=end,
                        content_type=record.content_type, version=record.version, length=record.length,
                        first_ns=min(p['timestamp_ns'] for p in sources),
                        complete_ns=int(timestamp_ns), complete_ordinal=int(ordinal),
                        first_ordinal=min(p['ordinal'] for p in sources), source_intervals=sources,
                        handshakes=handshakes, handshake_provenance=handshake_provenance, syntax_only=True)
            self.record_index += 1
            self.deferred.append(item)
            if self.hello_established:
                for ready in self.deferred:
                    ready['available_ordinal'] = int(ordinal)
                    ready['available_ns'] = int(timestamp_ns)
                out.extend(self.deferred)
                self.deferred.clear()
        self.status = 'contiguous_prefix'
        return out

    def finish(self):
        if not self.failed and self.origin is not None:
            if any(p.start >= self.cursor for p in self.pieces):
                self.status = 'gap_after_contiguous_prefix'
            elif self.buffer or self.deferred:
                self.status = 'partial_record_or_unvalidated_hello'
            elif self.record_index:
                self.status = 'complete_syntax_prefix'
            else:
                self.status = 'empty_payload'
        return dict(status=self.status, emitted_records=self.record_index if self.hello_established else 0,
                    retransmitted_bytes=self.retransmitted_bytes,
                    conflicting_overlaps=self.conflicting_overlaps,
                    pending_bytes=sum(len(p.data) for p in self.pieces if p.start >= self.cursor))
