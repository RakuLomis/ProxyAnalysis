"""Engineering-only MFP1 report; no query or H scoring capabilities."""
from __future__ import annotations
import math
import common as c

def forecast(clock,timings,entries,replay):
    new=[e for e in entries if e.get('new_fit')]
    # End-to-end four-stream window throughput is the measured execution policy.
    total=sum(t['fit_wall_seconds'] for t in timings);count=sum(t['new_fits'] for t in timings)
    rate=count/total if total and count else None
    layers={}
    for entry in new:layers.setdefault(entry['arm'],[]).append(float(entry['optimizer_seconds']))
    layer_stats={k:dict(count=len(v),mean=sum(v)/len(v),maximum=max(v),median=sorted(v)[len(v)//2]) for k,v in layers.items()}
    # Pilot covers four query deployments but only one mask/inner; allowance is
    # explicit because it cannot empirically cover all five-fold slow cases.
    observed=max((float(e['optimizer_seconds']) for e in new),default=0.)
    remaining=max(0,4320-len(new));serial=remaining*observed
    throughput_est=remaining/rate if rate else None
    scope_prepare=max((t['prepare_seconds'] for t in timings),default=0.)
    feature_prepare=max((t['basis_seconds'] for t in timings),default=0.)
    other=1200. # explicit scheduler/evaluation/reporting implementation allowance
    forecast_seconds=(throughput_est+116*(scope_prepare+feature_prepare)+other)*1.2 if throughput_est is not None else None
    hard=math.ceil((clock.activity()+(forecast_seconds or 0.))/.8/1800)*1800 if forecast_seconds is not None else None
    return dict(passed=rate is not None,pilot_new_fits=len(new),remaining_max_new_fits=remaining,
        observed_fit_window_seconds=total,observed_accepted_fits_per_second=rate,
        per_arm_optimizer_seconds=layer_stats,slowest_single_fit_seconds=observed,
        serial_slowest_fit_remaining_seconds=serial,throughput_based_remaining_fit_seconds=throughput_est,
        remaining_scope_prepare_seconds=116*(scope_prepare+feature_prepare),
        explicit_scoring_policy_scheduler_report_allowance_seconds=other,uncertainty_multiplier=1.2,
        conservative_remaining_seconds=forecast_seconds,
        conservative_cumulative_seconds=clock.activity()+forecast_seconds if forecast_seconds is not None else None,
        suggested_cumulative_hard_seconds=hard,suggested_forecast_gate_seconds=.8*hard if hard else None,
        narrow_pilot_coverage_disclosed=True,source_query_reads=0,H_reads=0,full_authorized=False,
        waiting_for_confirmation_not_activity=True,replay=replay)

def build(summary,qualification,timings,forecast,synthetic,environment,gpu):
    text='# MFP1：P0—P2工程、CUDA与预算先导报告\n\n'
    text+='本轮只执行固定局部读出的工程先导，未执行完整120任务、source-query评价或实际H。原CC1、MUR和全部旧结果保持。\n\n'
    text+='## 1. 方法与固定范围\n\n共享167维主路＋最多36维固定门控×T11局部设计，真实X/T参考中心化及有限秩白化。四风险S/P0/PW/GW；原父政策固定；三个门控seed、三个新块正则；tau=0。\n\n'
    text+='目标为加权六类CE＋0.0025||W||²＋eta||V||²，bias不惩罚。原梯度≤1e−5、目标／梯度独立重放误差<1e−10；1024次LBFGS＋最多32次Newton，max_iter4000/max_eval20000。\n\n'
    text+='## 2. 当前完成状态\n\n```json\n'+c.data_bytes(summary).decode()+'```\n\n'
    text+='## 3. 来源、权限与数值资格\n\n```json\n'+c.data_bytes(qualification).decode()+'```\n\n'
    text+='## 4. 实际计时\n\n| source作用域 | 准备秒 | 特征秒 | 拟合窗口秒 | 新拟合 |\n|---|---:|---:|---:|---:|\n'
    for t in timings:text+=f"| {t['scope_id']} | {t['prepare_seconds']:.3f} | {t['basis_seconds']:.3f} | {t['fit_wall_seconds']:.3f} | {t['new_fits']} |\n"
    text+='\n累计包含实现、合成检查、资产准备、训练、封存及收尾。预算起点前的人工检查计入300秒保守额度；该额度不冒充精确计时，也不补写为逐open审计。\n\n'
    text+='## 5. CUDA与数值环境\n\n```json\n'+c.data_bytes(dict(environment=environment,GPU=gpu)).decode()+'```\n\n'
    text+='GPU样本是设备整体利用率，不是本进程的独占利用率；拟合窗口与全程分别统计。较小凸头有线搜索、驻点检查与CPU调度，不能把低占用率解释为未使用CUDA。\n\n'
    text+='## 6. 合成验收\n\n```json\n'+c.data_bytes(synthetic).decode()+'```\n\n'
    text+='## 7. 完整source轮预算建议\n\n```json\n'+c.data_bytes(forecast).decode()+'```\n\n'
    text+='先导仅覆盖f0/G0/i1四角色及其中SS角色的三个seed。外推包含明确余量，不能保证其他折／遮蔽任务耗时一致。完整source累计硬上限需用户确认；本轮没有自动启动完整实验。\n\n'
    text+='## 8. 结果边界\n\n本报告没有新的F1、CE或Brier业务结果，不将训练目标和门控覆盖写成业务增益。下一轮如获授权，先封存全部候选模型，再统一source-query post前向、预测封存、标签评分及正则选择；实际H仍不读取。\n'
    path=c.DOC/'P0-P2-engineering-cuda-timing-report.md';c.atomic(path,text.encode('utf-8'));return path
