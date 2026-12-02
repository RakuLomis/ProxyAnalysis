"""Finite Q3 coordinator, GPU observer and metadata-only completion report."""
from pathlib import Path
import csv
from datetime import datetime,timezone
import hashlib
import json
import os
import subprocess
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/proxytracer-ptt-full/q3/run-01'


def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def ref(path):
    path=Path(path)
    return dict(path=path.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
def checked(r):
    path=ROOT/r['path'];assert ref(path)==r
    return read(path)
def put(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    assert path.read_bytes()==raw
    return ref(path)


def finalize(samples,returncode,stage):
    resource=read(OUT/'control/resource-contract.json')
    elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(resource['new_activity_start'])).total_seconds()
    base=dict(status='stopped' if returncode else 'complete',returncode=returncode,stage=stage,
        activity_seconds=elapsed,hard_seconds=resource['hard_seconds'],old_results_preserved=True)
    sample_ref=put(OUT/'closeout/gpu-samples.json',dict(samples=samples))
    valid=[r for r in samples if 'gpu_percent' in r]
    gpu=dict(samples=len(valid),mean_gpu_percent=sum(r['gpu_percent'] for r in valid)/len(valid) if valid else None,
        peak_gpu_percent=max((r['gpu_percent'] for r in valid),default=None),
        peak_memory_MiB=max((r['memory_MiB'] for r in valid),default=None),source=sample_ref)
    if returncode:
        return put(OUT/'closeout/stopped.json',dict(base,gpu=gpu,scientific_results_claimed_complete=False))
    complete=read(OUT/'complete.json');assert complete['passed']
    head=read(OUT/'scheduler/current.json');journal=checked(head['checkpoint'])
    fits=[]
    for entry in journal['state']['fits'].values():
        receipt=checked(entry['receipt']);fit=checked(receipt['complete'])
        checked(receipt['closeout']);fits.append(fit)
    assert len(fits)==28 and all(f['production_complete'] for f in fits)
    rows=[];modules={}
    for name,mref in complete['modules'].items():
        module=checked(mref);score=checked(module['score']);selections={k:checked(v) for k,v in module['selections'].items()}
        predictions={k:checked(v) for k,v in module['predictions'].items()};assert all(len(v['rows'])==30 for v in predictions.values())
        modules[name]=dict(complete=mref,score=module['score'],selections=module['selections'],report=module['report'])
        for label,key in [('S-L old','SL'),('P-L old','PL'),('S-V new','SV'),('P-V new','PV'),('STAT178-LR','STAT178_LR')]:
            m=score['methods'][key];rows.append(f"| {name} | {label} | {m['macro_F1']:.4%} | {m['accuracy']:.4%} | {m['CE']:.6f} | {m['Brier']:.6f} |")
    physical_a=sum(checked(v['complete_ref'])['stage']['completed_steps'] for v in journal['state']['supplement_A'].values())
    physical_b=sum(f['physical_stage_b_updates'] for f in fits)
    reused=sum(f['arm']=='Full-P' for f in fits)
    report="""# PTT-Q3：访问级分类接口完整局部对照

VLESS已知URL新访问；重复2/3/4训练、重复1测试。DOM5和URL30共享30个物理测试访问。SL/PL为Q1/Q2旧路径，SV/PV为新访问级头。S候选B40/100/200，P候选B20/50/100；同一学习程序内只改读出位置，输入/BN/采样保持。

| 任务 | 方法 | 宏F1 | Accuracy | CE | Brier |
|---|---|---:|---:|---:|---:|
"""+'\n'.join(rows)+f"""

28条新B管线，B更新{physical_b}次，{reused}条P-V管线使用认证A初始化，新增A更新{physical_a}次。新活动约{elapsed/3600:.3f}小时。

测试仅post；没有新测试pre或B训练pre数值读取。配对程序与SUP保留原各自候选，不称相同FLOPs；单外折/单seed，非完整四折或外部验证。冻结诊断未适配头分数不是新训练方法。完整混淆、OOF、翻转与训练诊断见各模块封存。
"""
    path=ROOT/'docs/proxytracer-ptt-full'/('Q3-complete-results-'+datetime.now().strftime('%Y%m%d')+'.md')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8') as f:f.write(report);f.flush();os.fsync(f.fileno())
    return put(OUT/'closeout/complete.json',dict(base,passed=True,coordinator_complete=ref(OUT/'complete.json'),
        report=ref(path),modules=modules,training_pipelines=28,physical_A_updates=physical_a,
        physical_B_updates=physical_b,reused_A_pipelines=reused,independent_test_visits=30,
        logical_test_predictions=120,gpu=gpu,new_training_in_closeout=False))


def main():
    put(OUT/'control/process.json',dict(pid=os.getpid(),entry=__name__,started=datetime.now().isoformat(),
        python=sys.executable,root=str(ROOT),read_test_pre=False))
    halt=threading.Event();samples=[]
    def monitor():
        while not halt.is_set():
            try:
                result=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw',
                    '--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=4)
                values=[float(x.strip()) for x in result.stdout.strip().split(',')]
                samples.append(dict(time=time.time(),gpu_percent=values[0],memory_MiB=values[1],power_W=values[2]))
            except Exception as error:samples.append(dict(time=time.time(),error=str(error)))
            halt.wait(2)
    observer=threading.Thread(target=monitor,daemon=True);observer.start()
    code=1;stage='engineering'
    try:
        for stage,entry in [('diagnostic','eval.proxytracer_ptt_q3.diagnostic'),('engineering','eval.proxytracer_ptt_q3.engineering'),('business','eval.proxytracer_ptt_q3.run')]:
            print('Q3 START',stage,datetime.now().isoformat(),flush=True)
            code=subprocess.call([sys.executable,'-u','-m',entry],cwd=ROOT)
            print('Q3 EXIT',stage,code,datetime.now().isoformat(),flush=True)
            if code:break
    finally:
        halt.set();observer.join(6)
        try:
            record=finalize(samples,code,stage)
            print('Q3 FINAL',record,flush=True)
        except Exception as error:
            put(OUT/'stops'/('launcher-closeout-'+datetime.now().strftime('%Y%m%dT%H%M%S')+'.json'),
                dict(error=repr(error),training_exitcode=code,stage=stage,old_results_preserved=True))
            raise
    raise SystemExit(code)


if __name__=='__main__':main()
