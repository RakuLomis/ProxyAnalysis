"""Standard-library bounded repair accounting and owner-scoped artifact writer."""
import hashlib
import json
import math
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-finite-repair-01'
OLD = ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-01'
REG = json.loads((OUT/'registration.json').read_text(encoding='utf-8-sig'))
NATIVE = ('numpy','pandas','pyarrow','torch')

class RepairStop(RuntimeError):
    pass

def require(ok, message):
    if not ok:
        raise RepairStop(message)

def elapsed():
    return REG['preparation_allowance_seconds']+time.perf_counter()-REG['anchor_perf']

def clock():
    return dict(local_activity_seconds=elapsed(),cumulative_activity_seconds=5123+elapsed(),
        local_cap_seconds=1200,local_work_cap_seconds=900,closeout_reserve_seconds=300,
        inherited_activity_seconds=5123,full_cap_seconds=46800,estimate_gate_seconds=37440,
        budget_reset=False)

def guard(closeout=False):
    require(not any(n in sys.modules for n in NATIVE), 'Native runtime import forbidden in FR1')
    require(elapsed() < (1200 if closeout else 900), 'Finite FR1 activity deadline reached')
    require(5123+elapsed()<46800, 'Original cumulative activity cap reached')

def rel(p):
    return Path(p).resolve().relative_to(ROOT).as_posix()

def rawhash(p, guard_fn=guard):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        while True:
            guard_fn(); b=f.read(1024*1024)
            if not b: break
            h.update(b)
    return h.hexdigest()

def pinned_json(p, expected):
    guard(); p=Path(p).resolve()
    require(p.is_relative_to(ROOT) and p.suffix=='.json','Bootstrap only exact control JSON')
    before=p.stat(); data=p.read_bytes(); after=p.stat()
    require((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),'Bootstrap file changed')
    require(hashlib.sha256(data).hexdigest()==expected,'Bootstrap control SHA mismatch: '+rel(p))
    return json.loads(data.decode('utf-8-sig'),parse_constant=lambda x:require(False,'Nonfinite control JSON'))

def write(name, value):
    p=(OUT/name).resolve(); require(p.is_relative_to(OUT),'Repair artifact escaped own root')
    p.parent.mkdir(parents=True,exist_ok=True)
    data=(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+'\n').encode('utf-8')
    with p.open('xb') as f:
        f.write(data); f.flush()
    return dict(path=rel(p),sha256=hashlib.sha256(data).hexdigest())

def emit(stage, **fields):
    print(json.dumps(dict(stage=stage,**clock(),**fields),ensure_ascii=True),flush=True)

def authorities():
    """Bootstrap anchors are exact previously sealed controls, not payload discoveries."""
    expected={
        OLD/'seal.json':'4c7d516ea80632aac7cf858aa13da7e7f92e1c6baf795fc14cd8b04258f30cae',
        OLD/'supervision/seal.json':'da131caa9c1762df57ca9bb41225814b8bae2576e7fde5d8ac78abd84ea470b6',
        OLD/'external-readback-01/seal.json':'e27c7747ca858518aa7903b8609cfe4de3626c85dd0dbf8380f7459c2430753a',
        OLD/'recovery-contract.json':'bb03c52bb9e499f3f8947efaf58d084e8d7891eba369d718970e0b5bbb72e368',
        OLD/'read-only-review-01/seal.json':'e2aa2c0497788d0987adbb9d8f9b7289cea85363a4dac673ff53055c44189f16',
        ROOT/REG['prior_budget']:REG['prior_budget_sha256'],
    }
    loaded={rel(p):pinned_json(p,h) for p,h in expected.items()}
    budget=loaded[REG['prior_budget']]
    require(budget['conservative_cumulative_charge_seconds']==5123,'Latest cumulative budget changed')
    require(REG['prior_activity_seconds']==5123 and REG['full_cap_seconds']==46800 and
        REG['estimate_gate_seconds']==37440 and REG['local_cap_seconds']==1200 and
        REG['local_work_cap_seconds']==900,'Authorized budget registration differs')
    require(rawhash(ROOT/REG['plan'])==REG['plan_sha256'],'Repair plan changed after registration')
    maps={}
    for key in ['seal.json','supervision/seal.json','external-readback-01/seal.json','read-only-review-01/seal.json']:
        maps[key]=loaded[rel(OLD/key)]['files']
    merged={rel(p):h for p,h in expected.items()}
    for mapping in maps.values():
        for name,h in mapping.items():
            require(name not in merged or merged[name]==h,'Conflicting sealed authority: '+name)
            merged[name]=h
    pre_path=OLD/'preverification/verification.json'
    require(rel(pre_path) in merged,'Worker seal omits preverification control')
    pre=pinned_json(pre_path,merged[rel(pre_path)])
    require(pre['passed'] is True and len(pre['old_control_files'])==658,'Historical control authority not certified')
    historical=pre['old_control_files']
    for name,h in historical.items():
        require(name not in merged or merged[name]==h,'Historical authority conflict')
        merged[name]=h
    code=loaded[rel(OLD/'recovery-contract.json')]['code_sha256']
    for name,h in code.items():
        require(rawhash(ROOT/name)==h,'Original registered source changed: '+name)
    controls={name:h for name,h in merged.items() if Path(name).suffix.lower() in {'.json','.md','.log','.jsonl'}}
    payloads={name:h for name,h in maps['seal.json'].items() if Path(name).suffix.lower() in {'.pt','.parquet'}}
    return dict(controls=controls,payloads=payloads,historical=historical,maps=maps,
        original_code=code,bootstrap_pins={rel(p):h for p,h in expected.items()})
