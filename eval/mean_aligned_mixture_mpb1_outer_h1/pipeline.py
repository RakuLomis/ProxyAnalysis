"""MPB1-H1 immutable outer endpoints; no H or target-U numerical interface."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import hashlib
import json
import time
import torch
import common as c
import materials
import readouts

def save_tensor(path,value):
    stream=BytesIO();torch.save(value,stream);c.atomic(path,stream.getvalue())

def fingerprint(data,bundle,t,shape=False):
    digest=hashlib.sha256()
    for key,value in [('x',data['x']),('y',data['y']),('mass',data['mass']),('mu',bundle['mu']),('scale',bundle['scale'])]:
        array=value.detach().cpu().contiguous().numpy();digest.update(key.encode())
        if shape:digest.update(str((array.shape,str(array.dtype))).encode())
        digest.update(array.tobytes())
    digest.update(str(float(t)).encode());return digest.hexdigest()

def current_signature(role,arm,data,bundle):
    value=dict(version='MPB1-H1-fixed-outer-LR-v1',role_id=role['id'],arm=arm,beta=.5,t=4.,
        policy=readouts.POLICY,risk=fingerprint(data,bundle,4.),no_new_generation=True)
    digest=hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
    return digest,value

def historical(role,arm,bundle,reader):
    descriptor=bundle['legacy'][arm];t=float(bundle['legacy_t']);data=bundle['datasets']['S'] if arm=='S' else bundle['lp']
    path=c.checked(c.ROOT/descriptor['path'],descriptor['sha256'],'certified native legacy model parameters')
    meta=c.auth_json(c.ROOT/descriptor['metadata_path'],descriptor['metadata_sha256'],'certified legacy model metadata')
    c.require(meta['role_id']==role['id'] and meta['sha256']==descriptor['sha256'] and float(meta['t'])==t,
        'historical model role/native t and direct SHA')
    expected=meta.get('training_fingerprint')
    actual=fingerprint(data,bundle,t,shape=(arm=='L-P'))
    if arm=='L-P':
        c.require(expected is not None and actual==expected,'exact historical full ordered CC1 risk fingerprint')
    elif expected is not None:
        c.require(actual==expected,'exact historical full ordered S risk fingerprint')
    else:
        c.require(descriptor.get('fingerprint_kind')=='original-risk-only',
            'explicit historical S missing-fingerprint limitation')
    c.event(operation='training_parameter_read',path=descriptor['path'],role_id=role['id'],arm=arm,
        permitted=True,purpose='original native risk replay, not inference')
    state=torch.load(path,map_location='cuda',weights_only=True)
    c.require(all(k in state for k in ('weight','bias','mu','scale')),'complete original parameter state')
    c.require(torch.equal(state['mu'],bundle['mu']) and torch.equal(state['scale'],bundle['scale']),
        'same frozen historical standard coordinate')
    audit=readouts.audit(state,data,t)
    old=meta['optimizer']
    c.require(old['accepted'] and abs(audit['objective']-old['objective'])<1e-10,
        'exact original historical weighted CE/L2 objective')
    c.require(old['lbfgs_updates']<=1024 and old['newton_updates']<=32 and old['function_evaluations']<=20000,
        'historical original NR2 policy')
    entry=dict(role_id=role['id'],arm=arm+'-legacy',path=descriptor['path'],sha256=descriptor['sha256'],
        metadata_path=descriptor['metadata_path'],metadata_sha256=descriptor['metadata_sha256'],accepted=True,
        new_fit=False,new_scientific_model=False,exact_alias=False,t_native=t,t_readout=t,
        risk_audit=audit,origin_fingerprint=actual,original_fingerprint_recorded=expected is not None,
        fingerprint_provenance='original CC1 fingerprint' if arm=='L-P' else
            ('original producer fingerprint' if expected is not None else 'current replay of certified S training cache; no original producer fingerprint'),
        role_target=role['target'],training_rows=len(data['x']))
    return state,entry

def diagnostics(arm,state,data,t):
    if arm in c.NEW:
        slots=[('C-source-post',0,192),('C-source-CORAL',192,384),('C-target',384,448),('U-RR',448,544)]
        if arm!='F-RR':slots+=[('U-generated',544,1312)]
    elif arm.startswith('S'):
        slots=[('source-all',0,288),('CORAL-all',288,576),('C-target',576,640)]
    else:slots=[('source-all',0,288),('CORAL-all',288,576),('generated-all',576,2880),('C-target',2880,2944)]
    with torch.no_grad():
        ce=torch.nn.functional.cross_entropy(readouts.predict(state,data['x']),data['y'],reduction='none')
        rows=[]
        for name,lo,hi in slots:
            w=data['mass'][lo:hi];value=(w*ce[lo:hi]).sum()
            rows.append(dict(slot=name,rows=hi-lo,mass=float(w.sum()),weighted_CE=float(value),conditional_CE=float(value/w.sum())))
        require=readouts.require
        require(abs(sum(row['weighted_CE'] for row in rows)-float((data['mass']*ce).sum()))<1e-10,'complete disjoint risk slots')
        blocks={name:float(state['weight'][:,lo:hi].square().sum()) for name,lo,hi in [('H96',0,96),('T11',96,107),('Q60-POS',107,167)]}
    return dict(arm=arm,t=float(t),slots=rows,weight_squared_norms=blocks,regularization=.0005*(1+t)*sum(blocks.values()),
        actual_H_reads=0,description='training-risk description only')

def parallel(jobs):
    """At most four independent original LR solves, each on its own stream."""
    if not jobs:return []
    parent=torch.cuda.current_stream()
    def invoke(item):
        index,fn=item;stream=torch.cuda.Stream()
        with torch.cuda.stream(stream):
            stream.wait_stream(parent);value=fn();stream.synchronize();return value
    with ThreadPoolExecutor(max_workers=4,thread_name_prefix='MPB1-H1-LR') as pool:
        return list(pool.map(invoke,enumerate(jobs)))

def _fit(role,arm,data,bundle,directory):
    path=directory/'models'/(arm+'.pt');side=path.with_suffix('.json');marker=path.with_suffix('.complete.json')
    signature,context=current_signature(role,arm,data,bundle)
    if c.fs(marker).exists():
        old=c.verify_receipt(marker);c.require(old['fingerprint']==signature,'compatible accepted endpoint risk')
        c.require(old['contract_sha256']==c.sha(c.OUT/'contract.json'),'same current scientific contract')
        state=torch.load(c.fs(path),map_location='cuda',weights_only=True);audit=readouts.audit(state,data)
        log=c.read(side)['optimizer'];fresh=False
    else:
        state,log=readouts.fit(data,dict(role_id=role['id'],arm=arm,target=role['target']))
        state=dict(state,mu=bundle['mu'],scale=bundle['scale']);audit=readouts.audit(state,data)
        save_tensor(path,state)
        c.write(side,dict(role_id=role['id'],arm=arm,sha256=c.sha(path),fingerprint=signature,
            context=context,optimizer=log,original_risk=audit,training_rows=len(data['x']),
            contract_sha256=c.sha(c.OUT/'contract.json'),t_native=bundle['legacy_t'],t_readout=4.))
        c.seal(marker,[path,side],role_id=role['id'],arm=arm,fingerprint=signature,
            contract_sha256=c.sha(c.OUT/'contract.json'));fresh=True
    entry=dict(role_id=role['id'],arm=arm,path=c.rel(path),sha256=c.sha(path),metadata_path=c.rel(side),
        metadata_sha256=c.sha(side),accepted=True,new_fit=fresh,new_scientific_model=True,exact_alias=False,
        risk_audit=audit,t_native=bundle['legacy_t'],t_readout=4.,role_target=role['target'],training_rows=len(data['x']),
        optimizer_seconds=log['seconds'],lbfgs_updates=log['lbfgs_updates'],
        function_evaluations=log['function_evaluations'],newton_updates=log['newton_updates'])
    return entry,diagnostics(arm,state,data,4.)

def run_role(role,cfg,reader,reuse_only=False):
    started=time.perf_counter();c.guard();directory=c.OUT/'roles'/role['id'];marker=directory/'complete.json'
    if reuse_only:c.require(c.fs(marker).exists(),'accepted role required for readonly recovery')
    was_complete=c.fs(marker).exists();old=None
    if was_complete:
        old=c.verify_receipt(marker)
        c.require(old['contract_sha256']==c.sha(c.OUT/'contract.json'),'same role contract on recovery')
    bundle=reader.load_role(role);built=materials.build(role,bundle['datasets']);risks=built['risks']
    material_path=directory/'materials.pt'
    if c.fs(material_path).exists():
        saved=torch.load(c.fs(material_path),map_location='cuda',weights_only=True)
        c.require(all(torch.equal(saved['risks'][a][k],risks[a][k]) for a in c.NEW for k in ('x','y','mass')),
            'exact current material recovery')
        c.require(torch.equal(saved['mu'],bundle['mu']) and torch.equal(saved['scale'],bundle['scale']),'frozen role coordinate recovery')
    else:
        c.require(not reuse_only,'readonly material exists')
        save_tensor(material_path,dict(role_id=role['id'],mu=bundle['mu'],scale=bundle['scale'],risks=risks))
    if not was_complete:c.write(directory/'material-audit.json',built['audit'])
    prepare=time.perf_counter()-started;t0=time.perf_counter();entries=[];ds=[]
    for name in ('S','L-P'):
        state,entry=historical(role,name,bundle,reader);entries.append(entry)
        risk=bundle['datasets']['S'] if name=='S' else bundle['lp']
        ds.append(diagnostics(name+'-legacy',state,risk,float(bundle['legacy_t'])))
        if float(bundle['legacy_t'])==4.:
            alias=dict(entry,arm=name+'-4',exact_alias=True,alias_of=name+'-legacy',t_readout=4.)
            entries.append(alias);ds.append(dict(ds[-1],arm=name+'-4'))
    historical_seconds=time.perf_counter()-t0
    jobs=[(arm,risks[arm]) for arm in c.NEW]
    if float(bundle['legacy_t'])!=4.:
        jobs+=[('S-4',bundle['datasets']['S']),('L-P-4',bundle['lp'])]
    if reuse_only:
        c.require(all(c.fs(directory/'models'/(arm+'.complete.json')).exists() for arm,_ in jobs),'no missing endpoints in readonly recovery')
    t0=time.perf_counter()
    outputs=parallel([lambda a=a,d=d:_fit(role,a,d,bundle,directory) for a,d in jobs])
    fitting_seconds=time.perf_counter()-t0
    entries.extend(row[0] for row in outputs);ds.extend(row[1] for row in outputs)
    entries.sort(key=lambda row:c.ARMS.index(row['arm']))
    c.require(len(entries)==7 and {row['arm'] for row in entries}==set(c.ARMS),'complete seven outer endpoints')
    if reuse_only:c.require(not any(e['new_fit'] for e in entries),'readonly recovery must never fit')
    timing=dict(role_id=role['id'],target=role['target'],t_native=bundle['legacy_t'],
        material_seconds=prepare,legacy_replay_seconds=historical_seconds,fit_wall_seconds=fitting_seconds,
        total_seconds=time.perf_counter()-started,new_fits=sum(e['new_fit'] for e in entries),
        legacy_unique_models=2,exact_aliases=sum(e['exact_alias'] for e in entries),H_reads=0)
    if not was_complete:
        c.write(directory/'registry.json',dict(endpoints=entries));c.write(directory/'training-slots.json',ds)
        c.write(directory/'timing.json',timing)
        files=[material_path,directory/'material-audit.json',directory/'registry.json',directory/'training-slots.json',directory/'timing.json']
        for entry in entries:
            files.extend([c.ROOT/entry['path'],c.ROOT/entry['metadata_path']])
            if entry['new_scientific_model']:files.append((c.ROOT/entry['path']).with_suffix('.complete.json'))
        c.seal(marker,files,role_id=role['id'],contract_sha256=c.sha(c.OUT/'contract.json'),models=7,
            t_native=bundle['legacy_t'],new_fits=timing['new_fits'],exact_aliases=timing['exact_aliases'],H_reads=0)
    elif old:
        c.require(all(c.sha(c.ROOT/name)==h for name,h in old['files'].items()),'readonly accepted members unchanged')
    return dict(entries=entries,timing=timing,complete_path=marker,material_audit=built['audit'],readonly_reused=was_complete)
