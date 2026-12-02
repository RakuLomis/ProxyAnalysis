"""Q4 D1--D5: frozen Q3 training-post diagnostics, never model selection.

The runner supplies authenticated endpoint references and a training-only reader
factory.  This module does not search historical directories, construct a test
capability, open pre, fit a codec, run backward, or update a model.  Every mode
uses a disposable copy; BatchNorm changes in that copy are diagnostic only.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from pathlib import Path
from time import perf_counter
import gc

import pandas  # noqa: F401 -- supported native import order
import pyarrow  # noqa: F401
import numpy as np
import torch
from torch import nn

from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.aggregation import packet_visit_weights
from eval.proxytracer_ptt_full.schedules import stage_b_schedule
from eval.proxytracer_ptt_full.pipeline import _checked
from eval.proxytracer_ptt_q1.scoring import _rows_metrics
from eval.proxytracer_ptt_q3.diagnostic import state_copy, unchanged, output_comparison


CONDITIONS = ('eval', 'encoder_dropout', 'head_dropout', 'all_dropout',
              'bn_batch', 'full_train')
STOCHASTIC_CONDITIONS = frozenset(('encoder_dropout', 'head_dropout', 'all_dropout', 'full_train'))
DIAGNOSTIC_SEEDS = (2026111501, 2026111502, 2026111503)
PAIR_LABELS = ('developer.mozilla.org', 'wikipedia.org')
ATOL = RTOL = 1e-4


def configure_mode(model, condition):
    """Enable ancestor flags too: the encoder contains functional dropout.

    ``encoder_dropout`` enables the whole model before disabling its aggregator;
    changing only nn.Dropout children would miss expert/GAT F.dropout calls.
    BN state is then set independently from both dropout branches.
    """
    c.require(condition in CONDITIONS, 'registered Q4 frozen diagnostic condition')
    c.require(all(not p.requires_grad for p in model.parameters()), 'frozen diagnostic parameters')
    c.require(isinstance(model.aggregator, nn.Module), 'original visit classifier head')
    model.train(condition in ('encoder_dropout', 'all_dropout', 'full_train'))
    model.aggregator.train(condition in ('head_dropout', 'all_dropout', 'full_train'))
    for child in model.modules():
        if isinstance(child, nn.modules.batchnorm._BatchNorm):
            child.train(condition in ('bn_batch', 'full_train'))


def training_last_epoch(rows, seed, epoch):
    """Replay the actual last B epoch, including its original parent order."""
    c.require(type(epoch) is int and epoch > 0, 'positive saved B epoch')
    schedule = stage_b_schedule(rows, seed + 410000, epochs=epoch)
    batches = [entry for entry in schedule if entry['epoch'] == epoch - 1]
    c.require(len(rows) in (60, 90) and len(batches) == len(rows)//30 and
              all(len(entry['indices']) == 30 for entry in batches) and
              Counter(i for b in batches for i in b['indices']) == Counter(range(len(rows))),
              'exact saved sixty/ninety training-parent final B epoch')
    return batches


def sequential_batches(rows, epoch, size=30):
    c.require(type(size) is int and size > 0, 'positive diagnostic layout size')
    return [dict(epoch=epoch-1, batch=j//size, indices=list(range(j, min(j+size, len(rows)))))
            for j in range(0, len(rows), size)]


def _default_packet_encoder(model, view, first, last):
    from eval.proxytracer_ptt_full.full_model import canonical_batch
    from eval.proxytracer_ptt_q3.model import encode_packet_repr
    batch = canonical_batch(model, {n:v[first:last] for n,v in view['field_values'].items()},
                            view['presence'][first:last], ssl_mask=None)
    return encode_packet_repr(model, batch)


def _head_layers(model, h):
    """Run the original head exactly once; no extra dropout/RNG consumption."""
    head = model.aggregator
    c.require(isinstance(head, nn.Sequential) and len(head) == 5 and
              isinstance(head[0], nn.LayerNorm) and isinstance(head[1], nn.Linear) and
              isinstance(head[2], nn.LeakyReLU) and isinstance(head[3], nn.Dropout) and
              isinstance(head[4], nn.Linear), 'unchanged original five-stage non-linear visit head')
    normalized = head[0](h)
    hidden = head[2](head[1](normalized))
    actual = head[3](hidden)
    logits = head[4](actual)
    return logits, dict(pooled=h, normalized=normalized, hidden=hidden, output_input=actual)


def _labels(rows, scope, byid):
    field = 'content_id' if scope['label'] == 'url' else 'domain'
    return np.asarray([scope['classes'].index(byid[r['session_id']][field]) for r in rows], dtype=np.int64)


def _metrics(rows, scope, byid):
    value = _rows_metrics(rows, scope, byid)
    labels = np.asarray(value.pop('labels'), dtype=np.int64)
    logits = np.asarray([r['logits'] for r in rows], dtype=np.float64)
    counts = np.bincount(labels, minlength=len(scope['classes']))
    c.require((counts > 0).all(), 'all closed classes in training diagnostic roster')
    mass = 1.0/(len(scope['classes'])*counts[labels])
    shifted = logits-logits.max(1, keepdims=True)
    logp = shifted-np.log(np.exp(shifted).sum(1, keepdims=True))
    prediction = logits.argmax(1)
    value.update(CE_class_equal=float(-mass@logp[np.arange(len(labels)), labels]),
        prediction_counts={label:int((prediction == j).sum()) for j,label in enumerate(scope['classes'])},
        recall_by_class={label:float((prediction[labels == j] == j).mean())
                         for j,label in enumerate(scope['classes'])})
    return value


def layer_geometry(layer_rows, scope, byid, pair_labels=PAIR_LABELS):
    """Class-equal descriptive traces, not probes, MI, or causal evidence."""
    labels = _labels(layer_rows, scope, byid)
    out = {}
    names = ('pooled', 'normalized', 'hidden', 'output_input')
    for name in names:
        x = np.asarray([r[name] for r in layer_rows], dtype=np.float64)
        c.require(x.ndim == 2 and np.isfinite(x).all(), 'finite frozen head-layer values')
        classes = [x[labels == j] for j in range(len(scope['classes']))]
        c.require(all(len(v) for v in classes), 'all training classes in layer geometry')
        means = np.stack([v.mean(0) for v in classes])
        within = np.asarray([np.square(v-mu).sum(1).mean() for v,mu in zip(classes, means)])
        between = float(np.square(means-means.mean(0)).sum(1).mean())
        row = dict(dimensions=x.shape[1], class_equal_between_trace=between,
            class_equal_within_trace=float(within.mean()),
            between_within_ratio=between/(float(within.mean())+1e-12),
            class_centroids={label:mu.tolist() for label,mu in zip(scope['classes'], means)},
            within_trace_by_class={label:float(v) for label,v in zip(scope['classes'], within)},
            not_mutual_information=True, no_new_classifier_fitted=True)
        if all(label in scope['classes'] for label in pair_labels):
            first,second = [scope['classes'].index(label) for label in pair_labels]
            distance = float(np.square(means[first]-means[second]).sum())
            pair_within = float((within[first]+within[second])/2)
            row['pair'] = dict(labels=list(pair_labels), centroid_squared_distance=distance,
                mean_within_trace=pair_within, separation_ratio=distance/(pair_within+1e-12))
        out[name] = row
    return out


def margin_ledger(output_rows, layer_rows, model, scope, byid, pair_labels=PAIR_LABELS):
    """Exact final-linear decomposition after the real dropout realization."""
    c.require(all(label in scope['classes'] for label in pair_labels), 'registered MDN/Wiki class pair')
    first,second = [scope['classes'].index(label) for label in pair_labels]
    output = {r['session_id']:r for r in output_rows}
    weight = model.aggregator[4].weight.detach().double().cpu().numpy()
    bias = model.aggregator[4].bias.detach().double().cpu().numpy()
    difference = weight[first]-weight[second]
    rows = []
    for layer in layer_rows:
        sid = layer['session_id']; row = output[sid]
        logits = np.asarray(row['logits'], dtype=np.float64)
        active = np.asarray(layer['output_input'], dtype=np.float64)
        contribution = active*difference
        offset = float(bias[first]-bias[second])
        actual = float(logits[first]-logits[second])
        reconstructed = float(contribution.sum()+offset)
        c.require(np.isclose(actual, reconstructed, atol=1e-4, rtol=1e-4),
                  'exact head margin replay within original FP32 numerical allowance')
        truth = int(_labels([row], scope, byid)[0]); predicted = int(logits.argmax())
        # Stable tie handling matches argmax's first-class rule.
        ordering = np.argsort(-logits, kind='stable')
        rivals = logits.copy();rivals[truth] = -np.inf
        rows.append(dict(session_id=sid, content_id=byid[sid]['content_id'],
            truth=scope['classes'][truth], prediction=scope['classes'][predicted],
            correct=truth == predicted, true_class_rank=int(np.flatnonzero(ordering == truth)[0]+1),
            strongest_rival=scope['classes'][int(rivals.argmax())],
            true_vs_strongest_rival=float(logits[truth]-rivals.max()),
            pair_labels=list(pair_labels), margin=actual, bias_component=offset,
            activation_component=float(contribution.sum()), replayed_margin=reconstructed,
            replay_abs_error=abs(actual-reconstructed), coordinate_contributions=contribution.tolist()))
    return rows


def forward_condition(base_model, reader, codec, batches, scope, byid, condition, *,
                      seed=DIAGNOSTIC_SEEDS[0], guard=lambda:None, microbatch=2048,
                      packet_encoder=None, require_cuda=True, pair_labels=PAIR_LABELS):
    """One frozen mode/layout; the only reader call is explicit train-post."""
    guard(); original = state_copy(base_model)
    clone = deepcopy(base_model).requires_grad_(False)
    configure_mode(clone, condition)
    device = next(clone.parameters()).device
    c.require(not require_cuda or device.type == 'cuda', 'Q4 diagnostic forwards on CUDA')
    c.require(type(microbatch) is int and microbatch > 0, 'fixed positive packet microbatch')
    packet_encoder = packet_encoder or _default_packet_encoder
    # torch.manual_seed seeds every CUDA generator.  Fork every initialized
    # device too, so a diagnostic cannot perturb another worker's RNG state.
    devices = list(range(torch.cuda.device_count())) if device.type == 'cuda' else []
    expected_ids = [r['session_id'] for r in reader.train]
    c.require(len(set(expected_ids)) == len(expected_ids) and
              len(codec['train_post_ids']) == len(expected_ids) and
              set(expected_ids) == set(codec['train_post_ids']), 'same saved training-post codec roster')
    output_rows, layer_rows, batch_audit = [], [], []
    try:
        c.require(Counter(i for entry in batches for i in entry['indices']) == Counter(range(len(reader.train))),
                  'each registered train parent appears once in diagnostic layout')
        with torch.random.fork_rng(devices=devices), torch.inference_mode():
            torch.manual_seed(seed)
            for number,entry in enumerate(batches):
                guard(); members = [reader.train[index] for index in entry['indices']]
                c.require(all(r['session_id'] in expected_ids for r in members), 'training-only members')
                view,ci,cv = reader.batch_rows(members, 'post', codec, split='train')
                coefficients,_,_ = packet_visit_weights(ci, cv, len(members))
                owners = cv[ci]; h = None
                for start in range(0, len(ci), microbatch):
                    guard(); end = min(start+microbatch, len(ci))
                    representation = packet_encoder(clone, view, start, end)
                    c.require(representation.ndim == 2 and len(representation) == end-start and
                              torch.isfinite(representation).all(), 'finite frozen packet representation')
                    if h is None: h = representation.new_zeros((len(members), representation.shape[1]))
                    h.index_add_(0, owners[start:end],
                                 representation*coefficients[start:end,None].to(representation.dtype))
                c.require(h is not None, 'nonempty visit packet observation')
                logits, layers = _head_layers(clone, h)
                c.require(torch.isfinite(logits).all() and all(torch.isfinite(x).all() for x in layers.values()),
                          'finite logits and intermediate layers')
                ell = logits.double(); probabilities = ell.softmax(1)
                output_rows.extend(dict(session_id=r['session_id'], logits=l, probabilities=p)
                    for r,l,p in zip(members, ell.cpu().tolist(), probabilities.cpu().tolist()))
                values = {name:value.double().cpu().tolist() for name,value in layers.items()}
                layer_rows.extend(dict(session_id=r['session_id'], **{name:values[name][j] for name in values})
                                  for j,r in enumerate(members))
                batch_audit.append(dict(batch=entry.get('batch',number), epoch=entry.get('epoch',-1)+1,
                    parent_ids=[r['session_id'] for r in members], packets=len(ci), connections=len(cv),
                    microbatch=microbatch, side='post', split='train'))
        c.require({r['session_id'] for r in output_rows} == set(expected_ids) and
                  len(output_rows) == len(expected_ids), 'complete unique frozen train diagnostic outputs')
        parameters = {name for name,_ in clone.named_parameters()}
        c.require(all(torch.equal(value.detach().cpu(),original[name]) for name,value in clone.state_dict().items()
                      if name in parameters), 'clone parameters unchanged')
        c.require(all(p.grad is None for p in clone.parameters()), 'no diagnostic gradients')
        changed = [name for name,value in clone.state_dict().items()
                   if name not in parameters and not torch.equal(value.detach().cpu(),original[name])]
        if condition not in ('bn_batch','full_train'):
            c.require(not changed, 'all BN buffers fixed outside batch-stat modes')
        return dict(passed=True, condition=condition, seed=seed, outputs=output_rows,
            layers=layer_rows, metrics=_metrics(output_rows,scope,byid),
            geometry=layer_geometry(layer_rows,scope,byid,pair_labels),
            margins=margin_ledger(output_rows,layer_rows,clone,scope,byid,pair_labels),
            batches=batch_audit, source_state_unchanged=True, clone_parameters_unchanged=True,
            clone_changed_buffers=changed, training=False, optimizer_steps=0, backward_calls=0,
            pre_numeric_reads=0, validation_numeric_reads=0, test_numeric_reads=0,
            read_split='train', read_side='post', no_new_classifier_fitted=True)
    finally:
        c.require(unchanged(base_model,original), 'sealed original model parameters/buffers unchanged')
        del clone
        gc.collect()
        if device.type == 'cuda': torch.cuda.empty_cache()


def layout_invariance(reference, candidate, scope, byid, *, atol=ATOL, rtol=RTOL):
    """A numerical implementation gate, never a business-performance gate."""
    output = output_comparison(reference,candidate,scope,byid)
    old = {row['session_id']:row for row in reference}
    rows = []
    for row in candidate:
        before = old[row['session_id']]
        l0,l1 = (np.asarray(v['logits'],dtype=np.float64) for v in (before,row))
        p0,p1 = (np.asarray(v['probabilities'],dtype=np.float64) for v in (before,row))
        rows.append(dict(session_id=row['session_id'], max_abs_logit_difference=float(np.abs(l1-l0).max()),
            max_abs_probability_difference=float(np.abs(p1-p0).max()),
            logits_allclose=bool(np.allclose(l1,l0,atol=atol,rtol=rtol)),
            probabilities_allclose=bool(np.allclose(p1,p0,atol=atol,rtol=rtol)),
            label_changed=bool(l0.argmax()!=l1.argmax())))
    return dict(passed=all(r['logits_allclose'] and r['probabilities_allclose'] for r in rows),
                atol=atol,rtol=rtol,rows=rows,comparison=output,
                training_only=True,does_not_require_identical_argmax_near_ties=True)


def common_training_comparison(final_rows, inner_rows, scope, byid):
    """Compare common training visits, without recomputing query predictions."""
    inner_ids = {r['session_id'] for r in inner_rows}
    selected = [r for r in final_rows if r['session_id'] in inner_ids]
    c.require(len(selected)==len(inner_rows) and inner_ids<={r['session_id'] for r in final_rows},
              'inner train is a complete subset of final train')
    return dict(final_metrics_on_common=_metrics(selected,scope,byid),
        inner_metrics_on_common=_metrics(inner_rows,scope,byid),
        final_vs_inner=output_comparison(inner_rows,selected,scope,byid),
        common_ids=sorted(inner_ids),parents=len(inner_ids),training_post_only=True,
        isolates_seed_or_encoder_cause=False,
        confounds=['training_members_60_vs_90','seed','initialization_asset','training_trajectory'])


def _read_ref(ref, guard):
    return c.read(_checked(ref,guard),ref['sha256'])


def _put(path, value):
    c.require(not c.fs(path).exists(), 'new diagnostic artifact cannot overwrite old output')
    return c.put(path,value)


def run_diagnostic(book, clock, home, *, cases, reader_factory, loader=None,
                   local_cap_seconds=1800, pair_labels=PAIR_LABELS):
    """Run the fixed five-model diagnostic after the root's P0 source freeze.

    ``cases`` contains final SV/PV and inner PV i2/i3/i4 dictionaries, each with
    ``case``, ``method``, ``complete``, ``closeout``, ``snapshot`` references.
    The runner authenticates this roster from its sealed old_refs, never scans.
    ``reader_factory(context)`` must return the matching Q4 training-only reader;
    ``loader`` defaults to the unchanged authenticated Q3 inference loader.
    """
    started = perf_counter(); home = Path(home)
    c.require(0 < local_cap_seconds <= 1800, 'D local activity cap at most thirty minutes')
    def guard():
        (clock.guard_engineering if hasattr(clock,'guard_engineering') else clock.guard)()
        c.require(perf_counter()-started < local_cap_seconds, 'Q4 D local thirty-minute cap')
    guard()
    c.require(len(cases)==5 and len({row['case'] for row in cases})==5, 'fixed five-model D roster')
    if loader is None:
        from eval.proxytracer_ptt_q3.evaluation import load_inference
        loader = load_inference
    byid = {r['session_id']:r for r in book['visits']}
    results, manifests, final_outputs = {}, [], {}
    expected = {('SV',None),('PV',None),('PV',2),('PV',3),('PV',4)}
    observed = set(); artifacts = []
    # Final cases first, so inner common-training comparisons never need reloads.
    contexts = []
    for case in cases:
        complete = _read_ref(case['complete'],guard)
        context = complete['identity_context']
        c.require(case['snapshot'] in complete['snapshots'].values() and
                  context['engineering_override'] is False and
                  context['arm']==('Full-SUP' if case['method']=='SV' else 'Full-P') and
                  context['scope_id']=='S1-DOM-vless-1' and
                  case.get('scope_id',context['scope_id'])==context['scope_id'] and
                  case.get('inner_repeat',context['inner_repeat'])==context['inner_repeat'],
                  'exact Q3 domain production source')
        observed.add((case['method'],context['inner_repeat']))
        contexts.append((case,complete,context))
    c.require(observed==expected, 'final SV/PV plus all three PV inner roles, no favorable-role selection')
    contexts.sort(key=lambda item: (item[2]['inner_repeat'] is not None,item[0]['case']))
    for case,complete,context in contexts:
        guard(); scope = next(s for s in book['scopes'] if s['id']==context['scope_id'])
        epoch = next(int(key) for key,ref in complete['snapshots'].items() if ref==case['snapshot'])
        c.require(epoch==100 and context['recipe']['id']=='Conservative-rate', 'frozen selected DOM B100 recipe')
        reader = reader_factory(context)
        c.require([r['session_id'] for r in reader.train]==context['train_ids'] and
                  len(reader.train)==(90 if context['inner_repeat'] is None else 60),
                  'exact original source training role order')
        loaded = loader(case['complete'],case['snapshot'],context,guard,
                        expected_classes=scope['classes'],purpose='production',closeout_ref=case['closeout'])
        before = state_copy(loaded.model)
        schedule = training_last_epoch(reader.train,context['seed'],epoch)
        case_home = home/case['case']; condition_results = {}; refs = {}
        clock.event('q4_frozen_diagnostic_model',case=case['case'],complete=case['complete'],
                    side='post',split='train',parents=len(reader.train))
        plan = [('eval',DIAGNOSTIC_SEEDS[0])]
        if context['inner_repeat'] is None:
            plan += [(mode,seed) for mode in CONDITIONS if mode!='eval'
                     for seed in (DIAGNOSTIC_SEEDS if mode in STOCHASTIC_CONDITIONS else DIAGNOSTIC_SEEDS[:1])]
        # Eval always first; no learned criterion changes this fixed condition set.
        invariant = None
        for mode,seed in plan:
            guard(); key = mode+('-s'+str(seed) if mode in STOCHASTIC_CONDITIONS else '')
            value = forward_condition(loaded.model,reader,loaded.codec,schedule,scope,byid,mode,
                seed=seed,guard=guard,pair_labels=pair_labels)
            value.update(source=case,source_context_sha256=c.digest(context),original_B_epoch=epoch)
            refs[key] = _put(case_home/(key+'.json'),value);artifacts.append(refs[key])
            condition_results[key] = value
            clock.progress('Q4-frozen-diagnostic',case=case['case'],condition=mode,seed=seed,
                           parents=len(reader.train),training=False,pre_reads=0,heldout_reads=0)
            if mode == 'eval' and context['inner_repeat'] is None:
                # Resolve the implementation gate before any mode-based causal
                # interpretation.  Codec membership is sorted by its producer;
                # parent ordering here remains the endpoint context's ordering.
                sequential = forward_condition(loaded.model,reader,loaded.codec,
                    sequential_batches(reader.train,epoch),scope,byid,'eval',guard=guard,pair_labels=pair_labels)
                sequential.update(source=case,source_context_sha256=c.digest(context),layout='training_metrics_sequential30')
                refs['eval_sequential'] = _put(case_home/'eval-sequential.json',sequential)
                artifacts.append(refs['eval_sequential'])
                invariant = layout_invariance(value['outputs'],sequential['outputs'],scope,byid)
                refs['layout_invariance'] = _put(case_home/'layout-invariance.json',invariant)
                artifacts.append(refs['layout_invariance'])
                c.require(invariant['passed'], 'frozen eval batch-layout invariance before learning interpretation')
        base = condition_results['eval']['outputs']
        if context['inner_repeat'] is None:
            final_outputs[case['method']] = base
        common = None
        if context['inner_repeat'] is not None:
            common = common_training_comparison(final_outputs['PV'],base,scope,byid)
            refs['common_training'] = _put(case_home/'common-training.json',common);artifacts.append(refs['common_training'])
        c.require(unchanged(loaded.model,before), 'all diagnostic modes leave original state unchanged')
        value = dict(passed=True,case=case['case'],source=case,source_context_sha256=c.digest(context),
            snapshot_inventory=complete['snapshots'],
            final_early_snapshot_available=(any(int(key)<epoch for key in complete['snapshots'])
                if context['inner_repeat'] is None else None),
            conditions=refs,metrics={key:v['metrics'] for key,v in condition_results.items()},
            comparisons_vs_eval={key:output_comparison(base,v['outputs'],scope,byid) for key,v in condition_results.items()},
            layout_invariance_passed=None if invariant is None else invariant['passed'],
            common_training=common,source_model_state_unchanged=True,training=False,optimizer_steps=0,
            pre_numeric_reads=0,validation_numeric_reads=0,test_numeric_reads=0,
            not_used_for_model_selection=True,parents=len(reader.train))
        case_ref = _put(case_home/'complete.json',value);artifacts.append(case_ref)
        manifests.append(case_ref);results[case['case']] = value
        del loaded,reader,condition_results
        gc.collect();torch.cuda.empty_cache()
    guard()
    result = dict(passed=True,schema='PTT-Q4-frozen-diagnostic-v1',source_cases=cases,
        cases=manifests,artifacts=artifacts,models=5,final_mode_realizations_per_model=14,
        final_extra_eval_layouts_per_model=1,inner_eval_models=3,forward_realizations=33,
        conditions=list(CONDITIONS),seeds=list(DIAGNOSTIC_SEEDS),pair_labels=list(pair_labels),
        training=False,optimizer_steps=0,backward_calls=0,model_updates=0,
        pre_numeric_reads=0,validation_numeric_reads=0,test_numeric_reads=0,
        original_models_unchanged=True,not_used_for_model_selection=True,
        causal_head_or_encoder_conclusion=False,no_head_swapping=True,
        seconds=perf_counter()-started,activity_seconds=clock.activity())
    return _put(home/'complete.json',result)
