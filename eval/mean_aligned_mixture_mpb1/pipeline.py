"""MPB1 fixed source pilot, certified old risks and immutable new LR fits."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import hashlib
import json
import time
import numpy as np
import torch
import common as c
import materials
import readouts

REFERENCES=('T-RR','T-P','S')

def save_tensor(path,value):
    buf=BytesIO();torch.save(value,buf);c.atomic(path,buf.getvalue())

def signature(data,bundle,context):
    h=hashlib.sha256()
    for key,value in [('x',data['x']),('y',data['y']),('mass',data['mass']),('mu',bundle['mu']),('scale',bundle['scale'])]:
        h.update(key.encode());h.update(value.detach().cpu().contiguous().numpy().tobytes())
    h.update(json.dumps(c.clean(context),sort_keys=True,separators=(',',':')).encode());return h.hexdigest()

def historical_signature(data,bundle):
    h=hashlib.sha256()
    for key,value in [('x',data['x']),('y',data['y']),('mass',data['mass']),('mu',bundle['mu']),('scale',bundle['scale'])]:
        h.update(key.encode());h.update(value.detach().cpu().contiguous().numpy().tobytes())
    spec=dict(version='STV1-readout-v1',rule='L',t=4.,kappa=None,seed=None,lambda_x=.0025,
        lambda_F=None,h2=float(bundle['basis']['h2']),policy=readouts.POLICY)
    h.update(json.dumps(spec,sort_keys=True).encode());return h.hexdigest()

def context(task,arm):
    return dict(version='MPB1-fixed-C-risk-LR-v1',source_task_id=task['id'],arm=arm,beta=.5,
        lambda_x=.0025,t=4.,bias_regularized=False,policy=readouts.POLICY,
        C_policy='Full S C raw+CORAL+target .25/.25/.5' if arm.startswith('F-') else 'Thin target-C only',
        no_new_parent_identity=True)

def verify_reference(task,arm,reader,data,bundle):
    state,e=reader.load_reference(task,arm)
    meta=c.auth_json(c.ROOT/e['metadata_path'],e['metadata_sha256'],'certified original readout risk metadata')
    if arm=='T-P':
        old_context=meta['mathematical_context']
        c.require(old_context['version']=='SPB1-original-LR-v1' and old_context['arm']=='MIX-P'
            and old_context['source_task_id']==task['id'],'original MIX-P risk context')
        actual=signature(data,bundle,old_context)
        c.require(actual==meta['fingerprint'],'exact original SPB1 MIX-P x/y/mass/coordinate risk')
    else:
        actual=historical_signature(data,bundle)
        c.require(actual==e['origin_fingerprint'],'exact original STV1 RR/S risk signature')
    audit=readouts.audit(state,data)
    return state,dict(task_id=task['id'],arm=arm,origin_arm=e['origin_arm'],accepted=True,new_scientific_model=False,
        new_fit=False,path=e['path'],sha256=e['sha256'],metadata_path=e['metadata_path'],metadata_sha256=e['metadata_sha256'],
        risk_audit=audit,origin_fingerprint=actual,role_target=task['role_target'],query_deployment=task['query_deployment'])

@torch.no_grad()
def slot_diagnostics(task,arm,state,data):
    """Training losses only, separated from the classifier's total L2."""
    if arm.startswith('F-'):
        slots=[('C-source',0,96),('C-CORAL',96,192),('C-target',192,240),('U-RR',240,288)]
        if arm!='F-RR':slots+=[('U-generated',288,672)]
    elif arm!='S':
        slots=[('C-target',0,48),('U-RR',48,96)]
        if arm!='T-RR':slots+=[('U-generated',96,480)]
    else:slots=[('source-all-business',0,144),('CORAL-all-business',144,288),('C-target',288,336)]
    z=readouts.predict(state,data['x']);ce=torch.nn.functional.cross_entropy(z,data['y'],reduction='none')
    rows=[];weighted=0.
    for name,start,end in slots:
        w=data['mass'][start:end];loss=(w*ce[start:end]).sum();weighted+=float(loss)
        rows.append(dict(slot=name,rows=end-start,mass=float(w.sum()),weighted_CE=float(loss),
            conditional_CE=float(loss/w.sum())))
    all_loss=float((data['mass']*ce).sum());c.require(abs(weighted-all_loss)<1e-10,'slot data CE sums exactly once')
    block_weights={name:float(state['weight'][:,sl].square().sum()) for name,sl in
        [('H96',slice(0,96)),('T11',slice(96,107)),('Q60-POS',slice(107,167))]}
    return dict(task_id=task['id'],arm=arm,slots=rows,data_CE=all_loss,weight_squared_norms=block_weights,
        regularization=.0025*sum(block_weights.values()),query_reads=0,interpretation='training risk description, not causal attribution')

def parallel(jobs):
    parent=torch.cuda.current_stream();streams=[torch.cuda.Stream() for _ in jobs]
    def invoke(item):
        index,fn=item
        with torch.cuda.stream(streams[index]):
            streams[index].wait_stream(parent);value=fn();streams[index].synchronize();return value
    with ThreadPoolExecutor(max_workers=4,thread_name_prefix='MPB1-LR') as pool:return list(pool.map(invoke,enumerate(jobs)))

def reuse_accepted(task,cfg,reader):
    started=time.perf_counter();directory=c.OUT/'tasks'/task['id'];done=c.verify_receipt(directory/'complete.json')
    c.require(done['task_id']==task['id'] and done['contract_sha256']==c.sha(c.OUT/'contract.json'),'same scientific task contract')
    before=dict(done['files']);bundle=reader.load_bundle(task);built=materials.build(task,bundle['datasets'])
    saved=torch.load(c.fs(directory/'materials.pt'),map_location='cuda',weights_only=True)
    for arm in c.NEW:
        c.require(all(torch.equal(saved['datasets'][arm][k],built['datasets'][arm][k]) for k in ('x','y','mass')),
            'accepted risk independent rebuild')
    registry=c.read(directory/'registry.json')['endpoints'];replays=[]
    c.require(len(registry)==7 and {e['arm'] for e in registry}==set(c.ARMS),'accepted seven arms')
    for e in registry:
        arm=e['arm'];data=built['datasets'][arm]
        if arm in REFERENCES:
            state,origin=verify_reference(task,arm,reader,data,bundle)
            c.require(origin['path']==e['path'] and origin['sha256']==e['sha256'],'accepted old reference identity')
        else:
            meta=c.auth_json(c.ROOT/e['metadata_path'],e['metadata_sha256'],'accepted owned model metadata')
            c.require(meta['fingerprint']==signature(data,bundle,context(task,arm)),'accepted new risk fingerprint')
            state=torch.load(c.checked(c.ROOT/e['path'],e['sha256'],'accepted owned model'),map_location='cuda',weights_only=True)
        replays.append(dict(arm=arm,**readouts.audit(state,data)))
    c.require(all(c.sha(c.ROOT/p)==h for p,h in before.items()),'accepted members remain byte-identical')
    return dict(entries=registry,audit=built['audit'],complete_path=directory/'complete.json',
        timing=dict(task_id=task['id'],new_fits=0,old_reused=3,owned_reused=4,
            reuse_verification_seconds=time.perf_counter()-started,query_reads=0),
        reuse_audit=dict(passed=True,new_fits=0,original_risks_replayed=7,all_original_members_unchanged=True,risk_audits=replays))

def run_task(task,cfg,reader):
    c.guard();directory=c.OUT/'tasks'/task['id'];marker=directory/'complete.json'
    if c.fs(marker).exists():return reuse_accepted(task,cfg,reader)
    started=time.perf_counter();bundle=reader.load_bundle(task);built=materials.build(task,bundle['datasets']);datasets=built['datasets']
    c.require(set(datasets)==set(c.ARMS),'registered seven risks')
    p=directory/'materials.pt';payload=dict(task_id=task['id'],mu=bundle['mu'],scale=bundle['scale'],
        datasets={k:datasets[k] for k in c.NEW})
    if c.fs(p).exists():
        saved=torch.load(c.fs(p),map_location='cuda',weights_only=True)
        c.require(all(torch.equal(saved['datasets'][a][k],datasets[a][k]) for a in c.NEW for k in ('x','y','mass')),
            'unfinished material exact recovery')
    else:save_tensor(p,payload)
    c.write(directory/'material-audit.json',built['audit']);prepare=time.perf_counter()-started
    entries=[];diagnostics=[];t=time.perf_counter()
    for arm in REFERENCES:
        state,e=verify_reference(task,arm,reader,datasets[arm],bundle);entries.append(e)
        diagnostics.append(slot_diagnostics(task,arm,state,datasets[arm]))
    old_seconds=time.perf_counter()-t
    def fit_one(arm):
        data=datasets[arm];mp=directory/'models'/(arm+'.pt');side=mp.with_suffix('.json');done=mp.with_suffix('.complete.json')
        sig=signature(data,bundle,context(task,arm));contract_sha=c.sha(c.OUT/'contract.json')
        if c.fs(done).exists():
            prior=c.verify_receipt(done)
            c.require(prior['fingerprint']==sig and prior['contract_sha256']==contract_sha,'unfinished endpoint risk provenance')
            state=torch.load(c.fs(mp),map_location='cuda',weights_only=True);audit=readouts.audit(state,data)
            log=c.read(side)['optimizer'];fresh=False
        else:
            state,log=readouts.fit(data,dict(source_task_id=task['id'],arm=arm,
                role_target=task['role_target'],query_deployment=task['query_deployment']))
            audit=readouts.audit(state,data);state=dict(state,mu=bundle['mu'],scale=bundle['scale'])
            save_tensor(mp,state)
            c.write(side,dict(task_id=task['id'],arm=arm,sha256=c.sha(mp),fingerprint=sig,
                optimizer=log,original_risk=audit,mathematical_context=context(task,arm),contract_sha256=contract_sha,
                training_rows=len(data['x'])))
            c.seal(done,[mp,side],task_id=task['id'],arm=arm,fingerprint=sig,contract_sha256=contract_sha);fresh=True
        entry=dict(task_id=task['id'],arm=arm,new_scientific_model=True,new_fit=fresh,accepted=True,
            path=c.rel(mp),sha256=c.sha(mp),metadata_path=c.rel(side),metadata_sha256=c.sha(side),risk_audit=audit,
            optimizer_seconds=log['seconds'],lbfgs_updates=log['lbfgs_updates'],function_evaluations=log['function_evaluations'],
            newton_updates=log['newton_updates'],role_target=task['role_target'],query_deployment=task['query_deployment'])
        return entry,slot_diagnostics(task,arm,state,data)
    t=time.perf_counter();outputs=parallel([lambda a=a:fit_one(a) for a in c.NEW]);fit_seconds=time.perf_counter()-t
    entries += [v[0] for v in outputs];diagnostics += [v[1] for v in outputs]
    entries.sort(key=lambda e:c.ARMS.index(e['arm']));c.require(len(entries)==7,'all task endpoints')
    timing=dict(task_id=task['id'],prepare_seconds=prepare,old_audit_seconds=old_seconds,
        four_fit_wall_seconds=fit_seconds,total_seconds=time.perf_counter()-started,
        new_fits=sum(e['new_fit'] for e in entries),old_reused=3,query_reads=0)
    c.write(directory/'registry.json',dict(endpoints=entries));c.write(directory/'training-slots.json',diagnostics)
    c.write(directory/'timing.json',timing)
    files=[p,directory/'material-audit.json',directory/'registry.json',directory/'training-slots.json',directory/'timing.json']
    for e in entries:
        if not e['new_scientific_model']:continue
        files += [c.ROOT/e['path'],c.ROOT/e['metadata_path'],(c.ROOT/e['path']).with_suffix('.complete.json')]
    c.seal(marker,files,task_id=task['id'],contract_sha256=c.sha(c.OUT/'contract.json'),models=7,
        scoped_new_models=4,old_reference_models=3,new_fits=timing['new_fits'],query_reads=0,timing=timing)
    return dict(entries=entries,audit=built['audit'],timing=timing,complete_path=marker)

def synthetic_lifecycle():
    tasks=['synthetic%03d'%i for i in range(120)];expected={(t,a) for t in tasks for a in c.ARMS}
    def model_gate(rows):
        c.require(len(rows)==840 and len(set(rows))==840 and set(rows)==expected,'840 exact seven-arm model identities')
    good=sorted(expected);model_gate(good);rejected=[]
    for name,rows in [('partial',good[:-1]),('duplicate',good[:-1]+[good[0]])]:
        try:model_gate(rows)
        except RuntimeError:rejected.append(name)
    c.require(len(rejected)==2,'partial/duplicate model gates reject')
    pred=[(t,a,v) for t in tasks for a in c.ARMS for v in range(24)]
    def pred_gate(rows):
        c.require(len(rows)==20160 and len(set(rows))==20160 and {(t,a) for t,a,v in rows}==expected,'20160 exact unlabelled predictions')
        c.require(all(v in range(24) for t,a,v in rows),'registered synthetic visits')
    model_done=False;pred_done=False
    def post():c.require(model_done,'post before all model seal')
    def labels():c.require(model_done and pred_done,'labels before all predictions seal')
    for fn in [post,labels]:
        try:fn()
        except RuntimeError:rejected.append('premature')
    model_done=True;post()
    try:labels()
    except RuntimeError:rejected.append('premature-label')
    pred_gate(pred);pred_done=True;labels()
    try:pred_gate(pred[:-1])
    except RuntimeError:rejected.append('partial-predictions')
    c.require(len(rejected)==6,'owned global barriers negative controls')
    directory=c.OUT/'engineering/lifecycle';child=directory/'accepted.json'
    c.immutable(child,dict(passed=True,synthetic=True,models=840,rows=20160))
    c.seal(directory/'complete.json',[child],synthetic=True)
    before=c.sha(child);c.verify_receipt(directory/'complete.json')
    notification='stdout-only';c.require(c.sha(child)==before and notification,'accepted recovery and notification never rewrite child')
    return dict(passed=True,models=840,predictions=20160,registered_arms=list(c.ARMS),negative_cases=len(rejected),
        query_reads=0,source_reads=0,new_training=False,accepted_members_readonly=True,stdout_only_notification=True)
