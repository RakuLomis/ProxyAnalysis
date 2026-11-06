"""MUR1 pilot report, only sealed engineering artifacts and timings."""
from __future__ import annotations
import common as c

def build(summary,timing,phases,acceptance,forecast):
    ok=summary.get('passed',False);gpu=summary.get('gpu',{})
    s=['# MUR1 P0—P2工程、CUDA与预算先导报告','',
       '本报告仅覆盖工程与预算先导；完整实验未启动。没有读取实际H、source-query post/标签、query-pre或目标U训练数值。','',
       '## 1. 执行结论','',f"- 状态：`{summary.get('status')}`。",
       f"- 独立累计活动：{summary.get('activity_seconds',0)/60:.2f}分钟；授权硬上限60分钟，包含编码和收尾。",
       '- CC1、native M8、旧实验参数与结果不修改；本轮只训练登记的小型LR工程/候选端点。','']
    if not ok:s += ['停止记录：`'+summary.get('stop_path','')+'`。', '',str(summary.get('error',{}).get('message','')), '']
    s += ['## 2. 实验设计与权限','',
       '固定L-P-4平台C1/D05/BOLD/MN，167维六类LR。C类内部生成质量2.5%、U类5%，全局生成质量1/30。',
       '原X/A/T输入和逐行质量保持，父M8共同乘以[0.5,1.5]范围内且业务×源部署质量守恒的倍数。ψ候选为−1/0/+1。',
       '正KL系数固定0.05；保护仅真实source-post和target-C-post，每业务1/6，C源:目标=1:2。',
       '原W L2=0.0025，bias不惩罚。KL软目标数据质量为1+τ，不除以1+τ；原目标重放包含参考熵常数。','',
       '先导固定source f0/i0的12任务和outer f0的12角色。source三家族×三方向108逻辑端点；outer每角色五个预登记正KL工程点与三个旧参照，共96逻辑端点。',
       'source-query已获准作为后续META开发反馈，但本先导不消费query数值，也不选择政策。实际H完整评价仍需用户确认。','',
       '## 3. 工程验收','', '| 项目 | 结果 |','|---|---|']
    for key,value in acceptance.items():s.append(f'| {key} | `{value}` |')
    s += ['', '完整JSON：`outputs/material-utility-reference-mur1/run-01/P0-P2-acceptance.json`。','',
       '## 4. 数值政策','',
       'CUDA float64；原坐标最大梯度≤1e-5；独立目标与梯度重放误差均<1e-10。原零初始化，LBFGS最多1024更新、Newton最多32更新，max_iter=4000/max_eval=20000。',
       '正KL新增接口独立验证原式与软目标折叠、解析/自动微分梯度、Hessian方向和τ=0退化；旧uniform+τ0通过原模型精确复用，不以重新拟合制造近似相同的基线。','',
       '## 5. CUDA实测','',
       f"- 全过程采样数：{gpu.get('samples',0)}；GPU平均利用率{gpu.get('utilization_mean',0):.2f}%，峰值{gpu.get('utilization_peak',0):.2f}%。",
       f"- 设备显存峰值：{gpu.get('device_memory_peak_MiB',0):.1f}MiB；Torch allocated峰值{gpu.get('allocated_peak_MiB',0):.1f}MiB，reserved峰值{gpu.get('reserved_peak_MiB',0):.1f}MiB。",
       f"- 拟合窗口平均利用率：{gpu.get('fit_utilization_mean',0):.2f}%，采样数{gpu.get('fit_samples',0)}。",
       '- 全过程利用率含CPU认证、元数据、文件封存和收尾；nvidia-smi为整卡指标，包含桌面等其他负载，不将其全部归因于本实验。',
       '- 小LR线搜索/驻点检查包含CPU调度与同步；本轮采用四流并发，保留float64和原数值门，不以显存填满为目标。','',
       '## 6. 详细计时','', '| 阶段 | 活动秒 |','|---|---:|']
    for p in phases:s.append(f"| {p['phase']} | {p['seconds']:.3f} |")
    s += ['', '| 作用域 | 层级 | 准备秒 | 拟合墙钟秒 | 新LR | 旧别名 |','|---|---|---:|---:|---:|---:|']
    for r in timing:s.append(f"| `{r['scope_id']}` | {r['level']} | {r.get('prepare_seconds',0):.3f} | {r.get('fit_wall_seconds',0):.3f} | {r.get('new_fits',0)} | {r.get('aliases',0)} |")
    s += ['', '各模型LBFGS/Newton次数、函数评价、重放误差及独立收敛核验见端点registry和逐端点元数据。','',
       '## 7. 完整轮预算建议','']
    if forecast:
        s += [f"- 剩余科学端点最多新增LR：{forecast.get('remaining_max_new_lr',0)}。",
              f"- 常见预计剩余：{forecast.get('typical_remaining_seconds',0)/60:.1f}分钟。",
              f"- 保守预计剩余（含加载、认证、META选择、预测、统计和收尾）：{forecast.get('conservative_remaining_seconds',0)/60:.1f}分钟。",
              f"- 保守累计预计：{forecast.get('conservative_cumulative_seconds',0)/3600:.2f}小时。",
              '- 建议完整轮累计硬上限8小时、保守预计门6.4小时，包含本先导全部活动；该预算当前仅为建议，完整轮等待用户确认。', '',
              '| 成本项 | 剩余数量 | 常见单位秒 | 保守单位秒 |','|---|---:|---:|---:|']
        for r in forecast.get('costs',[]):s.append(f"| {r['kind']} | {r['remaining']} | {r['typical_unit_seconds']:.3f} | {r['conservative_unit_seconds']:.3f} |")
    else:s += ['先导未完成，尚不能给出通过工程门的完整预算；不启动完整轮。']
    s += ['', '## 8. 后续边界','',
       '完整轮按20组(f,实际目标)隔离政策开发，不全局池化120任务；META选后成绩不算独立成功。主候选P11提前固定，九臂和八项H比较全部保留。',
       '所有outer模型及政策封存后才开放H-post；预测封存后才评分。旧RFD1、CC1及停止记录保持原状。',
       '本报告的通过仅表示工程实现与有限运行预算可用，不提供新的F1、CE/Brier或配对增量结论。','']
    c.DOC.mkdir(parents=True,exist_ok=True);path=c.DOC/'P0-P2-engineering-cuda-timing-report.md';c.atomic(path,'\n'.join(s).encode('utf-8'));return path
