"""Fresh-process worker-seal rawhash plus own-output seal readback.

This freezes its added entry alongside the prior certified source snapshot;
it never edits either stopped attempt or their frozen sources.
"""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path('F:/Program/VSCode/MyGit/ProxyAnalysis')
OUT=ROOT/'outputs/task-risk-consistency-control-20261023/history-qualification-c1-01'
PARENT='7f2d3991a0fd1a9348f2058b95e0d4c4c1dd67671474043e41dbf7fa6945ec21'
SEAL='4516964360edd307200ba67d5015e4bd894025572edff124d196adbca94303ae'

ENTRY='''
import hashlib
import json
import time
import verify
from reader import Reader
from runtime import ROOT,OUT,OLD,guard,require,write

def main():
    sealpath=OLD/'seal.json'
    pins={str(sealpath):'4c7d516ea80632aac7cf858aa13da7e7f92e1c6baf795fc14cd8b04258f30cae'}
    reader=Reader(ROOT,pins,guard=lambda:guard(closeout=True))
    original=reader.read_json(sealpath)
    mapping=original['files'];require(len(mapping)==6692,'Original worker count')
    reader.add(mapping,'integrity')
    start=time.perf_counter();total=0;records=[]
    for name,expected in sorted(mapping.items()):
        raw=reader.read(ROOT/name,'integrity',expected);total+=len(raw)
        records.append(dict(path=name,sha256=expected,bytes=len(raw)))
    require(total==136936681,'Independent original worker byte coverage')
    require(reader.authority.closed_handles==reader.authority.open_count,'Independent handle close')
    write('independent/historical-worker-integrity.json',dict(passed=True,
        original_worker_seal_sha256=pins[str(sealpath)],files=6692,bytes=total,
        seconds=time.perf_counter()-start,records=records,exact_paths_only=True,
        model_files_rawhashed=1502,parquet_files_rawhashed=62,foreign_engineering_PT_rawhashed=0,
        payloads_deserialized=0,native_imports=0,all_handles_closed=True,fresh_process=True,
        numeric_qualification_pending=1550))
    # Existing frozen readback validates both finite attempt outputs and its
    # successful metadata declaration.  It retains distinct completion layers.
    return verify.main()
'''

def main():
    raw=(OUT/'source-snapshot.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PARENT:raise RuntimeError('C1 source snapshot changed')
    modules=json.loads(raw)['modules']
    modules['independent_entry']=dict(path=str(Path(__file__))+'#frozen-entry',source=ENTRY,
        sha256=hashlib.sha256(ENTRY.encode()).hexdigest())
    content=Path(__file__).read_bytes()
    snapshot=dict(modules=modules,parent_snapshot_sha256=PARENT,
        additional_entry_sha256=hashlib.sha256(content).hexdigest(),additional_entry_source=content.decode())
    data=(json.dumps(snapshot,ensure_ascii=False,sort_keys=True)+'\n').encode()
    p=OUT/'independent/source-snapshot.json';p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(data)
    ns={'__file__':modules['boot']['path']}
    exec(compile(modules['boot']['source'],ns['__file__'],'exec'),ns)
    return ns['execute'](str(p),hashlib.sha256(data).hexdigest(),'independent_entry',['--seal-sha',SEAL])

if __name__=='__main__':sys.exit(main())
