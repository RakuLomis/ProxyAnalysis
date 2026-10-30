"""MPB1 post-seal scoring and shared-content statistics, with no input reader.

The caller supplies an already globally sealed, labelled score frame. Outputs
use full six-class confusion matrices before selecting U or C class F1 values.
No generator, classifier, optimizer, historical controller or query reader is
imported. Seven LR endpoints remain physical single-seed endpoints.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
import hashlib
import json
import math
import os
import uuid

import numpy as np
import pandas as pd

VERSION='MPB1-shared-source-content-statistics-v1'
ARMS=('T-RR','T-P','T-G','F-RR','F-P','F-G','S')
REFERENCES=('F-RR','S','F-G','T-P')
PROTOCOLS=('shadowsocks','vless','trojan','vmess')
MASKS={'G0':[2,4],'G1':[0,3],'G2':[1,5]}
LABELS=('bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback')
BOOTSTRAP_SEED=2026102903
DRAWS=10000
COVERAGE=1.-.05/5
METRICS=('F1_U','F1_C','F1_all','accuracy_U','accuracy_C','accuracy_all',
         'CE_U','CE_C','CE_all','Brier_U','Brier_C','Brier_all',
         'correct_U','correct_C','correct_all','errors_U','errors_C','errors_all',
         'C_to_U','U_to_C','U_internal_wrong','C_internal_wrong')
COUNT_COLUMNS=('both_correct','repaired','new_error','both_wrong','changed','wrong_to_wrong_changed',
               'new_U_to_C','repaired_U_to_C','new_C_to_U','repaired_C_to_U',
               'new_U_internal','repaired_U_internal','new_C_internal','repaired_C_internal')


def require(value,message):
    if not bool(value):raise RuntimeError('MPB1 statistics '+message)


def _fs(path):
    value=str(Path(path).absolute())
    if os.name=='nt' and not value.startswith('\\\\?\\'):
        value='\\\\?\\UNC\\'+value[2:] if value.startswith('\\\\') else '\\\\?\\'+value
    return Path(value)


def _clean(value):
    if isinstance(value,dict):return {str(k):_clean(v) for k,v in value.items()}
    if isinstance(value,(list,tuple,np.ndarray)):return [_clean(v) for v in value]
    if isinstance(value,np.generic):return _clean(value.item())
    if isinstance(value,float) and not math.isfinite(value):return None
    if isinstance(value,Path):return str(value)
    return value


def _put(path,value):
    path=_fs(path);path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        require(path.read_bytes()==value,'immutable unequal output exists: '+str(path))
        return
    temporary=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    with temporary.open('wb') as stream:
        stream.write(value);stream.flush();os.fsync(stream.fileno())
    os.replace(temporary,path)


def _json(path,value):
    _put(path,(json.dumps(_clean(value),ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf-8'))


def _frame(path,value):
    stream=BytesIO();value.to_parquet(stream,index=False);_put(path,stream.getvalue())


def _array(path,value):
    stream=BytesIO();np.save(stream,value,allow_pickle=False);_put(path,stream.getvalue())


def _sha(path):
    h=hashlib.sha256()
    with _fs(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def _input_signature(frame,cfg):
    """Bind idempotent output reuse to these exact sealed scores and tasks."""
    columns=sorted(['source_task_id','parent_role_id','role_target','query_deployment','group','arm','visit_id',
                    'prediction','content_id','label_id','protocol','is_U']+
                   [prefix+str(j) for prefix in ('score','logp','p') for j in range(6)])
    require(set(columns)<=set(frame),'input signature scored schema')
    digest=hashlib.sha256()
    digest.update(json.dumps([(column,str(frame[column].dtype)) for column in columns]).encode())
    digest.update(pd.util.hash_pandas_object(frame[columns],index=False).to_numpy(np.uint64).tobytes())
    tasks=cfg.get('source_tasks',cfg.get('tasks',[]))
    registry=[{key:task[key] for key in ('id','parent_role_id','role_target','query_deployment','group','validation_contents')}
              for task in tasks]
    digest.update(json.dumps(registry,sort_keys=True,ensure_ascii=False).encode('utf-8'))
    return digest.hexdigest()


def truth(frame):
    y=frame.label_id.map(dict(zip(LABELS,range(6))))
    require(y.notna().all(),'canonical six business labels')
    return y.to_numpy(np.int64)


def validate(frame,cfg):
    needed={'source_task_id','parent_role_id','role_target','query_deployment','group','arm','visit_id',
            'prediction','content_id','label_id','protocol','is_U'}
    needed|={prefix+str(j) for prefix in ('score','logp','p') for j in range(6)}
    require(needed<=set(frame) and not frame[list(needed)].isna().any().any(),'complete finite scored schema')
    require(len(frame)==20160 and frame.source_task_id.nunique()==120 and set(frame.arm)==set(ARMS),
            'complete 120-task seven-arm scope')
    require(not frame.duplicated(['source_task_id','arm','visit_id']).any()
            and frame.groupby(['source_task_id','arm']).size().eq(24).all(),'single physical LR per arm/task')
    if 'seed' in frame:require(frame.seed.fillna(0).eq(0).all(),'LR has only physical seed zero')
    require(set(frame.query_deployment)==set(PROTOCOLS) and set(frame.group)==set(MASKS)
            and frame.protocol.eq(frame.query_deployment).all(),'actual query deployment, not role organizer')
    require(frame.is_U.isin([True,False]).all(),'boolean U scope')
    tasks={task['id']:task for task in cfg.get('source_tasks',cfg.get('tasks',[]))}
    require(len(tasks)==120 and set(frame.source_task_id)==set(tasks),'registered source task identity')
    for tid,part in frame.groupby('source_task_id',sort=False):
        task=tasks[tid]
        for key in ('parent_role_id','role_target','query_deployment','group'):
            require(part[key].nunique()==1 and part[key].iloc[0]==task[key],'fixed task '+key)
        visits=part[['visit_id','content_id','label_id','is_U']].drop_duplicates()
        require(len(visits)==24 and visits.content_id.nunique()==visits.label_id.nunique()==6
                and visits.groupby('content_id').size().eq(4).all()
                and int(visits.is_U.sum())==8 and set(visits.content_id)==set(task['validation_contents']),
                'each task six whole contents, four repeats, U8/C16')
        require(np.array_equal(np.isin(truth(part),MASKS[task['group']]),part.is_U.to_numpy(bool)),
                'U membership is registered class mask')
    scopes=frame[['source_task_id','query_deployment','group']].drop_duplicates()
    require(scopes.groupby(['query_deployment','group']).size().eq(10).all(),'ten task exposures in each deployment/mask')
    contents=frame[['content_id','label_id']].drop_duplicates()
    visits=frame[['visit_id','content_id','label_id','protocol']].drop_duplicates()
    require(len(contents)==18 and contents.groupby('label_id').size().eq(3).all(), 'three global query contents per business')
    require(len(visits)==288 and visits.visit_id.is_unique
            and visits.groupby(['protocol','content_id']).size().eq(4).all(),'288 actual visits; repetitions not independent contents')
    z=frame[['score'+str(i) for i in range(6)]].to_numpy(float)
    lp=frame[['logp'+str(i) for i in range(6)]].to_numpy(float)
    p=frame[['p'+str(i) for i in range(6)]].to_numpy(float)
    require(np.isfinite(np.concatenate([z,lp,p],axis=1)).all(),'finite scores, log probabilities and probabilities')
    centered=z-z.max(1,keepdims=True);expected=centered-np.log(np.exp(centered).sum(1,keepdims=True))
    error=float(np.abs(lp-expected).max())
    require(error<=1e-10 and np.abs(np.exp(lp)-p).max()<=1e-10 and np.abs(p.sum(1)-1).max()<=1e-10
            and np.array_equal(z.argmax(1),frame.prediction.to_numpy(int)),'frozen logits/logsoftmax/argmax replay')
    return dict(passed=True,source_tasks=120,arms=7,models=840,prediction_rows=20160,
                task_visit_events_per_arm=2880,U_events_per_arm=960,C_events_per_arm=1920,
                unique_query_visits=288,contents=18,seed=0,logsoftmax_error=error)


def row_diagnostics(frame):
    data=frame.copy();y=truth(data);ix=np.arange(len(data))
    z=data[['score'+str(i) for i in range(6)]].to_numpy(float)
    lp=data[['logp'+str(i) for i in range(6)]].to_numpy(float)
    p=data[['p'+str(i) for i in range(6)]].to_numpy(float)
    competitors=z.copy();competitors[ix,y]=-np.inf;other=competitors.argmax(1)
    center=z-z.mean(1,keepdims=True)
    data['true_class']=y;data['correct']=data.prediction.to_numpy(int)==y
    data['predicted_U']=np.asarray([int(pred) in MASKS[group] for pred,group in zip(data.prediction,data.group)])
    data['CE']=-lp[ix,y];data['Brier']=((p-np.eye(6)[y])**2).sum(1)
    data['confidence']=p.max(1);data['true_probability']=p[ix,y]
    data['true_margin']=z[ix,y]-z[ix,other]
    data['top_two_margin']=np.sort(z,axis=1)[:,-1]-np.sort(z,axis=1)[:,-2]
    data['linear_margin']=data['true_margin'];data['Fourier_margin']=0.
    data['linear_RMS']=np.sqrt((center**2).mean(1));data['Fourier_RMS']=0.;data['total_RMS']=data['linear_RMS']
    data['entropy']=-(p*lp).sum(1)
    return data


def f1(cm):
    tp=np.diagonal(cm,axis1=-2,axis2=-1)
    denominator=cm.sum(-1)+cm.sum(-2)
    return np.divide(2*tp,denominator,out=np.zeros_like(tp,dtype=float),where=denominator>0)


def count_cube(frame):
    contents=sorted(frame.content_id.unique());cmap={c:i for i,c in enumerate(contents)}
    cube=np.zeros((4,3,7,18,6,6),dtype=np.float64)
    p=frame.query_deployment.map(dict(zip(PROTOCOLS,range(4)))).to_numpy(int)
    g=frame.group.map(dict(zip(MASKS,range(3)))).to_numpy(int)
    a=frame.arm.map(dict(zip(ARMS,range(8)))).to_numpy(int)
    c=frame.content_id.map(cmap).to_numpy(int)
    np.add.at(cube,(p,g,a,c,frame.true_class.to_numpy(int),frame.prediction.to_numpy(int)),1.)
    require(cube.sum()==len(frame),'confusion-content cube row accounting')
    return contents,cube


def _from_cm(cm):
    # All input confusion matrices already include C->U and U->C errors.
    ff=f1(cm)
    return np.stack([np.take(ff[:,:,gi],MASKS[group],axis=-1).mean(-1).mean(1)
                     for gi,group in enumerate(MASKS)],axis=1).mean(1)


def estimand_numpy(cube,mult=None):
    cm=cube.sum(axis=3)[None] if mult is None else np.einsum('bc,pgacij->bpgaij',mult,cube,optimize=True)
    result=_from_cm(cm)
    return result[0] if mult is None else result


def multiplicities(contents,labels,draws=DRAWS):
    require(len(contents)==18,'fixed eighteen content clusters')
    rng=np.random.default_rng(BOOTSTRAP_SEED);weights=np.zeros((draws,18),np.float64)
    for label in LABELS:
        ix=np.asarray([i for i,c in enumerate(contents) if labels[c]==label],np.int64)
        require(len(ix)==3,'exactly three independent query contents in business stratum')
        choices=rng.choice(ix,size=(draws,3),replace=True)
        np.add.at(weights,(np.repeat(np.arange(draws),3),choices.ravel()),1.)
    require(np.array_equal(weights.sum(1),np.full(draws,18.)),'eighteen shared bootstrap draws')
    return weights


def bootstrap_cuda(cube,mult,guard=None,chunk=128):
    import torch
    require(torch.cuda.is_available(),'CUDA64 main bootstrap required')
    tensor=torch.as_tensor(cube,device='cuda',dtype=torch.float64);rows=[]
    for start in range(0,len(mult),chunk):
        if guard:guard()
        w=torch.as_tensor(mult[start:start+chunk],device='cuda',dtype=torch.float64)
        cm=torch.einsum('bc,pgacij->bpgaij',w,tensor)
        tp=cm.diagonal(dim1=-2,dim2=-1);den=cm.sum(-1)+cm.sum(-2)
        ff=torch.where(den>0,2*tp/den.clamp_min(1),torch.zeros_like(tp))
        points=torch.stack([ff[:,:,gi].index_select(-1,torch.tensor(MASKS[group],device='cuda'))
                            .mean(-1).mean(1) for gi,group in enumerate(MASKS)],1).mean(1)
        rows.append(points.cpu().numpy())
    return np.concatenate(rows)


def primary_specs():
    rows=[dict(name='M'+str(index)+'-F-P-vs-'+reference,family='MPB1-primary',
               candidate='F-P',reference=reference,terms={'F-P':1.,reference:-1.},is_interaction=False)
          for index,reference in enumerate(REFERENCES,1)]
    rows.append(dict(name='M5-C-policy-by-P-augmentation-interaction',family='MPB1-primary',
                     candidate='[F-P minus F-RR]',reference='[T-P minus T-RR]',
                     terms={'F-P':1.,'F-RR':-1.,'T-P':-1.,'T-RR':1.},is_interaction=True))
    return rows


def contrasts(points,samples):
    tail=.05/(2*5);rows=[]
    for spec in primary_specs():
        weights=np.asarray([spec['terms'].get(arm,0.) for arm in ARMS])
        delta=samples@weights;lo,hi=np.quantile(delta,[tail,1-tail])
        rows.append(dict(spec,estimate=float(points@weights),lower=float(lo),upper=float(hi),
                         positive=bool(lo>0),negative=bool(hi<0),coverage=COVERAGE,family_comparisons=5,
                         family_error_rate=.05,draws=len(samples),bootstrap_seed=BOOTSTRAP_SEED))
    return rows


def independent_replay(frame,contents,cube,mult,gpu,guard=None):
    restored=np.zeros_like(cube);cmap={c:i for i,c in enumerate(contents)}
    for (dep,mask,arm),part in frame.groupby(['query_deployment','group','arm'],sort=False):
        y=np.asarray([LABELS.index(label) for label in part.label_id]);pred=part.prediction.to_numpy(int)
        codes=np.asarray([cmap[c]*36+i*6+j for c,i,j in zip(part.content_id,y,pred)])
        restored[PROTOCOLS.index(dep),list(MASKS).index(mask),ARMS.index(arm)]=np.bincount(codes,minlength=18*36).reshape(18,6,6)
    require(np.array_equal(cube,restored),'independent confusion-content count reconstruction')
    labels=frame[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    rng=np.random.default_rng(BOOTSTRAP_SEED);independent=np.zeros_like(mult)
    for label in LABELS:
        ids=[i for i,c in enumerate(contents) if labels[c]==label]
        choices=rng.choice(ids,size=(len(mult),3),replace=True)
        for i in ids:independent[:,i]=(choices==i).sum(1)
    require(np.array_equal(mult,independent),'independent shared business-stratified multiplicities')
    chunks=[]
    for start in range(0,len(mult),128):
        if guard:guard()
        chunks.append(estimand_numpy(restored,independent[start:start+128]))
    cpu=np.concatenate(chunks);error=float(np.abs(cpu-gpu).max())
    require(error<=1e-12,'all-draw independent NumPy/CUDA F1 consistency')
    points=estimand_numpy(restored);primary=contrasts(points,gpu);reference=contrasts(points,cpu)
    ci_error=max(abs(a[key]-b[key]) for a,b in zip(primary,reference) for key in ('estimate','lower','upper'))
    require(ci_error<=1e-12,'independent all-five family endpoints')
    return dict(passed=True,draws=len(mult),count_cube_exact=True,multiplicities_exact=True,
                bootstrap_max_error=error,family_interval_max_error=ci_error)


def summaries(frame):
    metric_rows=[];class_rows=[];matrix_rows=[]
    for (dep,group,arm),part in frame.groupby(['query_deployment','group','arm'],sort=True):
        y=part.true_class.to_numpy(int);pred=part.prediction.to_numpy(int)
        cm=np.bincount(y*6+pred,minlength=36).reshape(6,6);ff=f1(cm)
        u=MASKS[group];c=[i for i in range(6) if i not in u]
        identity=dict(query_deployment=dep,group=group,arm=arm,seed=0)
        row=dict(identity,F1_U=float(ff[u].mean()),F1_C=float(ff[c].mean()),F1_all=float(ff.mean()),
                 prediction_events=len(part),distinct_visits=part.visit_id.nunique(),tasks=part.source_task_id.nunique())
        for scope,take in [('U',part[part.is_U]),('C',part[~part.is_U]),('all',part)]:
            row.update({f'accuracy_{scope}':float(take.correct.mean()),f'CE_{scope}':float(take.CE.mean()),
                        f'Brier_{scope}':float(take.Brier.mean()),f'correct_{scope}':int(take.correct.sum()),
                        f'errors_{scope}':int((~take.correct).sum())})
        row.update(C_to_U=int((~part.is_U&part.predicted_U).sum()),U_to_C=int((part.is_U&~part.predicted_U).sum()),
                   U_internal_wrong=int((part.is_U&part.predicted_U&~part.correct).sum()),
                   C_internal_wrong=int((~part.is_U&~part.predicted_U&~part.correct).sum()))
        metric_rows.append(row)
        for j,label in enumerate(LABELS):
            take=part[part.true_class.eq(j)]
            class_rows.append(dict(identity,label_id=label,class_id=j,scope='U' if j in u else 'C',
                F1=float(ff[j]),accuracy=float(take.correct.mean()),CE=float(take.CE.mean()),Brier=float(take.Brier.mean()),
                correct=int(take.correct.sum()),errors=int((~take.correct).sum()),prediction_events=len(take)))
            for k in range(6):matrix_rows.append(dict(identity,truth=j,predicted=k,count=int(cm[j,k])))
    physical=pd.DataFrame(metric_rows);classes=pd.DataFrame(class_rows);matrices=pd.DataFrame(matrix_rows)
    overall=physical.groupby('arm',sort=True)[list(METRICS)].mean().reset_index()
    deployment=physical.groupby(['arm','query_deployment'],sort=True)[list(METRICS)].mean().reset_index()
    masks=physical.groupby(['arm','group'],sort=True)[list(METRICS)].mean().reset_index()
    business=classes.groupby(['arm','label_id','class_id','scope'],sort=True)[
        ['F1','accuracy','CE','Brier','correct','errors','prediction_events']].mean().reset_index()
    return physical,overall,deployment,masks,business,classes,matrices


def quality_summaries(frame):
    rows=[]
    values=('CE','Brier','confidence','true_probability','true_margin','top_two_margin','entropy',
            'linear_margin','Fourier_margin','linear_RMS','Fourier_RMS','total_RMS')
    for arm,part in frame.groupby('arm',sort=True):
        for scope,take in [('U',part[part.is_U]),('C',part[~part.is_U]),('all',part)]:
            for outcome,sub in [('all',take),('correct',take[take.correct]),('wrong',take[~take.correct])]:
                row=dict(arm=arm,seed=0,scope=scope,outcome=outcome,prediction_events=len(sub),
                         distinct_visits=sub.visit_id.nunique(),confidence_ge_09=int(sub.confidence.ge(.9).sum()),
                         confidence_ge_099=int(sub.confidence.ge(.99).sum()),CE_gt_5=int(sub.CE.gt(5).sum()),CE_gt_10=int(sub.CE.gt(10).sum()))
                row.update({key:float(sub[key].mean()) if len(sub) else None for key in values});rows.append(row)
    return pd.DataFrame(rows)


def flips(frame):
    fields=['source_task_id','parent_role_id','visit_id','role_target','query_deployment','group','content_id','label_id','is_U']
    values=['prediction','correct','predicted_U','confidence','true_probability','CE','Brier','true_margin']
    candidate=frame[frame.arm.eq('F-P')];records=[]
    for reference in ARMS:
        if reference=='F-P':continue
        other=frame[frame.arm.eq(reference)]
        q=candidate[fields+values].merge(other[fields+values],on=fields,suffixes=('_candidate','_reference'),validate='one_to_one')
        require(len(q)==2880,'all task/visit comparisons are paired')
        q['comparison']='F-P-vs-'+reference;q['candidate']='F-P';q['reference']=reference
        q['candidate_seed']=0;q['reference_seed']=0
        q['both_correct']=q.correct_candidate&q.correct_reference
        q['repaired']=q.correct_candidate&~q.correct_reference
        q['new_error']=~q.correct_candidate&q.correct_reference
        q['both_wrong']=~q.correct_candidate&~q.correct_reference
        q['changed']=q.prediction_candidate.ne(q.prediction_reference)
        q['wrong_to_wrong_changed']=q.both_wrong&q.changed
        q['new_U_to_C']=q.is_U&q.new_error&~q.predicted_U_candidate
        q['repaired_U_to_C']=q.is_U&q.repaired&~q.predicted_U_reference
        q['new_C_to_U']=~q.is_U&q.new_error&q.predicted_U_candidate
        q['repaired_C_to_U']=~q.is_U&q.repaired&q.predicted_U_reference
        q['new_U_internal']=q.is_U&q.new_error&q.predicted_U_candidate
        q['repaired_U_internal']=q.is_U&q.repaired&q.predicted_U_reference
        q['new_C_internal']=~q.is_U&q.new_error&~q.predicted_U_candidate
        q['repaired_C_internal']=~q.is_U&q.repaired&~q.predicted_U_reference
        require(q[['both_correct','repaired','new_error','both_wrong']].sum(1).eq(1).all(),'exclusive four-grid states')
        records.append(q)
    data=pd.concat(records,ignore_index=True)
    base=['comparison','candidate','reference','candidate_seed']
    all_rows=data.groupby(base+['is_U'],sort=True)[list(COUNT_COLUMNS)].sum().reset_index()
    business=data.groupby(base+['label_id','is_U'],sort=True)[list(COUNT_COLUMNS)].sum().reset_index()
    deployment=data.groupby(base+['query_deployment','is_U'],sort=True)[list(COUNT_COLUMNS)].sum().reset_index()
    return data,all_rows,business,deployment


def c_cost(overall,deployment):
    rows=[];lookup=overall.set_index('arm');candidate='F-P'
    for reference in ('S','F-RR','T-P'):
        delta=float(lookup.loc[candidate,'F1_C']-lookup.loc[reference,'F1_C'])
        rows.append(dict(candidate=candidate,reference=reference,scope='overall',query_deployment='all',
                         delta_F1_C=delta,allowed_loss=.01,passed=bool(delta>=-.01),
                         primary_screen=reference=='S'))
        for dep in PROTOCOLS:
            table=deployment[deployment.query_deployment.eq(dep)].set_index('arm')
            delta=float(table.loc[candidate,'F1_C']-table.loc[reference,'F1_C'])
            rows.append(dict(candidate=candidate,reference=reference,scope='deployment',query_deployment=dep,
                             delta_F1_C=delta,allowed_loss=.02,passed=bool(delta>=-.02),
                             primary_screen=reference=='S'))
    return pd.DataFrame(rows)


def synthetic_frame():
    pieces=[];tasks=[]
    for ip,dep in enumerate(PROTOCOLS):
        for group,missing in MASKS.items():
            for exposure in range(10):
                tid=f'synthetic-MPB1/{dep}/{group}/{exposure}';contents=[f'content-{j}-{exposure%3}' for j in range(6)]
                task=dict(id=tid,parent_role_id=f'synthetic-parent-{ip}-{group}',role_target=PROTOCOLS[(ip+1)%4],
                          query_deployment=dep,group=group,validation_contents=contents)
                tasks.append(task);y=np.repeat(np.arange(6),4)
                for ai,arm in enumerate(ARMS):
                    z=np.eye(6)[y]*2.+np.arange(6)[None,:]*.01
                    wrong=(np.arange(24)+ai+exposure)%9==0
                    z[np.flatnonzero(wrong),(y[wrong]+1)%6]=2.4
                    shifted=z-z.max(1,keepdims=True);lp=shifted-np.log(np.exp(shifted).sum(1,keepdims=True))
                    values=dict(source_task_id=tid,parent_role_id=task['parent_role_id'],role_target=task['role_target'],
                        query_deployment=dep,group=group,arm=arm,visit_id=[f'{dep}/{contents[j]}/r{r}' for j in range(6) for r in range(4)],
                        prediction=z.argmax(1),content_id=np.repeat(contents,4),label_id=[LABELS[j] for j in y],
                        protocol=dep,is_U=np.isin(y,missing))
                    for j in range(6):values.update({f'score{j}':z[:,j],f'logp{j}':lp[:,j],f'p{j}':np.exp(lp[:,j])})
                    pieces.append(pd.DataFrame(values))
    return pd.concat(pieces,ignore_index=True),dict(source_tasks=tasks)


def synthetic():
    cm=np.diag([8,7,6,5,4,3]).astype(float);cm[0,2]=2;cm[2,0]=4;cm[3,1]=1;cm[1,3]=2
    ff=f1(cm)
    require(abs(ff[0]-16/22)<1e-15 and abs(ff[3]-10/13)<1e-15,'hand-calculated cross-scope precision/recall')
    require(abs(ff[[0,3]].mean()-(16/22+10/13)/2)<1e-15,'full-six-class U F1 hand calculation')
    require(abs(f1(cm[np.ix_([0,3],[0,3])]).mean()-ff[[0,3]].mean())>.01,'dropping C rows corrupts U F1')
    require(np.array_equal(f1(np.zeros((6,6))),np.zeros(6)),'zero denominator defined as zero F1')
    frame,cfg=synthetic_frame();scope=validate(frame,cfg);data=row_diagnostics(frame)
    contents,cube=count_cube(data);labels=data[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    mult=multiplicities(contents,labels,draws=128);gpu=bootstrap_cuda(cube,mult,chunk=64)
    replay=independent_replay(data,contents,cube,mult,gpu)
    physical,overall,dep,mask,business,classes,matrices=summaries(data)
    points=estimand_numpy(cube);lookup=overall.set_index('arm').F1_U
    error=max(abs(float(lookup[arm])-points[index]) for index,arm in enumerate(ARMS))
    require(error<=1e-12,'full summaries and count-cube estimand agree')
    primary=contrasts(points,gpu)
    require(len(primary)==5 and all(row['coverage']==COVERAGE for row in primary),'five-comparison shared family')
    flip,fs,fb,fd=flips(data);require(len(flip)==17280 and len(fs)==12,'six references, no fake LR seed multiplication')
    costs=c_cost(overall,dep);require(len(costs)==15 and int(costs.primary_screen.sum())==5,'fixed C cost policy')
    hand=np.asarray([{'F-P':.8,'F-RR':.7,'T-P':.75,'T-RR':.72}.get(arm,.6) for arm in ARMS])
    hand_result=contrasts(hand,np.tile(hand,(12,1)))[-1]
    require(abs(hand_result['estimate']-.07)<1e-15 and abs(hand_result['lower']-.07)<1e-15,
            'hand-calculated C-policy by U-augmentation interaction')
    direct=gpu[:,ARMS.index('F-P')]-gpu[:,ARMS.index('F-RR')]-gpu[:,ARMS.index('T-P')]+gpu[:,ARMS.index('T-RR')]
    lo,hi=np.quantile(direct,[.005,.995])
    require(abs(primary[-1]['lower']-lo)<1e-12 and abs(primary[-1]['upper']-hi)<1e-12,
            'interaction uses one shared content sample, not separately combined intervals')

    return dict(passed=True,synthetic_only=True,production_reads=0,models=840,arms=7,prediction_rows=20160,
                hand_F1_U=(16/22+10/13)/2,hand_interaction=.07,shared_interaction_replayed=True,point_error=error,bootstrap=replay,coverage=COVERAGE,
                no_fake_seed_aliases=True,flips_rows=17280,scope=scope)


def run(scored_frame,cfg,outdir,guard=None):
    """Root may call only after all predictions and then query labels seal."""
    if guard:guard()
    out=Path(outdir);marker=out/'complete.json'
    require('workspace_root' in cfg,'explicit workspace root for output receipt paths')
    workspace=Path(cfg['workspace_root']).resolve()
    require(out.resolve().is_relative_to(workspace),'statistics outputs remain inside owning workspace')
    signature=_input_signature(scored_frame,cfg)
    # This module reads only its own existing output seal for safe idempotence.
    if _fs(marker).exists():
        old=json.loads(_fs(marker).read_text(encoding='utf-8-sig'))
        require(old['version']==VERSION and old['passed'] and old['input_signature']==signature,
                'existing MPB1 statistics receipt and exact sealed score identity')
        for name,expected in old['files'].items():require(_sha(workspace/name)==expected,'existing sealed output digest '+name)
        return old
    accepted=validate(scored_frame,cfg);frame=row_diagnostics(scored_frame)
    contents,cube=count_cube(frame);labels=frame[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    mult=multiplicities(contents,labels);points=estimand_numpy(cube)
    gpu=bootstrap_cuda(cube,mult,guard=guard);replay=independent_replay(frame,contents,cube,mult,gpu,guard)
    physical,overall,deployment,masks,business,classes,matrices=summaries(frame)
    lookup=overall.set_index('arm').F1_U
    point_error=max(abs(float(lookup[arm])-points[index]) for index,arm in enumerate(ARMS))
    require(point_error<=1e-12,'reported overall/cube point values')
    replay['point_summary_max_error']=point_error
    primary=contrasts(points,gpu);costs=c_cost(overall,deployment)
    # Descriptive end-to-end reproduction of frozen SPB1 references. These
    # constants do not select any model, weight, coefficient or comparison.
    historical={'T-RR':.7852873580830878,'T-P':.7984342389283198,'S':.7804153872210425}
    prior_rows=[dict(arm=arm,expected_F1_U=value,observed_F1_U=float(lookup[arm]),
                     absolute_error=abs(float(lookup[arm])-value),
                     matches_at_1e12=bool(abs(float(lookup[arm])-value)<=1e-12),
                     diagnostic_only_not_model_selection=True) for arm,value in historical.items()]
    qualities=quality_summaries(frame);flip,flip_summary,flip_business,flip_deployment=flips(frame)
    counts=[]
    for arm,part in frame.groupby('arm',sort=True):
        row=dict(arm=arm,prediction_events=len(part),distinct_visits=part.visit_id.nunique())
        for scope,take in [('U',part[part.is_U]),('C',part[~part.is_U]),('all',part)]:
            row.update({f'correct_{scope}_total':int(take.correct.sum()),f'errors_{scope}_total':int((~take.correct).sum())})
        row.update(C_to_U_total=int((~part.is_U&part.predicted_U).sum()),U_to_C_total=int((part.is_U&~part.predicted_U).sum()))
        counts.append(row)
    tables={'physical-metrics':physical,'overall-metrics':overall,'deployment-metrics':deployment,'mask-metrics':masks,
            'business-metrics':business,'physical-class-metrics':classes,'confusion-matrices':matrices,
            'confidence-and-branches-summary':qualities,'confidence-and-margins-summary':qualities,
            'error-flips':flip,'error-flip-summary':flip_summary,'error-flip-business':flip_business,
            'error-flip-deployment':flip_deployment,'C-cost':costs,'global-event-counts':pd.DataFrame(counts),
            'primary-family':pd.DataFrame(primary),'historical-reference-replay':pd.DataFrame(prior_rows)}
    paths=[]
    for name,table in tables.items():
        if guard:guard()
        path=out/(name+'.parquet');_frame(path,table);paths.append(path)
        if name!='error-flips':
            path=out/(name+'.csv');_put(path,table.to_csv(index=False,lineterminator='\n').encode('utf-8-sig'));paths.append(path)
    for name,value in [('confusion-content-cube',cube),('bootstrap-multiplicities',mult),('bootstrap-F1_U',gpu)]:
        path=out/(name+'.npy');_array(path,value);paths.append(path)
    for name,value in [('acceptance',accepted),('independent-replay',replay),
                       ('primary-family',dict(passed=True,comparisons=primary,coverage=COVERAGE,draws=DRAWS,
                         family_error_rate=.05,bootstrap_seed=BOOTSTRAP_SEED,independent_query_contents=18,
                         conditioned_on_fitted_models=True,not_external_validation=True))]:
        path=out/(name+'.json');_json(path,value);paths.append(path)
    summary=dict(passed=True,version=VERSION,input_signature=signature,source_tasks=120,arms=7,models=840,prediction_rows=20160,
        unique_query_visits=288,unique_registered_query_visits=288,contents=18,
        independent_query_contents=18,bootstrap_seed=BOOTSTRAP_SEED,draws=DRAWS,coverage=COVERAGE,
        overall=overall.to_dict('records'),primary_comparisons=primary,comparisons=primary,
        C_cost_pass_vs_S=bool(costs[costs.reference.eq('S')].passed.all()),
        C_cost_pass_vs_FRR=bool(costs[costs.reference.eq('F-RR')].passed.all()),
        C_cost_pass_vs_TP=bool(costs[costs.reference.eq('T-P')].passed.all()),
        external_validation=False,conditioned_on_fitted_models=True,no_training=True,
        estimator='full-six-class confusion then U/C F1; equally weighted deployment x mask',
        count_semantics='overall metric count columns average the twelve pooled deployment-mask cells; global-event-counts and flips are role-event totals',
        physical_seed=0,no_ensemble=True,no_independent_seed_replication=True,
        actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,
        independent_replay=replay,acceptance=accepted,historical_reference_replay=prior_rows)
    summary['C_cost_pass_vs_F-RR']=summary['C_cost_pass_vs_FRR']
    summary['C_cost_pass_vs_T-P']=summary['C_cost_pass_vs_TP']
    summary['context_augmentation_points']=dict(
        thin_P_minus_RR=float(lookup['T-P']-lookup['T-RR']),
        full_P_minus_RR=float(lookup['F-P']-lookup['F-RR']),
        interaction=float((lookup['F-P']-lookup['F-RR'])-(lookup['T-P']-lookup['T-RR'])),
        interaction_interval_is_primary_family=True)
    summary['primary_C_practice_reference']='S'
    path=out/'summary.json';_json(path,summary);paths.append(path)
    receipt=dict(summary,files={path.resolve().relative_to(workspace).as_posix():_sha(path) for path in paths})
    _json(marker,receipt)
    return _clean(receipt)
