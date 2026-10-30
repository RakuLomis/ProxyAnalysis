"""PAD1 narrow frozen PP/head access; no historical runner or generator."""
from common import *
import frozen_adapter
import parent_context

_PURE=None
def _pure():
    global _PURE
    if _PURE is None:
        path=old_file(ROOT/'eval/parent_conditional_variation/material.py','Certified PCV centered-head mathematics')
        tree=ast.parse(fs(path).read_text(encoding='utf-8-sig'))
        names={'fingerprint','center','centered_head'}
        selected=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
        require({n.name for n in selected}==names,'Exact frozen pure mathematical functions')
        env=dict(globals(),frozen_adapter=frozen_adapter)
        exec(compile(ast.fix_missing_locations(ast.Module(body=selected,type_ignores=[])),str(path),'exec'),env)
        _PURE=types.SimpleNamespace(**{k:env[k] for k in names})
    return _PURE

def base(r):
    b=artifact(GBD/'materials'/r['id']/'bundle.pt')
    require(b['role_id']==r['id'] and float(b['t'])==float(r['ptp_t']),'Frozen role and t')
    d=b['datasets']['P'];p=PTP/'models'/r['id']/'P-Matched-LR.json'
    meta=read(old_file(p,'Original PP material fingerprint'))
    value=_pure().fingerprint(d['x'],d['y'],d['mass'],b['mu'],b['scale'],b['t'])
    require(value==d['fingerprint']==meta['training_fingerprint'],'Exact original PP fingerprint')
    ctx=parent_context.load(r,b);ctx['PP_fingerprint']=value
    return b,ctx

def heads(r,s):
    models=frozen_adapter.load_heads(r,s)
    # The old ten-head payload is immutable; only these three P predictions
    # are consumed.  No GT fitting, numerical input or generation is added.
    return {f'P-{h}':models[f'P-{h}'] for h in HEAD_KINDS}

def head_info(model,ctx):
    return _pure().centered_head(model,ctx['q'],ctx['meta'].class_id.to_numpy(int),ctx['parent_mass'])

def endpoint(r,arm):
    entry=contract()['reuse_endpoints'][r['id']][arm]
    p=ROOT/entry['path'];meta=read(old_file(ROOT/entry['metadata'],'Authenticated prior endpoint metadata'))
    checked(p,entry['sha256'],'Authenticated endpoint payload')
    model=artifact(p)
    if 'mu' not in model:
        b=artifact(GBD/'materials'/r['id']/'bundle.pt')
        model=dict(model,mu=b['mu'],scale=b['scale'])
    return model,meta
