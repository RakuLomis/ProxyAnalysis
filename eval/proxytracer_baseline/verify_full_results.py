"""Read-only B1-A completion audit: hashes and metadata, never tensor loads or scoring."""

from collections import Counter, defaultdict
from hashlib import file_digest
import json
import math
from pathlib import Path
from time import perf_counter

from . import common as c


def verify(home=None):
    started = perf_counter()
    home = c.OUT/'full/a01' if home is None else Path(home)
    seen, bound = {}, []

    def checked(reference):
        name, expected = reference['path'], reference['sha256']
        path = c.ROOT/name
        c.require(not Path(name).is_absolute() and '..' not in Path(name).parts, 'relative audited path')
        if name not in seen:
            with path.open('rb') as stream:
                seen[name] = file_digest(stream, 'sha256').hexdigest()
            bound.append(dict(path=name, sha256=seen[name]))
        c.require(seen[name] == expected, 'changed audited file '+name)
        return path

    def read(reference):
        path = checked(reference) if isinstance(reference, dict) else Path(reference)
        if not isinstance(reference, dict):
            with path.open('rb') as stream:
                digest = file_digest(stream, 'sha256').hexdigest()
            checked(dict(path=path.relative_to(c.ROOT).as_posix(), sha256=digest))
        return json.loads(path.read_text(encoding='utf-8'))

    def finite(value):
        return isinstance(value, (int,float)) and not isinstance(value,bool) and math.isfinite(value)

    def prediction_rows(rows, scope, val_ids, inner):
        c.require(len(rows) == len(val_ids) and [r['session_id'] for r in rows] == val_ids,
                  'exact ordered validation rows')
        for row in rows:
            c.require(row['inner_repeat'] == inner and len(row['logits']) == len(row['probabilities']) == len(scope['classes']),
                      'same inner fold and class coordinate')
            c.require(all(finite(x) for x in row['logits']+row['probabilities'])
                      and min(row['probabilities']) >= 0. and abs(sum(row['probabilities'])-1) < 1e-9,
                      'finite recorded validation schema')

    top = read(home/'complete.json')
    c.require(top['passed'] and top['experiment'] == 'ProxyTracer-B1-A' and top['stage'] == 'full-complete'
              and top['neural_inner'] == 3600 and top['linear_inner'] == 1200
              and top['final_neural'] == 600 and top['final_linear'] == 80
              and top['prediction_rows'] == 32640 and top['test_pre_reads'] == top['validation_pre_reads'] == 0,
              'complete B1-A count and scope')
    c.require(not (home/'stop.json').exists(), 'no stop marker in successful run')
    progress = read(home/'progress.json')
    c.require(progress['stage'] == 'complete' and read(progress['complete']) == top,
              'complete monotone final progress marker')
    pilot = read(top['pilot'])
    p0 = read(pilot['P0'])
    book = read(p0['inventory'])
    contract, ready = read(top['contract']), read(top['readiness'])
    c.require(contract['pilot'] == top['pilot'] and contract['readiness'] == top['readiness']
              and contract['plan'] == p0['proof']['plan'] and contract['recipes'] == list(c.RECIPES)
              and contract['LR_lambdas'] == list(c.LR_LAMBDAS)
              and contract['selection_seed'] == c.SELECT_SEED and contract['final_seeds'] == list(c.FINAL_SEEDS)
              and contract['execution'] == 'graph' and contract['concurrency'] == 1
              and contract['test_pre_allowed'] is False, 'same full scientific and numerical contract')
    checked(contract['plan'])
    c.require(contract['inherited_seconds'] == max(pilot['activity_seconds'],ready['activity_seconds'])
              and top['hard_seconds'] == contract['hard_seconds'] == 54000
              and top['forecast_seconds'] == contract['forecast_seconds'] == 43200
              and top['activity_seconds'] < top['hard_seconds']-300
              and progress['activity_seconds'] >= top['activity_seconds'], 'approved cumulative clock and closeout')
    sources = read(top['source'])
    for source in sources:
        c.require(source['live']['sha256'] == source['archived']['sha256'], 'identical source snapshot')
        checked(source['live']); checked(source['archived'])
    old_sources = read(pilot['source'])
    for source in old_sources:
        checked(source['live']); checked(source['archived'])
    scopes, visits = book['scopes'], book['by_id']
    c.require(len(scopes) == 40 and len(visits) == 480, 'same physical visit roster')
    for s in scopes.values():
        c.require(len(s['train']) == len(set(s['train'])) and not set(s['train']) & set(s['test']),
                  'whole-visit outer membership separation')

    inner, selection, model_seal = read(top['inner']), read(top['selection']), read(top['models'])
    c.require(inner['passed'] and inner['pilot'] == top['pilot'] and inner['reused_neural'] == inner['reused_linear'] == 40,
              'compatible eighty pilot endpoints retained')
    rep_arms = {'STAT178': c.ARMS, 'W6-log': ('Post-SUP',)}
    expected_nn = {(rid,i,rep,arm,r['id']) for rid,s in scopes.items() for i in s['inner_repeats']
                   for rep,arms in rep_arms.items() for arm in arms for r in c.RECIPES}
    expected_lr = {(rid,i,rep,f'L{j}') for rid,s in scopes.items() for i in s['inner_repeats']
                   for rep in rep_arms for j in range(5)}
    c.require(len(inner['neural']) == len(expected_nn) == 3600 and len(inner['linear']) == len(expected_lr) == 1200,
              'complete inner physical fit counts')
    actual_nn, actual_lr, validations = set(), set(), 0
    for neural, entries in ((True,inner['neural']), (False,inner['linear'])):
        for e in entries:
            rid, rep, arm, idx = e['role_id'], e['representation'], e['arm'], e['inner_repeat']
            s = scopes[rid]
            train = [sid for sid in s['train'] if visits[sid]['repetition'] != idx]
            val = [sid for sid in s['train'] if visits[sid]['repetition'] == idx]
            c.require(idx in s['inner_repeats'], 'legal inner repetition')
            uid = f'{rid}-inner{idx}-{rep}-{arm}-{e["recipe_id"]}'
            c.require(uid == e['uid'], 'inner endpoint identity')
            meta = read(e['metadata']); checked(e['model'])
            context = {k:v for k,v in e.items() if k not in ('uid','model','metadata')}
            a = meta['audit']
            c.require(meta['passed'] and meta['context'] == context and meta['model'] == e['model']
                      and meta['train_ids'] == train and meta['validation_ids'] == val
                      and meta['classes'] == s['classes'] and meta['representation'] == rep
                      and meta['pure_post_inference'] and a['dimensions'] == (178 if rep == 'STAT178' else 6)
                      and a['classes'] == len(s['classes']), 'same inner members and numerical coordinate')
            if neural:
                key = rid,idx,rep,arm,e['recipe_id']
                c.require(key in expected_nn and key not in actual_nn, 'unique neural candidate identity')
                actual_nn.add(key)
                recipe, = [r for r in c.RECIPES if r['id'] == e['recipe_id']]
                points = (120,720,2400) if arm == 'Post-SUP' else (120,360,1200)
                c.require(e['seed'] == c.SELECT_SEED and a['passed'] and a['production_schedule']
                          and a['final_step'] is None and a['execution'] == 'graph' and a['independent_models'] == 1
                          and a['lr'] == recipe['lr'] and a['gamma'] == recipe['gamma'] and a['rows'] == len(train)
                          and a['steps_per_phase'] == 1200 and a['adam_state_reset']
                          and a['CE_updates'] == (2400 if arm == 'Post-SUP' else 1200)
                          and a['SSL_updates'] == (0 if arm == 'Post-SUP' else 1200)
                          and [p['steps'] for p in a['phases']] == [1200,1200]
                          and a['snapshot_steps'] == list(points) and set(meta['snapshots']) == set(map(str,points)),
                          'same registered full inner trajectory')
                for value in a['exposure'].values():
                    c.require(value == dict(epochs=1200//(len(train)//30),visits=len(train),
                              each_visit_exposures=1200*30//len(train),rows_per_step=30), 'inner balanced complete epochs')
                for step in points:
                    snap = meta['snapshots'][str(step)]
                    sa = snap['audit']
                    c.require(sa['passed'] and sa['step'] == step and sa['CE_updates'] == step
                              and sa['SSL_updates'] == (0 if arm == 'Post-SUP' else 1200)
                              and sa['total_updates'] == step+(0 if arm == 'Post-SUP' else 1200), 'actual snapshot budget')
                    prediction_rows(snap['rows'],s,val,idx)
                    validations += len(val)
                if meta['pretraining_asset'] is not None:
                    checked(meta['pretraining_asset'])
            else:
                key = rid,idx,rep,e['recipe_id']
                c.require(key in expected_lr and key not in actual_lr and arm == 'Post-LR', 'unique LR candidate')
                actual_lr.add(key)
                c.require(a['accepted'] and a['lambda_x'] == e['lambda_x'] == c.LR_LAMBDAS[int(e['recipe_id'][1:])]
                          and a['row_count'] == len(train) and a['max_gradient'] <= 1e-5
                          and a['objective_replay_error'] < 1e-10 and a['gradient_replay_error'] < 1e-10
                          and a['penalty_convention'] == 'lambda*sum(weight^2)' and not a['bias_regularized']
                          and not a['internally_refitted_scaler'], 'same accepted LR original-coordinate target')
                prediction_rows(meta['validation_rows'],s,val,idx)
                validations += len(val)
    c.require(actual_nn == expected_nn and actual_lr == expected_lr, 'full exact inner products')

    c.require(selection['passed'] and selection['inner'] == top['inner']
              and selection['test_post_reads'] == selection['test_label_reads'] == 0
              and len(selection['neural']) == 200 and len(selection['linear']) == 80
              and len(selection['library']) == 4000, 'complete legal selection before test')
    library = defaultdict(list)
    for row in selection['library']:
        c.require(finite(row['macro_F1']) and finite(row['CE']), 'finite already scored choice')
        library[row['role_id'],row['representation'],row['arm']].append(row)
    choice_map = {}
    for row in selection['neural']+selection['linear']:
        key = row['role_id'],row['representation'],row['arm']
        c.require(key not in choice_map and key in library, 'unique selected method')
        values = library[key]
        expected_choices = {(r['id'],step) for r in c.RECIPES for step in
                            ((120,720,2400) if key[2] == 'Post-SUP' else (120,360,1200))} if key[2] != 'Post-LR' else {
                            (f'L{j}',0) for j in range(5)}
        c.require(len(values) == len(expected_choices) and {(v['recipe_id'],v['step']) for v in values} == expected_choices,
                  'same eighteen or five predeclared selection opportunities')
        best = min(values,key=lambda r:(-r['macro_F1'],r['CE'],-r['gamma'],r['updates'],r['lr'],r['recipe_id']))
        c.require(best == row, 'classification-first selection from frozen library, no metric rescoring')
        choice_map[key] = row

    expected_models = {(rid,rep,arm,seed) for rid in scopes for rep,arms in rep_arms.items()
                       for arm in arms for seed in c.FINAL_SEEDS}
    expected_models |= {(rid,rep,'Post-LR',None) for rid in scopes for rep in rep_arms}
    c.require(model_seal['passed'] and model_seal['stage'] == 'B1-A-all-models-complete'
              and model_seal['selection'] == top['selection'] and model_seal['contract'] == top['contract']
              and model_seal['source'] == top['source'] and model_seal['all_test_post_reads'] == model_seal['all_test_label_reads'] == 0
              and len(model_seal['endpoints']) == 680, 'all model barrier dependencies')
    actual_models = set()
    for e in model_seal['endpoints']:
        key = e['role_id'],e['representation'],e['arm'],e['seed']
        c.require(key in expected_models and key not in actual_models, 'unique exact final endpoint')
        actual_models.add(key)
        rid,rep,arm,seed = key
        s, choice = scopes[rid],choice_map[key[:3]]
        meta = read(e['metadata']); checked(e['model'])
        c.require(meta['passed'] and meta['model'] == e['model'] and meta['train_ids'] == s['train']
                  and meta['classes'] == s['classes'] and meta['representation'] == rep
                  and meta['selection_choice'] == choice and meta['pure_post_inference']
                  and all(meta['context'][k] == e[k] for k in ('role_id','representation','arm','seed','recipe_id','step','updates')),
                  'same final class, training members and selected policy')
        a = meta['audit']
        c.require(a['classes'] == len(s['classes']) and a['dimensions'] == (178 if rep == 'STAT178' else 6),
                  'same final feature and label coordinates')
        if arm == 'Post-LR':
            c.require(seed is None and a['accepted'] and e['step'] == e['updates'] == 0
                      and a['row_count'] == len(s['train']) and a['lambda_x'] == choice['lambda_x'] == e['lambda_x']
                      and a['max_gradient'] <= 1e-5 and a['objective_replay_error'] < 1e-10
                      and a['gradient_replay_error'] < 1e-10 and not a['bias_regularized'], 'final LR accuracy and target')
        else:
            step = choice['step']
            lengths = {1:step} if arm == 'Post-SUP' and step < 1200 else {1:1200,2:1200 if arm == 'Post-SUP' else step}
            c.require(a['passed'] and a['production_schedule'] and a['final_step'] == e['step'] == step
                      and a['seed'] == seed and a['arm'] == arm and a['lr'] == choice['lr'] and a['gamma'] == choice['gamma']
                      and a['execution'] == 'graph' and a['independent_models'] == 1 and a['steps_per_phase'] == 1200
                      and {r['phase']:r['steps'] for r in a['phases']} == lengths
                      and a['CE_updates'] == step and a['SSL_updates'] == (0 if arm == 'Post-SUP' else 1200)
                      and a['adam_state_reset'] == (2 in lengths)
                      and e['updates'] == choice['updates'] == sum(lengths.values()), 'actual selected final neural history')
            for phase,length in lengths.items():
                c.require(a['exposure'][str(phase)] == dict(epochs=length//(len(s['train'])//30),visits=len(s['train']),
                          each_visit_exposures=length*30//len(s['train']),rows_per_step=30), 'final complete-epoch exposure')
        if meta.get('pretraining_asset') is not None:
            checked(meta['pretraining_asset'])
    c.require(actual_models == expected_models, 'complete final Cartesian product')

    evaluation = read(top['evaluation']['complete'])
    prediction_seal = read(top['evaluation']['predictions'])
    summary = read(top['evaluation']['summary'])
    checked(top['evaluation']['report'])
    c.require(evaluation['passed'] and evaluation['models'] == top['models']
              and evaluation['predictions'] == top['evaluation']['predictions']
              and evaluation['summary'] == top['evaluation']['summary'] and evaluation['test_pre_reads'] == 0
              and prediction_seal['passed'] and prediction_seal['models'] == top['models']
              and prediction_seal['rows'] == 32640 and prediction_seal['labels_read'] is False
              and prediction_seal['test_pre_reads'] == 0 and summary['passed'], 'nested completed prediction and score seals')
    predictions = read(prediction_seal['predictions'])
    expected_predictions = {(*key,sid) for key in expected_models for sid in scopes[key[0]]['test']}
    actual_predictions = set()
    for row in predictions:
        c.require(set(row) == {'scope','session_id','representation','arm','seed','logits','probabilities'},
                  'label-free recorded prediction schema')
        key = row['scope'],row['representation'],row['arm'],row['seed'],row['session_id']
        c.require(key in expected_predictions and key not in actual_predictions, 'unique test prediction membership')
        actual_predictions.add(key)
        k = len(scopes[row['scope']]['classes'])
        p, z = row['probabilities'], row['logits']
        c.require(len(p) == len(z) == k and all(finite(v) for v in p+z)
                  and min(p) >= 0 and abs(sum(p)-1) < 1e-9, 'finite predicted score/probability coordinate')
    c.require(len(predictions) == len(expected_predictions) == 32640 and actual_predictions == expected_predictions,
              'complete exact label-free test prediction product')
    del predictions

    events = read(top['access'])['events']
    c.require([e['sequence'] for e in events] == list(range(1,len(events)+1)), 'continuous typed access journal')
    markers, post, labels = {}, set(), set()
    counts, read_sets = Counter(), defaultdict(set)
    for e in events:
        op = e['operation']
        if op == 'B1_numeric_projection':
            s = scopes[e['scope_id']]
            train = {sid for sid in s['train'] if e['inner_repeat'] is None or visits[sid]['repetition'] != e['inner_repeat']}
            val = set(s['train'])-train
            sid = e['session_id']
            c.require(e['sequence'] < 86401 and sid not in s['test'] and
                      e['outer_test_pre_reads'] == e['inner_validation_pre_reads'] == 0, 'no outer-test access during fits')
            permitted = train if e['purpose'] == 'train' else val
            c.require(sid in permitted and e['purpose'] in ('train','validation'), 'exact legal fitted/held-out visit')
            if e['side'] == 'pre':
                c.require(e['arm'] == 'ProxyTracer-P' and e['representation'] == 'STAT178' and e['purpose'] == 'train',
                          'training pre capability only')
            else:
                c.require(e['side'] == 'post' and e['arm'] in ('ProxyTracer-P','Post-PT'), 'typed post projection')
            source = book['event_refs'][sid][e['side']]
            c.require(e['path'] == source['path'] and e['sha256'] == source['sha256'] and e['numeric_rows'] == source['rows'],
                      'same source identity without reading event rows')
            read_sets[e['scope_id'],e['inner_repeat'],e['representation'],e['arm'],e['purpose'],e['side']].add(sid)
            counts[e['side']+'_'+e['purpose']] += 1
        elif op == 'B1_all_model_barrier_verified':
            c.require(not markers and e['barrier'] == top['models'] and e['endpoints'] == 680, 'first global model marker')
            markers['models'] = e['sequence']
        elif op == 'B1_outer_post':
            c.require('models' in markers and 'predictions' not in markers and e['barrier'] == top['models']
                      and e['side'] == 'post' and e['test_pre_reads'] == 0
                      and e['rows'] == len(scopes[e['role_id']]['test']), 'post only after all models and before score')
            key = e['role_id'],e['representation']
            c.require(key not in post, 'one outer partition per representation')
            post.add(key)
        elif op == 'B1_all_prediction_barrier_verified':
            c.require('models' in markers and 'predictions' not in markers and len(post) == 80
                      and e['barrier'] == top['evaluation']['predictions'] and e['rows'] == 32640,
                      'complete prediction marker after all post partitions')
            markers['predictions'] = e['sequence']
        elif op == 'B1_outer_label':
            c.require('predictions' in markers and e['barrier'] == top['evaluation']['predictions']
                      and e['role_id'] not in labels and e['test_pre_reads'] == 0
                      and e['rows'] == len(scopes[e['role_id']]['test']), 'score truth released only after predictions')
            labels.add(e['role_id'])
        else:
            c.require(False,'unexpected operation '+op)
    expected_read_sets = {}
    for rid,s in scopes.items():
        for inner in (None,*s['inner_repeats']):
            train = {sid for sid in s['train'] if inner is None or visits[sid]['repetition'] != inner}
            val = set(s['train'])-train
            for rep in rep_arms:
                expected_read_sets[rid,inner,rep,'Post-PT','train','post'] = train
                if inner is not None:
                    expected_read_sets[rid,inner,rep,'Post-PT','validation','post'] = val
            expected_read_sets[rid,inner,'STAT178','ProxyTracer-P','train','post'] = train
            expected_read_sets[rid,inner,'STAT178','ProxyTracer-P','train','pre'] = train
            if inner is not None:
                expected_read_sets[rid,inner,'STAT178','ProxyTracer-P','validation','post'] = val
    c.require(dict(read_sets) == expected_read_sets and dict(counts) == top['training_access']['counts']
              and post == {(rid,rep) for rid in scopes for rep in rep_arms}
              and labels == set(scopes), 'all and only expected numerical capabilities and release partitions')
    return dict(passed=True, audit_type='metadata and opaque-file-hash verification; no retraining or rescoring',
        source_complete=c.desc(home/'complete.json'), source_model_seal=top['models'], source_selection=top['selection'],
        source_predictions=prediction_seal['predictions'], checked_files=len(seen), files=bound,
        source_snapshot_pairs=len(sources), original_pilot_source_pairs=len(old_sources),
        neural_inner=3600,linear_inner=1200,final_neural=600,final_linear=80,
        inner_validation_prediction_rows_schema_checked=validations,selection_from_saved_library_replayed=True,
        test_prediction_rows_schema_checked=32640,event_count=len(events),barriers=markers,
        training_access=dict(counts),test_pre_reads=0,validation_pre_reads=0,
        post_partitions=80,label_partitions=40,
        activity_seconds=top['activity_seconds'],inherited_seconds=contract['inherited_seconds'],
        continuation_seconds=top['activity_seconds']-contract['inherited_seconds'],gpu=top['gpu'],
        hard_seconds=top['hard_seconds'],forecast_seconds=top['forecast_seconds'],
        audit_seconds=perf_counter()-started,model_tensor_loads=0,training_runs=0,inference_runs=0,
        main_metrics_rescored=False,raw_event_rows_read=0,
        limitation='Depends on frozen producer semantics and typed access logs; not OS-level whole-filesystem tracing.')


if __name__ == '__main__':
    result = verify()
    receipt = c.put(c.OUT/'reviews/completion-audit-20261112-a01.json',result)
    print(dict(receipt=receipt,passed=result['passed'],checked_files=result['checked_files'],
               audit_seconds=result['audit_seconds'],barriers=result['barriers']))
