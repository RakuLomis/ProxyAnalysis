"""Authorized CC1 workflow. No automatic retry after a recorded stop."""
from common import *
from prepare import prepare_task,metadata_audit,prepare_query_pre
from workers import KernelWorkers,prepare_kernel,make_views
from learning import train_probe
from scheduler import train_roles,concurrency_pilot,monitor
import argparse

def skipped(name):return (OUT/'stages'/(name+'.json')).exists()

def seal_source(tasks,pilot=False):
    files={}
    for r in tasks:
        for kind in ['P','G']:
            p=OUT/'kernels'/r['id']/kind/'complete.json';info=read(p);require(info['passed'],'Kernel not accepted')
            files[rel(p)]=sha(p);files.update(info['files'])
        p=OUT/'models/probe'/r['id']/'S.pt';artifact(p);files[rel(p)]=sha(p);files[rel(p.with_suffix('.json'))]=sha(p.with_suffix('.json'))
    p=OUT/('pilot' if pilot else '')/'source-models-complete.json'
    result=dict(passed=True,task_ids=[r['id'] for r in tasks],files=files,source_query_pre_read_before_this_seal=False,
                rules_contract_sha256=sha(OUT/'manifests/contract.json'),scope='fixed-four-source-pilot' if pilot else 'all-120-source-tasks')
    if p.exists():require(read(p)==result,'Source model seal changed')
    else:write(p,result)

def source_generated(tasks,workers,pilot=False):
    files={};costs=[]
    for i,r in enumerate(tasks):
        guard();q=prepare_query_pre(r);results=workers.both(make_views,r,q)
        for result in results:files.update(result['files']);costs.append(result['seconds'])
        progress('source_generation_complete',task_id=r['id'],done=i+1,total=len(tasks),pilot=pilot)
    p=OUT/('pilot' if pilot else '')/'source-predictions-complete.json'
    result=dict(passed=True,task_ids=[r['id'] for r in tasks],files=files,methods=NEW_ARMS+['Legacy-P0','Legacy-G0'],M_score=64)
    if p.exists():require(read(p)==result,'Source generated predictions seal changed')
    else:write(p,result)

def build_tasks(tasks,workers,probes=False,training_views=False):
    out=[]
    for i,r in enumerate(tasks):
        guard();started=time.perf_counter();prepare_task(r);kernel=workers.both(prepare_kernel,r)
        if probes:train_probe(r)
        if training_views:workers.both(make_views,r)
        info=dict(task_id=r['id'],seconds=time.perf_counter()-started,kernels=kernel,probes=probes,training_views=training_views)
        out.append(info);cost_checkpoint('task:'+r['id']);progress('task_build_complete',task_id=r['id'],done=i+1,total=len(tasks),seconds=info['seconds'])
    return out

def pilot(workers):
    c=contract();outer=[r for r in c['roles'] if r['id'] in c['pilot_role_ids']]
    source=[r for r in c['source_tasks'] if r['id'] in c['pilot_source_ids']]
    from tests import baseline_replay
    from source_diagnostics import predict_real,score
    with stage('CUDA_budget_pilot'):
        gpu=[];stop=threading.Event();thread=threading.Thread(target=monitor,args=(stop,gpu),daemon=True);thread.start()
        try:
            start=time.perf_counter();outer_cost=build_tasks(outer,workers,training_views=True)
            for r in outer:baseline_replay(r)
            train_roles(outer,parallelism=1);outer_seconds=time.perf_counter()-start
            start=time.perf_counter();source_cost=build_tasks(source,workers,probes=True);seal_source(source,pilot=True)
            source_generated(source,workers,pilot=True);predict_real(source,pilot=True);score(source,pilot=True)
            source_seconds=time.perf_counter()-start
            concurrency=concurrency_pilot(outer)
            # Unequal outer/source matrix sizes and a factor-two remaining-work reserve.
            estimate=elapsed()+2*(14*outer_seconds+29*source_seconds)+600
            result=dict(passed=estimate<=23040,pilot_activity_seconds=pilot_elapsed(),outer_four_seconds=outer_seconds,
                        source_four_seconds=source_seconds,conservative_full_seconds=estimate,gate_seconds=23040,total_cap_seconds=28800,
                        pilot_ridge_logical_main=248,pilot_LR_main=32,engineering_replay_LR=96,
                        selected_parallelism=concurrency['selected_parallelism'],M_train=8,M_score=64,
                        actual_H_numeric_reads=0,actual_U_training_numeric_reads=0,
                        reason='within_registered_budget' if estimate<=23040 else 'conservative_estimate_exceeds_6.4h',
                        outer_cost=outer_cost,source_cost=source_cost)
            write(OUT/'pilot/promotion.json',result)
            guard();require(result['passed'],'Conservative full estimate exceeds 6.4h; user confirmation required')
        finally:
            stop.set();thread.join(timeout=6)
            save(pd.DataFrame(gpu),OUT/'pilot/pilot-gpu-utilization.parquet')
            write(OUT/'pilot/pilot-gpu-summary.json',dict(samples=len(gpu),mean_utilization=float(np.mean([r['utilization'] for r in gpu])) if gpu else None,
                  peak_memory_MiB=max([r['memory_MiB'] for r in gpu],default=0),torch_peak_allocated_bytes=torch.cuda.max_memory_allocated()))
    promote()

def main():
    budget_start(28800)
    # Manual restart never crosses a failure unless a new approved recovery contract exists.
    require(not any((OUT/'failures').glob('*.json')),'Recorded stop exists: inspect and obtain recovery authorization before restarting')
    if not (OUT/'manifests/seal.json').exists():
        from contract import register
        try:register()
        finally:cost_checkpoint('P0_registration')
    if not skipped('P0_metadata'):
        with stage('P0_metadata'):metadata_audit()
    if not skipped('unit_engineering'):
        from tests import run as tests
        tests()
    workers=KernelWorkers()
    try:
        if not skipped('CUDA_budget_pilot'):pilot(workers)
        require(read(OUT/'pilot/promotion.json')['passed'],'Engineering promotion not qualified')
        c=contract();parallel=read(OUT/'pilot/promotion.json')['selected_parallelism']
        if not skipped('source_models'):
            with stage('source_models'):
                build_tasks(c['source_tasks'],workers,probes=True);seal_source(c['source_tasks'])
        if not skipped('source_generation'):
            with stage('source_generation'):source_generated(c['source_tasks'],workers)
        from source_diagnostics import predict_real,score
        if not skipped('source_prediction_score'):
            with stage('source_prediction_score'):predict_real(c['source_tasks']);score(c['source_tasks'])
        if not skipped('full_outer_training'):
            with stage('full_outer_training'):
                build_tasks(c['roles'],workers,training_views=True);train_roles(c['roles'],parallel)
                models=list((OUT/'models/outer').rglob('*.pt'));require(len(models)==420,'Complete 420 new outer LR endpoints')
                probes=list((OUT/'models/probe').rglob('*.pt'));require(len(probes)==120,'Complete 120 source-only probes')
                files={rel(p):sha(p) for p in models+probes}
                for p in models+probes:files[rel(p.with_suffix('.json'))]=sha(p.with_suffix('.json'))
                for ref in read(OUT/'manifests/frozen-reference-manifest.json')['endpoints']:files[ref['path']]=ref['sha256']
                write(OUT/'models/complete.json',dict(passed=True,task_ids=[r['id'] for r in c['roles']],files=files,outer=420,source_probes=120,frozen_endpoints=360,H_pre_reads=0))
        from evaluate import run as evaluate
        if not skipped('formal_prediction_score'):evaluate()
        from report import run as report
        if not skipped('full_report'):
            with stage('full_report'):report()
        write(OUT/'completion.json',dict(passed=True,roles=60,source_tasks=120,new_outer_LR=420,source_probes=120,logical_endpoints=780,
                predictions=18720,activity_seconds=elapsed(),report_sha256=sha(DOC/'complete-report.md'),H_pre_reads=0,U_training_numeric_reads=0))
        progress('CC1_complete',report=rel(DOC/'complete-report.md'))
    finally:workers.close()

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='status':
        print(json.dumps(read(OUT/'progress.json') if (OUT/'progress.json').exists() else dict(registered=False),ensure_ascii=False,indent=2));raise SystemExit(0)
    try:main()
    except BaseException as exc:
        STOP.set();cost_checkpoint('execution_stopped')
        p=OUT/'failures'/('execution-'+str(time.time_ns())+'.json')
        write(p,dict(reason=str(exc),exception_type=type(exc).__name__,activity_seconds=elapsed(),automatic_restart=False,actual_H_pre_allowed=False))
        progress('CC1_stopped',reason=str(exc))
        from report import closeout
        closeout(str(exc),type(exc).__name__)
        raise
