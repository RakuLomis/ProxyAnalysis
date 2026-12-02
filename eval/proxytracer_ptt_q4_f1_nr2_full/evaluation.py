"""Frozen full-NR2 validation-post inference and seven-method saved-row scoring.

No outer-test or validation-pre inference API.  Old reference models are never
loaded; their authenticated OOF rows are scored after the global prediction seal.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import gc

import pandas  # noqa: F401 -- native import order retained
import pyarrow  # noqa: F401
import numpy as np
import torch

from eval.proxytracer_ptt_full import common as c, graphs
from eval.proxytracer_ptt_bn1.normalization import validate_fixed_statistics
from eval.proxytracer_ptt_bn1.diagnostic import validate_predictions
from eval.proxytracer_ptt_q1.scoring import _rows_metrics
from eval.proxytracer_ptt_q4_f1_nr2.model import forward_visits
from .runtime import ROOT, OUT, read_ref
from .scheduler import MODEL_SCHEMA, PREDICTION_SCHEMA, MODEL_KEYS


METHOD_ARM = {'JS': 'Full-SUP', 'JP': 'Full-P'}
METHODS = ('ES', 'EP', 'HS', 'HP', 'LR', 'JS', 'JP')
COMPARISONS = (
    ('JP', 'JS'), ('JS', 'HS'), ('JP', 'HP'), ('JP', 'EP'),
    ('JS', 'ES'), ('JP', 'LR'), ('JS', 'LR'),
)


def synthetic_scoring_acceptance():
    """Five-class CPU-only scoring/flip fixture; no real-data/model reads."""
    classes = ['bing.com', 'developer.mozilla.org', 'github.com', 'wikipedia.org', 'youtube.com']
    scope = dict(classes=classes, label='domain')
    byid = {str(i): dict(domain=label, content_id='synthetic-'+str(i), repetition=2)
            for i, label in enumerate(classes)}
    old = []; new = []
    for i in range(5):
        for collection, predicted in ((old, i if i != 1 else 3), (new, i if i != 2 else 0)):
            z = np.zeros(5); z[predicted] = 2.
            p = np.exp(z-z.max()); p /= p.sum()
            collection.append(dict(session_id=str(i), logits=z.tolist(), probabilities=p.tolist()))
    validate_predictions(old, list(byid), classes); validate_predictions(new, list(byid), classes)
    result = _pair(old, new, scope, byid)
    c.require(result['repaired'] == result['new_errors'] == 1 and result['changed'] == 2,
              'synthetic paired repair/new-error counting')
    c.require(result['candidate']['confusion'][2][0] == 1
              and result['reference']['confusion'][1][3] == 1,
              'synthetic five-class confusion orientation')
    c.require(all('precision' in row and 'recall' in row for row in result['candidate']['per_class'])
              and all('candidate_MDN_Wikipedia_margin' in row for row in result['flips']),
              'synthetic expanded per-class and competition diagnostics')
    return dict(passed=True, synthetic_only=True, real_data_reads=0, model_loads=0,
                forward_calls=0, optimizer_updates=0, repaired=1, new_errors=1, changed=2)


def _path(reference, guard):
    guard()
    c.require(isinstance(reference, dict) and set(reference) == {'path', 'sha256'}, 'canonical saved artifact')
    path = ROOT/reference['path']
    c.require(not Path(reference['path']).is_absolute() and '..' not in Path(reference['path']).parts
              and ':' not in reference['path'], 'workspace-relative frozen artifact')
    c.require(c.file_hash(path, guard) == reference['sha256'], 'exact frozen artifact bytes')
    return path


def _key(context):
    method = next((key for key, arm in METHOD_ARM.items() if arm == context.get('arm')), None)
    c.require(method is not None and context.get('inner_repeat') in (2, 3, 4), 'declared source-only method and fold')
    return f'{method}-i{context["inner_repeat"]}'


def authorize_model_seal(reference, guard=lambda: None):
    """Metadata-only global barrier, verified before any validation projection."""
    guard(); seal = read_ref(reference)
    c.require(seal.get('passed') is True and seal.get('schema') == MODEL_SCHEMA
              and set(seal.get('models', {})) == MODEL_KEYS, 'complete six-model barrier before validation')
    from .fit import READOUT, POOLING_POLICY
    for key, endpoint_ref in seal['models'].items():
        guard(); endpoint = read_ref(endpoint_ref); context = endpoint['identity_context']
        c.require(endpoint.get('passed') is True and endpoint.get('production_complete') is True
                  and endpoint.get('physical_B_updates') == 200 and endpoint.get('physical_A_updates') == 0
                  and context.get('phase') == 'B' and context.get('scope_id') == 'S1-DOM-vless-1'
                  and context.get('engineering') is False and context.get('engineering_override') is False
                  and context.get('points') == [100] and context.get('model') == READOUT
                  and context.get('pooling_policy') == POOLING_POLICY and _key(context) == key
                  and endpoint.get('identity_sha256') == c.digest(context)
                  and '100' in endpoint.get('snapshots', {}), 'exact complete NR2 source-only B100 endpoint')
    return seal


def predict_endpoint(complete_ref, reader, model_seal_ref, clock, home):
    """One immutable label-free 30-visit validation-post block, after all fits."""
    from .fit import read_snapshot, build_fixed_fusion_model
    clock.guard(); home = Path(home)
    c.require(home.absolute().is_relative_to(OUT), 'own full NR2 prediction namespace')
    seal = authorize_model_seal(model_seal_ref, clock.guard)
    complete, payload = read_snapshot(complete_ref, purpose='production', guard=clock.guard)
    context = complete['identity_context']; key = _key(context)
    c.require(seal['models'][key] == complete_ref and reader.scope['id'] == context['scope_id']
              and reader.inner_repeat == context['inner_repeat'] and reader.arm == context['arm']
              and [row['session_id'] for row in reader.train] == context['train_ids']
              and reader.scope['classes'] == complete['classes'], 'endpoint matches its own reader and sealed role')
    c.require(torch.cuda.is_available(), 'new inference requires CUDA')
    rows = list(reader.validation); ids = [row['session_id'] for row in rows]
    c.require(len(ids) == len(set(ids)) == 30 and not set(ids) & set(context['train_ids'])
              and not set(ids) & set(reader.scope['test']), 'exact thirty inner validation visits, no outer test')
    statistics = read_ref(complete['statistics'])
    model = build_fixed_fusion_model(_path(complete['model_config'], clock.guard),
        _path(complete['vocabulary'], clock.guard), graphs.build_graphs(), 5, statistics)
    model.load_state_dict(payload['model'], strict=True)
    validate_fixed_statistics(model, statistics)
    model.eval(); model.requires_grad_(False)
    c.require(next(model.parameters()).device.type == 'cuda'
              and all(p.dtype == torch.float32 and torch.isfinite(p).all() for p in model.parameters())
              and all(not module.training for module in model.modules()), 'frozen normal-eval CUDA FP32 model')
    before = {name: value.detach().clone() for name, value in model.state_dict().items()}
    # Restore saved coordinates rather than refitting them while opening validation.
    reader._check_codec(payload['codec'])
    reader._codec = deepcopy(payload['codec']); reader._stat_scale = deepcopy(payload['stat_scale'])
    reader.set_phase('B'); reader.set_validation_seal(model_seal_ref)
    try:
        with torch.inference_mode():
            view, ci, cv = reader.batch_rows(rows, 'post', payload['codec'], split='validation')
            logits, _ = forward_visits(model, view, ci, cv, 30, microbatch=2048, guard=clock.guard)
            logits = logits.double(); probabilities = logits.softmax(-1)
            saved = [dict(session_id=sid, logits=z, probabilities=p) for sid, z, p in
                zip(ids, logits.cpu().tolist(), probabilities.cpu().tolist())]
        validate_predictions(saved, ids, complete['classes'])
    finally:
        c.require(all(torch.equal(value, model.state_dict()[name]) for name, value in before.items())
                  and all(p.grad is None for p in model.parameters()), 'inference preserves all state and has no gradients')
        validate_fixed_statistics(model, statistics)
    block = dict(passed=True, scope_id=context['scope_id'], method=key.split('-i')[0],
        inner_repeat=context['inner_repeat'], classes=complete['classes'], complete=complete_ref,
        snapshot=complete['snapshots']['100'], model_seal=model_seal_ref, rows=saved,
        labels_read=False, pre_numeric_reads=0, outer_test_numeric_reads=0, validation_post_parents=30,
        exact_saved_coordinates=True, model_state_unchanged=True, normal_eval=True)
    reference = c.put(home/'complete.json', block)
    clock.event('NR2_validation_predictions_sealed', method=block['method'], inner_repeat=reader.inner_repeat,
        parents=30, model_seal=model_seal_ref, prediction=reference, read_side='post', test_reads=0, pre_reads=0)
    del model, payload, before
    gc.collect(); torch.cuda.empty_cache()
    return reference


def _metric(rows, scope, byid):
    result = _rows_metrics(rows, scope, byid); result.pop('labels')
    cm = np.asarray(result['confusion'], dtype=np.int64)
    for index, row in enumerate(result['per_class']):
        row.update(precision=float(cm[index, index]/cm[:, index].sum()) if cm[:, index].sum() else 0.,
                   recall=float(cm[index, index]/cm[index].sum()) if cm[index].sum() else 0.,
                   predicted=int(cm[:, index].sum()))
    result['prediction_counts'] = {label: int(cm[:, i].sum()) for i, label in enumerate(scope['classes'])}
    result['prediction_column_coverage'] = int((cm.sum(0) > 0).sum())
    return result


def _pair(reference, candidate, scope, byid):
    before = {row['session_id']: row for row in reference}; flips = []
    a, b = _metric(reference, scope, byid), _metric(candidate, scope, byid)
    for row in candidate:
        sid = row['session_id']; old = before[sid]; meta = byid[sid]
        truth = scope['classes'].index(meta['domain'])
        old_y, new_y = int(np.argmax(old['logits'])), int(np.argmax(row['logits']))
        flip = dict(session_id=sid, content_id=meta['content_id'], repetition=meta['repetition'],
            truth=scope['classes'][truth], reference_prediction=scope['classes'][old_y],
            candidate_prediction=scope['classes'][new_y], repaired=old_y != truth and new_y == truth,
            new_error=old_y == truth and new_y != truth, both_correct=old_y == new_y == truth,
            both_wrong=old_y != truth and new_y != truth, changed=old_y != new_y,
            reference_confidence=float(max(old['probabilities'])), candidate_confidence=float(max(row['probabilities'])),
            reference_target_probability=float(old['probabilities'][truth]), candidate_target_probability=float(row['probabilities'][truth]))
        for first, second, name in (('developer.mozilla.org', 'www.wikipedia.org', 'MDN_Wikipedia'),
                                    ('www.bing.com', 'github.com', 'Bing_GitHub')):
            # Domain strings are metadata, not guessed aliases.  Populate exact
            # class-pair margins below using stable domain-fragment matching.
            left = next((i for i, value in enumerate(scope['classes']) if ('mozilla' if name == 'MDN_Wikipedia' else 'bing') in value), None)
            right = next((i for i, value in enumerate(scope['classes']) if ('wikipedia' if name == 'MDN_Wikipedia' else 'github') in value), None)
            if left is not None and right is not None:
                flip['reference_'+name+'_margin'] = float(old['logits'][left]-old['logits'][right])
                flip['candidate_'+name+'_margin'] = float(row['logits'][left]-row['logits'][right])
        flips.append(flip)
    return dict(reference=a, candidate=b,
        delta={key: b[key]-a[key] for key in ('macro_F1', 'accuracy', 'CE', 'Brier')},
        repaired=sum(row['repaired'] for row in flips), new_errors=sum(row['new_error'] for row in flips),
        changed=sum(row['changed'] for row in flips), both_wrong=sum(row['both_wrong'] for row in flips),
        flips=flips, model_selection=False, significance_claim=False)


def score_saved_predictions(book, predseal, roles, clock, home):
    """Only saved predictions plus labels; no model loading or new inference."""
    clock.guard(); seal = read_ref(predseal)
    c.require(seal.get('passed') is True and seal.get('schema') == PREDICTION_SCHEMA
              and set(seal.get('predictions', {})) == MODEL_KEYS, 'all six immutable prediction blocks before scoring')
    model_ref = seal['model_seal']; models = authorize_model_seal(model_ref, clock.guard)['models']
    scope = next(row for row in book['scopes'] if row['id'] == 'S1-DOM-vless-1')
    byid = {row['session_id']: row for row in book['visits']}; classes = scope['classes']
    frozen = {}; references = {}
    # Authenticate complete rosters and original reference provenance before using any truth label.
    for inner in (2, 3, 4):
        role = roles['roles'][str(inner)]; expected = role['validation_ids']
        c.require(len(expected) == len(set(expected)) == 30 and not set(expected) & set(role['expected_train_ids'])
                  and not set(expected) & set(scope['test']), 'registered disjoint inner holdout')
        frozen[inner] = {}; references[inner] = {}
        for method in ('JS', 'JP'):
            key = f'{method}-i{inner}'; block = read_ref(seal['predictions'][key]); complete = read_ref(models[key])
            c.require(block['passed'] and block['scope_id'] == scope['id'] and block['method'] == method
                      and block['inner_repeat'] == inner and block['classes'] == classes and block['complete'] == models[key]
                      and block['snapshot'] == complete['snapshots']['100'] and block['model_seal'] == model_ref
                      and block['labels_read'] is False and block['pre_numeric_reads'] == block['outer_test_numeric_reads'] == 0,
                      'saved new prediction identity')
            validate_predictions(block['rows'], expected, classes)
            frozen[inner][method] = block['rows']; references[inner][method] = seal['predictions'][key]
        for tag, header_method, variant in (('ES', 'FS', 'ema'), ('EP', 'FP', 'ema'),
                                             ('HS', 'FS', 'fixed'), ('HP', 'FP', 'fixed')):
            reference = roles['reference_OOF'][f'{header_method}-i{inner}'][variant]
            block = read_ref(reference); complete = read_ref(block['complete']); context = complete['identity_context']
            c.require(block.get('scope_id', block.get('scope')) == scope['id'] and block['inner_repeat'] == inner
                      and block['classes'] == classes and block['snapshot'] == complete['snapshots']['100']
                      and context['scope_id'] == scope['id'] and context['inner_repeat'] == inner
                      and context['arm'] == ('Full-P' if header_method == 'FP' else 'Full-SUP')
                      and context['seed'] == 20261112 and context['recipe']['id'] == 'Conservative-rate'
                      and context['engineering_override'] is False and set(context['train_ids']) == set(role['expected_train_ids']),
                      'unchanged matching header reference and original training members')
            validate_predictions(block['rows'], expected, classes)
            frozen[inner][tag] = block['rows']; references[inner][tag] = reference
        reference = role['linear_reference']; block = read_ref(reference)
        c.require(block['passed'] and block['classes'] == classes and block['pure_post_inference']
                  and set(block['train_ids']) == set(role['expected_train_ids']) and set(block['validation_ids']) == set(expected)
                  and block['context'] == dict(role_id=scope['id'], inner_repeat=inner, representation='STAT178',
                                                arm='Post-LR', lambda_x=.01, recipe_id='L3'), 'exact historical selected LR control')
        validate_predictions(block['validation_rows'], expected, classes)
        frozen[inner]['LR'] = block['validation_rows']; references[inner]['LR'] = reference
    clock.event('NR2_unified_validation_label_scoring_authorized', predictions=predseal,
        model_seal=model_ref, physical_visits=90, actual_outer_test_reads=0)
    grouped = {method: [row for inner in (2, 3, 4) for row in frozen[inner][method]] for method in METHODS}
    for method, rows in grouped.items():
        c.require(len(rows) == len({row['session_id'] for row in rows}) == 90
                  and {row['session_id'] for row in rows} == set(scope['train']), 'exact ninety physical source-only visits')
    per_fold = {str(inner): dict(metrics={method: _metric(rows, scope, byid) for method, rows in methods.items()},
        comparisons={f'{new}-{old}': _pair(methods[old], methods[new], scope, byid) for new, old in COMPARISONS})
        for inner, methods in frozen.items()}
    metrics = {method: _metric(rows, scope, byid) for method, rows in grouped.items()}
    comparisons = {f'{new}-{old}': _pair(grouped[old], grouped[new], scope, byid) for new, old in COMPARISONS}
    reference = c.put(Path(home)/'scores.json', dict(passed=True, experiment='Q4-F1-NR2-full',
        scope_id=scope['id'], classes=classes, metrics=metrics, comparisons=comparisons, per_fold=per_fold,
        prediction_seal=predseal, model_seal=model_ref, reference_predictions=references,
        physical_validation_visits=90, distinct_contents=len({byid[row['session_id']]['content_id'] for row in grouped['JP']}),
        logical_prediction_rows=630, new_prediction_rows=180, actual_outer_test_reads=0, pre_numeric_reads=0,
        source_only=True, new_model_selection=False, business_gate=False, significance_claim=False,
        LR_historical_selection_budget=True,
        interpretation='fixed three-inner-fold source-only B100 evaluation; not outer-test evidence',
        activity_seconds=clock.activity()))
    clock.event('NR2_unified_validation_scores_complete', score=reference, physical_visits=90,
        logical_prediction_rows=630, new_models=6, actual_outer_test_reads=0)
    return reference
