"""Persistent parent coordinator with independently sealed exit and GPU samples."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib, json, os, subprocess, sys, threading, time

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01/nr2/full/run-01'


def read(path): return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def ref(path): return dict(path=Path(path).relative_to(ROOT).as_posix(), sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())
def put(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()
    with path.open('xb') as stream: stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    assert path.read_bytes() == raw
    return ref(path)


def main():
    if (OUT/'control/process.json').exists(): raise RuntimeError('registered launch exists; explicit recovery required')
    from .runtime import POLICY
    put(OUT/'control/resource-contract.json', POLICY)
    put(OUT/'control/process.json', dict(pid=os.getpid(), started=datetime.now(timezone.utc).isoformat(), python=sys.executable))
    samples = []; halt = threading.Event()
    def monitor():
        while not halt.is_set():
            try:
                row = subprocess.run(['nvidia-smi', '--query-gpu=utilization.gpu,memory.used,power.draw',
                    '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=4)
                values = [float(v.strip()) for v in row.stdout.strip().split(',')]
                samples.append(dict(timestamp=time.time(), gpu_percent=values[0], memory_MiB=values[1], power_W=values[2]))
            except Exception as error: samples.append(dict(timestamp=time.time(), error=str(error)))
            halt.wait(2)
    watcher = threading.Thread(target=monitor, daemon=True); watcher.start(); code = 1
    try:
        child = subprocess.Popen([sys.executable, '-u', '-m', 'eval.proxytracer_ptt_q4_f1_nr2_full.run'], cwd=ROOT)
        put(OUT/'control/child.json', dict(pid=child.pid, parent_pid=os.getpid(), started=datetime.now(timezone.utc).isoformat()))
        code = child.wait()
    finally:
        halt.set(); watcher.join(timeout=5)
        sample_ref = put(OUT/'closeout/gpu-samples.json', dict(samples=samples))
        valid = [v for v in samples if 'gpu_percent' in v]
        activity = POLICY['inherited_activity_seconds']+(datetime.now(timezone.utc)-datetime.fromisoformat(POLICY['start'])).total_seconds()
        value = dict(status='complete' if code == 0 else 'stopped', returncode=code, activity_seconds=activity,
            hard_seconds=18000, forecast_seconds=14400, samples=sample_ref, old_stops_preserved=True,
            gpu=dict(mean_percent=sum(v['gpu_percent'] for v in valid)/len(valid) if valid else None,
                peak_percent=max((v['gpu_percent'] for v in valid), default=None),
                peak_memory_MiB=max((v['memory_MiB'] for v in valid), default=None)))
        if code == 0: value['complete'] = ref(OUT/'complete.json')
        put(OUT/'closeout'/('execution-complete.json' if code == 0 else 'execution-stopped.json'), value)
    return code


if __name__ == '__main__': sys.exit(main())
