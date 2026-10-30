"""Read-only GPU telemetry; no visible process windows or numerical feedback."""
from common import *
import subprocess

class Monitor:
    def __init__(self,path):
        self.path=Path(path); self.rows=[]; self.stop=threading.Event(); self.thread=None
    def _loop(self):
        while not self.stop.is_set():
            try:
                kw=dict(capture_output=True,text=True,timeout=4)
                if os.name=='nt': kw['creationflags']=subprocess.CREATE_NO_WINDOW
                p=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw',
                                  '--format=csv,noheader,nounits'],**kw)
                if p.returncode==0:
                    v=p.stdout.strip().splitlines()[0].split(',')
                    self.rows.append(dict(unix=time.time(),utilization=float(v[0]),memory_MiB=float(v[1]),power_W=float(v[2])))
            except (OSError,ValueError,subprocess.TimeoutExpired): pass
            self.stop.wait(1.)
    def __enter__(self):
        torch.cuda.reset_peak_memory_stats()
        self.thread=threading.Thread(target=self._loop,daemon=True); self.thread.start(); return self
    def __exit__(self,*args):
        self.stop.set(); self.thread.join(timeout=5)
        save(pd.DataFrame(self.rows),self.path)
        write(self.path.with_suffix('.json'),dict(samples=len(self.rows),
              mean_utilization=float(np.mean([v['utilization'] for v in self.rows])) if self.rows else None,
              peak_device_memory_MiB=max((v['memory_MiB'] for v in self.rows),default=0),
              peak_torch_allocated_bytes=torch.cuda.max_memory_allocated(),
              measurement='whole-device utilization, not exclusive attribution to CMA1'))
