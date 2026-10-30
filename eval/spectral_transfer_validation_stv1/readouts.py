"""STV1 fixed L/J/F readouts in original coordinates, without query access.

Only authenticated pure numerical definitions are loaded from the prior PSD1
and RBD1 implementations. No previous controller, capability reader, runtime,
material builder, selection routine or scientific output writer is imported.
"""
from common import *
import common
import ast,inspect,textwrap,types,threading,time,concurrent.futures
from collections import Counter
import torch.optim.lbfgs as installed

T=4.
KAPPA=1.
FIXED_RULES=('L','J','F')
_BACKENDS=None
_BACKEND_LOCK=threading.RLock()
_SOURCE_PATHS=(
    'eval/position_shape_discriminative_readout/numeric.py',
    'eval/rff_branch_degradation_rbd1/solver.py',
    'eval/role_asymmetric_transfer_v1/solver_v4.py',
)
POLICY=dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,
    newton_max_updates=32,original_gradient_max=1e-5,
    objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10)


def _source(path,purpose='authenticated pure readout source'):
    p=Path(path);key=rel(p)
    require(key in _SOURCE_PATHS,'STV1 readout numerical source not registered')
    anchors=contract()['source_anchors']
    require(key in anchors,'STV1 missing previously certified source authority: '+key)
    expected=anchors[key]
    if isinstance(expected,dict):expected=expected['sha256']
    checked(p,expected,purpose)
    return p


def backends():
    """Load source-certified numerical code into private module namespaces."""
    global _BACKENDS
    if _BACKENDS is None:
        with _BACKEND_LOCK:
            if _BACKENDS is None:
                result=[]
                for key in _SOURCE_PATHS[:2]:
                    path=_source(ROOT/key)
                    tree=ast.parse(fs(path).read_text(encoding='utf-8-sig'),filename=str(path))
                    tree.body=[node for node in tree.body if not (
                        isinstance(node,ast.ImportFrom) and node.module=='common')]
                    namespace=dict(common.__dict__)
                    namespace.update(__name__='_stv1_private_'+path.parent.name,
                        __file__=str(path),old_file=_source,
                        KAPPAS=(.25,1.,4.),Counter=Counter,installed=installed)
                    exec(compile(ast.fix_missing_locations(tree),str(path),'exec'),namespace)
                    require(namespace['POLICY']==POLICY,'STV1 original NR2 policy changed')
                    result.append(types.SimpleNamespace(**namespace))
                _BACKENDS=tuple(result)
    return _BACKENDS


def fourier(x,basis,seed):
    """Exact frozen cos32-then-sin32 map; no fitting or centering."""
    require(x.is_cuda and x.dtype==torch.float64 and x.ndim==2 and x.shape[1]==167,
        'STV1 readout input must be CUDA64 standardized167')
    require(basis.get('version')=='PSD1-discriminative-RFF-v1'
        and basis.get('pairs')==32 and basis.get('input_dimensions')==167,
        'STV1 frozen PSD1 basis definition')
    seed=int(seed);require(seed in tuple(map(int,SEEDS)),'STV1 fixed frequency seed')
    omega=basis['seedmaps'][str(seed)]['omega']
    require(omega.shape==(32,167) and omega.device==x.device and omega.dtype==x.dtype
        and bool(torch.isfinite(omega).all()),'STV1 frozen omega dimensions/precision')
    angle=x@omega.T;phi=torch.cat([angle.cos(),angle.sin()],1)/math.sqrt(32.)
    require(bool(torch.isfinite(phi).all()) and float((phi.square().sum(1)-1).abs().max())<1e-12,
        'STV1 finite unit-norm Fourier map')
    return phi


def _quality(data):
    x,y,m=data['x'],data['y'],data['mass']
    require(x.is_cuda and x.dtype==torch.float64 and x.ndim==2 and x.shape[1]==167
        and bool(torch.isfinite(x).all()),'STV1 CUDA64 x167 material')
    require(y.is_cuda and y.dtype==torch.long and m.is_cuda and m.dtype==x.dtype
        and y.shape==m.shape==(len(x),) and bool(torch.isfinite(m).all())
        and bool((m>0).all()),'STV1 finite labels and original row mass')
    require(abs(float(m.sum())-1)<1e-12 and
        float((F.one_hot(y,6).to(m.dtype).T@m-1/6).abs().max())<1e-12,
        'STV1 sum(mass*CE), original six equal class masses')


def signature(data,prepared,rule,seed):
    """New scientific fingerprint; includes fixed original-coordinate risk."""
    h=hashlib.sha256()
    for key,value in [('x',data['x']),('y',data['y']),('mass',data['mass']),
                      ('mu',prepared['mu']),('scale',prepared['scale'])]:
        h.update(key.encode());h.update(value.detach().cpu().contiguous().numpy().tobytes())
    spec=dict(version='STV1-readout-v1',rule=rule,t=T,kappa=None if rule=='L' else KAPPA,
        seed=None if rule=='L' else int(seed),lambda_x=.0025,
        lambda_F=None if rule=='L' else .0025/(167. if rule=='J' else 1.),
        h2=float(prepared['basis']['h2']),policy=POLICY)
    if rule!='L':
        omega=prepared['basis']['seedmaps'][str(int(seed))]['omega']
        h.update(omega.detach().cpu().contiguous().numpy().tobytes())
    h.update(json.dumps(spec,sort_keys=True).encode());return h.hexdigest()


def old_J_signature(data,prepared,seed):
    """Independent reconstruction of PSD1 source_select._signature for reuse."""
    h=hashlib.sha256()
    for key,value in [('x',data['x']),('y',data['y']),('mass',data['mass']),
                      ('mu',prepared['mu']),('scale',prepared['scale'])]:
        h.update(key.encode());h.update(value.detach().cpu().contiguous().numpy().tobytes())
    h.update(json.dumps(dict(t=T,seed=int(seed),kappa=KAPPA,
        h2=prepared['basis']['h2'],frequency_sha256=prepared['basis']['seedmaps'][str(int(seed))]['Z_sha256']),
        sort_keys=True).encode());return h.hexdigest()


def audit_state(rule,state,data,prepared,seed=None):
    numeric,adapted=backends();x=data['x'];y=data['y'];mass=data['mass']
    if rule=='F':
        phi=fourier(x,prepared['basis'],seed)
        value,raw,info=adapted.audit_rule('RF167',state,data,None,phi,T,KAPPA)
    else:
        require(rule in ('L','J'),'STV1 registered fixed readout')
        design=x if rule=='L' else torch.cat([x,fourier(x,prepared['basis'],seed)],1)
        theta=torch.cat([state['weight'],state['bias'][:,None]],1)
        value,raw,info=numeric.audit(theta,design,y,mass,T,None if rule=='L' else KAPPA)
    require(info['max_gradient']<=1e-5 and info['objective_replay_error']<1e-10
        and info['gradient_replay_error']<1e-10,'STV1 accepted original-coordinate readout')
    return value,raw,info


def _load(path,digest_value,purpose):
    require(callable(globals().get('load_authenticated_tensor')),'STV1 authenticated tensor loader is required')
    return load_authenticated_tensor(path,digest_value,purpose)


def _endpoint_path(task,material,rule,seed):
    return OUT/'models'/task['id']/material/(rule+('' if seed is None else '-seed'+str(int(seed)))+'.pt')


def _try_old(task,material,data,prepared,seed,entry):
    """Hash conflicts are fatal; semantic incompatibility is logged, not relabeled."""
    if not entry:return None,'not_registered'
    path=ROOT/entry['path'];side=ROOT/entry.get('metadata_path',str(Path(entry['path']).with_suffix('.json')))
    d=entry.get('sha256',entry.get('model_sha256'))
    md=entry.get('metadata_sha256')
    require(d is not None and md is not None,'STV1 reuse needs both authenticated hashes')
    checked(path,d,'STV1 previous source model');checked(side,md,'STV1 previous source model metadata')
    meta=read(side)
    if meta.get('source_task_id')!=task['id'] or meta.get('reference')!=material:
        return None,'task_or_material_incompatible'
    if int(meta.get('seed',-1))!=int(seed) or float(meta.get('kappa',-1))!=KAPPA:
        return None,'frequency_or_kappa_incompatible'
    if float(meta.get('t',-1))!=T:return None,'old_t_not_four'
    if meta.get('training_fingerprint')!=old_J_signature(data,prepared,seed):
        return None,'old_training_risk_fingerprint_incompatible'
    require(meta.get('sha256')==d and meta.get('optimizer',{}).get('accepted') is True,
        'STV1 prior endpoint metadata not accepted')
    state=_load(path,d,'STV1 exact original RR/S source J endpoint')
    _,_,audit=audit_state('J',state,data,prepared,seed)
    require(abs(audit['objective']-meta['optimizer']['objective'])<1e-10,
        'STV1 prior source objective replay')
    return (state,meta,audit,path,d),'compatible'


def fit_endpoint(task,material,rule,data,prepared,seed=None,lr_state=None,reuse_entry=None):
    """One immutable fitted/reused endpoint; returns (registry entry, state)."""
    guard();admission();_quality(data)
    require(rule in FIXED_RULES and ((rule=='L' and seed is None)
        or (rule!='L' and int(seed) in tuple(map(int,SEEDS)))),'STV1 endpoint rule/seed')
    require(task['kind']=='source' and set(task['train_contents']).isdisjoint(task['validation_contents']),
        'STV1 source-only training role')
    fp=signature(data,prepared,rule,seed);path=_endpoint_path(task,material,rule,seed)
    side=path.with_suffix('.json');new_fit=False;reused_old=False;reuse_reason=None
    numeric,adapted=backends()
    context=dict(source_task_id=task['id'],parent_role_id=task['parent_role_id'],
        role_target=task['role_target'],query_deployment=task['query_deployment'],
        material=material,rule=rule,seed=seed,scientific_endpoint=True,actual_H_reads=0,
        target_U_training_numeric_reads=0,source_query_reads=0)
    if fs(side).exists():
        meta=read(side);require(meta['fingerprint']==fp and meta['optimizer']['accepted'],
            'STV1 endpoint cannot change its fixed risk')
        state=_load(path,meta['sha256'],'STV1 compatible current namespace endpoint')
        log=meta['optimizer'];audit_state(rule,state,data,prepared,seed)
    else:
        old,reason=_try_old(task,material,data,prepared,seed,reuse_entry) if rule=='J' else (None,'not_applicable')
        reuse_reason=reason
        if old:
            state,oldmeta,independent,oldpath,olddigest=old
            log=dict(oldmeta['optimizer']);log['independent_STV1_replay']=independent
            reused_old=True
            # Preserve old parameters by referencing their authenticated path.
            cert=path.with_suffix('.reuse.json');oldside=oldpath.with_suffix('.json')
            write(cert,dict(passed=True,**context,fingerprint=fp,old_path=rel(oldpath),
                old_sha256=olddigest,metadata=rel(oldside),
                metadata_sha256=reuse_entry['metadata_sha256'],optimizer=log,new_fit=False,
                t=T,kappa=KAPPA))
            endpoint=dict(**context,path=rel(oldpath),sha256=olddigest,
                metadata_path=rel(oldside),metadata_sha256=reuse_entry['metadata_sha256'],
                reuse_certificate=rel(cert),reuse_certificate_sha256=sha(cert),fingerprint=fp,
                accepted=True,reused_old=True,new_fit=False,optimizer=log)
            return endpoint,state
        if fs(path).exists():raise RuntimeError('STV1 unsealed model exists; preserve and inspect')
        if rule=='L':
            state,log=numeric.fit(data['x'],data['y'],data['mass'],T,context,kappa=None)
        elif rule=='J':
            design=torch.cat([data['x'],fourier(data['x'],prepared['basis'],seed)],1)
            state,log=numeric.fit(design,data['y'],data['mass'],T,context,kappa=KAPPA)
        else:
            require(lr_state is not None,'STV1 F needs the same-material L embedded start')
            phi=fourier(data['x'],prepared['basis'],seed)
            state,log=adapted.fit_rule('RF167',data,lr_state,phi,T,KAPPA,context)
        new_fit=True;_,_,replay=audit_state(rule,state,data,prepared,seed)
        require(log['lbfgs_updates']<=1024 and log['newton_updates']<=32
            and log['function_evaluations']<=20000,'STV1 unchanged finite NR2 budget')
        state=dict(state,mu=prepared['mu'],scale=prepared['scale'])
        if rule!='L':state.update(omega=prepared['basis']['seedmaps'][str(int(seed))]['omega'],
            h=float(prepared['basis']['h']),seed=int(seed),kappa=KAPPA)
        put(path,state,**context,t=T,kappa=None if rule=='L' else KAPPA,
            fingerprint=fp,optimizer=log,independent_replay=replay,
            rule_initialization='same-material-L-embedded' if rule=='F' else 'zero',
            prepared_parent_t_unchanged=prepared.get('parent_t'),old_reuse_rejection=reason)
        meta=read(side)
    require(meta['sha256']==sha(path),'STV1 model write/readback identity')
    endpoint=dict(**context,path=rel(path),sha256=meta['sha256'],metadata_path=rel(side),
        metadata_sha256=sha(side),fingerprint=fp,accepted=True,new_fit=new_fit,
        reused_old=reused_old,old_reuse_reason=reuse_reason,optimizer=log)
    return endpoint,state


def _old_entry(old_reuse,material,seed):
    if not old_reuse:return None
    if isinstance(old_reuse,list):
        hits=[e for e in old_reuse if e.get('reference',e.get('material'))==material
              and int(e.get('seed',-1))==int(seed)]
        require(len(hits)<=1,'STV1 ambiguous old endpoint reuse');return hits[0] if hits else None
    for key in [(material,int(seed)),material+'::'+str(int(seed))]:
        if key in old_reuse:return old_reuse[key]
    if material in old_reuse:return old_reuse[material].get(str(int(seed)),old_reuse[material].get(int(seed)))
    return None


def _parallel(jobs,concurrency):
    require(concurrency in (1,2,4,8),'STV1 registered engineering concurrency')
    if concurrency==1:return [job() for job in jobs]
    streams=[torch.cuda.Stream(device=device()) for _ in range(concurrency)]
    default=torch.cuda.current_stream();locks=[threading.Lock() for _ in streams]
    def invoke(index,fn):
        k=index%len(streams)
        with locks[k],torch.cuda.stream(streams[k]):
            streams[k].wait_stream(default);value=fn();streams[k].synchronize();return value
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency,thread_name_prefix='STV1-NR2') as executor:
        futures=[executor.submit(invoke,i,job) for i,job in enumerate(jobs)]
        return [future.result() for future in futures]


def fit_material(task,name,data,prepared,old_reuse=None,concurrency=4):
    """One L plus three J and three F endpoints, without any query reader."""
    marker=OUT/'models'/task['id']/name/'complete.json'
    if fs(marker).exists():return sealed(marker)
    first,lr=fit_endpoint(task,name,'L',data,prepared)
    jobs=[]
    for rule in ('J','F'):
        for seed in SEEDS:
            jobs.append(lambda rule=rule,seed=int(seed):fit_endpoint(task,name,rule,data,prepared,seed,
                lr_state=lr,reuse_entry=_old_entry(old_reuse,name,seed) if rule=='J' else None))
    results=_parallel(jobs,concurrency);entries=[first,*[v[0] for v in results]]
    files=[]
    for e in entries:
        files.extend([ROOT/e['path'],ROOT/e['metadata_path']])
        if e.get('reuse_certificate'):files.append(ROOT/e['reuse_certificate'])
    registry=marker.parent/'endpoints.json';write(registry,dict(passed=True,source_task_id=task['id'],material=name,endpoints=entries))
    files.append(registry)
    seal(marker,files,source_task_id=task['id'],material=name,endpoints=7,
        new_fits=sum(e['new_fit'] for e in entries),reused_old=sum(e['reused_old'] for e in entries),
        t=T,kappa=KAPPA,actual_H_reads=0,target_U_training_numeric_reads=0,source_query_reads=0)
    return sealed(marker)


def run_task(task,prepared,materials,old_reuse=None,concurrency=4):
    """Fixed task matrix; current namespace endpoints are idempotent."""
    guard();require(set(materials)=={'SRC-RP0','SRC-RG0','RR','S'},'STV1 four fixed training materials')
    marker=OUT/'models'/task['id']/'complete.json'
    if fs(marker).exists():return sealed(marker)
    receipts=[];entries=[]
    for name in ('SRC-RP0','SRC-RG0','RR','S'):
        fit_material(task,name,materials[name],prepared,old_reuse,concurrency)
        p=OUT/'models'/task['id']/name/'complete.json';receipts.append(p)
        entries.extend(read(p.parent/'endpoints.json')['endpoints'])
        progress('STV1_source_material_readouts_complete',source_task_id=task['id'],material=name,endpoints=7)
    registry=marker.parent/'registry.json';write(registry,dict(passed=True,source_task_id=task['id'],endpoints=entries))
    seal(marker,[*receipts,registry],source_task_id=task['id'],endpoints=28,
        new_fits=sum(e['new_fit'] for e in entries),reused_old=sum(e['reused_old'] for e in entries),
        source_query_reads=0,actual_H_reads=0,target_U_training_numeric_reads=0)
    return sealed(marker)


pilot_run=run_task
