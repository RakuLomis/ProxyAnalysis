"""Fixed hard-CE LR fitting and original-coordinate reference replay."""
from __future__ import annotations
from io import BytesIO
import hashlib
import time
import torch
import common as c
import convex_head as head
import bounded_hessian
import resource_runtime

POOL=None
CONTRACT_SHA=None
SEEDS=(2026110201,)

def configure(contract,execution):
    global POOL,CONTRACT_SHA
    c.science_authorized()
    c.require((contract['full_round_authorized'] is False or contract.get('execution_stage')=='source-full') and contract['actual_H_allowed'] is False
        and contract['source_query_pre_allowed'] is False and contract['target_U_training_numeric_allowed'] is False,
        'registered source-only science, no evaluation pre/H/targetU capability')
    inherited=c.read(c.OUT/'numerical-source-identity.json')
    for name,d in inherited['files'].items():
        c.require(execution['files'][name]==d['sha256'],'accepted numerical source exact identity '+name)
        c.checked(c.CODE/name,d['sha256'],'unchanged accepted pure numerical backend')
    numerical=head.configure(execution['files']['convex_head.py'])
    hessian=bounded_hessian.install(head,guard=c.guard)
    CONTRACT_SHA=c.sha(c.OUT/'contract.json')
    POOL=resource_runtime.BoundedPool(4,guard=c.guard,callback=lambda stage,**fields:c.progress(stage,**fields))
    return dict(passed=True,numerical=numerical,hessian=hessian,workers=4,streams=4,
        numerical_policy_changed=False,production_device='cuda.float64')

def fingerprint(data):
    h=hashlib.sha256()
    for name in ('x','y','mass'):
        a=data[name].detach().cpu().contiguous().numpy()
        h.update(name.encode());h.update(str((a.shape,str(a.dtype))).encode());h.update(a.tobytes())
    h.update(c.data_bytes(dict(tau=0.,lambda_x=.0025,bias_regularized=False)))
    return h.hexdigest()

def save(path,state):
    c.require(not c.fs(path).exists(),'accepted numeric output cannot be overwritten')
    stream=BytesIO();torch.save(state,stream);c.atomic(path,stream.getvalue())

def fit(scope,arm,data,coordinates,reference=None):
    c.guard();c.science_authorized();started=time.perf_counter()
    c.require(c.sha(c.OUT/'contract.json')==CONTRACT_SHA,'unchanged pilot science contract')
    c.require(scope['level']==scope['kind']=='source' and data['x'].is_cuda
        and data['x'].dtype==torch.float64 and data['x'].shape[1]==167,'source CUDA64 fixed167 risk')
    c.require(abs(float(data['mass'].sum())-1.)<1e-12,'weighted CE is sum, mass1')
    fp=fingerprint(data);empty=data['x'].new_empty((len(data['x']),0))
    directory=c.OUT/'pilot/scopes'/scope['id']/'models';stem=directory/arm
    c.ensure_directory(directory)
    side=stem.with_suffix('.json');marker=directory/(arm+'.complete.json')
    c.require(not c.fs(marker).exists() and not c.fs(side).exists(),'new pilot endpoint, no silent recovery/overwrite')
    reused=reference is not None
    if reused:
        state=reference['state'];origin=reference['metadata'];path=c.ROOT/origin['path']
        c.checked(path,origin['sha256'],'authenticated same-risk reference parameter')
        audit=head.audit(state,data['x'],data['y'],data['mass'],empty,.0025)
        expected=float(origin.get('expected_objective',audit['objective']))
        if 'risk_fingerprint' in origin:c.require(origin['risk_fingerprint']==fp,'reference original hard risk fingerprint')
        c.require(abs(audit['objective']-expected)<1e-10,'independent original-risk objective before reuse')
        optimizer=origin.get('historical_optimizer',dict(seconds=0,accepted=True,reused_parameter=True))
    else:
        state,optimizer=head.fit(data['x'],data['y'],data['mass'],empty,.0025,guard=c.guard,
            progress=lambda stage,**kw:c.progress(stage,scope_id=scope['id'],arm=arm,**kw))
        audit=head.audit(state,data['x'],data['y'],data['mass'],empty,.0025)
        expected=float(optimizer['objective']);c.require(abs(audit['objective']-expected)<1e-10,'new LR objective independent replay')
        state=dict(state,mu=coordinates['mu'],scale=coordinates['scale'])
        path=directory/(arm+'.pt');save(path,state);origin=None
    for k in ('mu','scale'):
        if k in state:c.require(torch.equal(state[k],coordinates[k]),'exact original role '+k)
    metadata=dict(passed=True,accepted=True,scope_id=scope['id'],arm=arm,rows=len(data['x']),
        risk_fingerprint=fp,risk_audit=audit,expected_objective=expected,optimizer=optimizer,
        lambda_x=.0025,t=4.,tau=0,bias_regularized=False,new_fit=not reused,reused=reused,
        new_baseline_fit=(not reused and arm in ('S','Raw','K00P','K00G')),
        parameter_path=c.rel(path),sha256=c.sha(path),origin=origin,contract_sha256=CONTRACT_SHA,
        source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    c.immutable(side,metadata)
    c.seal(marker,[path,side,c.OUT/'contract.json'],scope_id=scope['id'],arm=arm,
        risk_fingerprint=fp,contract_sha256=CONTRACT_SHA,H_reads=0)
    return dict(scope_id=scope['id'],arm=arm,accepted=True,path=c.rel(path),sha256=c.sha(path),
        metadata_path=c.rel(side),metadata_sha256=c.sha(side),complete_path=c.rel(marker),
        risk_fingerprint=fp,risk_audit=audit,new_fit=not reused,reused=reused,
        new_baseline_fit=metadata['new_baseline_fit'],optimizer_seconds=float(optimizer.get('seconds',0)) if not reused else 0.,
        total_seconds=time.perf_counter()-started)

def close():return POOL.close() if POOL else dict(passed=True,initialized=False)
