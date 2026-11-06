"""Authenticate and copy opaque kernel caches across any provenance depth.

This module never deserializes a tensor and never builds a kernel.  A producer
receipt is the authority; an existing destination byte is reusable only when
it matches that receipt.  Each import level gets its own SHA-qualified receipt
so an inherited provenance record is preserved rather than overwritten.
"""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path, PurePosixPath
import re
import threading
try:
    from . import common as c
except ImportError:
    import common as c

_LOCK=threading.RLock()
_SHA=re.compile(r'^[0-9a-f]{64}$')
VERSION='KTA1-opaque-cache-import-v1'


def _canonical(name):
    c.require(isinstance(name,str) and name and '\\' not in name and ':' not in name,
        'cache producer path must be canonical workspace relative')
    part=PurePosixPath(name)
    c.require(not part.is_absolute() and part.as_posix()==name and all(p not in ('..','.') for p in part.parts),
        'cache producer path refuses traversal or aliases')
    path=c.ROOT/part
    c._tree_check(path,directory=False)
    return path


def _sha(value):
    c.require(isinstance(value,str) and _SHA.fullmatch(value) is not None,'explicit lowercase cache member SHA256')
    return value


def import_cache(directory,source_complete,expected_scope):
    """Return an independently sealed import of one certified cache.

    ``source_complete`` is the exact existing path/SHA descriptor.  Every
    ``expected_scope`` field must equal the producer's value.  Existing partial
    copies are authenticated and completed; mismatching bytes are never
    overwritten.  Numerical payload names stay unchanged for the old builder.
    """
    c.guard()
    c.require(isinstance(source_complete,dict) and set(source_complete)=={'path','sha256'},
        'cache producer has exact path and SHA descriptor')
    d=deepcopy(source_complete);source_path=_canonical(d['path']);_sha(d['sha256'])
    c.require(isinstance(expected_scope,dict) and expected_scope and 'passed' not in expected_scope
        and 'files' not in expected_scope,'nonempty explicit expected cache scope')
    destination=c._write_path(directory);c._tree_check(destination,directory=True)
    c.require(destination!=source_path.parent,'cache import destination differs from producer directory')
    receipt_name='imported-cache-'+d['sha256']+'.json';receipt=destination/receipt_name
    with _LOCK:
        producer=c.auth_json(source_path,d['sha256'],'authenticated multi-level kernel cache producer')
        c.require(producer.get('passed') is True,'accepted kernel cache producer')
        c.require(all(producer.get(k)==v for k,v in expected_scope.items()),'exact imported cache scope/input identity')
        members=producer.get('files')
        c.require(isinstance(members,dict) and members,'nonempty signed cache member map')
        rows=[];names=set()
        for name,digest in members.items():
            source=_canonical(name);_sha(digest);base=source.name;key=base.casefold()
            c.require(key not in names,'kernel cache flattened basename collision')
            names.add(key)
            c.require(source!=source_path and key not in ('complete.json',receipt_name.casefold()),
                'cache import refuses producer/self receipt as a payload')
            target=destination/base;c._tree_check(target,directory=False)
            c.require(target!=source,'cache source and destination payload paths differ')
            rows.append((source,target,digest))
        c.require('pool.pt' in names,'kernel cache producer includes opaque pool.pt')
        # Authenticate all producers and all already present destinations before
        # publishing any missing member.  A partial copy is never its own proof.
        for source,target,digest in rows:
            c.checked(source,digest,'certified opaque cache producer member')
            if c.fs(target).exists():
                c.require(c.sha(target)==digest,'existing cache byte differs; overwrite forbidden '+c.rel(target))
        copied=[]
        for source,target,digest in rows:
            c.guard()
            if not c.fs(target).exists():c.atomic(target,c.fs(source).read_bytes())
            c.require(c.sha(target)==digest,'imported cache exact bytes '+c.rel(target))
            copied.append(target)
        c.require(receipt not in copied,'import receipt must not seal itself')
        c.seal(receipt,copied,version=VERSION,source_complete=d,scope=expected_scope,
            **deepcopy(expected_scope),new_center_fits=0,opaque_only=True,
            inherited_provenance_preserved=True,self_reference=False)
        accepted=c.verify_receipt(receipt)
        c.require(accepted['source_complete']==d and accepted['scope']==expected_scope
            and c.rel(receipt) not in accepted['files'],'sealed current-level provenance and no self reference')
        return dict(passed=True,receipt=c.descriptor(receipt),source_complete=d,
            imported_members=len(copied),new_center_fits=0,new_tensor_decodes=0,
            inherited_provenance_preserved=True,source_and_destination_all_authenticated=True)
