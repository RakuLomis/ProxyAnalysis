"""Independent full recovery runtime over immutable CMA1 numerical definitions.

Only permissions, provenance, activity accounting and stopping are defined here.
The parent coordinator owns the authoritative live activity ledger.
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
C1 = ROOT/'outputs/c-mean-task-alignment-20261020/rr1-c1-01'
IT1 = ROOT/'outputs/c-mean-task-alignment-20261020/it1-rr1-05'
OUT = ROOT/'outputs/c-mean-task-alignment-20261020/full-rr2-r1-01'
DOC = ROOT/'docs/c-mean-task-alignment/full-rr2/engineering-r1'
PARENT_ACTIVITY = 5368.315561366355
FULL_CAP_SECONDS = 37800.0
CONSERVATIVE_GATE_SECONDS = 30240.0
_PARENT_START = float(os.environ['CMA1_FULL_PARENT_START'])
_RUN_ID = os.environ.get('CMA1_FULL_RUN_ID', '')
_execution = json.loads((LEGACY/'manifests/execution-code.json').read_text(encoding='utf-8-sig'))
_rr_execution = json.loads((RR1/'manifests/execution-code.json').read_text(encoding='utf-8-sig'))
_source = ROOT/'eval/c_mean_task_alignment/common.py'
assert hashlib.sha256(_source.read_bytes()).hexdigest() == _execution['files'][_source.relative_to(ROOT).as_posix()]
_tree = ast.parse(_source.read_text(encoding='utf-8'))
_tree.body = [n for n in _tree.body if not (
    isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and
    t.id in {'ROOT', 'CODE', 'OUT', 'DOC'} for t in n.targets))]
exec(compile(ast.fix_missing_locations(_tree), str(_source), 'exec'), globals())
_ORIGINAL_SHA = sha
_PILOT = False
_CLOCK = _PARENT_START
_PRIOR = PARENT_ACTIVITY
_PHASE = 'not_started'
_PARENT_PILOT = float(read(IT1/'cost-ledger.json')['pilot_seconds'])
PROGRESS_CALLBACK = None
_CONTROL_THREAD = None
_CONTROL_QUIT = threading.Event()
_COOPERATIVE_REQUEST = None
_CONTROL_ERROR = None


class SafeStop(RuntimeError):
    """Cooperative boundary stop; does not mark a scientific failure."""


def _phase_allowed(name):
    if name == 'H-pre.parquet' or name.startswith('H-pre'):
        require(False, 'Actual H-pre bytes are forbidden')
    markers = {
        'H-post.parquet': OUT/'manifests/all-models-seal.json',
        'H-label.parquet': OUT/'outer/predictions/complete.json',
        'source-query-pre.parquet': OUT/'manifests/all-models-seal.json',
        'source-query-post.parquet': OUT/'manifests/all-models-seal.json',
        'source-query-label.parquet': OUT/'source/predictions/complete.json',
    }
    if name.startswith(('H-', 'source-query-')) and name.endswith('.parquet'):
        require(name in markers, 'Unregistered query/H payload capability')
        marker = markers[name]
        require(marker.exists() and read(marker).get('passed') is True,
                'Current full recovery phase barrier not reached: '+name)


def sha(p):
    p = Path(p).resolve()
    _phase_allowed(p.name)
    return _ORIGINAL_SHA(p)


def contract():
    global _CONTRACT
    p = LEGACY/'manifests/contract.json'
    expected = read(LEGACY/'manifests/seal.json')['sha256']
    checked(p, expected, 'full-parent-contract')
    if _CONTRACT is None:
        _CONTRACT = read(p)
    checked(PLAN, _CONTRACT['plan_sha256'], 'full-original-approved-plan')
    return _CONTRACT


def assets():
    global _ASSETS
    if _ASSETS is None:
        c = contract()
        p = LEGACY/'manifests/frozen-asset-index.json'
        checked(p, c['asset_index_sha256'], 'full-inherited-asset-index')
        merged = dict(read(p)['files'])
        for extra in sorted((LEGACY/'manifests').glob('engineering-assets-supplement*.json')):
            v = read(extra)
            require(v['parent_contract_sha256'] == sha(LEGACY/'manifests/contract.json'),
                    'Inherited supplement parent mismatch')
            for name, value in v['files'].items():
                require(name not in merged or merged[name] == value,
                        'Conflicting inherited asset: '+name)
                merged[name] = value
        p = RR1/'manifests/legacy-assets.json'
        proof = read(OUT/'manifests/parent-stops-preserved.json')['files']
        require(rel(p) in proof, 'RR1 index is absent from recovery preservation proof')
        checked(p, proof[rel(p)], 'full-RR1-accepted-asset-index')
        for name, value in read(p)['files'].items():
            require(name not in merged or merged[name] == value,
                    'Conflicting accepted RR1 asset: '+name)
            merged[name] = value
        _ASSETS = merged
    return _ASSETS


def _authorize_old(p, purpose, columns=None):
    p = Path(p).resolve()
    require(any(p.is_relative_to(v) for v in [OLD, PQ2, TD1, LEGACY, ROOT/'eval']),
            'Inherited read outside registered roots')
    key = rel(p)
    require(key in assets(), 'Unregistered inherited asset: '+key)
    name = p.name
    require(not name.startswith('H-pre'), 'Actual H-pre is forbidden')
    if p.is_relative_to(OLD/'packages') and p.suffix == '.parquet':
        if name.startswith('H-'):
            require(name in {'H-post.parquet', 'H-label.parquet'}, 'Unregistered H payload')
            expected = 'H-query' if name == 'H-post.parquet' else 'H-score'
            require(purpose == expected, 'H capability/purpose mismatch')
            _phase_allowed(name)
        elif name.startswith('source-query-'):
            require('/source/' in key, 'Source query scope changed')
            purposes = {'source-query-pre.parquet':'source-query-generate',
                        'source-query-post.parquet':'source-query-post',
                        'source-query-label.parquet':'source-score'}
            require(name in purposes and purpose == purposes[name],
                    'Source query capability/purpose mismatch')
            _phase_allowed(name)
    if purpose == 'P0-metadata':
        require(columns is not None and not any(
            v in POS or v in ATOMIC or v.startswith(('pre_', 'post_')) for v in columns),
            'P0 metadata requested traffic values')
    checked(p, assets()[key], purpose)
    return p


def artifact(p):
    p = Path(p).resolve()
    require(p.is_relative_to(OUT) or p.is_relative_to(LEGACY),
            'Full artifact outside local/accepted legacy roots')
    m = read(p.with_suffix('.json'))
    if p.is_relative_to(LEGACY):
        _authorize_old(p, 'full-accepted-legacy-artifact')
        require(assets()[rel(p)] == m['sha256'], 'Legacy artifact sidecar mismatch')
    else:
        checked(p, m['sha256'], 'full-local-artifact')
    return torch.load(p, map_location=device(), weights_only=True)


def _generation_marker(r):
    c = contract()
    reused = set(c['pilot_source_ids']) | set(c['pilot_role_ids'])
    base = LEGACY if r['id'] in reused else OUT
    return base/'C-oof'/r['id']/'complete.json'


def package(r, name, purpose, columns=None, filters=None):
    global _ROLE_REGISTRY
    if _ROLE_REGISTRY is None:
        c = contract()
        _ROLE_REGISTRY = {v['id']:v for v in c['roles']+c['source_tasks']}
    require(r.get('id') in _ROLE_REGISTRY and r == _ROLE_REGISTRY[r['id']],
            'Caller changed sealed role/C/U permissions')
    require(r['kind'] in {'source', 'outer'}, 'Unknown CMA1 scope')
    targets = {'C-oof-target-P':'C-paired', 'C-oof-target-G':'C-group-post',
               'RR1-legacy-comparison-target':'C-paired'}
    if purpose in targets:
        require(name == targets[purpose], 'Target capability/package mismatch')
        marker = _generation_marker(r)
        require(marker.exists() and read(marker).get('passed') is True,
                'P/G C generation must seal before real targets')
        require(columns is not None and filters is not None, 'Target projection/filter required')
        allowed = {'content_token', 'local_visit'} | set(
            ['post_'+v for v in ATOMIC] if name == 'C-paired' else ATOMIC)
        require(set(columns) <= allowed and not any(v.startswith('pre_') for v in columns),
                'Target endpoint requested non-post fields')
        expected = sorted(token('pq-content:', c) for c in r['C_contents'])
        require(filters == [('content_token', 'in', expected)], 'Target C content filter changed')
    elif purpose == 'train':
        require(name in {'source-pre', 'source-post', 'source-pre-flow', 'C-post'},
                'Material training package forbidden')
    else:
        require(purpose in {'C-oof-train-P', 'C-oof-train-G',
                            'C-oof-held-pre-P', 'C-oof-held-pre-G'},
                'Unregistered training package purpose: '+purpose)
        require(columns is not None and filters is not None,
                'C fold must project columns/filter before numeric reads')
        if purpose.endswith('-G'):
            require(name in {'C-group-pre', 'C-group-post'}, 'Group fold cannot read paired C')
        else:
            require(name == 'C-paired', 'Paired fold must read paired C')
        if 'held-pre' in purpose:
            require(name != 'C-group-post' and not any(v.startswith('post_') for v in columns),
                    'Held generation cannot read post values')
    path = OLD/'packages'/r['id']/(name+'.parquet')
    meta = old_read(path.with_suffix('.package.json'), 'full-training-metadata')
    require(meta['role_id'] == r['id'] and meta['kind'] == name, 'Package role/kind routing changed')
    d = old_frame(path, purpose, columns=columns, filters=filters)
    if 'content_id' in d:
        allowed = r['C_contents'] if name.startswith('C-') else r['train_contents']
        require(set(d.content_id) <= set(allowed), 'Forbidden target U/training content')
    if 'content_token' in d and name.startswith('C-'):
        require(set(d.content_token) <= set(token('pq-content:', c) for c in r['C_contents']),
                'C payload crossed content permission')
    if 'protocol' in d:
        require(set(d.protocol) <= ({r['target']} if name.startswith('C-') else set(r['sources'])),
                'Forbidden deployment')
    return d


def continuation_elapsed():
    return time.perf_counter()-_PARENT_START


def elapsed():
    return PARENT_ACTIVITY+continuation_elapsed()


def pilot_elapsed():
    return _PARENT_PILOT


def budget_start():
    """Clock is owned by the already-running parent; never reset it here."""
    global _CONTROL_THREAD
    require(_PILOT is False, 'Full recovery cannot re-enter pilot accounting')
    require(_CONTROL_THREAD is None, 'Worker activity/control may start only once')
    request = OUT/'control/stop-request.json'
    def poll_control():
        global _COOPERATIVE_REQUEST, _CONTROL_ERROR
        while not _CONTROL_QUIT.is_set():
            try:
                if request.exists():
                    value = read(request)
                    require(_RUN_ID and value.get('run_id') == _RUN_ID and
                            isinstance(value.get('reason'), str) and bool(value['reason']) and
                            isinstance(value.get('request_id'), str) and bool(value['request_id']),
                            'Invalid/mismatched cooperative stop request')
                    _COOPERATIVE_REQUEST = value
                    return
            except BaseException as exc:
                # Surface an invalid request or failed control I/O at the next
                # numerical safe point; daemon failure must never be silent.
                _CONTROL_ERROR = type(exc).__name__+': '+str(exc)
                return
            _CONTROL_QUIT.wait(0.5)
    _CONTROL_THREAD = threading.Thread(target=poll_control, daemon=True,
                                       name='CMA1-full-fixed-control-poll')
    _CONTROL_THREAD.start()
    cost_checkpoint('worker_start')


def guard():
    require(not STOP.is_set(), 'Full recovery fatal execution stop')
    require(elapsed() < FULL_CAP_SECONDS, 'Cumulative 10.5h activity budget exhausted')
    require(_CONTROL_ERROR is None, 'Control channel failed: '+str(_CONTROL_ERROR))
    if _COOPERATIVE_REQUEST is not None:
        raise SafeStop(_COOPERATIVE_REQUEST['reason'])


def cost_checkpoint(stage='heartbeat'):
    # Informational worker snapshot only. The independent coordinator writes
    # cost-ledger.json and charges the single parent interval.
    write(OUT/'worker-activity.json', dict(stage=stage, phase=_PHASE,
        pid=os.getpid(), activity_seconds=elapsed(), continuation_seconds=continuation_elapsed(),
        pilot_seconds=pilot_elapsed(), full_cap_seconds=FULL_CAP_SECONDS,
        conservative_gate_seconds=CONSERVATIVE_GATE_SECONDS, authoritative=False,
        unix=time.time(), run_id=_RUN_ID))


def progress(name, **fields):
    global _PHASE
    _PHASE = name
    write(OUT/'progress.json', dict(stage=name, pid=os.getpid(), unix=time.time(),
        continuation_seconds=continuation_elapsed(), activity_seconds=elapsed(),
        pilot_seconds=pilot_elapsed(), **fields))
    if PROGRESS_CALLBACK is not None:
        PROGRESS_CALLBACK(name, fields)
    cost_checkpoint(name)
    print(name, fields, flush=True)


def codecheck():
    for index in [_execution, _rr_execution]:
        for name, expected in index['files'].items():
            checked(ROOT/name, expected, 'full-unchanged-parent-source')
    p = OUT/'manifests/execution-code.json'
    if p.exists():
        for name, expected in read(p)['files'].items():
            checked(ROOT/name, expected, 'full-recovery-source')


def promote():
    require(False, 'Use the explicit full recovery promotion, never replace old pilot promotion')


@contextlib.contextmanager
def stage(name):
    configure()
    codecheck()
    started = time.perf_counter()
    try:
        progress(name+'_running')
        guard()
        yield
        guard()
        write(OUT/'stages'/(name+'.json'), dict(passed=True,
            seconds=time.perf_counter()-started, read_counts=dict(_READS), unique_read_files=len(_FILES)))
        progress(name+'_complete', seconds=time.perf_counter()-started)
    except SafeStop as exc:
        write(OUT/'stages'/(name+'-safe-stop.json'), dict(passed=False, cooperative=True,
            reason=str(exc), seconds=time.perf_counter()-started, automatic_retry=False))
        progress(name+'_safe_stop', reason=str(exc))
        raise
    except BaseException as exc:
        write(OUT/'failures'/(name+'-'+str(time.time_ns())+'.json'), dict(
            type=type(exc).__name__, exception=str(exc), seconds=time.perf_counter()-started,
            read_counts=dict(_READS), automatic_retry=False))
        progress(name+'_stopped', reason=str(exc))
        raise
    finally:
        write(OUT/'audits/access-events'/(name+'.json'), dict(
            events=list(_EVENTS.values()), read_counts=dict(_READS), unique_read_files=dict(_FILES),
            provenance='Observed current full-recovery API events; historical audit gap remains unfilled'))
        if PROGRESS_CALLBACK is not None:
            PROGRESS_CALLBACK(name+'_audit_closed', dict(
                audit_path=rel(OUT/'audits/access-events'/(name+'.json')), phase_end=True))
        cost_checkpoint(name)


def engineering_denials():
    """Negative capability checks; every case must reject before payload I/O.

    Only sealed role/contract/index JSON metadata may be read. No real traffic,
    query, H or training numerical matrix is used to test a denied capability.
    """
    results = []
    def denied(name, fn):
        before = sum(v['count'] for v in _EVENTS.values())
        rejected = False
        reason = ''
        try:
            fn()
        except RuntimeError as exc:
            rejected = True
            reason = str(exc)
        after = sum(v['count'] for v in _EVENTS.values())
        require(rejected and after == before, 'Engineering denial failed before payload I/O: '+name)
        results.append(dict(case=name, denied=True, numeric_API_events_added=0, reason=reason))
    denied('H-pre-hash', lambda: sha(OLD/'packages/never-open/H-pre.parquet'))
    denied('native-PCAP-hash', lambda: sha(ROOT/'Datasets/never-open.pcap'))
    denied('native-numeric-hash', lambda: sha(ROOT/'Datasets/never-open.parquet'))
    r = contract()['roles'][0]
    modified = dict(r, C_contents=list(r['U_contents']))
    denied('changed-C-U-role', lambda: package(modified, 'C-post', 'train', columns=['content_id']))
    denied('target-U-training-package', lambda: package(r, 'target-U-post', 'train'))
    denied('anonymous-target-paired-route', lambda: package(r, 'C-paired', 'C-oof-target-G',
        columns=['content_token', 'local_visit']+['post_'+v for v in ATOMIC],
        filters=[('content_token', 'in', sorted(token('pq-content:', c) for c in r['C_contents']))]))
    denied('held-pre-post-column', lambda: package(r, 'C-paired', 'C-oof-held-pre-P',
        columns=['content_token', 'local_visit', 'post_'+ATOMIC[0]],
        filters=[('content_token', 'in', [token('pq-content:', r['C_contents'][0])])]))
    denied('group-generation-paired-route', lambda: package(r, 'C-paired', 'C-oof-train-G',
        columns=['content_token', 'local_visit'],
        filters=[('content_token', 'in', [token('pq-content:', r['C_contents'][0])])]))
    # This is an initial recovery engineering check: current-run prediction
    # and model seals must not exist yet. Historical seals grant no capability.
    require(not (OUT/'manifests/all-models-seal.json').exists(),
            'Initial engineering may not run after the global model barrier')
    for name in ['H-post.parquet', 'H-label.parquet', 'source-query-pre.parquet',
                 'source-query-post.parquet', 'source-query-label.parquet']:
        denied('unsealed-'+name, lambda name=name: _phase_allowed(name))
    return dict(passed=True, tests=results, numeric_API_events_added=0,
                training_fits=0, source_query_payload_reads=0, H_payload_reads=0,
                proof='Rejected capabilities before payload I/O, not an OS-wide access proof')

