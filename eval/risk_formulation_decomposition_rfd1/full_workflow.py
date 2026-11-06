"""RFD1 complete model/prediction seals and post-only frozen inference."""
from __future__ import annotations
from io import BytesIO
import json
import numpy as np
import pandas as pd
import torch
import common as c
import readouts
from full_runtime import FULL

def frame_save(path,frame):
    stream=BytesIO();frame.to_parquet(stream,index=False);c.atomic(path,stream.getvalue())

def seal_models(cfg,results,barriers):
    entries=[e for r in results for e in r['entries']]
    pairs=[(e['scope_id'],e['arm']) for e in entries]
    c.require(len(pairs)==len(barriers.expected) and set(pairs)==barriers.expected,
        'complete unique global models before writing seal')
    c.require(len(entries)==3780 and all(e['accepted'] for e in entries),'global complete accepted model registry')
    registry=FULL/'endpoint-registry.json';c.immutable(registry,dict(endpoints=entries))
    files=[registry,FULL/'contract.json',FULL/'contract-seal.json']+[r['complete_path'] for r in results]
    for level,n in [('source',2520),('outer',1260)]:
        selected=[e for e in entries if e['level']==level]
        c.require(len(selected)==n,'complete layer model count')
        path=FULL/'layers'/level/'models-complete.json'
        c.seal(path,[registry,*[r['complete_path'] for r in results if r['timing']['level']==level]],
            level=level,models=n,global_models_required_before_post=3780)
        files.append(path)
    c.seal(FULL/'models-complete.json',files,models=3780,source_models=2520,outer_models=1260,
        all_scopes=[s['id'] for s in cfg['scopes']],source_and_outer_sealed=True,post_reads_before_seal=0)
    barriers.seal_models(pairs)
    return entries

def load_state(entry):
    path=c.checked(c.ROOT/entry['path'],entry['sha256'],'qualified frozen inference parameter')
    c.event(operation='frozen_parameter_for_post_inference',scope_id=entry['scope_id'],arm=entry['arm'],
        path=entry['path'],numerical=False,data_scope='model-parameters')
    return torch.load(path,map_location='cuda',weights_only=True)

@torch.no_grad()
def infer(scope,raw,coords,entries):
    c.require(set(raw)=={'x','members','visit_ids'},'minimal evaluation payload without labels')
    x=raw['x'];visits=raw['visit_ids']
    c.require(x.shape==(24,167) and x.is_cuda and x.dtype==torch.float64 and bool(torch.isfinite(x).all()),'raw post CUDA64 x24x167')
    c.require(len(visits)==len(set(visits))==24 and len(entries)==21,'complete post identities and rule set')
    x=(x-coords['mu'])/coords['scale'];parts=[]
    deployment=scope.get('query_deployment',scope['target'])
    for entry in entries:
        c.guard();state=load_state(entry)
        for key in ('mu','scale'):
            if key in state:c.require(torch.equal(state[key],coords[key]),'frozen inference coordinate '+key)
        score=readouts.predict(state,x);logp=score.log_softmax(1);p=logp.exp();prediction=score.argmax(1)
        zs,lps,ps=score.cpu().numpy(),logp.cpu().numpy(),p.cpu().numpy()
        parts.append(pd.DataFrame(dict(level=scope['level'],scope_id=scope['id'],arm=entry['arm'],
            query_deployment=deployment,role_target=scope.get('role_target',scope['target']),group=scope['group'],visit_id=visits,
            prediction=prediction.cpu().numpy(),**{'score'+str(j):zs[:,j] for j in range(6)},
            **{'logp'+str(j):lps[:,j] for j in range(6)},**{'p'+str(j):ps[:,j] for j in range(6)})))
    frame=pd.concat(parts,ignore_index=True)
    c.require(len(frame)==504 and not set(['label_id','content_id','is_U','truth'])&set(frame),'label-free scope predictions')
    return frame

def predict_all(cfg,reader,entries,barriers):
    c.verify_receipt(FULL/'models-complete.json');barriers.allow_post()
    if c.fs(FULL/'predictions-complete.json').exists():
        prior=c.verify_receipt(FULL/'predictions-complete.json');parts=[];visits={}
        c.require(prior['rows']==90720 and prior['labels_read'] is False,'same sealed prediction coverage')
        for sid,path in zip([s['id'] for s in cfg['scopes']],prior['prediction_files']):
            frame=pd.read_parquet(c.fs(c.ROOT/path));c.require(set(frame.scope_id)=={sid},'sealed partition order')
            parts.append(frame);visits[sid]=frame.visit_id.drop_duplicates().tolist()
        frame=pd.concat(parts,ignore_index=True)
        barriers.seal_predictions(frame[['scope_id','arm','visit_id']].itertuples(index=False,name=None),visits)
        return frame
    results=[];partitions=[];visits={};registry={s['id']:[] for s in cfg['scopes']}
    for e in entries:registry[e['scope_id']].append(e)
    for i,scope in enumerate(cfg['scopes']):
        c.guard();raw=reader.post(scope);sid=scope['id'];visits[sid]=raw['visit_ids']
        cp=c.OUT/'scopes'/sid/'coordinates.pt'
        receipt=c.read(c.OUT/'scopes'/sid/'complete.json');path=c.checked(cp,receipt['files'][c.rel(cp)],'sealed same-scope coordinates')
        coords=torch.load(path,map_location='cuda',weights_only=True)
        frame=infer(scope,raw,coords,registry[sid]);path=FULL/'predictions'/sid/'predictions.parquet'
        frame_save(path,frame);partitions.append(path);results.append(frame)
        if (i+1)%12==0:c.progress('RFD1-post-inference',completed=i+1,total=180,prediction_rows=(i+1)*504)
    frame=pd.concat(results,ignore_index=True)
    observed=list(frame[['scope_id','arm','visit_id']].itertuples(index=False,name=None))
    expected={(sid,arm,v) for sid,arm in barriers.expected for v in visits[sid]}
    c.require(len(observed)==len(expected) and set(observed)==expected,
        'complete unique global predictions before writing seal')
    files=[FULL/'models-complete.json',*partitions]
    for level,n in [('source',60480),('outer',30240)]:
        c.require(int((frame.level==level).sum())==n,'exact layer prediction coverage')
        path=FULL/'layers'/level/'predictions-complete.json'
        c.seal(path,[FULL/'models-complete.json',*[p for p,s in zip(partitions,cfg['scopes']) if s['level']==level]],
            level=level,rows=n,labels_read=False)
        files.append(path)
    c.seal(FULL/'predictions-complete.json',files,rows=90720,models=3780,labels_read=False,
        prediction_files=[c.rel(p) for p in partitions],all_layers_before_labels=True)
    barriers.seal_predictions(observed,visits)
    return frame

def score_all(cfg,predictions,reader,barriers):
    c.verify_receipt(FULL/'predictions-complete.json');barriers.allow_labels();parts=[]
    if c.fs(FULL/'scoring/complete.json').exists():
        prior=c.verify_receipt(FULL/'scoring/complete.json')
        c.require(prior['rows']==90720 and prior['labels_after_all_predictions'] is True,'same sealed scored coverage')
        return pd.read_parquet(c.fs(FULL/'scoring/scored.parquet'))
    for scope in cfg['scopes']:
        if scope['id'] not in reader._post_visits:
            # A post seal may survive an interrupted label phase. Re-open only
            # the permitted post capability to re-establish its identity set;
            # no classifier is executed and no pre capability is introduced.
            raw=reader.post(scope)
            expected=set(predictions.loc[predictions.scope_id.eq(scope['id']),'visit_id'])
            c.require(set(raw['visit_ids'])==expected,'restored sealed post identity set')
        d=reader.labels(scope).copy();d['scope_id']=scope['id'];parts.append(d)
    labels=pd.concat(parts,ignore_index=True)
    c.require(len(labels)==4320 and not labels.duplicated(['scope_id','visit_id']).any(),'all180x24 labels after prediction seal')
    scored=predictions.merge(labels[['scope_id','visit_id','content_id','label_id','is_U']],on=['scope_id','visit_id'],
        how='left',validate='many_to_one')
    c.require(len(scored)==90720 and scored.label_id.notna().all(),'complete label join after all-layer prediction seal')
    path=FULL/'scoring/scored.parquet';frame_save(path,scored)
    c.seal(FULL/'scoring/complete.json',[path,FULL/'predictions-complete.json'],rows=90720,
        labels_after_all_predictions=True,pre_reads=0,target_U_training_reads=0)
    return scored

def historical_replay(cfg,scored):
    """Frozen old predictions only after this round scoring has been sealed."""
    c.verify_receipt(FULL/'scoring/complete.json');rows=[]
    mapping={'source':{'S-4':'S','P-C0-D50-BRR-MR':'F-P','G-FP':'F-G','RR-0':'F-RR'},
        'outer':{'S-4':'S-4','P-C1-D05-BOLD-MN':'L-P-4','P-C0-D50-BRR-MR':'F-P','G-FP':'F-G','RR-0':'F-RR'}}
    for level,aliases in mapping.items():
        descriptor=cfg['historical_replay'][level]['scored']
        path=c.checked(c.ROOT/descriptor['path'],descriptor['sha256'],'old scored predictions after new global scoring seal')
        old=pd.read_parquet(path)
        sid='source_task_id' if level=='source' else 'role_id';old=old.rename(columns={sid:'scope_id'})
        c.require({'scope_id','arm','visit_id'}<=set(old),'historical identity schema')
        now=scored[scored.level==level]
        for arm,origin in aliases.items():
            a=now[now.arm==arm].copy();b=old[old.arm==origin].copy()
            joined=a.merge(b,on=['scope_id','visit_id'],suffixes=('_new','_old'),validate='one_to_one')
            c.require(len(joined)==len(a)==len(b),'historical complete common-arm identity coverage')
            fields=[key for key in ['score'+str(j) for j in range(6)]+['logp'+str(j) for j in range(6)]+['p'+str(j) for j in range(6)]
                if key+'_old' in joined and key+'_new' in joined]
            c.require(len(fields)>=12,'historical scores/log-probability source schema')
            errors={k:float(np.abs(joined[k+'_new'].to_numpy()-joined[k+'_old'].to_numpy()).max()) for k in fields}
            c.require(max(errors.values())<1e-10,'old corner frozen post forward reproducibility')
            rows.append(dict(level=level,arm=arm,original_arm=origin,rows=len(joined),max_error=max(errors.values()),passed=True))
    rows.append(dict(level='source',arm='P-C1-D05-BOLD-MN',original_arm=None,rows=0,
        max_error=None,passed=None,note='new source same-risk analogue; no historical source LP endpoint'))
    path=FULL/'diagnostics/historical-prediction-replay.json';c.immutable(path,rows)
    return rows

def synthetic():
    """Forward coordinates and centering checked without any data package."""
    x=torch.arange(24*167,device='cuda',dtype=torch.float64).reshape(24,167)/1000
    w=torch.arange(6*167,device='cuda',dtype=torch.float64).reshape(6,167)/10000
    b=torch.arange(6,device='cuda',dtype=torch.float64)/100
    z=readouts.predict(dict(weight=w,bias=b),x)
    expected=x.cpu().numpy()@w.cpu().numpy().T+b.cpu().numpy()
    error=float(np.abs(z.cpu().numpy()-expected).max());c.require(error<1e-10,'artificial independent post-only affine forward')
    return dict(passed=True,max_numpy_forward_error=error,real_package_reads=0,model_fits=0)
