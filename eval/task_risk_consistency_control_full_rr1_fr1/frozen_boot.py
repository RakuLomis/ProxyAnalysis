"""Execute only registered FR1 source bytes; deny scientific native imports."""
import hashlib
import importlib.abc
import importlib.util
import json
from pathlib import Path
import sys

def execute(bundle_path, expected, entry, args=()):
    data=Path(bundle_path).read_bytes()
    if hashlib.sha256(data).hexdigest()!=expected:raise RuntimeError('FR1 source snapshot SHA mismatch')
    bundle=json.loads(data)
    class Loader(importlib.abc.MetaPathFinder,importlib.abc.Loader):
        def find_spec(self,fullname,path=None,target=None):
            if fullname.split('.')[0] in {'numpy','pandas','pyarrow','torch'}:
                raise ImportError('FR1 forbids scientific native runtime')
            if fullname in bundle['modules']:return importlib.util.spec_from_loader(fullname,self)
        def create_module(self,spec):return None
        def exec_module(self,module):
            record=bundle['modules'][module.__name__];raw=record['source'].encode('utf-8')
            if hashlib.sha256(raw).hexdigest()!=record['sha256']:raise RuntimeError('Frozen source member mismatch')
            module.__file__=record['path'];module.__source_sha256__=record['sha256']
            module.__frozen_snapshot_execution__=True
            exec(compile(raw,record['path'],'exec'),module.__dict__)
    sys.meta_path.insert(0,Loader())
    sys.argv=[entry,*args]
    module=__import__(entry)
    return module.main()
