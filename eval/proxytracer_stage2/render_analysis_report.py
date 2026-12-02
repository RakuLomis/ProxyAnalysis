"""Render the completed Stage2 review from existing frozen numerical results."""

from collections import Counter

from . import common as c


def render():
    home = c.OUT/'full/a01'
    completed = c.read(home/'complete.json')
    summary = c.read(completed['evaluation']['summary'])
    diagnostics = c.read(c.OUT/'analysis/a01/diagnostics.json')
    selection = c.read(home/'selection-complete.json')['choices']
    lines = ['# ProxyTracer 第二阶段：完整模型性能实验与结果分析', '',
        '2026-11-11 · 完整轮 `full/a01` 已完成 · 本报告只分析已封存结果。', '',
        '## 1. 核心判断', '',
        '**当前 W6 条件下，神经模型改善了域名识别和部分 URL 识别；真实 pre/post 预训练的独立分类增量尚未建立。** '
        '真配 P 在共享多协议域名任务相对循环对应 G 有小幅正向点差，但没有同时超过充分 post 监督和普通 post 预训练。'
        '单协议与多协议的 URL30 识别仍然较低。', '',
        '这是一次完成了全部模型及真实外层测试访问评价的实验。它不同于只完成源内先导的历史诊断。'
        '本轮“外层”指新主线的重复轮次留出，不是旧 C/U/H 六业务实验的同一任务，也没有评价 A→B 跨协议迁移。', '',
        '## 2. 数据、标签和划分', '',
        '| 项目 | 实际设置 |', '|---|---|',
        '| 数据 | Extend Content 已认证的共同 TCP 访问队列 |',
        '| 部署 | SS、VLESS、Trojan、VMess |',
        '| 物理访问 | 480＝4部署×30规范URL×4重复 |',
        '| URL闭集任务 | 30类，识别同一URL的另一次访问 |',
        '| 域名闭集任务 | 5类，允许训练与测试共享URL标签 |',
        '| 域名 | bing.com、developer.mozilla.org、github.com、wikipedia.org、youtube.com |',
        '| 输入 | W6：上/下行W、P、R六个数值，来自同侧事件汇总 |',
        '| 单协议外折 | 同一部署90训练、30测试；留出一个完整重复轮次 |',
        '| 多协议外折 | 四部署共同360训练、120测试，同一重复轮次全局留出 |',
        '| 内层选择 | 剩余三个重复轮换验证；单协议60/30，多协议240/120 |',
        '| 实际角色 | 两标签任务×（4单部署＋1共享模型）×4外折＝40 |', '',
        '一次父访问的双侧、内部 flow 和衍生对象随父访问整体划分。训练使用同URL的其他独立重复，符合当前已知标签任务。'
        '本轮没有把一条flow切片后随机分入训练和测试。原物理身份审计与新角色成员核验均已认证。', '',
        '五域名中前四个各5个URL，YouTube有10个URL；每部署完整测试合并后，前四类各20次访问，YouTube为40次。'
        '训练CE采用类别等权质量，测试accuracy、CE和Brier按访问等权，再按部署等权；宏F1按五个域名等权。', '',
        '本轮30URL／5域名是当前共同资格队列的范围。原始64URL广采及其他协议并未被本轮自动纳入。'
        '“识别未知URL属于哪个已知域名”需要整URL留出，留待第二阶段之后的独立合同。', '',
        'W6沿用离线关联索引和共同ready到browser_quiescent窗口；模型输入没有IP、端口、SNI、协议身份或采集路径。'
        '它也没有使用既有Z167直方图/分位数，或完整包长、IAT、记录序列。', '',
        '精确定义：W是正载荷包的传输载荷字节和，P是正载荷包数；R是在整个访问内按时间及物理包序号排序后计算的方向段数。'
        '该R不是逐flow计算后汇聚的FR。数值使用原始计数再按训练均值/标准差缩放，没有log1p。'
        'W也不能与既有唯一新字节U口径混用。', '',
        '## 3. 模型与训练程序', '',
        '推理结构为 `E_post: 6→64→32`（中间ReLU），`logits=W_x x+V E_post(x)+c`。'
        '域名5和URL30分别为2,723和3,698个推理参数。所有神经臂架构相同。'
        '线性支路由本次合法训练范围的Post-LR初始化，V初始化为零。', '',
        '预训练另有独立的pre/辅助编码器及32→32→32方向预测器：'
        '`q=normalize(E_aux(a)+D(E_aux(a)))`，`k=normalize(E_post(b))`。'
        '温度0.2、双向对比损失，同URL其他重复及跨部署副本从负例中排除。'
        '各对比臂采用同样的URL分组权限和标准差0.02高斯视图扰动。', '',
        '| 方法 | 第一阶段1000步 | 第二阶段1000步 |', '|---|---|---|',
        '| Post-SUP | post标签CE | 继续post标签CE |',
        '| Post-PT | post双视图对比预训练 | post标签CE |',
        '| ProxyTracer-P | 同次pre/post对比预训练 | post标签CE |',
        '| ProxyTracer-G | 同URL、同部署、不同训练重复的循环对应 | post标签CE |',
        '| Post-LR | 原第一阶段冻结线性模型 | 固定参照，无新训练 |', '',
        'P/G使用相同的训练pre集合、post集合、质量、视图数、负例规则和步数。G的donor仅来自相应拟合范围。'
        '后训练更新E_post、W_x、V及bias，E_pre和方向预测器不出现在测试计算中。'
        '每个训练阶段使用新的Adam状态；Post-SUP在第二阶段保留第一阶段训练后的权重。', '',
        'Adam为betas=(0.9,0.999)、eps=1e-8、逐模型梯度范数限幅5。'
        '候选库为lr∈{0.0003,0.001}、gamma∈{0.0001,0.001}，L2为gamma/2乘权重平方和，bias不惩罚。'
        '每臂按三个内折的类别等权CE均值选参，最终seed为20261112、20261113、20261114。'
        '神经训练/推理CUDA float32，原LR和概率统计保留相应float64路径。', '',
        '这是一种潜在表征关联预训练。它没有新增可独立采样的物理漂移分布，也没有训练MoE或傅里叶生成器。', '',
        '## 4. 执行步骤及完成性', '',
        '1. 同步Git至`cd24ae2`，认证第一阶段队列、物理身份、事件来源与旧LR。',
        '2. 建立按角色和内折开放的训练pre能力；验证pre、测试pre不进入相应拟合接口。',
        '3. 完成损失、梯度、循环对应、权重、参数独立、保存读回及CUDA完整步数重放。',
        '4. 固定SS两个角色完成96个内层与24个最终先导端点，独立认证后复用。',
        '5. 用户确认累计4小时硬上限、3.2小时预计门；完整轮新增1824个内层候选与456个最终模型。',
        '6. 1920个内层候选和选择封存，随后全部480个最终模型封存。',
        '7. 读取40个外层post分区，完成并封存23,040条无标签预测，再释放评分标签并统一统计。', '',
        '完整执行采用通过实际1000步轨迹重放的单模型CUDA Graph。原32模型批量方案未通过长轨迹容差，'
        '相关工程记录保留，没有降低数值门。', '',
        f"累计活动{completed['activity_seconds']/60:.2f}分钟，其中完整续跑约45分52秒；GPU平均利用率"
        f"{completed['gpu']['mean_utilization_percent']:.2f}%、峰值100%，PyTorch峰值分配"
        f"{completed['gpu']['peak_allocated_MiB']:.1f}MiB。完整轮正常完成，没有预算停止。", '',
        '## 5. 完整结果', '',
        '下表均为三个seed指标的均值。每个seed先在部署内合并四个外折的混淆矩阵，再按部署等权。'
        'seed范围仅反映这三个训练随机种子的变化，不是置信区间。', '',
        '![F1完整对照](figures/stage2-F1-comparison.png)', '',
        '| 任务 | 组织方式 | 方法 | 宏F1 | seed范围 | Accuracy | CE↓ | Brier↓ |',
        '|---|---|---|---:|---|---:|---:|---:|']
    order = ('Post-LR', 'Post-SUP', 'Post-PT', 'ProxyTracer-G', 'ProxyTracer-P')
    reference = summary['registered_reference']['summary']['overall']
    for task, mode in (('DOM', 'single'), ('DOM', 'pooled'), ('URL', 'single'), ('URL', 'pooled')):
        rows = {r['arm']: r for r in summary['overall'] if (r['task'], r['model']) == (task, mode)}
        rows['Post-LR'] = next(r for r in reference if (r['task'], r['model']) == (task, mode))
        for arm in order:
            r = rows[arm]
            spread = '固定旧端点' if arm == 'Post-LR' else f"{r['macro_F1_min']:.2%}–{r['macro_F1_max']:.2%}"
            lines.append(f"| {task} | {mode} | {arm} | {r['macro_F1']:.2%} | {spread} | "
                         f"{r['accuracy']:.2%} | {r['CE']:.4f} | {r['Brier']:.4f} |")
    lines.extend(['', 'Post-LR直接引用已认证旧结果，没有复制成三个随机seed，也没有重新评分。', '',
        '### 5.1 真配的预定比较', '',
        '| 任务 | 组织方式 | P减参照 | F1差/pp | 三seed差值范围/pp |', '|---|---|---|---:|---|'])
    for r in summary['primary_contrasts']:
        lines.append(f"| {r['task']} | {r['model']} | {r['reference']} | {100*r['macro_F1']:+.3f} | "
                     f"[{100*r['macro_F1_min']:+.3f}, {100*r['macro_F1_max']:+.3f}] |")
    lines.extend(['', 'P没有在四个任务/组织方式中同时超过两个纯post参照和G。'
        '共享域名P−G的三个seed均为正，是局部正向证据；同一任务P−Post-SUP三个seed均为负。'
        '共享URL的P−Post-SUP、P−Post-PT也在三个seed中均为负。没有计算内容簇显著性检验。', '',
        '### 5.2 协议分项宏F1', '',
        '| 任务 | 组织方式 | 部署 | Post-SUP | Post-PT | P | G |', '|---|---|---|---:|---:|---:|'])
    for task, mode in (('DOM', 'single'), ('DOM', 'pooled'), ('URL', 'single'), ('URL', 'pooled')):
        for protocol in ('shadowsocks', 'vless', 'trojan', 'vmess'):
            rows = {r['arm']: r for r in summary['deployment'] if
                    (r['task'], r['model'], r['protocol']) == (task, mode, protocol)}
            lines.append('| '+ ' | '.join([task, mode, protocol]+[f"{rows[a]['macro_F1']:.2%}"
                         for a in ('Post-SUP', 'Post-PT', 'ProxyTracer-P', 'ProxyTracer-G')])+' |')
    lines.extend(['', 'P在单协议SS域名和URL上有局部较好表现，在Trojan上相对Post-PT的F1差分别约−1.37pp和−0.98pp。'
        '共享域名中，Post-SUP在全部四个部署均高于P；共享URL同样如此。改善并不覆盖所有部署。', '',
        '### 5.3 域名类别分项', '',
        '| 组织方式 | 域名 | Post-SUP | Post-PT | P | G |', '|---|---|---:|---:|---:|---:|'])
    for mode in ('single', 'pooled'):
        for label in ('bing.com', 'developer.mozilla.org', 'github.com', 'wikipedia.org', 'youtube.com'):
            rows = {r['arm']: r for r in diagnostics['by_class'] if
                    (r['task'], r['model'], r['label']) == ('DOM', mode, label)}
            lines.append('| '+ ' | '.join([mode, label]+[f"{rows[a]['F1']:.2%}"
                         for a in ('Post-SUP', 'Post-PT', 'ProxyTracer-P', 'ProxyTracer-G')])+' |')
    lines.extend(['', '主要困难集中在MDN与Wikipedia。单协议P的382条逻辑错误中，两者互相混淆187条；'
        '共享P的348条逻辑错误中，两者互相混淆159条。'
        '共享P相对Post-SUP的类别损失主要包括GitHub约−3.91pp、YouTube约−1.85pp。'
        '这些是同一480次访问跨三个seed的计数，不是新增独立样本。', '',
        '## 6. 错误修复是否抵消新增错误', '',
        '| 任务 | 组织方式 | P相对参照 | 修复 | 新增错误 | 净修复 |', '|---|---|---|---:|---:|---:|'])
    for r in diagnostics['error_flips']:
        lines.append(f"| {r['task']} | {r['model']} | {r['reference']} | {r['repaired']} | "
                     f"{r['added_errors']} | {r['repaired']-r['added_errors']:+d} |")
    lines.extend(['', '每行对应1440条逻辑预测＝480次物理访问×3seed。'
        '净修复反映accuracy的配对变化，宏F1还取决于错误落入哪些类别，两者不能互相替代。'
        '例如单协议URL的P相对SUP净修复11条，但宏F1仍低约0.12pp。', '',
        'URL任务中，P单协议1169条错误有769条预测到了同域名的其他URL；共享1172条错误有808条属于同域名内混淆。'
        '分别约65.8%和68.9%，支持“同域页面区分仍是主要困难之一”。这还不足以证明任何表示的信息理论上限。', '',
        '## 7. 训练有效性、过拟合与概率质量', '',
        '### 7.1 模块确实训练了', '',
        '| 任务 | 组织方式 | 臂 | 阶段一目标 初→终 | 后训练CE 初→终 | 全参数后训练端点数 |',
        '|---|---|---|---|---|---:|'])
    for r in diagnostics['training']:
        lines.append(f"| {r['task']} | {r['model']} | {r['arm']} | {r['stage1_initial']:.3f}→"
                     f"{r['stage1_final']:.3f} | {r['task_CE_initial']:.3f}→{r['task_CE_final']:.3f} | "
                     f"{r['stage2_post_changed']}/{r['endpoints']} |")
    lines.extend(['', 'Post-SUP阶段一是CE，其余三臂是对比损失，跨目标的数值大小不能直接比较。'
        '全部480个最终模型的post编码器及分类头都有非零后训练参数变化。'
        'P相对G有更低的训练对比损失，但没有一致的最终分类优势；训练对比目标改善不能代替未见访问任务收益。', '',
        '### 7.2 当前正则和候选选择', '',
        '| 任务 | 组织方式 | 臂 | 选择计数 |', '|---|---|---|---|'])
    for task, mode in (('DOM', 'single'), ('DOM', 'pooled'), ('URL', 'single'), ('URL', 'pooled')):
        for arm in c.ARMS:
            ids = [values[arm]['id'] for rid, values in selection.items() if
                   '-'+task+'-' in rid and (('pooled' in rid) == (mode == 'pooled'))]
            lines.append(f"| {task} | {mode} | {arm} | "+', '.join(f'{k}:{v}' for k,v in sorted(Counter(ids).items()))+' |')
    lines.extend(['', 'URL全部80个角色×臂选择都为C1，即lr=0.0003、gamma=0.001。'
        '这说明在既定四候选库中，低学习率/较强正则普遍更合适；不能据此推定扩大正则网格一定改善结果。'
        '本次没有依据外层分数追加候选或更换终态。', '',
        '单协议URL的Post-SUP最终训练CE约0.407，而测试CE为16.201；P分别约0.878和7.448。'
        'URL类别等权与访问等权一致，因此这个训练—测试差距不是类别加权差异造成的。'
        '它体现当前有限样本和表示下很强的泛化/概率问题。训练目标下降和数值验收通过并不能消除该问题。', '',
        '### 7.3 F1较高的模型不一定概率更好', '',
        '| 任务 | 组织方式 | 臂 | 错误数 | 错误中置信度≥0.99 | 错误平均置信度 | 单条最大CE |',
        '|---|---|---|---:|---:|---:|---:|'])
    for r in diagnostics['confidence']:
        lines.append(f"| {r['task']} | {r['model']} | {r['arm']} | {r['errors']} | "
                     f"{r['wrong_confident_99']} | {r['wrong_mean_confidence']:.3f} | {r['maximum_CE']:.2f} |")
    lines.extend(['', '共享域名Post-SUP的F1最高，但CE=0.9502，高于P的0.7058和Post-PT的0.6999；'
        '其≥99%置信度的错误28条，P和Post-PT各9条。单协议URL的相应计数是Post-SUP170、P58、Post-PT56。'
        '这些实际有限概率的结果解释了“类别决策略好、CE/Brier却更差”的并存。'
        '没有发现由NaN、概率裁剪或评分失败导致的大CE。'
        'P的概率表现较充分监督更稳，但普通post预训练也表现类似，不能单独归因于真实配对。', '',
        '## 8. 审计范围与结论边界', '',
        '- 完整收据为`passed=true/full-complete`，模型、预测、标签屏障按顺序执行；未见本轮停止记录。',
        '- 独立只读审计核验4,934个文件哈希、12对本轮源码快照及9个旧Stage1源码依赖，全部通过。'
        '模型屏障为事件61381，40份post读取为61382–61421，预测屏障为61422，40份标签读取为61423–61462。',
        '- 全模型、选择和读取日志可重放。没有外层测试pre或内层验证pre数值进入相应拟合接口。',
        '- 纯post臂的数值任务输入仅为post；共同checkpoint容器含未使用的训练pre尺度字段。'
        '训练job对Post-SUP/PT设置xaux=xpost，测试只消费inference及post尺度。该包装字段不构成发现的数值依赖。',
        '- 23,040条预测和2400条训练管线不是独立样本量；底层仍为480访问、30URL、四轮采集。',
        '- 本轮按已知URL重复留出；域名结果不能推广为“未知URL属于哪个域名”或未见域名开放集。',
        '- 共享多协议模型训练样本由90增加到360；共享优势同时包含更多训练访问，不能独立归因于协议混合。',
        '- 尚无A→B后训练、未见协议、外部日期、无索引在线分段或所有六协议的对应结论。',
        '- 三seed范围不是统计显著性区间。本次没有据此宣称普适配对优势或配对方法整体无效。', '',
        '## 9. 对下一步的建议', '',
        '首先将本轮固定为W6任务的完整基准，不从这些局部点差直接挑选协议、seed或重新搜索对比权重。'
        '本轮已按计划完成“全参数后训练”，因此继续只解除冻结没有新的方法差别。', '',
        '优先按原计划第12节认证更丰富的同侧表示，例如Z167或记录/独立时间序列。'
        '对URL30和域名5重建同输入的Post-LR、Post-SUP、Post-PT、P、G完整对照；'
        '这样才能区分W6汇总信息限制与配对目标不契合。更换输入是一项独立新实验，不覆盖当前结果。', '',
        '若要测试“未知URL属于哪个已知域名”，先沿用已有整URL别名留出规则建立同表示强post基线，'
        '再进行配对比较。A→B则按源配对预训练、仅目标post后训练的单独合同执行，保持同容量和同目标侧预算。'
        '这些后续实验尚未启动。', '',
        '## 10. 可复现产物', '',
        '- [本轮原始自动报告](../../outputs/proxytracer-stage2/run-01/full/a01/evaluation/report.md)',
        '- [完整指标、逐seed/协议/轮次、混淆矩阵、错误翻转](../../outputs/proxytracer-stage2/run-01/full/a01/evaluation/summary.json)',
        '- [只读诊断表](../../outputs/proxytracer-stage2/run-01/analysis/a01/diagnostics.json)',
        '- [完整轮完成收据](../../outputs/proxytracer-stage2/run-01/full/a01/complete.json)',
        '- [独立只读审计收据](../../outputs/proxytracer-stage2/run-01/full/a01/analysis/independent-audit-a01.json)',
        '- [训练与评价实现](../../eval/proxytracer_stage2/)',
        '- [诊断生成代码](../../eval/proxytracer_stage2/analyze_results.py)',
        '- [本报告渲染代码](../../eval/proxytracer_stage2/render_analysis_report.py)',
        '- [原实施计划](../../plan/ProxyTracer-stage2-model-performance-plan-20261111.md)', '',
        '正式封存结果保持不变；新增诊断只读取完成后的元数据与预测，没有重新训练、重新推理或回写模型选择。'])
    target = c.DOC/'complete-results-analysis-20261111.md'
    c.require(not target.exists(), 'new analysis report required')
    from eval.proxytracer_stage1.run import atomic
    atomic(target, ('\n'.join(lines)+'\n').encode('utf-8'))
    print(c.desc(target))


if __name__ == '__main__':
    render()
