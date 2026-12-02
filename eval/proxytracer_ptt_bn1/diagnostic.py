"""BN1 P2: one frozen train-post population calibration, eight fixed models.

All statistics/calibrated model states are sealed before any new prediction.
All prediction blocks are sealed before labels are used for new scores.  The
six pre-registered inner validation post sets never contribute statistics;
the final models consume their training post only.  No model is fitted here.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
import gc

import pandas  # noqa: F401 -- preserve supported native import order
import pyarrow  # noqa: F401
import numpy as np
import torch
from torch import nn

from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.fit import _save_torch
from eval.proxytracer_ptt_full.endpoint import _tensor_schema
from eval.proxytracer_ptt_full.pipeline import _checked
from eval.proxytracer_ptt_q1.scoring import _rows_metrics


PAIR = ('developer.mozilla.org','wikipedia.org')
VARIANTS = ('old_eval','fixed_eval')
SNAPSHOT_SCHEMA = 'PTT-BN1-frozen-calibration-v1'


def _normalization_api():
    from .normalization import (compute_statistics,apply_fixed_statistics,
                                validate_fixed_statistics,batchnorm_registry)
    return SimpleNamespace(compute=compute_statistics,apply=apply_fixed_statistics,
                           validate=validate_fixed_statistics,registry=batchnorm_registry)


def _read(ref,guard=lambda:None):
    return c.read(_checked(ref,guard),ref['sha256'])


def _put(path,value):
    c.require(not c.fs(path).exists(), 'BN1 frozen diagnostic cannot overwrite previous output')
    return c.put(path,value)


def _state(model):
    return {name:value.detach().cpu().clone() for name,value in model.state_dict().items()}


def _unchanged(model, state):
    now=model.state_dict()
    return now.keys()==state.keys() and all(torch.equal(value.detach().cpu(),state[name]) for name,value in now.items())


def calibration_proof(original, calibrated, statistics):
    """All parameters/counters stay exact; only mean/variance aliases may differ."""
    before,after=_state(original),_state(calibrated)
    c.require(before.keys()==after.keys(), 'fixed-BN adapter preserves all checkpoint state keys')
    allowed=set()
    modules={}
    for name,module in original.named_modules(remove_duplicate=False):
        if isinstance(module,nn.modules.batchnorm._BatchNorm):
            allowed.update((name+'.running_mean',name+'.running_var'))
            modules[id(module)]=module
    c.require(len(modules)==17, 'exact seventeen independent numeric-field BN objects')
    changed=[name for name in before if not torch.equal(before[name],after[name])]
    c.require(set(changed)<=allowed, 'calibration changes running mean/variance only, including aliases')
    parameter_names={name for name,_ in original.named_parameters(remove_duplicate=False)}
    c.require(all(torch.equal(before[name],after[name]) for name in parameter_names),
              'all frozen learned parameters including gamma/beta stay exactly unchanged')
    counter_names=[name for name in before if name.endswith('.num_batches_tracked')]
    c.require(all(torch.equal(before[name],after[name]) for name in counter_names),
              'original BN counters preserved rather than fabricated from population support')
    fields=[]
    for field,summary in statistics['fields'].items():
        path='shared_field_embedder.embedding_layers.'+field.replace('.','__')+'.0'
        a=original.get_submodule(path);b=calibrated.get_submodule(path)
        c.require(isinstance(a,nn.modules.batchnorm._BatchNorm) and
                  isinstance(b,nn.modules.batchnorm._BatchNorm) and a.eps==b.eps and
                  torch.equal(a.weight.detach().cpu(),b.weight.detach().cpu()) and
                  torch.equal(a.bias.detach().cpu(),b.bias.detach().cpu()),
                  'same numeric-field module, eps, learned gamma and beta')
        fields.append(dict(field=field,N=summary['N'],fallback=summary['fallback'],
            old_mean=float(a.running_mean.item()),old_variance=float(a.running_var.item()),
            fixed_mean=float(b.running_mean.item()),fixed_variance=float(b.running_var.item()),
            reference_mean=summary['mu'],reference_population_variance=summary['variance'],
            eps=a.eps,old_gain=float(torch.rsqrt(a.running_var.detach().double().cpu()+a.eps).item()),
            fixed_gain=float(torch.rsqrt(b.running_var.detach().double().cpu()+b.eps).item()),
            observed_rows=summary['observed_rows'],missing_zero_rows=summary['missing_zero_rows']))
    return dict(passed=True,independent_BN_objects=len(modules),learned_parameters_exact=True,
        gamma_beta_exact=True,counters_exact=True,only_mean_variance_may_change=True,
        changed_alias_paths=changed,changed_alias_paths_count=len(changed),
        counter_alias_paths_count=len(counter_names),fields=fields,optimizer_steps=0,backward_calls=0)


def validate_predictions(rows, expected_ids, classes):
    ids=[row['session_id'] for row in rows]
    c.require(ids and len(ids)==len(set(ids)) and set(ids)==set(expected_ids),
              'exact unique registered prediction-parent roster')
    logits=np.asarray([r['logits'] for r in rows],dtype=np.float64)
    p=np.asarray([r['probabilities'] for r in rows],dtype=np.float64)
    c.require(logits.shape==p.shape==(len(ids),len(classes)) and
              np.isfinite(logits).all() and np.isfinite(p).all() and (p>=0).all() and
              np.allclose(p.sum(1),1.,atol=1e-12,rtol=1e-12), 'finite normalized prediction class coordinates')
    shift=logits-logits.max(1,keepdims=True);replay=np.exp(shift);replay/=replay.sum(1,keepdims=True)
    c.require(np.allclose(p,replay,atol=1e-12,rtol=1e-12), 'saved probabilities replay from double logits')
    return True


def forward_predictions(model,reader,codec,rows,split,guard,*,require_cuda=True,forward=None):
    """Normal eval only; private CPU injection is for isolated synthetic tests."""
    c.require(split in ('train','validation') and
              (split!='validation' or reader.inner_repeat in (2,3,4)),
              'only registered train or predeclared inner validation post')
    device=next(model.parameters()).device
    c.require((not require_cuda or device.type=='cuda') and
              all(not p.requires_grad for p in model.parameters()) and
              all(not module.training for module in model.modules()), 'frozen normal-eval CUDA model')
    allowed={r['session_id'] for r in (reader.train if split=='train' else reader.validation)}
    c.require({r['session_id'] for r in rows}<=allowed and rows, 'source role member check before projection')
    if forward is None:
        from eval.proxytracer_ptt_q3.model import forward_visits
        forward=forward_visits
    before=_state(model);output=[]
    try:
        with torch.inference_mode():
            for first in range(0,len(rows),30):
                guard();members=rows[first:first+30]
                view,ci,cv=reader.batch_rows(members,'post',codec,split=split)
                logits,_=forward(model,view,ci,cv,len(members),microbatch=2048,guard=guard)
                logits=logits.double();probabilities=logits.softmax(-1)
                output.extend(dict(session_id=row['session_id'],logits=z,probabilities=p)
                    for row,z,p in zip(members,logits.cpu().tolist(),probabilities.cpu().tolist()))
        validate_predictions(output,[r['session_id'] for r in rows],reader.scope['classes'])
        return output
    finally:
        c.require(_unchanged(model,before) and all(p.grad is None for p in model.parameters()),
                  'eval preserves every parameter, running statistic and counter, without gradients')


def _reuse_validation(case,context,classes,expected_ids,guard):
    reference=case.get('old_oof',case.get('oof'))
    if reference is None:return None,None
    value=_read(reference,guard)
    c.require(value.get('scope')==context['scope_id'] and value.get('method')==case['method'] and
              value.get('classes')==classes and value.get('inner_repeat')==context['inner_repeat'] and
              value.get('recipe_id')=='Conservative-rate' and value.get('epoch')==100 and
              value.get('complete')==case['complete'] and value.get('snapshot')==case['snapshot'],
              'old OOF is exact same role, class order and frozen B100 snapshot')
    validate_predictions(value['rows'],expected_ids,classes)
    return value['rows'],reference


def _score_pair(old_rows,new_rows,scope,byid):
    """Called only after the entire fixed prediction matrix has been sealed."""
    old={r['session_id']:r for r in old_rows}
    measured={}
    for variant,rows in zip(VARIANTS,(old_rows,new_rows)):
        value=_rows_metrics(rows,scope,byid);value.pop('labels')
        prediction=np.asarray([r['logits'] for r in rows],dtype=np.float64).argmax(1)
        value['prediction_counts']={label:int((prediction==j).sum()) for j,label in enumerate(scope['classes'])}
        value['prediction_column_coverage']=int(len(set(prediction.tolist())))
        measured[variant]=value
    flips=[]
    for row in new_rows:
        sid=row['session_id'];previous=old[sid]
        y=scope['classes'].index(byid[sid]['domain'])
        a,b=int(np.argmax(previous['logits'])),int(np.argmax(row['logits']))
        item=dict(session_id=sid,content_id=byid[sid]['content_id'],truth=scope['classes'][y],
            old_prediction=scope['classes'][a],fixed_prediction=scope['classes'][b],
            repaired=a!=y and b==y,new_error=a==y and b!=y,old_correct=a==y,fixed_correct=b==y)
        if all(label in scope['classes'] for label in PAIR):
            m,w=[scope['classes'].index(label) for label in PAIR]
            item.update(old_MDN_Wikipedia_margin=float(previous['logits'][m]-previous['logits'][w]),
                        fixed_MDN_Wikipedia_margin=float(row['logits'][m]-row['logits'][w]))
        flips.append(item)
    return dict(metrics=measured,
        delta={key:measured['fixed_eval'][key]-measured['old_eval'][key]
               for key in ('macro_F1','accuracy','CE','Brier')},
        repaired=sum(r['repaired'] for r in flips),new_errors=sum(r['new_error'] for r in flips),
        flips=flips,not_used_for_model_selection=True,no_business_gate=True)


def _case_identity(case,complete):
    context=complete['identity_context']
    c.require(context['scope_id']=='S1-DOM-vless-1' and
              context['arm']==('Full-SUP' if case['method']=='SV' else 'Full-P') and
              context['inner_repeat']==case['inner_repeat'] and context['scope_id']==case['scope_id'] and
              context['recipe']['id']=='Conservative-rate' and context['engineering_override'] is False and
              complete['snapshots'].get('100')==case['snapshot'],
              'pre-registered Q3 Conservative B100 snapshot, not SV terminal B200')
    return context


def run_diagnostic(book,clock,home,*,cases,reader_factory,loader=None):
    """Seal eight calibrated states, then 28 predictions, then score together.

    Cases are root-authenticated dictionaries with Q3 complete/closeout/snapshot
    references, method, scope_id and inner_repeat. ``old_oof`` may supply the
    exact old validation predictions. ``reader_factory(context)`` supplies the
    new BN1 reader, whose numerical pre and outer-test interfaces stay denied.
    """
    started=perf_counter();home=Path(home);guard=clock.guard;guard()
    c.require(len(cases)==8 and len({r['case'] for r in cases})==8 and
              {(r['method'],r['inner_repeat']) for r in cases}==
              {(m,inner) for m in ('SV','PV') for inner in (None,2,3,4)},
              'all eight fixed models; no favorable-case selection')
    if loader is None:
        from eval.proxytracer_ptt_q3.evaluation import load_inference
        loader=load_inference
    api=_normalization_api();byid={r['session_id']:r for r in book['visits']}
    ordered=sorted(cases,key=lambda r:(r['inner_repeat'] is not None,r['inner_repeat'] or 0,r['method']))
    manifests={};stat_cache={};artifacts=[]
    # Stage 1: train-post moments and frozen calibrated states.  No predictions
    # or labels are evaluated here, including inner validation observations.
    for case in ordered:
        guard();complete=_read(case['complete'],guard);context=_case_identity(case,complete)
        scope=next(s for s in book['scopes'] if s['id']==context['scope_id'])
        reader=reader_factory(context)
        c.require([r['session_id'] for r in reader.train]==context['train_ids'] and
                  len(reader.train)==(90 if context['inner_repeat'] is None else 60),
                  'exact own training role before population estimation')
        loaded=loader(case['complete'],case['snapshot'],context,guard,
            expected_classes=scope['classes'],purpose='production',closeout_ref=case['closeout'])
        before=_state(loaded.model)
        signature=c.digest(dict(train_ids=sorted(context['train_ids']),codec_sha256=c.digest(loaded.codec),
            selected_bytes={key:ref['sha256'] for key,ref in context['raw_cache_refs'].items()
                            if key.endswith('.post.selected')}))
        if signature not in stat_cache:
            statistics=api.compute(reader,loaded.codec,clock)
            c.require(statistics['train_post_ids']==sorted(context['train_ids']) and
                      statistics['codec_sha256']==c.digest(loaded.codec), 'statistics follow exact training-post coordinates')
            ref=_put(home/'statistics'/(signature+'.json'),statistics);artifacts.append(ref)
            stat_cache[signature]=(statistics,ref)
        statistics,stat_ref=stat_cache[signature]
        clone=deepcopy(loaded.model).requires_grad_(False)
        api.apply(clone,statistics,freeze_affine=False);clone.eval()
        validation=api.validate(clone,statistics)
        proof=calibration_proof(loaded.model,clone,statistics)
        c.require(_unchanged(loaded.model,before), 'original Q3 endpoint unchanged after calibration copy')
        identity=dict(source=case,statistics=stat_ref,codec_sha256=c.digest(loaded.codec),
                      frozen_learned_parameters=True,counter_policy='preserve original values',
                      normalization='training-post exact population, N<2 identity reference')
        case_home=home/'models'/case['case']
        snapshot=_save_torch(case_home/'calibrated.pt',dict(schema=SNAPSHOT_SCHEMA,model=_state(clone),
            identity=identity,identity_sha256=c.digest(identity),classes=list(scope['classes']),
            codec=loaded.codec,pure_post_inference=True,contains_pre_values=False,
            contains_transport=False,optimizer_steps=0,not_new_trained_model=True),guard=guard)
        artifacts.append(snapshot)
        value=dict(passed=True,case=case,context=context,statistics=stat_ref,statistics_signature=signature,
            calibrated_snapshot=snapshot,identity=identity,identity_sha256=c.digest(identity),
            classes=list(scope['classes']),parameter_proof=proof,
            original_registry=api.registry(loaded.model),calibrated_registry=api.registry(clone),
            fixed_statistics_validation=validation,source_model_unchanged=True,
            statistic_fit_split='train',statistic_fit_side='post',validation_in_statistic_fit=False,
            pre_numeric_reads=0,outer_test_numeric_reads=0,training=False,optimizer_steps=0)
        ref=_put(case_home/'complete.json',value);artifacts.append(ref);manifests[case['case']]=ref
        clock.progress('BN1-models',case=case['case'],completed_models=len(manifests),expected_models=8,
                       statistics_sets=len(stat_cache),training=False)
        del clone,loaded,reader
        gc.collect();torch.cuda.empty_cache()
    model_seal=_put(home/'models-complete.json',dict(passed=True,schema='PTT-BN1-model-barrier-v1',
        source_cases=cases,models=manifests,expected_models=8,statistics_complete=True,
        all_models_before_any_new_prediction=True,training=False,pre_numeric_reads=0,outer_test_numeric_reads=0))
    artifacts.append(model_seal)
    # Stage 2: no score/label computation; old OOF reuse is a fixed handoff.
    prediction_refs={};blocks={};new_forwards=old_oof_reused=0
    for case in ordered:
        guard();seal=_read(model_seal,guard)
        c.require(seal['models']==manifests and len(seal['models'])==8, 'complete fixed model barrier before prediction')
        manifest=_read(manifests[case['case']],guard);context=manifest['context']
        reader=reader_factory(context)
        loaded=loader(case['complete'],case['snapshot'],context,guard,
            expected_classes=manifest['classes'],purpose='production',closeout_ref=case['closeout'])
        statistics=_read(manifest['statistics'],guard)
        clone=deepcopy(loaded.model).requires_grad_(False);api.apply(clone,statistics,freeze_affine=False);clone.eval()
        payload=torch.load(c.fs(_checked(manifest['calibrated_snapshot'],guard)),map_location='cpu',weights_only=True)
        _tensor_schema(payload,guard)
        c.require(payload['schema']==SNAPSHOT_SCHEMA and payload['identity']==manifest['identity'] and
                  payload['identity_sha256']==manifest['identity_sha256']==c.digest(payload['identity']) and
                  payload['classes']==manifest['classes'] and payload['codec']==loaded.codec and
                  payload['pure_post_inference'] and not payload['contains_pre_values'] and
                  not payload['contains_transport'] and payload['optimizer_steps']==0,
                  'authenticated calibrated frozen state and original coordinates')
        clone.load_state_dict(payload['model'],strict=True);clone.eval();clone.requires_grad_(False)
        calibration_proof(loaded.model,clone,statistics);api.validate(clone,statistics)
        for split in (('train',) if context['inner_repeat'] is None else ('train','validation')):
            members=list(reader.train if split=='train' else reader.validation)
            c.require(len(members)==(len(context['train_ids']) if split=='train' else 30), 'complete prescribed prediction split')
            for variant in VARIANTS:
                reused=None;rows=None
                if variant=='old_eval' and split=='validation':
                    rows,reused=_reuse_validation(case,context,manifest['classes'],[r['session_id'] for r in members],guard)
                    old_oof_reused+=int(reused is not None)
                if rows is None:
                    rows=forward_predictions(loaded.model if variant=='old_eval' else clone,
                                            reader,loaded.codec,members,split,guard)
                    new_forwards+=1
                key=case['case']+'--'+split+'--'+variant
                block=dict(passed=True,key=key,case=case['case'],method=case['method'],
                    inner_repeat=context['inner_repeat'],split=split,variant=variant,classes=manifest['classes'],
                    source=case,model=manifests[case['case']],model_seal=model_seal,rows=rows,
                    reused_prediction_source=reused,new_label_score_computed=False,pre_numeric_reads=0,
                    outer_test_numeric_reads=0,normal_eval_only=True)
                ref=_put(home/'predictions'/(key+'.json'),block);artifacts.append(ref)
                prediction_refs[key]=ref;blocks[key]=block
        clock.progress('BN1-predictions',case=case['case'],completed_blocks=len(prediction_refs),expected_blocks=28,
                       model_seal=model_seal,scoring_started=False)
        del clone,loaded,reader
        gc.collect();torch.cuda.empty_cache()
    c.require(len(prediction_refs)==28 and len(blocks)==28, 'all eight models and all twenty-eight predictions complete')
    predictions_seal=_put(home/'predictions-complete.json',dict(passed=True,schema='PTT-BN1-prediction-barrier-v1',
        model_seal=model_seal,predictions=prediction_refs,expected_blocks=28,all_predictions_before_new_scoring=True,
        physical_outer_test_visits=0,pre_numeric_reads=0,outer_test_numeric_reads=0))
    artifacts.append(predictions_seal)
    # Stage 3: now and only now use train/inner-validation labels for summaries.
    _read(predictions_seal,guard)
    scope=next(s for s in book['scopes'] if s['id']=='S1-DOM-vless-1');scores={}
    for case in ordered:
        for split in (('train',) if case['inner_repeat'] is None else ('train','validation')):
            guard();key=case['case']+'--'+split
            a=blocks[key+'--old_eval']['rows'];b=blocks[key+'--fixed_eval']['rows']
            scores[key]=_score_pair(a,b,scope,byid)
    combined={}
    for method in ('SV','PV'):
        old=[];fixed=[]
        for case in ordered:
            if case['method']==method and case['inner_repeat'] is not None:
                old.extend(blocks[case['case']+'--validation--old_eval']['rows'])
                fixed.extend(blocks[case['case']+'--validation--fixed_eval']['rows'])
        c.require(len(old)==len(fixed)==90 and len({r['session_id'] for r in old})==90,
                  'three inner validation repeats make ninety distinct visits, not six independent folds')
        combined[method]=_score_pair(old,fixed,scope,byid)
    score_ref=_put(home/'scores.json',dict(passed=True,model_seal=model_seal,predictions_seal=predictions_seal,
        per_case=scores,combined_inner_validation=combined,inner_physical_validation_visits=90,
        inner_distinct_contents=len({byid[r['session_id']]['content_id'] for r in old}),
        actual_outer_test_evaluated=False,new_trained_model_evaluated=False,no_business_pass_gate=True,
        not_used_for_model_selection=True,all_labels_after_prediction_seal=True))
    artifacts.append(score_ref)
    result=dict(passed=True,schema='PTT-BN1-frozen-diagnostic-complete-v1',source_cases=cases,
        model_seal=model_seal,predictions_seal=predictions_seal,scores=score_ref,artifacts=artifacts,
        fixed_old_models=8,unique_statistic_sets=len(stat_cache),prediction_blocks=28,
        prediction_rows=sum(len(v['rows']) for v in blocks.values()),new_forward_blocks=new_forwards,
        old_oof_reused=old_oof_reused,source_models_unchanged=True,training=False,optimizer_steps=0,
        backward_calls=0,pre_numeric_reads=0,outer_test_numeric_reads=0,
        not_new_training_effect=True,not_full_Q4_fusion_experiment=True,
        seconds=perf_counter()-started,activity_seconds=clock.activity())
    clock.event('bn1_frozen_diagnostic_complete',model_seal=model_seal,predictions_seal=predictions_seal,
                scores=score_ref,models=8,prediction_blocks=28,training=False,pre_reads=0,test_reads=0)
    return _put(home/'complete.json',result)
