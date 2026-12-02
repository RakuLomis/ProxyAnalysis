"""Hash-bound Q4 fusion loading and post-only held-out inference.

Only the saved training-post codec and statistical scale are used.  The reader
independently replays that scale on its own training post before any query is
projected.  Test reads additionally require the actual complete-model barrier.
No label, pre, transport or optimizer input is accepted by the inference API.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

import pandas  # noqa: F401 -- certified native import order
import pyarrow  # noqa: F401
import numpy as np
import torch

from eval.proxytracer_ptt_full import common as c, graphs
from eval.proxytracer_ptt_full.endpoint import _tensor_schema
from eval.proxytracer_ptt_full.pipeline import PipelineState, RECIPES, _checked
from eval.proxytracer_baseline import features
from .model import build_fusion_model, forward_visits, READOUT
from .fit import SCHEMA


def read_ref(reference, guard=lambda:None):
    return c.read(_checked(reference,guard),reference['sha256'])


def _source(reference, expected_sha256, guard):
    value = read_ref(reference,guard)
    semantic = value.get('semantic',{})
    c.require(value.get('passed') is True and value.get('frozen_before_training') is True and
              value.get('source_sha256')==expected_sha256==c.digest(semantic) and
              semantic.get('upstream_revision')==c.REVISION and
              semantic.get('torch')==torch.__version__ and semantic.get('cuda')==torch.version.cuda and
              semantic.get('pandas')==pandas.__version__ and semantic.get('pyarrow')==pyarrow.__version__,
              'original Q4 source and unchanged dependency versions')
    files = semantic.get('files'); pairs = value.get('files')
    c.require(isinstance(files,list) and files and isinstance(pairs,list) and len(pairs)==len(files),
              'complete Q4 live/archive source roster')
    expected = {row['path']:row for row in files}
    c.require(len(expected)==len(files), 'unique original Q4 source files')
    required = {f'eval/proxytracer_ptt_q4/{name}.py' for name in ('fit','model','trainer','reader')}
    c.require(required<=set(expected), 'all actual Q4 fitting/model/trainer/reader source files frozen')
    seen = set()
    for pair in pairs:
        guard(); live,archived = pair['live'],pair['archived']
        c.require(live==expected.get(live['path']) and live['path'] not in seen and
                  live['sha256']==archived['sha256'], 'exact unique Q4 live/archive source pair')
        _checked(live,guard); _checked(archived,guard)
        seen.add(live['path'])
    c.require(seen==set(expected), 'no omitted Q4 source file')
    return value


def _context(context, purpose):
    c.require(purpose in ('production','engineering'), 'explicit Q4 loading purpose')
    c.require(isinstance(context,dict) and context.get('schema')=='PTT-Q4-B-identity-v1' and
              context.get('scope_id') in ('S1-DOM-vless-1','S1-URL-vless-1') and
              context.get('inner_repeat') in (None,2,3,4) and
              context.get('arm') in ('Full-SUP','Full-P') and context.get('recipe') in RECIPES and
              type(context.get('seed')) is int and context.get('microbatch')==2048 and
              context.get('model')=='PTT128-STAT64-direct178', 'registered Q4 fusion identity')
    ids = context.get('train_ids')
    c.require(isinstance(ids,list) and len(ids)==(90 if context['inner_repeat'] is None else 60) and
              len(ids)==len(set(ids)) and all(isinstance(s,str) and s for s in ids),
              'exact ordered sixty/ninety Q4 training parents')
    points = context.get('points')
    c.require(isinstance(points,list) and points and points==sorted(set(points)) and
              all(type(v) is int and v>0 for v in points) and type(context.get('engineering')) is bool,
              'positive ordered registered B snapshot selection')
    if purpose=='production':
        allowed = {20,50,100} if context['arm']=='Full-P' else {40,100,200}
        c.require(not context['engineering'] and context.get('step_limit') is None and set(points)<=allowed,
                  'engineering/truncated endpoint cannot qualify production')
    elif context['engineering']:
        c.require(type(context.get('step_limit')) is int and context['step_limit']>0,
                  'finite explicitly marked engineering B steps')
    c.require((context.get('initialization') is not None)==(context['arm']=='Full-P'),
              'paired fusion A only for Full-P, no borrowed source for supervised model')


def _coordinates(complete, context):
    codec,scale = complete.get('codec'),complete.get('stat_scale')
    ids = sorted(context['train_ids'])
    c.require(isinstance(codec,dict) and c.digest(codec)==context['codec_sha256'] and
              codec.get('train_post_ids')==ids, 'saved codec fitted only on current training post')
    c.require(isinstance(scale,dict) and c.digest(scale)==context['stat_scale_sha256'] and
              scale.get('schema')=='PTT-Q4-STAT178-post-scale-v1' and
              scale.get('schema_sha256')==features.SCHEMA_SHA256 and scale.get('train_post_ids')==ids and
              scale.get('semantic_transforms')=='108 log1p; 70 identity' and scale.get('fit_side')=='post' and
              scale.get('ddof')==0 and scale.get('clipping') is False and
              scale.get('constant_scale')==1. and scale.get('nonconstant_floor')==.001,
              'saved training-post STAT178 transformations and scale policy')
    mu,std = np.asarray(scale.get('mu'),dtype=np.float64),np.asarray(scale.get('scale'),dtype=np.float64)
    c.require(mu.shape==std.shape==(178,) and np.isfinite(mu).all() and np.isfinite(std).all() and (std>0).all(),
              'finite nonclipped positive saved statistical coordinates')
    return codec,scale


def _training_sources(complete, context, guard):
    """Authenticate consumed cached projections, without decoding raw events.

    The certified stat projection binds the original event hash, row count,
    inventory and exact-W6 replay.  Original parquet is not re-decoded or
    re-hashed on every model load; no new raw/pre/query observation is needed.
    """
    refs = context.get('input_references')
    c.require(isinstance(refs,dict) and refs==complete.get('input_references',refs) and
              refs.get('training_numeric_sides')==['post'] and
              refs.get('stat_schema_sha256')==features.SCHEMA_SHA256,
              'Q4 B contains training post sources only')
    fields,stats,events,counts = [refs.get(k) for k in
        ('raw_cache_refs','stat_cache_refs','stat_event_refs','stat_event_rows')]
    c.require(all(isinstance(v,dict) for v in (fields,stats,events,counts)), 'complete typed training source maps')
    ids = context['train_ids']; keys = {sid+'.post' for sid in ids}
    c.require(set(fields)=={sid+'.post.'+part for sid in ids for part in ('complete','selected','summary')} and
              set(stats)==set(events)==set(counts)==keys, 'all and only registered training-post source owners')
    _checked(refs['inventory'],guard)
    for sid in ids:
        guard(); key=sid+'.post'
        certificate = read_ref(fields[key+'.complete'],guard)
        c.require(certificate.get('passed') is True and certificate.get('session_id')==sid and
                  certificate.get('side')=='post' and
                  certificate['files']['selected']==fields[key+'.selected'] and
                  certificate['files']['summary']==fields[key+'.summary'], 'exact trained field source owner')
        _checked(fields[key+'.selected'],guard);_checked(fields[key+'.summary'],guard)
        stat = read_ref(stats[key],guard)
        event = events[key]
        c.require(isinstance(event,dict) and set(event)=={'path','sha256'} and
                  type(counts[key]) is int and counts[key]>0 and stat.get('passed') is True and
                  stat.get('session_id')==sid and stat.get('side')=='post' and
                  stat.get('schema_sha256')==features.SCHEMA_SHA256 and stat.get('inventory')==refs['inventory'] and
                  stat.get('source')==dict(event,rows=counts[key]) and
                  stat.get('numeric_event_rows')==counts[key] and stat.get('W6_exact_replay') is True and
                  stat.get('positive_payload_only') is True,
                  'certified training-post STAT178 projection and original event authority')
        # The raw vector's bytes are authenticated; values are not decoded here.
        _checked(stat['raw'],guard)
    return refs


def _initialization(context, guard, purpose):
    if context['arm']=='Full-SUP':return None
    accepted = read_ref(context['initialization'],guard)
    a = accepted.get('identity_context',{})
    c.require(accepted.get('passed') is True and accepted.get('schema')=='PTT-Q4-A-complete-v1' and
              accepted.get('identity_sha256')==c.digest(a) and a.get('schema')=='PTT-Q4-task-independent-A-v1' and
              a.get('train_ids')==context['train_ids'] and a.get('recipe')==context['recipe'] and
              a.get('seed')==context['seed'] and a.get('codec_sha256')==context['codec_sha256'] and
              a.get('stat_scale_sha256')==context['stat_scale_sha256'] and a.get('representation')==192 and
              a.get('epochs')==100 and a.get('temperature')==.2 and a.get('microbatch')==2048,
              'same-role/task-independent paired fusion A provenance')
    if purpose=='production':
        c.require(accepted.get('production_complete') is True and a.get('engineering') is False and
                  a.get('step_limit') is None and accepted.get('physical_A_updates')==100,
                  'only complete one-deployment A100 initializes production B')
    _source(accepted['source'],a['source_sha256'],guard)
    # Authenticate the old asset bytes without loading its training-only
    # projector or any raw pre observation into the inference model.
    _checked(accepted['asset'],guard)
    return context['initialization']


def _snapshot(complete, snapshot_ref, context, expected_classes, guard):
    snapshots = complete.get('snapshots')
    c.require(isinstance(snapshots,dict) and snapshots and snapshot_ref in snapshots.values(),
              'explicit snapshot from this exact Q4 completion')
    keys = [key for key,ref in snapshots.items() if ref==snapshot_ref]
    c.require(len(keys)==1 and keys[0].isdigit() and int(keys[0])>0, 'unique positive Q4 snapshot epoch')
    epoch = int(keys[0]); complete_home = (c.ROOT/complete['_verified_complete_ref']['path']).parent
    path = _checked(snapshot_ref,guard)
    c.require(path==complete_home/'snapshots'/(keys[0]+'.pt'), 'snapshot belongs to its own canonical fit namespace')
    payload = torch.load(c.fs(path),map_location='cpu',weights_only=True)
    c.require(set(payload)=={'schema','model','codec','stat_scale','classes','identity_context','identity_sha256',
                  'epoch','completed_steps','pure_post_inference','contains_pre_values','contains_transport',
                  'engineering','tensor_schema_sha256'} and
              payload.get('schema')==SCHEMA and payload.get('identity_context')==context and
              payload.get('identity_sha256')==c.digest(context) and payload.get('codec')==complete['codec'] and
              payload.get('stat_scale')==complete['stat_scale'] and type(payload.get('epoch')) is int and
              payload['epoch']==epoch and payload.get('completed_steps')==epoch*(len(context['train_ids'])//30) and
              payload['completed_steps']<=complete['physical_B_updates'] and
              payload.get('engineering')==context['engineering'] and payload.get('pure_post_inference') is True and
              payload.get('contains_pre_values') is False and payload.get('contains_transport') is False,
              'Q4 snapshot identity, epoch, complete training work and post-only contents')
    classes = payload.get('classes')
    c.require(isinstance(classes,list) and len(classes) in (5,30) and len(set(classes))==len(classes) and
              all(isinstance(v,str) and v for v in classes) and
              (expected_classes is None or classes==list(expected_classes)) and
              len(classes)==(5 if '-DOM-' in context['scope_id'] else 30), 'fixed ordered DOM5/URL30 class coordinates')
    schema,digest,elements = _tensor_schema(payload,guard)
    c.require(set(schema)=={'model'}, 'post-only model snapshot; no transport or pre tensor group')
    weights = payload['model']; k=len(classes)
    shapes = {'aggregator.0.weight':(192,), 'aggregator.0.bias':(192,),
        'aggregator.1.weight':(256,192),'aggregator.1.bias':(256,),
        'aggregator.4.weight':(k,256),'aggregator.4.bias':(k,),
        'stat_encoder.0.weight':(64,178),'stat_encoder.0.bias':(64,), 'stat_direct.weight':(k,178)}
    c.require(all(name in weights and tuple(weights[name].shape)==shape and weights[name].dtype==torch.float32
                  for name,shape in shapes.items()) and
              not any(name.startswith(('transport.','projector.','residual.')) for name in weights),
              'fusion192 hidden256 class head, STAT64 encoder and direct178 class path')
    return payload,dict(epoch=epoch,classes=classes,tensor_schema_sha256=digest,tensor_elements=elements)


def _verified_payload(complete_ref, snapshot_ref, expected_context, guard, *,
                      expected_classes=None, purpose='production', closeout_ref=None):
    guard();complete = read_ref(complete_ref,guard);context = complete.get('identity_context')
    _context(expected_context,purpose)
    c.require(context==expected_context and complete.get('schema')=='PTT-Q4-B-complete-v1' and
              complete.get('passed') is True and complete.get('identity_sha256')==c.digest(context),
              'authenticated Q4 B completion matches independently supplied expected identity')
    c.require(all(complete.get(key)==0 for key in ('physical_A_updates','validation_reads','test_reads','pre_B_reads')),
              'B is post-training-only without held-out observations')
    planned = max(context['points'])*(len(context['train_ids'])//30)
    expected_steps = context['step_limit'] if context['engineering'] else planned
    c.require(type(complete.get('physical_B_updates')) is int and complete['physical_B_updates']==expected_steps and
              complete.get('production_complete')==(not context['engineering']), 'complete declared Q4 B work')
    audits = complete.get('step_audits')
    c.require(isinstance(audits,list) and len(audits)==expected_steps and
              all(row.get('audit',{}).get('passed') is True and row['audit'].get('phase')=='B' and
                  row['audit'].get('optimizer_steps')==1 and row['audit'].get('execution')=='two_pass' and
                  row['audit'].get('microbatch')==2048 and row['audit'].get('views')==1 and
                  np.isfinite(row.get('loss',np.nan)) for row in audits),
              'finite original single-update B audit for every declared step')
    _source(complete['source'],context['source_sha256'],guard)
    _coordinates(complete,context);_training_sources(complete,context,guard)
    a_ref = _initialization(context,guard,purpose)
    for key in ('model_config','vocabulary'):
        path=_checked(complete[key],guard)
        c.require(path.is_relative_to((c.ROOT/complete_ref['path']).parent), 'own saved codec/model files')
    if purpose=='production':
        c.require(all(str(epoch) in complete['snapshots'] for epoch in context['points']),
                  'all predeclared production B candidate snapshots present')
    if snapshot_ref is None:
        snapshot_ref = complete['snapshots'][str(max(context['points']))]
    bound = dict(complete,_verified_complete_ref=complete_ref)
    payload,snapshot_verification = _snapshot(bound,snapshot_ref,context,expected_classes,guard)
    if closeout_ref is not None:
        closeout = read_ref(closeout_ref,guard)
        c.require(closeout.get('passed') is True and closeout.get('complete')==complete_ref,
                  'optional independent closeout belongs to this unchanged Q4 endpoint')
    verification = dict(passed=True,complete=deepcopy(complete_ref),snapshot=deepcopy(snapshot_ref),purpose=purpose,
        identity_sha256=c.digest(context),production_eligible=not context['engineering'],
        source=complete['source'],initialization=a_ref,training_source_numeric_sides=['post'],
        codec_refitted=False,scale_refitted=False,pre_numeric_reads=0,heldout_numeric_reads=0,
        original_event_parquet_decoded=False,**snapshot_verification)
    return complete,payload,verification


def verify_endpoint(complete_ref, expected_context, purpose='production', closeout_ref=None,
                    guard=lambda:None, *, snapshot_ref=None, expected_classes=None):
    """Independent CPU readback.  No forward, CUDA fallback, or dataset fit."""
    _,_,verification = _verified_payload(complete_ref,snapshot_ref,expected_context,guard,
        expected_classes=expected_classes,purpose=purpose,closeout_ref=closeout_ref)
    return verification


def _model_contract(model, *, require_cuda=True):
    device = next(model.parameters()).device
    c.require((not require_cuda or (device.type=='cuda' and torch.cuda.is_available())) and
              getattr(model,'ptt_readout',None)==READOUT and
              all(p.device==device and p.dtype==torch.float32 and not p.requires_grad and torch.isfinite(p).all()
                  for p in model.parameters()) and all(not child.training for child in model.modules()),
              'frozen all-eval finite Q4 CUDA FP32 fusion model')


@dataclass
class LoadedFusionModel:
    model: object
    codec: dict
    stat_scale: dict
    classes: list
    completion_ref: dict
    snapshot_ref: dict
    context: dict
    verification: dict
    purpose: str
    guard: object

    def predict_cached(self, reader, rows, *, split='validation', pipeline_state=None, microbatch=2048):
        return predict_cached(self,reader,rows,split=split,pipeline_state=pipeline_state,microbatch=microbatch)


LoadedVisitModel = LoadedFusionModel


def load_inference(complete_ref, snapshot_ref, expected_context, guard=lambda:None, *, expected_classes,
                   purpose='production', closeout_ref=None):
    c.require(torch.cuda.is_available(), 'Q4 inference requires CUDA without CPU fallback')
    complete,payload,verification = _verified_payload(complete_ref,snapshot_ref,expected_context,guard,
        expected_classes=expected_classes,purpose=purpose,closeout_ref=closeout_ref)
    model = build_fusion_model(_checked(complete['model_config'],guard),_checked(complete['vocabulary'],guard),
                              graphs.build_graphs(),len(expected_classes))
    model.load_state_dict(payload['model'],strict=True)
    model.eval();model.requires_grad_(False)
    _model_contract(model)
    return LoadedFusionModel(model,deepcopy(complete['codec']),deepcopy(complete['stat_scale']),
        list(expected_classes),deepcopy(complete_ref),deepcopy(snapshot_ref),deepcopy(expected_context),
        verification,purpose,guard)


def predict_cached(loaded, reader, rows, *, split='validation', pipeline_state=None, microbatch=2048):
    c.require(isinstance(loaded,LoadedFusionModel) and split in ('validation','test') and
              microbatch==loaded.context['microbatch']==2048, 'explicit held-out Q4 frozen inference partition')
    context=loaded.context
    c.require(reader.scope['id']==context['scope_id'] and reader.inner_repeat==context['inner_repeat'] and
              reader.arm==context['arm'] and reader.phase=='B' and
              [r['session_id'] for r in reader.train]==context['train_ids'] and
              list(reader.scope['classes'])==loaded.classes, 'exact model/reader role and training coordinates')
    rows=list(rows);ids=[r['session_id'] for r in rows]
    permitted = {r['session_id'] for r in reader.validation} if split=='validation' else set(reader.scope['test'])
    c.require(ids and len(ids)==len(set(ids)) and set(ids)<=permitted and not set(ids)&set(context['train_ids']),
              'unique registered held-out post parents, disjoint from training')
    loaded.guard()
    if split=='test':
        c.require(loaded.purpose=='production' and loaded.verification['production_eligible'] and
                  context['inner_repeat'] is None and type(pipeline_state) is PipelineState,
                  'actual final production model barrier before any test post projection')
        pipeline_state.authorize('test_post')
        records=[read_ref(reference,loaded.guard) for reference in pipeline_state.models.values()]
        c.require(any(row.get('identity')==c.digest(context) and row.get('artifact')==loaded.completion_ref
                      for row in records), 'this exact loaded endpoint occurs in sealed complete model roster')
    else:
        c.require(pipeline_state is None and context['inner_repeat'] in (2,3,4),
                  'inner validation cannot borrow an actual-test capability')
    model=loaded.model;_model_contract(model)
    # This call is training-post-only and occurs before any query projection.
    # No fit or update is based on the requested validation/test observations.
    replayed_scale=reader.fit_stat_scale()
    c.require(replayed_scale==loaded.stat_scale and c.digest(replayed_scale)==context['stat_scale_sha256'],
              'saved statistical scale independently matches current training post')
    before={name:value.detach().clone() for name,value in model.state_dict().items()}
    view,ci,cv=reader.batch_rows(rows,'post',loaded.codec,split=split,pipeline_state=pipeline_state)
    view=dict(view,stat178=reader.stats_rows(rows,'post',loaded.stat_scale,split=split))
    try:
        with torch.inference_mode():
            logits,_=forward_visits(model,view,ci,cv,len(rows),microbatch=microbatch,guard=loaded.guard)
            logits=logits.double();probabilities=logits.softmax(-1)
        c.require(tuple(logits.shape)==(len(rows),len(loaded.classes)) and torch.isfinite(logits).all() and
                  torch.isfinite(probabilities).all() and
                  torch.allclose(probabilities.sum(1),probabilities.new_ones(len(rows)),atol=1e-12,rtol=1e-12),
                  'finite normalized Q4 CUDA probabilities in saved class order')
        return dict(ids=ids,logits=logits,probabilities=probabilities)
    finally:
        c.require(all(torch.equal(before[name],value) for name,value in model.state_dict().items()) and
                  all(p.grad is None for p in model.parameters()),
                  'inference leaves all original parameters, BN buffers and gradients unchanged')
