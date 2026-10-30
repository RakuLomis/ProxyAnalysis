"""CMA1 fixed-scope engineering, budget promotion and complete orchestration."""
from common import *
import common as runtime
from concurrent.futures import ThreadPoolExecutor
import statistics


def _lr_engineering():
    from linear import fit_linear, predict
    gen=torch.Generator(device=device()).manual_seed(20261020)
    x=torch.randn((192,167),device=device(),dtype=torch.float64,generator=gen)
    y=torch.arange(192,device=device())%6
    slot=dict(x=x,y=y,mass=torch.full((192,),1/192,device=device(),dtype=torch.float64),
              mu=torch.zeros(167,device=device(),dtype=torch.float64),
              scale=torch.ones(167,device=device(),dtype=torch.float64),t=4.)
    # Warm the immutable algorithm adapter and CUDA libraries before timing.
    warm,_=fit_linear(slot,4.,dict(id='engineering/warm',arm='synthetic'))
    streams=[torch.cuda.Stream() for _ in range(8)]
    def work(i,parallel):
        if parallel:
            with torch.cuda.stream(streams[i]):
                m,a=fit_linear(slot,4.,dict(id=f'engineering/parallel/{i}',arm='synthetic'))
                streams[i].synchronize()
                return m,a
        return fit_linear(slot,4.,dict(id=f'engineering/serial/{i}',arm='synthetic'))
    torch.cuda.synchronize(); t=time.perf_counter()
    serial=[work(i,False) for i in range(8)]
    torch.cuda.synchronize(); serial_seconds=time.perf_counter()-t
    t=time.perf_counter()
    with ThreadPoolExecutor(max_workers=8) as pool:
        parallel=list(pool.map(lambda i:work(i,True),range(8)))
    torch.cuda.synchronize(); parallel_seconds=time.perf_counter()-t
    maximum=0.; objective_error=0.
    for (m,a),(n,b) in zip(serial,parallel):
        maximum=max(maximum,float((predict(m,x)-predict(n,x)).abs().max()))
        objective_error=max(objective_error,abs(a['objective']-b['objective']))
    require(maximum<=1e-10 and objective_error<=1e-10,'LR serial/8-stream numerical replay changed')
    return dict(passed=True,synthetic_only=True,engineering_LR=17,
                serial_seconds=serial_seconds,eight_stream_seconds=parallel_seconds,
                maximum_logit_error=maximum,maximum_objective_error=objective_error,
                selected_workers=8 if parallel_seconds<serial_seconds else 1)


def run_engineering():
    marker=OUT/'engineering/complete.json'
    if marker.exists(): return verify_seal(marker)
    from contract import register_engineering_assets
    register_engineering_assets()
    from tests_alignment import run_tests
    from tests_kernel import run
    from telemetry import Monitor
    with Monitor(OUT/'engineering/gpu-utilization.parquet'):
        algebra=run_tests(); write(OUT/'engineering/alignment-tests.json',algebra)
        kernels=run(OUT/'engineering/synthetic-kernels')
        write(OUT/'engineering/kernel-tests.json',kernels)
        lr=_lr_engineering();write(OUT/'engineering/LR-throughput.json',lr)
    return seal(marker,[OUT/'engineering/alignment-tests.json',OUT/'engineering/kernel-tests.json',
                        OUT/'engineering/LR-throughput.json'],synthetic_only=True,
                engineering_business_LR=17,engineering_center_Ridge=20,
                actual_H_reads=0,source_query_reads=0,target_U_training_numeric_reads=0)


def _task_marker(r): return OUT/'models'/r['kind']/r['id']/'complete.json'


def _fit_job(job,stream=None):
    from linear import model_path,fit_linear,save_endpoint,load_endpoint,audit_replay
    from materials import training_fingerprint
    r,arm,slot=job
    p=model_path(r,arm);meta=p.with_suffix('.json')
    if meta.exists():
        info=read(meta)
        require(info['training_fingerprint']==training_fingerprint(slot),'Existing classifier matrix/quality changed')
        model=load_endpoint(r,arm);audit_replay(model,slot)
        return dict(role_id=r['id'],arm=arm,reused=True,alias=info.get('alias',False))
    if stream is not None:
        stream.wait_stream(torch.cuda.default_stream())
        with torch.cuda.stream(stream):
            model,audit=fit_linear(slot,slot['t'],dict(role_id=r['id'],arm=arm))
            stream.synchronize()
    else:
        model,audit=fit_linear(slot,slot['t'],dict(role_id=r['id'],arm=arm))
    save_endpoint(r,arm,slot,model,audit,source_query_reads=0,actual_H_reads=0,
                  target_U_training_numeric_reads=0,alias=False)
    return dict(role_id=r['id'],arm=arm,reused=False,alias=False)


def _seal_task(r):
    from linear import model_path
    files=[]
    for arm in NEW_ARMS:
        p=model_path(r,arm);m=p.with_suffix('.json')
        require(m.exists(),'Task classifier endpoint not complete')
        info=read(m);files.append(m)
        if info.get('alias'):
            require(not p.exists(),'Alias conceals new classifier')
            checked(ROOT/info['alias_path'],info['sha256'],'zero-alias-global-seal')
        else:
            require(p.exists(),'Physical endpoint payload missing');files.append(p)
        files.extend([OUT/'alignment'/r['id']/(arm+'.pt'),
                      OUT/'alignment'/r['id']/(arm+'.json')])
    files.extend([OUT/'C-oof'/r['id']/'complete.json',
                  OUT/'materials'/r['kind']/r['id']/'complete.json'])
    seal(_task_marker(r),files,role_id=r['id'],kind=r['kind'],endpoints=3,
         aliases=sum(bool(read(model_path(r,a).with_suffix('.json')).get('alias')) for a in NEW_ARMS))


def train_tasks(tasks):
    from c_oof import prepare
    from align import fit_role
    from materials import build,base_materials,training_fingerprint
    from linear import model_path,old_model_path,frozen_model
    policy=read(OUT/'engineering/LR-throughput.json')
    workers=int(policy['selected_workers']);streams=[torch.cuda.Stream() for _ in range(workers)]
    pending=[];open_roles=[]; timings=[]
    def flush():
        nonlocal pending,open_roles
        if not pending and not open_roles:return
        guard();start=time.perf_counter()
        if workers==1:
            results=[_fit_job(j) for j in pending]
        else:
            # One worker owns one stream and one solver state; waves never overlap streams.
            results=[]
            for left in range(0,len(pending),workers):
                wave=pending[left:left+workers]
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    futures=[pool.submit(_fit_job,j,streams[i]) for i,j in enumerate(wave)]
                    try: results.extend(f.result() for f in futures)
                    except BaseException:
                        runtime.STOP.set();raise
        for role in open_roles:_seal_task(role)
        progress('CMA1_LR_wave_complete',models=len(results),seconds=time.perf_counter()-start,workers=workers)
        pending=[];open_roles=[]
    for r in tasks:
        guard();marker=_task_marker(r)
        if marker.exists():verify_seal(marker);continue
        began=time.perf_counter();progress('CMA1_task_C_oof',role_id=r['id'],kind=r['kind'])
        t=time.perf_counter();clouds=prepare(r);pool_seconds=time.perf_counter()-t
        t=time.perf_counter();deltas=fit_role(r,clouds);align_seconds=time.perf_counter()-t
        del clouds
        t=time.perf_counter();slots=build(r,deltas);base=base_materials(r)
        references=['R','P','G'] if r['kind']=='source' else BASE_ARMS
        for reference in references:frozen_model(r,reference,base[reference])
        generation_seconds=time.perf_counter()-t
        for arm,slot in slots.items():
            p=model_path(r,arm);meta=p.with_suffix('.json')
            if meta.exists():
                require(read(meta)['training_fingerprint']==training_fingerprint(slot),'Existing endpoint incompatible')
                continue
            if bool(torch.equal(deltas[arm],torch.zeros_like(deltas[arm]))):
                reference=('P' if arm!='G-Align' else 'G') if r['kind']=='source' else (
                    'L-P' if arm!='G-Align' else 'L-G')
                require(training_fingerprint(slot)==training_fingerprint(base[reference]),
                        'Zero delta failed exact old-risk fingerprint')
                old=old_model_path(r,reference);info=old_read(old.with_suffix('.json'),'zero-alias-metadata')
                write(meta,dict(role_id=r['id'],kind=r['kind'],arm=arm,alias=True,alias_path=rel(old),
                      sha256=info['sha256'],training_fingerprint=training_fingerprint(slot),
                      t=slot['t'],zero_delta=True,refitted=False))
            else:pending.append((r,arm,slot))
        open_roles.append(r)
        item=dict(role_id=r['id'],kind=r['kind'],pool_seconds=pool_seconds,align_seconds=align_seconds,
                  generation_reference_seconds=generation_seconds,prepare_seconds=time.perf_counter()-began)
        write(OUT/'timings'/r['kind']/r['id']/'training.json',item);timings.append(item)
        progress('CMA1_task_prepared',**item)
        if len(pending)>=workers:flush()
    flush()
    return timings


def run_pilot():
    require((OUT/'engineering/complete.json').exists(),'Engineering must pass first')
    from contract import freeze_code,register_final_kernel_assets
    from telemetry import Monitor
    register_final_kernel_assets()
    final=OUT/'engineering/final-interface-checks.json'
    if not final.exists():
        from tests_alignment import run_tests
        from tests_kernel import run
        with stage('P1_final_interface_replay'):
            algebra=run_tests();kernels=run(OUT/'engineering/synthetic-kernels')
            # Existing synthetic kernels are immutable cache hits, not new scientific fits.
            c=contract();r=dict(c['roles'][0]);r['C_contents']=list(r['U_contents'])
            rejected=False
            try:package(r,'C-post','train',columns=['content_id'])
            except RuntimeError as exc:rejected='changed a sealed role' in str(exc)
            require(rejected,'Altered role permission was not rejected')
            write(final,dict(passed=True,algebra=algebra,kernels=kernels,
                  altered_role_rejected=rejected,actual_H_reads=0,source_query_reads=0,
                  target_U_training_numeric_reads=0,
                  code_sha256={rel(p):sha(p) for p in CODE.glob('*.py')}))
    freeze_code();c=contract()
    tasks=[r for r in c['source_tasks'] if r['id'] in c['pilot_source_ids']]+[
           r for r in c['roles'] if r['id'] in c['pilot_role_ids']]
    require(len(tasks)==24,'Fixed pilot requires 12 source and 12 outer scopes')
    with Monitor(OUT/'pilot/gpu-utilization.parquet'):
        with stage('P2_pilot_training'):train_tasks(tasks)
    with stage('P2_pilot_budget'):
        records=[read(OUT/'timings'/r['kind']/r['id']/'training.json') for r in tasks]
        predicted=0.;details=[]
        for kind,total in [('source',120),('outer',60)]:
            costs=[v['prepare_seconds'] for v in records if v['kind']==kind]
            elapsed_tasks=sum(costs)
            median=statistics.median(costs)
            conservative=max(costs)*1.5
            remaining=total-len(costs)
            predicted+=remaining*conservative
            details.append(dict(kind=kind,pilot_tasks=len(costs),total_tasks=total,
                                median_seconds=median,maximum_seconds=max(costs),
                                conservative_seconds=conservative,remaining=remaining,
                                pilot_preparation_seconds=elapsed_tasks))
        # Explicit allowance for classification waves, M64 diagnostic replay, H, scoring and report.
        reserve=1800.+.25*predicted
        estimate=elapsed()+predicted+reserve
        passed=pilot_elapsed()<3600 and estimate<=23040
        result=dict(passed=passed,pilot_activity_seconds=pilot_elapsed(),activity_seconds=elapsed(),
                    conservative_total_seconds=estimate,remaining_task_estimate=predicted,
                    scoring_IO_and_LR_reserve=reserve,details=details,
                    pilot_cap=3600,full_cap=28800,conservative_gate=23040,
                    H_reads=0,source_query_reads=0,target_U_training_numeric_reads=0)
        write(OUT/'pilot/budget.json',result)
        require(passed,'CMA1 engineering pilot conservative budget gate not met; confirmation required')
        seal(OUT/'pilot/promotion.json',[_task_marker(r) for r in tasks]+[OUT/'pilot/budget.json'],
             scopes=24,trajectories=72,conservative_total_seconds=estimate)
        promote()
    return result


def seal_all_models():
    tasks=contract()['source_tasks']+contract()['roles']
    files=[]
    for r in tasks:
        verify_seal(_task_marker(r));files.append(_task_marker(r))
    return seal(OUT/'manifests/all-models-seal.json',files,scopes=180,new_logical_LR=540,
                alignment_trajectories=540,source_query_reads=0,H_reads=0)


def run_full():
    require((OUT/'pilot/promotion.json').exists(),'Full matrix requires accepted pilot promotion')
    verify_seal(OUT/'pilot/promotion.json')
    from telemetry import Monitor
    from evaluate import predict_source,score_source,predict_outer,score_outer
    from diagnostics import run_C_diagnostics
    from report import report
    c=contract()
    with Monitor(OUT/'gpu-utilization-full.parquet'):
        with stage('P3_complete_training'):
            train_tasks(c['source_tasks']+c['roles']);seal_all_models()
        with stage('P4_C_M64_diagnostics'):run_C_diagnostics()
        with stage('P4_source_prediction'):predict_source()
        with stage('P4_source_score'):score_source()
        with stage('P5_H_prediction'):predict_outer()
        with stage('P5_H_score'):score_outer()
    with stage('final_report'):report_path=report()
    require((OUT/'outer/scores/complete.json').exists(),'Full H scoring incomplete')
    write(OUT/'completion.json',dict(passed=True,roles=60,source_tasks=120,
          H_predictions=10080,alignment_trajectories=540,activity_seconds=elapsed(),
          H_pre_reads=0,target_U_training_numeric_reads=0,old_CC1_TD1_mutated=False,
          report=rel(report_path),report_sha256=sha(report_path)))
    progress('CMA1_completed',activity_seconds=elapsed())
