"""Hidden-compatible parent coordinator; child status and GPU samples sealed."""
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,sys,threading,time,os,hashlib

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/proxytracer-ptt-full/bn1/p3/run-01'
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def ref(path):return dict(path=Path(path).relative_to(ROOT).as_posix(),sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())
def put(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    assert path.read_bytes()==raw
    return ref(path)


def main():
    process=OUT/'control/process.json'
    if process.exists():raise RuntimeError('P3 parent was already launched; explicit recovery required')
    put(process,dict(parent_pid=os.getpid(),python=sys.executable,entry=__name__,started=datetime.now(timezone.utc).isoformat()))
    samples=[];halt=threading.Event()
    def monitor():
        while not halt.is_set():
            try:
                output=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw',
                    '--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=4)
                values=[float(x.strip()) for x in output.stdout.strip().split(',')]
                samples.append(dict(timestamp=time.time(),gpu_percent=values[0],memory_MiB=values[1],power_W=values[2]))
            except Exception as error:samples.append(dict(timestamp=time.time(),error=str(error)))
            halt.wait(2)
    watcher=threading.Thread(target=monitor,daemon=True);watcher.start();code=1
    try:
        child=subprocess.Popen([sys.executable,'-u','-m','eval.proxytracer_ptt_bn1_p3.run'],cwd=ROOT)
        put(OUT/'control/child.json',dict(pid=child.pid,parent_pid=os.getpid(),started=datetime.now(timezone.utc).isoformat()))
        code=child.wait()
    finally:
        halt.set();watcher.join(timeout=5)
        sample_ref=put(OUT/'closeout/gpu-samples.json',dict(samples=samples))
        valid=[x for x in samples if 'gpu_percent' in x]
        policy=read(OUT/'control/resource-contract.json')
        elapsed=policy['inherited_activity_seconds']+(datetime.now(timezone.utc)-datetime.fromisoformat(policy['start'])).total_seconds()
        value=dict(status='complete' if code==0 else 'stopped',returncode=code,activity_seconds=elapsed,
            hard_seconds=policy['hard_seconds'],forecast_seconds=policy['forecast_seconds'],samples=sample_ref,
            gpu=dict(mean_percent=sum(x['gpu_percent'] for x in valid)/len(valid) if valid else None,
                     peak_percent=max((x['gpu_percent'] for x in valid),default=None),
                     peak_memory_MiB=max((x['memory_MiB'] for x in valid),default=None)),old_results_preserved=True)
        if code==0:
            artifact=OUT/'complete.json';value['coordinator']=ref(artifact);assert read(artifact)['passed']
        put(OUT/'closeout'/('execution-complete.json' if code==0 else 'execution-stopped.json'),value)
    if code==0:
        report_code=subprocess.call([sys.executable,'-u','-m','eval.report_ptt_bn1_p3_results_20261115'],cwd=ROOT)
        put(OUT/'closeout/report-process.json',dict(returncode=report_code,numerical_training_complete=True,
            report_only=True,training_or_inference_rerun=False))
    return code


if __name__=='__main__':sys.exit(main())
