"""Freeze FR1 sources only after editors hand off; no original worker entry."""
import hashlib
import json
from pathlib import Path
import sys

def main():
    code=Path(__file__).resolve().parent
    root=code.parents[1]
    out=root/'outputs/task-risk-consistency-control-20261022/full-rr1-finite-repair-01'
    names=['runtime','runner','control_io','test_control_io','readback','test_readback','metadata',
        'frozen_boot','supervise','closeout','prepare']
    records={}
    for name in names:
        p=code/(name+'.py');before=p.stat();raw=p.read_bytes();after=p.stat()
        if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise RuntimeError('Editor changed source while freezing')
        records[name]=dict(path=str(p),sha256=hashlib.sha256(raw).hexdigest(),source=raw.decode('utf-8'))
    bundle=dict(version='FR1-source-snapshot-v1',all_editors_handed_off=True,modules=records)
    data=(json.dumps(bundle,sort_keys=True,ensure_ascii=True)+'\n').encode('utf-8')
    p=out/'source-snapshot.json'
    with p.open('xb') as f:f.write(data)
    expected=hashlib.sha256(data).hexdigest()
    namespace={'__file__':str(code/'frozen_boot.py')}
    exec(compile(records['frozen_boot']['source'],namespace['__file__'],'exec'),namespace)
    return namespace['execute'](str(p),expected,'supervise',[expected])

if __name__=='__main__':sys.exit(main())
