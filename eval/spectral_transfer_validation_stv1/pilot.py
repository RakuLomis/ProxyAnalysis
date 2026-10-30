"""STV1 P0/P1/P2 pilot. No query/H inference or label reader exists here."""
import os,time
STARTED=float(os.environ.get('STV1_ACTIVITY_ORIGIN',time.perf_counter()))
from common import *
import common,runtime
import traceback

def table(rows):
    if not rows:return '无记录。'
    cols=list(rows[0]);fmt=lambda v: str(v).replace('|','/')
    return '\n'.join(['| '+' | '.join(cols)+' |','| '+' | '.join(['---']*len(cols))+' |']+['| '+' | '.join(fmt(r.get(c,'')) for c in cols)+' |' for r in rows])

def execute(clock):
    import contract as registry,ledger,tests_ledger,source_assets,materials,readouts,tests_materials,tests_readouts,tests_runtime,tests_contract
    monitor=runtime.Monitor();status='stopped';summary=None;report=None
    try:
        with clock.phase('P0_contract_inventory'):
            write(OUT/'engineering/contract-synthetic.json',tests_contract.run())
            cfg=registry.register()
        with clock.phase('P1_existing_spectral_ledger'):
            write(OUT/'engineering/ledger-synthetic.json',tests_ledger.run_synthetic())
            ledger_receipt=ledger.run(cfg)
        configure();monitor.start()
        with clock.phase('P2_engineering_synthetic'):
            write(OUT/'engineering/runtime-synthetic.json',tests_runtime.run())
            write(OUT/'engineering/material-synthetic.json',tests_materials.run())
            engineering=tests_readouts.run(concurrency=True);write(OUT/'engineering/readout-synthetic.json',engineering)
            modes=engineering['throughput'];qualified=[r for r in modes if r['workers'] in (2,4,8)]
            concurrency=int(min(qualified,key=lambda r:r['seconds'])['workers'])
            write(OUT/'engineering/concurrency-choice.json',dict(passed=True,selected=concurrency,candidates=modes,
                policy='fastest among predeclared qualified synthetic 2/4/8 modes; no query'))
        tasks={s['id']:s for s in cfg['source_tasks']};results=[]
        for index,taskid in enumerate(cfg['pilot_source_ids'],1):
            task=tasks[taskid]
            with clock.phase('P2_fixed_source_task',source_task_id=taskid,index=index,total=12):
                times={};t=time.perf_counter();prepared=source_assets.prepare(task);times['source_asset_seconds']=time.perf_counter()-t
                t=time.perf_counter();bundle=materials.build(task,prepared);times['generation_material_seconds']=time.perf_counter()-t
                t=time.perf_counter();receipt=readouts.run_task(task,prepared,bundle['datasets'],
                    old_reuse=cfg['source_entries'][taskid]['reuse_candidates'],concurrency=concurrency);times['readout_seconds']=time.perf_counter()-t
                row=dict(source_task_id=taskid,role_target=task['role_target'],query_deployment=task['query_deployment'],
                    endpoints=receipt['endpoints'],new_fits=receipt['new_fits'],reused_old=receipt['reused_old'],
                    **times,total_seconds=sum(times.values()))
                results.append(row);write(OUT/'pilot/task-timing.json',dict(passed=False,completed=len(results),rows=results))
                progress('P2_source_task_complete',index=index,total=12,new_fits=row['new_fits'],reused_old=row['reused_old'])
                del bundle,prepared
        with clock.phase('P2_acceptance_budget_report'):
            require(len(results)==12 and sum(x['endpoints'] for x in results)==336,'STV1 fixed 336-endpoint pilot')
            gpu=monitor.finish()
            observed=max(x['total_seconds'] for x in results)
            remaining=108*observed
            overhead=1200.
            conservative=clock.activity()+1.25*(remaining+overhead)
            old_pilot=sum(x['reused_old'] for x in results);new_pilot=sum(x['new_fits'] for x in results)
            timings=[]
            for p in sorted((OUT/'stages').glob('*.json')):
                q=read(p);timings.append(dict(stage=q['stage'],status=q['status'],seconds=q['seconds'],source_task_id=q.get('source_task_id','')))
            summary=dict(passed=True,engineering_passed=True,P0_complete=True,P1_complete=True,P2_complete=True,
                scientific_pilot_endpoints=336,new_scientific_fits=new_pilot,reused_old_source_J=old_pilot,
                synthetic_NR2_fits=engineering['synthetic_NR2_fits'],synthetic_Newton_exercises=engineering['synthetic_Newton_exercises'],
                selected_concurrency=concurrency,expected_full_endpoints=3360,remaining_source_tasks=108,
                activity_seconds_before_report=clock.activity(),conservative_full_total_seconds=conservative,
                conservative_remaining_source_scope_seconds=remaining,query_statistics_report_reserve_seconds=overhead,
                proposed_full_hard_seconds=28800.,proposed_full_gate_seconds=23040.,within_proposed_gate=conservative<=23040.,
                minimum_hard_hours_at_80pct_gate=math.ceil(conservative/(.8*3600)*2)/2,
                query_contents=18,expected_unique_query_visits=288,source_query_payload_reads=0,
                actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,full_experiment_started=False,
                old_results_unchanged=True,historical_audit_gaps_retained=True,
                task_timing=results,stages=timings,gpu=gpu,ledger_receipt=rel(OUT/'ledger/complete.json'))
            write(OUT/'pilot/task-timing.json',dict(passed=True,completed=12,rows=results))
            write(OUT/'pilot/summary.json',summary)
            scalar=[dict(item=k,value=v) for k,v in summary.items() if not isinstance(v,(dict,list,tuple))]
            report=DOC/'P0-P2-engineering-and-budget-report.md'
            lines=['# STV1 P0—P2工程与预算先导报告','',
                '状态：P0资产与权限、P1既有谱账本和固定12源内任务工程先导完成。完整轮待预算确认；没有读取真实source-query、实际H或目标U训练数值。','',
                '## 1. 本轮设计','',
                '四材料SRC-RP0/SRC-RG0/RR/S；固定t=4、κ=1、原167维与64维冻结RFF、三个原seed。'
                '两种生成材料仅用合法源U48父、冻结P/G核各M8，类中心对齐同scope RR；未重训核或新增LOCAL4。'
                '读出L167、J231、F231分别1/3/3个端点，每任务28个。未通过query挑参数或检查业务胜负。','',
                table(scalar),'','## 2. 阶段A已有谱账本','',
                '[既有谱空间账本](existing-spectral-ledger-report.md)整理原60角色10800条谱偏移及原J分数投影。'
                '其U参考仍是适配训练源post，全部OOF=False，不能替代真实query迁移验证。','',
                '## 3. 复用、权限和来源','',
                'P0认证120源内任务及期望18query内容、288访问，但未为制作inventory提前读取query数值或标签。'
                '完整RR/S复用数量以元数据+风险指纹+原数值重放确定；旧parent_t保留，新风险另存t4。'
                'CC1历史source producer与pre-flow sidecar外层摘要缺口在contract中逐项记录，没有伪造完整外层认证。','',
                table(results),'','## 4. 工程验收','',
                '合成验收覆盖编码解码、P/G权限、固定M8采样、GPU/CPU聚合、质量／中心／C行、LR嵌入、FD/HVP、原坐标正则、NR2/Newton、并发重放，以及安全停止恢复和Windows路径。'
                '驻点≤1e-5、目标与梯度重放<1e-10；原模型与损失不因工程吞吐而改变。','',
                table(modes),'','## 5. 实际计时与CUDA','',table(timings),'',
                table([dict(item=k,value=v) for k,v in gpu.items()]),'',
                'GPU采样限P2 CUDA阶段；整卡包括其他进程，allocated/reserved属于本进程。哈希、I/O和P1 CPU汇总均计入活动，但不冒称CUDA训练。','',
                '## 6. 完整轮建议','',
                f'保守完整累计预计{conservative/3600:.3f}小时。按先导最慢作用域×剩余108，再加1200秒query／统计／报告预留，对剩余乘1.25。'
                '该预留是工程外推，尚未实际执行query或统计。建议完整轮累计8小时、预计门6.4小时；若超门，应根据本报告另行确认预算，不能自动改科学配置。'
                '已有先导336端点应先核验后复用，完整3360不是额外再拟合3360。完整预算尚未获确认，本进程在此停止。','',
                '## 7. 已完成与尚未验证','',
                '本轮新增的是合法训练M8与训练内工程端点；没有新的真实query F1、CE或Brier。'
                '谱账本的大小、训练风险下降和工程验收不等于迁移有效。四项正式源内比较需在全模型、全预测屏障后统一进行。'
                '本轮没有实际H阶段，也不将SRC-RP0/RG0叫作outer R-ID的复现。原结果和全部停止记录保留。','']
            textfile(report,'\n'.join(lines))
            files=[report,OUT/'pilot/summary.json',OUT/'pilot/task-timing.json',OUT/'P0-complete.json',OUT/'ledger/complete.json',
                OUT/'engineering/runtime-synthetic.json',OUT/'engineering/material-synthetic.json',OUT/'engineering/readout-synthetic.json',
                OUT/'engineering/concurrency-choice.json',OUT/'engineering/GPU-final.json',ROOT/gpu['path']]
            files += [OUT/'models'/tid/'complete.json' for tid in cfg['pilot_source_ids']]
            marker=OUT/'reports/pilot-complete.json';seal(marker,files,report=rel(report),report_sha256=sha(report),
                passed_engineering=True,scientific_endpoints=336,full_authorized=False,source_query_payload_reads=0,
                actual_H_reads=0,target_U_training_numeric_reads=0,source_query_pre_reads=0)
        status='complete'
    except BaseException as exc:
        p=OUT/'stops'/('pilot-process-'+str(time.time_ns())+'.json')
        write(p,dict(error=str(exc),type=type(exc).__name__,traceback=traceback.format_exc(),activity_seconds=clock.activity(),old_results_preserved=True,
            actual_H_reads=0,target_U_training_numeric_reads=0,source_query_pre_reads=0))
        progress('pilot_stopped',error=str(exc),stop=rel(p));raise
    finally:
        try:
            if hasattr(monitor,'thread'):monitor.finish()
        finally:
            budget=clock.finish(status)
            if status=='complete':
                marker=OUT/'reports/pilot-complete.json'
                record=dict(passed=True,status='complete_waiting_full_budget',activity_seconds=read(budget)['activity_seconds'],
                    budget_snapshot=rel(budget),budget_snapshot_sha256=sha(budget),report=rel(report),report_receipt=rel(marker),report_receipt_sha256=sha(marker),
                    conservative_full_total_seconds=summary['conservative_full_total_seconds'],full_experiment_started=False,
                    source_query_payload_reads=0,actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0)
                write(OUT/'pilot-completion.json',record);write(OUT/'progress.json',dict(stage='pilot_complete_waiting_full_budget',**record))
                print(json.dumps(record,ensure_ascii=False,indent=2))

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--source-manifest',required=True);args=p.parse_args()
    clock=runtime.Clock(STARTED,ROOT/args.source_manifest);clock.start()
    try:execute(clock)
    except BaseException as exc:
        if clock.status=='running':
            write(OUT/'stops'/('startup-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__))
            clock.finish('stopped')
        raise
if __name__=='__main__':main()
