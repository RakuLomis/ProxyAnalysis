"""TRC1 same-target t=4 CUDA64 LR, using only sealed numerical definitions.

The NR2 forward solver and its local installed-LBFGS AST adapter are unchanged.
No legacy common, experiment runner, fit-log writer, or data reader is imported.
All outputs are returned to the new coordinator for its own immutable sealing.
"""
from __future__ import annotations

import ast
from collections import Counter
import hashlib
import inspect
from pathlib import Path
import textwrap
import threading
import time
from types import SimpleNamespace
import types

import numpy as np
import torch
import torch.nn.functional as F
import torch.optim.lbfgs as installed

import common as c

POLICY = dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,
    newton_max_updates=32,original_gradient_max=1e-5,
    objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10)
_BACKEND = None
_LOCK = threading.RLock()
_SOURCES = {}
_FUNCTIONS = {}
_STATS = {}


def _expected(path):
    name = c.rel(path)
    expected = getattr(c,'_ASSETS',{}).get(name)
    if expected is None:
        cfg = c.read_json(c.OLD/'manifests/contract.json')
        expected = cfg.get('source_sha256',{}).get(name,cfg.get('fixed',{}).get(name))
    c.require(isinstance(expected,str) and len(expected)==64,
              'Student numerical source lacks an authorized SHA: '+name)
    return expected


def _definitions(folder,filename,names,namespace,constants=()):
    path = c.ROOT/'eval'/folder/filename
    expected = _expected(path)
    c.checked(path,expected,'TRC1-student-numerical-source')
    payload = path.read_bytes()
    c.require(hashlib.sha256(payload).hexdigest()==expected,
              'Student source changed before AST compilation: '+c.rel(path))
    tree = ast.parse(payload.decode('utf-8-sig'),filename=str(path))
    wanted,allowed,found,body = set(names),set(constants),set(),[]
    for node in tree.body:
        if isinstance(node,ast.FunctionDef) and node.name in wanted:
            body.append(node);found.add(node.name)
        elif isinstance(node,ast.Assign):
            targets = [v.id for v in node.targets if isinstance(v,ast.Name)]
            if targets and len(targets)==len(node.targets) and set(targets)<=allowed:
                body.append(node);found.update(targets)
    c.require(found==wanted|allowed,'Student numerical AST allowlist changed: '+c.rel(path))
    exec(compile(ast.fix_missing_locations(ast.Module(body=body,type_ignores=[])),str(path),'exec'),namespace)
    name = c.rel(path)
    stat = path.stat()
    _SOURCES[name]=expected
    _STATS[name]=(stat.st_size,stat.st_mtime_ns)
    _FUNCTIONS[name]=dict(functions=sorted(wanted),constants=sorted(allowed))


def _backend():
    global _BACKEND
    with _LOCK:
        if _BACKEND is not None:
            for name,expected in _SOURCES.items():
                path=c.ROOT/name;stat=path.stat();signature=(stat.st_size,stat.st_mtime_ns)
                if _STATS[name]!=signature:
                    c.checked(path,expected,'TRC1-student-source-revalidation')
                    _STATS[name]=signature
            return _BACKEND
        namespace=dict(np=np,torch=torch,F=F,time=time,Path=Path,ast=ast,
            inspect=inspect,textwrap=textwrap,types=types,hashlib=hashlib,Counter=Counter,
            installed=installed,require=c.require,device=c.device,guard=c.guard,
            progress=c.progress,POLICY=dict(POLICY))
        _definitions('context_conditional_channel','numeric.py',
            {'audit','basis','newton','fit'},namespace,{'POLICY'})
        c.require(namespace['POLICY']==POLICY,'Original NR2 policy changed')
        step=dict(namespace)
        _definitions('role_asymmetric_transfer_v1','solver_v4.py',
            {'_line_function','install_local_step'},step,{'SETTINGS'})
        expected_settings=dict(lr=1.,max_iter=4000,max_eval=20000,history_size=100,
            tolerance_grad=1e-9,tolerance_change=1e-12,line_search_fn='strong_wolfe')
        c.require(step['SETTINGS']==expected_settings,'Original local LBFGS settings changed')
        step_module=SimpleNamespace(SETTINGS=step['SETTINGS'],
            install_local_step=step['install_local_step'])
        namespace['step_backend']=lambda:step_module
        _BACKEND=SimpleNamespace(audit=namespace['audit'],basis=namespace['basis'],
            newton=namespace['newton'],fit=namespace['fit'],settings=step['SETTINGS'])
        return _BACKEND


def _slot(slot):
    c.guard()
    c.require(float(slot['t'])==4.,'TRC1 students have pre-fixed t=4')
    x,y,mass=slot['x'],slot['y'],slot['mass']
    c.require(x.is_cuda and x.dtype==torch.float64 and x.ndim==2 and x.shape[1]==167,
              'Student input must be CUDA float64 POS167')
    c.require(y.is_cuda and y.dtype==torch.long and tuple(y.shape)==(len(x),) and
              mass.is_cuda and mass.dtype==torch.float64 and tuple(mass.shape)==(len(x),),
              'Student labels/mass schema changed')
    c.require(torch.isfinite(x).all() and torch.isfinite(mass).all() and
              (mass>0).all() and abs(float(mass.sum())-1)<1e-12 and
              ((y>=0)&(y<6)).all(),'Invalid student matrix, label or normalized mass')
    c.require(float((F.one_hot(y,6).to(mass.dtype).T@mass-1/6).abs().max())<1e-12,
              'Student six-business mass changed')
    for name in ('mu','scale'):
        value=slot[name]
        c.require(value.is_cuda and value.dtype==torch.float64 and
                  tuple(value.shape)==(167,) and torch.isfinite(value).all(),
                  'Student coordinate schema changed: '+name)
    c.require((slot['scale']>0).all(),'Nonpositive student coordinate scale')
    return slot


def fit(slot,descriptor):
    """Return (model,audit), with original objective, L2 and acceptance gates."""
    _slot(slot)
    c.require(isinstance(descriptor,dict),'Student descriptor must be metadata')
    c.require({'role_id','fold','K','candidate_id','repeat'} <= set(descriptor),
              'Student fit requires the full role/fold/kernel/candidate/repeat identity')
    reserved={'t','dimensions','solver','initial_objective','lbfgs_updates',
        'newton_updates','function_evaluations','closure_calls','lbfgs_exit',
        'phase_checkpoint','device','dtype','objective','max_gradient',
        'objective_replay_error','gradient_replay_error','accepted','seconds'}
    c.require(not reserved.intersection(descriptor),
              'Student descriptor collides with original numerical audit fields')
    context=dict(descriptor)
    context.setdefault('role_id',context.get('id','TRC1'))
    context.setdefault('arm','TRC1-student')
    backend=_backend()
    # The coordinator checks the active, not-yet-released scope and reserves a
    # physical fit *before* solving. Failed solves consume the same finite cap.
    fit_id=c.begin_fit(slot,descriptor)
    try:
        model,audit=backend.fit(slot['x'],slot['y'],slot['mass'],4.,context)
        model.update(mu=slot['mu'].detach().clone(),scale=slot['scale'].detach().clone())
        _,_,replay=audit_replay(model,slot)
        c.require(abs(replay['objective']-audit['objective'])<=1e-10,
                  'Returned student differs from its original objective audit')
        c.guard()
        c.end_fit(fit_id,audit)
        return model,audit
    except BaseException as exc:
        c.fail_fit(fit_id,exc)
        raise


def audit_replay(model,slot):
    _slot(slot)
    c.require(torch.equal(model['mu'],slot['mu']) and torch.equal(model['scale'],slot['scale']),
              'Student model and material coordinate mismatch')
    c.require(model['weight'].shape==(6,167) and model['bias'].shape==(6,) and
              model['weight'].is_cuda and model['bias'].is_cuda and
              model['weight'].dtype==model['bias'].dtype==torch.float64,
              'Student parameter schema changed')
    theta=torch.cat([model['weight'],model['bias'][:,None]],1)
    value,gradient,audit=_backend().audit(theta,slot['x'],slot['y'],slot['mass'],4.)
    c.require(audit['max_gradient']<=1e-5 and audit['objective_replay_error']<=1e-10
              and audit['gradient_replay_error']<=1e-10,'Original student acceptance failed')
    return value,gradient,audit


def predict(model,raw):
    c.guard()
    c.require(raw.is_cuda and raw.dtype==torch.float64 and raw.ndim==2 and
              raw.shape[1]==167 and torch.isfinite(raw).all(),
              'Student prediction requires authorized CUDA64 POS167')
    logits=((raw-model['mu'])/model['scale'])@model['weight'].T+model['bias']
    c.require(logits.shape==(len(raw),6) and torch.isfinite(logits).all(),
              'Nonfinite student logits')
    return logits


def provenance():
    """Metadata only; no model fitting or solver initialization is requested."""
    step=textwrap.dedent(inspect.getsource(inspect.unwrap(torch.optim.LBFGS.step)))
    line=textwrap.dedent(inspect.getsource(installed._strong_wolfe))
    return dict(source_sha256=dict(_SOURCES),loaded_definitions=dict(_FUNCTIONS),
        policy=dict(POLICY),t=4.,weight_L2_coefficient=.0025,bias_penalized=False,
        original_function_bodies_unchanged=True,legacy_runtime_imported=False,
        differentiable_inner=False,original_coordinate_acceptance=True,
        installed_step_sha256=hashlib.sha256(step.encode()).hexdigest(),
        installed_line_search_sha256=hashlib.sha256(line.encode()).hexdigest(),
        solver='original 1024-update LBFGS plus at most32 Newton updates',
        accelerator_claim='CUDA FP64; no unverified CUDA Graph or batched-solver claim')
