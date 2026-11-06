"""Device-level GPU samples, separated into actual numerical fit windows."""
from __future__ import annotations
import subprocess
import threading
import time

class Monitor:
    def __init__(self):self.rows=[];self.stop=threading.Event();self.thread=None
    def start(self):
        def work():
            while not self.stop.is_set():
                try:
                    p=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,utilization.memory,memory.used,power.draw','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=3,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    if p.returncode:raise RuntimeError(p.stderr)
                    a,b,m,w=map(float,p.stdout.strip().splitlines()[0].split(','))
                    self.rows.append(dict(unix=time.time(),utilization=a,memory_utilization=b,memory_MiB=m,power_W=w))
                except Exception as exc:self.rows.append(dict(unix=time.time(),error=str(exc)))
                self.stop.wait(1.)
        self.thread=threading.Thread(target=work,daemon=True);self.thread.start()
    def finish(self,windows):
        self.stop.set()
        if self.thread:self.thread.join(timeout=5.)
        rows=[r for r in self.rows if 'utilization' in r]
        fit=[r for r in rows if any(a<=r['unix']<=b for a,b in windows)]
        def stats(rr):
            return dict(samples=len(rr),utilization_mean=sum(r['utilization'] for r in rr)/len(rr) if rr else None,
                utilization_max=max((r['utilization'] for r in rr),default=None),memory_peak_MiB=max((r['memory_MiB'] for r in rr),default=None),
                power_mean_W=sum(r['power_W'] for r in rr)/len(rr) if rr else None)
        return dict(all=stats(rows),fit=stats(fit),sample_interval_seconds=1.,device_level_not_process_exclusive=True,errors=len(self.rows)-len(rows))
