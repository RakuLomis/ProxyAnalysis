"""Isolated synthetic files/CPU tensors and mocked forwards, never traffic."""
from copy import deepcopy
import json
from pathlib import Path

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import numpy as np
import pytest
import torch
from torch import nn

from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.fit import _save_torch
from eval.proxytracer_ptt_full.pipeline import PipelineState,RECIPES
from . import evaluation as e


class Tiny(nn.Module):
    def __init__(self,classes=5):
        super().__init__()
        self.encoder=nn.Linear(2,128)
        self.aggregator=nn.Sequential(nn.LayerNorm(192),nn.Linear(192,256),nn.LeakyReLU(),
                                     nn.Dropout(.3),nn.Linear(256,classes))
        self.stat_encoder=nn.Sequential(nn.Linear(178,64),nn.LeakyReLU())
        self.stat_direct=nn.Linear(178,classes,bias=False)
        self.register_buffer('counter',torch.tensor(0))
        self.ptt_readout=e.READOUT


def artifacts(tmp_path,monkeypatch,*,inner=2):
    """Create authentic hashes for synthetic metadata, never production files."""
    monkeypatch.setattr(c,'ROOT',tmp_path);monkeypatch.setattr(c,'OUT',tmp_path/'out')
    home=c.OUT/'fit';home.mkdir(parents=True)
    def put(path,value):return c.put(path,value)
    ids=[f'p{j:03}' for j in range(60 if inner is not None else 90)]
    classes=[f'd{j}' for j in range(5)]
    codec=dict(train_post_ids=sorted(ids))
    scale=dict(schema='PTT-Q4-STAT178-post-scale-v1',schema_sha256=e.features.SCHEMA_SHA256,
        train_post_ids=sorted(ids),semantic_transforms='108 log1p; 70 identity',constant_scale=1.,
        nonconstant_floor=.001,mu=[0.]*178,scale=[1.]*178,fit_side='post',ddof=0,clipping=False)
    inventory=put(c.OUT/'inventory.json',dict(synthetic=True))
    raw,stats,events,counts={},{},{},{}
    for sid in ids:
        key=sid+'.post';folder=c.OUT/'inputs'/sid
        selected=put(folder/'selected.json',dict(synthetic=True));summary=put(folder/'summary.json',{})
        certificate=put(folder/'complete.json',dict(passed=True,session_id=sid,side='post',
            files=dict(selected=selected,summary=summary)))
        raw.update({key+'.complete':certificate,key+'.selected':selected,key+'.summary':summary})
        vector=put(folder/'raw.json',dict(synthetic=True))
        event=dict(path=f'not-opened/{sid}.parquet',sha256='a'*64)
        stats[key]=put(folder/'stat.json',dict(passed=True,session_id=sid,side='post',
            schema_sha256=e.features.SCHEMA_SHA256,inventory=inventory,source=dict(event,rows=3),
            numeric_event_rows=3,W6_exact_replay=True,positive_payload_only=True,raw=vector))
        events[key]=event;counts[key]=3
    refs=dict(raw_cache_refs=raw,stat_cache_refs=stats,stat_event_refs=events,stat_event_rows=counts,
        stat_schema_sha256=e.features.SCHEMA_SHA256,inventory=inventory,training_numeric_sides=['post'])
    pairs=[]
    for name in ('fit','model','trainer','reader'):
        path=tmp_path/f'eval/proxytracer_ptt_q4/{name}.py';path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text('# synthetic source\n')
        live=c.desc(path);archive=home/'source-snapshot'/live['path'];archive.parent.mkdir(parents=True,exist_ok=True)
        archive.write_bytes(path.read_bytes());pairs.append(dict(live=live,archived=c.desc(archive)))
    semantic=dict(files=[v['live'] for v in pairs],upstream_revision=c.REVISION,torch=str(torch.__version__),
        cuda=torch.version.cuda,pandas=pandas.__version__,pyarrow=pyarrow.__version__)
    source=put(home/'source-manifest.json',dict(passed=True,frozen_before_training=True,
        source_sha256=c.digest(semantic),semantic=semantic,files=pairs))
    context=dict(schema='PTT-Q4-B-identity-v1',scope_id='S1-DOM-vless-1',inner_repeat=inner,arm='Full-SUP',
        train_ids=ids,seed=13,recipe=deepcopy(RECIPES[0]),points=[40],engineering=False,step_limit=None,
        codec_sha256=c.digest(codec),stat_scale_sha256=c.digest(scale),source_sha256=c.digest(semantic),
        input_references=refs,initialization=None,model='PTT128-STAT64-direct178',microbatch=2048)
    count=40*(len(ids)//30);model=Tiny().eval().requires_grad_(False)
    snapshot=_save_torch(home/'snapshots/40.pt',dict(schema=e.SCHEMA,
        model={n:v.detach().clone() for n,v in model.state_dict().items()},codec=codec,stat_scale=scale,
        classes=classes,identity_context=context,identity_sha256=c.digest(context),epoch=40,
        completed_steps=count,pure_post_inference=True,contains_pre_values=False,contains_transport=False,
        engineering=False))
    config=put(home/'config.json',{});vocab=put(home/'vocab.json',{})
    value=dict(passed=True,schema='PTT-Q4-B-complete-v1',identity_context=context,
        identity_sha256=c.digest(context),source=source,codec=codec,stat_scale=scale,model_config=config,
        vocabulary=vocab,snapshots={'40':snapshot},physical_B_updates=count,physical_A_updates=0,
        production_complete=True,validation_reads=0,test_reads=0,pre_B_reads=0,
        step_audits=[dict(loss=.4,audit=dict(passed=True,phase='B',optimizer_steps=1,execution='two_pass',
            microbatch=2048,views=1)) for _ in range(count)])
    complete=put(home/'complete.json',value)
    return dict(complete=complete,snapshot=snapshot,context=context,classes=classes,value=value,model=model,
                codec=codec,scale=scale,home=home,put=put)


def test_strict_cpu_readback_and_tamper_detection(tmp_path,monkeypatch):
    data=artifacts(tmp_path,monkeypatch)
    checked=e.verify_endpoint(data['complete'],data['context'],snapshot_ref=data['snapshot'],
                              expected_classes=data['classes'])
    assert checked['production_eligible'] and checked['epoch']==40
    assert checked['pre_numeric_reads']==checked['heldout_numeric_reads']==0
    assert checked['original_event_parquet_decoded'] is False
    # These never-opened event paths intentionally do not exist.
    Path(tmp_path/data['value']['vocabulary']['path']).write_text('{"tamper":true}')
    with pytest.raises((RuntimeError,ValueError)):
        e.verify_endpoint(data['complete'],data['context'],snapshot_ref=data['snapshot'])


@pytest.mark.parametrize('mutation',('identity','epoch','head_shape','pre_flag','extra_tensor'))
def test_snapshot_rejects_wrong_identity_epoch_shape_or_pre(tmp_path,monkeypatch,mutation):
    data=artifacts(tmp_path,monkeypatch)
    path=tmp_path/data['snapshot']['path'];payload=torch.load(path,weights_only=True)
    if mutation=='identity':payload['identity_sha256']='0'*64
    if mutation=='epoch':payload['epoch']=20
    if mutation=='head_shape':payload['model']['stat_direct.weight']=torch.zeros(5,177)
    if mutation=='pre_flag':payload['contains_pre_values']=True
    if mutation=='extra_tensor':payload['pre']=torch.zeros(1)
    # Refresh both trusted synthetic references to verify semantic rejection,
    # rather than exercising only the already-covered byte hash rejection.
    from eval.proxytracer_ptt_full.fit import _tensor_schema
    payload['tensor_schema_sha256']=c.digest(_tensor_schema(payload));torch.save(payload,path)
    reference=c.desc(path);value=deepcopy(data['value']);value['snapshots']['40']=reference
    complete=data['put'](data['home']/'altered-complete.json',value)
    # Snapshot canonical owner remains the same directory.
    with pytest.raises(RuntimeError):e.verify_endpoint(complete,data['context'],snapshot_ref=reference)


def test_context_and_classes_cannot_be_substituted(tmp_path,monkeypatch):
    data=artifacts(tmp_path,monkeypatch)
    context=deepcopy(data['context']);context['train_ids'][0]='elsewhere'
    with pytest.raises(RuntimeError):e.verify_endpoint(data['complete'],context,snapshot_ref=data['snapshot'])
    with pytest.raises(RuntimeError):
        e.verify_endpoint(data['complete'],data['context'],snapshot_ref=data['snapshot'],
                          expected_classes=list(reversed(data['classes'])))


def test_loader_strict_state_and_frozen_interface_with_mocked_cuda(tmp_path,monkeypatch):
    data=artifacts(tmp_path,monkeypatch)
    monkeypatch.setattr(torch.cuda,'is_available',lambda:True)
    monkeypatch.setattr(e,'build_fusion_model',lambda *a,**kw:Tiny(5))
    monkeypatch.setattr(e.graphs,'build_graphs',lambda:{})
    real=e._model_contract
    monkeypatch.setattr(e,'_model_contract',lambda model:real(model,require_cuda=False))
    loaded=e.load_inference(data['complete'],data['snapshot'],data['context'],expected_classes=data['classes'])
    assert loaded.classes==data['classes'] and loaded.stat_scale==data['scale']
    assert all(not p.requires_grad for p in loaded.model.parameters())
    assert all(not module.training for module in loaded.model.modules())
    assert all(torch.equal(v,loaded.model.state_dict()[n]) for n,v in data['model'].state_dict().items())


class FakeReader:
    def __init__(self,loaded):
        self.scope=dict(id=loaded.context['scope_id'],classes=loaded.classes,test=['test0'])
        self.inner_repeat=loaded.context['inner_repeat'];self.arm=loaded.context['arm'];self.phase='B'
        self.train=[dict(session_id=s) for s in loaded.context['train_ids']]
        self.validation=[dict(session_id='v0'),dict(session_id='v1')]
        self.scale=deepcopy(loaded.stat_scale);self.calls=[]

    def fit_stat_scale(self):
        self.calls.append(('fit_scale','train','post'));return deepcopy(self.scale)

    def batch_rows(self,rows,side,codec,*,split,pipeline_state=None):
        assert side=='post';self.calls.append(('fields',split,side))
        return {},torch.arange(len(rows)),torch.arange(len(rows))

    def stats_rows(self,rows,side,scale,*,split):
        assert side=='post' and scale==self.scale;self.calls.append(('statistics',split,side))
        return torch.zeros(len(rows),178)


def loaded_fixture(inner=2):
    classes=[f'd{j}' for j in range(5)];scale=dict(a=1)
    context=dict(scope_id='S1-DOM-vless-1',inner_repeat=inner,arm='Full-SUP',train_ids=['p0','p1'],
                 microbatch=2048,stat_scale_sha256=c.digest(scale))
    model=Tiny().eval().requires_grad_(False)
    return e.LoadedFusionModel(model,{},scale,classes,dict(path='model.json',sha256='a'*64),
        dict(path='model.pt',sha256='b'*64),context,dict(production_eligible=True),'production',lambda:None)


def allow_mocked_cpu(monkeypatch):
    real=e._model_contract
    monkeypatch.setattr(e,'_model_contract',lambda model:real(model,require_cuda=False))
    def forward(model,view,ci,cv,n_visits,**kw):
        assert view['stat178'].shape==(n_visits,178)
        return torch.arange(n_visits*5,dtype=torch.float32).reshape(n_visits,5),torch.zeros(n_visits,192)
    monkeypatch.setattr(e,'forward_visits',forward)


def test_validation_replays_train_scale_before_post_query_and_preserves_state(monkeypatch):
    allow_mocked_cpu(monkeypatch);loaded=loaded_fixture();reader=FakeReader(loaded)
    before={n:v.clone() for n,v in loaded.model.state_dict().items()}
    value=loaded.predict_cached(reader,reader.validation)
    assert value['ids']==['v0','v1'] and value['logits'].dtype==torch.float64
    assert torch.allclose(value['probabilities'].sum(1),torch.ones(2,dtype=torch.float64))
    assert reader.calls==[('fit_scale','train','post'),('fields','validation','post'),('statistics','validation','post')]
    assert all(torch.equal(v,loaded.model.state_dict()[n]) for n,v in before.items())


def test_test_requires_real_seal_and_exact_registered_endpoint_before_reads(tmp_path,monkeypatch):
    monkeypatch.setattr(c,'ROOT',tmp_path);monkeypatch.setattr(c,'OUT',tmp_path/'out')
    allow_mocked_cpu(monkeypatch);loaded=loaded_fixture(inner=None);reader=FakeReader(loaded)
    rows=[dict(session_id='test0')]
    with pytest.raises(RuntimeError):loaded.predict_cached(reader,rows,split='test')
    assert not reader.calls
    artifact=c.put(c.OUT/'model.json',dict(synthetic=True));loaded.completion_ref=artifact
    pipeline=PipelineState.create(c.OUT/'pipeline',dict(scope_ids=[reader.scope['id']]),
        {'S':c.digest(loaded.context)},['S'])
    pipeline.register_model('S',c.digest(loaded.context),artifact)
    with pytest.raises(ValueError):loaded.predict_cached(reader,rows,split='test',pipeline_state=pipeline)
    assert not reader.calls
    pipeline.seal_models()
    result=loaded.predict_cached(reader,rows,split='test',pipeline_state=pipeline)
    assert result['ids']==['test0']
    assert reader.calls[0]==('fit_scale','train','post')


def test_bad_scale_or_training_member_never_opens_query(monkeypatch):
    allow_mocked_cpu(monkeypatch);loaded=loaded_fixture();reader=FakeReader(loaded)
    reader.scale=dict(a=2)
    with pytest.raises(RuntimeError):loaded.predict_cached(reader,reader.validation)
    assert reader.calls==[('fit_scale','train','post')]
    reader.calls.clear()
    with pytest.raises(RuntimeError):loaded.predict_cached(reader,[dict(session_id='p0')])
    assert not reader.calls


def test_mutating_inference_is_rejected(monkeypatch):
    allow_mocked_cpu(monkeypatch);loaded=loaded_fixture();reader=FakeReader(loaded)
    def mutate(model,*args,**kwargs):
        model.counter.add_(1)
        return torch.zeros(2,5),torch.zeros(2,192)
    monkeypatch.setattr(e,'forward_visits',mutate)
    with pytest.raises(RuntimeError):loaded.predict_cached(reader,reader.validation)
