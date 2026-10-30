"""TD1 B frozen readers, sealed predictions, then independent query scoring."""
from common import *
from workflow import model_path
from models import predict as predict_n
from linear import predict as predict_l

def _part(r): return token('TD1-B:',r['id'])[:20]

def predict_b():
    done=OUT/'B/predictions/complete.json'
    if done.exists(): return verify_seal(done)
    verify_seal(OUT/'B/models/complete.json'); files=[]
    for r in contract()['source_tasks']:
        guard(); q=old_frame(OLD/'packages'/r['id']/'source-query-post.parquet','B-query')
        require(len(q)==24 and q.visit_id.is_unique,'B real query membership')
        frames={'R':q.assign(view=0)}
        for material in ['P','G']:
            d=old_frame(OLD/'source-predictions'/r['id']/('CC-'+material+'-V.parquet'),'B-query')
            require(len(d)==1536 and not d.duplicated(['visit_id','view']).any(),'B generated query coverage')
            require(set(d.visit_id)==set(q.visit_id),'B true/generated parent mismatch'); frames[material]=d
        for material in ['R','P','G']:
            for family in ['LR','N']:
                p=model_path('B',r,material,family,20261020 if family=='N' else None,
                             B_RECIPE['id'] if family=='N' else None)
                path=OUT/'B/predictions'/_part(r)/(family+'-'+material+'.parquet')
                if path.exists():
                    m=read(path.with_suffix('.json')); checked(path,m['sha256'],'B-existing-prediction')
                    files.extend([path,path.with_suffix('.json')]); continue
                model=artifact(p); rows=[]
                for domain,d in frames.items():
                    with torch.no_grad():
                        z=(predict_n if family=='N' else predict_l)(model,tensor(d[POS]))
                        lp=z.log_softmax(1); prob=lp.exp()
                    a=d[['visit_id','view']].copy()
                    a['domain']=domain; a['material']=material; a['family']=family
                    for j in range(6):
                        a[f'logit{j}']=z[:,j].cpu().numpy(); a[f'logp{j}']=lp[:,j].cpu().numpy()
                        a[f'p{j}']=prob[:,j].cpu().numpy()
                    a['prediction']=prob.argmax(1).cpu().numpy(); rows.append(a)
                d=pd.concat(rows,ignore_index=True); require(len(d)==3096,'B nine-cell prediction size')
                save(d,path); write(path.with_suffix('.json'),dict(sha256=sha(path),task_id=r['id'],
                       rows=len(d),family=family,material=material,model_sha256=sha(p),labels_read=False))
                files.extend([path,path.with_suffix('.json')])
        progress('B_task_predicted',task_id=r['id'])
    return seal(done,files,models=720,rows=2229120,tasks=120,query_labels_read=False)

def f1(cm):
    den=cm.sum(-1)+cm.sum(-2)
    return np.divide(2*np.diag(cm),den,out=np.zeros(6,dtype=float),where=den>0)

def score_b():
    done=OUT/'B/scores/complete.json'
    if done.exists(): return verify_seal(done)
    verify_seal(OUT/'B/predictions/complete.json'); rows=[]; files=[]; flips=[]
    for r in contract()['source_tasks']:
        guard()
        labels=old_frame(OLD/'packages'/r['id']/'source-query-label.parquet','B-score')
        labels=labels.copy(); labels['truth']=truths(labels)
        allparts=[]
        for material in ['R','P','G']:
            for family in ['LR','N']:
                p=OUT/'B/predictions'/_part(r)/(family+'-'+material+'.parquet')
                a=pd.read_parquet(p).merge(labels,on='visit_id',validate='many_to_one')
                a['mass']=np.where(a.domain.eq('R'),1.,1/64)
                a['CE']=-a[[f'logp{j}' for j in range(6)]].to_numpy()[np.arange(len(a)),a.truth.to_numpy(int)]
                prob=a[[f'p{j}' for j in range(6)]].to_numpy()
                a['Brier']=((prob-np.eye(6)[a.truth.to_numpy(int)])**2).sum(1)
                a['correct']=a.prediction.eq(a.truth); a['confidence']=prob.max(1)
                a['role_id']=r['id']; a['role_target']=r['role_target']; a['query_deployment']=r['query_deployment']
                allparts.append(a)
                for domain,x in a.groupby('domain'):
                    cm=np.bincount(6*x.truth.to_numpy(int)+x.prediction.to_numpy(int),weights=x.mass,minlength=36).reshape(6,6)
                    fs=f1(cm); missing=r['missing']
                    row=dict(role_id=r['id'],role_target=r['role_target'],query_deployment=r['query_deployment'],
                             group=r['group'],material=material,family=family,domain=domain,
                             F1_all=float(fs.mean()),F1_U=float(fs[missing].mean()),
                             F1_C=float(fs[[k for k in range(6) if k not in missing]].mean()),
                             CE=float(np.average(x.CE,weights=x.mass)),Brier=float(np.average(x.Brier,weights=x.mass)),
                             accuracy=float(np.average(x.correct,weights=x.mass)),visit_mass=float(x.mass.sum()))
                    for sub in [True,False]:
                        xx=x[x.is_U==sub]; suffix='U' if sub else 'C'
                        row['CE_'+suffix]=float(np.average(xx.CE,weights=xx.mass))
                        row['Brier_'+suffix]=float(np.average(xx.Brier,weights=xx.mass))
                    rows.append(row)
        data=pd.concat(allparts,ignore_index=True)
        p=OUT/'B/scores/visits'/(_part(r)+'.parquet'); save(data,p); files.append(p)
        baseline=data[(data.material=='R')&(data.family=='LR')][['visit_id','view','domain','correct','prediction','CE','Brier']]
        for (material,family),x in data.groupby(['material','family']):
            ff=x.merge(baseline,on=['visit_id','view','domain'],suffixes=('_a','_b'),validate='one_to_one')
            ff['repaired']=ff.correct_a&~ff.correct_b; ff['added_error']=~ff.correct_a&ff.correct_b
            ff['CE_delta']=ff.CE_a-ff.CE_b; ff['Brier_delta']=ff.Brier_a-ff.Brier_b
            wanted=['role_id','role_target','query_deployment','content_id','label_id','visit_id','view','domain',
                    'material','family','is_U','mass','repaired','added_error','CE_delta','Brier_delta']
            flips.append(ff[wanted])
    d=pd.DataFrame(rows); save(d,OUT/'B/cross-domain-metrics.parquet')
    numeric=[v for v in d if v not in ['role_id','role_target','query_deployment','group','material','family','domain']]
    pooled=d.groupby(['material','family','domain'])[numeric].mean().reset_index()
    save(pooled,OUT/'B/cross-domain-pooled.parquet')
    flip=pd.concat(flips,ignore_index=True); save(flip,OUT/'B/error-flips.parquet')
    files.extend([OUT/'B/cross-domain-metrics.parquet',OUT/'B/cross-domain-pooled.parquet',OUT/'B/error-flips.parquet'])
    return seal(done,files,tasks=120,independent_contents=18,independent_visits=288,
                role_visit_exposures=2880,descriptive=True,no_view_independence_claim=True)
