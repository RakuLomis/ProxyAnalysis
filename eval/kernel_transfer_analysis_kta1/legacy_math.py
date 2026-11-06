"""Private authenticated CC1 mathematical definitions; no old controller/common."""
from __future__ import annotations
import ast
from io import BytesIO
from pathlib import Path
import types
try:
    from . import common as c
except ImportError:
    import common as c

_CFG=None
_MODULES=None


def configure(cfg):
    global _CFG
    c.require(cfg.get('legacy_code') and not cfg.get('actual_H_allowed',True),'closed CC1 mathematics manifest')
    for name,d in cfg['legacy_code'].items():
        p=c.checked(c.ROOT/d['path'],d['sha256'],'authenticated frozen CC1 mathematical source '+name)
        ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    if _CFG is not None:c.require(_CFG['legacy_code']==cfg['legacy_code'],'immutable legacy mathematical source')
    _CFG=cfg
    return dict(passed=True,code_files=len(cfg['legacy_code']),historical_controller_imported=False,
                historical_common_imported=False,numerical_payload_reads=0)


def _definitions(filename,names,namespace,constants=()):
    d=_CFG['legacy_code'][filename];path=c.checked(c.ROOT/d['path'],d['sha256'],'frozen CC1 definitions')
    tree=ast.parse(path.read_text(encoding='utf-8-sig'),filename=str(path));nodes=[];found=set()
    for node in tree.body:
        if isinstance(node,ast.FunctionDef) and node.name in names:nodes.append(node);found.add(node.name)
        elif isinstance(node,ast.Assign):
            targets=[v.id for v in node.targets if isinstance(v,ast.Name)]
            if targets and set(targets)<=set(constants):nodes.append(node);found.update(targets)
    c.require(found==set(names)|set(constants),'exact private AST allowlist '+filename)
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(path),'exec'),namespace)


def _cache_path(path):
    p=Path(str(path).removeprefix('\\\\?\\')).absolute()
    c.require(p.is_relative_to(c.OUT.absolute()) and '/kernels/' in p.as_posix(),
              'legacy serialization confined to new kernel cache namespace')
    return p


def _put(path,value,**metadata):
    import torch
    path=_cache_path(path);c.require(not c.fs(path).exists(),'never overwrite accepted kernel tensor')
    buffer=BytesIO();torch.save(value,buffer);c.atomic(path,buffer.getvalue())
    c.immutable(path.with_suffix('.json'),dict(sha256=c.sha(path),**metadata))


def _artifact(path):
    import torch
    path=_cache_path(path);md=c.read(path.with_suffix('.json'))
    c.guard();value=torch.load(c.checked(path,md['sha256'],'own completed kernel tensor'),map_location='cuda:0',weights_only=True)
    c.guard();return value


def modules(*,guard=None,synthetic=False):
    """Return pure modules; construction reads code only, never data packages."""
    global _MODULES
    c.require(_CFG is not None,'configure authenticated code first')
    if not synthetic:c.science_authorized()
    if _MODULES is not None:
        c.require(guard is None,'guard fixed at first private module construction')
        return _MODULES
    import numpy as np
    import pandas as pd
    import pyarrow
    import torch
    import hashlib,json
    c.require(torch.cuda.is_available(),'legacy mathematical production requires CUDA64')
    active_guard=c.guard if guard is None else guard
    def tensor(value,dtype=torch.float64):
        return value.to(device='cuda:0',dtype=dtype) if torch.is_tensor(value) else torch.as_tensor(np.asarray(value),device='cuda:0',dtype=dtype)
    atomic=[f'{f}_{d}' for f in ('W','P','U','E','R_unique','R_packet') for d in ('up','down')]
    features=['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down','FR_packet_runs','R_unique_zero_runs']
    hist=[f'h{j:02d}_{b:02d}' for j in range(10) for b in range(9 if j<4 else 10)]
    base=dict(np=np,pd=pd,torch=torch,json=json,hashlib=hashlib,Path=Path,require=c.require,
        tensor=tensor,device=lambda:torch.device('cuda:0'),guard=active_guard,ATOMIC=atomic,FEATURES=features,
        HIST=hist,REPS={'Z167-ALL':167,'Z167-POS':167},
        COLS={rep:[f'x{i:03d}' for i in range(167)] for rep in ('Z167-ALL','Z167-POS')},
        read=lambda p:c.read(_cache_path(p)),put=_put,artifact=_artifact)
    codec=dict(base);_definitions('feasible_connection.py',{'parts','validate','minimum','encode','decode'},codec,{'LIMIT'})
    ctx=dict(base);_definitions('context.py',{'validate_frame','visit_context','rows','fit_scope','local_pool'},ctx,
        {'CONTEXT_VERSION','CONTEXT_NAMES','K_CONTENTS'})
    module=lambda ns:types.SimpleNamespace(**{k:v for k,v in ns.items() if k not in base})
    context=module(ctx)
    cnames={'from_atomic','masses','target','inputs','fit','predict_latent','predict','fit_loco_batch'}
    center=dict(base,visit_conditions=context,encode=codec['encode'],decode=codec['decode'])
    _definitions('center.py',cnames,center)
    residual=dict(base,visit_conditions=context,encode=codec['encode'],fit=center['fit'],target=center['target'],
        predict_latent=center['predict_latent'],fit_loco_batch=center['fit_loco_batch'])
    _definitions('residual_pool.py',{'fingerprint','_canonical_positions','_ordered_visits','_fit_cached','_padded','build_kernel'},residual,{'POOL_VERSION'})
    sampler=dict(base,visit_conditions=context,predict_latent=center['predict_latent'],decode=codec['decode'])
    _definitions('sampler.py',{'_seed','_generator','_method','local_parameters','_draw','shuffle_views','generate'},sampler,{'SEED'})
    rep=dict(base);_definitions('representation.py',{'quantile','summarize','from_atomic','columns','aggregate'},rep,{'LEVELS'})
    agg=dict(base,validate=codec['validate'],LEVELS=rep['LEVELS'],summarize=rep['summarize'],from_atomic=rep['from_atomic'])
    _definitions('gpu_representation.py',{'summarize_views','replay'},agg)
    c.require(sampler['SEED']==20261019 and ctx['K_CONTENTS']==8,'frozen CC1 donor/random policy')
    _MODULES=dict(codec=module(codec),context=context,center=module(center),residual_pool=module(residual),
                  sampler=module(sampler),representation=module(rep),gpu_representation=module(agg),
                  code_sha256={n:d['sha256'] for n,d in _CFG['legacy_code'].items()},synthetic_only=synthetic)
    _MODULES['sampler'].ATOMIC=atomic
    _MODULES['sampler'].FEATURES=features
    return _MODULES


def source_assets(cfg):
    """The certified RFD1 helper is pure and contains no evaluation capability."""
    d=cfg['historical_assets_code']
    c.require(d['path'] in cfg['fixed'] and cfg['fixed'][d['path']]==d['sha256'],'closed pure assets descriptor')
    return c.load_module('_kta1_pure_rfd_training_assets',c.ROOT/d['path'],d['sha256'])


def audit_pool_scope(pool,contents,forbidden=()):
    expected=sorted(map(str,contents));forbidden=set(map(str,forbidden))
    c.require(len(expected)>=9 and not set(expected)&forbidden,'registered C-only kernel content scope')
    c.require(pool['pool_version']=='cc1-raw-encoded-loco-product-v1'
        and pool['contents']==pool['scope']['contents']==pool['context']['contents']==expected
        and pool['full_model']['train_contents']==expected,'same full center/donor/context scope')
    audits=pool['audits'];c.require(len(audits)==len(expected)+1,'complete OOF centers')
    holds=[]
    for a in audits:
        h=a['held'];train=expected if h is None else [v for v in expected if v!=h]
        c.require((h is None or h in expected) and a['train_contents']==train and not set(train)&forbidden,
                  'nested content exclusions for every donor center')
        holds.append(h)
    c.require(set(holds)=={None,*expected} and len(holds)==len(set(holds)),'one full and each donor LOCO center')
    return dict(passed=True,train_contents=expected,excluded_contents=sorted(forbidden),
        logical_ridge=len(expected)+1,nearest_contents=8)
