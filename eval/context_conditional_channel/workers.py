"""Persistent, separately capability-tagged P/G workers and generated views."""
from common import *
from concurrent.futures import ThreadPoolExecutor
from center import fit, target, predict_latent
from residual_pool import build_kernel
from feasible_connection import decode
from sampler import generate
from gpu_representation import summarize_views
from representation import columns

def frames(r,kind):
    if kind=='P':
        p=package(r,'C-paired','paired');a=p[['content_token','local_visit']].copy();b=a.copy()
        a[ATOMIC]=p[['pre_'+f for f in ATOMIC]].to_numpy();b[ATOMIC]=p[['post_'+f for f in ATOMIC]].to_numpy()
    else:
        a=package(r,'C-group-pre','group');b=package(r,'C-group-post','group')
    return a,b

def kernel_path(r,kind):return OUT/'kernels'/r['id']/kind

def prepare_kernel(r,kind):
    started=time.perf_counter();a,b=frames(r,kind)
    directory=kernel_path(r,kind);pool=build_kernel(a,b,kind,directory)
    if r['kind']=='source':
        lp=directory/'legacy-model.pt'
        if lp.exists():
            info=read(lp.with_suffix('.json'));require(info['input_sha256']==pool['input_sha256'],'Legacy input cache changed');artifact(lp)
        else:
            m,audit=fit(a,target(a,b,kind),with_context=False)
            put(lp,m,kind=kind,input_sha256=pool['input_sha256'],optimizer=audit)
    accepted=directory/'complete.json'
    if not accepted.exists():
        files={rel(p):sha(p) for p in directory.glob('*.pt')}
        write(accepted,dict(passed=True,task_id=r['id'],kind=kind,files=files,input_sha256=pool['input_sha256'],
                           logical_ridge=len(pool['audits'])+(1 if r['kind']=='source' else 0),
                           seconds=time.perf_counter()-started,scope=pool['scope']))
    return read(accepted)

def _query_frame(q):
    d=q.copy()
    if 'local_visit' not in d:d['local_visit']=d.visit_token
    if 'content_token' not in d:d['content_token']=d.content_id.map(lambda x:token('pq-content:',x))
    return d

def make_views(r,kind,source_query=None):
    """Training uses source-pre only; scoring query supplied by gated controller."""
    started=time.perf_counter();directory=kernel_path(r,kind);pool=artifact(directory/'pool.pt')
    require(pool['kind']==kind,'P/G pool crossing')
    training=source_query is None
    if training:
        q=package(r,'source-pre-flow','source-flow');prefix=OUT/'views'/r['id'];purpose='classification-train';M=M_TRAIN
        idcol='visit_token';methods=[a for a in NEW_ARMS if a.startswith('CC-'+kind+'-')]
    else:
        require(r['kind']=='source','Only source query generation is allowed')
        q=source_query;prefix=OUT/'source-predictions'/r['id'];purpose='offline-score';M=M_SCORE
        idcol='visit_id';methods=[a for a in NEW_ARMS if a.startswith('CC-'+kind+'-')]+['Legacy-'+kind+'0']
    q=_query_frame(q);done=prefix/(kind+'-complete.json')
    if done.exists():
        info=read(done)
        for p,h in info['files'].items():checked(ROOT/p,h,'immutable-generated-view')
        return info
    rows={m:[] for m in methods};audits={m:[] for m in methods}
    for visit,g in q.groupby('local_visit',sort=True):
        guard();g=g.reset_index(drop=True);identity=g.iloc[0]
        for method in methods:
            nviews=1 if method.endswith('-C') or method.startswith('Legacy-') else M
            try:
                if method.startswith('Legacy-'):
                    model=artifact(directory/'legacy-model.pt');atomic,audit=decode(predict_latent(model,g));atomic=atomic[None]
                else:
                    atomic,audit=generate(pool,g,method,nviews,purpose,r['id'])
                features,_=summarize_views(atomic)
            except BaseException as exc:
                failure=OUT/'failures'/('generation-'+str(time.time_ns())+'.json')
                write(failure,dict(task_id=r['id'],kind=kind,method=method,visit=str(visit),purpose=purpose,
                                   exception=str(exc),query_pre_atomic=g[ATOMIC].to_dict('records'),automatic_retry=False))
                raise
            d=pd.DataFrame(features.detach().cpu().numpy(),columns=columns('Z167-POS'))
            d[idcol]=identity[idcol];d['view']=np.arange(nviews)
            if training:
                d['protocol']=identity.protocol;d['content_id']=identity.content_id;d['label_id']=identity.label_id
            rows[method].append(d);audits[method].append(audit)
    files={}
    for method in methods:
        path=prefix/(method+'.parquet');d=pd.concat(rows[method],ignore_index=True)
        require(not path.exists(),'Unsealed existing generated payload; inspect before restart')
        save(d,path);write(path.with_suffix('.json'),dict(sha256=sha(path),task_id=r['id'],method=method,rows=len(d),
                    M=1 if method.endswith('-C') or method.startswith('Legacy-') else M,purpose=purpose,kind=kind,
                    input_sha256=pool['input_sha256'],seed=SEED,feature_dimensions=167))
        ap=prefix/(method+'-audit.json');write(ap,dict(task_id=r['id'],method=method,visits=audits[method]))
        files[rel(path)]=sha(path);files[rel(path.with_suffix('.json'))]=sha(path.with_suffix('.json'));files[rel(ap)]=sha(ap)
    result=dict(passed=True,task_id=r['id'],kind=kind,methods=methods,files=files,source_visits=q.local_visit.nunique(),
                generated_views=sum(len(pd.concat(v)) for v in rows.values()),seconds=time.perf_counter()-started,actual_H_reads=0,actual_U_reads=0)
    write(done,result);return result

class KernelWorkers:
    """Long-lived threads; capabilities are functional, not OS isolation."""
    def __init__(self):
        self.executors={k:ThreadPoolExecutor(max_workers=1,thread_name_prefix='CC1-'+k) for k in ['P','G']}
        self.streams={k:torch.cuda.Stream() for k in ['P','G']}
    def submit(self,kind,fn,*args):
        def call():
            try:
                with worker(kind),torch.cuda.stream(self.streams[kind]):
                    self.streams[kind].wait_stream(torch.cuda.default_stream());value=fn(*args);self.streams[kind].synchronize();return value
            except BaseException:
                STOP.set();raise
        return self.executors[kind].submit(call)
    def both(self,fn,r,*args):
        futures=[self.submit(k,fn,r,k,*args) for k in ['P','G']]
        values=[];errors=[]
        for future in futures:
            try:values.append(future.result())
            except BaseException as exc:errors.append(exc)
        if errors:
            original=next((e for e in errors if 'Execution cancelled after a prior failure' not in str(e)),errors[0])
            raise original
        return values
    def close(self):
        for executor in self.executors.values():executor.shutdown(wait=True,cancel_futures=True)
