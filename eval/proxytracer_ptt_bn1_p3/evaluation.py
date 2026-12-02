"""BN1 P3 typed fixed-population loading and fully sealed inner evaluation.

Only held-out repetition 2/3/4 post is an inference input.  No outer-test,
pre-side, statistical fitting, training or model selection API is exposed.
The complete six-model barrier is mandatory even for inner validation.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

import pandas  # noqa: F401 -- supported native import order
import pyarrow  # noqa: F401
import numpy as np
import torch

from eval.proxytracer_ptt_full import common as c,graphs
from eval.proxytracer_ptt_full.endpoint import _tensor_schema
from eval.proxytracer_ptt_full.pipeline import _checked
from eval.proxytracer_ptt_q3.model import build_visit_model,forward_visits,READOUT
from eval.proxytracer_ptt_bn1.normalization import (SCHEMA as NORMALIZATION,
    apply_fixed_statistics,validate_fixed_statistics)
from eval.proxytracer_ptt_bn1.diagnostic import _score_pair,validate_predictions


MODEL_SEAL_SCHEMA='PTT-BN1-P3-models-sealed-v1'
PREDICTION_SEAL_SCHEMA='PTT-BN1-P3-predictions-sealed-v1'
ROLE_KEYS=frozenset(f'{method}-i{inner}' for method in ('FS','FP') for inner in (2,3,4))
METHOD_ARM={'FS':'Full-SUP','FP':'Full-P'}
OLD_METHOD={'FS':'SV','FP':'PV'}


def read_ref(ref,guard=lambda:None):
    return c.read(_checked(ref,guard),ref['sha256'])


def _key(context):
    method=next((key for key,value in METHOD_ARM.items() if value==context.get('arm')),None)
    c.require(method is not None and context.get('inner_repeat') in (2,3,4), 'registered BN1 P3 source-only role')
    return f'{method}-i{context["inner_repeat"]}'


def _context(context):
    c.require(isinstance(context,dict) and context.get('schema')=='PTT-BN1-P3-B-identity-v1' and
              context.get('scope_id')=='S1-DOM-vless-1' and context.get('phase')=='B' and
              context.get('points')==[100] and context.get('recipe',{}).get('id')=='Conservative-rate' and
              context.get('seed')==20261112, 'fixed DOM5 Conservative B100 source-only identity')
    _key(context)
    ids=context.get('train_ids')
    c.require(isinstance(ids,list) and len(ids)==len(set(ids))==60 and
              all(isinstance(s,str) and s for s in ids), 'exact sixty distinct legal training parents')


def _verify_source(complete,context,guard):
    """Independently authenticate the standard frozen live/archive manifest."""
    source=read_ref(complete['source_manifest'],guard)
    c.require(source.get('passed') is True and source.get('frozen_before_training') is True and
              source.get('source_sha256')==context['source_sha256']==c.digest(source['semantic']),
              'original P3 source frozen before numerical fitting')
    records=source.get('files');semantic=source['semantic'].get('files')
    c.require(isinstance(records,list) and records and isinstance(semantic,list) and semantic,
              'nonempty executed source roster and archives')
    live={row['path']:row for row in semantic};seen=set()
    c.require(len(live)==len(semantic), 'unique executed source paths')
    for record in records:
        original,archive=record['live'],record['archived']
        c.require(original==live.get(original['path']) and original['path'] not in seen and
                  original['sha256']==archive['sha256'], 'exact unique executed source/archive pair')
        _checked(original,guard);_checked(archive,guard);seen.add(original['path'])
    c.require(seen==set(live), 'all executed source bytes independently authenticated')


def _verify_completion(complete_ref,expected_context,guard):
    from .fit import verify_endpoint
    accepted=verify_endpoint(complete_ref,expected_context,purpose='production',guard=guard)
    complete=read_ref(complete_ref,guard)
    # The fitting verifier returns its authenticated JSON, not a model/tensor.
    c.require(accepted==complete, 'independent P3 fit verifier agrees with hash-bound completion')
    context=complete['identity_context'];_context(context)
    c.require(context==expected_context and complete.get('passed') is True and
              complete.get('identity_sha256')==c.digest(context) and complete.get('production_complete') is True and
              complete.get('physical_A_updates')==0 and complete.get('physical_B_updates')==200,
              'complete untruncated original-target B100, no hidden A updates in B endpoint')
    _verify_source(complete,context,guard)
    return complete


def _verified_payload(complete_ref,snapshot_ref,context,classes,guard):
    complete=_verify_completion(complete_ref,context,guard)
    c.require(isinstance(classes,list) and len(classes)==len(set(classes))==5 and
              complete.get('classes')==classes and complete['snapshots'].get('100')==snapshot_ref,
              'exact fixed five-class coordinates and preselected B100 snapshot')
    home=(c.ROOT/complete_ref['path']).parent;path=_checked(snapshot_ref,guard)
    c.require(path==home/'snapshots/100.pt', 'own canonical B100 checkpoint namespace')
    codec=read_ref(complete['codec'],guard);statistics=read_ref(complete['statistics'],guard)
    c.require(c.digest(codec)==context['codec_sha256'] and codec.get('train_post_ids')==sorted(context['train_ids']) and
              statistics.get('schema')==NORMALIZATION and statistics.get('passed') is True and
              statistics.get('fit_side')=='post' and statistics.get('train_post_ids')==sorted(context['train_ids']) and
              statistics.get('codec_sha256')==context['codec_sha256'] and
              c.digest(statistics)==context['statistics_sha256'], 'same-role saved train-post codec and fixed population')
    if 'statistics_ref_sha256' in context:
        c.require(context['statistics_ref_sha256']==complete['statistics']['sha256'], 'fixed-statistic file identity')
    payload=torch.load(c.fs(path),map_location='cpu',weights_only=True)
    c.require(payload.get('schema')=='typed_bn1_p3' and payload.get('kind')=='B-visit-snapshot' and
              payload.get('identity_context')==context and payload.get('identity_sha256')==c.digest(context) and
              payload.get('codec')==codec and payload.get('codec_ref')==complete['codec'] and
              payload.get('statistics_ref')==complete['statistics'] and
              payload.get('normalization_policy')==NORMALIZATION and payload.get('epoch')==100 and
              payload.get('completed_stage_b_steps')==200 and payload.get('engineering_override') is False and
              payload.get('partial_epoch') is False and payload.get('pure_post_inference') is True and
              payload.get('contains_pre_values') is False and payload.get('contains_transport') is False,
              'typed complete fixed-BN post-only B100 payload and original training coordinates')
    if 'classes' in payload:c.require(payload['classes']==classes, 'checkpoint class order remains exact')
    schema,digest,elements=_tensor_schema(payload,guard)
    c.require(set(schema)=={'model'}, 'inference checkpoint contains model only, no projector/transport')
    weights=payload['model']
    shapes={'aggregator.0.weight':(128,), 'aggregator.0.bias':(128,),
        'aggregator.1.weight':(256,128),'aggregator.1.bias':(256,),
        'aggregator.4.weight':(5,256),'aggregator.4.bias':(5,)}
    c.require(all(name in weights and tuple(weights[name].shape)==shape and weights[name].dtype==torch.float32
                  for name,shape in shapes.items()) and
              not any(name.startswith(('stat_encoder.','stat_direct.','transport.','projector.')) for name in weights),
              'original header128 visit head, no Q4 statistical fusion or training-only branch')
    for key in ('model_config','vocabulary'):
        c.require(_checked(complete[key],guard).is_relative_to(home), 'own exact saved model/codec file')
    return complete,payload,codec,statistics,dict(passed=True,production_eligible=True,
        identity_sha256=c.digest(context),epoch=100,tensor_schema_sha256=digest,tensor_elements=elements,
        normalization_policy=NORMALIZATION,pre_numeric_reads=0,outer_test_numeric_reads=0,coordinates_refitted=False)


def _model_contract(model,*,require_cuda=True):
    device=next(model.parameters()).device
    c.require((not require_cuda or (device.type=='cuda' and torch.cuda.is_available())) and
              getattr(model,'ptt_readout',None)==READOUT and all(not child.training for child in model.modules()) and
              all(p.dtype==torch.float32 and p.device==device and not p.requires_grad and torch.isfinite(p).all()
                  for p in model.parameters()), 'all-eval frozen CUDA FP32 header128 fixed-BN model')


@dataclass
class LoadedFixedModel:
    model:object
    codec:dict
    statistics:dict
    classes:list
    completion_ref:dict
    snapshot_ref:dict
    context:dict
    verification:dict
    guard:object

    def predict_cached(self,reader,rows,*,split='validation',model_seal_ref=None,microbatch=2048):
        return predict_cached(self,reader,rows,split=split,model_seal_ref=model_seal_ref,microbatch=microbatch)


LoadedVisitModel=LoadedFixedModel


def load_inference(complete_ref,snapshot_ref,expected_context,guard=lambda:None,*,expected_classes,
                   purpose='production',closeout_ref=None):
    c.require(purpose=='production' and torch.cuda.is_available(), 'P3 complete CUDA inference only; no engineering fallback')
    complete,payload,codec,statistics,verification=_verified_payload(
        complete_ref,snapshot_ref,expected_context,list(expected_classes),guard)
    if closeout_ref is not None:
        closeout=read_ref(closeout_ref,guard)
        c.require(closeout.get('passed') is True and closeout.get('complete')==complete_ref,
                  'independent endpoint closeout binds this exact completion')
    model=build_visit_model(_checked(complete['model_config'],guard),_checked(complete['vocabulary'],guard),
                            graphs.build_graphs(),5)
    # Restore the implementation as well as its tensor keys.  Loading these
    # weights into an ordinary BN model would silently change train behavior.
    apply_fixed_statistics(model,statistics,freeze_affine=False)
    model.load_state_dict(payload['model'],strict=True);validate_fixed_statistics(model,statistics)
    model.eval();model.requires_grad_(False);_model_contract(model)
    return LoadedFixedModel(model,deepcopy(codec),deepcopy(statistics),list(expected_classes),
        deepcopy(complete_ref),deepcopy(snapshot_ref),deepcopy(expected_context),verification,guard)


def authorize_model_seal(model_seal_ref,guard=lambda:None):
    c.require(model_seal_ref is not None, 'all six new models must be sealed before validation')
    seal=read_ref(model_seal_ref,guard)
    c.require(seal.get('passed') is True and seal.get('schema')==MODEL_SEAL_SCHEMA and
              isinstance(seal.get('models'),dict) and set(seal['models'])==ROLE_KEYS,
              'complete predeclared six-model source-only barrier')
    for key,reference in seal['models'].items():
        complete=read_ref(reference,guard);context=complete['identity_context'];_context(context)
        c.require(_key(context)==key and complete.get('passed') is True and
                  complete.get('identity_sha256')==c.digest(context) and
                  complete.get('production_complete') is True and complete.get('physical_B_updates')==200 and
                  '100' in complete['snapshots'], 'every sealed role is a complete compatible B100 endpoint')
    return seal


def predict_cached(loaded,reader,rows,*,split='validation',model_seal_ref=None,microbatch=2048):
    c.require(isinstance(loaded,LoadedFixedModel) and split=='validation' and microbatch==2048,
              'only registered inner validation post; no test/pre input API')
    context=loaded.context;seal=authorize_model_seal(model_seal_ref,loaded.guard)
    c.require(seal['models'][_key(context)]==loaded.completion_ref and
              reader.scope['id']==context['scope_id'] and reader.inner_repeat==context['inner_repeat'] and
              reader.arm==context['arm'] and [r['session_id'] for r in reader.train]==context['train_ids'] and
              list(reader.scope['classes'])==loaded.classes, 'loaded endpoint matches role-owned reader and complete model seal')
    reader.set_phase('B');reader.set_validation_seal(model_seal_ref)
    rows=list(rows);ids=[r['session_id'] for r in rows]
    permitted={r['session_id'] for r in reader.validation}
    c.require(len(ids)==len(set(ids))==30 and set(ids)==permitted and not set(ids)&set(context['train_ids']),
              'complete exact thirty-parent inner validation, disjoint from statistical fit and training')
    model=loaded.model;_model_contract(model);validate_fixed_statistics(model,loaded.statistics)
    before={name:value.detach().clone() for name,value in model.state_dict().items()}
    try:
        view,ci,cv=reader.batch_rows(rows,'post',loaded.codec,split='validation')
        with torch.inference_mode():
            logits,_=forward_visits(model,view,ci,cv,len(rows),microbatch=2048,guard=loaded.guard)
            logits=logits.double();probabilities=logits.softmax(-1)
        c.require(tuple(logits.shape)==(30,5) and torch.isfinite(logits).all() and
                  torch.isfinite(probabilities).all() and
                  torch.allclose(probabilities.sum(1),probabilities.new_ones(30),atol=1e-12,rtol=1e-12),
                  'finite five-class probabilities in frozen coordinates')
        return dict(ids=ids,logits=logits,probabilities=probabilities,model_seal=model_seal_ref)
    finally:
        c.require(all(torch.equal(before[name],value) for name,value in model.state_dict().items()) and
                  all(p.grad is None for p in model.parameters()), 'inference preserves all parameters, fixed buffers, counters and gradients')
        validate_fixed_statistics(model,loaded.statistics)


def prediction_block(loaded,prediction,model_seal_ref):
    c.require(prediction.get('model_seal')==model_seal_ref, 'prediction made under this exact complete-model barrier')
    key=_key(loaded.context);method=key.split('-')[0]
    return dict(passed=True,scope_id=loaded.context['scope_id'],method=method,
        inner_repeat=loaded.context['inner_repeat'],classes=loaded.classes,complete=loaded.completion_ref,
        snapshot=loaded.snapshot_ref,model_seal=model_seal_ref,labels_read=False,
        rows=[dict(session_id=sid,logits=z,probabilities=p) for sid,z,p in
              zip(prediction['ids'],prediction['logits'].cpu().tolist(),prediction['probabilities'].cpu().tolist())],
        pre_numeric_reads=0,outer_test_numeric_reads=0)


def _prediction_roster(book,scope,inner):
    byid={row['session_id']:row for row in book['visits']}
    ids=[sid for sid in scope['train'] if byid[sid]['repetition']==inner]
    c.require(len(ids)==len(set(ids))==30, 'complete predeclared validation repetition')
    return ids


def score_saved_predictions(book,prediction_seal_ref,baseline_refs,clock,home):
    """Read sealed rows once, then score all four fixed methods together.

    ``baseline_refs`` has the same FS-i2/FP-i2 six keys and canonical unchanged
    Q3 old OOF references.  No prediction or training is performed here.
    """
    guard=clock.guard;guard();seal=read_ref(prediction_seal_ref,guard)
    c.require(seal.get('passed') is True and seal.get('schema')==PREDICTION_SEAL_SCHEMA and
              isinstance(seal.get('predictions'),dict) and set(seal['predictions'])==ROLE_KEYS and
              set(baseline_refs)==ROLE_KEYS, 'all six new predictions and six fixed old OOF controls before scoring')
    model_seal_ref=seal['model_seal'];models=authorize_model_seal(model_seal_ref,guard)['models']
    scope=next(s for s in book['scopes'] if s['id']=='S1-DOM-vless-1')
    classes=list(scope['classes']);c.require(len(classes)==5,'closed DOM five-class task')
    byid={row['session_id']:row for row in book['visits']}
    grouped={key:[] for key in ('ES','EP','FS','FP')};per_fold={};provenance={}
    # Validate every block and provenance before using the first class label.
    frozen={}
    for key in sorted(ROLE_KEYS):
        guard();method,inner_text=key.split('-i');inner=int(inner_text)
        expected_ids=_prediction_roster(book,scope,inner)
        block=read_ref(seal['predictions'][key],guard);complete=read_ref(models[key],guard)
        c.require(block.get('scope_id')==scope['id'] and block.get('method')==method and
                  block.get('inner_repeat')==inner and block.get('classes')==classes and
                  block.get('complete')==models[key] and block.get('snapshot')==complete['snapshots']['100'] and
                  block.get('model_seal')==model_seal_ref and block.get('labels_read',False) is False and
                  block.get('pre_numeric_reads',0)==block.get('outer_test_numeric_reads',0)==0,
                  'sealed new rows bind their exact fixed-BN role/model/class coordinates')
        old=read_ref(baseline_refs[key],guard)
        old_complete=read_ref(old['complete'],guard);old_context=old_complete['identity_context']
        c.require(old.get('scope')==scope['id'] and old.get('method')==OLD_METHOD[method] and
                  old.get('inner_repeat')==inner and old.get('classes')==classes and
                  old.get('recipe_id')=='Conservative-rate' and old.get('epoch')==100 and
                  old.get('snapshot')==old_complete['snapshots']['100'] and
                  old_context['scope_id']==scope['id'] and old_context['inner_repeat']==inner and
                  old_context['arm']==METHOD_ARM[method] and old_context['recipe']['id']=='Conservative-rate' and
                  old_context['seed']==20261112 and old_context['engineering_override'] is False and
                  set(old_context['train_ids'])==set(complete['identity_context']['train_ids']),
                  'exact authenticated old EMA-BN Conservative B100 prefix with matching training members')
        validate_predictions(block['rows'],expected_ids,classes);validate_predictions(old['rows'],expected_ids,classes)
        frozen[key]=(block,old)
        provenance[key]=dict(new=seal['predictions'][key],old=baseline_refs[key],model=models[key])
    for key,(block,old) in frozen.items():
        method,inner_text=key.split('-i');inner=int(inner_text)
        grouped[method].extend(block['rows']);grouped['ES' if method=='FS' else 'EP'].extend(old['rows'])
        per_fold[key]=_score_pair(old['rows'],block['rows'],scope,byid)
    for method,rows in grouped.items():
        c.require(len(rows)==len({r['session_id'] for r in rows})==90 and
                  {r['session_id'] for r in rows}==set(scope['train']), 'three held-out repetitions form ninety visits for every method')
    comparisons={
        'FS-ES':_score_pair(grouped['ES'],grouped['FS'],scope,byid),
        'FP-EP':_score_pair(grouped['EP'],grouped['FP'],scope,byid),
        'FP-FS':_score_pair(grouped['FS'],grouped['FP'],scope,byid),
    }
    # _score_pair uses generic old/fixed labels; retain those stable ledger
    # fields while exposing unambiguous scientific method names here.
    methods=dict(ES=comparisons['FS-ES']['metrics']['old_eval'],FS=comparisons['FS-ES']['metrics']['fixed_eval'],
                 EP=comparisons['FP-EP']['metrics']['old_eval'],FP=comparisons['FP-EP']['metrics']['fixed_eval'])
    interaction={name:comparisons['FP-EP']['delta'][name]-comparisons['FS-ES']['delta'][name]
                 for name in ('macro_F1','accuracy','CE','Brier')}
    result=dict(passed=True,schema='PTT-BN1-P3-source-evaluation-v1',model_seal=model_seal_ref,
        prediction_seal=prediction_seal_ref,baseline_refs=baseline_refs,provenance=provenance,
        scope_id=scope['id'],classes=classes,methods=methods,comparisons=comparisons,per_fold=per_fold,
        normalization_response_interaction=interaction,physical_validation_visits=90,
        distinct_contents=len({byid[sid]['content_id'] for sid in scope['train']}),
        logical_predictions=360,old_OOF_blocks_reused=6,new_prediction_blocks=6,
        all_scores_after_complete_prediction_seal=True,actual_outer_test_evaluated=False,
        pre_numeric_reads=0,outer_test_numeric_reads=0,statistical_significance_claim=False,
        no_business_pass_gate=True,not_used_for_model_selection=True,
        interpretation='fixed three-inner-fold source-only B100 comparison; not complete outer evaluation',
        activity_seconds=clock.activity())
    target=Path(home)/'scores.json';c.require(not c.fs(target).exists(),'new P3 score cannot overwrite any original result')
    reference=c.put(target,result)
    clock.event('bn1_p3_unified_scores_complete',prediction_seal=prediction_seal_ref,
                model_seal=model_seal_ref,physical_visits=90,contents=result['distinct_contents'],test_reads=0,pre_reads=0)
    return reference
