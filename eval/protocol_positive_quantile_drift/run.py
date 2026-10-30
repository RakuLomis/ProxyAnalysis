"""Predeclared gates -> fixed pilot -> complete matrix, never partial H selection."""
from common import *
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor

def skipped(name): return (OUT/'stages'/(name+'.json')).exists()

def monitor(stop,rows):
    while not stop.is_set():
        try:
            p=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=5)
            if p.returncode==0:
                v=p.stdout.strip().splitlines()[0].split(','); rows.append(dict(unix=time.time(),utilization=float(v[0]),memory_MiB=float(v[1]),power_W=float(v[2])))
        except (OSError,ValueError,subprocess.TimeoutExpired): pass
        stop.wait(1.)

def concurrency_pilot(r):
    from learning import baseline
    from numeric import fit
    configs=[(rep,t) for rep in REPS for t in TS]
    slots={rep:baseline(r,rep,0) for rep in REPS}; timings={}; results={}; gpu=[]; stop=threading.Event()
    thread=threading.Thread(target=monitor,args=(stop,gpu),daemon=True); thread.start()
    def job(spec,concurrent):
        rep,t=spec; s=slots[rep]
        stream=torch.cuda.Stream() if concurrent else torch.cuda.current_stream()
        with torch.cuda.stream(stream):
            m,log=fit(s['x'],s['y'],s['mass'],t,dict(role_id='throughput',arm=rep+str(t)))
            stream.synchronize(); return m,log
    try:
        for count in [1,8]:
            begin=time.perf_counter()
            if count==1: values=[job(c,False) for c in configs]
            else:
                torch.cuda.synchronize()
                with ThreadPoolExecutor(max_workers=8) as pool: values=list(pool.map(lambda c:job(c,True),configs))
            torch.cuda.synchronize(); timings[str(count)]=time.perf_counter()-begin; results[count]=values
        errors=[]
        for (a,la),(b,lb) in zip(results[1],results[8]):
            error=max(float((a[k]-b[k]).abs().max()) for k in ['weight','bias'])
            require(error<1e-10,'Concurrency deterministic parameter replay'); errors.append(error)
        use8=timings['8']<timings['1']
        write(OUT/'pilot/concurrency.json',dict(passed=True,timings_seconds=timings,models_per_case=8,physical_fits=16,
              concurrency8_faster=use8,parameter_errors=errors,selected_parallelism=8 if use8 else 1,
              note='throughput observation; worker scheduler may remain serial unless adoption equivalence is sealed'))
        save(pd.DataFrame(gpu),OUT/'pilot/gpu-utilization.parquet')
    finally:
        stop.set(); thread.join(timeout=6)
        write(OUT/'pilot/gpu-summary.json',dict(samples=len(gpu),mean_utilization=float(np.mean([v['utilization'] for v in gpu])) if gpu else None,
              peak_device_memory_MiB=max([v['memory_MiB'] for v in gpu],default=0),torch_peak_allocated_bytes=torch.cuda.max_memory_allocated()))

def mapping_roles(roles):
    from mapping_replay import run_role
    for i,r in enumerate(roles):
        guard()
        if not (OUT/'views'/r['id']/'complete.json').exists(): run_role(r)
        progress('mapping_roles',done=i+1,total=len(roles),activity_seconds=elapsed())

def classify_roles(roles,pilot=False):
    from learning import train_role
    for i,r in enumerate(roles):
        guard()
        if not (OUT/'models/outer'/r['id']/'complete.json').exists(): train_role(r)
        progress('classification_roles',done=i+1,total=len(roles),pilot=pilot,activity_seconds=elapsed())

def loco_roles(roles):
    from loco_common_truth import run_role
    for i,r in enumerate(roles):
        guard(); run_role(r)
        progress('common_truth_LOCO',done=i+1,total=len(roles),H_reads=0,activity_seconds=elapsed())


def pilot():
    with stage('CUDA_budget_pilot'):
        c=contract(); roles=[r for r in c['roles'] if r['id'] in c['pilot_role_ids']]
        local_budget(3600)
        started=time.perf_counter(); mapping_roles(roles); loco_roles(roles); concurrency_pilot(roles[0]); classify_roles(roles,pilot=True)
        seconds=time.perf_counter()-started
        require(seconds<3600,'Pilot 1h activity cap')
        # Full work has 15 role-blocks; retain a factor 2 margin and include spent cost.
        estimate=elapsed()+14*seconds*2
        passed=estimate<=23040
        write(OUT/'pilot/promotion.json',dict(passed=passed,pilot_roles=4,pilot_classifier_main=96,pilot_ridge_main=128,
             engineering_replay_fits=20,seconds=seconds,conservative_full_seconds=estimate,full_gate_seconds=23040,
             global_cap_seconds=28800,H_reads=0,main_classifier_cap=1440,reason='within_budget' if passed else 'estimated_budget_exceeds_gate'))
        require(passed,'Conservative full estimate exceeds 6.4h; user confirmation required')
        local_budget()
        textfile(DOC/'engineering-and-budget-pilot.md','# PQ2工程和预算先导\n\n固定f0/G0四部署；不读实际H/U。两个167维表示、96个主LR、128个LOCO Ridge；另有20个工程重放LR。\n\n'+json.dumps(read(OUT/'pilot/promotion.json'),ensure_ascii=False,indent=2)+'\n\n'+json.dumps(read(OUT/'pilot/concurrency.json'),ensure_ascii=False,indent=2))

def main():
    from contract import run as register
    from tests import run as tests
    from prepare import run as prepare
    if not (OUT/'manifests/seal.json').exists(): register()
    budget_start(28800)
    if not skipped('unit_engineering'): tests()
    if not skipped('P0_P2_prepare'): prepare()
    if not skipped('CUDA_budget_pilot'): pilot()
    require(read(OUT/'pilot/promotion.json')['passed'],'Promotion not qualified')
    roles=contract()['roles']
    if not skipped('full_training'):
        with stage('full_training'):
            mapping_roles(roles); loco_roles(roles); classify_roles(roles)
            models=list((OUT/'models/outer').rglob('*.pt')); selection=list((OUT/'models/selection').rglob('*.pt'))
            require(len(models)==480 and len(selection)==960,'Full classifier endpoint matrix')
            write(OUT/'models/complete.json',dict(passed=True,outer=480,selection=960,models={rel(p):sha(p) for p in models},H_reads=0))
    from loco_common_truth import report as loco_report
    loco_report()
    from evaluate import run as evaluate
    if not skipped('full_prediction_score'): evaluate()
    from report import run as report
    if not skipped('full_report'):
        with stage('full_report'): report()
    done=read(OUT/'completion.json'); done['report_sha256']=sha(DOC/'complete-report.md'); done['report_complete']=True
    done['activity_seconds']=elapsed(); write(OUT/'completion.json',done)
    progress('PQ2_complete',activity_seconds=elapsed(),report=rel(DOC/'complete-report.md'))

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='status':
        print(json.dumps(read(OUT/'progress.json') if (OUT/'progress.json').exists() else {'registered':False},ensure_ascii=False,indent=2))
        raise SystemExit(0)
    try: main()
    except BaseException as e:
        textfile(DOC/'execution-status.md',f'# PQ2 execution stopped\n\n{type(e).__name__}: {e}\n\nHistorical runs unchanged. No automatic retry or setting changes. Inspect outputs failures and stage logs before authorization.\n')
        raise
