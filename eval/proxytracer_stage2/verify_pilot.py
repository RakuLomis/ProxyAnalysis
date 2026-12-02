"""Read-only certification of the completed ProxyTracer Stage 2 pilot."""

from collections import Counter, defaultdict
from hashlib import file_digest
import json
from math import isfinite
from pathlib import Path
from time import perf_counter


ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT/'outputs/proxytracer-stage2/run-01/pilot/a01'
PILOT_IDS = ('S1-URL-shadowsocks-1', 'S1-DOM-shadowsocks-1')
ARMS = ('Post-SUP', 'Post-PT', 'ProxyTracer-P', 'ProxyTracer-G')
SEEDS = (20261112, 20261113, 20261114)
SELECT_SEED = 20261111
RECIPES = (
    dict(id='C0', lr=.0003, gamma=.0001),
    dict(id='C1', lr=.0003, gamma=.001),
    dict(id='C2', lr=.001, gamma=.0001),
    dict(id='C3', lr=.001, gamma=.001),
)
TOLERANCES = dict(logits_atol=1e-4, logits_rtol=1e-4, parameters_atol=5e-5,
                  gradient_atol=1e-4, gradient_rtol=1e-4)


def _require(ok, why):
    if not bool(ok):
        raise RuntimeError('ProxyTracer independent pilot check: '+why)


def _sha(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def _descriptor(path):
    return dict(path=path.relative_to(ROOT).as_posix(), sha256=_sha(path))


def _checked(desc):
    _require(set(desc) == {'path', 'sha256'}, 'strict path and SHA256 descriptor')
    path = Path(desc['path'])
    _require(not path.is_absolute() and '..' not in path.parts and path.as_posix() == desc['path'],
             'canonical workspace relative path')
    path = ROOT/path
    _require(_sha(path) == desc['sha256'], 'source bytes differ from sealed descriptor '+desc['path'])
    return path


def _read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def _metadata(desc):
    path = _checked(desc)
    _require(path.suffix == '.json', 'metadata-only JSON reader')
    return _read(path)


def _source(home, desc):
    _require(_checked(desc) == home/'source.json', 'same completed source table')
    rows = _metadata(desc)
    expected = {
        'common.py', 'data.py', 'engineering.py', 'network.py', 'run.py',
        'tests_data.py', 'trainer.py',
    }
    names = set()
    for row in rows:
        live, archive = _checked(row['live']), _checked(row['archived'])
        _require(live.parent == Path(__file__).parent and live.suffix == '.py'
                 and archive == home/'source-snapshot'/live.name
                 and row['live']['sha256'] == row['archived']['sha256']
                 and live.name not in names, 'exact immutable pilot source copy')
        names.add(live.name)
    _require(expected <= names and 'verify_pilot.py' not in names,
             'complete executed pilot code; reviewer added after source freeze')
    return names


def _engineering(p1, summary):
    synthetic = summary['synthetic']
    _require(p1['passed'] and p1['result'] == synthetic
             and p1['permissions']['passed']
             and all(p1['permissions'][k] for k in (
                 'post_arms_pre_denied', 'outer_test_post_denied', 'inner_validation_pre_denied')),
             'synthetic permissions and same engineering policy')
    _require(synthetic['passed'] and synthetic['synthetic_only']
             and synthetic['checks']['passed'] and synthetic['profile']['passed']
             and synthetic['checks']['tolerances'] == synthetic['profile']['tolerances'] == TOLERANCES,
             'fixed short-run numerical gates')
    checks = synthetic['checks']
    _require(checks['hand_loss']['passed'] and checks['independent_clipping']['passed']
             and checks['exact_target_permutation']['passed'] and checks['weighted_CE']['passed']
             and len(checks['independent_replay']) == 4
             and all(r['passed'] for r in checks['independent_replay']),
             'independent loss, gradients, permutation, clipping and batching')
    profile = synthetic['profile']['records']
    _require({(r['n'], r['concurrency'], r['mode']) for r in profile} ==
             {(n, count, mode) for n in (60, 90, 240, 360)
              for count in (1, 8, 16, 32) for mode in ('eager', 'graph')},
             'all preregistered shapes and concurrency modes tested')
    accepted = synthetic['production_length_replay'][-1]
    _require(accepted['passed'] and accepted['steps_per_phase'] == 1000
             and accepted['execution'] == synthetic['selected_execution'] == 'graph'
             and accepted['concurrency'] == synthetic['selected_concurrency'] == 1,
             'same fully qualified scalar graph execution')
    expected = Counter((n, k, 'ProxyTracer-P') for n in (60, 90, 240, 360) for k in (5, 30))
    expected.update((90, 30, arm) for arm in ARMS)
    actual = Counter((r['n'], r['classes'], r['arm']) for r in accepted['records'])
    _require(actual == expected and all(
        r['passed'] and 0 <= r['parameter_max_error'] <= TOLERANCES['parameters_atol']
        and isfinite(r['logits_max_error']) and r['logits_max_error'] >= 0
        for r in accepted['records']), 'all full-length execution shapes and arms meet fixed gates')
    for n in ('60', '90', '240', '360'):
        bucket = synthetic['selected_buckets'][n]
        _require(bucket['passed'] and bucket['concurrency'] == 1 and bucket['mode'] == 'graph'
                 and str(bucket['n']) == n, 'selected per-shape policy provenance')
    return dict(passed=True, execution='graph', concurrency=1,
                full_length_records=len(accepted['records']), steps_per_phase=1000,
                rejected_policies=sum(not p['passed'] for p in synthetic['production_length_replay']),
                max_parameter_error=max(r['parameter_max_error'] for r in accepted['records']),
                max_logit_error=max(r['logits_max_error'] for r in accepted['records']))


def _endpoint(home, row, scope, by_id, recipes, *, final):
    context = {key: row[key] for key in (('role_id', 'arm', 'seed', 'recipe') if final else
                                       ('role_id', 'inner', 'arm', 'recipe'))}
    uid = (f"{row['role_id']}-final-{row['arm']}-{row['seed']}" if final else
           f"{row['role_id']}-inner{row['inner']}-{row['arm']}-{row['recipe']}")
    _require(row['uid'] == uid and row['arm'] in ARMS and row['recipe'] in recipes,
             'exact endpoint UID and registered recipe')
    meta_path = _checked(row['metadata'])
    model_path = _checked(row['model'])
    _require(meta_path == home/'models'/(uid+'.json') and model_path == home/'models'/(uid+'.pt'),
             'same-scoped sealed checkpoint destinations')
    metadata = _metadata(row['metadata'])
    inner = None if final else row['inner']
    train = [sid for sid in scope['train'] if inner is None or by_id[sid]['repetition'] != inner]
    n = len(train)
    _require(metadata['passed'] and metadata['context'] == context and metadata['model'] == row['model']
             and metadata['train_ids'] == train and n == (90 if final else 60)
             and set(train).isdisjoint(scope['test']), 'exact train members bound to sidecar and outer scope')
    audit = metadata['audit']
    recipe = recipes[row['recipe']]
    _require(audit['passed'] and audit['arm'] == row['arm']
             and audit['seed'] == (row['seed'] if final else SELECT_SEED)
             and audit['lr'] == recipe['lr'] and audit['gamma'] == recipe['gamma']
             and audit['rows'] == n and audit['dimensions'] == 6
             and audit['classes'] == len(scope['classes']) and audit['execution'] == 'graph'
             and audit['independent_models'] == 1 and audit['steps_per_phase'] == 1000
             and audit['adam_state_reset'] and len(audit['phases']) == 2,
             'registered complete two-stage training')
    for i, phase in enumerate(audit['phases'], 1):
        _require(phase['phase'] == i and phase['steps'] == 1000
                 and all(isfinite(phase[name]) and phase[name] >= 0 for name in (
                     'clean_initial_data', 'clean_final_data', 'initial_regularization',
                     'final_regularization', 'max_gradient_norm', 'seconds')),
                 'finite loss, regularization and phase accounting')
        changes = phase['parameter_change']
        _require(set(changes) == {'post_', 'aux_', 'drift_', 'head_'}
                 and all(isfinite(v) and v >= 0 for v in changes.values())
                 and changes['post_'] > 0, 'finite active post encoder updates')
        if i == 2 or row['arm'] == 'Post-SUP':
            _require(changes['aux_'] == changes['drift_'] == 0 and changes['head_'] > 0,
                     'supervised phase updates the whole post classifier only')
        else:
            _require(changes['aux_'] > 0 and changes['drift_'] > 0 and changes['head_'] == 0,
                     'paired/post pretraining updates both encoders and bridge')
    warm = metadata['warm_audit']
    _require(warm['accepted'] and warm['classes'] == len(scope['classes'])
             and warm['dimensions'] == 6 and warm['row_count'] == n and warm['lambda_x'] == .0025
             and warm['bias_regularized'] is False and warm['max_gradient'] <= 1e-5
             and warm['objective_replay_error'] < 1e-10 and warm['gradient_replay_error'] < 1e-10,
             'same fitting member LR initialization passed original coordinate numerical gates')
    if not final:
        _require(isfinite(row['validation_CE']) and row['validation_CE'] >= 0,
                 'finite inner-only selection loss')
    return dict(uid=uid, metadata=row['metadata'], model=row['model'])


def _access(summary, book):
    journal = _metadata(summary['access'])
    events = journal['events']
    _require([r['sequence'] for r in events] == list(range(1, len(events)+1)),
             'continuous current-process access journal')
    observed = defaultdict(set)
    for e in events:
        if e['operation'] != 'Stage2_numeric_training_projection':
            continue
        rid, sid, inner = e['scope_id'], e['session_id'], e['inner_repeat']
        _require(rid in PILOT_IDS and sid in book['by_id'], 'exact real pilot read roster')
        scope, visit = book['scopes'][rid], book['by_id'][sid]
        _require(sid in scope['train'] and sid not in scope['test']
                 and e['outer_test_pre_reads'] == e['inner_validation_pre_reads'] == 0,
                 'outer test absent from every numerical read')
        _require(inner is None or inner in scope['inner_repeats'], 'legal inner fold')
        purpose, side, arm = e['purpose'], e['side'], e['arm']
        if purpose == 'validation':
            _require(side == 'post' and inner == visit['repetition'], 'validation can read post only')
        else:
            _require(purpose == 'train' and (inner is None or visit['repetition'] != inner),
                     'exact train projection')
        _require(arm in ('Post-PT', 'ProxyTracer-P') and
                 (side == 'post' or side == 'pre' and arm == 'ProxyTracer-P' and purpose == 'train'),
                 'separate post-only and paired reader capabilities')
        ref = book['event_refs'][sid][side]
        _require(e['path'] == ref['path'] and e['sha256'] == ref['sha256']
                 and e['numeric_rows'] == ref['rows'], 'typed side and archived numerical provenance')
        key = (rid, inner, purpose, side, arm)
        _require(sid not in observed[key], 'one cache miss per numerical capability')
        observed[key].add(sid)
    expected = {}
    for rid in PILOT_IDS:
        scope = book['scopes'][rid]
        for inner in (None, *scope['inner_repeats']):
            train = {sid for sid in scope['train'] if inner is None or
                     book['by_id'][sid]['repetition'] != inner}
            for arm in ('Post-PT', 'ProxyTracer-P'):
                expected[rid, inner, 'train', 'post', arm] = train
                if inner is not None:
                    expected[rid, inner, 'validation', 'post', arm] = set(scope['train'])-train
            expected[rid, inner, 'train', 'pre', 'ProxyTracer-P'] = train
    _require(dict(observed) == expected, 'all and only required train/inner-validation inputs read')
    _require(summary['access_check']['passed']
             and summary['access_check']['outer_test_numeric_reads'] ==
             summary['access_check']['validation_pre_reads'] == 0, 'same primary access audit')
    return dict(passed=True, events=len(events), numeric_reads=sum(map(len, observed.values())),
                exact_scope_capabilities=len(observed), outer_test_reads=0, validation_pre_reads=0,
                basis='frozen reader source and typed access journal; not OS-level tracing')


def verify(home):
    """Authenticate completed bytes without deserializing any checkpoint or test data."""
    started = perf_counter()
    home = Path(home).absolute()
    _require(home == PILOT and (home/'complete.json').is_file(), 'finished fixed pilot required')
    complete = _read(home/'complete.json')
    p0, p1 = (_read(home/name) for name in ('P0-complete.json', 'P1-complete.json'))
    _require(complete['passed'] and complete['experiment'] == p0['experiment'] == 'ProxyTracer-Stage2'
             and complete['stage'] == 'P2-complete' and p0['stage'] == 'P0-complete'
             and p0['approved_pilot_ids'] == list(PILOT_IDS) and p0['cap'] == 3600 and p0['reserve'] == 300
             and p0['arms'] == list(ARMS) and p0['recipes'] == list(RECIPES)
             and p0['selection_seed'] == SELECT_SEED and p0['final_seeds'] == list(SEEDS)
             and p0['test_pre_allowed'] is False and p0['outer_test_scoring_allowed'] is False
             and complete['outer_test_rows_scored'] == complete['outer_test_pre_reads'] == 0,
             'exact completed P0-P2 authority and no outer evaluation')
    _checked(p0['plan'])
    book = _metadata(p0['inventory'])
    _require(book['passed'] and len(book['scopes']) == 40 and len(book['by_id']) == 480,
             'same full intended forty-role roster and 480 visits')
    sources = _source(home, complete['source'])
    _require(p1['source'] == complete['source'] and p1['runtime'] == complete['runtime'],
             'same live source and accepted CUDA runtime')
    execution = _engineering(p1, complete)
    inner_path, selection_path = home/'inner-complete.json', home/'selection-complete.json'
    inner, selection = _read(inner_path), _read(selection_path)
    _require(inner['passed'] and selection['passed'] and inner['numerical_execution'] == 'graph'
             and selection['test_rows_scored'] == 0 and selection['choices'] == complete['choices'],
             'complete inner selection before any outer scoring')
    expected_inner = {(rid, repeat, arm, r['id']) for rid in PILOT_IDS
                      for repeat in book['scopes'][rid]['inner_repeats'] for arm in ARMS for r in RECIPES}
    _require(len(inner['endpoints']) == complete['inner_endpoints'] == len(expected_inner) == 96 and
             {(e['role_id'], e['inner'], e['arm'], e['recipe']) for e in inner['endpoints']} == expected_inner,
             'all ninety-six fixed recipe/inner/arm endpoints')
    recipe_map = {r['id']: r for r in RECIPES}
    checked = [_endpoint(home, row, book['scopes'][row['role_id']], book['by_id'], recipe_map, final=False)
               for row in inner['endpoints']]
    choices = {}
    for rid in PILOT_IDS:
        choices[rid] = {}
        for arm in ARMS:
            values = []
            for recipe in RECIPES:
                rows = [e for e in inner['endpoints'] if e['role_id'] == rid and e['arm'] == arm
                        and e['recipe'] == recipe['id']]
                values.append(dict(recipe, CE=sum(e['validation_CE'] for e in rows)/3))
            choices[rid][arm] = min(values, key=lambda r: (r['CE'], -r['gamma'], r['lr'], r['id']))
    _require(choices == selection['choices'], 'independent three-fold recipe selection and ties')
    finals = complete['final_endpoints']
    _require(len(finals) == complete['final_models'] == 24
             and {(e['role_id'], e['arm'], e['seed']) for e in finals} ==
             {(rid, arm, seed) for rid in PILOT_IDS for arm in ARMS for seed in SEEDS}
             and all(e['recipe'] == choices[e['role_id']][e['arm']]['id'] for e in finals),
             'all selected final endpoints and fixed seeds')
    checked.extend(_endpoint(home, row, book['scopes'][row['role_id']], book['by_id'], recipe_map, final=True)
                   for row in finals)
    access = _access(complete, book)
    _checked(complete['report'])
    progress = _read(home/'progress.json')
    _require(progress['stage'] == 'P2-complete' and
             0 <= complete['activity_seconds'] <= progress['activity_seconds'] < p0['cap'],
             'completed monotone pilot clock inside approved cumulative cap')
    elapsed = perf_counter()-started
    return dict(passed=True, experiment='ProxyTracer-Stage2', pilot=_descriptor(home/'complete.json'),
                p0=_descriptor(home/'P0-complete.json'), p1=_descriptor(home/'P1-complete.json'),
                inventory=p0['inventory'], source=complete['source'],
                inner=_descriptor(inner_path), selection=_descriptor(selection_path),
                access=complete['access'], report=complete['report'], source_files=len(sources),
                checked_endpoints=len(checked), reusable_inner_candidates=96, reusable_final_models=24,
                execution=execution, permissions=access, outer_test_scoring_performed=False,
                tensor_deserializations=0, verification_seconds=elapsed,
                inherited_activity_seconds=progress['activity_seconds'],
                activity_seconds=progress['activity_seconds']+elapsed,
                full_remaining_estimate_seconds=complete['estimated_remaining_seconds'])
