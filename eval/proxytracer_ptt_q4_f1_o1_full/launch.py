"""Bounded pilot parent, immutable launch and independent exit/GPU seal."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,sys,threading,time

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01/o1/full/run-01'


def ref(p):return dict(path=Path(p).relative_to(ROOT).as_posix(),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def put(p,v):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(v,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    with p.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    assert p.read_bytes()==raw
    return ref(p)


def main():
    if (OUT/'control/process.json').exists():raise RuntimeError('O1 parent already registered; explicit recovery required')
    from .runtime import POLICY
    put(OUT/'control/resource-contract.json',POLICY)
    put(OUT/'control/process.json',dict(pid=os.getpid(),python=sys.executable,started=datetime.now(timezone.utc).isoformat(),production_authorized=True))
    samples=[];halt=threading.Event();code=1
    def monitor():
        while not halt.is_set():
            try:
                r=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw',
                    '--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=4)
                v=[float(x.strip()) for x in r.stdout.strip().split(',')]
                samples.append(dict(timestamp=time.time(),gpu_percent=v[0],memory_MiB=v[1],power_W=v[2]))
            except Exception as error:samples.append(dict(timestamp=time.time(),error=str(error)))
            halt.wait(2)
    watcher=threading.Thread(target=monitor,daemon=True);watcher.start()
    try:
        child=subprocess.Popen([sys.executable,'-u','-m','eval.proxytracer_ptt_q4_f1_o1_full.run'],cwd=ROOT)
        put(OUT/'control/child.json',dict(pid=child.pid,parent_pid=os.getpid(),started=datetime.now(timezone.utc).isoformat()))
        code=child.wait()
    finally:
        halt.set();watcher.join(timeout=5)
        samples_ref=put(OUT/'closeout/gpu-samples.json',dict(samples=samples))
        valid=[v for v in samples if 'gpu_percent' in v]
        activity=POLICY['inherited_activity_seconds']+(datetime.now(timezone.utc)-datetime.fromisoformat(POLICY['start'])).total_seconds()
        value=dict(status='complete' if code==0 else 'stopped',returncode=code,activity_seconds=activity,
            hard_seconds=10800,forecast_seconds=8640,samples=samples_ref,
            gpu=dict(mean_percent=sum(v['gpu_percent'] for v in valid)/len(valid) if valid else None,
                peak_percent=max((v['gpu_percent'] for v in valid),default=None),
                peak_memory_MiB=max((v['memory_MiB'] for v in valid),default=None)),old_results_preserved=True)
        if code==0:value['complete']=ref(OUT/'complete.json')
        put(OUT/'closeout'/('execution-complete.json' if code==0 else 'execution-stopped.json'),value)
    return code


if __name__=='__main__':sys.exit(main())
