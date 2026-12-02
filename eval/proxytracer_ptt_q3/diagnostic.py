"""Frozen training-post diagnosis of state and readout, never new training.

Four old, authenticated final models are evaluated at fixed parameters.  All
BN changes occur in disposable copies.  The experimental visit-head forward
is explicitly an unadapted-head diagnostic, not a new trained result.
"""
from __future__ import annotations

from copy import deepcopy
from collections import Counter
from pathlib import Path
from time import perf_counter
import gc

import pandas  # noqa: F401 -- preserve the supported native import order
import pyarrow  # noqa: F401
import numpy as np
import torch
from torch import nn

from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.aggregation import packet_visit_weights
from eval.proxytracer_ptt_full.full_model import canonical_batch
from eval.proxytracer_ptt_full.contract import EXPERT_FIELDS
from eval.proxytracer_ptt_full.pipeline import _checked
from eval.proxytracer_ptt_full.schedules import stage_b_schedule
from eval.proxytracer_ptt_q2.scoring import _rows_metrics


CONDITIONS = ('eval', 'dropout_only', 'bn_batch_only', 'full_train_mode')
DIAGNOSTIC_SEED = 2026111403


def configure_mode(model, condition):
    """Include functional dropout controlled by ancestor ``.training`` flags.

    Merely enabling nn.Dropout children would miss the experts' F.dropout.
    BatchNorm-only leaves every non-BN ancestor in evaluation mode instead.
    """
    c.require(condition in CONDITIONS, 'fixed four diagnostic state conditions')
    if condition in ('dropout_only', 'full_train_mode'):
        model.train()
    else:
        model.eval()
    for child in model.modules():
        if isinstance(child, nn.modules.batchnorm._BatchNorm):
            child.train(condition in ('bn_batch_only', 'full_train_mode'))
    c.require(all(not parameter.requires_grad for parameter in model.parameters()),
              'frozen parameters in all forward-only state conditions')


def state_copy(model):
    return {name: value.detach().cpu().clone() for name, value in model.state_dict().items()}


def unchanged(model, snapshot):
    current=model.state_dict()
    return current.keys()==snapshot.keys() and all(
        torch.equal(value.detach().cpu(),snapshot[name]) for name,value in current.items())


def _packet_forward(model, view, first, last):
    batch=canonical_batch(model,{name:value[first:last] for name,value in view['field_values'].items()},
                          view['presence'][first:last],ssl_mask=None)
    out=model(batch,return_packet_repr=True)
    return out[0],out[2]


def training_last_epoch(rows, seed, epoch):
    """Reconstruct the original complete epoch, not arbitrary sorted chunks."""
    schedule=stage_b_schedule(rows,seed+410000,epochs=epoch)
    batches=[entry for entry in schedule if entry['epoch']==epoch-1]
    exposed=[index for entry in batches for index in entry['indices']]
    c.require(len(batches)==3 and all(len(entry['indices'])==30 for entry in batches) and
              Counter(exposed)==Counter(range(len(rows))), 'exact ninety-parent final B epoch')
    return batches


def _metrics(rows,scope,byid):
    measured=_rows_metrics(rows,scope,byid)
    labels=np.asarray(measured.pop('labels'),dtype=np.int64)
    counts=np.bincount(labels,minlength=len(scope['classes']))
    c.require((counts>0).all(),'all closed classes present in diagnostic training roster')
    mass=1/(len(scope['classes'])*counts[labels])
    logits=np.asarray([row['logits'] for row in rows],dtype=np.float64)
    shifted=logits-logits.max(1,keepdims=True)
    logp=shifted-np.log(np.exp(shifted).sum(1,keepdims=True))
    measured['CE_class_equal']=float(-mass@logp[np.arange(len(labels)),labels])
    prediction=logits.argmax(1)
    measured['prediction_counts']={label:int((prediction==j).sum()) for j,label in enumerate(scope['classes'])}
    measured['recall_by_class']={label:float((prediction[labels==j]==j).mean())
                                  for j,label in enumerate(scope['classes'])}
    return measured


def _representation_summary(rows,scope,byid):
    h=np.asarray([row['representation'] for row in rows],dtype=np.float64)
    labels=np.asarray([scope['classes'].index(byid[row['session_id']][
        'content_id' if scope['label']=='url' else 'domain']) for row in rows])
    means=np.stack([h[labels==j].mean(0) for j in range(len(scope['classes']))])
    between=float(np.square(means-means.mean(0)).sum(1).mean())
    within=float(np.mean([np.square(h[labels==j]-means[j]).sum(1).mean()
                          for j in range(len(scope['classes']))]))
    return dict(dimensions=h.shape[1],finite=bool(np.isfinite(h).all()),
        class_equal_between_trace=between,class_equal_within_trace=within,
        class_equal_total_trace=between+within,
        mean_norm=float(np.linalg.norm(h,axis=1).mean()),
        between_within_ratio=between/(within+1e-12),not_mutual_information=True)


def forward_condition(base_model,reader,codec,batches,scope,byid,condition,*,seed=DIAGNOSTIC_SEED,
                      guard=lambda:None,microbatch=2048,packet_forward=None,require_cuda=True):
    """One disposable model and a complete fixed training epoch, no backward."""
    guard();original=state_copy(base_model)
    clone=deepcopy(base_model);clone.requires_grad_(False)
    configure_mode(clone,condition)
    device=next(clone.parameters()).device
    c.require(not require_cuda or device.type=='cuda','diagnostic model forward requires CUDA')
    packet_forward=packet_forward or _packet_forward
    devices=[device.index or 0] if device.type=='cuda' else []
    output_rows=[];visit_rows=[];representations=[];batch_audit=[]
    try:
        with torch.random.fork_rng(devices=devices),torch.inference_mode():
            torch.manual_seed(seed)
            for number,entry in enumerate(batches):
                guard()
                members=[reader.train[index] for index in entry['indices']]
                c.require(all(row['session_id'] in codec['train_post_ids'] for row in members),
                          'each diagnostic parent belongs to saved training-post coordinates')
                view,ci,cv=reader.batch_rows(members,'post',codec,split='train')
                coefficient,_,_=packet_visit_weights(ci,cv,len(members))
                parents=cv[ci];ell=h=None
                for first in range(0,len(ci),microbatch):
                    guard();last=min(len(ci),first+microbatch)
                    logits,representation=packet_forward(clone,view,first,last)
                    c.require(logits.shape[0]==representation.shape[0]==last-first and
                              torch.isfinite(logits).all() and torch.isfinite(representation).all(),
                              'finite packet outputs at fixed frozen weights')
                    if ell is None:
                        ell=logits.new_zeros((len(members),logits.shape[1]))
                        h=representation.new_zeros((len(members),representation.shape[1]))
                    weight=coefficient[first:last,None].to(representation.dtype)
                    ell.index_add_(0,parents[first:last],logits*weight)
                    h.index_add_(0,parents[first:last],representation*weight)
                # Isolate the extra unadapted head's dropout calls from the
                # canonical encoder/packet-head stream of the following batch.
                with torch.random.fork_rng(devices=devices):
                    torch.manual_seed(seed+100000+number)
                    visit_ell=clone.aggregator(h)
                c.require(torch.isfinite(visit_ell).all(),'finite unadapted visit-head diagnostic')
                for destination,values in ((output_rows,ell),(visit_rows,visit_ell)):
                    values=values.double();probabilities=values.softmax(1)
                    destination.extend(dict(session_id=row['session_id'],logits=x,probabilities=p)
                        for row,x,p in zip(members,values.cpu().tolist(),probabilities.cpu().tolist()))
                representations.extend(dict(session_id=row['session_id'],representation=value)
                    for row,value in zip(members,h.double().cpu().tolist()))
                batch_audit.append(dict(batch=entry['batch'],epoch=entry['epoch']+1,
                    parent_ids=[row['session_id'] for row in members],
                    domains=[row['domain'] for row in members],
                    packets=len(ci),connections=len(cv),microbatch=microbatch,
                    expert_presence_names=sorted(EXPERT_FIELDS),
                    expert_presence_counts=view['presence'].sum(0).double().cpu().tolist()))
        expected={row['session_id'] for row in reader.train}
        c.require(len(output_rows)==len(expected) and {row['session_id'] for row in output_rows}==expected,
                  'each registered training parent occurs exactly once')
        c.require(all(parameter.grad is None for parameter in clone.parameters()),'no backward or parameter gradients')
        parameters={name for name,_ in clone.named_parameters()}
        c.require(all(torch.equal(value.detach().cpu(),original[name]) for name,value in clone.state_dict().items()
                      if name in parameters),'clone parameters remain exactly fixed')
        changed=[name for name,value in clone.state_dict().items()
                 if name not in parameters and not torch.equal(value.detach().cpu(),original[name])]
        if condition in ('eval','dropout_only'):
            c.require(not changed,'BN buffers stay fixed in non-BN diagnostic conditions')
        result=dict(passed=True,condition=condition,seed=seed,training=False,new_model=False,
            gradients_computed=False,parameter_updates=0,original_state_unchanged=True,
            clone_parameters_unchanged=True,clone_changed_buffers=changed,
            read_split='registered final training post',pre_reads=0,heldout_reads=0,
            packet_head_metrics=_metrics(output_rows,scope,byid),
            unadapted_visit_head_metrics=_metrics(visit_rows,scope,byid),
            unadapted_visit_head_is_new_trained_model=False,
            packet_head_rows=output_rows,unadapted_visit_head_rows=visit_rows,
            representation_summary=_representation_summary(representations,scope,byid),
            representations=representations,batches=batch_audit)
        return result
    finally:
        c.require(unchanged(base_model,original),'original sealed-model state not altered by clone diagnostic')
        del clone
        gc.collect()
        if device.type=='cuda':torch.cuda.empty_cache()


def output_comparison(reference,candidate,scope,byid):
    old={row['session_id']:row for row in reference}
    c.require(len(old)==len(reference)==len(candidate) and
              set(old)=={row['session_id'] for row in candidate},'same diagnostic parents in comparison')
    tv=[];differences=[];changed=repaired=new_errors=0
    for row in candidate:
        before=old[row['session_id']]
        p0=np.asarray(before['probabilities']);p1=np.asarray(row['probabilities'])
        l0=np.asarray(before['logits']);l1=np.asarray(row['logits'])
        truth=scope['classes'].index(byid[row['session_id']][
            'content_id' if scope['label']=='url' else 'domain'])
        y0=int(p0.argmax());y1=int(p1.argmax())
        changed+=y0!=y1;repaired+=(y0!=truth and y1==truth);new_errors+=(y0==truth and y1!=truth)
        tv.append(float(np.abs(p1-p0).sum()/2))
        differences.append(float(np.linalg.norm((l1-l1.mean())-(l0-l0.mean()))))
    return dict(rows=len(candidate),class_changes=int(changed),repaired=int(repaired),new_errors=int(new_errors),
                mean_probability_TV=float(np.mean(tv)),max_probability_TV=float(max(tv)),
                mean_centered_logit_L2=float(np.mean(differences)),training_side_only=True)


def _read_ref(reference,guard):
    return c.read(_checked(reference,guard),reference['sha256'])


def _frozen_sources(book,guard):
    """Require the current source handoff before any old model is loaded."""
    active=c.OUT/'control/active-p0.json'
    p0=(_read_ref(c.read(active)['p0'],guard) if c.fs(active).exists()
        else c.read(c.OUT/'p0/complete.json'))
    c.require(p0['passed'] and p0['source_locked'],'accepted P0 source lock before diagnostic')
    source=_read_ref(p0['files']['sources'],guard)
    live={row['path']:row for row in source['files']}
    own=Path(__file__).relative_to(c.ROOT).as_posix()
    old_path=(c.OUT/'p0/old-results.json').relative_to(c.ROOT).as_posix()
    c.require(own in live and old_path in live,'frozen diagnostic source and old-result authority')
    for reference in live.values():_checked(reference,guard)
    inventory=_read_ref(p0['files']['inventory'],guard)
    c.require(c.digest(inventory)==c.digest(book),'same frozen registered diagnostic inventory')
    return _read_ref(live[old_path],guard),p0['files']['sources']


def run_diagnostic(book,clock,home):
    """Called only after the root's source freeze, before new real training."""
    started=perf_counter();home=Path(home)
    def guard():
        (clock.guard_engineering if hasattr(clock,'guard_engineering') else clock.guard)()
        if perf_counter()-started>=1800:
            raise TimeoutError('Q3 frozen training diagnostic thirty-minute local cap')
    guard()
    from .reader import VisitReader
    from eval.proxytracer_ptt_full.evaluation import load_inference
    old,source_ref=_frozen_sources(book,guard)
    byid={row['session_id']:row for row in book['visits']}
    cases=[]
    for version in ('Q1','Q2'):
        authority=_read_ref(old[version]['closeout'],guard)
        c.require(authority['passed'] and authority['status']=='complete','old completed source before diagnosis')
        for task in ('DOM','URL'):
            guard();case=f'{version}-{task}'
            module_ref=old[version]['modules'][task]
            c.require(authority['modules'][task]['complete']==module_ref,'old module follows completed source')
            module=_read_ref(module_ref,guard)
            complete_ref=module['final_model'];complete=_read_ref(complete_ref,guard)
            context=complete['identity_context'];scope=next(s for s in book['scopes'] if s['id']==module['scope'])
            arm='Full-SUP' if version=='Q1' else 'Full-P'
            c.require(context['scope_id']==scope['id'] and context['inner_repeat'] is None and
                      context['arm']==arm and context['train_ids']==scope['train'] and
                      context['engineering_override'] is False,'exact historical final training role')
            snapshot_epoch=complete['requested_stage_b_epochs']
            c.require(len(snapshot_epoch)==1,'single preselected final snapshot')
            closeout_ref=module['train_metrics']['closeout']
            c.require(module['train_metrics']['complete']==complete_ref,'existing training diagnostic binds final model')
            clock.event('q3_frozen_diagnostic_model',case=case,complete=complete_ref,side='post',split='train')
            loaded=load_inference(complete_ref,complete['snapshots'][str(snapshot_epoch[0])],context,guard,
                expected_classes=scope['classes'],purpose='production',closeout_ref=closeout_ref)
            reader=VisitReader(book,scope['id'],None,arm,clock)
            c.require([row['session_id'] for row in reader.train]==context['train_ids'],
                      'diagnostic reader shares original exact training order')
            batches=training_last_epoch(reader.train,context['seed'],snapshot_epoch[0])
            conditions={};condition_refs={}
            original=state_copy(loaded.model)
            for condition in CONDITIONS:
                guard()
                result=forward_condition(loaded.model,reader,loaded.codec,batches,scope,byid,condition,guard=guard)
                result.update(case=case,source_complete=complete_ref,source_snapshot=loaded.snapshot_ref,
                    source_closeout=closeout_ref,source_module=module_ref,
                    original_B_epoch=snapshot_epoch[0],source_identity_sha256=complete['identity_sha256'])
                condition_refs[condition]=c.put(home/case/(condition+'.json'),result)
                conditions[condition]=result
                clock.progress('Q3-frozen-diagnostic',case=case,condition=condition,parents=len(reader.train),
                    old_model_fixed=True,training=False,pre_reads=0,heldout_reads=0)
            c.require(unchanged(loaded.model,original),'all original parameters and buffers unchanged after all conditions')
            base=conditions['eval']['packet_head_rows']
            comparisons={condition:output_comparison(base,result['packet_head_rows'],scope,byid)
                         for condition,result in conditions.items()}
            visits={condition:output_comparison(result['packet_head_rows'],result['unadapted_visit_head_rows'],scope,byid)
                    for condition,result in conditions.items()}
            case_result=dict(passed=True,case=case,scope=scope['id'],complete=complete_ref,
                conditions=condition_refs,mode_changes_vs_eval=comparisons,
                unadapted_visit_head_vs_packet_head=visits,old_original_state_unchanged=True,
                metrics={condition:{key:result[key] for key in (
                    'packet_head_metrics','unadapted_visit_head_metrics','representation_summary','clone_changed_buffers')}
                    for condition,result in conditions.items()},not_used_for_model_selection=True)
            cases.append(c.put(home/case/'complete.json',case_result))
            del loaded,reader,conditions
            gc.collect();torch.cuda.empty_cache()
    result=dict(passed=True,cases=cases,old_final_models=4,conditions_per_model=4,
        training=False,optimizer_steps=0,original_models_unchanged=True,
        pre_reads=0,pre_numeric_reads=0,validation_reads=0,test_reads=0,unadapted_head_not_new_method=True,
        source_lock=source_ref,
        numerical_or_business_gate_for_new_structure=False,
        seconds=perf_counter()-started,activity_seconds=clock.activity())
    return c.put(home/'complete.json',result)


def main():
    from .runtime import activate
    clock=activate()
    try:
        clock.guard_engineering();c.numeric_runtime()
        book=c.read(c.OUT/'p0/inventory.json')
        print(run_diagnostic(book,clock,c.OUT/'diagnostic'),flush=True)
    finally:
        clock.closing=True;clock.seal_events()


if __name__=='__main__':main()
