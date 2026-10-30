"""Execute exact registered source bytes; this grants no payload permission."""
import argparse
import hashlib
import importlib.abc
import importlib.util
import json
from pathlib import Path
import sys
from types import MappingProxyType, ModuleType


def execute(snapshot_path, expected_sha256, entry, args=()):
    raw = Path(snapshot_path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise RuntimeError('Frozen source snapshot SHA mismatch')
    snapshot = json.loads(raw.decode('utf-8'))
    modules = snapshot['modules']
    if entry not in modules:
        raise RuntimeError('Unregistered entry module: ' + entry)
    captured = {}
    for name, record in modules.items():
        source = record['source'].encode('utf-8')
        if hashlib.sha256(source).hexdigest() != record['sha256']:
            raise RuntimeError('Frozen module SHA mismatch: ' + name)
        if name in sys.modules:
            raise RuntimeError('Unverified local module already imported: ' + name)
        captured[name] = source
    captured = MappingProxyType(captured)

    class Finder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
        def find_spec(self, fullname, path=None, target=None):
            if fullname in captured:
                return importlib.util.spec_from_loader(fullname, self,
                    origin=modules[fullname]['path'])

        def create_module(self, spec):
            return None

        def exec_module(self, module):
            record = modules[module.__name__]
            module.__file__ = record['path']
            module.__source_sha256__ = record['sha256']
            module.__frozen_snapshot_execution__ = True
            module.__cached__ = None
            exec(compile(captured[module.__name__], record['path'], 'exec',
                         dont_inherit=True), module.__dict__)

    finder = Finder()
    holder = ModuleType('_trc1_frozen_sources')
    root = Path(snapshot['root'])
    holder.bytes = MappingProxyType({Path(modules[k]['path']).relative_to(root).as_posix():v
                                    for k,v in captured.items()})
    holder.code_root = str(root/'eval/task_risk_consistency_control_full_rr1')
    holder.finder = finder
    holder.snapshot = snapshot
    sys.modules[holder.__name__] = holder
    sys.meta_path.insert(0, finder)
    sys.dont_write_bytecode = True
    sys.argv = [entry, *args]
    module = __import__(entry)
    return module.main()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot', required=True)
    parser.add_argument('--sha256', '--sha', required=True)
    parser.add_argument('--entry', required=True)
    options, remaining = parser.parse_known_args()
    if remaining[:1] == ['--']:
        remaining = remaining[1:]
    return execute(options.snapshot, options.sha256, options.entry, remaining)


if __name__ == '__main__':
    sys.exit(main())
