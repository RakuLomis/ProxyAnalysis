"""Fixed workload throughput comparison and independent LR scheduling."""
from common import *
from concurrent.futures import ThreadPoolExecutor
import subprocess
from learning import slots,role_t,train_endpoint
from numeric import fit

def monitor(stop,rows):
    while not stop.is_set():
        try:
            p=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=5)
            if p.returncode==0:
                v=p.stdout.strip().splitlines()[0].split(',');rows.append(dict(unix=time.time(),utilization=float(v[0]),memory_MiB=float(v[1]),power_W=float(v[2])))
        except (OSError,ValueError,subprocess.TimeoutExpired):pass
        stop.wait(1.)

def concurrency_pilot(roles):
    cases=[]
    for r in roles:
        for arm,s in slots(r).items():cases.append((r,arm,s,role_t(r)))
    require(len(cases)==28,'Pilot engineering base cases')
    cases+=cases[:4];streams=[torch.cuda.Stream() for _ in range(8)]
    timings={};outputs={};gpu=[];stop=threading.Event();thread=threading.Thread(target=monitor,args=(stop,gpu),daemon=True);thread.start()
    def one(item,count,index):
        r,arm,s,t=item;stream=streams[index%8] if count>1 else torch.cuda.current_stream()
        with torch.cuda.stream(stream):
            m,log=fit(s['x'],s['y'],s['mass'],t,dict(role_id=r['id'],arm='engineering-'+arm))
            stream.synchronize();return {k:v.detach().cpu().clone() for k,v in m.items()},log
    try:
        for count in [1,8,32]:
            guard();torch.cuda.synchronize();start=time.perf_counter()
            if count==1:values=[one(c,1,i) for i,c in enumerate(cases)]
            else:
                with ThreadPoolExecutor(max_workers=count) as pool:values=list(pool.map(lambda v:one(v[1],count,v[0]),enumerate(cases)))
            torch.cuda.synchronize();timings[count]=time.perf_counter()-start;outputs[count]=values
            progress('concurrency_case_complete',parallelism=count,physical_models=32,seconds=timings[count])
        errors={};valid=[1]
        for count in [8,32]:
            ee=[max(float((a[k]-b[k]).abs().max()) for k in ['weight','bias']) for (a,_),(b,_) in zip(outputs[1],outputs[count])]
            errors[count]=ee
            if max(ee)<=1e-10:valid.append(count)
        selected=min(valid,key=lambda n:(timings[n],n))
        result=dict(passed=True,cases=32,additional_LR_fits=96,timings_seconds=timings,models_per_second={n:32/t for n,t in timings.items()},
                    replay_errors=errors,selected_parallelism=selected,streams=min(8,selected),
                    acceptance='all models original NR2 gates; concurrent candidate adopted only if replay<=1e-10',
                    mean_GPU_utilization=float(np.mean([x['utilization'] for x in gpu])) if gpu else None,
                    peak_memory_MiB=max([x['memory_MiB'] for x in gpu],default=0))
        write(OUT/'pilot/concurrency.json',result);save(pd.DataFrame(gpu),OUT/'pilot/gpu-utilization.parquet');return result
    finally:stop.set();thread.join(timeout=6)

def train_roles(roles,parallelism=1):
    streams=[torch.cuda.Stream() for _ in range(min(8,parallelism))]
    def job(r,arm,s,index):
        stream=streams[index%len(streams)]
        with worker('LR'),torch.cuda.stream(stream):
            stream.wait_stream(torch.cuda.default_stream());m,log=train_endpoint(r,arm,s);stream.synchronize();return log
    for r in roles:
        guard();p=OUT/'models/outer'/r['id']/'complete.json'
        if p.exists():
            for arm in NEW_ARMS:artifact(p.parent/(arm+'.pt'))
            continue
        bag=slots(r);items=list(bag.items());torch.cuda.synchronize()
        with ThreadPoolExecutor(max_workers=min(parallelism,7)) as pool:
            futures=[pool.submit(job,r,arm,s,i) for i,(arm,s) in enumerate(items)]
            logs=[f.result() for f in futures]
        write(p,dict(passed=True,task_id=r['id'],models=7,t=role_t(r),logs=logs))
        progress('outer_training_role_complete',role_id=r['id'],parallelism=parallelism)
