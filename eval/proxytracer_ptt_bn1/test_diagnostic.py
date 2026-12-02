"""Synthetic frozen BN1 orchestration; no historical tensors or traffic."""
from copy import deepcopy
from types import SimpleNamespace
from pathlib import Path

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import numpy as np
import pytest
import torch
from torch import nn

from eval.proxytracer_ptt_full import common as c
from . import diagnostic as d
from . import normalization as n


class Tiny(nn.Module):
    def __init__(self):
        super().__init__()
        embed=nn.Module();embed.field_to_key_map={f:f.replace('.','__') for f in n.NUMERICAL_FIELDS}
        embed.embedding_layers=nn.ModuleDict({embed.field_to_key_map[f]:nn.Sequential(nn.BatchNorm1d(1),nn.Linear(1,2))
                                              for f in n.NUMERICAL_FIELDS})
        self.shared_field_embedder=embed
        self.experts=nn.ModuleDict({name:nn.Module() for name in ('ip','tcp_core','tcp_options','tls_handshake','tls_record')})
        for expert in self.experts.values():expert.field_embedder=embed
        self.aggregator=nn.Linear(1,5)


def stats(ids,codec):
    return dict(schema=n.SCHEMA,passed=True,fit_side='post',train_post_ids=sorted(ids),codec_sha256=c.digest(codec),
        fields={field:dict(N=8,mu=1.,variance=2.,M2=16.,observed_rows=6,missing_zero_rows=2,
            fallback=False,eps=1e-5,gain=1/np.sqrt(2+1e-5),unbiased_variance=16/7)
            for field in n.NUMERICAL_FIELDS})


def rows(ids,k=5,offset=0):
    result=[]
    for sid in ids:
        logits=np.arange(k,dtype=np.float64)+offset
        p=np.exp(logits-logits.max());p/=p.sum()
        result.append(dict(session_id=sid,logits=logits.tolist(),probabilities=p.tolist()))
    return result


def test_calibration_preserves_all_parameters_counters_and_aliases():
    torch.manual_seed(4);base=Tiny().eval().requires_grad_(False)
    before=d._state(base);clone=deepcopy(base);record=stats(['x'],{})
    n.apply_fixed_statistics(clone,record,freeze_affine=False)
    proof=d.calibration_proof(base,clone,record)
    assert proof['learned_parameters_exact'] and proof['gamma_beta_exact'] and proof['counters_exact']
    assert proof['independent_BN_objects']==17 and proof['counter_alias_paths_count']==102
    assert len(proof['fields'])==17 and d._unchanged(base,before)
    with torch.no_grad():clone.aggregator.bias.add_(1)
    with pytest.raises(RuntimeError):d.calibration_proof(base,clone,record)


def test_invalid_prediction_mass_or_member_identity_rejected():
    value=rows(['a','b']);assert d.validate_predictions(value,['b','a'],list('12345'))
    broken=deepcopy(value);broken[0]['probabilities'][0]+=.1
    with pytest.raises(RuntimeError):d.validate_predictions(broken,['a','b'],list('12345'))
    with pytest.raises(RuntimeError):d.validate_predictions(value,['a','c'],list('12345'))


def test_forward_uses_only_authorized_post_and_rejects_mutation():
    model=Tiny().eval().requires_grad_(False)
    class Reader:
        inner_repeat=2
        scope={'classes':list('12345')}
        train=[{'session_id':'a'},{'session_id':'b'}]
        validation=[{'session_id':'v'}]
        def batch_rows(self,members,side,codec,*,split):
            assert side=='post' and split in ('train','validation')
            return {},torch.arange(len(members)),torch.arange(len(members))
    reader=Reader()
    def forward(model,view,ci,cv,count,**kwargs):return torch.zeros(count,5),torch.zeros(count,128)
    result=d.forward_predictions(model,reader,{},reader.validation,'validation',lambda:None,
                                 require_cuda=False,forward=forward)
    assert [r['session_id'] for r in result]==['v']
    with pytest.raises(RuntimeError):
        d.forward_predictions(model,reader,{},[dict(session_id='outer')],'validation',lambda:None,
                              require_cuda=False,forward=forward)
    def mutate(model,view,ci,cv,count,**kwargs):
        model.shared_field_embedder.embedding_layers[next(iter(model.shared_field_embedder.embedding_layers))][0].num_batches_tracked.add_(1)
        return torch.zeros(count,5),torch.zeros(count,128)
    with pytest.raises(RuntimeError):
        d.forward_predictions(model,reader,{},reader.train,'train',lambda:None,require_cuda=False,forward=mutate)


class Clock:
    def __init__(self):self.calls=[]
    def guard(self):pass
    def activity(self):return 1.
    def progress(self,*args,**kwargs):self.calls.append(('progress',args,kwargs))
    def event(self,*args,**kwargs):self.calls.append(('event',args,kwargs))


def test_fixed_eight_model_matrix_seals_before_query_and_scores(tmp_path,monkeypatch):
    monkeypatch.setattr(c,'ROOT',tmp_path);monkeypatch.setattr(c,'OUT',tmp_path/'out')
    classes=[d.PAIR[0],d.PAIR[1],'c','d','e']
    visits=[dict(session_id=f'u{u:02}-r{r}',content_id=f'u{u:02}',domain=classes[u//6],repetition=r,protocol='vless')
            for u in range(30) for r in (2,3,4)]
    all_ids=[r['session_id'] for r in visits];byid={r['session_id']:r for r in visits}
    scope=dict(id='S1-DOM-vless-1',classes=classes,label='domain',train=all_ids,test=['outer-not-readable'])
    book=dict(visits=visits,scopes=[scope]);cases=[];sources={}
    for method in ('SV','PV'):
        for inner in (None,2,3,4):
            key=f'{method}-{inner}';folder=c.OUT/'old'/key
            ids=[sid for sid in all_ids if inner is None or byid[sid]['repetition']!=inner]
            codec=dict(train_post_ids=sorted(ids))
            snapshot=c.put(folder/'snapshot.json',dict(synthetic=True))
            context=dict(scope_id=scope['id'],arm='Full-SUP' if method=='SV' else 'Full-P',inner_repeat=inner,
                recipe=dict(id='Conservative-rate'),engineering_override=False,train_ids=ids,
                raw_cache_refs={sid+'.post.selected':dict(path='not-read/'+sid,sha256='a'*64) for sid in ids})
            complete=c.put(folder/'complete.json',dict(identity_context=context,snapshots={'100':snapshot}))
            closeout=c.put(folder/'closeout.json',dict(passed=True,complete=complete))
            case=dict(case=key,method=method,inner_repeat=inner,scope_id=scope['id'],
                complete=complete,closeout=closeout,snapshot=snapshot)
            if inner is not None:
                validation=[sid for sid in all_ids if byid[sid]['repetition']==inner]
                case['old_oof']=c.put(folder/'oof.json',dict(scope=scope['id'],method=method,classes=classes,
                    inner_repeat=inner,recipe_id='Conservative-rate',epoch=100,complete=complete,
                    snapshot=snapshot,rows=rows(validation)))
            cases.append(case)
            sources[complete['path']]=dict(model=Tiny().eval().requires_grad_(False),codec=codec,context=context)
    phase=[];home=c.OUT/'diagnostic'
    def reader_factory(context):
        train=[byid[sid] for sid in context['train_ids']]
        validation=[] if context['inner_repeat'] is None else [r for r in visits if r['repetition']==context['inner_repeat']]
        class Reader:
            def batch_rows(self,members,side,codec,*,split):
                assert side=='post' and split=='train'
                phase.append(('stat_projection',split))
                return {},None,None
        reader=Reader();reader.train=train;reader.validation=validation;reader.inner_repeat=context['inner_repeat'];reader.scope=scope
        return reader
    def loader(complete,snapshot,context,guard,**kwargs):
        saved=sources[complete['path']]
        assert saved['context']==context
        return SimpleNamespace(model=deepcopy(saved['model']),codec=deepcopy(saved['codec']))
    def compute(reader,codec,clock):
        assert not (home/'models-complete.json').exists()
        for row in reader.train:reader.batch_rows([row],'post',codec,split='train')
        return stats([r['session_id'] for r in reader.train],codec)
    api=SimpleNamespace(compute=compute,apply=n.apply_fixed_statistics,validate=n.validate_fixed_statistics,registry=n.batchnorm_registry)
    monkeypatch.setattr(d,'_normalization_api',lambda:api)
    def forward(model,reader,codec,members,split,guard):
        assert (home/'models-complete.json').exists()
        assert not (home/'predictions-complete.json').exists()
        if reader.inner_repeat is None:assert split=='train'
        phase.append(('prediction',split))
        return rows([r['session_id'] for r in members])
    monkeypatch.setattr(d,'forward_predictions',forward)
    original_score=d._score_pair
    def score(*args,**kwargs):
        assert (home/'predictions-complete.json').exists()
        phase.append(('score','sealed'));return original_score(*args,**kwargs)
    monkeypatch.setattr(d,'_score_pair',score)
    reference=d.run_diagnostic(book,Clock(),home,cases=cases,reader_factory=reader_factory,loader=loader)
    complete=c.read(tmp_path/reference['path'],reference['sha256'])
    assert complete['fixed_old_models']==8 and complete['unique_statistic_sets']==4
    assert complete['prediction_blocks']==28 and complete['prediction_rows']==1440
    assert complete['old_oof_reused']==6 and complete['new_forward_blocks']==22
    assert complete['pre_numeric_reads']==complete['outer_test_numeric_reads']==0
    assert phase.index(next(x for x in phase if x[0]=='prediction'))>max(i for i,x in enumerate(phase) if x[0]=='stat_projection')
    assert phase.index(next(x for x in phase if x[0]=='score'))>max(i for i,x in enumerate(phase) if x[0]=='prediction')
    score_file=c.read(tmp_path/complete['scores']['path'])
    assert score_file['inner_physical_validation_visits']==90 and score_file['inner_distinct_contents']==30
    assert not score_file['actual_outer_test_evaluated'] and not score_file['new_trained_model_evaluated']


def test_incomplete_or_cherry_picked_roster_cannot_start():
    with pytest.raises(RuntimeError):
        d.run_diagnostic({},Clock(),Path('unused'),cases=[],reader_factory=lambda ctx:None)
