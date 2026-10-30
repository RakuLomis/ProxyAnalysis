"""All-model/all-prediction barriers and original-coordinate post inference."""
from __future__ import annotations
import time
import numpy as np
import pandas as pd
import torch
import common as c
import pipeline
import readouts
from full_runtime import FULL

POST_COLUMNS=['visit_id']+['Z167-POS_x%03d'%i for i in range(167)]

def model_barrier(cfg,results):
    expected={(t['id'],a) for t in cfg['source_tasks'] for a in c.ARMS};entries=[];files={}
    for r in results:
        task_receipt=c.verify_receipt(r['complete_path']);files[c.rel(r['complete_path'])]=c.sha(r['complete_path'])
        for p,h in task_receipt['files'].items():files[p]=h
        for e in r['entries']:
            value=dict(e,source_task_id=e['task_id'],endpoint_id=e['task_id']+'::'+e['arm'])
            for pk,hk in [('path','sha256'),('metadata_path','metadata_sha256')]:
                c.checked(c.ROOT/e[pk],e[hk],'global accepted model member');files[e[pk]]=e[hk]
            entries.append(value)
    order={t['id']:i for i,t in enumerate(cfg['source_tasks'])}
    entries.sort(key=lambda e:(order[e['source_task_id']],c.ARMS.index(e['arm'])))
    identities=[(e['source_task_id'],e['arm']) for e in entries]
    c.require(len(entries)==960 and len(set(identities))==960 and set(identities)==expected,'all 960 original/new endpoints')
    receipt=dict(passed=True,files=files,contract_sha256=c.sha(FULL/'contract.json'),models=960,source_tasks=120,
        source_task_ids=[t['id'] for t in cfg['source_tasks']],endpoint_registry=entries,
        scoped_new_models=480,old_reference_models=480,source_query_reads=0,actual_H_reads=0,
        source_query_pre_reads=0,target_U_training_numeric_reads=0)
    c.immutable(FULL/'models-complete.json',receipt);return entries

def load_state(entry):
    p=c.checked(c.ROOT/entry['path'],entry['sha256'],'frozen accepted inference state')
    c.checked(c.ROOT/entry['metadata_path'],entry['metadata_sha256'],'frozen accepted inference sidecar')
    state=torch.load(p,map_location='cuda',weights_only=True)
    c.event(operation='frozen_state_for_post_inference',numerical=True,source_task_id=entry['source_task_id'],
        arm=entry['arm'],path=entry['path'])
    return state

@torch.no_grad()
def infer(task,bundle,frame,entries,state_loader=load_state):
    c.require(list(frame.columns)==POST_COLUMNS and len(frame)==24 and frame.visit_id.is_unique,'post-only raw summary interface')
    mu,scale=bundle['mu'],bundle['scale']
    c.require(mu.shape==scale.shape==(167,) and mu.is_cuda and mu.dtype==scale.dtype==torch.float64
        and bool(torch.isfinite(mu).all()) and bool(torch.isfinite(scale).all()) and bool((scale>0).all()),'frozen training coordinate')
    raw=frame[POST_COLUMNS[1:]].to_numpy(np.float64)
    c.require(np.isfinite(raw).all(),'finite true raw post')
    x=(torch.as_tensor(raw,device='cuda',dtype=torch.float64)-mu)/scale
    c.require({e['arm'] for e in entries}==set(c.ARMS) and len(entries)==8,'all eight same-query arms')
    parts=[]
    for e in entries:
        c.require(e['source_task_id']==task['id'] and e['accepted'],'frozen task parameter source')
        state=state_loader(e)
        for key in ['mu','scale']:
            if key in state:c.require(torch.equal(state[key],bundle[key]),'old model exact training '+key)
        z=readouts.predict(state,x);lp=z.log_softmax(1);probs=lp.exp()
        arrays=[v.detach().cpu().numpy() for v in (z,lp,probs)];zs,lps,ps=arrays
        parts.append(pd.DataFrame(dict(source_task_id=task['id'],parent_role_id=task['parent_role_id'],
            role_target=task['role_target'],query_deployment=task['query_deployment'],group=task['group'],
            arm=e['arm'],endpoint_id=e['endpoint_id'],visit_id=frame.visit_id.astype(str).tolist(),prediction=zs.argmax(1),
            **{'score'+str(j):zs[:,j] for j in range(6)},**{'logp'+str(j):lps[:,j] for j in range(6)},
            **{'p'+str(j):ps[:,j] for j in range(6)})))
    return pd.concat(parts,ignore_index=True)

def predict(cfg,entries,training_reader,query_reader):
    allparts=[];files=[]
    for index,task in enumerate(cfg['source_tasks'],1):
        c.guard();frame=query_reader.load_post(task,FULL/'models-complete.json');bundle=training_reader.bundle(task)
        result=infer(task,bundle,frame,[e for e in entries if e['source_task_id']==task['id']])
        p=FULL/'predictions'/task['id']/'predictions.parquet';pipeline.frame_save(p,result);files.append(p);allparts.append(result)
        if index==1 or index%10==0:c.progress('SPB1_full_post_prediction',completed=index,total=120)
    d=pd.concat(allparts,ignore_index=True)
    c.require(len(d)==23040 and not d.duplicated(['source_task_id','arm','visit_id']).any(),'complete frozen predictions')
    c.seal(FULL/'predictions-complete.json',files,contract_sha256=c.sha(FULL/'contract.json'),source_tasks=120,
        source_task_ids=[t['id'] for t in cfg['source_tasks']],models=960,rows=23040,labels_read=False,
        models_complete_sha256=c.sha(FULL/'models-complete.json'),prediction_files=[c.rel(p) for p in files])
    return d

def score(cfg,predictions,reader):
    labels=[]
    for task in cfg['source_tasks']:
        f=reader.load_labels(task,FULL/'predictions-complete.json');f=f.copy();f['source_task_id']=task['id'];labels.append(f)
    truth=pd.concat(labels,ignore_index=True)
    c.require(len(truth)==2880 and not truth.duplicated(['source_task_id','visit_id']).any(),'exact source labels after prediction gate')
    scored=predictions.merge(truth,on=['source_task_id','visit_id'],validate='many_to_one',how='left')
    c.require(len(scored)==23040 and scored.label_id.notna().all(),'all predictions matched labels')
    p=FULL/'scoring/scored.parquet';pipeline.frame_save(p,scored)
    c.seal(FULL/'scoring/complete.json',[p,FULL/'predictions-complete.json'],rows=23040,
        contract_sha256=c.sha(FULL/'contract.json'),labels_after_all_predictions=True)
    return scored

@torch.no_grad()
def feature_diagnostics(task,reader):
    """Descriptive training-only diagonal covariances, no new fitting."""
    bundle=reader.bundle(task);directory=c.OUT/'tasks'/task['id']
    own=torch.load(c.fs(directory/'materials.pt'),weights_only=True,map_location='cuda')['datasets']
    datasets={a:bundle['datasets'][name] for a,name in pipeline.OLD_NAMES.items()};datasets.update(own)
    output=[]
    for arm,d in datasets.items():
        for label in task['missing']:
            ix=torch.nonzero(d['y']==label).flatten();x=d['x'][ix];w=d['mass'][ix];w=w/w.sum();mean=w@x
            total=(w[:,None]*(x-mean).square()).sum(0);between=None;within=None
            if arm=='RR':between=total;within=torch.zeros_like(total)
            elif 'members' in d:
                members={int(r['row_index']):r for r in d['members']}
                parents=[str(members[int(j)]['parent_token']) for j in ix.cpu().tolist()]
                keys=sorted(set(parents));lookup={p:i for i,p in enumerate(keys)}
                code=torch.tensor([lookup[p] for p in parents],device='cuda',dtype=torch.long)
                indicator=torch.nn.functional.one_hot(code,len(keys)).T.to(torch.float64)
                pmass=indicator@w;pm=(indicator@(w[:,None]*x))/pmass[:,None]
                within=(w[:,None]*(x-pm[code]).square()).sum(0)
                between=(pmass[:,None]*(pm-mean).square()).sum(0)
                err=float((total-between-within).abs().max())
                c.require(err<=1e-10*max(1.,float(total.max())),'independent training block T=B+W')
            for block,sl in [('Full167',slice(0,167)),('H96',slice(0,96)),('T11',slice(96,107)),('Q60-POS',slice(107,167))]:
                output.append(dict(source_task_id=task['id'],query_deployment=task['query_deployment'],group=task['group'],
                    material=arm,class_id=int(label),block=block,T_T=float(total[sl].sum()),
                    T_B=None if between is None else float(between[sl].sum()),
                    T_W=None if within is None else float(within[sl].sum()),
                    within_definition='empirical same-parent mixture component; not physical noise' if arm=='MIX-P' else 'empirical parent M8' if arm!='S' else 'not defined for S pooled risk'))
    return output

def synthetic():
    """Compare the post-only CUDA forward with independent NumPy arithmetic."""
    rng=np.random.default_rng(2026102906);raw=rng.normal(size=(24,167));mu=rng.normal(size=167);scale=rng.uniform(.5,2.,167)
    task=dict(id='synthetic',parent_role_id='parent',role_target='organizer',query_deployment='pseudo',group='G0')
    bundle=dict(mu=torch.tensor(mu,device='cuda'),scale=torch.tensor(scale,device='cuda'))
    frame=pd.DataFrame(raw,columns=POST_COLUMNS[1:]);frame.insert(0,'visit_id',['v'+str(i) for i in range(24)])
    states={a:dict(weight=torch.tensor(rng.normal(size=(6,167)),device='cuda'),bias=torch.tensor(rng.normal(size=6),device='cuda')) for a in c.ARMS}
    entries=[dict(source_task_id='synthetic',arm=a,endpoint_id='synthetic::'+a,accepted=True) for a in c.ARMS]
    result=infer(task,bundle,frame,entries,lambda e:states[e['arm']]);error=0.
    for a in c.ARMS:
        expected=((raw-mu)/scale)@states[a]['weight'].cpu().numpy().T+states[a]['bias'].cpu().numpy()
        actual=result[result.arm==a][['score'+str(j) for j in range(6)]].to_numpy()
        error=max(error,float(np.max(np.abs(expected-actual))))
    c.require(error<1e-10 and len(result)==192,'independent post-only original coordinate forward')
    rejected=[]
    for key in ['label_id','content_id','is_U','pre','parent_token']:
        f=frame.copy();f[key]=0
        try:infer(task,bundle,f,entries,lambda e:states[e['arm']])
        except RuntimeError:rejected.append(key)
    c.require(len(rejected)==5,'privileged query fields rejected')
    return dict(passed=True,numpy_forward_error=error,synthetic_predictions=192,source_reads=0,forbidden_fields_rejected=rejected)
