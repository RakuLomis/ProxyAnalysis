"""IT1 isolated, metered, C-only initialization timing runtime."""
import time as _boot_time
_BOOT=_boot_time.perf_counter()
from pathlib import Path
import ast
import hashlib
import json
import sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
CODE=Path(__file__).resolve().parent
LEGACY=ROOT/'outputs/c-mean-task-alignment-20261020/run-01'
RR1=ROOT/'outputs/c-mean-task-alignment-20261020/rr1-01'
PREVIOUS=RR1
C1=ROOT/'outputs/c-mean-task-alignment-20261020/rr1-c1-01'
OUT=ROOT/'outputs/c-mean-task-alignment-20261020/rr1-it1-01'
DOC=ROOT/'docs/c-mean-task-alignment/rr1/it1'
ITPLAN=ROOT/'plan/CMA1-RR1-IT1-target-initialization-timing-and-full-recovery-plan-20261021.md'
_execution=json.loads((LEGACY/'manifests/execution-code.json').read_text(encoding='utf-8'))
_rr_execution=json.loads((RR1/'manifests/execution-code.json').read_text(encoding='utf-8'))
_c1_execution=json.loads((C1/'manifests/execution-code.json').read_text(encoding='utf-8'))
_p=ROOT/'eval/c_mean_task_alignment/common.py'
assert hashlib.sha256(_p.read_bytes()).hexdigest()==_execution['files'][_p.relative_to(ROOT).as_posix()]
_t=ast.parse(_p.read_text(encoding='utf-8'))
_t.body=[n for n in _t.body if not (isinstance(n,ast.Assign) and any(
    isinstance(v,ast.Name) and v.id in {'ROOT','CODE','OUT','DOC'} for v in n.targets))]
exec(compile(ast.fix_missing_locations(_t),str(_p),'exec'),globals())
_ORIGINAL_SHA=sha
for _file,_index,_names in [
    ('eval/c_mean_task_alignment_rr1/common.py',_rr_execution,{'sha','contract','_authorize_old','package'}),
    ('eval/c_mean_task_alignment_rr1_c1/common.py',_c1_execution,{'assets','artifact'})]:
    _p=ROOT/_file
    assert hashlib.sha256(_p.read_bytes()).hexdigest()==_index['files'][_file]
    _t=ast.parse(_p.read_text(encoding='utf-8'))
    _t.body=[n for n in _t.body if isinstance(n,ast.FunctionDef) and n.name in _names]
    exec(compile(ast.fix_missing_locations(_t),str(_p),'exec'),globals())
_PARENT=read(C1/'cost-ledger.json')
_START=None
_CLOSED=None
_HEARTBEAT=None
_HEARTBEAT_STOP=threading.Event()
_PHASE='not_started'


def timing_elapsed():
    return _CLOSED if _CLOSED is not None else (time.perf_counter()-_START if _START is not None else 0.)
def elapsed():return float(_PARENT['activity_seconds'])+timing_elapsed()
def pilot_elapsed():return float(_PARENT['pilot_seconds'])+timing_elapsed()


def budget_start():
    global _START,_HEARTBEAT
    require(not (OUT/'cost-ledger.json').exists(),'IT1 single execution; no implicit budget reset')
    _START=_BOOT; cost_checkpoint('IT1_process_start')
    def loop():
        while not _HEARTBEAT_STOP.wait(5):cost_checkpoint('heartbeat:'+_PHASE)
    _HEARTBEAT=threading.Thread(target=loop,daemon=True);_HEARTBEAT.start()


def guard():
    require(not STOP.is_set(),'IT1 stopped after failure')
    require(timing_elapsed()<900,'IT1 15min activity cap exhausted')
    require(pilot_elapsed()<4800,'IT1 cumulative80min pilot cap exhausted')
    require(elapsed()<28800,'IT1 cumulative8h cap exhausted')


def cost_checkpoint(stage='heartbeat',**meta):
    if _START is None:return
    with _LOCK:
        p=OUT/'cost-ledger.json';b=read(p) if p.exists() else {'events':[]}
        b.update(parent_activity_seconds=float(_PARENT['activity_seconds']),
                 parent_pilot_seconds=float(_PARENT['pilot_seconds']),timing_seconds=timing_elapsed(),
                 activity_seconds=elapsed(),pilot_seconds=pilot_elapsed(),
                 timing_cap=900,pilot_cap=4800,full_cap=28800,conservative_gate=23040,last_unix=time.time(),**meta)
        b['events'].append(dict(stage=stage,timing_seconds=timing_elapsed(),unix=time.time()))
        write(p,b)


def progress(name,**fields):
    global _PHASE
    _PHASE=name
    write(OUT/'progress.json',dict(stage=name,pid=os.getpid(),unix=time.time(),
          timing_seconds=timing_elapsed(),activity_seconds=elapsed(),**fields))
    print(name,fields,flush=True)


def codecheck():
    for source in [_execution,_rr_execution,_c1_execution]:
        for name,h in source['files'].items():checked(ROOT/name,h,'IT1-parent-code')
    p=OUT/'manifests/execution-code.json'
    if p.exists():
        for name,h in read(p)['files'].items():checked(ROOT/name,h,'IT1-execution-code')


def promote():require(False,'IT1 cannot start complete experiment')


@contextlib.contextmanager
def stage(name):
    codecheck();started=time.perf_counter();progress(name+'_running')
    try:
        guard();yield;guard()
        write(OUT/'stages'/(name+'.json'),dict(passed=True,seconds=time.perf_counter()-started))
        progress(name+'_complete',seconds=time.perf_counter()-started)
    except BaseException as exc:
        write(OUT/'failures'/f'{name}-{time.time_ns()}.json',dict(type=type(exc).__name__,
              exception=str(exc),seconds=time.perf_counter()-started,automatic_retry=False))
        progress(name+'_stopped',reason=str(exc));raise
    finally:
        write(OUT/'audits/access-events'/(name+'.json'),dict(events=list(_EVENTS.values()),
              read_counts=dict(_READS),unique_read_files=dict(_FILES),
              provenance='observed API reads, not OS sandbox proof'))
        cost_checkpoint(name)


def reserve_finalization():
    """Charge five explicit seconds for bounded metadata/report tail, never hide it."""
    global _CLOSED
    _HEARTBEAT_STOP.set()
    if _HEARTBEAT is not None:_HEARTBEAT.join(timeout=1)
    measured=time.perf_counter()-_START
    _CLOSED=measured+5.
    guard()
    cost_checkpoint('IT1_final_accounting',measured_until_close_seconds=measured,
                    finalization_allowance_seconds=5.,accounting_is_conservative=True)
    return time.perf_counter()


sys.path.append(str(ROOT/'eval/c_mean_task_alignment_rr1'))
