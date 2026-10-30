"""WVI1 original-risk RF167 solver with an explicit training spectral design.

This wrapper never recomputes original Phi during fitting/audit.  Only certified
pure RBD1 numerical functions are executed; old controllers/readers are absent.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import threading
import types

import numpy as np
import torch
import torch.nn.functional as F

import common

POLICY=dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,newton_max_updates=32,
    original_gradient_max=1e-5,objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10)
SOURCE='eval/rff_branch_degradation_rbd1/solver.py'
STEP_SOURCE='eval/role_asymmetric_transfer_v1/solver_v4.py'
_BACKENDS={}
_LOCK=threading.Lock()


def require(value,message):
    if not bool(value):
        raise RuntimeError('WVI1 '+message)


def _source(cfg, relative, purpose):
    require(relative in (SOURCE,STEP_SOURCE),'only certified pure RF167 numerical sources')
    anchor=cfg['source_anchors'][relative]
    expected=anchor['sha256'] if isinstance(anchor,dict) else anchor
    path=Path(common.ROOT)/relative
    if callable(getattr(common,'old_file',None)):
        actual=common.old_file(path,purpose)
        require(common.sha(actual)==expected,'inherited source callback agrees with frozen digest')
        return Path(actual)
    require(common.sha(path)==expected,'certified source digest '+relative)
    return path


def backend(cfg):
    identity=tuple((key,json.dumps(cfg['source_anchors'][key],sort_keys=True)) for key in (SOURCE,STEP_SOURCE))
    with _LOCK:
        if identity in _BACKENDS:
            return _BACKENDS[identity]
        path=_source(cfg,SOURCE,'WVI1 certified RF167 explicit-design numerical source')
        text=common.fs(path).read_text(encoding='utf-8-sig')
        tree=ast.parse(text,filename=str(path))
        tree.body=[node for node in tree.body if not (isinstance(node,ast.ImportFrom) and node.module=='common')]
        namespace=dict(common.__dict__)
        def old_file(path,purpose='WVI1 certified local LBFGS step source'):
            relative=common.rel(path)
            return _source(cfg,relative,purpose)
        namespace.update(__name__='_wvi1_private_certified_rf167',__file__=str(path),
                         ROOT=common.ROOT,KAPPAS=(.25,1.,4.),old_file=old_file)
        exec(compile(ast.fix_missing_locations(tree),str(path),'exec'),namespace)
        require(namespace['POLICY']==POLICY,'unchanged original NR2 policy')
        result=types.SimpleNamespace(**namespace)
        require(result.coefficients(4.,1.,'RF167')==(.0025,.0025),'original two-block L2')
        _BACKENDS[identity]=result
        return result


def validate(data,phi):
    x,y,mass=data['x'],data['y'],data['mass']
    require(len(x) in (96,336,432) and x.shape==(len(x),167)
            and y.shape==mass.shape==(len(x),) and phi.shape==(len(x),64),
            'registered original source-risk explicit RF167 design')
    require(x.is_cuda and phi.is_cuda and mass.is_cuda and y.is_cuda
            and x.dtype==phi.dtype==mass.dtype==torch.float64 and y.dtype==torch.long,
            'CUDA64 explicit training design')
    require(bool(torch.isfinite(x).all()) and bool(torch.isfinite(phi).all())
            and bool(torch.isfinite(mass).all()) and bool((mass>0).all())
            and abs(float(mass.sum())-1)<1e-12,'finite original risk arrays')
    require(float((F.one_hot(y,6).to(mass.dtype).T@mass-1/6).abs().max())<1e-12,
            'unchanged equal six-class risk')


def independent_risk(state,data,phi):
    """Analytic loss/gradient plus a separately expressed autograd replay."""
    x,y,mass=data['x'],data['y'],data['mass']
    require(x.ndim==2 and x.shape[1]==167 and phi.shape==(len(x),64)
            and y.shape==mass.shape==(len(x),),'independent explicit-design dimensions')
    weight,bias=state['weight'],state['bias']
    require(weight.shape==(6,231) and bias.shape==(6,), 'original six-class parameters')
    expanded=torch.cat([x,phi],1)
    logits=expanded@weight.T+bias
    ce=(mass*(logits.logsumexp(1)-logits.gather(1,y[:,None]).squeeze(1))).sum()
    linear=.0025*weight[:,:167].square().sum()
    spectral=.0025*weight[:,167:].square().sum()
    objective=ce+linear+spectral
    residual=(logits.softmax(1)-F.one_hot(y,6).to(logits.dtype))*mass[:,None]
    gradient=torch.cat([residual.T@expanded+.005*weight,residual.sum(0)[:,None]],1)
    with torch.enable_grad():
        ww=weight.detach().clone().requires_grad_();bb=bias.detach().clone().requires_grad_()
        # Separate branches intentionally avoid sharing the analytic expanded
        # design expression or constructing a diagonal from regularizers.
        zz=x@ww[:,:167].T+phi@ww[:,167:].T+bb
        alternate=(F.cross_entropy(zz,y,reduction='none')*mass).sum()
        alternate=alternate+.0025*ww[:,:167].square().sum()+.0025*ww[:,167:].square().sum()
        gw,gb=torch.autograd.grad(alternate,(ww,bb));ag=torch.cat([gw,gb[:,None]],1)
    objective_error=abs(float(objective)-float(alternate.detach()))
    gradient_error=float((gradient-ag).abs().max())
    require(objective_error<1e-10 and gradient_error<1e-10, 'independent CE/L2 and gradient replay')
    require(bool(torch.isfinite(objective)) and bool(torch.isfinite(gradient).all()), 'finite original-coordinate risk')
    info=dict(objective=float(objective),data_CE=float(ce),linear_L2=float(linear),fourier_L2=float(spectral),
              spectral_L2=float(spectral),regularization=float(linear+spectral),max_gradient=float(gradient.abs().max()),
              objective_replay_error=objective_error,gradient_replay_error=gradient_error,
              lambda_x=.0025,lambda_F=.0025,bias_regularized=False,explicit_training_phi=True)
    return objective.detach(),gradient.detach(),info


def audit_explicit(state,data,phi,cfg):
    validate(data,phi)
    b=backend(cfg)
    _,raw,info=b.audit_rule('RF167',state,data,None,phi,4.,1.)
    _,independent,own=independent_risk(state,data,phi)
    difference=float((raw-independent).abs().max())
    objective_difference=abs(info['objective']-own['objective'])
    require(difference<1e-10 and objective_difference<1e-10,'certified/independent explicit risk agreement')
    require(info['max_gradient']<=1e-5 and info['objective_replay_error']<1e-10
            and info['gradient_replay_error']<1e-10, 'unchanged original precision acceptance')
    return dict(info,accepted=True,explicit_training_phi=True,
                independent_explicit_gradient_error=difference,
                independent_explicit_objective_error=objective_difference,
                independent_autograd_objective_error=own['objective_replay_error'],
                independent_autograd_gradient_error=own['gradient_replay_error'])


def signature(task,material,design,seed,data,phi,bundle,design_audit,cfg):
    """Bind actual modified design bytes, not only the unchanged x array."""
    require(design in ('O','W50','W0','T50'),'fixed WVI1 design')
    digest=hashlib.sha256()
    for key,value in [('x',data['x']),('y',data['y']),('mass',data['mass']),('mu',bundle['mu']),
                      ('scale',bundle['scale']),('training_phi',phi),
                      ('omega',bundle['basis']['seedmaps'][str(int(seed))]['omega'])]:
        digest.update(key.encode());digest.update(value.detach().cpu().contiguous().numpy().tobytes())
    metadata=dict(version='WVI1-explicit-F-v1',source_task_id=task['id'],material=material,design=design,
        seed=int(seed),alpha={'O':1.,'W50':.5,'W0':0.,'T50':None}[design],
        gamma_by_class=design_audit.get('gamma_by_class',{}),
        parent_members=data['members'],t=4.,kappa=1.,lambda_x=.0025,lambda_F=.0025,
        policy=POLICY,training_transform=design,inference_transform='original-Phi-post-only',
        source_anchors=cfg['source_anchors'])
    digest.update(json.dumps(metadata,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())
    return digest.hexdigest()


def fit_explicit(task,material,design,seed,data,phi,lr_state,cfg,context=None):
    common.guard()
    if callable(getattr(common,'admission',None)):
        common.admission()
    require(design in ('W50','W0','T50'),'only three new fitted WVI1 designs')
    require(task['kind']=='source' and set(task['train_contents']).isdisjoint(task['validation_contents']),
            'legal source task fit')
    validate(data,phi)
    require(len(data['x'])==432,'new fits only generated432-row original risks')
    require(lr_state['weight'].shape==(6,167) and lr_state['bias'].shape==(6,), 'same-material L warm start')
    context={} if context is None else dict(context)
    context.update(source_task_id=task['id'],material=material,design=design,seed=int(seed),
                   experiment='WVI1',explicit_training_phi=True,actual_H_reads=0,
                   source_query_pre_reads=0,target_U_training_numeric_reads=0)
    b=backend(cfg)
    with torch.enable_grad():
        state,log=b.fit_rule('RF167',data,lr_state,phi,4.,1.,context)
    accepted=audit_explicit(state,data,phi,cfg)
    require(log['accepted'] and log['lbfgs_updates']<=1024 and log['newton_updates']<=32
            and log['function_evaluations']<=20000,'unchanged finite NR2 solve budget')
    require(abs(log['objective']-accepted['objective'])<1e-10,'fit/audit consumes same actual design')
    log=dict(log,explicit_WVI1_replay=accepted,training_transform=design,
             inference_transform='original-Phi-post-only',generator_changed=False)
    return state,log,accepted
