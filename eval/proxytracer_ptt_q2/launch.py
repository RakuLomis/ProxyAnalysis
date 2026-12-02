"""Finite Q2 coordinator, GPU observer and metadata-only completion report."""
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
OUT=ROOT/'outputs/proxytracer-ptt-full/q2/run-01'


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
    assert len(fits)==14 and all(f['production_complete'] for f in fits)
    rows=[];modules={}
    for name,mref in complete['modules'].items():
        module=checked(mref);score=checked(module['score']);selection=checked(module['selection'])
        prediction=checked(module['prediction']);assert len(prediction['rows'])==30
        modules[name]=dict(complete=mref,score=module['score'],selection=module['selection'],report=module['report'])
        for label,key in [('Q2 Full-P','Full_P'),('Q1 Full-SUP','Q1_Full_SUP'),('STAT178-LR','STAT178_LR')]:
            m=score[key];rows.append(f"| {name} | {label} | {m['macro_F1']:.4%} | {m['accuracy']:.4%} | {m['CE']:.6f} | {m['Brier']:.6f} |")
    physical_a=sum(f['physical_stage_a_updates'] for f in fits)
    physical_b=sum(f['physical_stage_b_updates'] for f in fits)
    reused=sum(f['stage_a_reused'] for f in fits)
    report='''# PTT-Q2：配对预训练完整局部实验结果

VLESS已知URL新访问；训练重复2/3/4，测试重复1。DOM5与URL30使用相同30个物理测试访问。新Full-P采用A100原配对对比预训练，B阶段post监督，三内折选择20/50/100轮。模型、输入和BN继承Q1。

| 任务 | 管线 | 宏F1 | Accuracy | CE | Brier |
|---|---|---:|---:|---:|---:|
'''+ '\n'.join(rows)+f'''

14条正式管线，物理A更新{physical_a}次，B更新{physical_b}次，{reused}条管线复用兼容Stage A。新活动约{elapsed/3600:.3f}小时。

训练允许pre/post配对；验证／测试只post。配对收益与额外预训练计算混合，本轮不独立识别精确身份贡献，不是跨协议、未知URL或完整40角色评价。Q1旧预测和评分均保留。

每任务的全部OOF候选、训练eval、混淆矩阵、相对Q1及统计LR的错误翻转和置信度在Q2目录各模块evaluation中；详细合同在plan/ProxyTracer-PTT-Q2-paired-short-cycle-plan-20261113.md。
'''
    path=ROOT/'docs/proxytracer-ptt-full'/('Q2-complete-results-'+datetime.now().strftime('%Y%m%d')+'.md')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8') as f:f.write(report);f.flush();os.fsync(f.fileno())
    return put(OUT/'closeout/complete.json',dict(base,passed=True,coordinator_complete=ref(OUT/'complete.json'),
        report=ref(path),modules=modules,training_pipelines=14,physical_A_updates=physical_a,
        physical_B_updates=physical_b,reused_A_pipelines=reused,independent_test_visits=30,
        logical_test_predictions=60,gpu=gpu,new_training_in_closeout=False))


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
        for stage,entry in [('engineering','eval.proxytracer_ptt_q2.engineering'),('business','eval.proxytracer_ptt_q2.run')]:
            print('Q2 START',stage,datetime.now().isoformat(),flush=True)
            code=subprocess.call([sys.executable,'-u','-m',entry],cwd=ROOT)
            print('Q2 EXIT',stage,code,datetime.now().isoformat(),flush=True)
            if code:break
    finally:
        halt.set();observer.join(6)
        try:
            record=finalize(samples,code,stage)
            print('Q2 FINAL',record,flush=True)
        except Exception as error:
            put(OUT/'stops'/('launcher-closeout-'+datetime.now().strftime('%Y%m%dT%H%M%S')+'.json'),
                dict(error=repr(error),training_exitcode=code,stage=stage,old_results_preserved=True))
            raise
    raise SystemExit(code)


if __name__=='__main__':main()
