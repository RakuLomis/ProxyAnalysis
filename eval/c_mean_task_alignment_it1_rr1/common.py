"""Independent read-only numerical context; all scheduling lives in supervisor.

Verified numerical definitions are compiled unchanged into this namespace.
The cooperative stop flag never interrupts an in-flight three-arm sequence.
"""
from pathlib import Path
import ast
import hashlib
import json
import os
import sys
import time
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
CODE = Path(__file__).resolve().parent
LEGACY = ROOT/'outputs/c-mean-task-alignment-20261020/run-01'
RR1 = ROOT/'outputs/c-mean-task-alignment-20261020/rr1-01'
PREVIOUS = RR1
C1 = ROOT/'outputs/c-mean-task-alignment-20261020/rr1-c1-01'
IT1 = ROOT/'outputs/c-mean-task-alignment-20261020/rr1-it1-01'
_RUN_NAME = os.environ.get('IT1_RR1_OUTPUT_NAME','it1-rr1-01')
assert _RUN_NAME in {'it1-rr1-01','it1-rr1-02','it1-rr1-03','it1-rr1-04','it1-rr1-05'}
OUT = ROOT/'outputs/c-mean-task-alignment-20261020'/_RUN_NAME
DOC = ROOT/'docs/c-mean-task-alignment/rr1/it1/recovery-rr1'
if _RUN_NAME!='it1-rr1-01': DOC=DOC/('attempt-'+_RUN_NAME[-2:])
_execution = json.loads((LEGACY/'manifests/execution-code.json').read_text(encoding='utf-8'))
_rr_execution = json.loads((RR1/'manifests/execution-code.json').read_text(encoding='utf-8'))
_c1_execution = json.loads((C1/'manifests/execution-code.json').read_text(encoding='utf-8'))
_p = ROOT/'eval/c_mean_task_alignment/common.py'
assert hashlib.sha256(_p.read_bytes()).hexdigest() == _execution['files'][_p.relative_to(ROOT).as_posix()]
_t = ast.parse(_p.read_text(encoding='utf-8'))
_t.body = [n for n in _t.body if not (isinstance(n, ast.Assign) and any(
    isinstance(v, ast.Name) and v.id in {'ROOT','CODE','OUT','DOC'} for v in n.targets))]
exec(compile(ast.fix_missing_locations(_t), str(_p), 'exec'), globals())
_ORIGINAL_SHA = sha
for _file, _index, _names in [
    ('eval/c_mean_task_alignment_rr1/common.py', _rr_execution, {'sha','contract','_authorize_old','package'}),
    ('eval/c_mean_task_alignment_rr1_c1/common.py', _c1_execution, {'assets','artifact'})]:
    _p = ROOT/_file
    assert hashlib.sha256(_p.read_bytes()).hexdigest() == _index['files'][_file]
    _t = ast.parse(_p.read_text(encoding='utf-8'))
    _t.body = [n for n in _t.body if isinstance(n, ast.FunctionDef) and n.name in _names]
    exec(compile(ast.fix_missing_locations(_t), str(_p), 'exec'), globals())
_PARENT_START = float(os.environ['IT1_RR1_PARENT_START'])
_PARENT_ACTIVITY = 4651.995934466395
_PARENT_PILOT = 4651.995936966414

def timing_elapsed(): return time.perf_counter()-_PARENT_START
def elapsed(): return _PARENT_ACTIVITY+timing_elapsed()
def pilot_elapsed(): return _PARENT_PILOT+timing_elapsed()

def guard():
    require(not STOP.is_set(), 'IT1-RR1 fatal failure')
    require(timing_elapsed()<900, 'IT1-RR1 hard900s cap')
    require(pilot_elapsed()<5700, 'IT1-RR1 cumulative95min cap')
    require(elapsed()<28800, 'IT1-RR1 cumulative8h cap')

def cost_checkpoint(*args, **kwargs):
    raise RuntimeError('Only independent supervisor owns the activity ledger')

def promote(): raise RuntimeError('IT1-RR1 cannot start full experiment')

sys.path.append(str(ROOT/'eval/c_mean_task_alignment_rr1'))
