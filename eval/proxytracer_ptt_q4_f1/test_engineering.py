"""CPU metadata/orchestration tests; real CUDA engineering is root-dispatched."""
from copy import deepcopy

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import pytest
import torch
from torch import nn

from eval.proxytracer_ptt_full import common as c
from . import engineering as e


class Clock:
    def __init__(self):self.calls=[];self.guards=0
    def guard(self):self.guards+=1
    def activity(self):return 1.
    def progress(self,*args,**kwargs):self.calls.append(('progress',args,kwargs))
    def event(self,*args,**kwargs):self.calls.append(('event',args,kwargs))


def test_role_requires_explicit_root_authenticated_statistic_reference():
    reference={'path':'statistics.json','sha256':'a'*64};role={'statistics':reference}
    assert e._role({'roles':{'2':role}})==role
    assert e._role({'2':role})==role
    with pytest.raises(RuntimeError):e._role({'2':{'statistics':{'path':'unknown'}}})


def test_json_boundary_refuses_tensor_nonfinite_and_overwrite(tmp_path,monkeypatch):
    monkeypatch.setattr(c,'ROOT',tmp_path);monkeypatch.setattr(c,'OUT',tmp_path/'out')
    path=c.OUT/'synthetic.json'
    with pytest.raises(TypeError):e._put(path,{'cuda_output':torch.ones(1)})
    assert not path.exists()
    with pytest.raises(ValueError):e._put(path,{'loss':float('nan')})
    assert not path.exists()
    ref=e._put(path,{'passed':True,'audit':{'updates':3}})
    assert c.read(tmp_path/ref['path'])['passed']
    with pytest.raises(RuntimeError):e._put(path,{'passed':False})


def test_timing_has_one_cold_two_warm_and_never_production(monkeypatch):
    complete=dict(passed=True,production_complete=False,physical_A_updates=3,step_seconds=[5.,3.,4.],
                  train_seconds=12.,seconds=18.)
    monkeypatch.setattr(e,'read_ref',lambda ref:deepcopy(complete))
    record=e.timing_record('A60','A',{'path':'a','sha256':'0'*64},{})
    assert record['cold_seconds']==5. and record['warm_seconds']==[3.,4.]
    assert record['warm_min_seconds']==3. and record['warm_max_seconds']==4.
    assert not record['reusable_for_production'] and record['physical_updates']==3
    complete['production_complete']=True
    with pytest.raises(RuntimeError):e.timing_record('A60','A',{}, {})
    complete['production_complete']=False;complete['step_seconds']=[5.,3.]
    with pytest.raises(RuntimeError):e.timing_record('A60','A',{}, {})
    complete['step_seconds']=[5.,3.,float('inf')]
    with pytest.raises(RuntimeError):e.timing_record('A60','A',{}, {})


def test_fixed_buffer_identification_does_not_count_parameter_alias_as_buffer():
    model=nn.Module();model.primary=nn.Linear(2,2);model.alias=model.primary
    model.register_buffer('counter',torch.tensor(0))
    before=e._state(model)
    with torch.no_grad():model.primary.weight.add_(.1)
    names={name for name,_ in model.named_parameters(remove_duplicate=False)}
    assert 'primary.weight' in names and 'alias.weight' in names
    assert all(torch.equal(value,before[name]) for name,value in model.state_dict().items() if name not in names)
    assert not e._unchanged(model,before)


def test_root_orchestration_is_finite_sequential_and_nonproduction(tmp_path,monkeypatch):
    monkeypatch.setattr(c,'ROOT',tmp_path);monkeypatch.setattr(c,'OUT',tmp_path/'out')
    monkeypatch.setattr(e,'ROOT',tmp_path);monkeypatch.setattr(e,'OUT',c.OUT)
    monkeypatch.setattr(e,'read_ref',lambda ref:c.read(tmp_path/ref['path'],ref['sha256']))
    calls=[]
    def synthetic(clock,home):
        calls.append('synthetic');return e._put(home/'complete.json',dict(passed=True))
    def real(clock,book,role,home):
        assert calls==['synthetic'];calls.append('real');return e._put(home/'complete.json',dict(passed=True))
    def timing(clock,book,role,home):
        assert calls==['synthetic','real'];calls.append('timing')
        return e._put(home/'complete.json',dict(passed=True,receipts={'A':{},'JS':{},'JP':{}},buckets=[]))
    monkeypatch.setattr(e,'synthetic_acceptance',synthetic);monkeypatch.setattr(e,'real_equivalence',real)
    monkeypatch.setattr(e,'time_assets',timing)
    clock=Clock();reference=e.run(clock,{}, {'roles':{'2':{'statistics':{'path':'stats','sha256':'b'*64}}}},c.OUT/'engineering')
    result=c.read(tmp_path/reference['path'])
    assert calls==['synthetic','real','timing'] and clock.guards>=4
    assert result['passed'] and not result['production_started'] and result['production_budget_pending']
    assert result['real_disposable_A_updates']==result['real_disposable_B_updates']==2
    assert result['timing_A_updates']==3 and result['timing_B_updates']==6
    assert result['heldout_numeric_reads']==result['outer_test_reads']==0


def test_failed_synthetic_cannot_reach_any_real_reader_or_update(tmp_path,monkeypatch):
    monkeypatch.setattr(c,'ROOT',tmp_path);monkeypatch.setattr(c,'OUT',tmp_path/'out')
    monkeypatch.setattr(e,'ROOT',tmp_path);monkeypatch.setattr(e,'OUT',c.OUT)
    monkeypatch.setattr(e,'read_ref',lambda ref:c.read(tmp_path/ref['path'],ref['sha256']))
    monkeypatch.setattr(e,'synthetic_acceptance',lambda clock,home:e._put(home/'failed.json',dict(passed=False)))
    def forbidden(*args,**kwargs):raise AssertionError('real observations must not start')
    monkeypatch.setattr(e,'real_equivalence',forbidden);monkeypatch.setattr(e,'time_assets',forbidden)
    with pytest.raises(RuntimeError):
        e.run(Clock(),{}, {'2':{'statistics':{'path':'stats','sha256':'b'*64}}},c.OUT/'engineering')
    assert not (c.OUT/'engineering/complete.json').exists()


def test_typed_readback_preserves_live_mode_and_rejects_production(monkeypatch):
    from . import fit
    model=nn.Linear(2,5).train();before=e._state(model)
    codec={'train_post_ids':['synthetic']};scale={'mu':[0.]};statistics={'synthetic':True}
    complete_ref={'path':'synthetic/complete.json','sha256':'1'*64}
    snapshot_ref={'path':'synthetic/snapshots/engineering-final.pt','sha256':'2'*64}
    complete=dict(statistics={'path':'statistics.json','sha256':'3'*64},
        model_config={'path':'cfg.yaml'},vocabulary={'path':'vocab.yaml'},snapshots={'engineering-final':snapshot_ref})
    payload=dict(model={name:value.detach().clone() for name,value in model.state_dict().items()},
                 codec=codec,stat_scale=scale,schema='typed_q4_f1')
    calls=[]
    def read_snapshot(reference,*,purpose,guard):
        guard();assert reference==complete_ref;calls.append(purpose)
        if purpose=='production':raise RuntimeError('engineering is not production')
        return complete,payload
    monkeypatch.setattr(fit,'read_snapshot',read_snapshot)
    monkeypatch.setattr(fit,'build_fixed_fusion_model',lambda *args,**kwargs:nn.Linear(2,5))
    monkeypatch.setattr(e,'read_ref',lambda ref:statistics)
    monkeypatch.setattr(e,'validate_fixed_statistics',lambda model,stats:dict(passed=True))
    monkeypatch.setattr(e.graphs,'build_graphs',lambda:{})
    def forward(model,view,ci,cv,count,**kwargs):return model(torch.zeros(count,2)),torch.zeros(count,192)
    monkeypatch.setattr(e,'forward_visits',forward)
    class Reader:
        train=[dict(session_id=f'c{j}r{r}',content_id=f'c{j:02}',protocol='vless',repetition=r)
               for j in range(30) for r in (3,4)]
        def set_phase(self,phase):assert phase=='B';return self
        def batch_rows(self,rows,side,codec,*,split):
            assert len(rows)==30 and side=='post' and split=='train'
            return {'stat178':torch.zeros(30,178)},torch.arange(30),torch.arange(30)
    result=e.typed_readback_acceptance(dict(model=model,codec=codec,stat_scale=scale),Reader(),
                                     complete_ref,Clock(),require_cuda=False)
    assert calls==['engineering','production'] and result['production_use_rejected']
    assert result['maximum_abs_logit_error']==0. and result['new_optimizer_steps']==0
    assert model.training and e._unchanged(model,before)
