"""Synthetic-only FR1 authenticated readback acceptance checks (stdlib)."""
import hashlib
import json
from pathlib import Path
import sys

from readback import Reader, ReadbackError


def run_tests(testroot, guard=None):
    guard = guard or (lambda: None)
    root = Path(testroot).resolve()
    root.mkdir(parents=True, exist_ok=False)
    records = []

    def put(name, raw):
        guard()
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()

    pins = {name: put(name, data) for name, data in {
        'control.json': b'{"value":7}\n', 'notes.md': b'# pinned\n',
        'trace.log': b'closed\n', 'events.jsonl': b'{"seq":1}\n'}.items()}
    payload = {'payload/accepted.pt': put('payload/accepted.pt', b'fixture-not-torch'),
               'payload/table.parquet': put('payload/table.parquet', b'fixture-not-arrow')}
    reader = Reader(root, pins, payload, payload_root='payload', guard=guard)
    result = reader.validate_all('control')
    assert result['files'] == 4
    assert reader.read_json('control.json') == {'value': 7}
    assert reader.open_count == 5  # JSON hash and parse share one single open.
    assert reader.validate_all('payload')['files'] == 2
    records.append(dict(name='exact-four-control-types-and-rawhash-payload', passed=True,
                        control_files=4, payload_files=2, parse_single_open=True))

    def denied(name, call, target_reader=reader, before_open=True):
        guard()
        before = target_reader.open_count
        try:
            call()
        except (ReadbackError, FileNotFoundError, ValueError):
            if before_open:
                assert target_reader.open_count == before, name
            records.append(dict(name=name, passed=True,
                                opened=target_reader.open_count-before))
        else:
            raise AssertionError('Expected rejection: ' + name)

    denied('unpinned-markdown', lambda: reader.hash_control('unregistered.md'))
    denied('wrong-supplied-SHA-before-open',
           lambda: reader.hash_control('control.json', '0' * 64))
    denied('nonJSON-no-parser', lambda: reader.read_json('notes.md'))
    denied('payload-never-control', lambda: reader.hash_control('payload/accepted.pt'))
    denied('escaped-path', lambda: reader.hash_control('../escape.json'))
    denied('normalized-collision', lambda: Reader(root,
        {'notes.md': pins['notes.md'], './notes.md': pins['notes.md']}, guard=guard))
    denied('fake-control-PT', lambda: Reader(root,
        {'payload/accepted.pt': payload['payload/accepted.pt']}, guard=guard))
    denied('fake-control-parquet', lambda: Reader(root,
        {'payload/table.parquet': payload['payload/table.parquet']}, guard=guard))
    denied('Datasets-before-open', lambda: Reader(root,
        {'Datasets/anything.json': '0' * 64}, guard=guard))
    denied('pcap-before-open', lambda: Reader(root,
        {'capture.pcap': '0' * 64}, guard=guard))
    for forbidden in ('H-pre', 'target-U', 'U-training', 'source-query-pre'):
        denied(forbidden + '-before-open', lambda forbidden=forbidden:
            Reader(root, {forbidden + '/numeric.json': '0' * 64}, guard=guard))

    # Changes must not be hidden behind any prior successful SHA cache.
    (root / 'notes.md').write_bytes(b'# changed after successful hash\n')
    denied('changed-control-no-stale-cache', lambda: reader.hash_control('notes.md'),
           before_open=False)

    # Mutate bytes while a descriptor is open; even an originally pinned digest
    # cannot authorize the later file signature.  This is a synthetic fixture.
    mutate_sha = put('mutable.log', b'a' * (1024 * 1024 + 17))
    class MutatingStream:
        def __init__(self, path):
            self.path = path
            self.stream = path.open('rb')
            self.mutated = False
        def __enter__(self): return self
        def __exit__(self, *args): return self.stream.__exit__(*args)
        def fileno(self): return self.stream.fileno()
        def read(self, size):
            value = self.stream.read(size)
            if value and not self.mutated:
                with self.path.open('ab') as update:
                    update.write(b'changed')
                self.mutated = True
            return value
    mutation_reader = Reader(root, {'mutable.log': mutate_sha}, guard=guard,
                             opener=MutatingStream)
    denied('mid-read-mutation', lambda: mutation_reader.hash_control('mutable.log'),
           target_reader=mutation_reader, before_open=False)

    # JSON is parsed from the already verified byte buffer.  A change after
    # close cannot make a second open feed different data into the parser.
    once_sha = put('once.json', b'{"value":11}')
    opens = []
    def once_opener(path):
        opens.append(str(path))
        assert len(opens) == 1
        return path.open('rb')
    once = Reader(root, {'once.json': once_sha}, guard=guard, opener=once_opener)
    assert once.read_json('once.json') == {'value': 11} and len(opens) == 1
    records.append(dict(name='same-verified-JSON-bytes-no-reopen', passed=True, opens=1))

    native = [n for n in sys.modules if n.split('.')[0] in
              {'numpy', 'pandas', 'pyarrow', 'torch'}]
    assert not native, native
    return dict(passed=True, tests=len(records), records=records,
                audit=reader.audit + mutation_reader.audit + once.audit,
                native_imports=0, tensor_deserializations=0, real_data_reads=0)
