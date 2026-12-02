"""Read-only completed Stage2 receipt, membership and barrier verification.

This module hashes opaque checkpoints. It does not deserialize model tensors,
re-run inference, score predictions, or open raw capture/event arrays.
"""

import argparse
from collections import Counter
from hashlib import file_digest
import json
import math
from pathlib import Path
from time import perf_counter

from . import common as c, full


DEFAULT_HOME = c.OUT/'full/a01'
DEFAULT_OUTPUT = DEFAULT_HOME/'analysis/independent-audit-a01.json'


def verify(home=DEFAULT_HOME):
    """Verify immutable metadata plus opaque bytes without changing any input."""
    started = perf_counter()
    root = c.ROOT
    home = Path(home).absolute()
    c.require(home.is_relative_to(c.OUT), 'completed Stage2 output namespace')
    verified = {}

    def require(ok, why):
        c.require(ok, 'independent results audit: '+why)

    def read(path):
        return json.loads(Path(path).read_text(encoding='utf-8'))

    def checked(desc):
        relative = Path(desc['path'])
        require(not relative.is_absolute() and '..' not in relative.parts,
                'relative authenticated reference')
        path = root/relative
        if desc['path'] not in verified:
            with path.open('rb') as stream:
                digest = file_digest(stream, 'sha256').hexdigest()
            require(digest == desc['sha256'], 'same bytes '+desc['path'])
            verified[desc['path']] = digest
        else:
            require(verified[desc['path']] == desc['sha256'], 'single hash per source identity')
        return path

    def metadata(desc):
        return read(checked(desc))

    progress = read(home/'progress.json')
    require(checked(progress['complete']) == home/'complete.json', 'bound final completion')
    complete = metadata(progress['complete'])
    require(progress['stage'] == 'complete' and complete['passed']
            and complete['stage'] == 'full-complete' and not (home/'stop.json').exists(),
            'completed current attempt without stop')
    contract = read(home/'contract.json')
    for key in ('plan', 'approved_full_contract', 'pilot_reuse', 'supplemental_forecast', 'readiness'):
        checked(contract[key])
    for key in ('pilot_reuse', 'model_barrier', 'source', 'selection', 'access'):
        checked(complete[key])
    for value in complete['evaluation'].values():
        if isinstance(value, dict):
            checked(value)
    source = metadata(complete['source'])
    for pair in source:
        checked(pair['live'])
        checked(pair['archived'])
        require(pair['live']['sha256'] == pair['archived']['sha256'], 'same live and frozen source')

    models = metadata(complete['model_barrier'])
    for key in ('selection', 'contract', 'source', 'reused_pilot'):
        checked(models[key])
    require(models['selection'] == complete['selection'] and models['source'] == complete['source']
            and checked(models['contract']) == home/'contract.json', 'same sealed full contract')
    require(models['passed'] and models['all_test_post_reads'] == models['all_test_label_reads'] == 0,
            'model seal precedes test numerical reads')
    pilot = root/'outputs/proxytracer-stage2/run-01/pilot/a01'
    pilot_p0 = read(pilot/'P0-complete.json')
    book = metadata(pilot_p0['inventory'])
    require(len(book['scopes']) == 40 and len(book['by_id']) == 480, 'original roster')
    original = metadata(book['certificates']['stage1_complete'])
    old_models = metadata(original['models'])
    old_contract = metadata(old_models['contract'])
    old_code = []
    for descriptor in old_contract['code']:
        if descriptor['path'].startswith('eval/proxytracer_stage1/'):
            checked(descriptor)
            old_code.append(descriptor)

    inner_path = home/'inner-complete.json'
    inner = read(inner_path)
    selected = metadata(complete['selection'])
    require(checked(selected['inner']) == inner_path, 'selection authenticates complete inner matrix')
    require(len(inner['endpoints']) == complete['inner_candidates'] == 1920
            and len(models['endpoints']) == complete['final_models'] == 480,
            'complete model counts')
    expected_inner = {(rid, rep, arm, recipe['id']) for rid, scope in book['scopes'].items()
                      for rep in scope['inner_repeats'] for arm in c.ARMS for recipe in c.RECIPES}
    require({(r['role_id'], r['inner'], r['arm'], r['recipe']) for r in inner['endpoints']}
            == expected_inner and len(expected_inner) == 1920, 'unique complete inner identities')
    expected_final = {(rid, arm, seed) for rid in book['scopes']
                      for arm in c.ARMS for seed in c.FINAL_SEEDS}
    require({(r['role_id'], r['arm'], r['seed']) for r in models['endpoints']}
            == expected_final and len(expected_final) == 480, 'unique complete final identities')
    for is_inner, endpoints in ((True, inner['endpoints']), (False, models['endpoints'])):
        for row in endpoints:
            checked(row['model'])
            checked(row['metadata'])
            full._verify_endpoint(row, book, inner=is_inner,
                                  pilot_home=(root/row['model']['path']).parent.parent)
    chosen = full._choices(book, inner['endpoints'])
    require(selected['choices'] == chosen, 'independent identical three-fold CE selection')
    require(all(row['recipe'] == chosen[row['role_id']][row['arm']]['id']
                for row in models['endpoints']), 'all final models use selected recipes')

    access = metadata(complete['access'])['events']
    require([event['sequence'] for event in access] == list(range(1, len(access)+1)),
            'ordered contiguous access journal')
    train_counts = Counter()
    for event in access:
        if event['operation'] != 'Stage2_numeric_training_projection':
            continue
        scope = book['scopes'][event['scope_id']]
        sid, inner_repeat = event['session_id'], event['inner_repeat']
        repetition = book['by_id'][sid]['repetition']
        require(sid in scope['train'] and sid not in scope['test'], 'training scope member only')
        if event['purpose'] == 'validation':
            require(inner_repeat == repetition and event['side'] == 'post',
                    'inner validation post only')
        else:
            require(event['purpose'] == 'train' and
                    (inner_repeat is None or inner_repeat != repetition), 'legal inner training member')
        if event['side'] == 'pre':
            require(event['arm'] == 'ProxyTracer-P' and event['purpose'] == 'train',
                    'pre restricted to shared paired-training capability')
        require(event['outer_test_pre_reads'] == event['inner_validation_pre_reads'] == 0,
                'no test or validation pre')
        train_counts[event['side']+'_'+event['purpose']] += 1
    require(dict(train_counts) == complete['training_access']['events'], 'same training read counts')
    groups = {operation: [event for event in access if event['operation'] == operation]
              for operation in ('Stage2_all_model_barrier_verified', 'Stage2_outer_post',
                                'Stage2_all_prediction_barrier_verified', 'Stage2_outer_label')}
    model_events, post_events, prediction_events, label_events = groups.values()
    require(len(model_events) == len(prediction_events) == 1
            and len(post_events) == len(label_events) == 40, 'all post and label partitions')
    mseq, pseq = model_events[0]['sequence'], prediction_events[0]['sequence']
    require(mseq < min(e['sequence'] for e in post_events)
            <= max(e['sequence'] for e in post_events) < pseq
            < min(e['sequence'] for e in label_events), 'models then predictions then labels')
    for event in model_events+post_events+prediction_events+label_events:
        if 'barrier' in event:
            checked(event['barrier'])
        if 'package' in event:
            checked(event['package'])
        require(event.get('test_pre_reads', 0) == 0, 'no outer pre in evaluation journal')

    prediction_seal = metadata(complete['evaluation']['predictions'])
    require(prediction_seal['models'] == complete['model_barrier'] and prediction_seal['passed']
            and prediction_seal['labels_read'] is False and prediction_seal['test_pre_reads'] == 0,
            'label-free prediction seal binds all models')
    predictions = metadata(prediction_seal['predictions'])
    require(len(predictions) == prediction_seal['rows'] == 23040, 'complete predictions')
    expected_predictions = {(rid, sid, arm, seed) for rid, scope in book['scopes'].items()
                            for sid in scope['test'] for arm in c.ARMS for seed in c.FINAL_SEEDS}
    require({(r['scope'], r['session_id'], r['arm'], r['seed']) for r in predictions}
            == expected_predictions and len(expected_predictions) == 23040,
            'all and only authorized unique prediction rows')
    for row in predictions:
        require(set(row) == {'scope', 'session_id', 'arm', 'seed', 'probabilities'},
                'label-free prediction schema')
        require(len(row['probabilities']) == len(book['scopes'][row['scope']]['classes'])
                and all(math.isfinite(p) and 0 <= p <= 1 for p in row['probabilities'])
                and abs(sum(row['probabilities'])-1) < 1e-12, 'proper finite class probabilities')
    evaluation = metadata(complete['evaluation']['complete'])
    require(evaluation['passed'] and evaluation['models'] == complete['model_barrier']
            and evaluation['predictions'] == complete['evaluation']['predictions']
            and evaluation['test_pre_reads'] == 0, 'same completed evaluation')
    require(complete['outer_test_pre_reads'] == complete['inner_validation_pre_reads'] == 0
            and complete['activity_seconds'] < contract['hard_seconds']-contract['reserve_seconds'],
            'completion inside approved budget')

    return dict(passed=True, mode='read-only metadata and opaque hashes',
        completed_run=progress['complete'], contract=c.desc(home/'contract.json'),
        source=complete['source'], model_seal=complete['model_barrier'],
        selection=complete['selection'], inner_matrix=c.desc(inner_path),
        prediction_seal=complete['evaluation']['predictions'],
        predictions=prediction_seal['predictions'], evaluation=complete['evaluation']['complete'],
        summary=complete['evaluation']['summary'], access=complete['access'],
        source_pairs=len(source), old_stage1_source_files=len(old_code),
        checked_inner_endpoints=1920, checked_final_endpoints=480, unique_prediction_rows=23040,
        all_recipe_choices_replayed=True, access_events=len(access),
        training_numeric_projection_counts=dict(train_counts), outer_test_pre_reads=0,
        inner_validation_pre_reads=0,
        barrier_sequence=dict(model=mseq, first_post=post_events[0]['sequence'],
            last_post=post_events[-1]['sequence'], predictions=pseq,
            first_label=label_events[0]['sequence'], last_label=label_events[-1]['sequence']),
        unique_hashed_files=len(verified), checked_references=[dict(path=p, sha256=h)
            for p, h in sorted(verified.items())],
        cumulative_activity_seconds=complete['activity_seconds'],
        inherited_activity_seconds=contract['inherited_seconds'],
        new_full_activity_seconds=complete['activity_seconds']-contract['inherited_seconds'],
        hard_limit_seconds=contract['hard_seconds'], forecast_gate_seconds=contract['forecast_seconds'],
        gpu=complete['gpu'], evaluation_seconds=evaluation['total_evaluation_seconds'],
        checkpoint_packaging_caveat=(
            'The common serializer also stores unused training pre_mu/pre_scale in post-control checkpoints. '
            'Frozen run._job supplies xaux=xpost to Post-SUP/Post-PT; frozen inference consumes only '
            'post mu/scale and inference state. No numerical pre dependency in post-control predictions '
            'was found. This is a computational-path audit, not a claim that checkpoint bytes '
            'contain no training-pre-derived fields.'),
        tensor_deserializations=0, new_inference=0, rescoring=0, raw_event_reads=0,
        audit_seconds=perf_counter()-started,
        audit_source=c.desc(Path(__file__).resolve()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--home', type=Path, default=DEFAULT_HOME)
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = verify(args.home)
    descriptor = c.put(args.output.absolute(), result)
    print(json.dumps(dict(passed=result['passed'], receipt=descriptor,
                          checked_files=result['unique_hashed_files'], seconds=result['audit_seconds'])))


if __name__ == '__main__':
    main()
