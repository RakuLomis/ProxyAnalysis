"""Fixed PTP1 engineering, capabilities, CUDA replay and finite cost forecast."""
from common import *
import subprocess
import workflow
import tests_numeric
import lda


def synthetic():
    numeric=tests_numeric.run();audit=tests_numeric.run_lr_audit()
    # Negative permissions fail before resolving/reading a historical path.
    r=contract()['roles'][0];rejections=[]
    for name in ['H-pre','target-U-pre','C-paired','source-query-pre']:
        try:package(r,name)
        except RuntimeError as exc:rejections.append(dict(name=name,reason=str(exc)))
        else:raise RuntimeError('Forbidden package accepted '+name)
    try:package(r,'C-post',r['U_contents'])
    except RuntimeError as exc:rejections.append(dict(name='target-U-post',reason=str(exc)))
    else:raise RuntimeError('Target U contents accepted')
    # Filesystem closeout rehearsal uses only our own tiny synthetic files.
    p=OUT/'pilot/synthetic-control.json';write(p,dict(value=1,status='running'))
    write(p,dict(value=2,status='complete'));require(read(p)==dict(value=2,status='complete'),'Control atomic readback')
    result=dict(passed=True,numeric=numeric,original_LR_audit=audit,permission_rejections=rejections,
                native_import_order=['numpy','pandas','pyarrow','torch'],actual_H_reads=0,target_U_reads=0)
    write(OUT/'pilot/synthetic-acceptance.json',result);return result


class Telemetry:
    def __init__(self):self.stop=threading.Event();self.rows=[];self.thread=None
    def start(self):
        def work():
            while not self.stop.is_set():
                try:
                    v=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=4,
                                     creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    parts=v.stdout.strip().split(',')
                    if len(parts)==2:self.rows.append(dict(unix=time.time(),utilization=float(parts[0]),memory_MiB=float(parts[1])))
                except Exception:pass
                self.stop.wait(1.)
        self.thread=threading.Thread(target=work,daemon=True);self.thread.start();return self
    def finish(self):
        self.stop.set()
        if self.thread:self.thread.join(timeout=5)
        if self.rows:save(pd.DataFrame(self.rows),OUT/'pilot/gpu-utilization.parquet')
        return dict(samples=len(self.rows),mean_utilization=float(np.mean([x['utilization'] for x in self.rows])) if self.rows else None,
                    peak_utilization=max([x['utilization'] for x in self.rows],default=None),peak_memory_MiB=max([x['memory_MiB'] for x in self.rows],default=None))


def pilot():
    cfg=contract();by={r['id']:r for r in cfg['roles']};sb={r['id']:r for r in cfg['source_tasks']}
    timings=[];telemetry=Telemetry().start();torch.cuda.reset_peak_memory_stats()
    try:
        for rid in cfg['pilot_role_ids']:
            r=by[rid];start=time.perf_counter();b=workflow.prepare(r);torch.cuda.synchronize()
            prep=time.perf_counter()-start
            begin=time.perf_counter()
            for arm in PROTO_ARMS:
                workflow.lda_endpoint(r,arm,.5,OUT/'pilot/models'/rid/(arm+'.pt'))
            model,log=workflow.matched_endpoint(r,OUT/'models'/rid/'P-Matched-LR.pt')
            torch.cuda.synchronize();fit_seconds=time.perf_counter()-begin
            old=load_model(r,'S')
            require(torch.equal(old['mu'],b['mu']) and torch.equal(old['scale'],b['scale']),'Historical S common coordinates not exact')
            timings.append(dict(role_id=rid,target=r['target'],kind='outer',prepare_seconds=prep,model_seconds=fit_seconds,
                                LR_max_gradient=log['max_gradient'],seconds=time.perf_counter()-start))
            progress('P1_outer_role_done',role_id=rid,seconds=timings[-1]['seconds'])
        for tid in cfg['pilot_source_ids']:
            r=sb[tid];start=time.perf_counter();workflow.prepare(r)
            for gamma in GAMMAS:
                workflow.lda_endpoint(r,'Post-Proto-Cal',gamma,OUT/'selection/candidates'/r['id']/('gamma-'+str(gamma)+'.pt'))
            torch.cuda.synchronize();timings.append(dict(role_id=tid,target=r['target'],kind='source',seconds=time.perf_counter()-start))
            progress('P1_source_role_done',role_id=tid,seconds=timings[-1]['seconds'])
        # Frozen LDA inference replay: no query features or labels involved.
        r=by[cfg['pilot_role_ids'][0]];b=workflow.prepare(r)
        model,_=workflow.lda_endpoint(r,'P-Proto-Cal',.5)
        raw=b['means']['P-Proto-Cal']*b['scale']+b['mu']
        torch.cuda.synchronize();begin=time.perf_counter()
        serial=[lda.predict(model,raw) for _ in range(8)];torch.cuda.synchronize();serial_seconds=time.perf_counter()-begin
        from concurrent.futures import ThreadPoolExecutor
        def one(_):
            s=torch.cuda.Stream(device=device())
            with torch.cuda.stream(s):
                z=lda.predict(model,raw);s.synchronize();return z
        begin=time.perf_counter()
        with ThreadPoolExecutor(max_workers=8) as pool:parallel=list(pool.map(one,range(8)))
        torch.cuda.synchronize();parallel_seconds=time.perf_counter()-begin
        error=max(float((a-bb).abs().max()) for a,bb in zip(serial,parallel));require(error<=1e-10,'CUDA stream replay')
        # This small analytic workload adopts concurrency only if actually faster.
        streams=8 if parallel_seconds<serial_seconds else 1
        write(OUT/'production-scheduler.json',dict(streams=streams,serial_seconds=serial_seconds,parallel_seconds=parallel_seconds,replay_error=error,
              generation_policy='frozen P/G independent random keys; CPU metadata serial',CUDA_Graph_required=False))
        # Conservative deployment-stratified upper cost; historical certification
        # and P0/P1 already consumed are included, not silently reset.
        outer=[x for x in timings if x['kind']=='outer'];inner=[x for x in timings if x['kind']=='source']
        remain_outer=sum(14*x['seconds'] for x in outer)
        remain_source=116*max(x['seconds'] for x in inner)
        tail=600.
        expected=activity()+remain_outer+remain_source+tail
        conservative=activity()+1.25*(remain_outer+remain_source+tail)
        passed=conservative<=23040
        result=dict(passed=passed,engineering_numeric_passed=True,permissions_passed=True,forecast_within_gate=passed,
              forecast_total_seconds=expected,conservative_total_seconds=conservative,conservative_gate_seconds=23040,
              hard_budget_seconds=28800,pilot_seconds=pilot_activity(),timings=timings,streams=streams,
              stream_replay_error=error,peak_cuda_allocated_MiB=torch.cuda.max_memory_allocated()/1024**2,
              source_query_numeric_reads=0,actual_H_reads=0,target_U_reads=0)
    finally:tele=telemetry.finish()
    result['telemetry']=tele
    write(OUT/'pilot/engineering-acceptance.json',result)
    save(pd.DataFrame(timings),OUT/'pilot/component-timings.parquet')
    textfile(DOC/'engineering-report.md',
        '# PTP1 工程与预算验收\n\n'+
        f"工程数值与权限检查通过：{result['engineering_numeric_passed']}；预计门通过：{passed}。\n\n"+
        f"当前累计活动 {activity()/60:.2f} 分钟；全轮预计 {expected/3600:.3f} 小时，保守预计 {conservative/3600:.3f} 小时，门限 6.4 小时。\n\n"+
        pd.DataFrame(timings).to_markdown(index=False)+'\n\n'+
        '先导仅含固定四部署 G0 和四个 i0 源内任务，未读取实际 H、source-query-pre 或目标 U 训练数值。\n\n'+
        '源内 Post 四折及四点解析候选不包含新 P/G 核。LDA 工程 gamma=0.5，不是正式选择。\n\n'+
        f'GPU采样：{tele}；独立 streams 重放误差 {error:.3g}。\n')
    require(passed,'Conservative full forecast exceeds 6.4-hour gate')
    return result
