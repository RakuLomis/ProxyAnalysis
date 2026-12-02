"""Frozen training-only field throughput; no classifier fit or query evaluation."""
from pathlib import Path
import json
import os
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from . import common as c


def main():
    clock=c.Clock();clock.guard()
    torch,runtime=c.numeric_runtime()
    from . import field_codec,graphs
    from .cuda_benchmark import benchmark
    pilot=c.read(c.OUT/'p0/pilot-members.json')
    complete=c.read(c.OUT/'p1/complete.json')
    byid={r['session_id']:r for r in pilot['visits']}
    packages={}
    sources=[]
    for row in complete['results']:
        if row['side']!='post':continue
        clock.guard();member=row['files']['selected']
        c.require(c.file_hash(c.ROOT/member['path'],clock.guard)==member['sha256'],'authenticated selected raw fields')
        packages[row['session_id']]=c.read(c.ROOT/member['path']);sources.append(member)
    codec=field_codec.fit(packages,packages.keys())
    folder=c.OUT/'engineering/real-pilot-codec'
    files=field_codec.write_model_files(codec,folder)
    c.put(folder/'codec.json',dict(**codec,scope='pilot-only legal training post; not production fold preprocessing'))
    csv_path=c.OUT/'engineering/gpu-utilization-real-pilot.csv'
    monitor=None;csv=c.fs(csv_path).open('w',encoding='utf-8')
    try:
        monitor=subprocess.Popen(['nvidia-smi','--query-gpu=timestamp,utilization.gpu,utilization.memory,memory.used,power.draw',
                                  '--format=csv,noheader,nounits','--loop-ms=200'],stdout=csv,stderr=subprocess.DEVNULL,
                                  creationflags=0x08000000 if os.name=='nt' else 0)
        records=[]
        for protocol in ('shadowsocks','vless','trojan','vmess'):
            clock.guard();start=time.perf_counter()
            rows=[r for sid,p in packages.items() if byid[sid]['protocol']==protocol for r in p['records']]
            values,presence,observed=field_codec.transform(rows,codec)
            result=benchmark(*files,graphs.build_graphs(),values,presence,warmup=3,measured=10,guard=clock.guard)
            result['scope']='real authorized pilot TCP fields, random model, shape-only scalar; no optimizer updates'
            result['protocol']=protocol;result['pipeline_seconds']=time.perf_counter()-start
            records.append(result)
    finally:
        if monitor is not None:
            monitor.terminate()
            try:monitor.wait(timeout=3)
            except subprocess.TimeoutExpired:monitor.kill();monitor.wait()
        csv.close()
    utilization=[]
    for line in c.fs(csv_path).read_text(encoding='utf-8').splitlines():
        parts=[p.strip() for p in line.split(',')]
        if len(parts)==5:
            try:utilization.append(dict(gpu=float(parts[1]),memory=float(parts[2]),memory_used_mib=float(parts[3]),power_w=float(parts[4])))
            except ValueError:pass
    summary=dict(samples=len(utilization),monitor_period_ms=200,
                 mean_gpu_utilization=sum(x['gpu'] for x in utilization)/max(1,len(utilization)),
                 max_gpu_utilization=max((x['gpu'] for x in utilization),default=0),
                 sample_scope='whole short benchmark incl packing, GC and gaps; not production training utilization')
    result=dict(passed=all(r['status']=='passed' for r in records),runtime=runtime,protocols=records,
                training_post_visits=len(packages),source=sources,models_fitted=0,optimizer_updates=0,
                test_or_validation_pre_reads=0,scope='real-input forward/backward engineering only',
                utilization=summary,gpu_samples=c.desc(csv_path),activity_seconds=clock.activity())
    c.put(c.OUT/'engineering/real-input-cuda.json',result)
    clock.event('real_input_cuda_backward_no_fit',training_post_visits=len(packages),optimizer_updates=0,
                validation_or_test_reads=0)
    clock.seal_events()
    print(json.dumps(dict(passed=result['passed'],activity_seconds=clock.activity(),utilization=summary)))


if __name__=='__main__': main()
