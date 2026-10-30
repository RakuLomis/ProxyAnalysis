"""Certified same-objective historical S aliases and immutable new fit endpoints."""
from common import *
from materials import load as load_materials
import numeric

_OLD={}
def role_t(r):
    p=certified_old(PQ2/'selection'/r['id']/'choices.json','frozen-t')
    t=float(read(p)['choices']['Z167-POS']['t'])
    require(t in (0.,.25,1.,4.),'Frozen t candidate')
    return t

def old_path(r,scope='outer'):
    t=role_t(r)
    return (PQ2/'models/outer'/r['id']/'Z167-POS-S.pt' if scope=='outer' else
            PQ2/'models/selection'/r['id']/f'Z167-POS-i{scope[1]}-t{t:g}.pt')

def historical(r,scope='outer',materials=None):
    key=(r['id'],scope)
    p=old_path(r,scope)
    if key in _OLD: return _OLD[key]
    s=load_materials(r,scope) if materials is None else materials
    m=artifact(p); info=read(p.with_suffix('.json'))
    require(torch.equal(m['mu'],s['mu']) and torch.equal(m['scale'],s['scale']),'Historical S coordinates differ')
    theta=torch.cat([m['weight'],m['bias'][:,None]],1)
    _,_,audit=numeric.audit(theta,s['x'],s['y'],s['mass'],role_t(r))
    require(audit['max_gradient']<=1e-5,'Historical S raw stationary gate')
    require(abs(audit['objective']-info['optimizer']['objective'])<1e-10,'Historical same-material objective replay')
    marker=OUT/'reuse'/r['id']/scope/'complete.json'
    record=dict(passed=True,role_id=r['id'],scope=scope,path=rel(p),sha256=sha(p),
                materials_fingerprint=s['fingerprint'],t=role_t(r),original_audit=audit)
    if marker.exists():
        before=read(marker)
        require(before['sha256']==record['sha256'] and before['materials_fingerprint']==s['fingerprint'],'S alias compatibility changed')
    else: write(marker,record)
    _OLD[key]=m
    return m

def fit_path(r,scope,arm,lambda2):
    require(arm in GEO_ARMS and lambda2 in LAMBDAS[1:],'Registered positive endpoint')
    return OUT/'models/fits'/r['id']/scope/f'{arm}-l{lambda2:g}.pt'

def geom_fingerprint(g):
    a=g['matrix'].detach().cpu().contiguous().numpy()
    return hashlib.sha256(a.tobytes()).hexdigest()

def endpoint_fit(r,scope,arm,lambda2,s,g):
    """Returns model/log/path; zero and zero-geometry consume no optimizer fit."""
    if lambda2==0 or bool((g['matrix']==0).all()):
        m=historical(r,scope,s)
        return m,dict(accepted=True,alias=True,seconds=0.,lambda2=lambda2),old_path(r,scope)
    p=fit_path(r,scope,arm,lambda2)
    context=dict(role_id=r['id'],scope=scope,arm=arm,lambda2=float(lambda2),
                 materials_fingerprint=s['fingerprint'],geometry_fingerprint=geom_fingerprint(g),
                 scientific_objective='PCGR1-MReg-NR2-v1',t=role_t(r))
    signature=hashlib.sha256(json.dumps(context,sort_keys=True).encode()).hexdigest()
    if p.exists():
        info=read(p.with_suffix('.json'))
        require(info['training_fingerprint']==signature and info['optimizer']['accepted'],'Existing fit not compatible')
        return artifact(p),info['optimizer'],p
    try:
        m,log=numeric.fit(s['x'],s['y'],s['mass'],role_t(r),context,
                          matrix={'matrix':g['matrix'],'factor':g['factor']},lambda2=lambda2)
        m.update(mu=s['mu'],scale=s['scale'])
        put(p,m,optimizer=log,training_fingerprint=signature,**context)
        return m,log,p
    except BaseException as exc:
        write(OUT/'fit-failures'/r['id']/scope/f'{arm}-l{lambda2:g}-{time.time_ns()}.json',
              dict(error=str(exc),training_fingerprint=signature,**context))
        raise

def seal_endpoint(r,arm,lambda2,s,g=None):
    p=OUT/'models/endpoints'/r['id']/(arm+'.json')
    if p.exists():
        info=read(p)
        require(info['materials_fingerprint']==s['fingerprint'] and info['lambda2']==lambda2,'Endpoint compatibility')
        return info
    if arm=='S' or lambda2==0 or bool((g['matrix']==0).all()):
        historical(r,'outer',s); source=old_path(r); kind='historical-S-alias'
        reason='baseline' if arm=='S' else ('selected-zero' if lambda2==0 else 'zero-geometry')
    else:
        _,_,source=endpoint_fit(r,'outer',arm,lambda2,s,g); kind='positive-fit'; reason='selected-positive'
    info=dict(role_id=r['id'],arm=arm,lambda2=float(lambda2),t=role_t(r),kind=kind,reason=reason,
              source_model_path=rel(source),source_model_sha256=sha(source),
              materials_fingerprint=s['fingerprint'],post_only_inference=True)
    write(p,info)
    return info

def load_endpoint(r,arm):
    p=OUT/'models/endpoints'/r['id']/(arm+'.json')
    info=read(p)
    require(info['role_id']==r['id'] and info['arm']==arm,'Endpoint role/arm')
    source=ROOT/info['source_model_path']
    checked(source,info['source_model_sha256'],'endpoint model source')
    return artifact(source)

def verify_all_legacy():
    rows=[]
    for i,r in enumerate(contract()['roles']):
        for scope in ['outer','i0','i1']:
            guard(); historical(r,scope)
            rows.append(read(OUT/'reuse'/r['id']/scope/'complete.json'))
        if (i+1)%4==0: progress('P0_legacy_replay',roles=i+1,total=60)
    write(OUT/'manifests/reuse-inventory.json',dict(passed=True,endpoints=180,rows=rows,
             H_numeric_reads=0,target_U_reads=0,independent_original_objective=True))
    return rows
