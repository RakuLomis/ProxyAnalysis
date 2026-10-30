"""All models -> post-only predictions -> all predictions -> labels/score."""
from common import *
from representation import ATOMIC,aggregate,HIST,columns,from_atomic,summarize
import pyarrow.dataset as ds

COMPARISONS=[('Q131-P-small',b) for b in ['H96-P-small','Q131-S','Q131-RawPre-small','Q131-G-small']]

def hpackage(r):
    # Post-only projection, even inside the trusted producer. No pre numeric columns.
    cols=['session_id','content_id','protocol',*['post_'+f for f in ATOMIC]]
    filt=(ds.field('protocol')==r['target'])&ds.field('content_id').isin(r['validation_contents'])
    d=ds.dataset(NATIVE).to_table(columns=cols,filter=filt).to_pandas()
    READS.append(dict(path=rel(NATIVE),purpose='H-post-only-after-all-models',role_id=r['id'],numeric_columns=[c for c in cols if c.startswith('post_')]))
    rows=[]
    for sid,g in d.groupby('session_id',sort=True):
        a=g[['post_'+f for f in ATOMIC]].copy(); a.columns=ATOMIC; v=summarize(from_atomic(a))
        row=dict(visit_id=token('business-query-v1:',sid))
        row.update(dict(zip(HIST,v['H96'])))
        for rep in REPS:row.update(dict(zip(columns(rep),v[rep])))
        rows.append(row)
    q=pd.DataFrame(rows); require(len(q)==24,'H query count')
    store(r,'H-post',q); return package(r,'H-post','query')

def f1(cm):
    diag=torch.diagonal(cm,dim1=-2,dim2=-1); den=cm.sum(-1)+cm.sum(-2)
    return torch.where(den>0,2*diag/den,torch.zeros_like(den))

def f1u(cms):
    fs=f1(cms)
    return torch.stack([fs[:,:,g,:,MASKS[m]].mean(-1) for g,m in enumerate(MASKS)],2).mean((1,2))

def table(d):
    return d.to_markdown(index=False,floatfmt='.6f')

def run():
    with stage('full_prediction_score'):
        c=contract(); rows=[]
        for r in c['roles']:
            q=hpackage(r)
            for arm in ARMS:
                if arm=='H96-P-small':
                    p=ROOT/'outputs/strongpost-training-intervention-20261009/run-01/models'/r['id']/'P-small.pt'; raw=tensor(q[HIST])
                elif arm=='H96-S':
                    p=ROOT/'outputs/calibrated-deployment-business-transfer-20261006/run-04/models'/r['id']/f"CT2-t{r['t']:g}.pt"; raw=tensor(q[HIST])
                else:
                    p=OUT/'models/outer'/r['id']/(arm+'.pt')
                    rep=arm[:-2] if arm.endswith('-S') else 'Q131'; raw=tensor(q[columns(rep)])
                if arm.startswith('H96'): checked(p,c['fixed'][rel(p)],'frozen-model')
                m=artifact(p)
                with torch.no_grad():
                    z=((raw-m['mu'])/m['scale'])@m['weight'].T+m['bias']; lp=z.log_softmax(1); prob=z.softmax(1)
                require(torch.isfinite(lp).all() and torch.isfinite(prob).all(),'Invalid prediction')
                out=pd.DataFrame(prob.cpu().numpy(),columns=[f'p{i}' for i in range(6)])
                for j in range(6):out[f'logp{j}']=lp[:,j].cpu().numpy()
                out['prediction']=prob.argmax(1).cpu().numpy(); out['visit_id']=q.visit_id.to_numpy()
                out['role_id']=r['id']; out['arm']=arm; out['target']=r['target']; out['group']=r['group']; rows.append(out)
        d=pd.concat(rows,ignore_index=True); require(len(d)==12960 and d.visit_id.nunique()==480,'Full prediction coverage')
        save(d,OUT/'predictions/visits.parquet'); write(OUT/'predictions/complete.json',dict(sha256=sha(OUT/'predictions/visits.parquet'),rows=len(d),H_pre_reads=0,H_labels_read=False))
        labels=[]
        for r in c['roles']:
            # Read numeric-free global identity/label columns only after prediction seal.
            filt=(ds.field('protocol')==r['target'])&ds.field('content_id').isin(r['validation_contents'])
            q=ds.dataset(NATIVE).to_table(columns=['session_id','content_id','label_id'],filter=filt).to_pandas().drop_duplicates()
            q['visit_id']=q.session_id.map(lambda x:token('business-query-v1:',x)); q=q.drop(columns='session_id')
            store(r,'H-label',q); q=package(r,'H-label','score'); q['role_id']=r['id']; labels.append(q)
        d=d.merge(pd.concat(labels),on=['role_id','visit_id'],validate='many_to_one'); save(d,OUT/'scores/scored-visits.parquet')
        contents=sorted(d.content_id.unique()); cells=[]; summaries=[]; classes=[]
        for proto in PROTOCOLS:
            for group in MASKS:
                for arm in ARMS:
                    a=d[(d.target==proto)&(d.group==group)&(d.arm==arm)]; y=truths(a); pred=a.prediction.to_numpy(int)
                    require(len(a)==120 and a.visit_id.is_unique,'Five-fold pooled test cohort')
                    cm=np.bincount(6*y+pred,minlength=36).reshape(6,6); fs=f1(tensor(cm)).cpu().numpy()
                    pp=a[[f'p{i}' for i in range(6)]].to_numpy(); lp=a[[f'logp{i}' for i in range(6)]].to_numpy()
                    u=MASKS[group]; cidx=[j for j in range(6) if j not in u]
                    summaries.append(dict(target=proto,group=group,arm=arm,F1_all=float(fs.mean()),F1_U=float(fs[u].mean()),F1_C=float(fs[cidx].mean()),
                        accuracy=float((y==pred).mean()),CE=float(-lp[np.arange(len(a)),y].mean()),Brier=float(((pp-np.eye(6)[y])**2).sum(1).mean())))
                    for j in range(6):classes.append(dict(target=proto,group=group,arm=arm,label=LABELS[j],F1=float(fs[j])))
                    member=[]
                    for content in contents:
                        aa=a[a.content_id==content]; yy=truths(aa); zz=aa.prediction.to_numpy(int)
                        require(len(aa)==4,'Four independent repeats per content'); member.append(np.bincount(6*yy+zz,minlength=36).reshape(6,6))
                    cells.append(member)
                    save(pd.DataFrame(cm),OUT/'scores/confusion'/proto/group/(arm+'.parquet'))
        summary=pd.DataFrame(summaries); save(summary,OUT/'scores/deployment-mask.parquet'); save(pd.DataFrame(classes),OUT/'scores/classes.parquet')
        pooled=summary.groupby('arm',sort=False).mean(numeric_only=True).reset_index(); save(pooled,OUT/'scores/pooled.parquet')
        cube=tensor(np.asarray(cells)).reshape(4,3,9,30,6,6); rng=np.random.default_rng(20261019); mult=np.zeros((10000,30))
        mapping=d.groupby('content_id').label_id.first()
        for label in LABELS:
            ix=np.array([i for i,u in enumerate(contents) if mapping[u]==label]); require(len(ix)==5,'Five independent contents per class')
            draws=rng.choice(ix,size=(10000,5),replace=True)
            for j in range(5):np.add.at(mult,(np.arange(10000),draws[:,j]),1)
        boot=[]
        for start in range(0,10000,256):boot.append(f1u(torch.einsum('bc,pgacij->bpgaij',tensor(mult[start:start+256]),cube)).cpu().numpy())
        boot=np.concatenate(boot); point=f1u(cube.sum(3)[None]).cpu().numpy()[0]; comparison=[]
        for a,b in COMPARISONS:
            ia,ib=ARMS.index(a),ARMS.index(b); v=boot[:,ia]-boot[:,ib]; lo,hi=np.quantile(v,[.00625,.99375])
            comparison.append(dict(candidate=a,reference=b,delta_F1_U=float(point[ia]-point[ib]),CI98_75_low=float(lo),CI98_75_high=float(hi),positive_increment=bool(lo>0)))
        write(OUT/'scores/primary.json',dict(family=4,coverage=.9875,bootstrap_contents=30,draws=10000,conditional_on_fixed_models=True,comparisons=comparison))
        flips=[]
        for a,b in COMPARISONS:
            x=d[d.arm==a].merge(d[d.arm==b],on=['role_id','visit_id'],suffixes=('_a','_b'),validate='one_to_one')
            y=x.label_id_a.map(dict(zip(LABELS,range(6)))); ac=x.prediction_a==y; bc=x.prediction_b==y
            ff=x[['role_id','visit_id','content_id_a','target_a','group_a']].copy(); ff['candidate']=a; ff['reference']=b
            ff['repaired']=ac&~bc; ff['added_error']=~ac&bc; ff['changed']=x.prediction_a!=x.prediction_b; flips.append(ff)
        save(pd.concat(flips),OUT/'scores/error-flips.parquet')
        baseline=summary[summary.arm=='H96-P-small'].set_index(['target','group'])
        cand=summary[summary.arm=='Q131-P-small'].set_index(['target','group']); costs=baseline.F1_C-cand.F1_C
        cost=dict(overall_C_F1_cost=float(costs.mean()),deployment_C_cost=costs.groupby('target').mean().to_dict(),
                  passed=bool(costs.mean()<=.01 and costs.groupby('target').mean().max()<=.02))
        write(OUT/'scores/C-cost.json',cost)
        textfile(DOC/'complete-report.md','# PQ1 full internal evaluation\n\n## Status and scope\n\nAll 60 roles completed. 480 visits, 30 global contents, four TCP deployments. No H-pre or target-U training values; historical cohort, not external blind validation.\n\n## Pooled results\n\n'+table(pooled)+'\n\n## Four primary comparisons (joint 98.75% intervals)\n\n'+table(pd.DataFrame(comparison))+'\n\n## Practice cost\n\n```json\n'+json.dumps(cost,ensure_ascii=False,indent=2)+'\n```\n\n## Boundaries\n\nFinite quantiles omit temporal and joint detail. Necessary feasible summaries are not generated TCP sessions. Conditional centers are not a fully validated probability kernel. P-G tests the pipeline correspondence granularity, not pure flow-identity mutual information. Input relies on the registered offline-associated common TCP cohort and browser-based window. All negative and uncertain endpoints are retained.\n')
        write(OUT/'completion.json',dict(passed=True,outer_models=420,inner_models=1920,roles=60,predictions=12960,report_sha256=sha(DOC/'complete-report.md'),activity_seconds=elapsed()))
        progress('PQ1_complete',primary=comparison,C_cost=cost,activity_seconds=elapsed())
