"""Engineering-only report; no query or experiment score consumer."""
from __future__ import annotations
import common as c

def build_report(summary,rows,phases,forecast):
    status='通过，等待完整轮预算确认' if summary['passed'] else '停止，保留本次错误记录'
    lines=['# SPB1 P0—P1：工程、CUDA与预算先导报告','',f'状态：**{status}**。','',
        '本轮只验证同父RR/P桥接的身份、材料、原风险与数值执行。未读取真实query、实际H、query-pre或目标U训练数值，没有业务F1结果。','',
        '## 1. 固定设计','',
        'beta=0.5；Z167-POS；CC1及原M8保持不变；RR为原CORAL＋Post-delta；相同CUDA64六类LR，CE＋0.0025||W||²，bias不惩罚。',
        '四新臂BP/BG/BP-REP/MIX-P；四旧参照RR/P-O/G-O/S。REP为同源部署×同内容四重复固定循环；MIX为480行独立风险，不是平均向量。','',
        '## 2. 完成数量与权限','',
        f"- 固定源内任务：{summary['source_tasks_completed']}/12；新LR：{summary['new_fits']}/48；旧LR重放：{summary['old_reused']}/48。",
        '- 新增源metadata能力仅恢复训练访问身份；native先过滤协议/源U内容，再仅读取身份列。源post摘要仅投影原身份列，RR数值直接复用冻结张量。',
        '- 实际H、query-post、query-pre及目标U训练数值读取均为0。真实源U属于合法训练资源，区别于被禁止的目标U。','',
        '## 3. 数值与材料验收','',
        '包括身份乱序/缺失/重复/错盐负例，均值保持、父内协方差乘0.25、父间交叉协方差、beta零一端点、原质量及MIX480风险。',
        '求解政策：1024 LBFGS＋最多32 Newton、4000迭代/20000函数评价；原坐标梯度≤1e−5，独立目标/梯度重放<1e−10。','',
        '实际每任务原风险、参数SHA、来源桥、材料矩与成员清单见输出目录；不以RMSE或trace更小作为放行条件。','',
        '## 4. 逐任务计时','',
        '| 任务 | 身份与材料秒 | 旧风险重放秒 | 四个新LR并发秒 | 总秒 |',
        '| --- | ---: | ---: | ---: | ---: |']
    for r in rows:lines.append(f"| {r['task_id']} | {r['prepare_seconds']:.3f} | {r['old_audit_seconds']:.3f} | {r['four_fit_wall_seconds']:.3f} | {r['total_seconds']:.3f} |")
    lines+=['','## 5. 阶段计时','', '| 阶段 | 秒 |','| --- | ---: |']
    for p in phases:lines.append(f"| {p['phase']} | {p['seconds']:.3f} |")
    g=summary['gpu'];lines+=['','## 6. CUDA与活动预算','',
        f"- 累计活动：{summary['activity_seconds']:.3f}秒；先导硬上限1800秒，含代码实现、合成验收、启动及收尾。",
        f"- 全进程GPU采样：{g.get('samples',0)}；平均利用率{g.get('utilization_mean',0):.2f}%，峰值{g.get('utilization_peak',0):.2f}%。",
        f"- Torch峰值allocated {g.get('torch_peak_allocated_MiB',0):.2f} MiB；reserved {g.get('torch_peak_reserved_MiB',0):.2f} MiB；设备显存采样峰值{g.get('device_memory_peak_MiB',0):.2f} MiB。",
        '- 利用率包含身份认证/IO时段；逐拟合CUDA事件时间由原数值日志保留，不能用全进程低利用率推断CPU训练。','']
    if forecast:
        lines+=['## 7. 完整轮预算建议','',
            f"最慢已验收任务{forecast['cold_slowest_task_seconds']:.3f}秒；剩余{forecast['remaining_tasks']}任务、{forecast['new_remaining_fits']}次新拟合。",
            f"剩余任务按最慢值×1.25预留{forecast['remaining_task_allowance_seconds']:.1f}秒；全局核验/推理/统计/收尾另预留900秒，保守预计累计{forecast['conservative_cumulative_seconds']:.1f}秒（{forecast['conservative_cumulative_seconds']/3600:.3f}小时）。",
            '完整统计成本尚未实测，900秒是显式预留，不能称为测得成本。建议完整轮累计硬上限2小时、预计门1.6小时，包含本次全部先导活动；最终启动前须确认预算。','']
    if summary['error']:lines+=['## 停止记录','', '```json',c.data_bytes(summary['error']).decode().strip(),'```','']
    lines+=['## 结项边界','',
        '工程通过仅说明身份与风险实现有效，不说明桥接提高业务分类。完整120任务需在独立恢复合同下封存全部960模型后再统一推理评分，原18内容/288不同query访问的支持不增加。',
        '生成器、旧模型、旧预测/统计、旧停止与审计缺口均保留。','']
    p=c.DOC/'P0-P1-engineering-and-budget-report.md';c.atomic(p,'\n'.join(lines).encode('utf-8'));return p
