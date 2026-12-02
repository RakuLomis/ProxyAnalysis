"""Synthetic frozen-forward tests; no traffic, old checkpoint or CUDA run."""
from copy import deepcopy
from collections import Counter

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch
from torch import nn
from torch.nn import functional as F
import pytest

from .diagnostic import (CONDITIONS,DIAGNOSTIC_SEED,configure_mode,forward_condition,
                         state_copy,unchanged,training_last_epoch,output_comparison)
from eval.proxytracer_ptt_full.aggregation import packet_visit_weights
from eval.proxytracer_ptt_full.full_model import SingletonSafeBatchNorm1d


class Tiny(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder=nn.Linear(4,4)
        self.bn=SingletonSafeBatchNorm1d(4)
        self.aggregator=nn.Sequential(nn.LayerNorm(4),nn.Linear(4,6),nn.ReLU(),nn.Dropout(.3),nn.Linear(6,2))
        self.bn.running_mean.copy_(torch.tensor([.4,-.7,.1,.6]))
        self.bn.running_var.copy_(torch.tensor([.7,1.1,.5,1.7]))

    def forward(self,value):
        h=self.bn(self.encoder(value))
        h=F.dropout(h,p=.4,training=self.training)
        return self.aggregator(h),h


class Reader:
    def __init__(self):
        self.train=[dict(session_id=f's{j}',content_id=f'u{j}',domain=f'd{j%2}') for j in range(6)]
        self.calls=[]
        self.x=torch.linspace(-2,3,72).reshape(18,4)

    def batch_rows(self,members,side,codec,*,split):
        assert side=='post' and split=='train'
        self.calls.append(([r['session_id'] for r in members],side,split))
        indices=[int(r['session_id'][1:]) for r in members]
        packet=torch.cat([torch.arange(j*3,j*3+3) for j in indices])
        connection=torch.arange(len(members)).repeat_interleave(3)
        parents=torch.arange(len(members))
        return {'field_values':{'h':self.x[packet]},'presence':torch.ones(len(packet),5)},connection,parents


def fixture():
    torch.manual_seed(123)
    model=Tiny().eval().requires_grad_(False)
    reader=Reader();codec={'train_post_ids':[r['session_id'] for r in reader.train]}
    batches=[{'indices':[0,1,2],'epoch':3,'batch':0},{'indices':[3,4,5],'epoch':3,'batch':1}]
    scope={'classes':['d0','d1'],'label':'domain'}
    byid={r['session_id']:r for r in reader.train}
    def forward(model,view,first,last):return model(view['field_values']['h'][first:last])
    return model,reader,codec,batches,scope,byid,forward


@pytest.mark.parametrize('condition',CONDITIONS)
def test_state_modes_include_functional_dropout(condition):
    model=Tiny().requires_grad_(False)
    configure_mode(model,condition)
    assert model.training==(condition in ('dropout_only','full_train_mode'))
    assert model.bn.training==(condition in ('bn_batch_only','full_train_mode'))
    assert model.aggregator[3].training==(condition in ('dropout_only','full_train_mode'))


@pytest.mark.parametrize('condition',CONDITIONS)
def test_frozen_condition_is_post_train_only_and_preserves_original(condition):
    model,reader,codec,batches,scope,byid,forward=fixture()
    old=state_copy(model);rng=torch.get_rng_state().clone()
    out=forward_condition(model,reader,codec,batches,scope,byid,condition,
                          packet_forward=forward,microbatch=4,require_cuda=False)
    assert unchanged(model,old) and torch.equal(rng,torch.get_rng_state())
    assert out['parameter_updates']==0 and out['training'] is False
    assert out['unadapted_visit_head_is_new_trained_model'] is False
    assert len(out['packet_head_rows'])==len(out['unadapted_visit_head_rows'])==6
    assert out['pre_reads']==out['heldout_reads']==0
    assert all(call[1:] == ('post','train') for call in reader.calls)
    assert all(p.grad is None for p in model.parameters())
    assert bool(out['clone_changed_buffers'])==(condition in ('bn_batch_only','full_train_mode'))
    assert out['representation_summary']['finite']


def test_extra_visit_head_does_not_change_packet_head_rng_stream():
    model,reader,codec,batches,scope,byid,forward=fixture()
    out=forward_condition(model,reader,codec,batches,scope,byid,'dropout_only',
                          packet_forward=forward,microbatch=4,require_cuda=False)
    clone=deepcopy(model);configure_mode(clone,'dropout_only')
    rows=[]
    with torch.random.fork_rng(devices=[]),torch.inference_mode():
        torch.manual_seed(DIAGNOSTIC_SEED)
        for entry in batches:
            members=[reader.train[index] for index in entry['indices']]
            view,ci,cv=reader.batch_rows(members,'post',codec,split='train')
            weights,_,_=packet_visit_weights(ci,cv,len(members));parent=cv[ci]
            ell=torch.zeros((len(members),2))
            for first in range(0,len(ci),4):
                last=min(first+4,len(ci));logits,_=forward(clone,view,first,last)
                ell.index_add_(0,parent[first:last],logits*weights[first:last,None])
            rows.extend(ell.double().tolist())
    assert rows==[r['logits'] for r in out['packet_head_rows']]


def test_reconstruct_last_epoch_covers_all_ninety_parents():
    rows=[dict(session_id=f'c{j}r{r}',content_id=f'c{j:02d}',protocol='vless',repetition=r)
          for j in range(30) for r in (2,3,4)]
    batches=training_last_epoch(rows,20261113,20)
    assert len(batches)==3 and all(b['epoch']==19 for b in batches)
    assert Counter(i for b in batches for i in b['indices'])==Counter(range(90))
    assert [rows[i]['content_id'] for i in batches[0]['indices']]==sorted({r['content_id'] for r in rows})


def test_output_comparison_aligns_by_parent_identity():
    scope={'classes':['a','b'],'label':'domain'}
    byid={'s0':{'domain':'a'},'s1':{'domain':'b'}}
    before=[dict(session_id='s0',logits=[2.,0.],probabilities=[.8,.2]),
            dict(session_id='s1',logits=[2.,0.],probabilities=[.8,.2])]
    after=[dict(session_id='s1',logits=[0.,2.],probabilities=[.2,.8]),
           dict(session_id='s0',logits=[2.,0.],probabilities=[.8,.2])]
    out=output_comparison(before,after,scope,byid)
    assert out['repaired']==1 and out['new_errors']==0 and out['class_changes']==1
    assert abs(out['mean_probability_TV']-.3)<1e-12


def test_forbidden_condition_and_trainable_weights_rejected():
    with pytest.raises(RuntimeError):configure_mode(Tiny().requires_grad_(False),'choose_best')
    with pytest.raises(RuntimeError):configure_mode(Tiny(),'eval')
