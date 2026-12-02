"""Synthetic CPU checks only: no traffic, old checkpoint, new fit or CUDA run."""
from copy import deepcopy

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import numpy as np
import pytest
import torch
from torch import nn
from torch.nn import functional as F

from .diagnostic import (CONDITIONS,configure_mode,forward_condition,layout_invariance,
    state_copy,unchanged,training_last_epoch,common_training_comparison,margin_ledger,
    layer_geometry,sequential_batches,PAIR_LABELS)
from eval.proxytracer_ptt_full.full_model import SingletonSafeBatchNorm1d


class Tiny(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder=nn.Linear(4,4)
        self.bn=SingletonSafeBatchNorm1d(4)
        self.aggregator=nn.Sequential(nn.LayerNorm(4),nn.Linear(4,6),nn.LeakyReLU(),
                                     nn.Dropout(.3),nn.Linear(6,2))
        self.bn.running_mean.copy_(torch.tensor([.4,-.7,.1,.6]))
        self.bn.running_var.copy_(torch.tensor([.7,1.1,.5,1.7]))

    def encode(self,x):
        return F.dropout(self.bn(self.encoder(x)),p=.4,training=self.training)


class Reader:
    def __init__(self):
        self.train=[dict(session_id=f's{j}',content_id=f'u{j}',domain=PAIR_LABELS[j%2]) for j in range(6)]
        self.calls=[]
        self.x=torch.linspace(-2,3,72).reshape(18,4)

    def batch_rows(self,members,side,codec,*,split):
        assert side=='post' and split=='train'
        self.calls.append(([r['session_id'] for r in members],side,split))
        indices=[int(r['session_id'][1:]) for r in members]
        packet=torch.cat([torch.arange(j*3,j*3+3) for j in indices])
        return {'field_values':{'h':self.x[packet]},'presence':torch.ones(len(packet),5)},\
               torch.arange(len(members)).repeat_interleave(3),torch.arange(len(members))


def fixture():
    torch.manual_seed(123)
    model=Tiny().eval().requires_grad_(False);reader=Reader()
    codec={'train_post_ids':[r['session_id'] for r in reader.train]}
    batches=[dict(indices=[0,1,2],epoch=3,batch=0),dict(indices=[3,4,5],epoch=3,batch=1)]
    scope=dict(classes=list(PAIR_LABELS),label='domain')
    byid={r['session_id']:r for r in reader.train}
    return model,reader,codec,batches,scope,byid


def run(condition='eval',seed=101,layout=None):
    model,reader,codec,batches,scope,byid=fixture()
    output=forward_condition(model,reader,codec,layout or batches,scope,byid,condition,seed=seed,
        packet_encoder=lambda model,view,start,end:model.encode(view['field_values']['h'][start:end]),
        microbatch=4,require_cuda=False)
    return output,model,reader,scope,byid


@pytest.mark.parametrize('condition',CONDITIONS)
def test_modes_include_functional_encoder_and_independent_head(condition):
    model=Tiny().requires_grad_(False);configure_mode(model,condition)
    assert model.training==(condition in ('encoder_dropout','all_dropout','full_train'))
    assert model.aggregator.training==(condition in ('head_dropout','all_dropout','full_train'))
    assert model.aggregator[3].training==model.aggregator.training
    assert model.bn.training==(condition in ('bn_batch','full_train'))


@pytest.mark.parametrize('condition',CONDITIONS)
def test_frozen_forward_is_train_post_only_preserves_source_and_rng(condition):
    model,reader,codec,batches,scope,byid=fixture()
    before=state_copy(model);rng=torch.get_rng_state().clone()
    output=forward_condition(model,reader,codec,batches,scope,byid,condition,
        packet_encoder=lambda model,view,start,end:model.encode(view['field_values']['h'][start:end]),
        microbatch=4,require_cuda=False)
    assert unchanged(model,before) and torch.equal(rng,torch.get_rng_state())
    assert output['optimizer_steps']==output['backward_calls']==0
    assert output['pre_numeric_reads']==output['validation_numeric_reads']==output['test_numeric_reads']==0
    assert all(call[1:]==('post','train') for call in reader.calls)
    assert len(output['outputs'])==len(output['layers'])==len(output['margins'])==6
    assert bool(output['clone_changed_buffers'])==(condition in ('bn_batch','full_train'))
    assert all(p.grad is None for p in model.parameters())
    assert max(r['replay_abs_error'] for r in output['margins'])<1e-5


def test_dropout_modes_have_distinct_layer_effects():
    base,*_=run('eval')
    head,*_=run('head_dropout')
    encoder,*_=run('encoder_dropout')
    # Head-only cannot change encoder outputs; functional encoder dropout can.
    assert [r['pooled'] for r in base['layers']]==[r['pooled'] for r in head['layers']]
    assert [r['pooled'] for r in base['layers']]!=[r['pooled'] for r in encoder['layers']]
    assert [r['hidden'] for r in base['layers']]==[r['hidden'] for r in head['layers']]
    assert [r['output_input'] for r in base['layers']]!=[r['output_input'] for r in head['layers']]


def test_diagnostic_head_runs_once_without_extra_dropout_draws():
    result,model,reader,scope,byid=run('head_dropout',seed=777)
    cloned=deepcopy(model);configure_mode(cloned,'head_dropout')
    actual=[]
    from eval.proxytracer_ptt_full.aggregation import packet_visit_weights
    with torch.random.fork_rng(devices=[]),torch.inference_mode():
        torch.manual_seed(777)
        for ids in ([0,1,2],[3,4,5]):
            members=[reader.train[j] for j in ids]
            view,ci,cv=reader.batch_rows(members,'post',{'train_post_ids':[]},split='train')
            weights,_,_=packet_visit_weights(ci,cv,len(members));parents=cv[ci]
            h=torch.zeros((3,4))
            for start in range(0,len(ci),4):
                end=min(start+4,len(ci))
                h.index_add_(0,parents[start:end],cloned.encode(view['field_values']['h'][start:end])*weights[start:end,None])
            actual.extend(cloned.aggregator(h).double().tolist())
    assert actual==[r['logits'] for r in result['outputs']]


def test_eval_layout_invariant_aligns_id_and_detects_failure():
    base,_,_,scope,byid=run()
    permuted,_,_,_,_=run(layout=[dict(indices=[5,1,3],epoch=3,batch=0),dict(indices=[4,0,2],epoch=3,batch=1)])
    out=layout_invariance(base['outputs'],permuted['outputs'],scope,byid)
    assert out['passed']
    broken=deepcopy(permuted['outputs']);broken[0]['logits'][0]+=1
    assert not layout_invariance(base['outputs'],broken,scope,byid)['passed']


@pytest.mark.parametrize('repetitions',[(2,3,4),(2,4)])
def test_last_epoch_includes_exact_final_or_inner_training_parents(repetitions):
    rows=[dict(session_id=f'c{j}r{r}',content_id=f'c{j:02d}',protocol='vless',repetition=r)
          for j in range(30) for r in repetitions]
    batches=training_last_epoch(rows,1234,100)
    assert len(batches)==len(repetitions)
    assert sorted(i for b in batches for i in b['indices'])==list(range(len(rows)))
    assert all(b['epoch']==99 and len(b['indices'])==30 for b in batches)


def test_common_training_subset_no_extra_forward():
    result,_,_,scope,byid=run()
    inner=[r for r in result['outputs'] if r['session_id'] in ('s0','s1','s2','s3')]
    comparison=common_training_comparison(result['outputs'],list(reversed(inner)),scope,byid)
    assert comparison['parents']==4 and comparison['final_vs_inner']['mean_probability_TV']==0
    assert not comparison['isolates_seed_or_encoder_cause']


def test_margin_replay_rejects_changed_score_and_geometry_finite():
    result,model,_,scope,byid=run()
    assert result['geometry']['pooled']['pair']['centroid_squared_distance']>=0
    assert all(np.isfinite(v['between_within_ratio']) for v in result['geometry'].values())
    bad=deepcopy(result['outputs']);bad[0]['logits'][0]+=1
    with pytest.raises(RuntimeError):margin_ledger(bad,result['layers'],model,scope,byid)
    with pytest.raises(RuntimeError):
        configure_mode(Tiny(),'eval')
    with pytest.raises(RuntimeError):configure_mode(Tiny().requires_grad_(False),'select_best')


def test_reader_roster_and_cuda_contract_are_enforced_before_reads():
    model,reader,codec,batches,scope,byid=fixture()
    with pytest.raises(RuntimeError):
        forward_condition(model,reader,codec,batches,scope,byid,'eval',require_cuda=True)
    assert not reader.calls
    codec['train_post_ids'][-1]='not-a-training-parent'
    with pytest.raises(RuntimeError):
        forward_condition(model,reader,codec,batches,scope,byid,'eval',require_cuda=False)
    assert not reader.calls


def test_sequential_layout_preserves_every_member():
    values=sequential_batches(list(range(60)),100)
    assert [j for entry in values for j in entry['indices']]==list(range(60))
    assert len(values)==2 and all(entry['epoch']==99 for entry in values)
