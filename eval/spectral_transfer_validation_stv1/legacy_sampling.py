"""Authenticated pure CC1 sampling definitions; no fitter, package reader or runner."""
from common import *
import ast
import types

_CACHE={}
FEATURES=['W_up','W_down','U_up','U_down','P_up','P_down','E_up','E_down','FR_packet_runs','R_unique_zero_runs']
REPS={'Z167-ALL':167,'Z167-POS':167}
COLS={key:[f'x{i:03d}' for i in range(n)] for key,n in REPS.items()}
HIST=[f'h{j:02d}_{b:02d}' for j in range(10) for b in range(9 if j<4 else 10)]


def _extract(entry,functions,constants=(),extra=None):
    p=ROOT/entry['path'];checked(p,entry['sha256'],'STV1 certified CC1 pure source')
    tree=ast.parse(fs(p).read_text(encoding='utf-8-sig'),filename=str(p));nodes=[];found=set()
    for node in tree.body:
        if isinstance(node,ast.FunctionDef) and node.name in functions:
            nodes.append(node);found.add(node.name)
        elif isinstance(node,ast.Assign):
            names={v.id for v in node.targets if isinstance(v,ast.Name)}
            if names and names<=set(constants):nodes.append(node);found.update(names)
    require(found==set(functions)|set(constants),'STV1 exact CC1 pure-definition inventory')
    env=dict(globals());env.update(extra or {})
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(p),'exec'),env)
    return types.SimpleNamespace(**{name:env[name] for name in found})


def load(sources=None):
    """Extract the certified original math, not a rewritten sampling model."""
    sources=contract()['sampling_sources'] if sources is None else sources
    names=['context.py','feasible_connection.py','center.py','sampler.py','representation.py','gpu_representation.py']
    require(all(name in sources for name in names),'STV1 CC1 source authentication is incomplete')
    for name in names:checked(ROOT/sources[name]['path'],sources[name]['sha256'],'STV1 immutable sampling source')
    signature=tuple((name,sources[name]['sha256']) for name in names)
    if signature in _CACHE:return _CACHE[signature]
    context=_extract(sources['context.py'],{'validate_frame','visit_context','rows','local_pool'},
        {'CONTEXT_VERSION','CONTEXT_NAMES','K_CONTENTS'})
    codec=_extract(sources['feasible_connection.py'],{'parts','validate','minimum','encode','decode'},{'LIMIT'})
    center=_extract(sources['center.py'],{'from_atomic','inputs','predict_latent'},
        extra=dict(visit_conditions=context,encode=codec.encode,decode=codec.decode))
    sampler=_extract(sources['sampler.py'],{'_seed','_generator','_method','local_parameters','_draw','shuffle_views','generate'},
        {'SEED'},dict(visit_conditions=context,predict_latent=center.predict_latent,decode=codec.decode))
    rep=_extract(sources['representation.py'],{'quantile','summarize','from_atomic','columns'},{'LEVELS'})
    agg=_extract(sources['gpu_representation.py'],{'summarize_views','replay'},
        extra=dict(validate=codec.validate,LEVELS=rep.LEVELS,summarize=rep.summarize,from_atomic=rep.from_atomic))
    value=types.SimpleNamespace(context=context,codec=codec,center=center,sampler=sampler,representation=rep,
        aggregate=agg,source_sha256=dict(signature),new_kernel_fits=0)
    _CACHE[signature]=value;return value
