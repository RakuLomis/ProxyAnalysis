"""Render B1-A pilot engineering, partial validation, and budget evidence."""

from collections import defaultdict
from pathlib import Path

from . import common as c


def render(verification, budget):
    top = c.read(c.HOME/'complete.json')
    proof, estimated = c.read(verification), c.read(budget)
    c.require(top['passed'] and proof['passed'] and estimated['passed'], 'all completed pilot evidence')
    p1 = c.read(top['P1'])
    neural, linear = [c.read(e['metadata']) for e in top['neural_endpoints']], [
        c.read(e['metadata']) for e in top['linear_endpoints']]
    lr_max_gradient = max(r['audit']['max_gradient'] for r in linear)
    gpu = top['gpu']
    lines = ['# ProxyTracer-B1-A：P0—P2工程先导与完整预算报告', '',
        '2026-11-11。固定先导完成；完整40角色统计实验的预算待用户确认。'
        '当前没有外层测试预测或业务评分。序列B1-B尚未训练。', '',
        '## 1. 完成范围', '',
        '本轮保持上一阶段480访问、30URL、5域名、SS/VLESS/Trojan/VMess及40角色。'
        '训练和测试的父访问、双侧及衍生对象随重复轮次整体划分。', '',
        '固定先导为SS和共享多协议各URL/域名任务，外层留重复1、内层验证重复2。'
        '统计主表示四臂×两配方×四作用域＝32条管线，W6-log监督桥接8条；'
        '两个表示×四作用域×五正则＝40个LR。共80个物理端点，全部完成。', '',
        '## 2. 输入和模型', '',
        'STAT178由同侧、同W窗口的原始事件自计算，包含总量/方向18、包长30、IAT30、'
        '直方图48、方向段36、累计到达16维。108维执行一次log1p，70维比例/熵等保留原值。'
        '时间先用整数纳秒作差；不使用Wireshark内置统计。', '',
        'W6-log是相同事件六个总量经log1p的桥接。两个表示只用当前拟合成员拟合均值/标准差。'
        '常量维尺度为1，非恒定维下限0.001。pre/post独立训练尺度，纯post任务不读取pre。', '',
        '统计编码器为d→128→64、两层ReLU，保留直接统计线性支路。'
        'W6-log推理参数为域名9507/URL11282；STAT178分别为32383/38458。'
        '所有神经层从固定seed初始化，直接post支路和编码器均参与训练，辅助入口资产与post推理资产分开保存。', '',
        '| 程序 | 日程 | 三个选择快照 |', '|---|---|---|',
        '| Post-SUP | 最多2400次post CE，1200处重置Adam | 总步数120/720/2400 |',
        '| Post-PT | 1200次post双视图，再最多1200次CE | 后训练120/360/1200 |',
        '| P | 1200次同次pre/post，再相同CE | 后训练120/360/1200 |',
        '| G | 1200次同URL同部署循环对应，再相同CE | 后训练120/360/1200 |', '',
        '完整轮使用六个学习率/正则配方×三快照，每臂18个选择点；此先导只覆盖C0/C5和一个内折，'
        '尚未完成完整的三折选参。每次更新用30个访问，每URL一个；各日程均覆盖整数epoch。'
        '实际更新数和标签/对比曝光随所选终态记录，不混称相同实际训练步数。', '',
        'LR在外部标准化后的坐标求解CE_w＋lambda||W||²，神经L2为gamma/2。'
        '验证保存logits和概率，CE用稳定log_softmax数学形式，避免把概率下溢静默裁剪。', '',
        '## 3. 工程与数值验收', '',
        '- STAT178 CPU和独立CUDA64实现、空方向/单包/相同时间/分箱边界/乱序/非法输入及权限拒绝均通过。',
        '- 手算CE/对比损失和梯度、平衡访问曝光、逐模型限幅、非零初始分类梯度、序列化重放通过。',
        '- 原生Adam首步的独立合成校验通过，未改变模型或目标。',
        '- 三内折合并宏F1、类别/部署等权CE、18点平局规则、缺失/重复成员及极小概率的稳定风险核验通过。',
        '- P1完整生产轨迹采用1200＋1200步；后续追加同目标全形状补充重放，原P1保留。', '',
        '补充重放覆盖所有N=60/90/240/360、d=6/178、K=5/30；STAT178覆盖四臂，W6-log只需监督臂，'
        '共40种生产组合。另验证较早stop_at终态与完整轨迹对应快照一致。', '',
        '单模型CUDA Graph与eager在已认证轨迹上一致。四模型批量在完整轨迹未满足既定参数/输出门，'
        '因此实际先导采用单模型Graph，保留四并发未通过记录。数值门未放宽。', '',
        f'40个真实LR的最大原坐标梯度为{lr_max_gradient:.3g}，门为1e-5；目标和梯度重放门仍为1e-10。', '',
        '## 4. CUDA与耗时', '',
        f"固定先导完成收据的累计活动为{top['activity_seconds']/60:.2f}分钟。后续补充重放、独立封存和"
        '完整调度验收另行追加到最终预算台账，完整轮继承最新值。', '',
        f"P1与实际先导联合采样GPU平均利用率{gpu['mean_utilization_percent']:.2f}%、峰值"
        f"{gpu['max_utilization_percent']:.0f}%；PyTorch峰值分配{gpu['peak_allocated_MiB']:.1f}MiB，"
        f"设备观测峰值{gpu['max_observed_memory_MiB']:.0f}MiB。平均值包含eager重放、LR线搜索、读取与封存，"
        '不是专门隔离的神经训练利用率。', '',
        '神经完整两阶段实际单管线约1.24–1.35秒；LR成本随输入维度、类别及正则明显变化。'
        '单模型Graph相对本次eager完整轨迹约有8倍训练吞吐，实际输出一致性优先于并发数。', '',
        '## 5. 合法内层观察', '',
        '下表只展开固定一个内层的工程快照，范围涵盖两配方×三个快照。'
        '这些范围不是三seed区间，也不是外层泛化成绩；共享作用域在此表直接合并当前验证分区，'
        '正式选参会按每部署合并三个内折再等权。不得据此取消任何方法、协议或后续序列实验。', '',
        '| 作用域 | 输入 | 方法 | 六点宏F1范围 | 六点类别等权CE范围 |', '|---|---|---|---|---|']
    grouped = defaultdict(list)
    for meta in neural:
        ctx = meta['context']
        grouped[ctx['role_id'],ctx['representation'],ctx['arm']].extend(
            point['metrics'] for point in meta['snapshots'].values())
    for key, rows in sorted(grouped.items()):
        lines.append('| '+' | '.join(key)+f" | {min(r['macro_F1'] for r in rows):.2%}–"
                     f"{max(r['macro_F1'] for r in rows):.2%} | {min(r['CE'] for r in rows):.3f}–"
                     f"{max(r['CE'] for r in rows):.3f} |")
    lines.extend(['', '## 6. 独立核验与权限', '',
        '独立核验检查原计划、数据台账、数值源码与快照、全部80端点的文件哈希、成员、'
        '日程、权重、曝光、快照、验证记录和日志。推理资产没有pre尺度字段；辅助预训练资产单独封装。', '',
        f"读取日志为{top['access_check']['reads']}。这些是跨角色/表示的能力访问次数，不是新增独立访问。"
        '外层测试数值读取0，验证pre读取0。', '',
        '## 7. 完整轮规模与预算', '',
        '| 项目 | 完整总量 | 本次可复用 | 剩余 |', '|---|---:|---:|---:|',
        '| 神经内层与最终管线 | 4200 | 40 | 4160 |',
        '| LR内层与最终模型 | 1280 | 40 | 1240 |',
        '| 最终模型 | 680 | 本次未拟合最终模型 | 680 |',
        '| 最终逻辑预测 | 32640 | 0 | 32640 |', '',
        '预算文件同时保留初始全局最慢成本外推与按输入/类别/正则分桶的经验保守预计。'
        '尚未实际运行的最终LR行数按预登记的行数外推假设报告；该经验预计不是严格时间上界。'
        '全部已发生先导、补充验收与收尾活动计入累计；等待用户确认的墙钟时间不计入后续活动。', '',
        '| 预计政策 | 剩余小时 | 含已发生工程活动的累计小时 |', '|---|---:|---:|',
        f"| 原全局最慢同类成本外推（主预算） | {estimated['global_max_forecast']['remaining_seconds']/3600:.2f} | "
        f"{estimated['global_max_forecast']['cumulative_seconds']/3600:.2f} |",
        f"| 按表示、类别、正则和行数分桶（补充） | {estimated['stratified_empirical_forecast']['remaining_seconds']/3600:.2f} | "
        f"{estimated['stratified_empirical_forecast']['cumulative_seconds']/3600:.2f} |", '',
        '分桶基数为神经约1.52小时、LR约1.80小时，再统一乘1.5并加1小时读取/推理/统计预留。'
        '主预算把所有LR都按本次最慢14.55秒外推，因而明显更保守；原口径保留，没有为了放行更换预计门。', '',
        '建议统计B1-A累计硬上限15小时、保守预计门12小时，含所有已发生先导及5分钟收尾。'
        '此建议尚未批准，不覆盖未来序列B1-B。', '',
        '完整轮只有在预算确认后启动，执行顺序为全部选择封存→全部680模型封存→32640条无标签预测封存→标签评分。'
        '源代码、输入、目标或成员不兼容时不复用；工程或预算停止不冒充业务负结果。', '',
        '## 8. 可复现位置', '',
        '- [原先导完成收据](../../outputs/proxytracer-baseline/run-01/stat/pilot/a01/complete.json)',
        f"- [独立核验]({(Path('../../')/verification['path']).as_posix()})",
        f"- [分项预算]({(Path('../../')/budget['path']).as_posix()})",
        '- [实施方案](../../plan/ProxyTracer-B1-rich-input-performance-plan-20261111.md)',
        '- [工程代码](../../eval/proxytracer_baseline/)', '',
        '旧W6结果和所有停止/未通过记录保留。本轮目前只取得工程资格，完整统计识别收益、配对增量和序列收益均待各自完整评价。'])
    target = c.DOC/'B1-A-P0-P2-engineering-and-budget-20261111.md'
    c.require(not target.exists(), 'new pilot report required')
    c.first.atomic(target, ('\n'.join(lines)+'\n').encode('utf-8'))
    return c.desc(target)
