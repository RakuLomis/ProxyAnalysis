"""Synthetic CPU tensors / isolated metadata; no real checkpoint or traffic."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import numpy as np
import pytest
import torch
from torch import nn

from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.fit import _save_torch
from eval.proxytracer_ptt_bn1 import normalization as n
from . import evaluation as e


class Tiny(nn.Module):
    def __init__(self):
        super().__init__();embed=nn.Module()
        embed.field_to_key_map={f:f.replace('.','__') for f in n.NUMERICAL_FIELDS}
        embed.embedding_layers=nn.ModuleDict({embed.field_to_key_map[f]:nn.Sequential(nn.BatchNorm1d(1),nn.Linear(1,2))
                                              for f in n.NUMERICAL_FIELDS})
        self.shared_field_embedder=embed
        self.experts=nn.ModuleDict({name:nn.Module() for name in ('ip','tcp_core','tcp_options','tls_handshake','tls_record')})
        for module in self.experts.values():module.field_embedder=embed
        self.aggregator=nn.Sequential(nn.LayerNorm(128),nn.Linear(128,256),nn.LeakyReLU(),nn.Dropout(.3),nn.Linear(256,5))
        self.ptt_readout=e.READOUT


def statistics(ids,codec):
    return dict(schema=n.SCHEMA,passed=True,fit_side='post',train_post_ids=sorted(ids),codec_sha256=c.digest(codec),
        fields={field:dict(N=2,mu=.5,variance=1.,M2=2.,observed_rows=2,missing_zero_rows=0,
            fallback=False,eps=1e-5,gain=1/np.sqrt(1.+1e-5)) for field in n.NUMERICAL_FIELDS})


def prediction_rows(ids):
    p=torch.arange(5,dtype=torch.float64).softmax(-1).tolist()
    return [dict(session_id=sid,logits=[0.,1.,2.,3.,4.],probabilities=p) for sid in ids]


def completion(tmp_path,monkeypatch):
    monkeypatch.setattr(c,'ROOT',tmp_path);monkeypatch.setattr(c,'OUT',tmp_path/'out')
    ids=[f't{j:02}' for j in range(60)];codec={'train_post_ids':ids}
    home=c.OUT/'fit';codec_ref=c.put(home/'codec.json',codec)
    stats=statistics(ids,codec);stats_ref=c.put(home/'statistics.json',stats)
    context=dict(schema='PTT-BN1-P3-B-identity-v1',scope_id='S1-DOM-vless-1',inner_repeat=2,
        arm='Full-SUP',train_ids=ids,recipe={'id':'Conservative-rate'},seed=20261112,points=[100],phase='B',
        codec_sha256=c.digest(codec),statistics_sha256=c.digest(stats),source_sha256='a'*64)
    model=Tiny();n.apply_fixed_statistics(model,stats);model.eval().requires_grad_(False)
    snapshot=_save_torch(home/'snapshots/100.pt',dict(schema='typed_bn1_p3',kind='B-visit-snapshot',
        model={name:value.detach().clone() for name,value in model.state_dict().items()},codec=codec,
        codec_ref=codec_ref,statistics_ref=stats_ref,normalization_policy=n.SCHEMA,identity_context=context,
        identity_sha256=c.digest(context),epoch=100,completed_stage_b_steps=200,engineering_override=False,
        partial_epoch=False,pure_post_inference=True,contains_pre_values=False,contains_transport=False))
    cfg=c.put(home/'config.json',{});vocab=c.put(home/'vocab.json',{})
    classes=list('abcde')
    value=dict(passed=True,identity_context=context,identity_sha256=c.digest(context),classes=classes,
        snapshots={'100':snapshot},codec=codec_ref,statistics=stats_ref,model_config=cfg,vocabulary=vocab,
        production_complete=True,physical_A_updates=0,physical_B_updates=200)
    complete=c.put(home/'complete.json',value)
    monkeypatch.setattr(e,'_verify_completion',lambda ref,ctx,guard:deepcopy(value))
    return SimpleNamespace(context=context,complete=complete,snapshot=snapshot,value=value,
                           classes=classes,codec=codec,statistics=stats,model=model,home=home)


def test_payload_hash_class_shape_and_fixed_policy(tmp_path,monkeypatch):
    data=completion(tmp_path,monkeypatch)
    complete,payload,codec,stats,check=e._verified_payload(data.complete,data.snapshot,data.context,data.classes,lambda:None)
    assert check['production_eligible'] and check['epoch']==100 and codec==data.codec and stats==data.statistics
    assert tuple(payload['model']['aggregator.1.weight'].shape)==(256,128)
    with pytest.raises(RuntimeError):
        e._verified_payload(data.complete,data.snapshot,data.context,list(reversed(data.classes)),lambda:None)
    path=tmp_path/data.snapshot['path'];path.write_bytes(path.read_bytes()+b'changed')
    with pytest.raises(ValueError):e._verified_payload(data.complete,data.snapshot,data.context,data.classes,lambda:None)


def test_loader_reconstructs_fixed_implementation_without_fitting(tmp_path,monkeypatch):
    data=completion(tmp_path,monkeypatch)
    monkeypatch.setattr(torch.cuda,'is_available',lambda:True)
    monkeypatch.setattr(e,'build_visit_model',lambda *args,**kwargs:Tiny())
    monkeypatch.setattr(e.graphs,'build_graphs',lambda:{})
    real=e._model_contract;monkeypatch.setattr(e,'_model_contract',lambda model:real(model,require_cuda=False))
    loaded=e.load_inference(data.complete,data.snapshot,data.context,expected_classes=data.classes)
    assert all(not p.requires_grad for p in loaded.model.parameters())
    assert all(not module.training for module in loaded.model.modules())
    assert n.validate_fixed_statistics(loaded.model,data.statistics)['passed']
    assert all(torch.equal(v,loaded.model.state_dict()[name]) for name,v in data.model.state_dict().items())


def test_source_manifest_rejects_live_or_archive_drift(tmp_path,monkeypatch):
    monkeypatch.setattr(c,'ROOT',tmp_path);monkeypatch.setattr(c,'OUT',tmp_path/'out')
    live_path=tmp_path/'code.py';live_path.write_text('# source')
    archive_path=c.OUT/'archive/code.py';archive_path.parent.mkdir(parents=True);archive_path.write_bytes(live_path.read_bytes())
    live,archive=c.desc(live_path),c.desc(archive_path);semantic=dict(files=[live])
    source=c.put(c.OUT/'source.json',dict(passed=True,frozen_before_training=True,source_sha256=c.digest(semantic),
        semantic=semantic,files=[dict(live=live,archived=archive)]))
    e._verify_source({'source_manifest':source},{'source_sha256':c.digest(semantic)},lambda:None)
    archive_path.write_text('changed')
    with pytest.raises(ValueError):e._verify_source({'source_manifest':source},{'source_sha256':c.digest(semantic)},lambda:None)


def matrix(tmp_path,monkeypatch):
    monkeypatch.setattr(c,'ROOT',tmp_path);monkeypatch.setattr(c,'OUT',tmp_path/'out')
    classes=['developer.mozilla.org','wikipedia.org','c','d','e']
    visits=[dict(session_id=f'u{u:02}r{r}',content_id=f'u{u:02}',domain=classes[u//6],repetition=r)
            for u in range(30) for r in (2,3,4)]
    ids=[r['session_id'] for r in visits];byid={r['session_id']:r for r in visits}
    scope=dict(id='S1-DOM-vless-1',classes=classes,label='domain',train=ids,test=['outer-no-read'])
    contexts={};models={};baselines={}
    for key in sorted(e.ROLE_KEYS):
        method,number=key.split('-i');inner=int(number)
        train=[sid for sid in ids if byid[sid]['repetition']!=inner]
        context=dict(schema='PTT-BN1-P3-B-identity-v1',scope_id=scope['id'],inner_repeat=inner,
            arm=e.METHOD_ARM[method],train_ids=train,recipe=dict(id='Conservative-rate'),seed=20261112,
            points=[100],phase='B')
        snapshot=c.put(c.OUT/'new'/key/'100.json',dict(synthetic=True))
        models[key]=c.put(c.OUT/'new'/key/'complete.json',dict(passed=True,identity_context=context,
            identity_sha256=c.digest(context),production_complete=True,physical_B_updates=200,snapshots={'100':snapshot}))
        contexts[key]=context
        old_context=dict(scope_id=scope['id'],inner_repeat=inner,arm=context['arm'],train_ids=train,
            recipe={'id':'Conservative-rate'},seed=20261112,engineering_override=False)
        old_snapshot=c.put(c.OUT/'old'/key/'100.json',dict(synthetic=True))
        old_complete=c.put(c.OUT/'old'/key/'complete.json',dict(identity_context=old_context,snapshots={'100':old_snapshot}))
        val=[sid for sid in ids if byid[sid]['repetition']==inner]
        baselines[key]=c.put(c.OUT/'old'/key/'oof.json',dict(scope=scope['id'],method=e.OLD_METHOD[method],
            classes=classes,inner_repeat=inner,recipe_id='Conservative-rate',epoch=100,complete=old_complete,
            snapshot=old_snapshot,rows=prediction_rows(val)))
    seal=c.put(c.OUT/'models-sealed.json',dict(schema=e.MODEL_SEAL_SCHEMA,passed=True,models=models))
    return SimpleNamespace(book=dict(visits=visits,scopes=[scope]),scope=scope,models=models,contexts=contexts,
                           baselines=baselines,seal=seal,byid=byid)


def test_all_six_model_barrier_cannot_be_partial(tmp_path,monkeypatch):
    data=matrix(tmp_path,monkeypatch)
    assert set(e.authorize_model_seal(data.seal)['models'])==e.ROLE_KEYS
    partial=c.put(c.OUT/'partial.json',dict(schema=e.MODEL_SEAL_SCHEMA,passed=True,models=dict(list(data.models.items())[:5])))
    with pytest.raises(RuntimeError):e.authorize_model_seal(partial)


def test_prediction_is_post_only_and_seal_precedes_projection(tmp_path,monkeypatch):
    data=matrix(tmp_path,monkeypatch);context=data.contexts['FS-i2'];codec={'train_post_ids':sorted(context['train_ids'])}
    stats=statistics(context['train_ids'],codec);model=Tiny();n.apply_fixed_statistics(model,stats);model.eval().requires_grad_(False)
    snapshot=e.read_ref(data.models['FS-i2'])['snapshots']['100']
    loaded=e.LoadedFixedModel(model,codec,stats,data.scope['classes'],data.models['FS-i2'],snapshot,context,{},lambda:None)
    real=e._model_contract;monkeypatch.setattr(e,'_model_contract',lambda model:real(model,require_cuda=False))
    class Reader:
        scope=data.scope;inner_repeat=2;arm='Full-SUP'
        train=[data.byid[sid] for sid in context['train_ids']]
        validation=[row for row in data.book['visits'] if row['repetition']==2]
        def __init__(self):self.calls=[]
        def set_phase(self,phase):assert phase=='B';self.calls.append('phase');return self
        def set_validation_seal(self,ref):assert ref==data.seal;self.calls.append('seal')
        def batch_rows(self,rows,side,codec,*,split):
            assert side=='post' and split=='validation' and self.calls[-1]=='seal'
            self.calls.append('post');return {},torch.arange(30),torch.arange(30)
    reader=Reader()
    monkeypatch.setattr(e,'forward_visits',lambda *args,**kwargs:(torch.zeros(30,5),torch.zeros(30,128)))
    with pytest.raises(RuntimeError):loaded.predict_cached(reader,reader.validation)
    assert not reader.calls
    value=loaded.predict_cached(reader,reader.validation,model_seal_ref=data.seal)
    assert reader.calls==['phase','seal','post'] and value['logits'].dtype==torch.float64
    assert e.prediction_block(loaded,value,data.seal)['method']=='FS'
    with pytest.raises(RuntimeError):loaded.predict_cached(reader,reader.validation,split='test',model_seal_ref=data.seal)


class Clock:
    def guard(self):pass
    def activity(self):return 1.
    def event(self,*args,**kwargs):pass


def test_uniform_score_reuses_all_old_rows_after_complete_prediction_seal(tmp_path,monkeypatch):
    data=matrix(tmp_path,monkeypatch);predictions={}
    for key in sorted(e.ROLE_KEYS):
        context=data.contexts[key];method,number=key.split('-i');inner=int(number)
        val=[r['session_id'] for r in data.book['visits'] if r['repetition']==inner]
        predictions[key]=c.put(c.OUT/'predictions'/(key+'.json'),dict(passed=True,scope_id=data.scope['id'],
            method=method,inner_repeat=inner,classes=data.scope['classes'],complete=data.models[key],
            snapshot=e.read_ref(data.models[key])['snapshots']['100'],model_seal=data.seal,
            rows=prediction_rows(val),labels_read=False,pre_numeric_reads=0,outer_test_numeric_reads=0))
    seal=c.put(c.OUT/'predictions-sealed.json',dict(passed=True,schema=e.PREDICTION_SEAL_SCHEMA,
        model_seal=data.seal,predictions=predictions))
    result=e.score_saved_predictions(data.book,seal,data.baselines,Clock(),c.OUT/'score')
    score=e.read_ref(result)
    assert score['physical_validation_visits']==90 and score['distinct_contents']==30
    assert score['logical_predictions']==360 and score['old_OOF_blocks_reused']==6
    assert set(score['methods'])=={'ES','EP','FS','FP'}
    assert set(score['comparisons'])=={'FS-ES','FP-EP','FP-FS'}
    assert all(value==0 for value in score['normalization_response_interaction'].values())
    assert not score['actual_outer_test_evaluated'] and not score['statistical_significance_claim']
    for metric in score['methods'].values():assert sum(map(sum,metric['confusion']))==90
