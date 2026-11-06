"""Fixed H1 outer estimands and shared30-content bootstrap on sealed scores.

No model, H/pre payload reader, fitting or selection is available.  The caller
supplies all globally sealed predictions joined to their post-seal labels.
"""
from __future__ import annotations
from io import BytesIO
import hashlib
import math
import numpy as np
import pandas as pd
import common as c

FULL=c.OUT/'full'
VERSION='MFP1-H1-fixed-outer-six-comparison-v1'
ARMS=('S-LR','S-LOCAL','P0-LR','P0-LOCAL','PW-LR','PW-LOCAL','GW-LR','GW-LOCAL')
SEEDS=(2026110101,2026110102,2026110103)
PROTOCOLS=('shadowsocks','vless','trojan','vmess')
MASKS={'G0':[2,4],'G1':[0,3],'G2':[1,5]}
LABELS=('bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback')
PRIMARY=(('C1',{'PW-LOCAL':1.,'PW-LR':-1.}),('C2',{'PW-LOCAL':1.,'P0-LOCAL':-1.}),
         ('C3',{'PW-LOCAL':1.,'S-LOCAL':-1.}),('C4',{'PW-LOCAL':1.,'GW-LOCAL':-1.}),
         ('C5',{'PW-LOCAL':1.,'P0-LR':-1.}),
         ('C6',{'PW-LOCAL':1.,'PW-LR':-1.,'P0-LOCAL':-1.,'P0-LR':1.}))
DRAWS=10000
BOOTSTRAP_SEED=2026103101
COVERAGE=1.-.05/6
METRICS=tuple(f'{m}_{s}' for m in ('F1','CE','Brier','accuracy') for s in ('U','C','all'))


def _write_frame(path,frame):
    out=BytesIO();frame.to_parquet(out,index=False);c.atomic(path,out.getvalue())


def _write_array(path,array):
    out=BytesIO();np.save(out,array,allow_pickle=False);c.atomic(path,out.getvalue())


def _roles(cfg):
    values=cfg.get('roles',cfg.get('scopes',[]));roles={s['id']:s for s in values}
    c.require(len(values)==len(roles)==60 and tuple(cfg['labels'])==LABELS,'fixed60 outer roles and six labels')
    c.require(all(s['kind']==s['level']=='outer' and s['target'] not in s['sources']
                  and not set(s['train_contents'])&set(s['validation_contents']) for s in values),
              'registered outer content/deployment separation')
    return roles


def normalize(frame):
    out=frame.copy()
    if 'role_id' not in out and 'scope_id' in out:out['role_id']=out['scope_id']
    for j in range(6):
        if 'score'+str(j) not in out and 'logit_'+str(j) in out:out['score'+str(j)]=out['logit_'+str(j)]
    return out


def signature(frame,cfg):
    cols=sorted(set(['role_id','arm','seed','visit_id','content_id','label_id','protocol',
                     'query_deployment','group','is_U','prediction']+
                    [p+str(j) for p in ('score','logp','p','linear_score','bias_score','local_score') for j in range(6)]))
    c.require(set(cols)<=set(frame),'complete score and branch schema for frozen input signature')
    h=hashlib.sha256(c.data_bytes(dict(columns=cols,dtypes=[str(frame[k].dtype) for k in cols],roles=list(_roles(cfg).values()))))
    h.update(pd.util.hash_pandas_object(frame[cols],index=False).to_numpy().tobytes());return h.hexdigest()


def validate(frame,cfg):
    roles=_roles(cfg);keys=['role_id','arm','seed','visit_id']
    c.require(len(frame)==34560 and set(frame.arm)==set(ARMS) and set(frame.seed)==set(SEEDS)
              and set(frame.role_id)==set(roles) and not frame[keys].isna().any().any()
              and not frame.duplicated(keys).any()
              and frame.groupby(['role_id','arm','seed']).size().eq(24).all(),
              'all1440 logical model endpoints each24 held visits')
    y=frame.label_id.map(dict(zip(LABELS,range(6))))
    c.require(y.notna().all() and np.array_equal(y.to_numpy(int),frame.true_class.to_numpy(int)), 'canonical six-class labels')
    c.require(pd.api.types.is_bool_dtype(frame.is_U),'boolean U role membership')
    for rid,part in frame.groupby('role_id',sort=False):
        s=roles[rid];visits=part[['visit_id','content_id','label_id']].drop_duplicates()
        c.require(len(visits)==24 and visits.visit_id.is_unique and visits.content_id.nunique()==6
                  and visits.groupby('label_id').size().eq(4).all()
                  and set(visits.content_id)==set(s['validation_contents'])
                  and set(part.query_deployment)==set(part.protocol)=={s['target']}
                  and set(part.group)=={s['group']},'same registered target and24 held-content visits')
        c.require(np.array_equal(np.isin(part.true_class.to_numpy(int),s['missing']),part.is_U.to_numpy(bool)),
                  'two withheld business labels under complete six-class competition')
    unique=frame[['visit_id','content_id','label_id','protocol']].drop_duplicates()
    contents=unique[['content_id','label_id']].drop_duplicates()
    c.require(len(unique)==480 and unique.visit_id.is_unique and len(contents)==30
              and contents.groupby('label_id').size().eq(5).all()
              and unique.groupby(['protocol','content_id']).size().eq(4).all(), '30 global contents and480 distinct target visits')
    for _,part in frame.groupby(['seed','arm','query_deployment','group'],sort=False):
        c.require(len(part)==120 and part.role_id.nunique()==5 and part.content_id.nunique()==30,
                  'pool five folds within each deployment/mask before F1')
    z=frame[[f'score{j}' for j in range(6)]].to_numpy(float)
    lp=frame[[f'logp{j}' for j in range(6)]].to_numpy(float);p=frame[[f'p{j}' for j in range(6)]].to_numpy(float)
    c.require(np.isfinite(np.concatenate([z,lp,p],axis=1)).all(),'finite frozen scores/probabilities')
    shifted=z-z.max(1,keepdims=True);expected=shifted-np.log(np.exp(shifted).sum(1,keepdims=True))
    c.require(np.abs(lp-expected).max()<=1e-10 and np.abs(np.exp(lp)-p).max()<=1e-10
              and np.array_equal(z.argmax(1),frame.prediction.to_numpy(int)),'independent logsoftmax/argmax consistency')
    branch=sum(frame[[f'{prefix}{j}' for j in range(6)]].to_numpy(float)
               for prefix in ('linear_score','bias_score','local_score'))
    c.require(np.isfinite(branch).all() and np.abs(branch-z).max()<=1e-10,'three frozen logit branches sum in original units')
    for arm in (a for a in ARMS if a.endswith('-LR')):
        part=frame[frame.arm.eq(arm)]
        a=part[part.seed.eq(SEEDS[0])].sort_values(['role_id','visit_id'])
        for seed in SEEDS[1:]:
            b=part[part.seed.eq(seed)].sort_values(['role_id','visit_id'])
            c.require(np.array_equal(a[[f'score{j}' for j in range(6)]].to_numpy(),b[[f'score{j}' for j in range(6)]].to_numpy()),
                      'OFF metric seeds are exact aliases, never independent fitted samples')
    return dict(passed=True,outer_roles=60,arms=8,metric_seeds=3,logical_endpoints=1440,prediction_rows=34560,
                role_visit_events_per_method_seed=1440,U_events_per_method_seed=480,C_events_per_method_seed=960,
                unique_target_visits=480,global_content_clusters=30,contents_per_business=5,seed_probabilities_ensembled=False)


def diagnostics(frame):
    out=frame.copy();y=out.true_class.to_numpy(int);ix=np.arange(len(out))
    z=out[[f'score{j}' for j in range(6)]].to_numpy(float);lp=out[[f'logp{j}' for j in range(6)]].to_numpy(float)
    p=out[[f'p{j}' for j in range(6)]].to_numpy(float);other=z.copy();other[ix,y]=-np.inf
    competitor=other.argmax(1);ordered=np.sort(z,axis=1)
    out['correct']=out.prediction.to_numpy(int)==y;out['CE']=-lp[ix,y];out['Brier']=((p-np.eye(6)[y])**2).sum(1)
    out['confidence']=p.max(1);out['true_probability']=p[ix,y];out['true_margin']=z[ix,y]-z[ix,competitor]
    out['top_two_margin']=ordered[:,-1]-ordered[:,-2];out['entropy']=-(p*lp).sum(1)
    out['predicted_U']=[int(pred) in MASKS[group] for group,pred in zip(out.group,out.prediction)]
    return out


def f1(cm):
    tp=np.diagonal(cm,axis1=-2,axis2=-1);den=cm.sum(-1)+cm.sum(-2)
    return np.divide(2*tp,den,out=np.zeros_like(tp,dtype=float),where=den>0)


def count_cube(frame):
    contents=sorted(frame.content_id.unique());cmap={v:i for i,v in enumerate(contents)}
    cube=np.zeros((3,4,3,8,30,6,6),np.float64)
    indices=[frame.seed.map(dict(zip(SEEDS,range(3)))).to_numpy(int),
             frame.query_deployment.map(dict(zip(PROTOCOLS,range(4)))).to_numpy(int),
             frame.group.map(dict(zip(MASKS,range(3)))).to_numpy(int),
             frame.arm.map(dict(zip(ARMS,range(8)))).to_numpy(int),frame.content_id.map(cmap).to_numpy(int),
             frame.true_class.to_numpy(int),frame.prediction.to_numpy(int)]
    np.add.at(cube,tuple(indices),1.);c.require(cube.sum()==34560,'content cube accounts for all seed-specific role events')
    return contents,cube


def _from_cm(cm):
    # B,S,P,G,A,true,pred -> B,S,A. Never pool seed confusion counts.
    ff=f1(cm)
    return np.stack([np.take(ff[:,:,:,gi],MASKS[group],axis=-1).mean(-1).mean(2)
                     for gi,group in enumerate(MASKS)],axis=2).mean(2)


def estimand_numpy(cube,mult=None,seedwise=False):
    cm=cube.sum(axis=4)[None] if mult is None else np.einsum('bc,spgacij->bspgaij',mult,cube,optimize=True)
    values=_from_cm(cm);values=values if seedwise else values.mean(1)
    return values[0] if mult is None else values


def multiplicities(contents,labels,draws=DRAWS):
    c.require(len(contents)==30,'30 shared global content clusters')
    rng=np.random.default_rng(BOOTSTRAP_SEED);weights=np.zeros((draws,30),np.float64)
    for label in LABELS:
        ids=np.asarray([i for i,content in enumerate(contents) if labels[content]==label],np.int64)
        c.require(len(ids)==5,'five global contents in each business stratum')
        selected=rng.choice(ids,size=(draws,5),replace=True)
        np.add.at(weights,(np.repeat(np.arange(draws),5),selected.ravel()),1.)
    c.require(np.array_equal(weights.sum(1),np.full(draws,30.)),'same30-content draw shared by every model and seed')
    return weights


def bootstrap_cuda(cube,mult,guard=None,chunk=128):
    import torch
    c.require(torch.cuda.is_available(),'production bootstrap requires CUDA float64')
    tensor=torch.as_tensor(cube,device='cuda',dtype=torch.float64);parts=[]
    for start in range(0,len(mult),chunk):
        if guard:guard()
        w=torch.as_tensor(mult[start:start+chunk],device='cuda',dtype=torch.float64)
        cm=torch.einsum('bc,spgacij->bspgaij',w,tensor);tp=cm.diagonal(dim1=-2,dim2=-1);den=cm.sum(-1)+cm.sum(-2)
        ff=torch.where(den>0,2*tp/den.clamp_min(1),torch.zeros_like(tp))
        seedwise=torch.stack([ff[:,:,:,gi].index_select(-1,torch.tensor(MASKS[group],device='cuda')).mean(-1).mean(2)
                              for gi,group in enumerate(MASKS)],2).mean(2)
        parts.append(seedwise.mean(1).cpu().numpy())
    return np.concatenate(parts)


def contrasts(points,samples):
    rows=[];tail=.05/(2*6)
    for name,terms in PRIMARY:
        weights=np.asarray([terms.get(arm,0.) for arm in ARMS]);draws=samples@weights
        lo,hi=np.quantile(draws,[tail,1-tail])
        rows.append(dict(name=name,terms=terms,estimate=float(points@weights),lower=float(lo),upper=float(hi),
            positive=bool(lo>0),negative=bool(hi<0),coverage=COVERAGE,family_comparisons=6,family_error_rate=.05,
            draws=len(samples),bootstrap_seed=BOOTSTRAP_SEED,interaction=name=='C6',
            interpretation='selected_learning_program_interaction' if name=='C6' else 'fixed_selected_program_contrast',
            conditioned_on_fitted_selected_models=True,external_validation=False))
    return rows


def independent_replay(frame,contents,cube,mult,gpu,guard=None):
    rebuilt=np.zeros_like(cube);cmap={v:i for i,v in enumerate(contents)}
    for (seed,dep,group,arm),part in frame.groupby(['seed','query_deployment','group','arm'],sort=False):
        codes=np.asarray([cmap[v]*36+int(y)*6+int(p) for v,y,p in zip(part.content_id,part.true_class,part.prediction)])
        rebuilt[SEEDS.index(seed),PROTOCOLS.index(dep),list(MASKS).index(group),ARMS.index(arm)]=np.bincount(codes,minlength=30*36).reshape(30,6,6)
    c.require(np.array_equal(rebuilt,cube),'independent seedwise content confusion reconstruction')
    labels=frame[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    rng=np.random.default_rng(BOOTSTRAP_SEED);independent=np.zeros_like(mult)
    for label in LABELS:
        ids=[i for i,v in enumerate(contents) if labels[v]==label];selected=rng.choice(ids,size=(len(mult),5),replace=True)
        for i in ids:independent[:,i]=(selected==i).sum(1)
    c.require(np.array_equal(independent,mult),'independent all-draw shared stratified content multiplicities')
    values=[]
    for start in range(0,len(mult),128):
        if guard:guard()
        values.append(estimand_numpy(rebuilt,independent[start:start+128]))
    cpu=np.concatenate(values);error=float(np.abs(cpu-gpu).max())
    c.require(error<=1e-12,'all10000 draws NumPy/CUDA seedwise-estimand agreement')
    primary=contrasts(estimand_numpy(cube),gpu);reference=contrasts(estimand_numpy(rebuilt),cpu)
    interval_error=max(abs(a[k]-b[k]) for a,b in zip(primary,reference) for k in ('estimate','lower','upper'))
    c.require(interval_error<=1e-12,'independent all-six family interval replay')
    return dict(passed=True,draws=len(mult),seedwise_confusions_preserved=True,content_counts_exact=True,
                multiplicities_exact=True,bootstrap_max_error=error,family_interval_max_error=interval_error)


def summaries(frame):
    cells=[];classes=[];matrices=[]
    for (seed,dep,group,arm),part in frame.groupby(['seed','query_deployment','group','arm'],sort=True):
        y=part.true_class.to_numpy(int);pred=part.prediction.to_numpy(int)
        cm=np.bincount(y*6+pred,minlength=36).reshape(6,6);ff=f1(cm);u=MASKS[group];cc=[i for i in range(6) if i not in u]
        identity=dict(seed=int(seed),query_deployment=dep,group=group,arm=arm)
        row=dict(identity,F1_U=float(ff[u].mean()),F1_C=float(ff[cc].mean()),F1_all=float(ff.mean()),
                 events=len(part),distinct_visits=part.visit_id.nunique(),contents=part.content_id.nunique())
        for subset,take in [('U',part[part.is_U]),('C',part[~part.is_U]),('all',part)]:
            row.update({f'{m}_{subset}':float(take[m].mean()) for m in ('CE','Brier')})
            row['accuracy_'+subset]=float(take.correct.mean())
        row.update(U_to_C=int((part.is_U&~part.predicted_U).sum()),C_to_U=int((~part.is_U&part.predicted_U).sum()),
                   U_internal_wrong=int((part.is_U&part.predicted_U&~part.correct).sum()))
        cells.append(row)
        for label in range(6):
            take=part[part.true_class.eq(label)]
            classes.append(dict(identity,class_id=label,business=LABELS[label],subset='U' if label in u else 'C',
                F1=float(ff[label]),CE=float(take.CE.mean()),Brier=float(take.Brier.mean())))
            for prediction in range(6):matrices.append(dict(identity,true_class=label,prediction=prediction,count=int(cm[label,prediction])))
    cells=pd.DataFrame(cells);seed=cells.groupby(['arm','seed'],sort=False)[list(METRICS)].mean().reset_index()
    overall=seed.groupby('arm',sort=False)[list(METRICS)].mean().reset_index()
    for m in METRICS:
        limits=seed.groupby('arm')[m].agg(['min','max'])
        overall[m+'_seed_min']=overall.arm.map(limits['min']);overall[m+'_seed_max']=overall.arm.map(limits['max'])
    deployment=cells.groupby(['arm','query_deployment'],sort=False)[list(METRICS)].mean().reset_index()
    masks=cells.groupby(['arm','group'],sort=False)[list(METRICS)].mean().reset_index()
    business=pd.DataFrame(classes).groupby(['arm','class_id','business','subset'],sort=False)[['F1','CE','Brier']].mean().reset_index()
    overall['worst_deployment_F1_U']=overall.arm.map(deployment.groupby('arm').F1_U.min())
    return dict(cell_metrics=cells,seed_metrics=seed,overall_metrics=overall,deployment_metrics=deployment,
                mask_metrics=masks,business_metrics=business,confusion_matrices=pd.DataFrame(matrices))


def c_cost(overall,deployment):
    rows=[]
    for ref in ('S-LOCAL','P0-LR'):
        for dep in ('all',*PROTOCOLS):
            table=overall if dep=='all' else deployment[deployment.query_deployment.eq(dep)]
            values=table.set_index('arm').F1_C;delta=float(values['PW-LOCAL']-values[ref]);limit=.01 if dep=='all' else .02
            rows.append(dict(candidate='PW-LOCAL',reference=ref,deployment=dep,delta_C_F1=delta,
                             allowed_loss_pp=100*limit,passed=delta>=-limit,equivalence_claim=False))
    return pd.DataFrame(rows)


def confidence(frame):
    rows=[]
    for (arm,seed),part in frame.groupby(['arm','seed'],sort=False):
        for subset,take in [('all',part),('U',part[part.is_U]),('C',part[~part.is_U])]:
            for status,selected in [('all',take),('correct',take[take.correct]),('wrong',take[~take.correct])]:
                row=dict(arm=arm,seed=int(seed),subset=subset,status=status,events=len(selected),
                         overconfident_wrong_ge09=int((~selected.correct&selected.confidence.ge(.9)).sum()))
                row.update({m:float(selected[m].mean()) if len(selected) else None for m in
                            ('CE','Brier','confidence','true_probability','true_margin','entropy')});rows.append(row)
    return pd.DataFrame(rows)


def flips(frame):
    specs=[('C1','PW-LOCAL','PW-LR'),('C2','PW-LOCAL','P0-LOCAL'),('C3','PW-LOCAL','S-LOCAL'),
           ('C4','PW-LOCAL','GW-LOCAL'),('C5','PW-LOCAL','P0-LR'),
           ('D-P0','P0-LOCAL','P0-LR'),('D-S','S-LOCAL','S-LR'),('D-GW','GW-LOCAL','GW-LR')]
    events=[];summaries_=[]
    keys=['role_id','seed','visit_id']
    extra=['content_id','true_class','is_U','query_deployment','group','prediction','correct','CE','Brier','confidence','true_margin','predicted_U']
    for name,candidate,reference in specs:
        joined=frame[frame.arm.eq(candidate)][keys+extra].merge(frame[frame.arm.eq(reference)][keys+extra],
            on=keys,suffixes=('_candidate','_reference'),validate='one_to_one')
        c.require(len(joined)==4320,'paired1440 role events for each metric seed')
        for field in ('content_id','true_class','is_U','query_deployment','group'):
            c.require(np.array_equal(joined[field+'_candidate'].to_numpy(),joined[field+'_reference'].to_numpy()),'same event identity '+field)
            joined[field]=joined[field+'_candidate']
        joined['comparison']=name;joined['candidate']=candidate;joined['reference']=reference
        joined['repaired']=~joined.correct_reference&joined.correct_candidate
        joined['new_error']=joined.correct_reference&~joined.correct_candidate
        joined['both_correct']=joined.correct_reference&joined.correct_candidate
        joined['both_wrong']=~joined.correct_reference&~joined.correct_candidate
        joined['wrong_to_wrong_changed']=joined.both_wrong&joined.prediction_candidate.ne(joined.prediction_reference)
        for side in ('candidate','reference'):
            joined['U_to_C_'+side]=joined.is_U&~joined['predicted_U_'+side]
            joined['C_to_U_'+side]=~joined.is_U&joined['predicted_U_'+side]
            joined['U_internal_wrong_'+side]=joined.is_U&joined['predicted_U_'+side]&~joined['correct_'+side]
        joined['CE_change']=joined.CE_candidate-joined.CE_reference;joined['Brier_change']=joined.Brier_candidate-joined.Brier_reference
        events.append(joined)
        for seed,part in joined.groupby('seed',sort=False):
            for subset,take in [('all',part),('U',part[part.is_U]),('C',part[~part.is_U])]:
                row=dict(comparison=name,candidate=candidate,reference=reference,seed=int(seed),subset=subset,events=len(take),
                         distinct_visits=take.visit_id.nunique(),contents=take.content_id.nunique(),
                         CE_change=float(take.CE_change.mean()),Brier_change=float(take.Brier_change.mean()))
                row.update({m:int(take[m].sum()) for m in ('repaired','new_error','both_correct','both_wrong','wrong_to_wrong_changed',
                    'U_to_C_candidate','U_to_C_reference','C_to_U_candidate','C_to_U_reference',
                    'U_internal_wrong_candidate','U_internal_wrong_reference')})
                summaries_.append(row)
    all_events=pd.concat(events,ignore_index=True)
    counts=['repaired','new_error','wrong_to_wrong_changed','U_to_C_candidate','U_to_C_reference',
            'C_to_U_candidate','C_to_U_reference','U_internal_wrong_candidate','U_internal_wrong_reference']
    business=all_events.groupby(['comparison','candidate','reference','seed','true_class','is_U'],sort=False)[counts].sum().reset_index()
    deployment=all_events.groupby(['comparison','candidate','reference','seed','query_deployment','is_U'],sort=False)[counts].sum().reset_index()
    changed=all_events[all_events.prediction_candidate.ne(all_events.prediction_reference)].copy()
    return changed,pd.DataFrame(summaries_),business,deployment


def decomposition(frame):
    parts=[]
    for risk in ('S','P0','PW','GW'):
        keys=['role_id','seed','visit_id'];columns=['true_class','is_U','query_deployment','group','content_id']
        zcols=[f'{p}{j}' for p in ('score','linear_score','bias_score','local_score') for j in range(6)]
        joined=frame[frame.arm.eq(risk+'-LOCAL')][keys+columns+zcols].merge(
            frame[frame.arm.eq(risk+'-LR')][keys+zcols],on=keys,suffixes=('_local','_off'),validate='one_to_one')
        y=joined.true_class.to_numpy(int);ix=np.arange(len(joined))
        zoff=joined[[f'score{j}_off' for j in range(6)]].to_numpy(float);other=zoff.copy();other[ix,y]=-np.inf
        competitor=other.argmax(1);joined['fixed_competitor']=competitor;joined['risk']=risk
        changes={}
        for prefix,name in (('linear_score','delta_linear'),('bias_score','delta_bias'),('local_score','delta_local')):
            z=joined[[f'{prefix}{j}_local' for j in range(6)]].to_numpy(float)-joined[[f'{prefix}{j}_off' for j in range(6)]].to_numpy(float)
            changes[name]=z;joined[name+'_margin']=z[ix,y]-z[ix,competitor]
            joined[name+'_RMS']=np.sqrt(((z-z.mean(1,keepdims=True))**2).mean(1))
        total=joined[[f'score{j}_local' for j in range(6)]].to_numpy(float)-zoff
        residual=float(np.abs(total-sum(changes.values())).max());c.require(residual<=1e-10,'original-logit decomposition exactly sums')
        joined['delta_total_margin']=total[ix,y]-total[ix,competitor];joined['decomposition_error']=residual
        keep=(keys+columns+['risk','fixed_competitor','delta_total_margin','decomposition_error']+
             [name+suffix for name in changes for suffix in ('_margin','_RMS')])
        parts.append(joined[keep])
    events=pd.concat(parts,ignore_index=True)
    metrics=[n for n in events if n.endswith('_margin') or n.endswith('_RMS')]+['decomposition_error']
    summary=events.groupby(['risk','seed','query_deployment','is_U'],sort=False)[metrics].mean().reset_index()
    return events,summary


def run(scored,cfg,clock=None):
    guard=clock.guard if clock is not None else c.guard;guard()
    if isinstance(scored,dict):
        receipt=scored['receipt'];value=c.auth_json(c.ROOT/receipt['path'],receipt['sha256'],'sealed label scoring metadata')
        c.require(value['passed'] is True and value['rows']==34560 and value['labels_read'] is True,
                  'statistics consume only globally sealed scored predictions')
        frame=normalize(scored['frame'])
    else:frame=normalize(scored);receipt=None
    identity=signature(frame,cfg);directory=FULL/'statistics';marker=directory/'complete.json'
    if c.fs(marker).exists():
        old=c.verify_receipt(marker);c.require(old['input_signature']==identity,'same sealed H1 statistics input')
        return dict(c.read(directory/'summary.json'),statistics_complete=dict(path=c.rel(marker),sha256=c.sha(marker)))
    accepted=validate(frame,cfg);frame=diagnostics(frame);contents,cube=count_cube(frame)
    labels=frame[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    mult=multiplicities(contents,labels);points=estimand_numpy(cube)
    samples=bootstrap_cuda(cube,mult,guard=guard);replay=independent_replay(frame,contents,cube,mult,samples,guard)
    tables=summaries(frame);overall=tables['overall_metrics'];deployment=tables['deployment_metrics']
    lookup=overall.set_index('arm').F1_U
    c.require(max(abs(float(lookup[arm])-points[i]) for i,arm in enumerate(ARMS))<=1e-12,'summary point equals seedwise cube estimand')
    primary=contrasts(points,samples);cost=c_cost(overall,deployment)
    changed,flip,flip_business,flip_deployment=flips(frame);terms,term_summary=decomposition(frame)
    tables.update(primary_comparisons=pd.DataFrame(primary),C_cost=cost,confidence_by_correctness=confidence(frame),
                  error_changed_events=changed,error_flip_summary=flip,error_flips_business=flip_business,
                  error_flips_deployment=flip_deployment,logit_decomposition_events=terms,logit_decomposition_summary=term_summary)
    files=[]
    for name,table in tables.items():
        guard();p=directory/(name+'.parquet');_write_frame(p,table);files.append(p)
        p=directory/(name+'.csv');c.atomic(p,table.to_csv(index=False,lineterminator='\n').encode('utf-8-sig'));files.append(p)
    for name,array in (('confusion_content_cube',cube),('bootstrap_multiplicities',mult),('bootstrap_F1_U',samples)):
        p=directory/(name+'.npy');_write_array(p,array);files.append(p)
    summary=dict(passed=True,version=VERSION,input_signature=identity,evaluation_level='historical_outer_H',
        counts=accepted,arms=list(ARMS),seeds=list(SEEDS),primary_aggregation='pool5fold CM per deployment×mask within seed; equal12cells; mean3seed metrics',
        overall=overall.to_dict('records'),deployment=deployment.to_dict('records'),seed_metrics=tables['seed_metrics'].to_dict('records'),
        business=tables['business_metrics'].to_dict('records'),mask_metrics=tables['mask_metrics'].to_dict('records'),
        confidence_summary=tables['confidence_by_correctness'].to_dict('records'),
        error_flip_summary=flip.to_dict('records'),logit_decomposition_summary=term_summary.to_dict('records'),
        frozen_local_choices=cfg.get('local_choices',{}),frozen_material_policies=cfg.get('policy_choices',{}),
        primary_comparisons=primary,C_practice_cost=cost.to_dict('records'),C_cost_pass=bool(cost.passed.all()),
        draws=DRAWS,bootstrap_seed=BOOTSTRAP_SEED,coverage=COVERAGE,family_comparisons=6,independent_replay=replay,
        content_clusters=30,distinct_target_visits=480,statistical_unit='global content cluster; not repeat/role/seed',
        conditioned_on_fixed_selected_models=True,historical_H_previously_studied=True,external_blind_validation=False,
        no_refitting_or_reselection_in_bootstrap=True,seed_probabilities_ensembled=False,actual_H_pre_reads=0,
        query_pre_reads=0,target_U_training_numeric_reads=0,new_training=0,statistics_H_payload_reads=0,
        decomposition_competitor='same reference-LR highest-scoring incorrect class per event, after label seal',
        decomposition_is_frozen_descriptive_not_a_retrained_OFF=True,score_receipt=receipt,
        array_shapes={'confusion_content_cube':list(cube.shape),'bootstrap_multiplicities':list(mult.shape),
                      'bootstrap_F1_U':list(samples.shape)},
        tables={name:dict(rows=len(table),columns=list(table.columns)) for name,table in tables.items()},
        statistics_complete=dict(path=c.rel(marker),sha256=None))
    p=directory/'acceptance.json';c.immutable(p,accepted);files.append(p)
    p=directory/'independent-replay.json';c.immutable(p,replay);files.append(p)
    p=directory/'summary.json';c.immutable(p,summary);files.append(p)
    c.seal(marker,files,version=VERSION,input_signature=identity,rows=34560,logical_endpoints=1440,
           content_clusters=30,draws=10000,family_comparisons=6,labels_after_all_predictions=True,H_pre_reads=0,new_training=0)
    # Receipt digest is returned, not injected into the already immutable file.
    return dict(summary,statistics_complete=dict(path=c.rel(marker),sha256=c.sha(marker)))


def synthetic_frame():
    """Only invented identities and logits: never consult an inventory/payload."""
    rng=np.random.default_rng(441);contents=[f'synthetic-business{y}-content{k}' for y in range(6) for k in range(5)]
    roles=[];rows=[]
    for fold in range(5):
        held=[f'synthetic-business{y}-content{fold}' for y in range(6)]
        for dep in PROTOCOLS:
            for group,missing in MASKS.items():
                sid=f'synthetic/f{fold}/{dep}/{group}'
                roles.append(dict(id=sid,kind='outer',level='outer',outer=fold,target=dep,
                    sources=[p for p in PROTOCOLS if p!=dep],group=group,missing=list(missing),
                    train_contents=[v for v in contents if v not in held],validation_contents=held))
                for y in range(6):
                    for repeat in range(4):
                        visit=f'synthetic-{dep}-{y}-{fold}-{repeat}';base=rng.normal(size=6);base[y]+=.5
                        bias=np.linspace(-.03,.03,6)
                        for ai,arm in enumerate(ARMS):
                            risk=ai//2;linear=base.copy();linear[y]+=.1*risk
                            for seed in SEEDS:
                                local=np.zeros(6)
                                if arm.endswith('-LOCAL'):
                                    local[(y+int(seed-SEEDS[0]))%6]=.25*(risk+1)
                                z=linear+bias+local;shift=z-z.max();lp=shift-np.log(np.exp(shift).sum());p=np.exp(lp)
                                row=dict(role_id=sid,scope_id=sid,arm=arm,seed=seed,visit_id=visit,
                                    content_id=held[y],label_id=LABELS[y],true_class=y,protocol=dep,
                                    query_deployment=dep,group=group,is_U=y in missing,prediction=int(z.argmax()))
                                for j in range(6):row.update({f'score{j}':z[j],f'logp{j}':lp[j],f'p{j}':p[j],
                                    f'linear_score{j}':linear[j],f'bias_score{j}':bias[j],f'local_score{j}':local[j]})
                                rows.append(row)
    cfg=dict(labels=list(LABELS),scopes=roles);return pd.DataFrame(rows),cfg


def engineering():
    """Small CUDA/NumPy synthetic replay and seedwise aggregation assertions."""
    frame,cfg=synthetic_frame();accepted=validate(frame,cfg);frame=diagnostics(frame)
    contents,cube=count_cube(frame);labels=frame[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    mult=multiplicities(contents,labels,draws=64);gpu=bootstrap_cuda(cube,mult,guard=c.guard,chunk=16)
    replay=independent_replay(frame,contents,cube,mult,gpu,c.guard);tables=summaries(frame)
    point=estimand_numpy(cube);lookup=tables['overall_metrics'].set_index('arm').F1_U
    c.require(max(abs(point[i]-lookup[a]) for i,a in enumerate(ARMS))<=1e-12,'synthetic equal12 then mean3 exact')
    pooled=np.mean(_from_cm(cube.sum(4).sum(0,keepdims=True)[None]))
    correct=float(point.mean());c.require(abs(pooled-correct)>1e-8,'synthetic fixture distinguishes seed-pooling from mean-seed estimand')
    c.require(len(contrasts(point,gpu))==6 and len(c_cost(tables['overall_metrics'],tables['deployment_metrics']))==10,
              'six comparisons and ten C practice checks')
    events,terms=decomposition(frame);changed,fl,fb,fd=flips(frame)
    c.require(len(events)==17280 and len(terms)==96 and len(fl)==72,'synthetic branches and paired flips account for all logical events')
    return dict(passed=True,synthetic_only=True,synthetic_rows=len(frame),outer_roles=60,metric_seeds=3,
        bootstrap_test_draws=64,production_draws=DRAWS,independent_replay=replay,
        seed_pooling_is_distinguished=True,decomposition_rows=len(events),C_checks=10,H_reads=0,query_pre_reads=0,
        target_U_training_numeric_reads=0,models_loaded=0,new_training=0)
