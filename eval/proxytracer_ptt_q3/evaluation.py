"""Authenticated CUDA visit-head inference; no pre or label input interface."""
from dataclasses import dataclass
from copy import deepcopy
import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch
from eval.proxytracer_ptt_full import common as c,graphs
from eval.proxytracer_ptt_full.pipeline import PipelineState,_checked
from .model import build_visit_model,forward_visits,READOUT


def read_ref(ref,guard=lambda:None):return c.read(_checked(ref,guard),ref['sha256'])


@dataclass
class LoadedVisitModel:
    model:object
    codec:dict
    classes:list
    completion_ref:dict
    snapshot_ref:dict
    context:dict
    verification:dict
    purpose:str
    guard:object

    def predict_cached(self,reader,rows,*,split='validation',pipeline_state=None,microbatch=2048):
        return predict_cached(self,reader,rows,split=split,pipeline_state=pipeline_state,microbatch=microbatch)


def load_inference(complete_ref,snapshot_ref,expected_context,guard=lambda:None,*,expected_classes,
                   purpose='production',closeout_ref=None):
    from .fit import verify_endpoint
    c.require(torch.cuda.is_available(),'Q3 model computations require CUDA')
    verification=verify_endpoint(complete_ref,expected_context,purpose=purpose,closeout_ref=closeout_ref,guard=guard)
    complete=read_ref(complete_ref,guard)
    c.require(snapshot_ref in complete['snapshots'].values() and complete['classes']==list(expected_classes),
              'exact registered snapshot and class order')
    payload=torch.load(c.fs(_checked(snapshot_ref,guard)),map_location='cpu',weights_only=True)
    c.require(payload['identity_context']==expected_context and payload['identity_sha256']==c.digest(expected_context)
              and payload['classes']==list(expected_classes),'bound Q3 snapshot identity')
    codec=read_ref(complete['codec'],guard)
    c.require(payload['codec']==codec and c.digest(codec)==expected_context['codec_sha256'],
              'saved training-post codec without any refit')
    model=build_visit_model(_checked(complete['model_config'],guard),_checked(complete['vocabulary'],guard),
                            graphs.build_graphs(),len(expected_classes))
    model.load_state_dict(payload['model'],strict=True);model.eval();model.requires_grad_(False)
    c.require(model.ptt_readout==READOUT and all(torch.isfinite(p).all() for p in model.parameters()),
              'finite frozen visit-head model')
    return LoadedVisitModel(model,deepcopy(codec),list(expected_classes),deepcopy(complete_ref),deepcopy(snapshot_ref),
                            deepcopy(expected_context),verification,purpose,guard)


def predict_cached(loaded,reader,rows,*,split='validation',pipeline_state=None,microbatch=2048):
    c.require(isinstance(loaded,LoadedVisitModel) and split in ('validation','test'),'explicit Q3 held-out prediction')
    c.require(reader.scope['id']==loaded.context['scope_id'] and reader.inner_repeat==loaded.context['inner_repeat']
              and reader.arm==loaded.context['arm'],'same model role and program')
    rows=list(rows);ids=[r['session_id'] for r in rows]
    permitted={r['session_id'] for r in reader.validation} if split=='validation' else set(reader.scope['test'])
    c.require(ids and len(set(ids))==len(ids) and set(ids)<=permitted and not set(ids)&set(loaded.context['train_ids']),
              'unique legal held-out parents')
    if split=='test':
        c.require(loaded.purpose=='production' and loaded.verification['production_eligible'] and
                  type(pipeline_state) is PipelineState,'actual production model barrier before test')
        pipeline_state.authorize('test_post')
        records=[read_ref(r,loaded.guard) for r in pipeline_state.models.values()]
        c.require(any(r['identity']==c.digest(loaded.context) and r['artifact']==loaded.completion_ref for r in records),
                  'loaded Q3 model occurs in the complete model roster')
    else:c.require(pipeline_state is None,'validation cannot borrow test capability')
    model=loaded.model
    c.require(all(not m.training for m in model.modules()) and all(not p.requires_grad for p in model.parameters()),
              'frozen complete eval mode')
    before={n:v.detach().clone() for n,v in model.named_buffers()}
    view,ci,cv=reader.batch_rows(rows,'post',loaded.codec,split=split,pipeline_state=pipeline_state)
    with torch.inference_mode():
        logits,_=forward_visits(model,view,ci,cv,len(rows),microbatch=microbatch,guard=loaded.guard)
        logits=logits.double();prob=logits.softmax(-1)
    c.require(torch.isfinite(logits).all() and torch.isfinite(prob).all() and
              torch.allclose(prob.sum(1),prob.new_ones(len(rows)),atol=1e-12,rtol=1e-12),'finite Q3 probabilities')
    c.require(all(torch.equal(before[n],v) for n,v in model.named_buffers()),'inference buffers unchanged')
    return dict(ids=ids,logits=logits,probabilities=prob)
