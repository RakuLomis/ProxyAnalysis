"""MPB1 seven-arm global barriers, post-only inference and training ledgers."""
from __future__ import annotations
import numpy as np
import pandas as pd
import torch
import common as c
import materials
import pipeline
import readouts
from full_runtime import FULL

POST_COLUMNS=['visit_id']+['Z167-POS_x%03d'%i for i in range(167)]

def frame_save(path,value):
    from io import BytesIO
    b=BytesIO();value.to_parquet(b,index=False);c.atomic(path,b.getvalue())

def model_barrier(cfg,results):
    expected={(t['id'],a) for t in cfg['source_tasks'] for a in c.ARMS};entries=[];files={}
    for r in results:
        receipt=c.verify_receipt(r['complete_path']);files[c.rel(r['complete_path'])]=c.sha(r['complete_path'])
        files.update(receipt['files'])
        for e in r['entries']:
            item=dict(e,source_task_id=e['task_id'],endpoint_id=e['task_id']+'::'+e['arm'])
            for pk,hk in [('path','sha256'),('metadata_path','metadata_sha256')]:
                c.checked(c.ROOT/e[pk],e[hk],'global accepted model');files[e[pk]]=e[hk]
            entries.append(item)
    order={t['id']:i for i,t in enumerate(cfg['source_tasks'])}
    entries.sort(key=lambda e:(order[e['source_task_id']],c.ARMS.index(e['arm'])))
    actual=[(e['source_task_id'],e['arm']) for e in entries]
    c.require(len(entries)==len(set(actual))==840 and set(actual)==expected,'all 840 seven-arm endpoints')
    c.immutable(FULL/'models-complete.json',dict(passed=True,files=files,contract_sha256=c.sha(FULL/'contract.json'),
        models=840,source_tasks=120,source_task_ids=[t['id'] for t in cfg['source_tasks']],endpoint_registry=entries,
        scoped_new_models=480,old_reference_models=360,query_reads=0,actual_H_reads=0,
        source_query_pre_reads=0,target_U_training_numeric_reads=0))
    return entries

def load_state(entry):
    p=c.checked(c.ROOT/entry['path'],entry['sha256'],'frozen inference parameter')
    c.checked(c.ROOT/entry['metadata_path'],entry['metadata_sha256'],'frozen inference sidecar')
    state=torch.load(p,map_location='cuda',weights_only=True)
    c.event(operation='frozen_state_for_post_inference',numerical=True,source_task_id=entry['source_task_id'],arm=entry['arm'],path=entry['path'])
    return state

@torch.no_grad()
def infer(task,bundle,frame,entries,state_loader=load_state):
    c.require(list(frame)==POST_COLUMNS and len(frame)==24 and frame.visit_id.is_unique,'raw post-only query schema')
    raw=frame[POST_COLUMNS[1:]].to_numpy(np.float64);mu,scale=bundle['mu'],bundle['scale']
    c.require(np.isfinite(raw).all() and mu.shape==scale.shape==(167,) and mu.is_cuda and mu.dtype==scale.dtype==torch.float64
        and bool(torch.isfinite(mu).all()) and bool(torch.isfinite(scale).all()) and bool((scale>0).all()),'frozen training coordinate')
    x=(torch.as_tensor(raw,device='cuda',dtype=torch.float64)-mu)/scale
    c.require(len(entries)==7 and {e['arm'] for e in entries}==set(c.ARMS),'complete same-query seven arms')
    parts=[]
    for e in entries:
        c.require(e['source_task_id']==task['id'] and e['accepted'],'accepted task state')
        state=state_loader(e)
        for key in ('mu','scale'):
            if key in state:c.require(torch.equal(state[key],bundle[key]),'model original '+key)
        z=readouts.predict(state,x);lp=z.log_softmax(1);p=lp.exp()
        zs,lps,ps=[v.cpu().numpy() for v in (z,lp,p)]
        parts.append(pd.DataFrame(dict(source_task_id=task['id'],parent_role_id=task['parent_role_id'],
            role_target=task['role_target'],query_deployment=task['query_deployment'],group=task['group'],arm=e['arm'],
            endpoint_id=e['endpoint_id'],visit_id=frame.visit_id.astype(str).tolist(),prediction=zs.argmax(1),
            **{'score'+str(j):zs[:,j] for j in range(6)},**{'logp'+str(j):lps[:,j] for j in range(6)},
            **{'p'+str(j):ps[:,j] for j in range(6)})))
    return pd.concat(parts,ignore_index=True)

def predict(cfg,entries,training_reader,query_reader):
    parts=[];files=[]
    for i,task in enumerate(cfg['source_tasks'],1):
        c.guard();raw=query_reader.load_post(task,FULL/'models-complete.json');bundle=training_reader.load_bundle(task)
        d=infer(task,bundle,raw,[e for e in entries if e['source_task_id']==task['id']])
        c.require(len(d)==168,'168 frozen predictions per task')
        p=FULL/'predictions'/task['id']/'predictions.parquet';frame_save(p,d);files.append(p);parts.append(d)
        if i==1 or i%10==0:c.progress('MPB1_full_post_prediction',completed=i,total=120)
    frame=pd.concat(parts,ignore_index=True)
    c.require(len(frame)==20160 and not frame.duplicated(['source_task_id','arm','visit_id']).any(),'all unique predictions')
    c.seal(FULL/'predictions-complete.json',files,contract_sha256=c.sha(FULL/'contract.json'),models=840,source_tasks=120,
        source_task_ids=[t['id'] for t in cfg['source_tasks']],rows=20160,labels_read=False,
        models_complete_sha256=c.sha(FULL/'models-complete.json'),prediction_files=[c.rel(p) for p in files])
    return frame

def score(cfg,predictions,reader):
    labels=[]
    for task in cfg['source_tasks']:
        f=reader.load_labels(task,FULL/'predictions-complete.json').copy();f['source_task_id']=task['id'];labels.append(f)
    labels=pd.concat(labels,ignore_index=True)
    c.require(len(labels)==2880 and not labels.duplicated(['source_task_id','visit_id']).any(),'all source labels after prediction gate')
    scored=predictions.merge(labels,on=['source_task_id','visit_id'],how='left',validate='many_to_one')
    c.require(len(scored)==20160 and scored.label_id.notna().all(),'score row matching')
    p=FULL/'scoring/scored.parquet';frame_save(p,scored)
    c.seal(FULL/'scoring/complete.json',[p,FULL/'predictions-complete.json'],contract_sha256=c.sha(FULL/'contract.json'),
        rows=20160,labels_after_all_predictions=True)
    return scored

@torch.no_grad()
def training_diagnostics(task,reader):
    """Frozen legal training matrices only, no fitting or query input."""
    bundle=reader.load_bundle(task);datasets=materials.build(task,bundle['datasets'])['datasets'];rows=[]
    for arm,data in datasets.items():
        for label in range(6):
            take=data['y']==label;x=data['x'][take];w=data['mass'][take];w=w/w.sum();mean=w@x
            variance=(w[:,None]*(x-mean).square()).sum(0)
            for block,sl in [('Full167',slice(0,167)),('H96',slice(0,96)),('T11',slice(96,107)),('Q60-POS',slice(107,167))]:
                rows.append(dict(source_task_id=task['id'],query_deployment=task['query_deployment'],group=task['group'],
                    arm=arm,class_id=label,is_U=label in task['missing'],block=block,trace=float(variance[sl].sum()),
                    mean_RMS=float(mean[sl].square().mean().sqrt()),rows=int(take.sum()),
                    original_class_mass=float(data['mass'][take].sum()),
                    interpretation='weighted empirical class distribution; not causal feature importance'))
    return rows

def synthetic():
    rng=np.random.default_rng(2026102907);raw=rng.normal(size=(24,167));mu=rng.normal(size=167);scale=rng.uniform(.5,2.,167)
    task=dict(id='synthetic',parent_role_id='parent',role_target='organizer',query_deployment='pseudo',group='G0')
    bundle=dict(mu=torch.tensor(mu,device='cuda'),scale=torch.tensor(scale,device='cuda'))
    f=pd.DataFrame(raw,columns=POST_COLUMNS[1:]);f.insert(0,'visit_id',['v'+str(i) for i in range(24)])
    states={a:dict(weight=torch.tensor(rng.normal(size=(6,167)),device='cuda'),bias=torch.tensor(rng.normal(size=6),device='cuda')) for a in c.ARMS}
    entries=[dict(source_task_id='synthetic',arm=a,endpoint_id='synthetic::'+a,accepted=True) for a in c.ARMS]
    value=infer(task,bundle,f,entries,lambda e:states[e['arm']]);error=0.
    for arm in c.ARMS:
        expected=((raw-mu)/scale)@states[arm]['weight'].cpu().numpy().T+states[arm]['bias'].cpu().numpy()
        actual=value[value.arm==arm][['score'+str(j) for j in range(6)]].to_numpy()
        error=max(error,float(np.max(np.abs(expected-actual))))
    c.require(error<1e-10 and len(value)==168,'independent CUDA/NumPy post standardization and forward')
    denied=[]
    for name in ['label_id','content_id','is_U','pre','parent_token']:
        bad=f.copy();bad[name]=0
        try:infer(task,bundle,bad,entries,lambda e:states[e['arm']])
        except RuntimeError:denied.append(name)
    c.require(len(denied)==5,'extra privileged input fields rejected')
    return dict(passed=True,numpy_forward_error=error,synthetic_predictions=168,source_reads=0,forbidden_fields_rejected=denied)
