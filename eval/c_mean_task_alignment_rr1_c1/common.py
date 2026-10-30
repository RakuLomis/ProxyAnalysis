"""Isolated, metered C1 continuation; old CMA1/RR1 runtimes remain immutable."""
import time as _boot_time
_BOOT = _boot_time.perf_counter()
from pathlib import Path
import ast
import hashlib
import json
import sys
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[2]
CODE = Path(__file__).resolve().parent
LEGACY = ROOT/'outputs/c-mean-task-alignment-20261020/run-01'
PREVIOUS = ROOT/'outputs/c-mean-task-alignment-20261020/rr1-01'
OUT = ROOT/'outputs/c-mean-task-alignment-20261020/rr1-c1-01'
DOC = ROOT/'docs/c-mean-task-alignment/rr1/c1'
C1PLAN = ROOT/'plan/CMA1-RR1-C1-limited-material-risk-continuation-plan-20261020.md'
_execution = json.loads((LEGACY/'manifests/execution-code.json').read_text(encoding='utf-8'))
_rr_execution = json.loads((PREVIOUS/'manifests/execution-code.json').read_text(encoding='utf-8'))
_source = ROOT/'eval/c_mean_task_alignment/common.py'
assert hashlib.sha256(_source.read_bytes()).hexdigest() == _execution['files'][_source.relative_to(ROOT).as_posix()]
_tree = ast.parse(_source.read_text(encoding='utf-8'))
_tree.body = [n for n in _tree.body if not (isinstance(n, ast.Assign) and any(
    isinstance(t,ast.Name) and t.id in {'ROOT','CODE','OUT','DOC'} for t in n.targets))]
exec(compile(ast.fix_missing_locations(_tree),str(_source),'exec'),globals())
_ORIGINAL_SHA = sha
_rrsource = ROOT/'eval/c_mean_task_alignment_rr1/common.py'
assert hashlib.sha256(_rrsource.read_bytes()).hexdigest() == _rr_execution['files'][rel(_rrsource)]
_rrtree = ast.parse(_rrsource.read_text(encoding='utf-8'))
_rrtree.body = [n for n in _rrtree.body if isinstance(n,ast.FunctionDef) and n.name in
               {'sha','contract','_authorize_old','package'}]
exec(compile(ast.fix_missing_locations(_rrtree),str(_rrsource),'exec'),globals())
_PARENT_BUDGET = read(PREVIOUS/'cost-ledger.json')
_C1_START = None
_HEARTBEAT = None
_HEARTBEAT_STOP = threading.Event()
_PHASE = 'not_started'


def assets():
    global _ASSETS
    if _ASSETS is None:
        c=contract(); p=LEGACY/'manifests/frozen-asset-index.json'
        checked(p,c['asset_index_sha256'],'C1-inherited-asset-index')
        _ASSETS=dict(read(p)['files'])
        for p in sorted((LEGACY/'manifests').glob('engineering-assets-supplement*.json')):
            v=read(p); require(v['parent_contract_sha256']==sha(LEGACY/'manifests/contract.json'),
                               'C1 inherited supplement parent mismatch')
            for name,h in v['files'].items():
                require(name not in _ASSETS or _ASSETS[name]==h,'C1 conflicting supplemental asset')
                _ASSETS[name]=h
        p=PREVIOUS/'manifests/legacy-assets.json'
        checked(p,read(OUT/'manifests/parent-stops-preserved.json')['files'][rel(p)],'C1-RR1-index')
        for name,h in read(p)['files'].items():
            require(name not in _ASSETS or _ASSETS[name]==h,'C1 conflicting RR1 asset')
            _ASSETS[name]=h
    return _ASSETS


def artifact(p):
    p=Path(p).resolve()
    require(any(p.is_relative_to(v) for v in [OUT,LEGACY,PREVIOUS]),'C1 artifact outside scope')
    m=read(p.with_suffix('.json'))
    if p.is_relative_to(LEGACY):
        _authorize_old(p,'C1-legacy-artifact')
        require(assets()[rel(p)]==m['sha256'],'C1 legacy sidecar mismatch')
    else: checked(p,m['sha256'],'C1-local-artifact')
    return torch.load(p,map_location=device(),weights_only=True)


def continuation_elapsed():
    return time.perf_counter()-_C1_START if _C1_START is not None else 0.


def elapsed(): return float(_PARENT_BUDGET['activity_seconds'])+continuation_elapsed()
def pilot_elapsed(): return float(_PARENT_BUDGET['pilot_seconds'])+continuation_elapsed()


def budget_start():
    global _C1_START,_HEARTBEAT
    require(not (OUT/'cost-ledger.json').exists(),'C1 is single execution, no implicit restart/reset')
    _C1_START=_BOOT
    cost_checkpoint('C1_process_start')
    def loop():
        while not _HEARTBEAT_STOP.wait(5): cost_checkpoint('heartbeat:'+_PHASE)
    _HEARTBEAT=threading.Thread(target=loop,daemon=True); _HEARTBEAT.start()


def guard():
    require(not STOP.is_set(),'C1 stopped after prior failure')
    require(continuation_elapsed()<1200,'C1 added20min activity cap exhausted')
    require(pilot_elapsed()<4800,'C1 cumulative80min pilot cap exhausted')
    require(elapsed()<28800,'C1 cumulative8h full cap exhausted')


def cost_checkpoint(stage='heartbeat'):
    if _C1_START is None:return
    with _LOCK:
        p=OUT/'cost-ledger.json'; b=read(p) if p.exists() else {'events':[]}
        b.update(parent_activity_seconds=float(_PARENT_BUDGET['activity_seconds']),
                 parent_pilot_seconds=float(_PARENT_BUDGET['pilot_seconds']),
                 continuation_seconds=continuation_elapsed(),activity_seconds=elapsed(),
                 pilot_seconds=pilot_elapsed(),repair_related_seconds=float(_PARENT_BUDGET['repair_seconds'])+continuation_elapsed(),
                 continuation_cap=1200,pilot_cap=4800,full_cap=28800,conservative_gate=23040,last_unix=time.time())
        b['events'].append(dict(stage=stage,continuation_seconds=continuation_elapsed(),unix=time.time()))
        write(p,b)


def progress(name,**fields):
    global _PHASE
    _PHASE=name
    write(OUT/'progress.json',dict(stage=name,pid=os.getpid(),unix=time.time(),
          continuation_seconds=continuation_elapsed(),activity_seconds=elapsed(),**fields))
    print(name,fields,flush=True)


def codecheck():
    for source in [_execution,_rr_execution]:
        for name,h in source['files'].items():checked(ROOT/name,h,'C1-unchanged-parent-code')
    p=OUT/'manifests/execution-code.json'
    if p.exists():
        for name,h in read(p)['files'].items():checked(ROOT/name,h,'C1-execution-code')


def promote(): require(False,'C1 cannot promote or start full experiment')


@contextlib.contextmanager
def stage(name):
    codecheck(); started=time.perf_counter(); progress(name+'_running')
    try:
        guard(); yield; guard()
        write(OUT/'stages'/(name+'.json'),dict(passed=True,seconds=time.perf_counter()-started))
        progress(name+'_complete',seconds=time.perf_counter()-started)
    except BaseException as exc:
        write(OUT/'failures'/f'{name}-{time.time_ns()}.json',dict(type=type(exc).__name__,
              exception=str(exc),seconds=time.perf_counter()-started,automatic_retry=False))
        progress(name+'_stopped',reason=str(exc)); raise
    finally:
        write(OUT/'audits/access-events'/(name+'.json'),dict(events=list(_EVENTS.values()),
              read_counts=dict(_READS),unique_read_files=dict(_FILES),
              provenance='observed C1 API reads, not OS sandbox proof'))
        cost_checkpoint(name)


def shutdown():
    _HEARTBEAT_STOP.set()
    if _HEARTBEAT is not None:_HEARTBEAT.join(timeout=1)
    cost_checkpoint('C1_process_exit')


# RR1 modules bind the verified definitions to this independent common module.
# No previous-runtime module object or its OUT/guard/clock is modified.
sys.path.append(str(ROOT/'eval/c_mean_task_alignment_rr1'))
