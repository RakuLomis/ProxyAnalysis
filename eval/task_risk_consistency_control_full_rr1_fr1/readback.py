"""FR1 exact-authority control readback; standard library only.

Control authority is an already authenticated path -> SHA256 map, not a file
extension allowlist.  Non-JSON controls are hashed only.  A separate exact seal
authority can hash stopped-run payload bytes, but cannot deserialize them.
This module neither discovers authority nor writes to the historical run.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import time


class ReadbackError(RuntimeError):
    pass


def _require(condition, message):
    if not condition:
        raise ReadbackError(message)


def _sha(value):
    _require(isinstance(value, str) and len(value) == 64 and
             all(c in '0123456789abcdef' for c in value),
             'Expected SHA256 must be exact lowercase hexadecimal')
    return value


def _signature(stat):
    return (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns,
            stat.st_ctime_ns)


class Reader:
    """Hash only exact pinned files, with no authority discovery or cache.

    ``controls`` and ``payloads`` must be maps of workspace-relative (or absolute
    in-workspace) paths to authenticated lowercase SHA256 strings.  Supply a
    distinct payload_root only for synthetic fixtures; real use retains the
    stopped original worker namespace.  A supplied ``expected`` must equal the
    authority before the payload is opened.  read_json parses the same byte
    buffer that passed SHA256 and identity checks, never a second open.
    """
    CONTROL_SUFFIXES = frozenset({'.json', '.md', '.log', '.jsonl'})
    PAYLOAD_SUFFIXES = frozenset({'.json', '.md', '.log', '.jsonl', '.pt', '.parquet'})

    def __init__(self, root, controls, payloads=None, *, guard=None,
                 payload_root=None, opener=None):
        self.root = Path(root).resolve(strict=True)
        self.guard = guard or (lambda: None)
        self.audit = []
        self.open_count = 0
        self._opener = opener or (lambda path: path.open('rb'))
        self.payload_root = self._path(payload_root or
            'outputs/task-risk-consistency-control-20261022/full-rr1-01')
        self.controls = self._authority(controls, 'control')
        self.payloads = self._authority(payloads or {}, 'payload')
        self.parse_count = 0

    def _path(self, path):
        path = Path(path)
        if not path.is_absolute():
            path = self.root / path
        resolved = path.resolve()
        _require(resolved.is_relative_to(self.root), 'Read path escaped workspace')
        return resolved

    def _key(self, path):
        return os.path.normcase(str(path.resolve())).replace('\\', '/')

    def _forbidden(self, path):
        parts = [p.lower().replace('_', '-') for p in path.relative_to(self.root).parts]
        _require('datasets' not in parts, 'Datasets access is forbidden')
        _require(path.suffix.lower() not in {'.pcap', '.pcapng', '.cap'},
                 'Raw capture access is forbidden')
        for part in parts:
            _require(not part.startswith(('h-pre', 'hpre', 'target-u', 'u-training',
                                          'source-query-pre')),
                     'Forbidden H-pre / U-training / source-query-pre path')

    def _authority(self, mapping, channel):
        _require(isinstance(mapping, dict), 'Exact authority must be a mapping')
        result = {}
        for raw, digest in mapping.items():
            _require(isinstance(raw, (str, Path)), 'Invalid authority path')
            path = self._path(raw)
            self._forbidden(path)
            suffix = path.suffix.lower()
            if channel == 'control':
                _require(suffix in self.CONTROL_SUFFIXES,
                         'Historical control payload/source type is forbidden')
            else:
                _require(path.is_relative_to(self.payload_root),
                         'Payload rawhash authority escaped original stopped worker')
                _require(suffix in self.PAYLOAD_SUFFIXES,
                         'Unapproved sealed payload rawhash type')
            key = self._key(path)
            _require(key not in result, 'Normalized authority path collision')
            result[key] = (path, _sha(digest))
        return result

    def _read(self, path, expected, channel, keep_bytes=False):
        self.guard()
        entry = dict(requested_path=str(path), channel=channel,
                     opened=False, raw_hash_only=not keep_bytes,
                     numeric_deserialization=False, started=time.perf_counter())
        self.audit.append(entry)
        try:
            path = self._path(path)
            self._forbidden(path)
            authority = self.controls if channel == 'control' else self.payloads
            key = self._key(path)
            _require(key in authority, 'Unpinned exact path rejected before open')
            pinned_path, pinned_digest = authority[key]
            _require(path == pinned_path, 'Resolved authority path changed')
            if expected is not None:
                _require(_sha(expected) == pinned_digest,
                         'Supplied digest differs from authority before open')
            if keep_bytes:
                _require(channel == 'control' and path.suffix.lower() == '.json',
                         'Only pinned control JSON may be parsed')
            pre = path.stat()
            _require(path.is_file(), 'Pinned path is not a regular file')
            entry.update(path=path.relative_to(self.root).as_posix(),
                         expected_sha256=pinned_digest, bytes=pre.st_size)
            digest = hashlib.sha256()
            collected = [] if keep_bytes else None
            with self._opener(path) as stream:
                self.open_count += 1
                entry['opened'] = True
                _require(_signature(os.fstat(stream.fileno())) == _signature(pre),
                         'Read-open identity differs from pre-read signature')
                while True:
                    self.guard()
                    block = stream.read(1024 * 1024)
                    if not block:
                        break
                    digest.update(block)
                    if collected is not None:
                        collected.append(block)
                post_handle = os.fstat(stream.fileno())
            post = path.stat()
            _require(_signature(pre) == _signature(post_handle) == _signature(post),
                     'File identity/size/mtime changed during authenticated read')
            actual = digest.hexdigest()
            entry.update(sha256=actual, signature=list(_signature(post)))
            _require(actual == pinned_digest, 'Pinned SHA256 mismatch')
            entry['passed'] = True
            return b''.join(collected) if collected is not None else dict(entry)
        except Exception as exc:
            entry.update(passed=False, error=f'{type(exc).__name__}: {exc}')
            raise
        finally:
            entry['ended'] = time.perf_counter()

    def hash_control(self, path, expected=None):
        return self._read(path, expected, 'control')

    def read_json(self, path, expected=None):
        raw = self._read(path, expected, 'control', keep_bytes=True)
        self.guard()
        # Reject non-finite JSON constants; no native/tensor/table imports.
        def reject_constant(value):
            raise ReadbackError('Non-finite JSON constant: ' + value)
        result = json.loads(raw.decode('utf-8-sig'), parse_constant=reject_constant)
        self.parse_count += 1
        self.audit[-1]['json_parsed_from_verified_bytes'] = True
        return result

    def hash_payload(self, path, expected=None):
        return self._read(path, expected, 'payload')

    def validate_all(self, channel='control'):
        _require(channel in {'control', 'payload'}, 'Unknown authority channel')
        authority = self.controls if channel == 'control' else self.payloads
        results = []
        method = self.hash_control if channel == 'control' else self.hash_payload
        for key in sorted(authority):
            self.guard()
            path, expected = authority[key]
            results.append(method(path, expected))
        return dict(passed=True, channel=channel, files=len(results),
                    bytes=sum(item['bytes'] for item in results),
                    numeric_deserializations=0, records=results)


def validate_all(reader, guard=None):
    """Validate both exact authorities, returning independent channel counts."""
    if guard is not None:
        guard()
    return dict(controls=reader.validate_all('control'),
                payloads=reader.validate_all('payload'),
                numeric_deserializations=0, native_imports=0)
