"""Exact frozen-module loader for startup repair, including child/readback."""
import hashlib
import importlib.abc
import importlib.util
import json
from pathlib import Path
import sys

def execute(path,sha,entry,args):
    data=Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest()!=sha:raise RuntimeError('Source snapshot changed')
    snapshot=json.loads(data)
    class Loader(importlib.abc.MetaPathFinder,importlib.abc.Loader):
        def find_spec(self,fullname,path=None,target=None):
            if fullname.split('.')[0] in {'numpy','pandas','pyarrow','torch'}:raise ImportError('Scientific runtime forbidden')
            if fullname in snapshot['modules']:return importlib.util.spec_from_loader(fullname,self)
        def create_module(self,spec):return None
        def exec_module(self,module):
            v=snapshot['modules'][module.__name__];raw=v['source'].encode('utf-8')
            if hashlib.sha256(raw).hexdigest()!=v['sha256']:raise RuntimeError('Snapshot member changed')
            module.__file__=v['path'];module.__frozen_snapshot_execution__=True
            exec(compile(raw,v['path'],'exec'),module.__dict__)
    sys.meta_path.insert(0,Loader());sys.argv=[entry,*args]
    return __import__(entry).main()

