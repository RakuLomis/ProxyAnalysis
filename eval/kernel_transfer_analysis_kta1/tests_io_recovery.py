"""Artificial concurrent directory/atomic tests; no experiment data or models."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
import errno
import hashlib
from pathlib import Path
import stat
import threading
import time
import types
import uuid
from unittest.mock import patch
import common as c


def _error(winerror):
    value=PermissionError(errno.EACCES,'injected Windows access denied') if winerror==5 else FileNotFoundError(errno.ENOENT,'injected missing path')
    value.winerror=winerror;return value


def run():
    started=time.perf_counter();fixture=c.ROOT/'outputs/kernel-transfer-analysis-kta1/io-recovery-tests'/uuid.uuid4().hex
    c.ensure_directory(fixture);real_mkdir=Path.mkdir;counts=dict(transient=0,persistent=0)
    transient=fixture/'transient'/'new'/'nested'/'last';persistent=fixture/'denied'/'nested'
    def wrapped(path,*args,**kwargs):
        if c._write_path(path)==transient and counts['transient']<3:
            n=counts['transient'];counts['transient']+=1;raise _error((5,3,5)[n])
        if c._write_path(path)==persistent:
            counts['persistent']+=1;raise _error(5)
        return real_mkdir(path,*args,**kwargs)
    with patch.object(Path,'mkdir',wrapped):
        c.ensure_directory(transient)
        assert c.fs(transient).is_dir() and counts['transient']==3
        stopped=False
        try:c.ensure_directory(persistent)
        except PermissionError as exc:stopped=exc.winerror==5
        assert stopped and counts['persistent']==8 and not c.fs(persistent).exists()
    visibility=fixture/'visibility'/'new-directory';real_visible=c._directory_visible;observed=dict(misses=0)
    def is_dir(path):
        if c._write_path(path)==visibility and observed['misses']<2:
            observed['misses']+=1;return False
        return real_visible(path)
    with patch.object(c,'_directory_visible',is_dir):c.ensure_directory(visibility)
    assert observed['misses']==2 and c.fs(visibility).is_dir()
    common=fixture/'eight-workers'/'fresh'/'shared'/'role'/'models';barrier=threading.Barrier(8)
    def work(worker):
        barrier.wait(timeout=20);items=[]
        for j in range(12):
            path=common/('w%02d'%worker)/('fresh%02d'%j)/'endpoint.json';payload=dict(worker=worker,item=j,passed=True)
            c.immutable(path,payload);c.immutable(path,payload)
            assert c.read(path)==payload
            items.append(dict(path=c.rel(path),sha256=c.sha(path)))
        # Same immutable bytes are idempotent even when all workers share a path.
        c.immutable(common/'same.json',dict(same_payload=True));return items
    with ThreadPoolExecutor(max_workers=8) as pool:rows=[v for part in pool.map(work,range(8)) for v in part]
    assert len(rows)==96 and len({r['path'] for r in rows})==96
    shared=common/'same.json';before=c.sha(shared);rejected=False
    try:c.immutable(shared,dict(same_payload=False))
    except RuntimeError:rejected=True
    assert rejected and c.sha(shared)==before
    outside=c.ROOT.parent/('KTA1-outside-'+uuid.uuid4().hex);rejected=False
    try:c.ensure_directory(outside)
    except RuntimeError:rejected=True
    assert rejected and not c.fs(outside).exists()
    conflict=fixture/'file-instead-of-directory';c.atomic(conflict,b'fixture')
    rejected=False
    try:c.ensure_directory(conflict/'child')
    except RuntimeError:rejected=True
    assert rejected and c.fs(conflict).read_bytes()==b'fixture'
    marked=fixture/'synthetic-reparse';c.ensure_directory(marked);real_lstat=Path.lstat
    def lstat(path,*args,**kwargs):
        if c._write_path(path)==marked:return types.SimpleNamespace(st_file_attributes=0x400,st_mode=stat.S_IFDIR)
        return real_lstat(path,*args,**kwargs)
    with patch.object(Path,'lstat',lstat):
        rejected=False
        try:c.atomic(marked/'never-written.json',b'no')
        except RuntimeError:rejected=True
        assert rejected
    assert not c.fs(marked/'never-written.json').exists()
    sourcepaths=[]
    for sourcepath in (c.CODE/'common.py',Path(__file__).absolute()):
        destination=fixture/'source'/sourcepath.name;c.atomic(destination,c.fs(sourcepath).read_bytes());sourcepaths.append(destination)
    result=dict(passed=True,synthetic_only=True,fixture=c.rel(fixture),workers=8,independent_paths=96,
        transient_Win5_Win3_recovered=counts['transient']==3,persistent_denial_attempts=counts['persistent'],
        persistent_denial_still_fails=True,immutable_idempotent=True,conflicting_immutable_rejected=True,
        delayed_directory_visibility_recovered=True,
        workspace_escape_rejected=True,file_directory_collision_rejected=True,existing_reparse_rejected=True,
        new_fits=0,real_model_reads=0,real_dataset_reads=0,ACL_changes=0,dependencies_changed=False,
        seconds=time.perf_counter()-started,source=dict(common_sha256=c.sha(c.CODE/'common.py'),
            test_sha256=c.sha(Path(__file__).absolute()),snapshot=[c.descriptor(v) for v in sourcepaths]))
    c.immutable(fixture/'acceptance.json',result)
    c.seal(fixture/'complete.json',[fixture/'acceptance.json',*sourcepaths,
        shared,conflict,*[c.ROOT/r['path'] for r in rows]],synthetic_only=True,new_fits=0,existing_outputs_touched=False)
    return result


if __name__=='__main__':print(c.data_bytes(run()).decode(),flush=True)
