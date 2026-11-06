"""Report/budget-only closeout; preserve frozen pilot and numerical results."""
from __future__ import annotations
import datetime as dt
import json
from pathlib import Path
import statistics
import time
import common as c

def execute():
    clock=c.Clock();c.initialize(clock);clock.closing=True
    try:
        with clock.phase('final-engineering-budget-and-report-closeout'):
            for path in (c.OUT/'P0-P2-complete.json',c.OUT/'verified-closeout-complete.json'):
                rec=c.read(path);c.require(rec['passed'],'accepted engineering/independent seal')
                for name,h in rec['files'].items():c.checked(c.ROOT/name,h,'verified engineering closeout member')
            timings=c.read(c.OUT/'timing.json')['scopes'];c.require(len(timings)==24,'complete fixed pilot timing')
            entries=c.read(c.OUT/'P2-endpoint-registry.json')['endpoints']
            fit=[float(e['optimizer_seconds']) for e in entries if e['new_fit']]
            overhead=[max(0.,r['total_seconds']-r['prepare_seconds']-r['fit_wall_seconds']-r['readonly_seconds']) for r in timings]
            slow_components=dict(prepare=max(r['prepare_seconds'] for r in timings),fit_wall=max(max(r['fit_wall_seconds'] for r in timings),8*max(fit)/4),readonly=max(r['readonly_seconds'] for r in timings),scoring_policy_output_and_other=max(overhead))
            typical=96*statistics.median(r['total_seconds'] for r in timings)+600
            conservative=1.2*(96*sum(slow_components.values())+1200)
            activity=clock.activity()
            revised=dict(passed=True,kind='forecast-v2-explicit-full-scope-cost',old_forecast_preserved=True,correction='original forecast formula omitted explicit scoring/policy/output and readonly components; revised estimate includes them, no model/risk changes',remaining_source_scopes=96,remaining_max_new_LR=768,pilot_accepted_new_LR=192,activity_seconds=activity,typical_remaining_seconds=typical,conservative_remaining_seconds=conservative,typical_cumulative_seconds=activity+typical,conservative_cumulative_seconds=activity+conservative,slow_scope_components_seconds=slow_components,median_scope_total_seconds=statistics.median(r['total_seconds'] for r in timings),observed_training_and_replay_seconds=sum(r['total_seconds'] for r in timings),nonfit_conservative_allowance_seconds=1200,allowance_includes_full_source_scheduler_scoring_report_implementation=True,allowance_is_estimate_not_measured_runtime=True,uncertainty_multiplier=1.2,recommended_cumulative_hard_seconds=7200,recommended_forecast_gate_seconds=5760,passes_recommended_gate=activity+conservative<5760,original_suggested_hard_seconds=28800,original_suggested_gate_seconds=23040,full_authorized=False,requires_user_confirmation=True,waiting_for_user_is_not_activity=True,no_query_evaluation_performed=True)
            c.immutable(c.OUT/'P2-forecast-v2.json',revised)
            independent=c.read(c.OUT/'independent-closeout.json');gpu=c.read(c.OUT/'runtime'/'gpu.json')['summary']
            source=c.DOC/'P0-P2-engineering-cuda-timing-report-verified.md'
            text=c.fs(source).read_text(encoding='utf-8').replace('## 8. 完整source预算建议','## 8. 原始预算估计（保留，当前建议见第12节）',1)
            text+='\n## 12. 完整作用域成本与修订后的预算建议\n\n原始预算公式未显式计入评分／政策构造／落盘及只读重放分项，不能将其描述成全部作用域成本。本次仅修订预算报告，原估计、训练、参数、数值门及所有封存结果均保持不变。当前使用逐作用域总耗时和分项保守上界；未把旧端点复用当作新训练吞吐。\n\n```json\n'+json.dumps(c.clean(revised),ensure_ascii=False,sort_keys=True,indent=2)+'\n```\n'
            text+='\n按实测建议完整source累计硬上限2小时、预计门1.6小时，包含本轮已发生全部工程活动；原8小时建议可保留为待选上限，但实际估计不需要该额度。后续实现及预测／评分／报告预留属于工程估计，实际超门仍停止，不更改模型或数值资格。\n'
            text+='\n## 13. 工程结果摘要与日志覆盖\n\n24个source任务全部完成，192个新LR、72个精确历史别名；264个候选定义均完成只读恢复与原风险核验，没有重新训练恢复端点。原坐标最大梯度'+str(independent['max_errors']['original_gradient'])+'，目标重放最大误差'+str(independent['max_errors']['objective_replay'])+'，梯度重放最大误差'+str(independent['max_errors']['gradient_replay'])+'。\n\nGPU求解窗口均值'+str(gpu['fit']['utilization_mean'])+'%，全进程显存峰值'+str(gpu['all']['memory_peak_MiB'])+'MiB；PyTorch分配峰值'+str(gpu['torch_peak_allocated_MiB'])+'MiB。已实际使用CUDA float64，显存占用和利用率不作为业务成功门。\n'
            text+='\n显式数值访问事件覆盖训练材料和来源参数；自有端点只读恢复另由逐端点SHA、原风险审计及readonly标志核验，不把这些元数据证明改写成逐open系统调用跟踪。实现期人工JSON检查的日志缺口按第9节保留。\n'
            text+='\n当前仅工程先导完成，META/query预测和分类评分均未执行。源内完整轮和实际H均未启动；下一步确认仅涉及完整source预算，不包含H授权。\n'
            target=c.DOC/'P0-P2-final-engineering-report.md';c.atomic(target,text.encode('utf-8'))
            end=dict(passed=True,status='pilot_complete_full_confirmation_required',activity_seconds=clock.activity(),hard_seconds=3600,activity_end_unix=time.time(),activity_end_local=dt.datetime.now().astimezone().isoformat(),wait_time_after_this_record_counts_as_activity=False,inherits_all_engineering_and_manual_metadata_activity=True,full_authorized=False,source_query_reads=0,H_reads=0)
            c.immutable(c.OUT/'budget'/'pilot-final-closeout.json',end)
        clock.checkpoint('pilot-final-closeout')
        c.event(operation='engineering_final_report_and_budget_sealed',new_fits=0,query_reads=0,H_reads=0)
        files=[c.OUT/'P0-P2-complete.json',c.OUT/'verified-closeout-complete.json',c.OUT/'P2-forecast-v2.json',c.OUT/'budget'/'pilot-final-closeout.json',target,Path(__file__),c.OUT/'logs'/(clock.session+'.jsonl')]
        c.seal(c.OUT/'P0-P2-final-verified-complete.json',files,status='pilot_complete_full_confirmation_required',full_authorized=False,source_only=True,activity_seconds=clock.activity())
        print(c.data_bytes(dict(report=c.rel(target),budget=revised,final_budget=end)).decode(),flush=True);return 0
    except BaseException as exc:
        import traceback
        value=dict(error_type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),activity_seconds=clock.activity(),old_seals_preserved=True)
        c.write(c.OUT/'stops'/('final-closeout-'+clock.session+'.json'),value);print(c.data_bytes(value).decode(),flush=True);return 1

if __name__=='__main__':raise SystemExit(execute())
