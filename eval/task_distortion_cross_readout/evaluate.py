"""TD1 complete H post-only evaluation; no fit, selection or query pre input."""
from common import *
from workflow import model_path
from models import predict as predict_n
from linear import predict as predict_l

ENDPOINTS=[(a,'LR',-1) for a in ['S','Raw','P','G']]+[(a,'N',s) for a in ['S','Raw','P','G'] for s in SEEDS]
def eid(material,family,seed): return family+'-'+material+(f'-s{seed}' if family=='N' else '')
NAMES=[eid(*e) for e in ENDPOINTS]

def predict_c():
    done=OUT/'C/predictions/complete.json'
    if done.exists(): return verify_seal(done)
    verify_seal(OUT/'manifests/all-outer-models-seal.json')
    choices=read(OUT/'C/selection/choices.json')['choices']; rows=[]
    for r in contract()['roles']:
        q=old_frame(OLD/'packages'/r['id']/'H-post.parquet','H-query')
        require(len(q)==24 and q.visit_id.is_unique and 'label_id' not in q,'H post-only schema')
        raw=tensor(q[POS])
        for material,family,seed in ENDPOINTS:
            if family=='N':
                p=model_path('C',r,material,'N',seed,choices[r['id']][material]['id']); model=artifact(p)
            else:
                p=(OLD if material in ['P','G'] else PQ2)/'models/outer'/r['id']/(ARM_MAP[material]+'.pt')
                model=old_artifact(p,'H-frozen-model')
            with torch.no_grad():
                z=(predict_n if family=='N' else predict_l)(model,raw)
                lp=z.log_softmax(1); prob=lp.exp()
            a=q[['visit_id']].copy(); a['role_id']=r['id']; a['target']=r['target']; a['group']=r['group']
            a['material']=material; a['family']=family; a['seed']=seed; a['endpoint']=eid(material,family,seed)
            a['prediction']=prob.argmax(1).cpu().numpy()
            for j in range(6):
                a[f'logit{j}']=z[:,j].cpu().numpy(); a[f'logp{j}']=lp[:,j].cpu().numpy(); a[f'p{j}']=prob[:,j].cpu().numpy()
            rows.append(a)
        progress('C_H_post_predicted',role_id=r['id'])
    data=pd.concat(rows,ignore_index=True)
    require(len(data)==23040 and not data.duplicated(['role_id','endpoint','visit_id']).any(),'C complete predictions')
    p=OUT/'C/predictions/visits.parquet'; save(data,p)
    return seal(done,[p],rows=23040,new_NN=720,frozen_LR=240,H_pre_reads=0,labels_read=False)

def f1(cm):
    diag=np.diagonal(cm,axis1=-2,axis2=-1); den=cm.sum(-1)+cm.sum(-2)
    return np.divide(2*diag,den,out=np.zeros_like(diag,dtype=float),where=den>0)

def statistic(cms):
    # [draw, deployment, mask, endpoint, true, pred]
    fs=f1(cms)
    values=[fs[:,:,g,:,:][...,ids].mean(-1) for g,ids in enumerate(MASKS.values())]
    return np.stack(values,axis=2).mean((1,2))

def contrasts(endpoint_values):
    def n(a): return np.stack([endpoint_values[...,NAMES.index(eid(a,'N',s))] for s in SEEDS],-1).mean(-1)
    def l(a): return endpoint_values[...,NAMES.index(eid(a,'LR',-1))]
    return np.stack([n('P')-n('S'),n('P')-n('Raw'),n('P')-n('G'),n('P')-l('P'),
                     (n('P')-n('S'))-(l('P')-l('S'))],-1)

def score_c():
    done=OUT/'C/scores/complete.json'
    if done.exists(): return verify_seal(done)
    verify_seal(OUT/'C/predictions/complete.json'); labs=[]
    for r in contract()['roles']:
        q=old_frame(OLD/'packages'/r['id']/'H-label.parquet','H-score').copy(); q['role_id']=r['id']; labs.append(q)
    labels=pd.concat(labs,ignore_index=True)
    d=pd.read_parquet(OUT/'C/predictions/visits.parquet').merge(labels,on=['role_id','visit_id'],validate='many_to_one')
    require(len(d)==23040 and d.protocol.eq(d.target).all(),'H score routing')
    d['truth']=truths(d); y=d.truth.to_numpy(int); prob=d[[f'p{j}' for j in range(6)]].to_numpy()
    lp=d[[f'logp{j}' for j in range(6)]].to_numpy()
    require(np.isfinite(lp).all() and abs(prob.sum(1)-1).max()<1e-12,'H probability replay')
    d['CE']=-lp[np.arange(len(d)),y]; d['Brier']=((prob-np.eye(6)[y])**2).sum(1)
    d['correct']=d.prediction.eq(d.truth); d['confidence']=prob.max(1)
    save(d,OUT/'C/scores/scored-visits.parquet')
    contents=sorted(d.content_id.unique()); require(len(contents)==30 and d.visit_id.nunique()==480,'H independent units')
    cube=np.zeros((4,3,len(NAMES),30,6,6)); summaries=[]; classes=[]; cms=[]
    for ip,proto in enumerate(PROTOCOLS):
        for ig,group in enumerate(MASKS):
            for ia,name in enumerate(NAMES):
                a=d[(d.target==proto)&(d.group==group)&(d.endpoint==name)]
                require(len(a)==120 and a.visit_id.is_unique,'Five-fold full six-class pooling')
                cm=np.bincount(6*a.truth.to_numpy(int)+a.prediction.to_numpy(int),minlength=36).reshape(6,6)
                fs=f1(cm); missing=MASKS[group]
                row=dict(target=proto,group=group,endpoint=name,material=a.material.iloc[0],family=a.family.iloc[0],
                         seed=int(a.seed.iloc[0]),F1_all=float(fs.mean()),F1_U=float(fs[missing].mean()),
                         F1_C=float(fs[[j for j in range(6) if j not in missing]].mean()),CE=float(a.CE.mean()),
                         Brier=float(a.Brier.mean()),accuracy=float(a.correct.mean()))
                for flag in [True,False]:
                    aa=a[a.is_U==flag]; suffix='U' if flag else 'C'
                    row['CE_'+suffix]=float(aa.CE.mean()); row['Brier_'+suffix]=float(aa.Brier.mean())
                    row['errors_'+suffix]=int((~aa.correct).sum())
                    row['wrong_confidence_'+suffix]=float(aa.loc[~aa.correct,'confidence'].mean()) if (~aa.correct).any() else 0.
                summaries.append(row)
                for j in range(6):
                    classes.append(dict(target=proto,group=group,endpoint=name,business=LABELS[j],
                                        F1=float(fs[j]),precision=float(cm[j,j]/cm[:,j].sum()) if cm[:,j].sum() else 0.,
                                        recall=float(cm[j,j]/cm[j,:].sum()) if cm[j,:].sum() else 0.,
                                        scope='U' if j in missing else 'C'))
                    for k in range(6): cms.append(dict(target=proto,group=group,endpoint=name,truth=j,prediction=k,count=int(cm[j,k])))
                for ic,content in enumerate(contents):
                    aa=a[a.content_id==content]; require(len(aa)==4,'Four repetitions per content')
                    cube[ip,ig,ia,ic]=np.bincount(6*aa.truth.to_numpy(int)+aa.prediction.to_numpy(int),minlength=36).reshape(6,6)
    summary=pd.DataFrame(summaries); keys=['target','group','endpoint','material','family','seed']
    nums=[v for v in summary if v not in keys]
    pooled=summary.groupby(['endpoint','material','family','seed'])[nums].mean().reset_index()
    # Seed means are means of completed F1 metrics, never probability ensembles or pooled seed CMs.
    mean=pooled.groupby(['material','family'])[nums].mean().reset_index()
    deploy=summary.groupby(['target','material','family'])[nums].mean().reset_index()
    for name,frame in [('deployment-mask',summary),('per-seed',pooled),('seed-mean',mean),('deployments',deploy),
                       ('classes',pd.DataFrame(classes)),('confusion-cells',pd.DataFrame(cms))]:
        save(frame,OUT/'C/scores'/(name+'.parquet'))
    ranges=pooled[pooled.family=='N'].groupby('material').agg(
        F1_U_min=('F1_U','min'),F1_U_max=('F1_U','max'),F1_U_sd=('F1_U','std'),
        CE_U_min=('CE_U','min'),CE_U_max=('CE_U','max')).reset_index()
    save(ranges,OUT/'C/scores/seed-ranges.parquet')
    worst=deploy.loc[deploy.groupby(['material','family']).F1_U.idxmin()]
    save(worst,OUT/'C/scores/worst-deployment.parquet')
    point=statistic(cube.sum(3)[None])[0]
    pmap=pooled.set_index('endpoint').F1_U
    require(max(abs(point[j]-pmap[name]) for j,name in enumerate(NAMES))<1e-12,'Registered F1 point replay')
    weights=old_frame(OLD/'scores/bootstrap-content-weights.parquet','H-bootstrap')
    require(list(weights)==contents and len(weights)==10000,'Frozen bootstrap columns/draws')
    wb=weights.to_numpy(float); boot=[]
    for left in range(0,len(wb),250):
        guard(); cm=np.einsum('bc,pgacij->bpgaij',wb[left:left+250],cube,optimize=True)
        boot.append(statistic(cm))
    boot=np.concatenate(boot); cb=contrasts(boot); cp=contrasts(point)
    names=['N-P minus N-S','N-P minus N-Raw','N-P minus N-G','N-P minus L-P','reader interaction']
    records=[]
    for j,name in enumerate(names):
        lo,hi=np.quantile(cb[:,j],[.005,.995])
        records.append(dict(comparison=name,point=float(cp[j]),lower=float(lo),upper=float(hi),positive=bool(lo>0)))
    write(OUT/'C/scores/primary.json',dict(family=5,coverage=.99,quantiles=[.005,.995],draws=10000,
          comparisons=records,conditional_on_fixed_three_seed_models=True,external_blind_validation=False))
    save(pd.DataFrame(boot,columns=NAMES),OUT/'C/scores/bootstrap-endpoints.parquet')
    save(pd.DataFrame(cb,columns=names),OUT/'C/scores/bootstrap-comparisons.parquet')
    # Full error flips, with the single old LR referenced for each seed only as a logical alias.
    flips=[]
    for seed in SEEDS:
        candidate=d[(d.material=='P')&(d.family=='N')&(d.seed==seed)]
        refs=[('S','N',seed),('Raw','N',seed),('G','N',seed),('P','LR',-1),('S','LR',-1)]
        for mat,fam,s in refs:
            reference=d[(d.material==mat)&(d.family==fam)&(d.seed==s)]
            a=candidate.merge(reference,on=['role_id','visit_id'],suffixes=('_a','_b'),validate='one_to_one')
            ff=pd.DataFrame({k:a[k+'_a'] for k in ['target','group','content_id','label_id','is_U']})
            ff['role_id']=a.role_id; ff['visit_id']=a.visit_id; ff['seed']=seed; ff['reference']=eid(mat,fam,s)
            ff['repaired']=a.correct_a&~a.correct_b; ff['added_error']=~a.correct_a&a.correct_b
            ff['changed']=a.prediction_a!=a.prediction_b
            ff['CE_delta']=a.CE_a-a.CE_b; ff['Brier_delta']=a.Brier_a-a.Brier_b; flips.append(ff)
    save(pd.concat(flips,ignore_index=True),OUT/'C/scores/error-flips.parquet')
    s=deploy[(deploy.material=='S')&(deploy.family=='LR')].set_index('target')
    p=deploy[(deploy.material=='P')&(deploy.family=='N')].set_index('target')
    costs=(s.F1_C-p.F1_C).to_dict(); overall=float(np.mean(list(costs.values())))
    write(OUT/'C/scores/C-cost.json',dict(reference='old Z167-POS-S',overall=overall,deployments=costs,
          overall_limit=.01,deployment_limit=.02,passed=overall<=.01 and max(costs.values())<=.02,
          point_practice_screen=True,seed_mean_policy=True))
    files=[p for p in (OUT/'C/scores').rglob('*') if p.is_file() and p.name!='complete.json']
    return seal(done,files,rows=23040,roles=60,independent_contents=30,unique_visits=480,
                H_pre_reads=0,target_U_training_numeric_reads=0,main_family=5)
