"""C-only fit/predict workers; common paired truth opened by separate scorer."""
from common import *
from mapping import train_frames,target,masses,fit,predict
from feasible_connection import encode
from representation import from_atomic,summarize
import subprocess
import common as runtime


def root(r): return OUT/'diagnostics'/r['id']


def worker(r,kind):
    configure(); codecheck(); READS.clear(); begin=time.perf_counter()
    budget_start(28800); local_budget(float(os.environ.get('PQ2_CHILD_CAP_SECONDS','28800')))
    a,b=train_frames(r,kind); query=package(r,'C-diagnostic-query','diagnostic-query'); rows=[]; logs=[]
    try:
        for held in sorted(a.content_token.unique()):
            guard(); aa=a[a.content_token!=held].reset_index(drop=True); bb=b[b.content_token!=held].reset_index(drop=True)
            require(aa.content_token.nunique()==15,'LOCO 15 train contents')
            m,log=fit(aa[ATOMIC],target(aa,bb,kind),masses(aa))
            loads=np.log1p(aa.U_up.to_numpy(float)+aa.U_down.to_numpy(float)); order=np.argsort(loads,kind='stable')
            mw=masses(aa).cpu().numpy(); cdf=np.cumsum(mw[order]); cdf/=cdf[-1]
            cuts=loads[order][np.searchsorted(cdf,[1/3,2/3],side='left')]
            mp=root(r)/'models'/kind/(held+'.pt'); put(mp,m,optimizer=log,kind=kind,held=held,train_load_cuts=cuts.tolist())
            qq=query[query.content_token==held].reset_index(drop=True); require(qq.local_visit.nunique()==4,'LOCO four held visits')
            est,audit=predict(m,qq[ATOMIC]); out=qq[['query_key','content_token','local_visit']].copy(); out[ATOMIC]=est.cpu().numpy()
            out['kind']=kind; out['train_pre_load_band']=np.searchsorted(cuts,np.log1p(qq.U_up.to_numpy(float)+qq.U_down.to_numpy(float)),side='right')
            rows.append(out); logs.append(dict(held=held,**log,decoder=audit))
        p=root(r)/(kind+'-predictions.parquet'); save(pd.concat(rows,ignore_index=True),p)
        forbidden={'C-paired','C-diagnostic-truth'} if kind=='G' else {'C-diagnostic-truth'}
        require(not any(Path(x['path']).stem in forbidden for x in READS),'LOCO worker crossed truth capability')
        write(root(r)/(kind+'-complete.json'),dict(passed=True,predictions_sha256=sha(p),fits=16,seconds=time.perf_counter()-begin,reads=READS,logs=logs,truth_reads=0))
    except BaseException as e:
        write(root(r)/(kind+'-failure.json'),dict(error=str(e),reads=READS,automatic_retry=False)); raise


def score(r):
    # Only entered after both independently executed fit workers sealed predictions.
    truth=package(r,'C-diagnostic-truth','diagnostic-truth'); query=package(r,'C-diagnostic-query','diagnostic-query')
    require(truth.query_key.is_unique and query.query_key.is_unique,'Common query keys')
    summaries=[]; features=[]; support=[]
    for kind in ['P','G']:
        pred=pd.read_parquet(root(r)/(kind+'-predictions.parquet')).set_index('query_key').loc[truth.query_key].reset_index()
        require(pred[['query_key','content_token','local_visit']].equals(truth[['query_key','content_token','local_visit']]),'Common-truth alignment')
        errs=[]
        for held,g in truth.groupby('content_token',sort=True):
            ix=g.index.to_numpy(); pp=pred.iloc[ix]; qq=query.iloc[ix]
            m=artifact(root(r)/'models'/kind/(held+'.pt'))
            dz=(encode(pp[ATOMIC])-encode(g[ATOMIC])); logdiff=np.log1p(from_atomic(pp[ATOMIC]).to_numpy())-np.log1p(from_atomic(g[ATOMIC]).to_numpy())
            rawdiff=from_atomic(pp[ATOMIC]).to_numpy()-from_atomic(g[ATOMIC]).to_numpy()
            err=g[['query_key','content_token','local_visit']].copy(); err['kind']=kind
            err['train_pre_load_band']=pp.train_pre_load_band.to_numpy()
            err['encoded_MSE']=dz.square().mean(1).cpu().numpy(); err['standardized_encoded_MSE']=(dz/m['zscale']).square().mean(1).cpu().numpy()
            for j,f in enumerate(FEATURES): err['logSE_'+f]=logdiff[:,j]**2; err['rawAE_'+f]=abs(rawdiff[:,j])
            errs.append(err)
            for visit,gg in g.groupby('local_visit',sort=True):
                jj=gg.index.to_numpy(); local=np.flatnonzero(g.local_visit.to_numpy()==visit)
                actual=summarize(from_atomic(gg[ATOMIC])); estimated=summarize(from_atomic(pred.iloc[jj][ATOMIC])); ev=err.iloc[local]
                summaries.append(dict(role_id=r['id'],target=r['target'],group=r['group'],kind=kind,held=held,visit=visit,F=len(gg),
                    encoded_MSE=float(ev.encoded_MSE.mean()),standardized_encoded_MSE=float(ev.standardized_encoded_MSE.mean()),
                    p0_MAE=float(abs(estimated['p0']-actual['p0']).mean()),histogram_L1=float(abs(estimated['H96']-actual['H96']).sum()),
                    totals_MSE=float(np.mean((estimated['H107'][96:]-actual['H107'][96:])**2)),
                    ALL_Q60_MSE=float(np.mean((estimated['Z167-ALL'][107:]-actual['Z167-ALL'][107:])**2)),
                    POS_Q60_with_placeholder_MSE=float(np.mean((estimated['Z167-POS'][107:]-actual['Z167-POS'][107:])**2))))
                for j,f in enumerate(FEATURES):
                    truthpos=int(actual['F_pos'][j]); predpos=int(estimated['F_pos'][j]); cell=('positive' if truthpos else 'empty')+'-truth/'+('positive' if predpos else 'empty')+'-prediction'
                    aq=actual['Z167-POS'][107+6*j:113+6*j]; eq=estimated['Z167-POS'][107+6*j:113+6*j]
                    features.append(dict(role_id=r['id'],target=r['target'],group=r['group'],kind=kind,held=held,visit=visit,feature=f,
                        log_MSE=float(ev['logSE_'+f].mean()),raw_MAE=float(ev['rawAE_'+f].mean()),p0_error=float(estimated['p0'][j]-actual['p0'][j]),
                        POS_MSE=float(np.mean((eq-aq)**2)),truth_Fpos=truthpos,pred_Fpos=predpos,cell=cell))
                for band in sorted(ev.train_pre_load_band.unique()):
                    ee=ev[ev.train_pre_load_band==band]
                    support.append(dict(role_id=r['id'],target=r['target'],kind=kind,held=held,visit=visit,load_band=int(band),
                        connection_fraction=len(ee)/len(ev),encoded_MSE=float(ee.encoded_MSE.mean()),standardized_encoded_MSE=float(ee.standardized_encoded_MSE.mean())))
                # Load cuts come exclusively from this held-content model's training pre.
            # Per-connection truth/estimated zero direction errors retained, not used in selection.
        save(pd.concat(errs,ignore_index=True),root(r)/(kind+'-connection-errors.parquet'))
    save(pd.DataFrame(summaries),root(r)/'visit-errors.parquet'); save(pd.DataFrame(features),root(r)/'feature-visit-errors.parquet')
    save(pd.DataFrame(support),root(r)/'load-strata.parquet')
    write(root(r)/'complete.json',dict(passed=True,LOCO_fits=32,visits_per_kind=64,truth='same paired C-post',classification_feedback=False))


def run_role(r):
    if (root(r)/'complete.json').exists(): return
    for kind in ['P','G']:
        guard(); done=root(r)/(kind+'-complete.json')
        if not done.exists():
            cmd=[sys.executable,str(Path(__file__).resolve()),'worker',r['id'],kind]
            remaining=28800-elapsed()
            if runtime._LOCAL_CLOCK:
                remaining=min(remaining,runtime._LOCAL_CLOCK[1]-(time.perf_counter()-runtime._LOCAL_CLOCK[0]))
            require(remaining>0,'LOCO child budget unavailable')
            env=dict(os.environ,PQ2_CHILD_CAP_SECONDS=str(remaining))
            p=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,env=env,timeout=max(1,remaining))
            textfile(root(r)/(kind+'-worker.log'),p.stdout+p.stderr)
            require(p.returncode==0,'LOCO isolated '+kind+' worker failed; inspect diagnostic log')
        meta=read(done); require(meta['truth_reads']==0 and meta['fits']==16,'LOCO worker seal')
        require(sha(root(r)/(kind+'-predictions.parquet'))==meta['predictions_sha256'],'LOCO predictions changed')
    write(root(r)/'predictions-complete.json',dict(passed=True,truth_read=False))
    score(r)


def report():
    d=pd.concat([pd.read_parquet(root(r)/'visit-errors.parquet') for r in contract()['roles']],ignore_index=True)
    f=pd.concat([pd.read_parquet(root(r)/'feature-visit-errors.parquet') for r in contract()['roles']],ignore_index=True)
    save(d,OUT/'diagnostics/common-truth-visit-errors.parquet'); save(f,OUT/'diagnostics/common-truth-feature-visit-errors.parquet')
    metrics=['encoded_MSE','standardized_encoded_MSE','p0_MAE','histogram_L1','totals_MSE','ALL_Q60_MSE','POS_Q60_with_placeholder_MSE']
    pooled=d.groupby('kind')[metrics].mean().reset_index(); save(pooled,OUT/'diagnostics/common-truth-pooled.parquet')
    grouped=f.groupby(['kind','feature','cell']).agg(visits=('visit','size'),mean_POS_MSE=('POS_MSE','mean')).reset_index()
    save(grouped,OUT/'diagnostics/positive-support-cells.parquet')
    textfile(DOC/'common-truth-loco-report.md','# C-only共同真值LOCO恢复诊断\n\n每角色16内容留一；P/G共同查询和同一真实post评分。1920次Ridge，训练15内容；G在独立进程不读取C-paired或诊断真值。内容/访问等权、连接在访问内等权。恢复结果不反馈业务选择，不读取H-pre或目标U训练值。\n\n'+pooled.to_markdown(index=False)+'\n\n占位计入的POS误差不能代替均非空条件误差，详见positive-support-cells和feature-visit-errors。编码MSE含异质坐标；原单位MAE按feature单列。不是因果中介证明。\n')


if __name__=='__main__':
    require(len(sys.argv)==4 and sys.argv[1]=='worker','Restricted worker CLI')
    role=next(r for r in contract()['roles'] if r['id']==sys.argv[2]); require(sys.argv[3] in ['P','G'],'Kind')
    worker(role,sys.argv[3])
