"""Stdlib-only authenticated source-snapshot loader for TRC1 full RR1.

This is code-integrity plumbing, never a data authorization authority.  Every
local module is loaded from one verified immutable byte mapping.  Re-reading
mutable .py files while importing the numerical worker is forbidden.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.abc
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
from types import MappingProxyType, ModuleType

ROOT = Path(__file__).resolve().parents[2]
CODE = Path(__file__).resolve().parent
OUT = ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-01'
PACKAGE = 'task_risk_consistency_control_full_rr1'
ENTRIES = frozenset({'supervise', 'recovery', 'runner', 'verify_closeout'})


def stable_bytes(path):
    path = Path(path)
    before = path.stat()
    payload = path.read_bytes()
    after = path.stat()
    signature = lambda s:(s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    if signature(before) != signature(after) or len(payload) != after.st_size:
        raise RuntimeError('Source changed during authenticated read: '+str(path))
    return payload


def require_sha(payload, expected, message):
    if (not isinstance(expected, str) or len(expected) != 64 or
            hashlib.sha256(payload).hexdigest() != expected):
        raise RuntimeError(message)


class SnapshotLoader(importlib.abc.Loader):
    def __init__(self, fullname, path, payload):
        self.fullname, self.path, self.payload = fullname, Path(path), payload

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        module.__file__ = str(self.path)
        module.__source_sha256__ = hashlib.sha256(self.payload).hexdigest()
        module.__frozen_snapshot_execution__ = True
        module.__cached__ = None
        exec(compile(self.payload, str(self.path), 'exec', dont_inherit=True), module.__dict__)


class SnapshotFinder(importlib.abc.MetaPathFinder):
    def __init__(self, code, snapshot):
        if not isinstance(snapshot, type(MappingProxyType({}))):
            raise RuntimeError('Loader requires an immutable verified source mapping')
        self.code, self.snapshot = Path(code), snapshot
        self.names = {Path(name).stem:name for name in snapshot}

    def find_spec(self, fullname, path=None, target=None):
        # Original science modules use bare sibling imports.  Resolve these
        # names before PathFinder, as well as the explicit RR1 namespace.
        name = fullname
        if fullname.startswith(PACKAGE+'.'):
            name = fullname[len(PACKAGE)+1:]
        if name not in self.names:
            if fullname.startswith(PACKAGE+'.'):
                raise ImportError('Unregistered module in frozen namespace: '+fullname)
            return None
        key = self.names[name]
        location = self.code/Path(key).name
        loader = SnapshotLoader(fullname, location, self.snapshot[key])
        return importlib.util.spec_from_loader(fullname, loader, origin=str(location))


def verified_snapshot(contract_path, contract_sha):
    path = Path(contract_path).resolve()
    if path != (OUT/'recovery-contract.json').resolve():
        raise RuntimeError('Unexpected full RR1 contract path')
    payload = stable_bytes(path)
    require_sha(payload, contract_sha, 'Recovery contract SHA mismatch')
    contract = json.loads(payload.decode('utf-8-sig'))
    if not (contract.get('full_experiment_authorized') is True and
            contract.get('prior_conservative_charge_seconds') == 2906 and
            contract.get('cumulative_activity_cap_seconds') == 46800 and
            contract.get('conservative_estimate_gate_seconds') == 37440):
        raise RuntimeError('Frozen loader authority does not match approved full RR1 contract')
    files = contract.get('code_sha256')
    if not isinstance(files, dict):
        raise RuntimeError('Explicit registered source inventory missing')
    prefix = CODE.relative_to(ROOT).as_posix()+'/'
    registered = {name:value for name,value in files.items() if name.startswith(prefix)}
    inventory = sorted(p.relative_to(ROOT).as_posix() for p in CODE.iterdir()
                       if p.is_file() and p.suffix == '.py')
    if sorted(registered) != inventory or not registered:
        raise RuntimeError('Frozen namespace file set changed after registration')
    snapshot = {}
    for name in sorted(registered):
        source = ROOT/name
        if source.is_symlink() or (hasattr(source,'is_junction') and source.is_junction()):
            raise RuntimeError('Source symlink/junction is not permitted')
        raw = stable_bytes(source)
        require_sha(raw, registered[name], 'Registered source SHA changed: '+name)
        snapshot[name] = raw
    if inventory != sorted(p.relative_to(ROOT).as_posix() for p in CODE.iterdir()
                           if p.is_file() and p.suffix == '.py'):
        raise RuntimeError('Source set changed while establishing memory snapshot')
    # A second pass is only code-integrity verification.  The first verified
    # bytes, never these re-read buffers, remain the execution authority.
    for name,raw in snapshot.items():
        require_sha(stable_bytes(ROOT/name), hashlib.sha256(raw).hexdigest(),
                    'Registered source changed before snapshot became complete: '+name)
    return contract, MappingProxyType(snapshot)


def install_snapshot(snapshot):
    finder = SnapshotFinder(CODE, snapshot)
    for name in finder.names:
        if name != 'snapshot_boot' and name in sys.modules:
            raise RuntimeError('Unverified local module preloaded before source freeze: '+name)
    holder = ModuleType('_trc1_frozen_sources')
    holder.bytes = snapshot
    holder.code_root = str(CODE)
    holder.finder = finder
    sys.modules[holder.__name__] = holder
    sys.meta_path.insert(0, finder)
    package = ModuleType(PACKAGE)
    package.__path__ = []
    package.__package__ = PACKAGE
    sys.modules[PACKAGE] = package
    return finder


def write_receipt(path, value):
    path = Path(path).resolve()
    if not path.is_relative_to(OUT) or path.exists():
        raise RuntimeError('Snapshot receipt must be a fresh file inside new OUT')
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)+'\n').encode()
    with path.open('xb') as stream:
        stream.write(payload); stream.flush(); os.fsync(stream.fileno())


def synthetic_loader_tests(folder):
    """Small local fixtures only; no numerical dependency or data is read."""
    folder = Path(folder).resolve()
    if not folder.is_relative_to(OUT) or folder.exists():
        raise RuntimeError('Loader self-test fixture root must be new and owned')
    folder.mkdir(parents=True)
    fixture = folder/'snapshot_fixture.py'
    original = b'VALUE = 17\n'
    fixture.write_bytes(original)
    expected = hashlib.sha256(original).hexdigest()
    verified = stable_bytes(fixture)
    require_sha(verified, expected, 'Synthetic positive source failed')
    snapshot = MappingProxyType({'snapshot_fixture.py':verified})
    fixture.write_bytes(b'VALUE = 99\n')
    module = ModuleType('trc1_snapshot_fixture')
    SnapshotLoader(module.__name__, fixture, snapshot['snapshot_fixture.py']).exec_module(module)
    checks = {'positive_memory_execution':module.VALUE == 17,
              'mutation_after_capture_does_not_change_execution':module.VALUE != 99,
              'source_filename_preserved':module.__file__ == str(fixture),
              'native_dependencies_not_imported':not any(x in sys.modules for x in
                    ('numpy','pandas','pyarrow','torch'))}
    try:
        require_sha(stable_bytes(fixture), expected, 'Expected synthetic mutation')
    except RuntimeError:
        checks['mutation_before_verification_rejected'] = True
    else:
        checks['mutation_before_verification_rejected'] = False
    try:
        snapshot['snapshot_fixture.py'] = b'VALUE=99\n'
    except TypeError:
        checks['snapshot_mapping_immutable'] = True
    else:
        checks['snapshot_mapping_immutable'] = False
    finder = SnapshotFinder(folder, snapshot)
    spec = finder.find_spec('snapshot_fixture')
    checks['finder_returns_memory_loader'] = isinstance(spec.loader, SnapshotLoader)
    try:
        finder.find_spec(PACKAGE+'.unregistered')
    except ImportError:
        checks['unregistered_namespace_import_rejected'] = True
    else:
        checks['unregistered_namespace_import_rejected'] = False
    value = dict(passed=all(checks.values()), checks=checks,
                 fixture_directory=folder.relative_to(ROOT).as_posix(), numeric_reads=0,
                 code_integrity_only_not_data_authorization=True)
    write_receipt(folder/'verification.json', value)
    if not value['passed']:
        raise RuntimeError('Immutable source loader synthetic self-test failed')
    return value


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--contract', required=True, type=Path)
    parser.add_argument('--contract-sha256', '--sha', required=True)
    parser.add_argument('--entry', choices=sorted(ENTRIES), required=True)
    parser.add_argument('--receipt', type=Path)
    args, remainder = parser.parse_known_args(argv)
    if remainder[:1] == ['--']:
        remainder = remainder[1:]
    started = time.perf_counter()
    contract, snapshot = verified_snapshot(args.contract, args.contract_sha256)
    install_snapshot(snapshot)
    if args.receipt is not None:
        write_receipt(args.receipt, dict(passed=True, entry=args.entry, pid=os.getpid(),
            contract_sha256=args.contract_sha256, sources={key:hashlib.sha256(value).hexdigest()
            for key,value in snapshot.items()}, source_count=len(snapshot),
            preparation_seconds=time.perf_counter()-started,
            immutable_memory_execution=True, new_namespace_disk_imports=False,
            numerical_dependencies_imported=False, data_authorization_granted=False))
    if args.entry in sys.modules:
        raise RuntimeError('Entry module already imported before verified execution')
    module = __import__(args.entry)
    if not getattr(module, '__frozen_snapshot_execution__', False):
        raise RuntimeError('Entry was not executed from authenticated source bytes')
    if args.entry == 'runner':
        if remainder:
            raise RuntimeError('Runner accepts no extra CLI arguments')
        return module.main()
    if args.entry == 'supervise' and not remainder:
        remainder = ['--contract', str(args.contract), '--contract-sha256', args.contract_sha256]
    return module.main(remainder)


if __name__ == '__main__':
    sys.exit(main())
