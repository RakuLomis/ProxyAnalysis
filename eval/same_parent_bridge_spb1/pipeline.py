"""Fixed twelve-task training-only pilot. No query or scoring loader exists."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import hashlib
import json
import time
import numpy as np
import pandas as pd
import torch
import common as c
import inventory
import materials
import readouts
import source_parent_bridge

OLD_NAMES={'RR':'RR','P-O':'SRC-RP0','G-O':'SRC-RG0','S':'S'}

def tensor_save(path,value):
    stream=BytesIO();torch.save(value,stream);c.atomic(path,stream.getvalue())

def frame_save(path,value):
    stream=BytesIO();value.to_parquet(stream,index=False);c.atomic(path,stream.getvalue())

def fingerprint(data,bundle,context):
    h=hashlib.sha256()
    for key,value in [('x',data['x']),('y',data['y']),('mass',data['mass']),('mu',bundle['mu']),('scale',bundle['scale'])]:
        h.update(key.encode());h.update(value.detach().cpu().contiguous().numpy().tobytes())
    h.update(json.dumps(c.clean(context),sort_keys=True,separators=(',',':')).encode());return h.hexdigest()

def historical_fingerprint(data,bundle):
    h=hashlib.sha256()
    for key,value in [('x',data['x']),('y',data['y']),('mass',data['mass']),('mu',bundle['mu']),('scale',bundle['scale'])]:
        h.update(key.encode());h.update(value.detach().cpu().contiguous().numpy().tobytes())
    spec=dict(version='STV1-readout-v1',rule='L',t=4.,kappa=None,seed=None,lambda_x=.0025,
        lambda_F=None,h2=float(bundle['basis']['h2']),policy=readouts.POLICY)
    h.update(json.dumps(spec,sort_keys=True).encode());return h.hexdigest()

def signature_context(task,arm,bridge_sha):
    return dict(version='SPB1-original-LR-v1',source_task_id=task['id'],arm=arm,beta=.5,
        lambda_x=.0025,t=4.,bias_regularized=False,policy=readouts.POLICY,
        bridge_sha256=bridge_sha,rep_policy='same-source-content-certified-repeat-four-cycle')

def _parallel(jobs):
    parent=torch.cuda.current_stream();streams=[torch.cuda.Stream() for _ in jobs]
    def invoke(pair):
        i,callback=pair
        with torch.cuda.stream(streams[i]):
            streams[i].wait_stream(parent);value=callback();streams[i].synchronize();return value
    with ThreadPoolExecutor(max_workers=4,thread_name_prefix='SPB1-LR') as pool:
        return list(pool.map(invoke,enumerate(jobs)))

def reuse_accepted_task(task,cfg,reader):
    """Read-only accepted-task replay; no original member may be rewritten."""
    started=time.perf_counter();directory=c.OUT/'tasks'/task['id'];marker=directory/'complete.json'
    done=c.verify_receipt(marker)
    c.require(done['task_id']==task['id'] and done['contract_sha256']==c.sha(c.OUT/'contract.json'),
        'accepted task scientific contract')
    before=dict(done['files']);bundle=reader.bundle(task)
    bridge=pd.read_parquet(c.fs(directory/'source-parent-bridge.parquet'))
    built=materials.build(task,bundle['datasets'],bridge)
    saved=torch.load(c.fs(directory/'materials.pt'),map_location='cuda',weights_only=True)
    c.require(torch.equal(saved['mu'],bundle['mu']) and torch.equal(saved['scale'],bundle['scale']),
        'accepted material source coordinates')
    for arm in c.NEW:
        c.require(all(torch.equal(saved['datasets'][arm][k],built['datasets'][arm][k]) for k in ('x','y','mass')),
            'accepted material exact independent rebuild')
    entries=c.read(directory/'registry.json')['endpoints'];audits=[]
    c.require(len(entries)==8 and {e['arm'] for e in entries}==set(c.ARMS),'accepted eight-endpoint registry')
    for e in entries:
        arm=e['arm']
        if arm in OLD_NAMES:
            state,old=reader.reference(task,arm);data=bundle['datasets'][OLD_NAMES[arm]]
            c.require(historical_fingerprint(data,bundle)==old['fingerprint'],'accepted historical risk signature')
            c.require(e['path']==old['path'] and e['sha256']==old['sha256'],'accepted old parameter source')
        else:
            meta=c.auth_json(c.ROOT/e['metadata_path'],e['metadata_sha256'],'accepted owned endpoint metadata')
            data=built['datasets'][arm]
            context=signature_context(task,arm,c.sha(directory/'source-parent-bridge.parquet'))
            c.require(meta['fingerprint']==fingerprint(data,bundle,context),'accepted owned scientific risk')
            path=c.checked(c.ROOT/e['path'],e['sha256'],'accepted owned endpoint')
            state=torch.load(path,weights_only=True,map_location='cuda')
        audits.append(dict(arm=arm,**readouts.audit(state,data)))
    # This byte-for-byte sweep bypasses the metadata hash cache intentionally.
    after={path:c.sha(c.ROOT/path) for path in before}
    c.require(before==after,'accepted member changed during reuse; never reseal silently')
    return dict(entries=entries,audit=built['audit'],bridge_audit=c.read(directory/'bridge-audit.json'),
        complete_path=marker,timing=dict(task_id=task['id'],new_fits=0,old_reused=4,owned_reused=4,
            accepted_owned_endpoints=4,reuse_verification_seconds=time.perf_counter()-started,query_reads=0),
        reuse_audit=dict(passed=True,task_id=task['id'],new_fits=0,parameter_loads=8,original_risks_replayed=8,
            exact_material_rebuild=True,original_member_hashes_unchanged=True,source_query_reads=0,risk_audits=audits,
            original_receipt=c.rel(marker),original_receipt_sha256=c.sha(marker)))

def run_task(task,cfg,reader):
    c.guard();started=time.perf_counter();directory=c.OUT/'tasks'/task['id'];marker=directory/'complete.json'
    contract_sha=c.sha(c.OUT/'contract.json')
    if c.fs(marker).exists():
        return reuse_accepted_task(task,cfg,reader)
    else:timing={}
    t=time.perf_counter();bundle=reader.bundle(task);datasets=bundle['datasets'];identity=reader.post_identity(task)
    c.require(bundle['mu'].shape==bundle['scale'].shape==(167,) and bool((bundle['scale']>0).all()),'original coordinate finite positive scale')
    bridge,bridge_audit=source_parent_bridge.build(task,identity,datasets['SRC-RP0']['members'],
        datasets['SRC-RG0']['members'],cfg['native'],reader.native_metadata)
    bridge_path=directory/'source-parent-bridge.parquet'
    if c.fs(bridge_path).exists():
        pd.testing.assert_frame_equal(pd.read_parquet(c.fs(bridge_path)),bridge,check_exact=True)
    else:frame_save(bridge_path,bridge)
    bridge_sha=c.sha(bridge_path);c.write(directory/'bridge-audit.json',bridge_audit)
    built=materials.build(task,datasets,bridge);new=built['datasets']
    c.require(set(new)==set(c.NEW),'exact four new risks')
    c.write(directory/'material-audit.json',built['audit'])
    material_path=directory/'materials.pt'
    material_value=dict(task_id=task['id'],datasets=new,mu=bundle['mu'],scale=bundle['scale'],bridge_sha256=bridge_sha)
    if not c.fs(material_path).exists():tensor_save(material_path,material_value)
    else:
        saved=torch.load(c.fs(material_path),map_location='cuda',weights_only=True)
        for arm in c.NEW:
            c.require(all(torch.equal(saved['datasets'][arm][k],new[arm][k]) for k in ['x','y','mass']),'recovered material exact bytes')
    prepare_seconds=time.perf_counter()-t
    entries=[];old_states={};t=time.perf_counter()
    for name,old in OLD_NAMES.items():
        state,e=reader.reference(task,name);d=datasets[old]
        c.require(historical_fingerprint(d,bundle)==e['fingerprint'],'historical full risk fingerprint '+name)
        log=readouts.audit(state,d);old_states[name]=state
        entries.append(dict(task_id=task['id'],arm=name,new_fit=False,reused_old=True,path=e['path'],sha256=e['sha256'],
            metadata_path=e['metadata_path'],metadata_sha256=e['metadata_sha256'],risk_audit=log,accepted=True,
            role_target=task['role_target'],query_deployment=task['query_deployment']))
    old_seconds=time.perf_counter()-t
    def fit_one(arm):
        c.guard();p=directory/'models'/(arm+'.pt');mp=p.with_suffix('.json');complete=p.with_suffix('.complete.json')
        context=signature_context(task,arm,bridge_sha);sig=fingerprint(new[arm],bundle,context)
        if c.fs(complete).exists():
            done=c.verify_receipt(complete)
            c.require(done['fingerprint']==sig and done['contract_sha256']==contract_sha,'compatible new endpoint')
            state=torch.load(c.fs(p),weights_only=True,map_location='cuda');audit=readouts.audit(state,new[arm]);log=c.read(mp)['optimizer'];fresh=False
        else:
            state,log=readouts.fit(new[arm],dict(source_task_id=task['id'],role_target=task['role_target'],
                query_deployment=task['query_deployment'],arm=arm))
            audit=readouts.audit(state,new[arm]);tensor_save(p,state)
            c.write(mp,dict(task_id=task['id'],arm=arm,fingerprint=sig,optimizer=log,original_risk=audit,
                mathematical_context=context,contract_sha256=contract_sha,training_rows=len(new[arm]['x'])))
            c.seal(complete,[p,mp],fingerprint=sig,contract_sha256=contract_sha,task_id=task['id'],arm=arm);fresh=True
        # Real training-row replay only: no query values or labels are read.
        z=readouts.predict(state,new[arm]['x']);c.require(z.shape==(len(new[arm]['x']),6),'training forward interface')
        return dict(task_id=task['id'],arm=arm,new_fit=fresh,reused_old=False,path=c.rel(p),sha256=c.sha(p),
            metadata_path=c.rel(mp),metadata_sha256=c.sha(mp),risk_audit=audit,optimizer_seconds=log.get('seconds'),
            lbfgs_updates=log['lbfgs_updates'],function_evaluations=log['function_evaluations'],newton_updates=log['newton_updates'],
            accepted=True,role_target=task['role_target'],query_deployment=task['query_deployment'])
    t=time.perf_counter();entries+=_parallel([lambda arm=arm:fit_one(arm) for arm in c.NEW]);fit_seconds=time.perf_counter()-t
    c.require(len(entries)==8 and {e['arm'] for e in entries}==set(c.ARMS),'eight pilot endpoints')
    timing=dict(task_id=task['id'],prepare_seconds=prepare_seconds,old_audit_seconds=old_seconds,
        four_fit_wall_seconds=fit_seconds,total_seconds=time.perf_counter()-started,
        new_fits=sum(e['new_fit'] for e in entries),old_reused=4,query_reads=0)
    c.write(directory/'registry.json',dict(endpoints=entries));c.write(directory/'timing.json',timing)
    files=[bridge_path,directory/'bridge-audit.json',directory/'material-audit.json',material_path,directory/'registry.json',directory/'timing.json']
    for e in entries:
        if e['reused_old']:continue
        files += [c.ROOT/e['path'],c.ROOT/e['metadata_path'],(c.ROOT/e['path']).with_suffix('.complete.json')]
    if not c.fs(marker).exists():c.seal(marker,files,task_id=task['id'],contract_sha256=contract_sha,models=8,new_fits=4,
        old_reused=4,source_query_reads=0,actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,timing=timing)
    return dict(entries=entries,timing=timing,audit=built['audit'],bridge_audit=bridge_audit,complete_path=marker)

def synthetic_lifecycle():
    """Exercise own matrix/barriers and actual file persistence, never source query."""
    p=c.OUT/'engineering/lifecycle';p.mkdir(parents=True,exist_ok=True)
    tasks=['t%03d'%i for i in range(120)];expected={(t,a) for t in tasks for a in c.ARMS}
    def gate(rows,kind):
        c.require(kind=='models' and len(rows)==960 and len(set(rows))==960 and set(rows)==expected,'960 exact endpoints')
        return True
    gate(list(expected),'models');negatives=0
    for bad in [list(expected)[:-1],list(expected)[:-1]+[list(expected)[0]]]:
        try:gate(bad,'models')
        except RuntimeError:negatives+=1
    c.require(negatives==2,'partial/duplicate model gate rejected')
    predictions=[(t,a,v) for t in tasks for a in c.ARMS for v in range(24)]
    def prediction_gate(rows):
        c.require(len(rows)==23040 and len(set(rows))==23040 and set((t,a) for t,a,v in rows)==expected
            and all(set(v for tt,aa,v in rows if tt==t and aa==a)==set(range(24)) for t,a in expected),
            '23040 exact unlabelled predictions')
        return True
    class Stage:
        def __init__(self):self.models=False;self.predictions=False
        def post(self):c.require(self.models,'post before global models')
        def labels(self):c.require(self.models and self.predictions,'labels before global predictions')
    stage=Stage();stage_negatives=0
    for action in [stage.post,stage.labels]:
        try:action()
        except RuntimeError:stage_negatives+=1
    stage.models=gate(list(expected),'models');stage.post()
    try:stage.labels()
    except RuntimeError:stage_negatives+=1
    stage.predictions=prediction_gate(predictions);stage.labels()
    c.require(stage_negatives==3,'query/label barriers rejected premature access')
    try:prediction_gate(predictions[:-1])
    except RuntimeError:stage_negatives+=1
    c.require(stage_negatives==4,'incomplete predictions rejected')
    c.immutable(p/'start.json',dict(started=True,full_authorized=False));c.write(p/'exit.json',dict(stopped=True,training=False))
    c.require(c.read(p/'exit.json')['stopped'],'safe stop readback')
    c.immutable(p/'resume.json',dict(reused_start=True));c.seal(p/'complete.json',[p/'start.json',p/'exit.json',p/'resume.json'],
        models_synthetic=960,predictions_synthetic=23040,source_reads=0)
    c.verify_receipt(p/'complete.json')
    return dict(passed=True,expected_models=960,expected_predictions=960*24,partial_and_duplicate_rejected=True,
        post_and_label_premature_access_rejected=True,all_predictions_unique=True,incomplete_predictions_rejected=True,
        actual_source_query_loader_present=False,full_authorized=False,source_reads=0,new_training=False)
