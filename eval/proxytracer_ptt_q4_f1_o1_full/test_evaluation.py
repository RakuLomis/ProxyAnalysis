"""CPU synthetic LR schema/algebra and paired final-score checks only."""
from copy import deepcopy
import json
import pandas  # noqa: F401 -- Arrow must load before Torch on this host
import pyarrow  # noqa: F401
import numpy as np
import pytest
import torch
from . import evaluation as e


def payload():
    w=torch.arange(5*178,dtype=torch.float64).reshape(5,178)/1000
    w=w-w.mean(0,keepdim=True)
    return dict(state=dict(weight=w,bias=torch.tensor([-.2,-.1,0,.1,.2],dtype=torch.float64)),
        mu=torch.linspace(-1,1,178,dtype=torch.float64),scale=torch.linspace(.001,2,178,dtype=torch.float64))


def metadata():
    classes=['bing.com','developer.mozilla.org','github.com','wikipedia.org','youtube.com']
    ids=[f'synthetic-{i}' for i in range(90)]
    model=dict(path='synthetic/LR.pt',sha256='0'*64)
    role=dict(expected_train_ids=ids,scope_id=e.SCOPE,classes=classes)
    endpoint=dict(uid='S1-DOM-vless-1-final-STAT178-Post-LR',role_id=e.SCOPE,representation='STAT178',
        arm='Post-LR',seed=None,recipe_id='L3',lambda_x=.01,step=0,updates=0,model=model)
    context={k:v for k,v in endpoint.items() if k not in ('uid','model')}
    audit=dict(accepted=True,classes=5,dimensions=178,row_count=90,bias_regularized=False,
        penalty_convention='lambda*sum(weight^2)',lambda_x=.01,max_gradient=1e-8,
        objective_replay_error=0.,gradient_replay_error=0.,internally_refitted_scaler=False)
    meta=dict(passed=True,pure_post_inference=True,representation='STAT178',classes=classes,
        train_ids=ids,model=model,context=context,audit=audit)
    return meta,endpoint,role


def score_fixture():
    scope=dict(classes=['bing.com','developer.mozilla.org','github.com','wikipedia.org','youtube.com'],label='domain')
    old=[];new=[];byid={}
    for k,label in enumerate(scope['classes']):
        for j in range(10 if k==4 else 5):
            sid=f'synthetic-{k}-{j}';byid[sid]=dict(domain=label,content_id=sid,repetition=1)
            for rows,pred in ((old,k if not(k==1 and j==0) else 3),(new,k)):
                z=np.zeros(5);z[pred]=3.;p=np.exp(z-z.max());p/=p.sum()
                rows.append(dict(session_id=sid,logits=z.tolist(),probabilities=p.tolist()))
    return old,new,scope,byid


def test_lr_shape_and_algebra_without_hidden_fit():
    v=payload();before=deepcopy(v)
    z=torch.linspace(0,1,3*178,dtype=torch.float64).reshape(3,178)
    out=e._lr_logits(z,v,require_cuda=False)
    expected=((z-v['mu'])/v['scale'])@v['state']['weight'].T+v['state']['bias']
    torch.testing.assert_close(out,expected,atol=0,rtol=0)
    assert out.shape==(3,5)
    assert all(torch.equal(v[k],before[k]) for k in ('mu','scale'))
    assert all(torch.equal(v['state'][k],before['state'][k]) for k in ('weight','bias'))
    with pytest.raises(RuntimeError):e._lr_logits(z,v)


@pytest.mark.parametrize('change',[
    lambda p:p.update(inference=p.pop('state')),
    lambda p:p['state'].update(bias=torch.zeros(6,dtype=torch.float64)),
    lambda p:p['state'].update(weight=torch.zeros(178,5,dtype=torch.float64)),
    lambda p:p['state'].update(weight=p['state']['weight'].float()),
    lambda p:p.update(mu=torch.zeros(177,dtype=torch.float64)),
    lambda p:p.update(scale=torch.zeros(178,dtype=torch.float64)),
    lambda p:p['mu'].__setitem__(0,float('nan')),
    lambda p:p['state']['bias'].__setitem__(0,2.),
])
def test_invalid_lr_payload_rejected(change):
    v=payload();change(v)
    with pytest.raises(RuntimeError):e._validate_lr_payload(v)


def test_lr_metadata_fixed_policy_and_members():
    meta,endpoint,role=metadata()
    e._validate_lr_metadata(meta,endpoint,role)
    for part,key,value in [('context','lambda_x',.1),('audit','accepted',False),('audit','row_count',60),
        ('audit','bias_regularized',True),('audit','max_gradient',2e-5)]:
        bad=deepcopy(meta);bad[part][key]=value
        with pytest.raises(RuntimeError):e._validate_lr_metadata(bad,endpoint,role)
    bad=deepcopy(meta);bad['train_ids'][0]='forbidden-test'
    with pytest.raises(RuntimeError):e._validate_lr_metadata(bad,endpoint,role)


def test_fixed_domain_bootstrap_and_flips():
    old,new,scope,byid=score_fixture()
    result=e._pair(old,new,scope,byid)
    assert result['repaired']==1 and result['new_errors']==0 and result['changed']==1
    assert result['candidate']['confusion'][1][1]==5
    assert result['reference']['confusion'][1][3]==1
    assert result['candidate']['balanced_accuracy']==1.
    a=e._bootstrap(old,new,scope,byid,repetitions=20000)
    b=e._bootstrap(old,new,scope,byid,repetitions=20000)
    assert a==b and a['domain_stratum_counts']==[5,5,5,5,10]
    assert len(a['replicate_deltas'])==20000 and a['point']>0
    assert all(v>=-1e-15 for v in a['replicate_deltas'])
    assert a['interval'][0]<=a['point']<=a['interval'][1]
    assert a['conditional_on_fixed_models'] and not a['business_gate']
    z=e._bootstrap(new,new,scope,byid,repetitions=50)
    assert z['interval']==[0.,0.] and z['point']==0.


def test_bootstrap_cluster_roster_rejected():
    old,new,scope,byid=score_fixture()
    byid[new[1]['session_id']]['content_id']=byid[new[0]['session_id']]['content_id']
    with pytest.raises(RuntimeError):e._bootstrap(old,new,scope,byid,repetitions=2)


def test_cpu_synthetic_acceptance_json():
    value=e.synthetic_scoring_acceptance()
    assert value['passed'] and value['real_data_reads']==value['CUDA_calls']==value['optimizer_updates']==0
    assert json.loads(json.dumps(value))==value


def test_wrong_global_model_seal_rejected_before_numeric_load(monkeypatch):
    reference=dict(path=e.OUT.relative_to(e.ROOT).as_posix()+'/synthetic-seal.json',sha256='0'*64)
    monkeypatch.setattr(e,'read_ref',lambda ref:dict(passed=True,schema=e.MODEL_SCHEMA,models={'JS':{}}))
    with pytest.raises(RuntimeError):e.authorize_model_seal(reference)
