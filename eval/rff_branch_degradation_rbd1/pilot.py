"""RBD1 six-role pilot only; no H reader or complete-experiment runner."""
import os,time
STARTED=float(os.environ.get('RBD1_ACTIVITY_ORIGIN',time.perf_counter()))
from common import *
import runtime,subprocess,concurrent.futures

class Monitor:
    def __init__(self):self.rows=[];self.stop=threading.Event();self.result=None;self.thread=None
    def start(self):
        def loop():
            while not self.stop.is_set():
                try:
                    p=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,power.draw','--format=csv,noheader,nounits'],
                        text=True,capture_output=True,timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    if p.returncode==0:
                        x=p.stdout.strip().splitlines()[0].split(',');self.rows.append(dict(unix=time.time(),phase=common._CLOCK.name,
                            utilization=float(x[0]),memory_MiB=float(x[1]),power_W=float(x[2])))
                except Exception:pass
                self.stop.wait(1.)
        self.thread=threading.Thread(target=loop,daemon=True);self.thread.start()
    def finish(self):
        if self.result is not None:return self.result
        self.stop.set()
        if self.thread:self.thread.join(timeout=6)
        p=OUT/'engineering'/('GPU-sampling-'+str(time.time_ns())+'.parquet')
        save(pd.DataFrame(self.rows),p)
        self.result=dict(path=rel(p),sha256=sha(p),samples=len(self.rows),
            mean_utilization=float(np.mean([r['utilization'] for r in self.rows])) if self.rows else None,
            max_utilization=max([r['utilization'] for r in self.rows],default=None),
            peak_card_memory_MiB=max([r['memory_MiB'] for r in self.rows],default=None),
            process_peak_allocated_MiB=torch.cuda.max_memory_allocated()/1048576 if torch.cuda.is_initialized() else 0.,
            process_peak_reserved_MiB=torch.cuda.max_memory_reserved()/1048576 if torch.cuda.is_initialized() else 0.,whole_card_includes_other_processes=True)
        write(OUT/'engineering/GPU-final.json',self.result);return self.result

import common
def parallel(items,solve,concurrency):
    answer=[]
    for start in range(0,len(items),concurrency):
        guard();batch=items[start:start+concurrency];torch.cuda.synchronize()
        def one(item):
            stream=torch.cuda.Stream(device=device())
            with torch.cuda.stream(stream):value=solve(item)
            stream.synchronize();return value
        if concurrency==1:answer.extend([one(v) for v in batch])
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=len(batch)) as pool:answer.extend(list(pool.map(one,batch)))
    return answer

def chosen_kappa(p,m,seed):return float(p['endpoint_meta'][(m,seed)]['kappa'])
def fit_one(r,p,spec,*,engineering=None):
    import solver,features,assets
    m,rule,seed=spec;data=p['materials'][m];lr=p['endpoints'][(m,0)];phi=features.fourier(data['x'],p['basis'],seed)
    kappa=chosen_kappa(p,m,seed);context=dict(role_id=r['id'],material=m,rule=rule,seed=seed,
        scope='engineering-replay' if engineering else 'pilot-scientific',engineering=engineering)
    path=(OUT/'engineering/replays'/str(engineering)/m/rule/('seed-'+str(seed)+'.pt')) if engineering else (
        OUT/'fits'/r['id']/m/rule/('seed-'+str(seed)+'.pt'))
    fp=hashlib.sha256((data['fingerprint']+sha(ROOT/p['endpoint_entries'][(m,0)]['path'])+str(seed)+str(kappa)+rule+str(p['t'])).encode()).hexdigest()
    admission();state,log=solver.fit_rule(rule,data,lr,phi,p['t'],kappa,context)
    state.update(mu=p['mu'],scale=p['scale'],omega=p['basis']['seedmaps'][str(seed)]['omega'],h=p['basis']['h'],seed=seed,
        kappa_old=kappa,rule=rule,material=m)
    _,_,a=solver.audit_rule(rule,state,data,lr,phi,p['t'],kappa)
    require(a['max_gradient']<=1e-5 and abs(a['objective']-log['objective'])<1e-10,'RBD1 saved original free-risk audit')
    put(path,state,**context,fingerprint=fp,t=p['t'],kappa_old=kappa,optimizer=log,
        training_material_fingerprint=data['fingerprint'],old_LR_path=p['endpoint_entries'][(m,0)]['path'],
        old_LR_sha256=p['endpoint_entries'][(m,0)]['sha256'],basis_path=rel(PSD/'materials'/r['id']/'basis.pt'),
        basis_sha256=sha(PSD/'materials'/r['id']/'basis.pt'),actual_H_reads=0,target_U_training_numeric_reads=0)
    logits=data['x']@state['weight'][:,:167].T+phi@state['weight'][:,167:].T+state['bias']
    return dict(role_id=r['id'],material=m,rule=rule,seed=seed,path=rel(path),sha256=sha(path),metadata_path=rel(path.with_suffix('.json')),
        fingerprint=fp,log=log,training_logits=logits.detach())

def benchmark(r,p):
    specs=[('R-NONE','LOCK',SEEDS[0]),('R-ID','RF167',SEEDS[0]),('RR','LOCK',SEEDS[0]),('S','RF167',SEEDS[0])]
    records=[];baseline={}
    for concurrency in (1,2,4):
        tick=time.perf_counter();answers=parallel(specs,lambda spec:fit_one(r,p,spec,engineering='c'+str(concurrency)),concurrency)
        elapsed=time.perf_counter()-tick;checks=[]
        for ans in answers:
            key=(ans['material'],ans['rule']);z=ans.pop('training_logits')
            if concurrency==1:baseline[key]=z
            else:
                delta=z-baseline[key];delta=delta-delta.mean(1,keepdim=True);err=float(delta.abs().max())
                require(err<1e-10 and torch.equal(z.argmax(1),baseline[key].argmax(1)),'RBD1 serial/parallel exact classifier replay')
                checks.append(dict(material=key[0],rule=key[1],centered_logit_max_error=err))
        records.append(dict(concurrency=concurrency,seconds=elapsed,physical_solves=4,throughput=4/elapsed,checks=checks))
    selected=max(records,key=lambda v:v['throughput'])['concurrency']
    write(OUT/'engineering/concurrency.json',dict(passed=True,records=records,selected_concurrency=selected,
        engineering_physical_solves=12,new_scientific_candidates=0,H_reads=0))
    return selected

def fit_role(r,p,concurrency):
    specs=[(m,rule,s) for m in TRAIN_MATERIALS for rule in RULES for s in SEEDS]
    answers=parallel(specs,lambda spec:fit_one(r,p,spec),concurrency)
    for answer in answers:answer.pop('training_logits')
    files=[]
    for a in answers:files.extend([ROOT/a['path'],ROOT/a['metadata_path']])
    rp=OUT/'fits'/r['id']/'registry.json';write(rp,dict(passed=True,role_id=r['id'],endpoints=answers));files.append(rp)
    seal(OUT/'fits'/r['id']/'complete.json',files,role_id=r['id'],scientific_fits=24,H_reads=0,target_U_training_numeric_reads=0)
    progress('pilot_role_fits_complete',role_id=r['id'],scientific_fits=24)
    return answers

def report(clock,status,gpu,extra):
    cfg=read(OUT/'contract.json') if fs(OUT/'contract.json').exists() else {};fitrows=[]
    for p in (OUT/'fits').rglob('seed-*.json'):
        m=read(p);log=m['optimizer'];fitrows.append(dict(role_id=m['role_id'],material=m['material'],rule=m['rule'],seed=m['seed'],
            seconds=log['seconds'],gradient=log['max_gradient'],objective=log['objective'],initial=log['initial_objective'],
            accepted=log['accepted'],lbfgs=log['lbfgs_updates'],newton=log['newton_updates']))
    timing=[read(p) for p in (OUT/'stages').glob('*.json')];groups={}
    for row in fitrows:groups.setdefault((row['material'],row['rule']),[]).append(row['seconds'])
    cost=[]
    for (m,rule),values in groups.items():cost.append(dict(material=m,rule=rule,fits=len(values),mean_seconds=float(np.mean(values)),
        median_seconds=float(np.median(values)),max_seconds=max(values),remaining_fits=180-len(values)))
    numeric=sum(v['remaining_fits']*v['max_seconds'] for v in cost) if len(cost)==8 else None
    diagtimes=[s['seconds'] for s in timing if s['stage']=='pilot_role_diagnostics']
    diagrem=(60-len(diagtimes))*max(diagtimes) if diagtimes else None
    conservative=clock.activity()+1.25*(numeric+diagrem+1800.) if numeric is not None and diagrem is not None else None
    value=dict(passed=status=='complete',status=status,activity_seconds=clock.activity(),hard_seconds=3600.,
        roles_completed=len(list((OUT/'fits').rglob('complete.json'))),scientific_fits=len(fitrows),full_scientific_fits=1440,
        engineering_solve_replays=12 if fs(OUT/'engineering/concurrency.json').exists() else None,
        synthetic_NR2_fits=2 if fs(OUT/'engineering/solver-tests.json').exists() else None,
        synthetic_Newton_replays=2 if fs(OUT/'engineering/solver-tests.json').exists() else None,
        per_cell_cost=cost,remaining_numeric_seconds=numeric,remaining_diagnostic_seconds=diagrem,
        conservative_full_total_seconds=conservative,forecast_uses_serial_worst=True,overhead_allowance_seconds=1800.,safety=1.25,
        full_budget_authorized=False,actual_H_reads=0,target_U_training_numeric_reads=0,gpu=gpu,**extra)
    save(pd.DataFrame(fitrows),OUT/'engineering/pilot-fit-summary.parquet');write(OUT/'engineering/pilot-summary.json',value)
    def table(rows,keys):
        return '\n'.join(['| '+' | '.join(keys)+' |','| '+' | '.join(['---']*len(keys))+' |']+[
            '| '+' | '.join(str(row.get(k,'NA')).replace('|','/') for k in keys)+' |' for row in rows]) if rows else '无已完成记录。'
    lines=['# RBD1独立工程先导报告','',f'状态：{status}。本轮先导不读取实际H或目标U训练数值。','',
        '## 1. 范围与科学设置','',
        '认证原PSD1的1800个联合RFF及600个同材料LR；固定六角色训练内四格、风险与谱诊断，四材料×三seed×两新规则。'
        'LOCK固定旧W/b仅拟合谱V；RF167共同拟合但固定将谱L2乘167。原生成器、材料、坐标、κ、t、频率和原数值门保持。','',
        '## 2. 完成规模与状态','',table([dict(item=k,value=v) for k,v in value.items() if not isinstance(v,(dict,list))],['item','value']),'',
        '## 3. 逐模型工程结果','',table(fitrows,['role_id','material','rule','seed','seconds','gradient','initial','objective','lbfgs','newton']),'',
        '## 4. 分类型计时与完整预算估计','',table(cost,['material','rule','fits','mean_seconds','median_seconds','max_seconds','remaining_fits']),'',
        '保守估计按各类型先导最慢单模型×剩余次数，加入最慢角色诊断及1800秒认证／H／统计／报告余量，'
        '乘1.25后再加已发生累计活动，不将并发收益作为保证。首次初始化与I/O未被删除。'
        '这不是完整预算授权；完整轮仍需用户确认。','',
        '## 5. 阶段与CUDA','',table(timing,['stage','status','seconds']),'',
        table([dict(item=k,value=v) for k,v in gpu.items()],['item','value']),'',
        '整卡采样包含其他进程，Torch峰值为本进程。先导没有H分数，不产生业务方法胜负结论。'
        '详查nested审查表、诊断分区、synthetic验收、来源哈希与stops；E2失败不能改称统计过拟合或历史结果作废。','']
    out=DOC/'P0-P1-engineering-budget-report.md';textfile(out,'\n'.join(lines))
    rp=OUT/'reports'/('pilot-'+str(time.time_ns())+'.json')
    write(rp,dict(passed=True,engineering_passed=status=='complete',report=rel(out),report_sha256=sha(out),
        status=status,summary=rel(OUT/'engineering/pilot-summary.json'),summary_sha256=sha(OUT/'engineering/pilot-summary.json'),
        gpu_path=gpu['path'],gpu_sha256=gpu['sha256'],actual_H_reads=0,full_experiment_started=False))
    return rp

def execute(clock):
    import contract as contracts,assets,features,solver,tests_solver,diagnostics,tests_diagnostics,tests_assets
    monitor=Monitor();status='stopped';extra={};receipt=None
    try:
        configure();monitor.start()
        with clock.phase('P0_asset_registration'):
            cfg=contracts.register();assets.index();curve=assets.source_curves()
            for key in ['scores','audits','NA']:
                if key in curve:save(pd.DataFrame(curve[key]),OUT/'diagnostics'/('source-'+key+'.parquet'))
        with clock.phase('P1_synthetic'):
            write(OUT/'engineering/asset-tests.json',tests_assets.run())
            write(OUT/'engineering/solver-tests.json',tests_solver.run())
            write(OUT/'engineering/diagnostic-tests.json',tests_diagnostics.run())
        selected=None
        for rid in cfg['pilot_role_ids']:
            r=next(v for v in cfg['roles'] if v['id']==rid)
            with clock.phase('pilot_role_diagnostics',role_id=rid):
                with measure('role_asset_and_diagnostics_total',role_id=rid):
                    p=assets.load_role(r);diagnostics.run_role(r,p)
            if selected is None:
                with clock.phase('P1_concurrency'):selected=benchmark(r,p)
            with clock.phase('pilot_role_fits',role_id=rid):fit_role(r,p,selected)
            del p;torch.cuda.empty_cache()
        status='complete'
    except BaseException as exc:
        extra=dict(error=str(exc),error_type=type(exc).__name__)
        write(OUT/'stops'/('pilot-'+str(time.time_ns())+'.json'),dict(**extra,activity_seconds=clock.activity(),actual_H_reads=0,old_results_preserved=True))
        progress('pilot_stopped',**extra)
        raise
    finally:
        try:
            gpu=monitor.finish()
            receipt=report(clock,status,gpu,extra)
        finally:
            budget=clock.finish(status)
            if receipt:
                record=dict(passed=status=='complete',status=status,report_receipt=rel(receipt),report_receipt_sha256=sha(receipt),
                    activity_seconds=read(budget)['activity_seconds'],budget_snapshot=rel(budget),budget_snapshot_sha256=sha(budget),
                    source_manifest=rel(clock.manifest),source_sha256=clock.source_sha,actual_H_reads=0,target_U_training_numeric_reads=0,
                    full_experiment_started=False,full_budget_authorized=False)
                write(OUT/('pilot-completion.json' if status=='complete' else 'pilot-stopped-closeout.json'),record)
                if status=='complete':write(OUT/'progress.json',dict(stage='pilot_complete_waiting_full_budget',**record))

def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--source-manifest',required=True);a=parser.parse_args()
    clock=runtime.Clock(STARTED,ROOT/a.source_manifest);clock.start()
    try:execute(clock)
    except BaseException as exc:
        if clock.status=='running':
            write(OUT/'stops'/('startup-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,activity_seconds=clock.activity()))
            clock.finish('stopped')
        raise
if __name__=='__main__':main()
