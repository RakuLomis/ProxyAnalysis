"""GPU polling and bounded phase-level engineering summaries."""
from __future__ import annotations
import subprocess
import threading
import time
import common as c

class Monitor:
    def __init__(self):self.rows=[];self.stop=threading.Event();self.thread=None
    def start(self):
        def work():
            while not self.stop.is_set():
                try:
                    p=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,utilization.memory,memory.used,power.draw','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=3,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    c.require(p.returncode==0,'GPU monitor command return')
                    a,b,d,e=map(float,p.stdout.strip().splitlines()[0].split(','))
                    self.rows.append(dict(unix=time.time(),utilization=a,memory_utilization=b,memory_MiB=d,power_W=e))
                except Exception as exc:self.rows.append(dict(unix=time.time(),error=str(exc)))
                self.stop.wait(2.)
        self.thread=threading.Thread(target=work,daemon=True);self.thread.start()
    def finish(self,windows):
        self.stop.set()
        if self.thread:self.thread.join(timeout=5.)
        valid=[x for x in self.rows if 'utilization' in x]
        fit=[x for x in valid if any(a<=x['unix']<=b for a,b in windows)]
        def stats(rows):
            return dict(samples=len(rows),utilization_mean=sum(x['utilization'] for x in rows)/len(rows) if rows else None,utilization_max=max((x['utilization'] for x in rows),default=None),memory_peak_MiB=max((x['memory_MiB'] for x in rows),default=None),power_mean_W=sum(x['power_W'] for x in rows)/len(rows) if rows else None)
        return dict(all=stats(valid),fit=stats(fit),errors=len(self.rows)-len(valid),sampling_seconds=2.)
