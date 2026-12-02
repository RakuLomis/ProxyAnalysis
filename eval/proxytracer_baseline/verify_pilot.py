"""Independent metadata, file-hash and inner-prediction certification of B1 P2.

This verifier never imports Torch, deserializes checkpoints, reads event tables,
fits a model or opens an outer-test numerical package.
"""

from collections import Counter, defaultdict
import math
from pathlib import Path
from time import perf_counter

from . import common as c


def _finite(value, why):
    c.require(isinstance(value, (int, float)) and not isinstance(value, bool)
              and math.isfinite(value), why)


def _near(left, right, why):
    c.require(math.isfinite(left) and math.isfinite(right)
              and abs(left-right) <= 1e-9+1e-10*abs(right), why)


def _validation(rows, stored, book, scope, val_ids):
    c.require(len(rows) == len(val_ids) and [r['session_id'] for r in rows] == val_ids,
              'exact ordered legal validation predictions')
    classes, matrix, losses = scope['classes'], [[0]*len(scope['classes']) for _ in scope['classes']], []
    truths, protocols = [], []
    key = 'content_id' if scope['label'] == 'url' else 'domain'
    for row in rows:
        visit = book['by_id'][row['session_id']]
        c.require(row['inner_repeat'] == visit['repetition'] == 2,
                  'same numerical holdout repetition for each recorded prediction')
        logits, p = row['logits'], row['probabilities']
        c.require(len(logits) == len(p) == len(classes), 'same validation class coordinate')
        for value in (*logits, *p):
            _finite(value, 'finite recorded logits and probabilities')
        c.require(min(p) >= 0. and abs(sum(p)-1) < 1e-9, 'valid frozen probability vector')
        shift = max(logits)
        denominator = sum(math.exp(value-shift) for value in logits)
        expected_p = [math.exp(value-shift)/denominator for value in logits]
        c.require(max(abs(a-b) for a,b in zip(p, expected_p, strict=True)) < 1e-10,
                  'probabilities independently match stored logits')
        truth = classes.index(visit[key])
        guess = max(range(len(classes)), key=p.__getitem__)
        matrix[truth][guess] += 1
        losses.append(math.log(denominator)+shift-logits[truth])
        truths.append(truth)
        protocols.append(visit['protocol'])
    c.require(stored['confusion'] == matrix, 'independent stored confusion replay')
    f1 = 0.
    for cls in range(len(classes)):
        den = sum(matrix[cls])+sum(r[cls] for r in matrix)
        f1 += (2*matrix[cls][cls]/den if den else 0.)/len(classes)
    actual_accuracy = sum(matrix[i][i] for i in range(len(classes)))/len(rows)
    counts = Counter(zip(protocols, truths, strict=True))
    protocol_count = len(set(protocols))
    weights = [1/(len(classes)*protocol_count*counts[proto, label])
               for proto, label in zip(protocols, truths, strict=True)]
    c.require(abs(sum(weights)-1) < 1e-12, 'same class/deployment validation mass')
    actual_ce = sum(w*loss for w,loss in zip(weights, losses, strict=True))
    _near(stored['macro_F1'], f1, 'independent validation macro F1')
    _near(stored['accuracy'], actual_accuracy, 'independent validation accuracy')
    _near(stored['CE'], actual_ce, 'independent stable validation risk')
    return len(rows)


def _endpoint(home, endpoint, book, *, neural):
    rid, rep, arm = endpoint['role_id'], endpoint['representation'], endpoint['arm']
    scope = book['scopes'][rid]
    c.require(rid in c.PILOT_ROLES and endpoint['inner_repeat'] == 2,
              'only the fixed SS/shared inner pilot roles')
    c.require(rep in ('STAT178', 'W6-log'), 'same fixed feature representations')
    classes = scope['classes']
    dim = 178 if rep == 'STAT178' else 6
    train = [sid for sid in scope['train'] if book['by_id'][sid]['repetition'] != 2]
    validation = [sid for sid in scope['train'] if book['by_id'][sid]['repetition'] == 2]
    c.require(not set(train) & set(validation) and not set(scope['train']) & set(scope['test']),
              'whole-visit inner/outer isolation')
    if neural:
        c.require(arm in c.ARMS and (rep == 'STAT178' or arm == 'Post-SUP'),
                  'same planned neural arm matrix')
        choice, = [r for r in c.RECIPES if r['id'] == endpoint['recipe_id']]
        c.require(choice['id'] in ('C0', 'C5') and endpoint['seed'] == c.SELECT_SEED,
                  'fixed engineering candidates and source selection seed')
        context = dict(role_id=rid, inner_repeat=2, representation=rep, arm=arm,
                       recipe_id=choice['id'], seed=c.SELECT_SEED)
    else:
        c.require(arm == 'Post-LR' and endpoint['recipe_id'].startswith('L'), 'fixed LR arm')
        index = int(endpoint['recipe_id'][1:])
        c.require(index in range(5) and endpoint['lambda_x'] == c.LR_LAMBDAS[index],
                  'the five registered LR coefficients')
        context = dict(role_id=rid, inner_repeat=2, representation=rep, arm=arm,
                       lambda_x=c.LR_LAMBDAS[index], recipe_id=f'L{index}')
    uid = f'{rid}-inner2-{rep}-{arm}-{endpoint["recipe_id"]}'
    c.require(endpoint['uid'] == uid
              and endpoint['model']['path'] == (home/'models'/(uid+'.pt')).relative_to(c.ROOT).as_posix()
              and endpoint['metadata']['path'] == (home/'models'/(uid+'.json')).relative_to(c.ROOT).as_posix(),
              'immutable registered checkpoint and metadata destinations')
    meta = c.read(endpoint['metadata'], 'independent pilot endpoint metadata')
    c.checked(endpoint['model'], 'opaque model bytes without deserialization')
    c.require(meta['passed'] and meta['model'] == endpoint['model'] and meta['context'] == context
              and meta['train_ids'] == train and meta['validation_ids'] == validation
              and meta['classes'] == classes and meta['representation'] == rep
              and meta['pure_post_inference'], 'same endpoint context, members, class order and side contract')
    audit = meta['audit']
    c.require(audit['classes'] == len(classes) and audit['dimensions'] == dim,
              'same class and feature dimensions')
    rows_checked = 0
    if neural:
        c.require(audit['passed'] and audit['arm'] == arm and audit['seed'] == c.SELECT_SEED
                  and audit['rows'] == len(train) and audit['lr'] == choice['lr']
                  and audit['gamma'] == choice['gamma'] and audit['execution'] == 'graph'
                  and audit['independent_models'] == 1 and audit['steps_per_phase'] == 1200
                  and audit['production_schedule'] and audit['final_step'] is None
                  and audit['adam_state_reset'], 'same production neural program and scalar Graph qualification')
        snapshots = (120, 720, 2400) if arm == 'Post-SUP' else (120, 360, 1200)
        c.require(audit['snapshot_steps'] == list(snapshots)
                  and set(meta['snapshots']) == set(map(str, snapshots)), 'exact three preregistered snapshots')
        c.require(audit['CE_updates'] == (2400 if arm == 'Post-SUP' else 1200)
                  and audit['SSL_updates'] == (0 if arm == 'Post-SUP' else 1200),
                  'actual CE and contrastive update accounting')
        c.require(len(audit['phases']) == 2 and set(audit['exposure']) == {'1', '2'},
                  'two full actual pilot trajectories')
        for phase in audit['phases']:
            c.require(phase['phase'] in (1, 2) and phase['steps'] == 1200, 'complete fixed phase')
            for key in ('clean_initial_data', 'clean_final_data', 'initial_regularization',
                        'final_regularization', 'max_gradient_norm', 'seconds'):
                _finite(phase[key], 'finite recorded phase audit')
            for value in phase['parameter_change'].values():
                _finite(value, 'finite layer update diagnostic')
                c.require(value >= 0., 'nonnegative recorded parameter distance')
        for key, exposure in audit['exposure'].items():
            c.require(exposure == dict(epochs=1200//(len(train)//30), visits=len(train),
                                      each_visit_exposures=1200*30//len(train), rows_per_step=30),
                      'complete equal-exposure epochs and batch size')
        for step in snapshots:
            state = meta['snapshots'][str(step)]
            s = state['audit']
            phase = 1 if arm == 'Post-SUP' and step <= 1200 else 2
            local = step if arm != 'Post-SUP' or phase == 1 else step-1200
            expected_ce = step
            expected_ssl = 0 if arm == 'Post-SUP' else 1200
            expected_total = step if arm == 'Post-SUP' else step+1200
            c.require(s['passed'] and s['step'] == step and s['phase'] == phase
                      and s['local_step'] == local and s['CE_updates'] == expected_ce
                      and s['SSL_updates'] == expected_ssl and s['total_updates'] == expected_total
                      and s['inference_names'] == ['post_w1','post_b1','post_w2','post_b2',
                                                    'head_x','head_z','head_b'],
                      'snapshot inference coordinate and exact optimizer history')
            _finite(s['clean_training_CE'], 'finite snapshot training CE')
            rows_checked += _validation(state['rows'], state['metrics'], book, scope, validation)
        if arm == 'Post-SUP':
            c.require(meta['pretraining_asset'] is None, 'pure supervision has no teacher asset')
        else:
            teacher = meta['pretraining_asset']
            c.require(teacher['path'] == (home/'pretraining'/(uid+'.pt')).relative_to(c.ROOT).as_posix(),
                      'separately sealed pretraining asset')
            c.checked(teacher, 'opaque auxiliary training bytes')
    else:
        c.require(audit['accepted'] and audit['row_count'] == len(train)
                  and audit['lambda_x'] == context['lambda_x'] and audit['bias_regularized'] is False
                  and audit['penalty_convention'] == 'lambda*sum(weight^2)'
                  and audit['input_coordinates'] == 'caller-standardized-once'
                  and not audit['internally_refitted_scaler'], 'same exact LR objective and external scale')
        for key in ('objective', 'data_CE', 'regularization', 'max_gradient',
                    'objective_replay_error', 'gradient_replay_error', 'initial_objective', 'seconds'):
            _finite(audit[key], 'finite original-coordinate LR audit')
        c.require(audit['max_gradient'] <= 1e-5 and audit['objective_replay_error'] < 1e-10
                  and audit['gradient_replay_error'] < 1e-10
                  and audit['objective'] <= audit['initial_objective']+1e-10
                  and audit['iterations'] <= 1024 and audit['function_evaluations'] <= 4096,
                  'unchanged original-coordinate LR numerical gates and solver cap')
        c.require(len(audit['class_mass']) == len(classes)
                  and max(abs(v-1/len(classes)) for v in audit['class_mass']) < 1e-12,
                  'same LR normalized class quality')
        rows_checked += _validation(meta['validation_rows'], meta['validation_metrics'], book, scope, validation)
    return dict(uid=uid, metadata=endpoint['metadata'], model=endpoint['model'],
                validation_prediction_rows=rows_checked)


def _access(top, book):
    log = c.read(top['access'], 'completed type-checked numerical projection log')
    expected = {}
    for rid in c.PILOT_ROLES:
        scope = book['scopes'][rid]
        train = {sid for sid in scope['train'] if book['by_id'][sid]['repetition'] != 2}
        validation = set(scope['train'])-train
        for rep in ('STAT178', 'W6-log'):
            expected[rid, rep, 'Post-PT', 'train', 'post'] = train
            expected[rid, rep, 'Post-PT', 'validation', 'post'] = validation
        expected[rid, 'STAT178', 'ProxyTracer-P', 'train', 'post'] = train
        expected[rid, 'STAT178', 'ProxyTracer-P', 'train', 'pre'] = train
        expected[rid, 'STAT178', 'ProxyTracer-P', 'validation', 'post'] = validation
    observed, counts = defaultdict(set), Counter()
    for row in log['events']:
        if row['operation'] != 'B1_numeric_projection':
            c.require(row['operation'] == 'B1_metadata_inventory', 'known pilot projection operation only')
            continue
        key = row['scope_id'], row['representation'], row['arm'], row['purpose'], row['side']
        sid = row['session_id']
        c.require(key in expected and sid in expected[key] and sid not in observed[key]
                  and row['inner_repeat'] == 2 and row['outer_test_pre_reads'] == 0
                  and row['inner_validation_pre_reads'] == 0, 'exact permitted one-time side projection')
        source = book['event_refs'][sid][row['side']]
        c.require(row['path'] == source['path'] and row['sha256'] == source['sha256']
                  and row['numeric_rows'] == source['rows'], 'same authenticated source projection')
        observed[key].add(sid)
        counts[row['side']+'_'+row['purpose']] += 1
    c.require(dict(observed) == expected and dict(counts) == top['access_check']['reads']
              and top['access_check']['passed'] and top['access_check']['outer_test_numeric_reads'] == 0
              and top['access_check']['validation_pre_reads'] == 0,
              'independent exact capability journal replay')
    return dict(passed=True, unique_capabilities=len(expected), reads=dict(counts),
                outer_test_numeric_reads=0, validation_pre_reads=0,
                basis='frozen scoped reader and typed projection log, not OS-level access tracing')


def _supplement(top, reference):
    if reference is None:
        path = c.OUT/'engineering/additional-replay-a01/complete.json'
        if not path.is_file():
            return dict(passed=False, pending='complete forty-case production replay'), None
        reference = c.desc(path)
    value = c.read(reference, 'independent full-shape production replay supplement')
    c.require(value['passed'] and value['synthetic_only'] and value['execution'] == 'graph'
              and value['steps_per_phase'] == 1200 and value['base_P1'] == top['P1']
              and value['source'] == top['source'] and value['runtime'] == top['runtime']
              and value['real_numeric_reads'] == value['real_models_refitted'] == 0
              and value['numerical_tolerances'] == c.TOLERANCES,
              'same model, original production source and numerical policy')
    for member in value['own_source'].values():
        c.checked(member, 'synthetic supplement live and archived source')
    expected = {(n, 178, k, arm) for n in (60, 90, 240, 360) for k in (5, 30) for arm in c.ARMS}
    expected |= {(n, 6, k, 'Post-SUP') for n in (60, 90, 240, 360) for k in (5, 30)}
    profile = value['profile']
    actual = {(r['rows'], r['dimensions'], r['classes'], r['arm']) for r in profile}
    c.require(len(profile) == len(actual) == value['total_qualified_cases'] == 40 and actual == expected
              and value['original_reused_cases'] == 11 and value['new_cases'] == 29,
              'all and only forty production shape and arm cases')
    for row in profile:
        c.require(row['passed'] and row['parameters_max_abs'] <= 5e-5, 'fixed full-trajectory replay tolerance')
        _finite(row['logits_max_abs'], 'finite recorded full-trajectory logit replay')
    finals = value['final_stop_checks']
    c.require(len(finals) == 4 and all(r['passed'] for r in finals)
              and {(r['arm'], r['stop_at']) for r in finals} ==
              {('Post-SUP', 120), ('Post-SUP', 720), ('ProxyTracer-P', 120), ('ProxyTracer-P', 360)},
              'both selected supervised and pretrained short trajectories replay')
    return dict(passed=True, production_cases=40, additional_cases=29, final_stop_cases=4,
                activity_seconds=value['activity_seconds']), reference


def verify(home=None, supplement=None):
    """Return an append-only-ready independent receipt; caller chooses its path."""
    started = perf_counter()
    home = c.HOME if home is None else Path(home).absolute()
    c.require(home == c.HOME and (home/'complete.json').is_file(), 'completed fixed statistical pilot')
    top = c.read(home/'complete.json')
    c.require(top['passed'] and top['experiment'] == 'ProxyTracer-B1-A' and top['stage'] == 'P2-complete'
              and top['neural_candidates'] == top['linear_candidates'] == 40
              and top['outer_test_scoring'] == top['outer_test_pre_reads'] == top['validation_pre_reads'] == 0
              and top['full_budget_confirmed'] is False, 'exact completed engineering-only pilot')
    p0 = c.read(top['P0'])
    c.checked(p0['proof']['plan'], 'frozen user-authorized plan')
    c.require(p0['passed'] and p0['experiment'] == top['experiment'] and p0['stage'] == 'P0-complete'
              and p0['pilot_roles'] == list(c.PILOT_ROLES) and p0['pilot_inner_repeat'] == 2
              and p0['recipes'] == list(c.RECIPES) and p0['arms'] == list(c.ARMS)
              and p0['LR_lambdas'] == list(c.LR_LAMBDAS) and p0['selection_seed'] == c.SELECT_SEED
              and p0['logical_batch'] == 30 and p0['pilot_limit'] == 3600 and p0['closeout_reserve'] == 300
              and not p0['test_pre_allowed'] and not p0['validation_pre_allowed']
              and not p0['outer_test_scoring_allowed'], 'same exact P0 contract')
    book = c.read(p0['inventory'])
    c.require(book['passed'] and len(book['scopes']) == 40 and len(book['by_id']) == 480,
              'same physical roster and closed-set role universe')
    p1 = c.read(top['P1'])
    c.require(p1['passed'] and p1['source'] == top['source'] and p1['schema'] == top['feature_schema']
              and p1['runtime'] == top['runtime'] and p1['outer_test_reads'] == 0
              and all(v['passed'] for v in p1['synthetic'].values()), 'same accepted independent engineering')
    numerical = p1['numerical']
    c.require(numerical['passed'] and numerical['synthetic_only'] and numerical['execution'] == 'graph'
              and numerical['selected_concurrency'] == 1 and numerical['steps_per_phase'] == 1200
              and numerical['numerical_tolerances'] == c.TOLERANCES
              and all(r['passed'] and r['parameters_max_abs'] <= 5e-5 for r in numerical['profile']),
              'unchanged full production trajectory replay policy')
    for row in c.read(top['source']):
        c.checked(row['live'], 'unaltered live numerical implementation')
        c.checked(row['archived'], 'immutable original numerical source snapshot')
        c.require(row['live']['sha256'] == row['archived']['sha256'], 'identical source bytes')
    schema = c.read(top['feature_schema'])
    fields = schema['fields']
    c.require(len(fields) == len({r['name'] for r in fields}) == 178
              and [r['index'] for r in fields] == list(range(178)), 'complete named statistical coordinate')
    neural = top['neural_endpoints']
    linear = top['linear_endpoints']
    expected_nn = {(rid, rep, arm, recipe) for rid in c.PILOT_ROLES for rep in ('STAT178', 'W6-log')
                   for arm in (c.ARMS if rep == 'STAT178' else ('Post-SUP',)) for recipe in ('C0', 'C5')}
    expected_lr = {(rid, rep, 'Post-LR', f'L{i}') for rid in c.PILOT_ROLES
                   for rep in ('STAT178', 'W6-log') for i in range(5)}
    fields_nn = lambda r: (r['role_id'], r['representation'], r['arm'], r['recipe_id'])
    c.require(len(neural) == len(expected_nn) == 40 and {fields_nn(r) for r in neural} == expected_nn
              and len(linear) == len(expected_lr) == 40 and {fields_nn(r) for r in linear} == expected_lr,
              'all and only forty neural plus forty LR fixed candidates')
    endpoints = [_endpoint(home, row, book, neural=True) for row in neural]
    endpoints += [_endpoint(home, row, book, neural=False) for row in linear]
    access = _access(top, book)
    qualified, supplement_ref = _supplement(top, supplement)
    progress = c.read(home/'progress.json')
    c.require(progress['stage'] == 'P2-complete'
              and 0 <= top['activity_seconds'] <= progress['activity_seconds'] < 3600,
              'completed cumulative pilot activity remains inside original cap')
    return dict(passed=qualified['passed'], experiment='ProxyTracer-B1-A', stage='independent-pilot-verification',
                pilot=c.desc(home/'complete.json'), P0=top['P0'], P1=top['P1'],
                inventory=p0['inventory'], source=top['source'], schema=top['feature_schema'], access=top['access'],
                checked_endpoints=len(endpoints), reusable_neural_candidates=40, reusable_LR_candidates=40,
                replayed_inner_prediction_rows=sum(r['validation_prediction_rows'] for r in endpoints),
                full_shape_qualification=qualified, supplemental_replay=supplement_ref,
                permissions=access, tensor_deserializations=0, event_table_reads=0, outer_test_reads=0,
                new_model_fits=0, new_inference=0, verification_seconds=perf_counter()-started,
                inherited_activity_seconds=progress['activity_seconds'], endpoint_receipts=endpoints)
