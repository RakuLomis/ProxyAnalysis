"""Report GCA1 training-only pilot from its sealed metadata and results."""
from __future__ import annotations
import math
import common as c

def _number(x):return 'NA' if x is None else f'{float(x):.3f}'

def pilot(summary,stage):
    phases=summary['phases'];load=summary['load_role_seconds'];numeric=summary['numeric_batch_seconds']
    write=summary['write_seconds'];verify=summary['independent_readback_seconds']
    # These are conservative engineering projections, not measured full paths.
    remain_load=1.5*max(load)*108
    remain_numeric=1.5*max(numeric)*math.ceil(108/4)
    remain_io=1.5*(max(write)+max(verify))*108
    allowances=dict(full_controller_and_resume_development=600.,sealed_query_decode_and_identity=120.,
        alignment_content_sensitivity_and_tables=300.,figures_report_independent_closeout=300.,closeout_reserve=300.)
    remaining=remain_load+remain_numeric+remain_io+sum(allowances.values())
    activity=c._clock.activity()
    forecast=dict(passed=True,method='max-observed-per-stage-times1.5 plus explicit unmeasured allowances',
        accepted_pilot_roles=12,remaining_roles=108,remaining_forward_passes=540,
        current_activity_seconds=activity,remaining_load_seconds=remain_load,
        remaining_numeric_seconds=remain_numeric,remaining_write_verify_seconds=remain_io,
        unmeasured_allowances_seconds=allowances,conservative_remaining_seconds=remaining,
        conservative_cumulative_seconds=activity+remaining,proposed_hard_seconds=7200.,
        proposed_forecast_gate_seconds=5760.,budget_requires_confirmation=True,
        estimate_not_guarantee=True,full_round_started=False)
    c.immutable(c.OUT/'full-budget-recommendation.json',forecast)
    access=summary['access'];gpu=summary['GPU'];fit=gpu.get('fit',{})
    lines=['# GCA1：冻结生成竞争诊断——P0/P1工程先导报告','',
      '日期：2026-11-04。固定12角色先导已完成。完整120角色及真实query对齐尚未启动，等待完整轮预算确认。','',
      '## 1. 研究问题与当前结论','',
      '本轮检验NLS1低温政策在生成槽中加强的具体类别竞争，是否对应真实post任务。当前只完成训练侧工程、原材料认证及冻结前向；没有读取query预测数值，不能在本报告给出竞争对齐或业务有效性结论。','',
      '同一冻结模型下正温度缩放不改变最高类别或最高错类；新账本区分条件错类份额、实际错类logit梯度质量、正负变化与父级汇总。训练源父和内容外query不作逐访问配对。','',
      '## 2. 固定设计与实际完成','',
      '|项目|完成情况|','|---|---|',
      '|元数据范围|120角色、七管线840个端点引用；A1仅元数据认证|',
      '|真实数值范围|原outer=0、inner_index=1固定12角色|',
      '|每角色组合|三核自身A0＋K00接收K11/PERM，共5组合|',
      '|冻结N前向|60次，每次1152行；每个logits同时计算τ=1/0.25|',
      '|紧凑行记录|69,120行|','|父级记录|8,640行|',
      '|类对分层记录|5,400行：每角色5组合×30有向类对×all/correct/wrong|',
      '|训练材料|原1488行：X144/A144/N1152/T48；原N质量1/30|',
      '|表示/分类器|167维H96/T11/Q60；原六类线性A0冻结|',
      '|模型/损失/质量|不修改；0训练、0生成、0query前向|','',
      '## 3. 来源、权限与验收','',
      'NLS1最终封存→完整完成链→模型注册表及原材料生产者认证通过。K00原风险逐位指纹、K11/PERM保存M8、mu/scale、父/view成员与原质量均闭合。原材料全局封存的历史审计缺口继续保留，不补写旧记录。','',
      '使用诊断专用窄reader，只打开固定12角色的原source/C训练包、P_N及三A0参数。未调用旧完整训练入口。各角色输出经完成封存后独立读回，行/父/类对计数与固定身份核验通过。','',
      '|读取/执行计数|实际值|','|---|---|']
    for k,v in access.items():lines.append(f'|{k}|{v}|')
    lines+=['','数值与合成验收详情见engineering.json及每角色summary.json。固定点梯度使用原外乘温度损失定义；逐父加和、逐类错类压力、总参数梯度、loss和CPU/CUDA对照按1e−10门核验。','',
      '## 4. 分阶段计时与CUDA','', '|阶段|墙钟秒|','|---|---|']
    for row in phases:lines.append(f"|{row['phase']}|{row['seconds']:.3f}|")
    lines += [f"|程序主体|{summary['wall_seconds']:.3f}|",f'|本文生成前累计活动|{activity:.3f}|','',
      f"CUDA float64、四持久streams；数值批次窗口GPU平均{_number(fit.get('utilization_mean'))}%、峰值{_number(fit.get('utilization_max'))}%，显存采样峰值{_number(fit.get('memory_peak_MiB'))} MiB。设备采样不等于进程独占；窗口较短时样本数有限。",'',
      '累计活动包含开发、认证、合成验收、真实冻结计算和结项；子进程墙钟不等于全部活动。阶段内任务可能并行，不将任务时长之和再次加入墙钟。','',
      '## 5. 完整轮预算建议','',
      f'剩余108角色保守加载约{remain_load:.1f}秒，数值约{remain_numeric:.1f}秒，写盘/独立读回约{remain_io:.1f}秒。另对完整控制器、封存query解码、对齐与内容敏感性、图表及收尾保留明确的未实测额度。','',
      f'保守预计剩余约{remaining/60:.1f}分钟，累计约{(activity+remaining)/60:.1f}分钟。建议累计2小时硬上限、1.6小时预计门，包含全部已发生先导活动；是否继续须用户确认。预算不保证完成，未来按最新关闭累计继承，不计等待确认时间。','',
      '## 6. 下一阶段与边界','',
      '确认后核验复用12份角色结果，只补108角色；全部训练竞争账本封存后，才解码已有source-query评分表。随后展开具体类对、独立内容支持、分布重叠/JS、共同有效集合与实际端点margin，不读取query特征或重新推理。','',
      '本阶段没有实际H、H-pre、query-pre和目标U训练数值，没有新F1或显著性区间。未来仍只有18个不同query内容、288次访问；角色事件和M8不是独立样本。','',
      '## 7. 产物','',
      f'- [实施计划]({c.PLAN.as_posix()})。',
      f'- [先导汇总]({(c.OUT/"pilot-summary.json").as_posix()})、[工程验收]({(c.OUT/"engineering.json").as_posix()})。',
      f'- [先导封存]({(c.OUT/"pilot-complete.json").as_posix()})、[预算建议]({(c.OUT/"full-budget-recommendation.json").as_posix()})。','']
    path=c.DOC/'pilot-report-20261104.md';c.atomic(path,'\n'.join(lines).encode('utf8'))
    c.seal(c.OUT/'pilot-report-complete.json',[path,c.OUT/'pilot-complete.json',c.OUT/'full-budget-recommendation.json'],
        report_only=True,new_fits=0,source_query_reads=0,full_round_started=False)
    return path

