"""Fixed source-only correctness, concurrency and complete-cost qualification."""
from common import *
import subprocess
from concurrent.futures import ThreadPoolExecutor
import materials
import geometry
import numeric
from reuse import historical,endpoint_fit,role_t

def startup_tests():
    rows=[]
    for mode,expected in [('success',0),('failure',2),('budget',3)]:
        p=subprocess.run([sys.executable,str(Path(__file__).with_name('startup_probe.py')),mode],
                         cwd=ROOT,capture_output=True,text=True,timeout=45)
        require(p.returncode==expected,'Synthetic startup/exit failed: '+mode+' '+p.stderr)
        data=read(OUT/'pilot/startup'/mode/'receipt.json')
        require(data['mode']==mode and data['closed'] and data['reads']==[],'Synthetic exit readback')
        rows.append(dict(mode=mode,exit=p.returncode,readback=data))
    write(OUT/'pilot/startup-complete.json',dict(passed=True,tests=rows,no_real_tensor_read=True))

def synthetic_tests():
    import tests_geometry
    import tests_numeric
    startup_tests()
    a=tests_geometry.run_tests(); b=tests_numeric.run()
    r=contract()['roles'][0]; negative=[]
    for name,purpose in [('H-post','baseline'),('H-label','select'),('source-pre','baseline'),
                         ('C-paired','group'),('C-group-pre','pair')]:
        try: source_package(r,name,'outer',purpose); ok=False
        except RuntimeError: ok=True
        require(ok,'Pre-IO capability rejection failed')
        negative.append(dict(package=name,purpose=purpose,rejected_before_numeric=True))
    write(OUT/'pilot/unit-tests.json',dict(passed=True,geometry=a,numeric=b,capabilities=negative,
             GPU=torch.cuda.get_device_name(0),dtype='float64',real_H_numeric_reads=0))

def monitor(stop,rows):
    while not stop.is_set():
        try:
            p=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw','--format=csv,noheader,nounits'],
                             capture_output=True,text=True,timeout=5)
            if p.returncode==0:
                a=p.stdout.strip().splitlines()[0].split(',')
                rows.append(dict(unix=time.time(),utilization=float(a[0]),memory_MiB=float(a[1]),power_W=float(a[2])))
        except (OSError,ValueError,subprocess.TimeoutExpired): pass
        stop.wait(1.)

def real_pilot():
    allowed=set(contract()['pilot_role_ids'])
    roles=[r for r in contract()['roles'] if r['id'] in allowed]
    require(len(roles)==4 and {r['target'] for r in roles}==set(PROTOCOLS),'Fixed four-deployment pilot')
    fitrows=[]; phase=[]; replay_specs=[]; telemetry=[]; stop=threading.Event()
    thread=threading.Thread(target=monitor,args=(stop,telemetry),daemon=True); thread.start()
    started=time.perf_counter()
    try:
        for r in roles:
            guard(); begin=time.perf_counter()
            s=materials.load(r,'i0'); geos=geometry.build(r,'i0',s); historical(r,'i0',s)
            phase.append(dict(role_id=r['id'],scope='i0',kind='material_geometry_reuse',seconds=time.perf_counter()-begin))
            for arm in GEO_ARMS:
                for lam in [.0025,.25]:
                    begin=time.perf_counter()
                    m,log,p=endpoint_fit(r,'i0',arm,lam,s,geos[arm]); torch.cuda.synchronize()
                    row=dict(role_id=r['id'],scope='i0',arm=arm,lambda2=lam,
                             wall_seconds=time.perf_counter()-begin,**{k:log[k] for k in
                               ['seconds','max_gradient','newton_updates','lbfgs_updates'] if k in log})
                    fitrows.append(row)
                    if arm in {'Pair-Cov-Reg','Pair-M2-Reg'} and lam==.25:
                        replay_specs.append((r,arm,lam,s,geos[arm],m,log))
            begin=time.perf_counter()
            so=materials.load(r,'outer'); go=geometry.build(r,'outer',so); historical(r,'outer',so)
            phase.append(dict(role_id=r['id'],scope='outer',kind='material_geometry_reuse',seconds=time.perf_counter()-begin))
            for arm in ['Iso-Reg','Pair-M2-Reg','Pair-Cov-Reg']:
                begin=time.perf_counter()
                _,log,_=endpoint_fit(r,'outer',arm,.25,so,go[arm]); torch.cuda.synchronize()
                fitrows.append(dict(role_id=r['id'],scope='outer',arm=arm,lambda2=.25,
                    wall_seconds=time.perf_counter()-begin,**{k:log[k] for k in
                      ['seconds','max_gradient','newton_updates','lbfgs_updates'] if k in log}))
            progress('P1_fixed_pilot',roles=len(fitrows)//15,total_roles=4,fits=len(fitrows))
        require(len(fitrows)==60 and len(replay_specs)==8,'Pilot fit scope')
        # Eight serial models above are the baseline. Only eight new solves here.
        def repeat(spec):
            r,arm,lam,s,g,base,base_log=spec
            stream=torch.cuda.Stream()
            with torch.cuda.stream(stream):
                m,log=numeric.fit(s['x'],s['y'],s['mass'],role_t(r),
                      dict(role_id=r['id'],scope='i0',arm=arm,probe='concurrency'),
                      matrix={'matrix':g['matrix'],'factor':g['factor']},lambda2=lam)
                stream.synchronize()
                err=max(float((m[k]-base[k]).abs().max()) for k in ['weight','bias'])
                require(err<1e-10,'Concurrency parameter replay')
                return dict(role_id=r['id'],arm=arm,error=err,seconds=log['seconds'])
        torch.cuda.synchronize(); begin=time.perf_counter()
        with ThreadPoolExecutor(max_workers=8) as pool: repeats=list(pool.map(repeat,replay_specs))
        torch.cuda.synchronize(); parallel=time.perf_counter()-begin
        serial=sum(float(spec[-1]['seconds']) for spec in replay_specs)
        adopted=8 if parallel<serial else 1
        # The main pipeline may choose serial even if microbenchmark improves:
        # independent geometry and scoped fit packaging limit sustained overlap.
        strategy=1
        write(OUT/'pilot/concurrency.json',dict(passed=True,serial_baseline_seconds=serial,
          parallel8_seconds=parallel,replay=repeats,microbenchmark_winner=adopted,
          production_streams=strategy,reason='preserve independently audited sequential NR2; use microbenchmark only as measured engineering evidence'))
    finally:
        stop.set(); thread.join(timeout=6)
        save(pd.DataFrame(telemetry),OUT/'pilot/gpu-telemetry.parquet')
    values=[r['wall_seconds'] for r in fitrows]
    estimate=estimate_budget(fitrows,phase,time.perf_counter()-started)
    report=dict(passed=True,physical_positive_fits=60,physical_replay_fits=8,fits=fitrows,phases=phase,
        total_pilot_seconds=time.perf_counter()-started,concurrency_streams=1,**estimate,
        max_fit_seconds=max(values),GPU_utilization_mean=float(np.mean([x['utilization'] for x in telemetry])) if telemetry else None,
        GPU_utilization_peak=max([x['utilization'] for x in telemetry],default=0),
        GPU_memory_peak_MiB=max([x['memory_MiB'] for x in telemetry],default=0),
        torch_peak_allocated_bytes=torch.cuda.max_memory_allocated(),actual_H_reads=0,target_U_reads=0)
    write(OUT/'pilot/engineering-acceptance.json',report)
    textfile(DOC/'engineering-report.md',engineering_report(report))
    progress('P1_engineering_accepted',remaining_expected_minutes=report['remaining_expected_seconds']/60,
             remaining_conservative_minutes=report['remaining_conservative_seconds']/60,
             budget_hours=read(OUT/'budget-policy.json')['hard_seconds']/3600)
    return report

def estimate_budget(rows,phases,elapsed):
    inner=[x['wall_seconds'] for x in rows if x['scope']=='i0']
    outer=[x['wall_seconds'] for x in rows if x['scope']=='outer']
    # Measured source-only costs; no H score enters budget choice.
    remaining_inner=3600-48
    expected=remaining_inner*float(np.mean(inner))+360*float(np.mean(outer))
    prep=sum(x['seconds'] for x in phases)/8
    expected+=172*prep+300
    conservative=remaining_inner*max(float(np.quantile(inner,.9)),float(np.mean(inner))*1.25)*1.25
    conservative+=360*max(float(np.quantile(outer,.9)),float(np.mean(outer))*1.25)*1.25+180*max(prep*1.5,1)+600
    cfg=read(OUT/'budget-policy.json'); used=activity()
    needed=used+conservative+300
    if needed>cfg['conservative_seconds']:
        new_hard=math.ceil(needed/.8/1800)*1800
        require(new_hard<=cfg['autonomous_max_seconds'],'Source-only estimate exceeds bounded autonomous time extension')
        old=dict(hard_seconds=cfg['hard_seconds'],conservative_seconds=cfg['conservative_seconds'])
        cfg.update(hard_seconds=new_hard,conservative_seconds=.8*new_hard)
        cfg['revisions'].append(dict(unix=time.time(),old=old,reason='fixed P1 measured remaining cost',
                                   user_authorization='time may be reasonably extended without new confirmation'))
        write(OUT/'budget-policy.json',cfg)
    return dict(remaining_expected_seconds=expected,remaining_conservative_seconds=conservative,
                cumulative_conservative_seconds=needed,forecast_within_gate=needed<=cfg['conservative_seconds'],
                physical_main_fits_remaining_upper=remaining_inner+360)

def engineering_report(r):
    cfg=read(OUT/'budget-policy.json')
    return ('# PCGR1工程与预算先导\n\n固定四部署f0/G0：48个内层候选＋12个外层规格工程模型＋8个并发重复；未读取实际H或目标U训练数值。\n\n'
       f"- 数值/矩阵合成检查通过；60个真实工程正则模型和8次重放通过原数值门。\n"
       f"- 先导实际运行：{r['total_pilot_seconds']:.2f}秒。\n"
       f"- 剩余中心预计：{r['remaining_expected_seconds']/60:.1f}分钟；保守预计：{r['remaining_conservative_seconds']/60:.1f}分钟。\n"
       f"- 累计预算：{cfg['hard_seconds']/3600:.1f}小时，保守预计门{cfg['conservative_seconds']/3600:.1f}小时。\n"
       f"- GPU均值利用率：{r['GPU_utilization_mean']}%；峰值显存：{r['GPU_memory_peak_MiB']:.1f}MiB。\n\n"
       "预算来自源内实测，不依据H分数；工程通过后继续完整候选库、选择封存和全H评价。\n")
