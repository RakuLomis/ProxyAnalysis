"""Q1's two fully trained post-only modules, with immutable handoffs.

Importing this module launches nothing.  Real numerical work requires the Q1
resource contract, frozen P0 sources and an accepted engineering receipt.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime
import gc
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src'))

from eval.proxytracer_ptt_full import common as c

ARM = 'Full-SUP'
INNER_SEED = 20261112
FINAL_SEED = 20261113
SCOPES = {'DOM': 'S1-DOM-vless-1', 'URL': 'S1-URL-vless-1'}
POINTS = (40, 100, 200)


def checked(reference, guard=lambda: None):
    from eval.proxytracer_ptt_full.pipeline import _checked
    return _checked(reference, guard)


def read_ref(reference, guard=lambda: None):
    return c.read(checked(reference, guard), reference['sha256'])


def check_sources(p0, clock):
    """A separate Q1 lock complements fit.py's unchanged Full-source lock."""
    files = p0['files']
    source_ref = files.get('sources', files.get('source'))
    c.require(source_ref is not None, 'P0 contains an independently sealed Q1 source roster')
    source = read_ref(source_ref, clock.guard)
    roster = source.get('files')
    if isinstance(roster, dict):
        roster = list(roster.values())
    c.require(isinstance(roster, list) and roster, 'nonempty frozen source roster')
    seen = set()
    for entry in roster:
        ref = entry.get('live', entry) if isinstance(entry, dict) else entry
        c.require(isinstance(ref, dict) and set(ref) == {'path', 'sha256'}, 'canonical frozen source descriptor')
        checked(ref, clock.guard)
        seen.add(ref['path'])
    required = [Path(__file__), Path(__file__).with_name('runtime.py'), Path(__file__).with_name('reader.py'),
                Path(__file__).with_name('scoring.py')]
    c.require(all(p.relative_to(c.ROOT).as_posix() in seen for p in required),
              'Q1 runner, reader, runtime and scoring are frozen before training')
    return source_ref


class Journal:
    """Known immutable checkpoints; never discover and certify a fit by scan."""
    def __init__(self, home, contract_ref, clock):
        self.home, self.contract_ref, self.clock = Path(home), contract_ref, clock
        pointer = self.home / 'current.json'
        self.state = {'fits': {}, 'oof': {}, 'selections': {}, 'pipelines': {}, 'modules': {}}
        self.sequence, self.previous = 0, None
        if c.fs(pointer).exists():
            index = c.read(pointer)
            ref = index['checkpoint']
            value = read_ref(ref, clock.guard)
            c.require(value['contract'] == contract_ref and value['sequence'] > 0,
                      'same immutable Q1 execution contract')
            head = value
            while True:
                c.require(value['contract'] == contract_ref, 'same contract throughout checkpoint chain')
                if value['previous'] is None:
                    c.require(value['sequence'] == 1, 'checkpoint chain begins at one')
                    break
                prior = read_ref(value['previous'], clock.guard)
                c.require(prior['sequence'] + 1 == value['sequence'], 'consecutive checkpoint inheritance')
                value = prior
            self.sequence, self.previous, self.state = head['sequence'], ref, head['state']

    def seal(self):
        self.clock.guard()
        self.sequence += 1
        value = dict(schema='PTT-Q1-scheduler-checkpoint-v1', sequence=self.sequence,
                     previous=self.previous, contract=self.contract_ref, state=deepcopy(self.state),
                     activity_seconds=self.clock.activity())
        ref = c.put(self.home / 'checkpoints' / f'{self.sequence:06d}.json', value)
        c.put(self.home / 'current.json', {'checkpoint': ref}, replace=True)
        self.previous = ref
        self.clock.seal_events()
        return ref


def expected_fit(reader, recipe, seed, points, execution, clock):
    """Independent requested identity is sealed BEFORE fit constructs a model."""
    import pandas
    import pyarrow
    import torch
    from eval.proxytracer_ptt_full import contract, graphs, fit
    codec = reader.prepare_raw(False)
    paths = sorted(Path(fit.__file__).parent.glob('*.py'))
    paths += [c.UPSTREAM / name for name in ('models/FieldEmbedding.py', 'models/ProtocolTreeGAttention_le.py',
               'models/SparseProtocolTreeGAttention.py', 'utils/pyg_batch_utils.py')]
    semantic = dict(upstream_revision=c.REVISION, files=[c.desc(p) for p in paths],
                    runtime=dict(torch=torch.__version__, cuda=torch.version.cuda,
                                 pandas=pandas.__version__, pyarrow=pyarrow.__version__))
    raw = {}
    for row in reader.train:
        clock.guard()
        sid = row['session_id']
        path = c.OUT / 'cache' / sid / 'post' / 'complete.json'
        complete_ref = c.desc(path)
        value = c.read(path, complete_ref['sha256'])
        c.require(value['passed'] is True and value['side'] == 'post' and value['session_id'] == sid,
                  'qualified current training post source')
        for kind, ref in (('complete', complete_ref), ('summary', value['files']['summary']),
                          ('selected', value['files']['selected'])):
            checked(ref, clock.guard)
            raw[f'{sid}.post.{kind}'] = ref
    definition = {name: {key: val.tolist() if torch.is_tensor(val) else val for key, val in info.items()}
                  for name, info in graphs.build_graphs().items()}
    return dict(scope_id=reader.scope['id'], inner_repeat=reader.inner_repeat, arm=ARM,
        train_ids=[r['session_id'] for r in reader.train], recipe=recipe, seed=seed,
        phase_a_epochs=0, phase_b_epochs=list(points), step_limits={}, engineering_override=False,
        microbatch=2048, execution=execution, schema_sha256=c.digest(contract.definition()),
        source_sha256=c.digest(semantic), raw_cache_refs=raw, codec_sha256=c.digest(codec),
        graph_sha256=c.digest(definition))


def _admit(clock, engineering, steps, *, level, overhead=90.):
    """Admit a complete job with a fixed pressure allowance, never truncate it."""
    timing = engineering.get('timing_by_layer', engineering.get('timing', {}))
    c.require(isinstance(timing, dict), 'engineering timing layer mapping')
    cell = timing.get(level, {})
    if level == 'module':
        values = [timing.get(layer, {}).get('max_step_seconds') for layer in ('inner', 'final')]
        c.require(all(isinstance(x, (int, float)) and math.isfinite(x) and x > 0 for x in values),
                  'both role levels timed before module admission')
        cell = dict(max_step_seconds=max(values))
    seconds = cell.get('max_step_seconds')
    if seconds is None:
        seconds = engineering.get('max_step_seconds')
    c.require(isinstance(seconds, (float, int)) and math.isfinite(seconds) and seconds > 0,
              'accepted engineering includes finite per-step cost')
    needed = float(seconds) * int(steps) * 1.25 + overhead
    remaining = clock.hard - clock.reserve - clock.activity()
    # Runtime independently enforces each module's fixed deadline.
    if getattr(clock, 'module', None) == 'DOM':
        remaining = min(remaining, 14400 - clock.reserve - clock.activity())
    if getattr(clock, 'module', None) == 'URL':
        remaining = min(remaining, clock.module_start + 10800 - clock.reserve - clock.activity())
    c.require(needed <= remaining, f'complete-job admission exceeds remaining resource ({needed:.1f}>{remaining:.1f}s)')
    return needed


def fit_job(book, module, inner, recipe, points, seed, execution, journal, p0, clock, engineering):
    import torch
    from .reader import QReader
    from eval.proxytracer_ptt_full.fit import fit_pipeline
    from eval.proxytracer_ptt_full.endpoint import verify_endpoint
    key = f'{module}-' + ('final' if inner is None else f'i{inner}') + '-' + recipe['id']
    reader = QReader(book, SCOPES[module], inner, ARM, clock)
    expected = expected_fit(reader, recipe, seed, points, execution, clock)
    entry = journal.state['fits'].get(key)
    if entry and entry.get('receipt'):
        receipt = read_ref(entry['receipt'], clock.guard)
        request = read_ref(receipt['request'], clock.guard)
        c.require(request['expected'] == expected, 'same independently reconstructed fit identity')
        verify = verify_endpoint(receipt['complete'], expected, purpose='production',
                                 closeout_ref=receipt['closeout'], guard=clock.guard)
        c.require(verify['passed'] and verify['production_eligible'], 'resumed fit remains production qualified')
        return receipt, reader
    batches = 3 if inner is None else 2
    _admit(clock, engineering, max(points) * batches, level='final' if inner is None else 'inner')
    attempt = int(entry.get('attempt', 0)) + 1 if entry else 1
    home = c.OUT / module / 'fits' / key / f'attempt-{attempt:03d}'
    c.require(not c.fs(home).exists(), 'unknown fit attempt is not certified by directory discovery')
    check_sources(p0, clock)
    request_ref = c.put(c.OUT / module / 'requests' / f'{key}-a{attempt:03d}.json',
        dict(expected=expected, locked_before_fit=True, requested_home=home.relative_to(c.ROOT).as_posix(),
             module=module, attempt=attempt, previous_unsealed=entry))
    journal.state['fits'][key] = dict(attempt=attempt, request=request_ref, receipt=None)
    journal.seal()
    result = fit_pipeline(reader, recipe, seed, phase_a_epochs=1, phase_b_epochs=points,
        engineering_override=False, step_limits=None, microbatch=2048, execution=execution, home=home)
    check_sources(p0, clock)
    verify = verify_endpoint(result['complete_ref'], expected, purpose='production',
                             closeout_ref=result['closeout_ref'], guard=clock.guard)
    c.require(verify['passed'] and verify['production_eligible'], 'complete accepted Full-SUP fit')
    receipt = dict(request=request_ref, complete=result['complete_ref'], closeout=result['closeout_ref'],
                   verification=verify, identity_sha256=c.digest(expected), seconds=result['seconds'])
    receipt_ref = c.put(c.OUT / module / 'receipts' / f'{key}-a{attempt:03d}.json', receipt)
    journal.state['fits'][key]['receipt'] = receipt_ref
    journal.seal()
    clock.event('q1_fit_accepted', scope=SCOPES[module], inner_repeat=inner, recipe=recipe['id'],
                seed=seed, complete=result['complete_ref'], seconds=result['seconds'])
    torch.cuda.empty_cache()
    return receipt, reader


def prediction_rows(prediction, inner=None):
    ids = prediction['ids']
    def array(value):
        return value.detach().cpu().tolist() if hasattr(value, 'detach') else value
    logits, probabilities = array(prediction['logits']), array(prediction['probabilities'])
    c.require(len(ids) == len(set(ids)) == len(logits) == len(probabilities), 'one finite vector per parent')
    rows = []
    for sid, ell, probability in zip(ids, logits, probabilities):
        c.require(len(ell) == len(probability) and all(math.isfinite(v) for v in ell + probability)
                  and all(v >= 0 for v in probability)
                  and abs(sum(probability)-1.) < 1e-10, 'finite normalized full prediction vectors')
        row = dict(session_id=sid, logits=ell, probabilities=probability)
        if inner is not None:
            row['inner_repeat'] = inner
        rows.append(row)
    return rows


def oof_job(module, recipe, inner, epoch, receipt, reader, journal, clock):
    from eval.proxytracer_ptt_full.evaluation import load_inference
    key = f'{module}-i{inner}-{recipe["id"]}-E{epoch}'
    complete = read_ref(receipt['complete'], clock.guard)
    snapshot = complete['snapshots'][str(epoch)]
    request = read_ref(receipt['request'], clock.guard)
    expected = dict(schema='PTT-Q1-inner-prediction-v1', scope=SCOPES[module], classes=reader.scope['classes'],
                    inner_repeat=inner, recipe_id=recipe['id'], epoch=epoch, complete=receipt['complete'], snapshot=snapshot)
    if key in journal.state['oof']:
        block = read_ref(journal.state['oof'][key], clock.guard)
        c.require({k: v for k, v in block.items() if k != 'rows'} == expected, 'same resumed OOF source')
    else:
        import torch
        loaded = load_inference(receipt['complete'], snapshot, request['expected'], clock.guard,
            expected_classes=reader.scope['classes'], purpose='production', closeout_ref=receipt['closeout'])
        pred = loaded.predict_cached(reader, reader.validation, split='validation', microbatch=2048)
        block = dict(expected, rows=prediction_rows(pred, inner))
        ref = c.put(c.OUT / module / 'oof' / (key + '.json'), block)
        journal.state['oof'][key] = ref
        journal.seal()
        del loaded, pred
        gc.collect()
        torch.cuda.empty_cache()
    c.require(len(block['rows']) == 30 and {r['session_id'] for r in block['rows']} ==
              {r['session_id'] for r in reader.validation}, 'complete exact current inner post roster')
    return block, journal.state['oof'][key]


def select_module(book, module, journal, clock):
    from eval.proxytracer_ptt_full.pipeline import candidate_library, choose_oof
    scope = next(s for s in book['scopes'] if s['id'] == SCOPES[module])
    byid = {r['session_id']: r for r in book['visits']}
    candidates = []
    sources = []
    for candidate in candidate_library(ARM):
        rows = []
        for inner in (2, 3, 4):
            key = f'{module}-i{inner}-{candidate["recipe_id"]}-E{candidate["stage_b_epochs"]}'
            reference = journal.state['oof'][key]
            block = read_ref(reference, clock.guard)
            sources.append(reference)
            rows.extend(block['rows'])
        candidates.append(dict(candidate, rows=rows))
    labels = {sid: scope['classes'].index(byid[sid]['content_id'] if scope['label'] == 'url' else byid[sid]['domain'])
              for sid in scope['train']}
    result = choose_oof(candidates, expected_ids=scope['train'],
        expected_inner_repeat={sid: byid[sid]['repetition'] for sid in scope['train']},
        deployment_by_id={sid: byid[sid]['protocol'] for sid in scope['train']},
        labels_by_id=labels, classes=scope['classes'])
    value = dict(schema='PTT-Q1-selection-v1', module=module, scope=scope['id'], result=result,
                 sources=sources, choices=6, inner_folds=3, test_reads=0, fixed_final_seed=FINAL_SEED)
    if module in journal.state['selections']:
        c.require(read_ref(journal.state['selections'][module], clock.guard) == value, 'same complete OOF selection on resume')
    else:
        journal.state['selections'][module] = c.put(c.OUT / module / 'selection.json', value)
        journal.seal()
    return result['chosen']['candidate'], scope


def _deterministic_ref(path, value, clock):
    """Recover only bytes whose exact expected contents derive from sealed refs."""
    data = (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)+'\n').encode()
    ref = {'path': Path(path).relative_to(c.ROOT).as_posix(), 'sha256': sha256(data).hexdigest()}
    checked(ref, clock.guard)
    return ref


def local_pipeline(home, configuration, identity, complete_ref, prediction_ref, score_ref, clock):
    """Rebuild only predictable metadata, never fresh-certify model tensors."""
    from eval.proxytracer_ptt_full.pipeline import PipelineState
    home = Path(home)
    spec = dict(schema='PTT-pipeline-state-v1', configuration=configuration,
                model_identities={'Full-SUP': identity}, prediction_keys=['Full-SUP'])
    if not c.fs(home / 'contract.json').exists():
        return PipelineState.create(home, configuration, spec['model_identities'], spec['prediction_keys'], guard=clock.guard)
    contract_ref = _deterministic_ref(home / 'contract.json', spec, clock)
    endpoints, barriers = [], {}
    model = dict(kind='model', key='Full-SUP', identity=identity, artifact=complete_ref, contract=contract_ref)
    model_path = home / 'models' / 'Full-SUP.json'
    if c.fs(model_path).exists():
        endpoints.append(_deterministic_ref(model_path, model, clock))
    if c.fs(home / 'models-complete.json').exists():
        c.require(endpoints, 'model seal requires authenticated endpoint record')
        barriers['models'] = _deterministic_ref(home / 'models-complete.json',
            dict(passed=True, kind='models', contract=contract_ref, records=list(endpoints)), clock)
    if c.fs(home / 'predictions' / 'Full-SUP.json').exists():
        c.require(prediction_ref is not None and 'models' in barriers, 'known sealed prediction before record recovery')
        prediction = dict(kind='prediction', key='Full-SUP', model_key='Full-SUP', artifact=prediction_ref,
                          contract=contract_ref, models_seal=barriers['models'])
        endpoints.append(_deterministic_ref(home / 'predictions' / 'Full-SUP.json', prediction, clock))
    if c.fs(home / 'predictions-complete.json').exists():
        c.require(len(endpoints) == 2, 'known prediction record before label barrier')
        barriers['predictions'] = _deterministic_ref(home / 'predictions-complete.json',
            dict(passed=True, kind='predictions', contract=contract_ref, records=[endpoints[1]],
                 models_seal=barriers['models']), clock)
    if c.fs(home / 'score-complete.json').exists():
        c.require(score_ref is not None and 'predictions' in barriers, 'known scored artifact before score seal recovery')
        barriers['score'] = _deterministic_ref(home / 'score-complete.json',
            dict(passed=True, kind='score', contract=contract_ref, artifact=score_ref,
                 models_seal=barriers['models'], predictions_seal=barriers['predictions']), clock)
    return PipelineState.resume(home, contract_ref, configuration, endpoint_refs=endpoints,
                                barrier_refs=barriers, guard=clock.guard)


def final_module(book, module, candidate, scope, execution, journal, p0, clock, engineering):
    import torch
    from eval.proxytracer_ptt_full.pipeline import RECIPES
    from eval.proxytracer_ptt_full.evaluation import load_inference
    from .scoring import score_module
    from .scoring import render_report
    from .train_diagnostics import training_metrics
    recipe = next(r for r in RECIPES if r['id'] == candidate['recipe_id'])
    epoch = candidate['stage_b_epochs']
    receipt, reader = fit_job(book, module, None, recipe, (epoch,), FINAL_SEED, execution,
                              journal, p0, clock, engineering)
    complete = read_ref(receipt['complete'], clock.guard)
    request = read_ref(receipt['request'], clock.guard)
    state_info = journal.state['modules'].get(module, {})
    prediction_ref = state_info.get('prediction')
    score_ref = state_info.get('score')
    configuration = dict(experiment='ProxyTracer-PTT-Q1', module=module, scope_id=scope['id'],
                         scope_ids=[scope['id']], contract=journal.contract_ref, final_seed=FINAL_SEED,
                         expected_model_count=1, expected_prediction_rows=30)
    state = local_pipeline(c.OUT / module / 'pipeline', configuration, complete['identity_sha256'],
                           receipt['complete'], prediction_ref, score_ref, clock)
    if 'Full-SUP' not in state.models:
        state.register_model('Full-SUP', complete['identity_sha256'], receipt['complete'])
    models_seal = state.seal_models()
    # This is a frozen diagnostic of allowed training post, never a selector.
    train_ref = state_info.get('train_metrics')
    if train_ref:
        train_value = read_ref(train_ref, clock.guard)
        c.require(train_value.get('complete') == receipt['complete'] and train_value.get('closeout') == receipt['closeout']
                  and train_value.get('identity_sha256') == complete['identity_sha256'],
                  'same sealed training diagnostic, not a new selector')
        train_metrics = dict(train_value, reference=train_ref)
    else:
        train_metrics = training_metrics(book, scope, receipt['complete'], receipt['closeout'],
            request['expected'], clock, c.OUT / module)
        journal.state['modules'].setdefault(module, {})['train_metrics'] = train_metrics['reference']
        journal.seal()
    if prediction_ref is None:
        byid = {r['session_id']: r for r in book['visits']}
        rows = [byid[sid] for sid in scope['test']]
        loaded = load_inference(receipt['complete'], complete['snapshots'][str(epoch)], request['expected'], clock.guard,
            expected_classes=scope['classes'], purpose='production', closeout_ref=receipt['closeout'])
        prediction = loaded.predict_cached(reader, rows, split='test', pipeline_state=state, microbatch=2048)
        block = dict(schema='PTT-Q1-outer-prediction-v1', scope=scope['id'], classes=scope['classes'],
            model=receipt['complete'], snapshot=complete['snapshots'][str(epoch)], models_seal=models_seal,
            final_seed=FINAL_SEED, labels_read=False, rows=prediction_rows(prediction))
        prediction_ref = c.put(c.OUT / module / 'outer-predictions.json', block)
        journal.state['modules'].setdefault(module, {}).update(prediction=prediction_ref, score=None)
        journal.seal()
        del loaded, prediction
        gc.collect()
        torch.cuda.empty_cache()
    block = read_ref(prediction_ref, clock.guard)
    c.require(block['models_seal'] == models_seal and block['model'] == receipt['complete'] and
              block['scope'] == scope['id'] and block['classes'] == scope['classes'] and
              len(block['rows']) == 30 and {r['session_id'] for r in block['rows']} == set(scope['test']),
              'complete matching final test post prediction block')
    if 'Full-SUP' not in state.predictions:
        state.register_prediction('Full-SUP', 'Full-SUP', prediction_ref)
    predictions_seal = state.seal_predictions()
    if score_ref is None:
        score_result = score_module(book, scope, block['rows'], clock, c.OUT / module, pipeline_state=state)
        score_ref = score_result if set(score_result) == {'path', 'sha256'} else score_result['summary_ref']
        checked(score_ref, clock.guard)
        journal.state['modules'][module]['score'] = score_ref
        journal.seal()
    state.seal_score(score_ref)
    selection_data = read_ref(journal.state['selections'][module], clock.guard)
    score_data = read_ref(score_ref, clock.guard)
    report = render_report(c.OUT / module, score_data, selection=selection_data,
                           train_metrics=train_metrics)
    result = dict(passed=True, module=module, scope=scope['id'], final_model=receipt['complete'],
        selection=journal.state['selections'][module], prediction=prediction_ref, score=score_ref,
        models_seal=models_seal, predictions_seal=predictions_seal, final_seed=FINAL_SEED,
        inner_fits=6, final_fits=1, oof_blocks=18, logical_oof_rows=540, test_rows=30,
        independent_test_visits=30, pre_reads=0, full_40_role_experiment=False,
        train_metrics=train_metrics, report=report,
        activity_seconds=clock.activity())
    path = c.OUT / module / 'complete.json'
    if c.fs(path).exists():
        old = c.read(path)
        c.require({k:v for k,v in old.items() if k!='activity_seconds'} ==
                  {k:v for k,v in result.items() if k!='activity_seconds'}, 'same recovered module completion')
        return c.desc(path)
    ref = c.put(path, result)
    journal.state['modules'][module]['complete'] = ref
    journal.seal()
    return ref


def run_modules(book, engineering, journal, p0, clock, modules=('DOM', 'URL')):
    from eval.proxytracer_ptt_full.pipeline import RECIPES
    for module in modules:
        c.require(module in SCOPES, 'only the two predeclared modules')
        if module in journal.state['modules'] and journal.state['modules'][module].get('complete'):
            read_ref(journal.state['modules'][module]['complete'], clock.guard)
            continue
        clock.set_module(module)
        check_sources(p0, clock)
        remaining_steps = 0
        for inner in (2, 3, 4):
            for recipe in RECIPES:
                key = f'{module}-i{inner}-{recipe["id"]}'
                if not journal.state['fits'].get(key, {}).get('receipt'):
                    remaining_steps += 400
        if remaining_steps:
            # Admission includes the worst final200epoch as well as inner jobs.
            _admit(clock, engineering, remaining_steps+600, level='module', overhead=300.)
        for inner in (2, 3, 4):
            for recipe in RECIPES:
                receipt, reader = fit_job(book, module, inner, recipe, POINTS, INNER_SEED,
                    engineering['chosen_execution'], journal, p0, clock, engineering)
                for epoch in POINTS:
                    oof_job(module, recipe, inner, epoch, receipt, reader, journal, clock)
                del reader
                gc.collect()
        candidate, scope = select_module(book, module, journal, clock)
        ref = final_module(book, module, candidate, scope, engineering['chosen_execution'], journal, p0, clock, engineering)
        print(f'Q1 {module} COMPLETE: {ref["path"]}', flush=True)
    return dict(passed=True, modules={m:journal.state['modules'][m]['complete'] for m in modules},
                independent_outer_visits=30, final_seed_count=1, full_40_role_experiment=False,
                activity_seconds=clock.activity())


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--modules', nargs='+', choices=('DOM', 'URL'), default=['DOM', 'URL'])
    args = parser.parse_args()
    c.require(args.modules in (['DOM'], ['DOM', 'URL']), 'fixed module order, no performance-based URL-only rerun')
    from .runtime import activate
    clock = activate()
    try:
        clock.set_stage('business')
        clock.guard()
        _, runtime = c.numeric_runtime()
        active_path = c.OUT / 'control' / 'active-p0.json'
        if c.fs(active_path).exists():
            active = c.read(active_path)
            p0 = read_ref(active['p0'], clock.guard)
        else:
            p0 = c.read(c.OUT / 'p0' / 'complete.json')
        c.require(p0['passed'], 'accepted Q1 metadata and source preparation')
        contract_ref = p0['files']['contract']
        read_ref(contract_ref, clock.guard)
        book = read_ref(p0['files']['inventory'], clock.guard)
        check_sources(p0, clock)
        engineering = c.read(c.OUT / 'engineering' / 'complete.json')
        c.require(engineering['passed'] and engineering['chosen_execution'] in ('retain','two_pass'),
                  'engineering passed before scientific fitting')
        journal = Journal(c.OUT / 'scheduler', contract_ref, clock)
        result = run_modules(book, engineering, journal, p0, clock, tuple(args.modules))
        result['runtime'] = runtime
        complete_path = c.OUT / 'complete.json'
        if c.fs(complete_path).exists():
            previous = c.read(complete_path)
            c.require({k:v for k,v in previous.items() if k!='activity_seconds'} ==
                      {k:v for k,v in result.items() if k!='activity_seconds'}, 'same completed Q1 on resume')
        else:
            c.put(complete_path, result)
        clock.progress('Q1-completed', modules=list(args.modules), full_40_role_experiment=False)
    except BaseException as error:
        clock.closing = True
        import traceback
        c.put(c.OUT / 'stops' / ('run-' + datetime.now().strftime('%Y%m%dT%H%M%S') + '.json'),
            dict(reason=str(error), error_type=type(error).__name__, traceback=traceback.format_exc(),
                 activity_seconds=clock.activity(), old_results_preserved=True,
                 full_40_role_experiment=False))
        raise
    finally:
        clock.closing = True
        clock.seal_events()


if __name__ == '__main__':
    main()
