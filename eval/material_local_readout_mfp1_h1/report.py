"""H1 P0-P2 engineering report renderer; no readers, fitting or scoring."""
from __future__ import annotations
import math
import common as c


def _json(value):return '```json\n'+c.data_bytes(value).decode('utf-8')+'```\n\n'


def _fmt(value,digits=3):
    if value is None:return '未提供'
    if isinstance(value,(int,float)) and not isinstance(value,bool):
        return f'{value:.{digits}f}' if math.isfinite(value) else '非有限值'
    return str(value)


def _hours(value):return _fmt(value/3600,2)+'小时' if isinstance(value,(int,float)) else '未形成预计'


def build(summary):
    """Return a complete Markdown string; the owning controller seals it."""
    f=summary.get('forecast') or {};timings=summary.get('timings') or []
    text='# MFP1-H1：P0—P2工程、权限、CUDA与预算先导报告\n\n'
    text+='本轮仅执行独立一小时上限的外层工程先导，包含实现、元数据认证、合成检查、合法训练风险核验、数值拟合与收尾。**完整60角色H评价尚未获得本轮后续预算确认；本报告没有H分类成绩。**原MFP1源内结果、CC1生成器及全部历史停止记录保持。\n\n'
    text+='## 1. 研究问题与固定范围\n\n'
    text+='预定完整轮检验冻结的局部判别学习程序，在历史外层H上能否超过同材料LR、旧L-P、同容量纯post及Group管线。工程先导只验收可实现性、数值质量、权限和成本，不按局部业务F1选择是否运行。\n\n'
    text+='四种风险为S、P0、PW和GW；PW/GW使用各自封存MUR父乘子政策。逐风险、逐outer-fold×目标部署的κ选择直接复用MFP1已封80项，不重新选择seed、κ、专家数或生成质量。\n\n'
    text+='模型为`logits(x)=W x+V psi(x)+b`，原167维主路与局部读出共同训练。固定POST-Q4由该行实际输入视图取得；K≤4门控、T11局部块及真实参考中心化/有限秩白化算法不变。目标为加权CE之和加`0.0025||W||²+0.0025κ||V||²`，bias不惩罚，τ=0。\n\n'
    text+='## 2. 数据与训练权限\n\n'
    text+='每角色合法输入为三源288次访问及目标C64次访问。S风险保留640行X/A/T；P/G风险为2944行X/A/N/T，其中2304行是原288父访问的M8。CE质量保持六类各1/6、生成总质量1/30，没有再按行数除损失。门控与白化共同真实参考为352行X/T：U仅source，C的source:target质量为1:2。\n\n'
    text+='数值读取只开放先导合同列出的四个f0/G0外层角色。60角色元数据登记不自动赋予其余角色数值读取权限。独立outer reader仅打开已认证S640 strong bundle和P/G native及窄身份投影，不读取无关core/canonical缓存。IP、端口、SNI、协议身份和内容ID不进入167维分类输入。\n\n'
    text+='实际H-post、H标签、H-pre、query-pre及实际目标U训练数值均不属于本先导权限。完整轮如获新授权，仍须全部模型封存后H-post、全部预测封存后标签，不能沿用旧H访问权限自动放行。\n\n'
    text+='## 3. 完成状态与工程验收\n\n'
    head={k:v for k,v in summary.items() if k not in ('forecast','timings','gpu','environment','numerical','permissions','synthetic','optimizer_steps','entries')}
    text+=_json(head)
    text+='数值合同继承CUDA float64、原坐标梯度≤10⁻⁵、独立目标与梯度重放误差<10⁻¹⁰；最多1024步LBFGS及32步Newton，迭代/函数评价上限4000/20000。保留已验收类别分块Hessian及四个持久worker/stream，不改变原W/V正则或bias自由度。\n\n'
    text+=_json(dict(numerical=summary.get('numerical'),permissions=summary.get('permissions'),synthetic=summary.get('synthetic')))
    text+='独立数值环境和合成验收的完整封存分别见`runtime/environment.json`与`P1-synthetic-acceptance.json`；摘要未重复提供的字段不填造。\n\n'
    text+='缺失或停止的工程环节不得被解释为已验收。训练目标、梯度、门控覆盖和恢复误差均不是本轮H业务终点。\n\n'
    text+='## 4. 角色计时与求解成本\n\n'
    text+='| 外层角色 | 资产/风险准备秒 | OFF处理秒 | 局部基秒 | LOCAL拟合窗口秒 | LOCAL新拟合数 | 作用域总秒 |\n|---|---:|---:|---:|---:|---:|---:|\n'
    for row in timings:
        text+='| '+str(row.get('scope_id'))+' | '+_fmt(row.get('prepare_seconds'))+' | '+_fmt(row.get('off_seconds'))+' | '+_fmt(row.get('basis_seconds'))+' | '+_fmt(row.get('fit_wall_seconds'))+' | '+str(row.get('new_fit_count',row.get('new_fits','未提供')))+' | '+_fmt(row.get('total_seconds'))+' |\n'
    text+='\n复用OFF元数据里的历史optimizer秒数不是本轮新拟合耗时。预算按当前资产核验、风险重放和封存的实耗另记；GW新增硬LR单独计费。相同科学候选的串/并行数值重放不增加科学端点数。\n\n'
    text+='以下表中`新拟合=False`行的迭代/函数评价来自旧optimizer记录，仅说明参数来源；当前优化计时为0，不能把旧步数再次计入本轮训练。\n\n'
    steps=f.get('optimizer_step_rows') or []
    if steps:
        text+='| 风险/seed/κ | 新拟合 | 当前optimizer秒 | LBFGS步 | Newton步 | 函数评价 | 原坐标最大梯度 |\n|---|---|---:|---:|---:|---:|---:|\n'
        for row in steps:
            name=str(row['arm'])+'/'+str(row['seed'])+'/'+str(row['kappa'])
            grad=row.get('max_gradient');gradtext=f'{grad:.3e}' if isinstance(grad,(int,float)) else '未提供'
            text+=f"| {name} | {row['new_fit']} | {_fmt(row.get('actual_current_optimizer_seconds'))} | {row.get('LBFGS_updates')} | {row.get('Newton_updates')} | {row.get('function_evaluations')} | {gradtext} |\n"
    text+='\n## 5. CUDA与执行环境\n\n'
    text+=_json(dict(environment=summary.get('environment'),GPU=summary.get('gpu')))
    text+='GPU采样是设备整体观测，不等于本进程独占占用；拟合窗口与全程应分开。显存未占满不代表未使用CUDA。当前先导部分角色只有稀疏活跃臂，不能凭四个worker数量保证四倍加速。\n\n'
    text+='## 6. 完整轮模型规模与复用分母\n\n'
    text+='完整轮为8臂×60角色×3 metric seed＝1440个逻辑评分端点、34560条逻辑预测。根据冻结选择，非OFF局部头上限441；OFF有240个唯一角色/风险定义，其中189个为已认证历史兼容候选、51个非零Group政策下的τ=0硬LR可能须新拟合。MUR G11包含KL，不能代替GW-LR。最大新增拟合上限为441＋51＝492，再扣兼容先导已完成项；逻辑OFF别名不算重复拟合。\n\n'
    text+='下表只估计未完成且实际选中的LOCAL头；为工程重放额外拟合而未被选择的κ，不擅自扣减完整轮工作量。\n\n'
    text+='| 风险/κ | 剩余头 | 源内同族max秒 | 源内max×行比 | 外层同族实测max | 外层同风险max | 采用秒/头 | 覆盖说明 |\n|---|---:|---:|---:|---:|---:|---:|---|\n'
    for row in f.get('families',[]):
        text+='| '+row['family']+' | '+str(row['remaining_heads'])+' | '+_fmt(row['source_max_seconds'])+' | '+_fmt(row['source_row_scaled_max_seconds'])+' | '+_fmt(row['measured_outer_same_family_max_seconds'])+' | '+_fmt(row['measured_outer_same_arm_max_seconds'])+' | '+_fmt(row['forecasting_seconds_per_head'])+' | '+row['coverage']+' |\n'
    text+='\n未实测的P/G κ=100不能写成已测。预算对每风险/κ取源内同族最大值×2944/1488行比、实测同风险最大值、实测同族最大值中的最大者。该行比参照是保守工程外推，不是计算复杂度定理，也不能保证未见角色不再出现长尾。\n\n'
    text+='## 7. 完整预算建议与敏感性\n\n'
    if f:
        text+='| 预计口径 | 采用重叠 | 预计剩余 | 预计累计 |\n|---|---:|---:|---:|\n'
        for label,key in [('先导pooled主参照','primary'),('压力参照','pressure'),('固定2重叠敏感性','fixed_two_stream_overlap_sensitivity'),('固定4重叠敏感性','fixed_four_stream_overlap_sensitivity')]:
            row=f.get(key,{})
            text+='| '+label+' | '+_fmt(row.get('overlap'))+' | '+_hours(row.get('remaining_seconds'))+' | '+_hours(row.get('cumulative_seconds'))+' |\n'
        text+='\n主预计保留20%执行余量、剩余角色资产准备、局部基、复用OFF风险核验、51个新GW-OFF和明确的H I/O/bootstrap/诊断/独立结项预留。新GW-OFF按当前顺序拟合估计，不默认享有四倍并行。\n\n'
        budget_keys=('activity_seconds','selected_LOCAL_total','selected_LOCAL_done','selected_LOCAL_remaining',
            'extra_pilot_LOCAL_definitions_not_selected','new_GW_OFF_remaining','existing_OFF_remaining',
            'remaining_max_new_fits','remaining_prepare_seconds','remaining_basis_count','remaining_basis_seconds',
            'remaining_OFF_audit_and_seal_seconds','nonfit_H_io_bootstrap_diagnostics_verification_report_allowance_seconds',
            'observed_pooled_overlap','uncertainty_multiplier','suggested_cumulative_hard_seconds',
            'suggested_forecast_gate_seconds','source_timing_authority')
        text+=_json({k:f.get(k) for k in budget_keys})
        text+='建议累计硬预算约'+_hours(f.get('suggested_cumulative_hard_seconds'))+'，对应0.8倍保守预计门约'+_hours(f.get('suggested_forecast_gate_seconds'))+'。建议按半小时向上取整，包含本次先导已发生活动；**它不是完整轮授权。**\n\n'
    else:text+='当前未形成合格计时预计；不填造完整轮预算。\n\n'
    text+='此前MFP1源内轮的15小时授权不延伸到本次H1。完整H1累计硬上限和预计门须新确认；若希望预计仅预警，也须明确新授权，不能从旧warning-only政策推定。用户确认等待不计活动，已发生的实现、工程、核验和收尾均应继承。\n\n'
    text+='## 8. 后续与结论边界\n\n'
    text+='本轮不报告F1、CE、Brier业务性能，不读取H来判断哪个预算或模型更合适。工程通过后仍等待完整预算确认。完整评价应按固定六项比较、30全局内容的分层共享bootstrap与60角色外层汇总实施，不能把本次工程门或旧源内分数替代外层结果。\n'
    return text
