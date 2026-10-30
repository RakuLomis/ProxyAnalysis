"""Read-only PQ1 replay and posthoc summaries. Never fit models or alter frozen outputs."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from threadpoolctl import threadpool_limits

ROOT=Path(__file__).resolve().parents[2]
RUN=ROOT/'outputs/protocol-quantile-drift-20261019/run-01'
OUT=RUN/'posthoc-analysis-20261019'
DOC=ROOT/'docs/protocol-quantile-drift'
FIG=DOC/'figures'
PROTOCOLS=['shadowsocks','vless','trojan','vmess']
LABELS=['bing.com::search_results_view','developer.mozilla.org::document_view','github.com::repository_view',
        'wikipedia.org::article_view','youtube.com::search_results_view','youtube.com::video_playback']
SHORT=['Bing search','MDN document','GitHub repository','Wikipedia article','YouTube search','YouTube video']
MASKS={'G0':[2,4],'G1':[0,3],'G2':[1,5]}
P='Q131-P-small'
REFERENCES=['H96-P-small','Q131-S','Q131-RawPre-small','Q131-G-small']

def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def need(ok,msg):
    if not bool(ok):raise RuntimeError(msg)
def write(p,d):
    p=Path(p);need(p.is_relative_to(OUT),'Analysis-only JSON destination');p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False,default=lambda x:x.item() if isinstance(x,np.generic) else str(x))+'\n',encoding='utf-8')
def save(name,d):
    d.to_parquet(OUT/(name+'.parquet'),index=False)
    (OUT/(name+'.md')).write_text(d.to_markdown(index=False,floatfmt='.6f')+'\n',encoding='utf-8')
def fs(cm):
    den=cm.sum(-1)+cm.sum(-2);diag=np.diagonal(cm,axis1=-2,axis2=-1)
    return np.divide(2*diag,den,out=np.zeros_like(diag,dtype=float),where=den>0)
def cm_of(d):return np.bincount(d.y.to_numpy(int)*6+d.prediction.to_numpy(int),minlength=36).reshape(6,6)

def verify():
    c=read(RUN/'manifests/contract.json');comp=read(RUN/'completion.json')
    need(comp['passed'],'No accepted completion')
    need(sha(RUN/'manifests/contract.json')==read(RUN/'manifests/seal.json')['sha256'],'Contract seal')
    need(sha(ROOT/'plan/protocol-quantile-drift-implementation-plan-20261019.md')==c['plan_sha256'],'Plan changed')
    protected={ROOT/p:h for p,h in {**c['fixed'],**c['source_sha256']}.items()}
    protected[DOC/'complete-report.md']=comp['report_sha256']
    protected[RUN/'predictions/visits.parquet']=read(RUN/'predictions/complete.json')['sha256']
    protected.update({ROOT/p:h for p,h in read(RUN/'models/complete.json')['models'].items()})
    for path,expected in protected.items():need(sha(path)==expected,'Checksum mismatch '+str(path))
    frozen_snapshot={str(p.relative_to(ROOT)):sha(p) for p in [RUN/'completion.json',RUN/'manifests/contract.json',
                     RUN/'models/complete.json',RUN/'predictions/complete.json',RUN/'scores/primary.json',RUN/'scores/C-cost.json',DOC/'complete-report.md']}
    logs=[]
    for branch,expected in [('selection',1920),('outer',420)]:
        files=list((RUN/'models'/branch).rglob('*.pt'));need(len(files)==expected,'Model count '+branch)
        for path in files:
            m=read(path.with_suffix('.json'));need(sha(path)==m['sha256'],'Model checksum')
            a=m['optimizer'];need(a['accepted'] and a['max_gradient']<=1e-5,'Numerical acceptance')
            need(a['objective_replay_error']<1e-10 and a['gradient_replay_error']<1e-10,'Independent replay gate')
            need(a['device']=='cuda:0' and a['dtype']=='float64','CUDA policy')
            logs.append({'branch':branch,**{k:a[k] for k in ['role_id','arm','t','dimensions','seconds','max_gradient',
                          'objective_replay_error','gradient_replay_error','lbfgs_updates','newton_updates','function_evaluations']}})
    need(not list((RUN/'failures').glob('*.json')) if (RUN/'failures').exists() else True,'Failure logs present')
    for stage in ['unit_engineering','P0_P2_prepare','CUDA_budget_pilot','full_training','full_prediction_score']:
        need(read(RUN/'stages'/(stage+'.json'))['passed'],'Stage incomplete')
    return c,comp,pd.DataFrame(logs),frozen_snapshot,len(protected)

def analyze():
    need(not OUT.exists(),'Analysis destination already exists; preserve prior analysis')
    OUT.mkdir(parents=True);FIG.mkdir(parents=True,exist_ok=True)
    c,comp,logs,frozen,checks=verify();arms=c['arms'];save('fit-log-summary',logs)
    d=pd.read_parquet(RUN/'scores/scored-visits.parquet');pred=pd.read_parquet(RUN/'predictions/visits.parquet')
    need(len(d)==12960 and d.visit_id.nunique()==480 and d.content_id.nunique()==30,'Scoring support')
    need(not d.duplicated(['role_id','arm','visit_id']).any(),'Prediction duplicates')
    d['y']=d.label_id.map(dict(zip(LABELS,range(6)))).astype(int)
    d['status']=['U' if y in MASKS[g] else 'C' for y,g in zip(d.y,d.group)]
    pc=[f'p{j}' for j in range(6)];lc=[f'logp{j}' for j in range(6)]
    probs=d[pc].to_numpy();lp=d[lc].to_numpy();y=d.y.to_numpy()
    need(np.allclose(probs.sum(1),1,atol=1e-12) and np.allclose(probs,np.exp(lp),atol=1e-12),'Probability consistency')
    need(np.array_equal(probs.argmax(1),d.prediction),'Argmax mismatch')
    need(pred.sort_values(['role_id','arm','visit_id']).reset_index(drop=True).equals(
        d[list(pred)].sort_values(['role_id','arm','visit_id']).reset_index(drop=True)),'Scored predictions changed')
    d['correct']=d.prediction==d.y;d['CE_row']=-lp[np.arange(len(d)),y]
    d['Brier_row']=((probs-np.eye(6)[y])**2).sum(1);d['confidence']=probs.max(1)
    rows=[];cls=[];contents=sorted(d.content_id.unique());cells=[]
    for p in PROTOCOLS:
        for g in MASKS:
            for a in arms:
                part=d[(d.target==p)&(d.group==g)&(d.arm==a)];need(len(part)==120,'Pooled cell count')
                cm=cm_of(part);f=fs(cm);u=MASKS[g];cc=[j for j in range(6) if j not in u]
                row=dict(target=p,group=g,arm=a,F1_all=f.mean(),F1_U=f[u].mean(),F1_C=f[cc].mean(),
                         accuracy=part.correct.mean(),CE=part.CE_row.mean(),Brier=part.Brier_row.mean())
                for s in ['C','U']:
                    q=part[part.status==s]
                    row.update({f'{k}_{s}':q[col].mean() for k,col in [('CE','CE_row'),('Brier','Brier_row'),('accuracy','correct')]})
                    err=q[~q.correct];row['error_confidence_'+s]=err.confidence.mean() if len(err) else np.nan
                rows.append(row)
                for j in range(6):
                    cls.append(dict(target=p,group=g,arm=a,label=LABELS[j],business=SHORT[j],F1=f[j],
                                    precision=cm[j,j]/cm[:,j].sum() if cm[:,j].sum() else 0.,recall=cm[j,j]/cm[j].sum(),is_U=j in u))
                cells.append([cm_of(part[part.content_id==content]) for content in contents])
    scores=pd.DataFrame(rows);classes=pd.DataFrame(cls)
    old=pd.read_parquet(RUN/'scores/deployment-mask.parquet');idx=['target','group','arm']
    shared=['F1_all','F1_U','F1_C','accuracy','CE','Brier']
    score_error=float(abs(scores.set_index(idx)[shared]-old.set_index(idx)[shared]).to_numpy().max())
    need(score_error<1e-12,'Independent metric replay')
    save('deployment-mask-independent',scores);save('classes-independent',classes)
    pooled=scores.groupby('arm',sort=False).mean(numeric_only=True).reset_index();save('pooled',pooled)
    deployment=scores.groupby(['target','arm'],sort=False).mean(numeric_only=True).reset_index();save('deployment',deployment)
    business=classes[classes.is_U].groupby(['label','business','arm'],sort=False)[['F1','precision','recall']].mean().reset_index();save('business-U',business)
    # Independent CPU replay of the predeclared content-cluster bootstrap.
    cube=np.array(cells).reshape(4,3,9,30,6,6);rng=np.random.default_rng(20261019);mult=np.zeros((10000,30))
    labels=d.groupby('content_id').label_id.first()
    for lab in LABELS:
        ix=np.array([i for i,u in enumerate(contents) if labels[u]==lab]);need(len(ix)==5,'Content strata')
        draws=rng.choice(ix,size=(10000,5),replace=True)
        for j in range(5):np.add.at(mult,(np.arange(10000),draws[:,j]),1)
    flat=np.moveaxis(cube,3,0).reshape(30,-1);boot=[]
    for begin in range(0,10000,250):
        cms=(mult[begin:begin+250]@flat).reshape(-1,4,3,9,6,6);f=fs(cms)
        u=np.stack([np.take(f[:,:,gi,:,:],MASKS[g],axis=-1).mean(-1) for gi,g in enumerate(MASKS)],2).mean((1,2));boot.append(u)
    boot=np.concatenate(boot);point=pooled.set_index('arm').loc[arms,'F1_U'].to_numpy()
    primary=[];orig=read(RUN/'scores/primary.json')['comparisons'];interval_error=0.
    for b,oldrow in zip(REFERENCES,orig):
        ia,ib=arms.index(P),arms.index(b);delta=boot[:,ia]-boot[:,ib];lo,hi=np.quantile(delta,[.00625,.99375])
        value=point[ia]-point[ib];interval_error=max(interval_error,abs(lo-oldrow['CI98_75_low']),abs(hi-oldrow['CI98_75_high']),abs(value-oldrow['delta_F1_U']))
        primary.append(dict(candidate=P,reference=b,delta_F1_U=value,CI_low=lo,CI_high=hi,positive=lo>0))
    need(interval_error<1e-12,'Independent bootstrap mismatch');save('primary-replay',pd.DataFrame(primary))
    exploratory=[]
    for a,b in [('H107-S','H96-S'),('Q71-E-S','H107-S'),('Q71-B-S','Q71-E-S'),('Q131-S','Q71-E-S')]:
        ia,ib=arms.index(a),arms.index(b);lo,hi=np.quantile(boot[:,ia]-boot[:,ib],[.025,.975])
        exploratory.append(dict(candidate=a,reference=b,delta_F1_U=point[ia]-point[ib],CI95_low=lo,CI95_high=hi,exploratory_unadjusted=True))
    save('representation-exploratory',pd.DataFrame(exploratory))
    # All/class/mask error flips and confidence, using the same test rows.
    flips=[];error_rows=[];detail=[]
    for b in REFERENCES:
        a=d[d.arm==P];bb=d[d.arm==b]
        m=a.merge(bb,on=['role_id','visit_id'],suffixes=('_a','_b'),validate='one_to_one')
        m['status']=m.status_a;m['target']=m.target_a;m['content_id']=m.content_id_a;m['business']=m.y_a.map(dict(enumerate(SHORT)))
        m['repaired']=m.correct_a&~m.correct_b;m['added']=~m.correct_a&m.correct_b
        m['both_correct']=m.correct_a&m.correct_b;m['both_wrong']=~m.correct_a&~m.correct_b
        m['confidence_delta']=m.confidence_a-m.confidence_b;m['CE_delta']=m.CE_row_a-m.CE_row_b
        m['Brier_delta']=m.Brier_row_a-m.Brier_row_b;m['reference']=b
        for status in ['all','U','C']:
            part=m if status=='all' else m[m.status==status]
            groups=[('all',part),*[(p,part[part.target==p]) for p in PROTOCOLS]]
            for target,q in groups:
                flips.append(dict(reference=b,status=status,target=target,rows=len(q),repaired=int(q.repaired.sum()),
                                  added=int(q.added.sum()),net_correct=int(q.repaired.sum()-q.added.sum()),both_correct=int(q.both_correct.sum()),both_wrong=int(q.both_wrong.sum()),
                                  CE_delta=q.CE_delta.mean(),Brier_delta=q.Brier_delta.mean()))
        m['transition']=np.select([m.repaired,m.added,m.both_correct],['repaired','added','both_correct'],default='both_wrong')
        for (s,tr),q in m.groupby(['status','transition']):
            error_rows.append(dict(reference=b,status=s,transition=tr,rows=len(q),confidence_P=q.confidence_a.mean(),confidence_reference=q.confidence_b.mean(),
                                   CE_P=q.CE_row_a.mean(),CE_reference=q.CE_row_b.mean(),CE_delta=q.CE_delta.mean(),Brier_delta=q.Brier_delta.mean()))
        detail.append(m[['role_id','visit_id','content_id','target','business','status','reference','repaired','added','CE_delta','Brier_delta','confidence_delta']])
    flips=pd.DataFrame(flips);detail=pd.concat(detail,ignore_index=True);save('error-flips',flips);save('confidence-transitions',pd.DataFrame(error_rows));save('error-flips-detail',detail)
    saved=pd.read_parquet(RUN/'scores/error-flips.parquet');need(int(saved.repaired.sum())==int(detail.repaired.sum()) and int(saved.added_error.sum())==int(detail.added.sum()),'Saved flips replay')
    content=detail[detail.status=='U'].groupby(['reference','content_id','business']).agg(repaired=('repaired','sum'),added=('added','sum'),CE_delta=('CE_delta','mean')).reset_index()
    content['net_correct']=content.repaired-content.added;save('content-flips-U',content)
    masks=scores.pivot_table(index=['target','group'],columns='arm',values='F1_U')
    save('mask-primary-deltas',pd.DataFrame([dict(target=p,group=g,reference=b,delta_F1_U=float(masks.loc[(p,g),P]-masks.loc[(p,g),b])) for p,g in masks.index for b in REFERENCES]))
    selection=[];loco=[];decoder=[];ridge=[]
    for r in c['roles']:
        choices=read(RUN/'selection'/r['id']/'choices.json')['choices']
        for rep,a in choices.items():selection.append(dict(role_id=r['id'],target=r['target'],group=r['group'],representation=rep,t=a['t']))
        loc=pd.read_parquet(RUN/'diagnostics'/r['id']/'loco.parquet');need(len(loc)==32,'LOCO count');loco.append(loc)
        for kind in ['P','G']:
            path=RUN/'mappings'/r['id']/(kind+'.pt');m=read(path.with_suffix('.json'));need(sha(path)==m['sha256'],'Mapping hash')
            ridge.append(dict(role_id=r['id'],kind=kind,**m['optimizer']))
            audit=read(RUN/'views'/r['id']/(kind+'.json'));need(sha(RUN/'views'/r['id']/(kind+'.parquet'))==audit['sha256'],'Mapped view hash')
            decoder.append(dict(role_id=r['id'],target=r['target'],kind=kind,**audit['decoder']))
    loco=pd.concat(loco,ignore_index=True);ridge=pd.concat([pd.DataFrame(ridge),loco[['role_id','kind','equation_residual','gradient_max','gradient_replay_error']]],ignore_index=True)
    need(len(ridge)==2040 and ridge.gradient_max.max()<=1e-8 and ridge.equation_residual.max()<1e-10,'Ridge matrix/gates')
    save('selection',pd.DataFrame(selection));save('decoder',pd.DataFrame(decoder));save('ridge-audits',ridge)
    native=read(RUN/'audits/native-relations.json');need(len(native['roles'])==60,'Qualification roles')
    # Recorded production interfaces are checked; this is not an OS-level access proof.
    reads=read(RUN/'stages/full_prediction_score.json')['reads']
    hreads=[x for x in reads if x['purpose']=='H-post-only-after-all-models'];need(len(hreads)==60,'H query interface count')
    need(all(all(col.startswith('post_') for col in x['numeric_columns']) for x in hreads),'Unexpected H numeric projection')
    cost=read(RUN/'cost-ledger.json');fullstage=read(RUN/'stages/full_training.json')['seconds']
    summary=dict(completed=True,protected_hashes_verified=checks,classification_fits=len(logs),outer=420,selection=1920,ridge_fits=len(ridge),
                 classifier_gradient_max=logs.max_gradient.max(),objective_replay_max=logs.objective_replay_error.max(),gradient_replay_max=logs.gradient_replay_error.max(),
                 newton_cases=int((logs.newton_updates>0).sum()),lbfgs_updates_max=int(logs.lbfgs_updates.max()),function_evaluations_max=int(logs.function_evaluations.max()),
                 ridge_gradient_max=ridge.gradient_max.max(),ridge_equation_max=ridge.equation_residual.max(),metric_replay_error=score_error,bootstrap_replay_error=interval_error,
                 activity_seconds=cost['activity_seconds'],completion_clock_seconds=comp['activity_seconds'],summed_fit_seconds=logs.seconds.sum(),
                 cohort_H96_error=max(max(x['H96_errors'].values()) for x in native['roles']),frozen_snapshot=frozen,
                 fit_seconds_by_branch=logs.groupby('branch').seconds.sum().to_dict(),CUDA_only=True,
                 local_started=datetime.fromtimestamp(c['registered_unix'],timezone(timedelta(hours=8))).isoformat(),
                 local_completed=datetime.fromtimestamp(cost['stages'][-1]['unix'],timezone(timedelta(hours=8))).isoformat())
    write(OUT/'summary.json',summary)
    figures(d,pooled,pd.DataFrame(primary),business)
    # End-to-end analysis writes must not touch any original completion/score seal.
    for p,h in frozen.items():need(sha(ROOT/p)==h,'Frozen result mutated during analysis')
    write(OUT/'verification.json',dict(passed=True,no_training=True,no_PC_AP_reads=True,no_model_changes=True,
              no_new_H_pre_or_U_values=True,analysis_code_sha256=sha(Path(__file__)),frozen_results_unchanged=True,
              metric_replay_error=score_error,bootstrap_replay_error=interval_error))
    print(json.dumps(summary,ensure_ascii=False,indent=2,default=str));print(pd.DataFrame(primary).to_string(index=False))

def figures(d,pooled,primary,business):
    plt.rcParams.update({'font.size':10,'figure.dpi':150,'savefig.dpi':180})
    arms=pooled.arm.tolist();fig,ax=plt.subplots(figsize=(10,5.5));colors=['#e17c3c' if a==P else '#4682b4' for a in arms]
    v=pooled.F1_U.to_numpy();ax.barh(np.arange(len(arms)),100*v,color=colors);ax.set_yticks(np.arange(len(arms)),arms);ax.invert_yaxis();ax.set_xlim(0,100);ax.set_xlabel('F1_U (%)')
    for i,value in enumerate(v):ax.text(100*value+.5,i,f'{100*value:.2f}',va='center',fontsize=9)
    ax.set_title('PQ1: complete 60-role internal evaluation');fig.tight_layout();fig.savefig(FIG/'pq1-pooled-f1.png');plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,3.6));value=100*primary.delta_F1_U.to_numpy();lo=100*primary.CI_low.to_numpy();hi=100*primary.CI_high.to_numpy()
    for i,(vv,ll,hh) in enumerate(zip(value,lo,hi)):
        color='#237a57' if ll>0 else '#777777';ax.errorbar(vv,i,xerr=[[vv-ll],[hh-vv]],fmt='o',capsize=4,color=color)
    ax.axvline(0,color='black',lw=.8);ax.set_yticks(range(4),primary.reference);ax.invert_yaxis();ax.set_xlabel('Q131-P-small minus reference (F1_U percentage points)');ax.set_title('Four primary contrasts: Bonferroni 98.75% intervals');fig.tight_layout();fig.savefig(FIG/'pq1-primary-intervals.png');plt.close(fig)
    piv=business.pivot(index='business',columns='arm',values='F1').loc[SHORT];deltas=np.stack([100*(piv[P]-piv[b]).to_numpy() for b in REFERENCES],1)
    fig,ax=plt.subplots(figsize=(9,4.8));image=ax.imshow(deltas,cmap='RdBu',vmin=-27,vmax=27);ax.set_yticks(range(6),SHORT);ax.set_xticks(range(4),REFERENCES,rotation=20,ha='right')
    for i in range(6):
        for j in range(4):ax.text(j,i,f'{deltas[i,j]:+.2f}',ha='center',va='center',color='white' if abs(deltas[i,j])>16 else 'black')
    fig.colorbar(image,ax=ax,label='F1_U difference (percentage points)');ax.set_title('Business-specific point differences; not separate significance tests');fig.tight_layout();fig.savefig(FIG/'pq1-business-deltas.png');plt.close(fig)
    fig,axes=plt.subplots(2,2,figsize=(11,9),sharex=True,sharey=True)
    for ax,a in zip(axes.ravel(),['H96-P-small','Q131-S','Q131-G-small',P]):
        part=d[(d.arm==a)&(d.status=='U')];need(len(part)==480,'True-U matrix rows');cm=cm_of(part);ax.imshow(cm,cmap='Blues',vmin=0,vmax=80)
        for i in range(6):
            for j in range(6):ax.text(j,i,str(cm[i,j]),ha='center',va='center',fontsize=8,color='white' if cm[i,j]>44 else 'black')
        ax.set_title(a);ax.set_xticks(range(6),range(1,7));ax.set_yticks(range(6),range(1,7));ax.set_xlabel('Predicted class');ax.set_ylabel('True class')
    fig.suptitle('True-U-row confusion (480 visits/arm); diagnostic only, not the F1_U calculation',fontsize=10)
    fig.text(.5,.015,'1 Bing | 2 MDN | 3 GitHub | 4 Wikipedia | 5 YouTube search | 6 YouTube video',ha='center',fontsize=9)
    fig.tight_layout(rect=[0,.04,1,.97]);fig.savefig(FIG/'pq1-U-row-confusions.png');plt.close(fig)

if __name__=='__main__':
    with threadpool_limits(limits=4):analyze()
