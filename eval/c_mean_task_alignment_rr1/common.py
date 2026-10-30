"""Independent RR1 runtime. Legacy definitions are verified, never mutated."""
import time as _boot_time
_BOOT = _boot_time.perf_counter()
from pathlib import Path
import ast
import json
import hashlib

ROOT = Path(__file__).resolve().parents[2]
CODE = Path(__file__).resolve().parent
LEGACY = ROOT/'outputs/c-mean-task-alignment-20261020/run-01'
OUT = ROOT/'outputs/c-mean-task-alignment-20261020/rr1-01'
DOC = ROOT/'docs/c-mean-task-alignment/rr1'
RRPLAN = ROOT/'plan/CMA1-RR1-anonymous-target-repair-and-recovery-plan-20261020.md'
_source = ROOT/'eval/c_mean_task_alignment/common.py'
_execution = json.loads((LEGACY/'manifests/execution-code.json').read_text(encoding='utf-8'))
assert hashlib.sha256(_source.read_bytes()).hexdigest() == _execution['files'][_source.relative_to(ROOT).as_posix()]
_tree = ast.parse(_source.read_text(encoding='utf-8'))
_tree.body = [n for n in _tree.body if not (isinstance(n, ast.Assign) and any(
    isinstance(t, ast.Name) and t.id in {'ROOT','CODE','OUT','DOC'} for t in n.targets))]
exec(compile(ast.fix_missing_locations(_tree), str(_source), 'exec'), globals())

# The preceding compile creates this module's own functions and state; no
# original module object or original global OUT is imported or overwritten.
_ORIGINAL_SHA = sha
_RR_PRIOR = 0.
_RR_START = None
_OLD_BUDGET = read(LEGACY/'cost-ledger.json')
_HEARTBEAT = None
_HEARTBEAT_STOP = threading.Event()
_PHASE = 'not_started'


def sha(p):
    p = Path(p).resolve()
    require(not p.name.startswith(('H-', 'source-query-')) or p.suffix == '.json',
            'RR1 cannot open any query/H payload, even for hashing')
    return _ORIGINAL_SHA(p)


def contract():
    global _CONTRACT
    p = LEGACY/'manifests/contract.json'
    expected = read(LEGACY/'manifests/seal.json')['sha256']
    checked(p, expected, 'RR1-parent-contract')
    if _CONTRACT is None:
        _CONTRACT = read(p)
    checked(PLAN, _CONTRACT['plan_sha256'], 'RR1-original-plan')
    return _CONTRACT


def assets():
    global _ASSETS
    if _ASSETS is None:
        c = contract(); p = LEGACY/'manifests/frozen-asset-index.json'
        checked(p, c['asset_index_sha256'], 'RR1-original-asset-index')
        _ASSETS = dict(read(p)['files'])
        for extra in sorted((LEGACY/'manifests').glob('engineering-assets-supplement*.json')):
            m = read(extra)
            require(m['parent_contract_sha256'] == sha(LEGACY/'manifests/contract.json'),
                    'RR1 inherited supplement parent mismatch')
            for name, value in m['files'].items():
                require(name not in _ASSETS or _ASSETS[name] == value, 'RR1 conflicting asset')
                _ASSETS[name] = value
        p = OUT/'manifests/legacy-assets.json'
        if p.exists():
            _ASSETS.update(read(p)['files'])
    return _ASSETS


def _authorize_old(p, purpose, columns=None):
    p = Path(p).resolve()
    require(any(p.is_relative_to(root) for root in [OLD, PQ2, TD1, LEGACY, ROOT/'eval']),
            'RR1 read outside inherited assets')
    require(not p.name.startswith(('H-', 'source-query-')) or p.suffix == '.json',
            'RR1 query/H payload capability forbidden')
    key = rel(p); require(key in assets(), 'RR1 unregistered asset: '+key)
    checked(p, assets()[key], purpose)
    return p


def artifact(p):
    p = Path(p).resolve()
    require(p.is_relative_to(OUT) or p.is_relative_to(LEGACY), 'RR1 local/legacy artifact scope')
    m = read(p.with_suffix('.json'))
    if p.is_relative_to(LEGACY):
        _authorize_old(p, 'RR1-legacy-artifact')
        require(assets()[rel(p)] == m['sha256'], 'RR1 legacy payload/sidecar mismatch')
    else:
        checked(p, m['sha256'], 'RR1-artifact')
    return torch.load(p, map_location=device(), weights_only=True)


def package(r, name, purpose, columns=None, filters=None):
    global _ROLE_REGISTRY
    if _ROLE_REGISTRY is None:
        c = contract(); _ROLE_REGISTRY = {v['id']:v for v in c['roles']+c['source_tasks']}
    require(r.get('id') in _ROLE_REGISTRY and r == _ROLE_REGISTRY[r['id']],
            'RR1 caller changed sealed role/C/U permissions')
    targets = {'C-oof-target-P': 'C-paired', 'C-oof-target-G': 'C-group-post',
               'RR1-legacy-comparison-target': 'C-paired'}
    if purpose in targets:
        require(name == targets[purpose], 'RR1 target capability/package mismatch')
        require((LEGACY/'C-oof'/r['id']/'complete.json').exists(), 'RR1 C clouds not sealed')
        require(columns is not None and filters is not None, 'RR1 target projection/filter required')
        allowed = {'content_token','local_visit'} | set(
            ['post_'+v for v in ATOMIC] if name == 'C-paired' else ATOMIC)
        require(set(columns) <= allowed and not any(v.startswith('pre_') for v in columns),
                'RR1 targets requested non-post fields')
        expected = sorted(token('pq-content:', c) for c in r['C_contents'])
        require(filters == [('content_token','in',expected)], 'RR1 target C filter changed')
    elif purpose == 'train':
        require(name in {'source-pre','source-post','source-pre-flow','C-post'},
                'RR1 material training package forbidden')
    else:
        require(False, 'RR1 unregistered package purpose: '+purpose)
    path = OLD/'packages'/r['id']/(name+'.parquet')
    meta = old_read(path.with_suffix('.package.json'), 'RR1-training-metadata')
    require(meta['role_id'] == r['id'] and meta['kind'] == name, 'RR1 package metadata routing')
    d = old_frame(path, purpose, columns=columns, filters=filters)
    if 'content_id' in d:
        allowed_c = r['C_contents'] if name.startswith('C-') else r['train_contents']
        require(set(d.content_id) <= set(allowed_c), 'RR1 forbidden target U/content')
    if 'content_token' in d and name.startswith('C-'):
        require(set(d.content_token) <= set(token('pq-content:', c) for c in r['C_contents']),
                'RR1 C target crossed content scope')
    if 'protocol' in d:
        require(set(d.protocol) <= ({r['target']} if name.startswith('C-') else set(r['sources'])),
                'RR1 forbidden deployment')
    return d


def budget_start():
    global _RR_PRIOR, _RR_START, _HEARTBEAT
    p = OUT/'cost-ledger.json'
    previous = read(p) if p.exists() else {}
    _RR_PRIOR = float(previous.get('repair_seconds', 0.))
    _RR_START = _BOOT
    cost_checkpoint('RR1_process_start')
    def loop():
        while not _HEARTBEAT_STOP.wait(5.):
            cost_checkpoint('heartbeat:'+_PHASE)
    _HEARTBEAT = threading.Thread(target=loop, daemon=True); _HEARTBEAT.start()


def repair_elapsed():
    return _RR_PRIOR + (time.perf_counter()-_RR_START if _RR_START is not None else 0.)


def elapsed():
    return float(_OLD_BUDGET['activity_seconds']) + repair_elapsed()


def pilot_elapsed():
    return float(_OLD_BUDGET['pilot_seconds']) + repair_elapsed()


def guard():
    require(not STOP.is_set(), 'RR1 execution stopped')
    require(repair_elapsed() < 1200, 'RR1 cumulative repair 20min cap exhausted')
    require(pilot_elapsed() < 3600, 'RR1 inherited cumulative pilot 1h cap exhausted')
    require(elapsed() < 28800, 'RR1 inherited cumulative full 8h cap exhausted')


def cost_checkpoint(stage='heartbeat'):
    if _RR_START is None: return
    with _LOCK:
        p = OUT/'cost-ledger.json'
        b = read(p) if p.exists() else {'events':[]}
        b.update(legacy_activity_seconds=float(_OLD_BUDGET['activity_seconds']),
                 repair_seconds=repair_elapsed(), activity_seconds=elapsed(),
                 pilot_seconds=pilot_elapsed(), last_unix=time.time())
        b['events'].append(dict(stage=stage,repair_seconds=repair_elapsed(),unix=time.time()))
        write(p,b)


def progress(name, **fields):
    global _PHASE
    _PHASE = name
    write(OUT/'progress.json',dict(stage=name,pid=os.getpid(),unix=time.time(),
        repair_seconds=repair_elapsed(),activity_seconds=elapsed(),pilot_seconds=pilot_elapsed(),**fields))
    print(name,fields,flush=True)


def codecheck():
    for name, expected in _execution['files'].items():
        checked(ROOT/name, expected, 'RR1-unchanged-legacy-source')
    p = OUT/'manifests/execution-code.json'
    if p.exists():
        for name, expected in read(p)['files'].items():
            checked(ROOT/name, expected, 'RR1-execution-code')


def promote():
    require(False, 'RR1 R0-R4 never promotes or starts full experiment')


@contextlib.contextmanager
def stage(name):
    configure(); codecheck(); start=time.perf_counter(); progress(name+'_running')
    try:
        guard(); yield; guard()
        write(OUT/'stages'/(name+'.json'),dict(passed=True,seconds=time.perf_counter()-start,
             read_counts=dict(_READS),unique_read_files=len(_FILES)))
        progress(name+'_complete',seconds=time.perf_counter()-start)
    except BaseException as exc:
        write(OUT/'failures'/f'{name}-{time.time_ns()}.json',dict(type=type(exc).__name__,
            exception=str(exc),seconds=time.perf_counter()-start,automatic_retry=False))
        progress(name+'_stopped',reason=str(exc)); raise
    finally:
        write(OUT/'audits/access-events'/(name+'.json'),dict(events=list(_EVENTS.values()),
             read_counts=dict(_READS),unique_read_files=dict(_FILES),
             provenance='current RR1 API observations, not an OS sandbox proof'))
        cost_checkpoint(name)


def shutdown():
    _HEARTBEAT_STOP.set()
    if _HEARTBEAT is not None: _HEARTBEAT.join(timeout=1)
    cost_checkpoint('RR1_process_exit')
