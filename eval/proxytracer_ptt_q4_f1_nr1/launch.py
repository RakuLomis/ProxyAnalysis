"""Bounded diagnostic parent; persists exit state and whole-GPU samples."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,sys,threading,time

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01/nr1/run-01'


def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def ref(p):return dict(path=Path(p).relative_to(ROOT).as_posix(),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def put(p,v):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(v,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    with p.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    return ref(p)


def main():
    if (OUT/'control/process.json').exists():raise RuntimeError('one registered diagnostic launch; explicit recovery required')
    from .runtime import POLICY
    resources=OUT/'control/resource-contract.json'
    if resources.exists():assert read(resources)==POLICY
    else:put(resources,POLICY)
    put(OUT/'control/process.json',dict(pid=os.getpid(),python=sys.executable,
        started=datetime.now(timezone.utc).isoformat(),production_authorized=False))
    samples=[];halt=threading.Event();code=1
    def monitor():
        while not halt.is_set():
            try:
                r=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw',
                    '--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=4)
                a=[float(v.strip()) for v in r.stdout.strip().split(',')]
                samples.append(dict(timestamp=time.time(),gpu_percent=a[0],memory_MiB=a[1],power_W=a[2]))
            except Exception as error:samples.append(dict(timestamp=time.time(),error=str(error)))
            halt.wait(2)
    thread=threading.Thread(target=monitor,daemon=True);thread.start()
    try:
        child=subprocess.Popen([sys.executable,'-u','-m','eval.proxytracer_ptt_q4_f1_nr1.run'],cwd=ROOT)
        put(OUT/'control/child.json',dict(pid=child.pid,parent_pid=os.getpid(),started=datetime.now(timezone.utc).isoformat()))
        code=child.wait()
    finally:
        halt.set();thread.join(timeout=5)
        samples_ref=put(OUT/'closeout/gpu-samples.json',dict(samples=samples))
        valid=[r for r in samples if 'gpu_percent' in r]
        policy=read(OUT/'control/resource-contract.json')
        activity=policy['inherited_activity_seconds']+(datetime.now(timezone.utc)-datetime.fromisoformat(policy['start'])).total_seconds()
        value=dict(status='diagnostic_complete' if code==0 else 'stopped',returncode=code,
            activity_seconds=activity,hard_seconds=3600,production_started=False,original_stop_preserved=True,
            gpu=dict(mean_percent=sum(r['gpu_percent'] for r in valid)/len(valid) if valid else None,
                peak_percent=max((r['gpu_percent'] for r in valid),default=None),
                peak_memory_MiB=max((r['memory_MiB'] for r in valid),default=None)),samples=samples_ref)
        if code==0:value['complete']=ref(OUT/'complete.json')
        put(OUT/'closeout'/('execution-complete.json' if code==0 else 'execution-stopped.json'),value)
    return code


if __name__=='__main__':sys.exit(main())
