"""MUR1 fixed engineering matrix. Training-only; no META/H payload reader."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import hashlib
import time
import torch
import common as c
import weight_policy
import protect
import source_parent_bridge
import soft_target_nr2 as soft

def save_tensor(path,value):
    s=BytesIO();torch.save(value,s);c.atomic(path,s.getvalue())

def fingerprint(data,teacher_prob=None,protect_mass=None,tau=0.):
    h=hashlib.sha256()
    values=[(k,data[k]) for k in ['x','y','mass']]
    if tau:values.extend([('teacher_prob',teacher_prob),('protect_mass',protect_mass)])
    for key,value in values:
        a=value.detach().cpu().contiguous().numpy();h.update(key.encode());h.update(str((a.shape,str(a.dtype))).encode());h.update(a.tobytes())
    h.update(c.data_bytes(dict(tau=float(tau),lambda_x=.0025,bias_regularized=False)))
    return h.hexdigest()

def reference(scope,key,data,atoms,cfg):
    d=cfg['model_refs'][scope['id']][key]
    path=c.checked(c.ROOT/d['path'],d['sha256'],'completed RFD1 same-scope model parameter')
    meta=c.auth_json(c.ROOT/d['metadata_path'],d['metadata_sha256'],'completed RFD1 model metadata')
    c.require(meta.get('optimizer',{}).get('accepted') is True,'old reference accepted')
    c.require(float(meta['optimizer']['t'])==4.,'same-resource t4 reference')
    state=torch.load(path,map_location='cuda',weights_only=True)
    for k in ('mu','scale'):
        if k in state:c.require(torch.equal(state[k],atoms[k]),'original reference coordinate '+k)
    a=soft.hard_backend_module().audit(state,data)
    old=d.get('risk_audit',{}).get('objective',meta['optimizer']['objective'])
    c.require(abs(a['objective']-old)<1e-10,'same mathematical original objective for reference')
    c.event(operation='reference_parameter_read',scope_id=scope['id'],arm=key,numerical=False,data_scope='model-parameters',path=d['path'])
    return state,dict(scope_id=scope['id'],level=scope['level'],arm=key,accepted=True,new_fit=False,path=d['path'],sha256=d['sha256'],metadata_path=d['metadata_path'],metadata_sha256=d['metadata_sha256'],risk_audit=a,exact_historical_alias=True)

def prepare(scope,cfg,reader,metadata_reader):
    t=time.perf_counter();atoms=reader.load_scope(scope);n=144 if scope['level']=='source' else 288
    raw=metadata_reader.read(scope)
    bridge,ba=source_parent_bridge.build_bridge(scope,atoms['post']['members'][:n],atoms['P_N']['members'],atoms['G_N']['members'],raw)
    directory=c.OUT/'scopes'/scope['id'];c.immutable(directory/'parent-bridge.json',dict(rows=bridge,audit=ba))
    states={};refs={}
    for key,name in [('P00','canonical_LP'),('G00','canonical_GLP'),('S4','canonical_S')]:
        states[key],refs[key]=reference(scope,key,atoms[name],atoms,cfg)
    pr=protect.build(scope,atoms['canonical_LP'],states['S4'])
    pg=protect.build(scope,atoms['canonical_GLP'],states['S4'])
    n=144 if scope['level']=='source' else 288
    c.require(torch.equal(pr['protect_mass'],pg['protect_mass']),'common protection masses P/G')
    c.require(torch.equal(pr['teacher_prob'][:2*n],pg['teacher_prob'][:2*n]) and torch.equal(pr['teacher_prob'][2*n+8*n:],pg['teacher_prob'][2*n+8*n:]),'common teacher on real X/T and A rows')
    c.immutable(directory/'protect-audit.json',dict(P=pr['audit'],G=pg['audit']))
    coordinate=directory/'coordinates.pt'
    if c.fs(coordinate).exists():
        saved=torch.load(c.fs(coordinate),map_location='cuda',weights_only=True)
        c.require(all(torch.equal(saved[k],atoms[k]) for k in ('mu','scale')),'frozen coordinate readback')
    else:save_tensor(coordinate,{k:atoms[k] for k in ('mu','scale')})
    return atoms,bridge,states,refs,pr,pg,dict(scope_id=scope['id'],level=scope['level'],prepare_seconds=time.perf_counter()-t,bridge_parents=len(bridge))

def original_replay(state,data,pr,tau):
    if tau:return soft.audit(state,data,pr['teacher_prob'],pr['protect_mass'],tau)
    return soft.hard_backend_module().audit(state,data)

def fit_one(scope,arm,data,detail,pr,tau,atoms):
    directory=c.OUT/'scopes'/scope['id'];path=directory/'models'/(arm+'.pt');side=path.with_suffix('.json');done=path.with_suffix('.complete.json')
    fp=fingerprint(data,pr['teacher_prob'],pr['protect_mass'],tau)
    if c.fs(done).exists():
        r=c.verify_receipt(done);c.require(r['risk_fingerprint']==fp,'resume risk fingerprint unchanged')
        state=torch.load(c.fs(path),map_location='cuda',weights_only=True);log=c.read(side)['optimizer'];new=False
    else:
        ctx=dict(scope_id=scope['id'],level=scope['level'],arm=arm)
        if tau:state,log=soft.fit(data,pr['teacher_prob'],pr['protect_mass'],tau,context=ctx)
        else:state,log=soft.hard_backend_module().fit(data,context=ctx)
        state=dict(state,mu=atoms['mu'],scale=atoms['scale']);new=True
        audit=original_replay(state,data,pr,tau)
        save_tensor(path,state)
        c.write(side,dict(scope_id=scope['id'],level=scope['level'],arm=arm,risk_fingerprint=fp,tau=tau,policy=detail,optimizer=log,risk_audit=audit,sha256=c.sha(path),contract_sha256=c.sha(c.OUT/'contract.json'),execution_path=__import__('os').environ['MUR1_EXECUTION_PATH'],execution_sha256=__import__('os').environ['MUR1_EXECUTION_SHA256']))
        c.seal(done,[path,side],scope_id=scope['id'],arm=arm,risk_fingerprint=fp,contract_sha256=c.sha(c.OUT/'contract.json'))
    audit=original_replay(state,data,pr,tau)
    return dict(scope_id=scope['id'],level=scope['level'],arm=arm,accepted=True,new_fit=new,tau=tau,path=c.rel(path),sha256=c.sha(path),metadata_path=c.rel(side),metadata_sha256=c.sha(side),risk_fingerprint=fp,risk_audit=audit,optimizer_seconds=log['seconds'],lbfgs_updates=log['lbfgs_updates'],newton_updates=log['newton_updates'],function_evaluations=log['function_evaluations'])

def jobs_for(scope,atoms,bridge,states,pr,pg):
    jobs=[];aliases=[];teacher=states['S4']
    if scope['level']=='source':
        for family,kind,rule,pro in [('P','P','utility',pr),('G','G','utility',pg),('D','P','difficulty',pr)]:
            lp=atoms['canonical_LP' if kind=='P' else 'canonical_GLP']
            for psi in [-1,0,1]:
                arm='META-'+family+'-psi'+str(psi)
                data,detail=weight_policy.build(scope,lp,bridge,teacher,kind,rule,psi)
                if psi==0:
                    c.require(data is lp,'uniform uses exact original risk object')
                    aliases.append((arm,'G00' if kind=='G' else 'P00'))
                else:jobs.append(dict(arm=arm,data=data,detail=detail,protect=pro,tau=0.))
    else:
        aliases=[(v,v) for v in ['P00','G00','S4']]
        lp=atoms['canonical_LP'];glp=atoms['canonical_GLP']
        p,dp=weight_policy.build(scope,lp,bridge,teacher,'P','utility',1)
        g,dg=weight_policy.build(scope,glp,bridge,teacher,'G','utility',1)
        d,dd=weight_policy.build(scope,lp,bridge,teacher,'P','difficulty',1)
        perm,dperm=weight_policy.permute(scope,lp,p,bridge,dp)
        for arm,data,detail,pro in [('P01',lp,dict(psi=0,uniform=True),pr),('ENG-P-plus1-KL',p,dp,pr),('ENG-G-plus1-KL',g,dg,pg),('ENG-D-plus1-KL',d,dd,pr),('ENG-PS-plus1-KL',perm,dperm,pr)]:
            jobs.append(dict(arm=arm,data=data,detail=detail,protect=pro,tau=.05))
    return jobs,aliases

def parallel(jobs,workers=4):
    parent=torch.cuda.current_stream()
    def invoke(fn):
        stream=torch.cuda.Stream()
        with torch.cuda.stream(stream):stream.wait_stream(parent);r=fn();stream.synchronize();return r
    with ThreadPoolExecutor(max_workers=workers,thread_name_prefix='MUR1-LR') as pool:return list(pool.map(invoke,jobs))

def run_scope(scope,cfg,reader,metadata_reader,readonly=False):
    started=time.perf_counter();atoms,bridge,states,refs,pr,pg,timing=prepare(scope,cfg,reader,metadata_reader)
    jobs,aliases=jobs_for(scope,atoms,bridge,states,pr,pg)
    directory=c.OUT/'scopes'/scope['id'];previous=c.verify_receipt(directory/'complete.json') if c.fs(directory/'complete.json').exists() else None
    if readonly:
        c.require(previous is not None,'readonly complete scope required')
        c.require(all(c.fs(directory/'models'/(j['arm']+'.complete.json')).exists() for j in jobs),'readonly rejects missing endpoint before any fitting')
    startunix=time.time();t=time.perf_counter()
    def invoke(job):return fit_one(scope,job['arm'],job['data'],job['detail'],job['protect'],job['tau'],atoms)
    entries=parallel([lambda j=j:invoke(j) for j in jobs]);endunix=time.time()
    if readonly:c.require(not any(e['new_fit'] for e in entries),'readonly recovery must not fit')
    for arm,ref in aliases:entries.append(dict(refs[ref],arm=arm,alias_of=ref))
    c.require(len(entries)==(9 if scope['level']=='source' else 8),'fixed logical engineering matrix')
    timing.update(fit_wall_seconds=time.perf_counter()-t,new_fits=sum(e['new_fit'] for e in entries),aliases=len(aliases),fit_start_unix=startunix,fit_end_unix=endunix,total_seconds=time.perf_counter()-started)
    timing['historical_original_fit_wall_seconds']=c.read(directory/'endpoint-registry.json')['timing']['fit_wall_seconds'] if previous is not None else timing['fit_wall_seconds']
    if previous is None:
        c.write(directory/'endpoint-registry.json',dict(endpoints=entries,timing=timing,full_authorized=False))
        c.write(directory/'weight-policies.json',dict(policies=[dict(arm=j['arm'],detail=j['detail']) for j in jobs]))
        files=[directory/n for n in ['endpoint-registry.json','parent-bridge.json','protect-audit.json','coordinates.pt','weight-policies.json']]
        files += [c.ROOT/e['metadata_path'] for e in entries]+[c.ROOT/e['path'] for e in entries]
        c.seal(directory/'complete.json',files,scope_id=scope['id'],logical_models=len(entries),new_models=len(jobs),full_authorized=False)
    return dict(entries=entries,timing=timing,complete_path=directory/'complete.json',bridge_audit=dict(parents=len(bridge),passed=True))
