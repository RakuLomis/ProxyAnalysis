"""Reproduce figures and the B1-A outer-results review from frozen metadata."""

from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from . import common as c


def render():
    home = c.OUT/'full/a01'
    completed = c.read(home/'complete.json')
    c.require(completed['passed'] and completed['stage'] == 'full-complete', 'finished statistical experiment')
    summary = c.read(completed['evaluation']['summary'])
    choices = c.read(completed['selection'])
    contract = c.read(completed['contract'])
    audit_path=c.OUT/'reviews/completion-audit-20261112-a01.json'
    audit=c.read(audit_path)
    diagnostics_path=c.OUT/'reviews/complete-a01/diagnostics/confidence-and-selection.json'
    diagnostics=c.read(diagnostics_path)
    c.require(audit['passed'] and diagnostics['passed'] and
              audit['source_complete']==diagnostics['source_complete']==c.desc(home/'complete.json'),
              'independent completed-source audit and diagnostic agreement')
    figures = c.DOC/'figures'
    figures.mkdir(parents=True, exist_ok=True)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    ordered = [('W6-log','Post-LR'),('W6-log','Post-SUP'),('STAT178','Post-LR'),
               ('STAT178','Post-SUP'),('STAT178','Post-PT'),('STAT178','ProxyTracer-G'),('STAT178','ProxyTracer-P')]
    colors = ['#c5c9ce','#a6b5c6','#687482','#45698b','#7b9dbb','#b79872','#287c72']
    fig, axes = plt.subplots(2,2,figsize=(11,8),constrained_layout=True)
    for ax,(task,mode) in zip(axes.flat,(('DOM','single'),('DOM','pooled'),('URL','single'),('URL','pooled')),strict=True):
        lookup = {(r['representation'],r['arm']):r for r in summary['overall']
                  if (r['task'],r['model']) == (task,mode)}
        values = [100*lookup[key]['macro_F1'] for key in ordered]
        labels = [f'{"W6" if rep == "W6-log" else "STAT"}: {arm.replace("Post-", "").replace("ProxyTracer-", "")}'
                  for rep,arm in ordered]
        bars=ax.barh(labels,values,color=colors)
        for i,(bar,value,key) in enumerate(zip(bars,values,ordered,strict=True)):
            ax.text(value+.35,bar.get_y()+bar.get_height()/2,f'{value:.2f}',va='center',fontsize=9)
            row=lookup[key]
            if not row['fixed_reference']:
                ax.errorbar(value,i,xerr=[[value-100*row['macro_F1_min']],
                                          [100*row['macro_F1_max']-value]],color='#222',capsize=2)
        ax.invert_yaxis(); ax.set_xlim(0,94 if task=='DOM' else 28)
        ax.set_title(f'{"Domain 5" if task=="DOM" else "URL 30"} / {mode}')
        ax.set_xlabel('Macro F1 (%)');ax.grid(axis='x',alpha=.2);ax.set_axisbelow(True)
    fig.suptitle('B1-A outer evaluation: neural 3-seed mean; whiskers = seed range (not CI)')
    chart=figures/'B1-A-outer-F1.png'
    fig.savefig(chart,dpi=180);fig.savefig(chart.with_suffix('.pdf'));plt.close(fig)

    lines=['# ProxyTracer-B1-A：完整统计性能实验与结果分析','',
        '报告日期：2026-11-12。实验于2026-11-11晚完成；本文件分析最终外层结果，区别于此前内层进度预览。','',
        '## 1. 主要结论','',
        '**丰富统计改善了域名识别；真配在单协议域名任务取得局部、三seed方向一致的增益。'
        'URL30仍然偏弱，配对优势没有推广为所有任务与协议组织方式下的一致优势。**'
        '本报告的正向或负向比较均为预登记内部验证的实测点差，未追加统计显著性检验。','',
        '最强共享域名模型是纯post的STAT178-LR，宏F1为80.31%；最强单协议域名神经模型为真配P，77.91%。'
        '共享URL最高仍为STAT178-LR的21.09%。本轮没有训练序列B1-B。','',
        '## 2. 数据、标签和评价对象','',
        '| 项目 | 固定设置 |','|---|---|',
        '| 物理访问 | 480＝4部署×30规范URL×4重复 |',
        '| 部署 | SS、VLESS、Trojan、VMess |',
        '| 任务 | URL30；域名5，均为已知标签的新访问识别 |',
        '| 域名 | Bing、MDN、GitHub、Wikipedia、YouTube |',
        '| 外层角色 | 两任务×（四单部署＋一个共享模型）×四重复留出＝40 |',
        '| 单协议外层 | 90训练／30测试；每URL只有3次训练访问 |',
        '| 共享外层 | 360训练／120测试，四部署同步留出相同重复 |',
        '| 内层 | 剩余三重复轮换；单协议60/30，共享240/120 |',
        '| 当前观测范围 | 同一份本侧W事件和共同ready到browser_quiescent窗口 |','',
        '一个父访问的两侧、所有内部对象和派生数据随其整体划分。训练可使用同URL的其他独立访问，'
        '符合当前闭集目标。模型数值输入不含URL、域名、IP、端口、SNI、协议身份、绝对时间或文件路径。'
        'URL身份在训练期用于平衡batch与对比负例规则，各臂共享该分组权限。','',
        'W事件保留正载荷传输数据报及TCP重复传输，不含纯ACK；不是唯一新字节口径。'
        '当前五域名/30URL是已认证共同队列，不代表原始64URL或全部六协议均已纳入。','',
        '## 3. 表示与模型','',
        '### 3.1 两个同范围输入','',
        '- W6-log：上/下行载荷字节、正载荷包数及全访问方向段，六量各做一次log1p。',
        '- STAT178：总量/方向18、包长摘要30、IAT摘要30、固定直方图48、方向段结构36、累计到达形状16维。'
        '108维作一次log1p，70维比例/熵/直方图保留原值。','',
        '二者来自同侧、同窗口、同成员事件，避免同时改变连接范围。时间用整数纳秒先作差；'
        '派生统计由本项目计算。训练尺度只由当前拟合成员产生：常量维尺度1，其余标准差下限0.001。'
        '没有测试重标准化或依据测试极值裁剪。','',
        'STAT178包含分布和部分时间摘要，但没有直接编码完整事件顺序。其R为全访问排序的方向段，'
        '不等于逐flow FR汇聚。W的union实体没有被当成精确flow。','',
        '### 3.2 神经与线性学习器','',
        '`E_post: d→128→64`，两层ReLU；`logits=W_x x+V E_post(x)+c`。'
        'W6-log推理参数为域名9507/URL11282；STAT178为32383/38458。全部从固定seed初始化，V非零。'
        '后训练更新编码器、直接统计支路和分类头。','',
        '对比预训练另有独立辅助编码器和64→64→64方向预测器：'
        '`q=normalize(E_aux+D(E_aux))`，`k=normalize(E_post)`；温度0.2，双向单正例目标。'
        '同URL其他访问不当作负例。推理只保留post编码器和分类头，辅助资产单独保存。','',
        'LR在相同训练尺度上求解类别等权CE＋lambda×权重平方和，bias不罚；'
        'CUDA float64，保留原坐标驻点和目标/梯度重放验收。它是实际新拟合的强post参照。','',
        '## 4. 训练、选择与完整流程','',
        '| 臂 | 日程 | 固定选择快照 |','|---|---|---|',
        '| Post-SUP | 最多2400次post标签CE；跨1200步重置Adam | 总监督120/720/2400 |',
        '| Post-PT | 1200次post双视图，再最多1200次CE | 后训练120/360/1200 |',
        '| P | 1200次同次pre/post，再相同CE | 后训练120/360/1200 |',
        '| G | 同URL同部署跨重复循环对应，再相同CE | 后训练120/360/1200 |','',
        '神经六配方为lr∈{3e-4,1e-3}、gamma∈{1e-4,1e-3,1e-2}；每配方三个快照，共18个选择点。'
        '逻辑batch30，每URL一个访问；日程完成整数epoch。各臂相同最大更新预算和选择机会，'
        '选定的实际监督/对比更新次数单独记录。Adam betas=(.9,.999)、eps=1e-8、梯度限幅5，'
        '神经L2为gamma/2乘权重平方和，bias不罚。','',
        '三内折OOF合并后，以部署等权宏F1选择，平局依次用CE、较强正则、较少步数、较低学习率与编号。'
        '选择seed20261112，最终seed20261113/14/15。LR从五个lambda选择，每角色最终只拟合一次，'
        '不复制为三个seed。验证/test pre不进入对应拟合接口。','',
        '执行步骤：数据及字段认证→合成/CUDA工程→复用40神经＋40LR先导→完成全部内层候选→'
        '全部选择封存→600神经＋80LR最终拟合→全部680模型封存→32640条无标签预测封存→标签评分。','',
        '完整计数为3600神经内层、1200LR内层、600最终神经、80最终LR，共5480物理拟合；'
        '80个先导复用，完整续跑新增5400。多个快照不重复计为物理拟合。','',
        '## 5. 最终外层结果','',
        '神经表值为三个seed指标均值，范围是seed最小至最大；LR为固定端点。'
        '每seed先在部署内合并四个外折混淆矩阵，再对四部署等权。'
        'CE使用封存logits的未裁剪负log_softmax，Brier为多类平方误差之和。','',
        '![完整外层F1对照](figures/B1-A-outer-F1.png)','',
        '| 任务 | 组织 | 输入 | 方法 | 宏F1 | seed范围 | Accuracy | CE↓ | Brier↓ |',
        '|---|---|---|---|---:|---|---:|---:|---:|']
    for task,mode in (('DOM','single'),('DOM','pooled'),('URL','single'),('URL','pooled')):
        table={(r['representation'],r['arm']):r for r in summary['overall'] if (r['task'],r['model'])==(task,mode)}
        for rep,arm in ordered:
            r=table[rep,arm]
            spread='固定端点' if r['fixed_reference'] else f"{r['macro_F1_min']:.2%}–{r['macro_F1_max']:.2%}"
            lines.append(f"| {task} | {mode} | {rep} | {arm} | {r['macro_F1']:.2%} | {spread} | "
                         f"{r['accuracy']:.2%} | {r['CE']:.4f} | {r['Brier']:.4f} |")
    lines.extend(['','### 5.1 同学习程序的输入增量','',
        '| 任务 | 组织 | 程序 | STAT178减W6-log宏F1/pp |','|---|---|---|---:|'])
    for r in summary['input_comparisons']:
        lines.append(f"| {r['task']} | {r['model']} | {r['arm']} | {100*r['macro_F1']:+.3f} |")
    lines.extend(['','两种学习器都从丰富统计受益，域名尤为明显。共享域名LR从61.82%提高到80.31%。'
        '因此旧W6输入确实限制了当前学习程序的识别能力。与此同时，简单LR在共享域名和两种URL组织中高于全部神经臂；'
        '目前没有依据把剩余问题唯一归为网络容量太小。','',
        '### 5.2 真配相对同结构控制','',
        '| 任务 | 组织 | P减参照 | F1差/pp | 三seed差值范围/pp |','|---|---|---|---:|---|'])
    for r in summary['primary_contrasts']:
        lines.append(f"| {r['task']} | {r['model']} | {r['reference']} | {100*r['macro_F1']:+.3f} | "
                     f"[{100*r['macro_F1_min']:+.3f},{100*r['macro_F1_max']:+.3f}] |")
    lines.extend(['','**单协议域名是本轮可保留的配对局部正结果。**P相对监督、post预训练、循环G分别为'
        '+1.45、+1.99、+2.14pp，三个seed的匹配差值都为正。P的CE和Brier也低于这三个参照。'
        '相对强线性post参照，P仅高约0.46pp；该小点差没有正式区间支持。','',
        '共享域名中P未超过G或LR；单协议URL的P均值低于三个神经控制；共享URL的P高于post预训练，'
        '但未超过监督或LR。结果支持具体场景中的用途，不支持普遍的“配对一定更好”。','',
        '## 6. 部署分项与错误翻转','',
        '| 任务 | 组织 | 部署 | STAT-LR | STAT-SUP | STAT-PT | P | G |','|---|---|---|---:|---:|---:|---:|---:|'])
    for task,mode in (('DOM','single'),('DOM','pooled'),('URL','single'),('URL','pooled')):
        for protocol in ('shadowsocks','vless','trojan','vmess'):
            rows={r['arm']:r for r in summary['deployment'] if
                  (r['task'],r['model'],r['protocol'],r['representation'])==(task,mode,protocol,'STAT178')}
            lines.append('| '+' | '.join([task,mode,protocol]+[f"{rows[a]['macro_F1']:.2%}"
                         for a in ('Post-LR','Post-SUP','Post-PT','ProxyTracer-P','ProxyTracer-G')])+' |')
    lines.extend(['','单协议域名P相对监督主要由VLESS约+3.95pp、Trojan约+0.87pp和VMess约+1.36pp贡献，'
        'SS约−0.38pp。三seed方向一致不意味着所有部署方向一致。'
        '单个部署×留出重复的P宏F1仍可从54.91%至90.69%变化；每格只有30个测试访问。','',
        '| 任务 | 组织 | P相对参照 | 修复 | 新增错误 | 净修复 |','|---|---|---|---:|---:|---:|'])
    flips=defaultdict(lambda:defaultdict(int))
    for r in summary['flips_by_seed']:
        for field in ('repaired','added_errors'):
            flips[r['task'],r['model'],r['reference']][field]+=r[field]
    for (task,mode,ref),r in sorted(flips.items()):
        lines.append(f"| {task} | {mode} | {ref} | {r['repaired']} | {r['added_errors']} | "
                     f"{r['repaired']-r['added_errors']:+d} |")
    lines.extend(['','每个单元为480物理访问×3seed的1440条逻辑预测。修复/新增计数反映accuracy变化，'
        '不是独立样本数，也不直接等于宏F1变化。','',
        '### 6.1 域名类别分项','',
        '| 组织 | 域名 | STAT-LR | STAT-SUP | STAT-PT | P | G |','|---|---|---:|---:|---:|---:|---:|'])
    perclass=defaultdict(list)
    for row in summary['deployment_by_seed']:
        if row['task']=='DOM' and row['representation']=='STAT178':
            for value in row['by_class']:
                perclass[row['model'],row['arm'],value['label']].append(value['F1'])
    for mode in ('single','pooled'):
        for label in ('bing.com','developer.mozilla.org','github.com','wikipedia.org','youtube.com'):
            lines.append('| '+' | '.join([mode,label]+[f"{np.mean(perclass[mode,arm,label]):.2%}"
                         for arm in ('Post-LR','Post-SUP','Post-PT','ProxyTracer-P','ProxyTracer-G')])+' |')
    lines.extend(['','单协议域名P相对监督主要改善MDN（约+6.11pp）和Wikipedia（约+1.19pp）；'
        'GitHub及YouTube的点差略负。类别表是各部署/seed的类别F1均值，LR没有seed复制。','',
        '## 7. 从内层预览到最终外层','',
        '此前进度报告中，单协议URL的P在STAT178四臂中内层选择得分最高（18.53%），'
        '外层却降至15.87%，低于三个匹配神经控制。共享域名内层P约79.60%，外层79.00%。','',
        '这再次说明内层选择分数不能当作最终性能。两阶段还存在最终seed不同、训练访问由每URL两次增到三次、'
        '留出重复不同及汇总口径不同，不能把所有差距唯一归为选择过拟合。'
        '完整流程没有根据预览改候选或只运行有利角色。','',
        '## 8. 概率质量与基础性能的剩余问题','',
        '共享域名LR的F1最高，但CE=1.4482，高于P的0.8116和G的0.7168。'
        '共享URL的LR虽然F1最高21.09%，CE仍为5.2832；G的F1仅18.84%，CE却为3.0026。'
        '分类边界、概率分配和错误自信程度需要分别评价。','',
        '单协议URL的P在F1、CE和Brier上都没有超过匹配神经控制。'
        '同域名页面仅靠这些访问统计仍难区分；本轮尚未编码完整事件顺序，不能据此裁决序列结构的用途。'
        '每URL仅三次训练访问仍是所有新架构需要面对的支持量限制。','',
        '### 8.1 同域名内部仍难区分具体页面','',
        'P单协议URL的1195条逻辑错误中851条预测为同域名的另一个URL（71.21%）；'
        '共享模型为820/1134（72.31%）。共享LR为278/374（74.33%）。'
        '将URL预测仅按域名归属折叠后，P的域名正确比例约76.11%／78.19%，但精确URL正确仅17.01%／21.25%。'
        '这是一种错误定位，不是用域名oracle训练新分类器。','',
        '### 8.2 错误置信度与风险尾部','',
        '| 任务 | 组织 | 方法 | 逻辑预测数 | 错误数 | 错误且置信度≥99%占全部预测 | 错误平均置信度 | 最大单条CE |',
        '|---|---|---|---:|---:|---:|---:|---:|'])
    for r in diagnostics['confidence']:
        if r['representation']=='STAT178':
            lines.append(f"| {r['task']} | {r['model']} | {r['arm']} | {r['logical_rows']} | {r['errors']} | "
                         f"{r['wrong_confident_99']/r['logical_rows']:.2%} | {r['wrong_mean_confidence']:.3f} | "
                         f"{r['maximum_CE']:.2f} |")
    lines.extend(['','LR每格480预测，神经模型每格1440（含三seed），因此比较高置信错误比例而非混用绝对次数。'
        '共享域名LR最高1%的5条记录贡献33.96%总CE，最高10%贡献89.31%。'
        '全部真类概率均为有限正值，本轮大CE并非概率下溢或截断伪影。','',
        '单协议URL的P在16个角色中10个选择gamma=1e-4，监督和G各2个；'
        'P的错误平均置信度也较高。它是可以保留的相关线索，不能据此跳到“加强正则一定修复”的结论。','',
        '## 9. 选择日程、计算与预算','',
        '| 输入 | 方法 | 选中快照计数 | 正则计数 |','|---|---|---|---|'])
    for rep,arm in ordered:
        if arm=='Post-LR':
            rows=[r for r in choices['linear'] if r['representation']==rep]
            snap='固定凸求解'
            reg=Counter(r['lambda_x'] for r in rows)
        else:
            rows=[r for r in choices['neural'] if r['representation']==rep and r['arm']==arm]
            snap=', '.join(f'{k}:{v}' for k,v in sorted(Counter(r['step'] for r in rows).items()))
            reg=Counter(r['gamma'] for r in rows)
        lines.append(f"| {rep} | {arm} | {snap} | "+', '.join(f'{k}:{v}' for k,v in sorted(reg.items()))+' |')
    wall=completed['activity_seconds']-contract['inherited_seconds']
    lines.extend(['',f"运行封存累计活动{completed['activity_seconds']/3600:.3f}小时（约3小时41分钟），"
        f"其中本次完整续跑{wall/3600:.3f}小时（约2小时58分钟）。硬上限15小时、预计门12小时；正常完成。",'',
        f"GPU平均利用率{completed['gpu']['mean_utilization_percent']:.2f}%、峰100%；PyTorch峰值分配"
        f"{completed['gpu']['peak_allocated_MiB']:.1f}MiB，设备观测峰值{completed['gpu']['max_observed_memory_MiB']:.0f}MiB。"
        '单模型CUDA Graph通过完整轨迹重放；四并发未通过的记录保留，没有改变数值门。','',
        '上述活动为完成收据中的工程/运行计时；本次完成后的只读报告复核不回写原训练计时。','',
        '## 10. 结论边界与后续','',
        '- 这是完整外层评价，已完成680模型和32640预测的封存顺序；不是仅源内先导。',
        f"- 独立只读核验通过：{audit['checked_files']}个文件哈希、{audit['source_snapshot_pairs']}对源码快照、"
        f"{audit['inner_validation_prediction_rows_schema_checked']}条内层验证记录schema和86522条访问事件。"
        '模型屏障86401→80份post→预测屏障86482→40份标签，顺序一致。',
        '- 当前对比保持同W事件范围，纯post任务与推理资产没有pre尺度或pre数值输入。',
        '- 32640预测、多个seed和5480拟合不是独立样本量；底层仍是480访问、30URL、四轮。',
        '- 三seed范围不是置信区间。本轮未追加正式显著性检验或把不同外折当作独立样本。',
        '- 本轮闭集新访问允许训练见过同URL；未知URL归属域名、A→B迁移和外部批次未在这里完成。',
        '- 旧W6-raw与新W6-log的网络、初始化及训练政策不同，历史跨程序点差不归因于单个尺度变换。',
        '- 新结果没有使用MoE、傅里叶生成器或GAN，不能据此评价它们的普遍价值。','',
        '建议将B1-A统计分支结项，保留STAT178-LR作为强post统计参照，以及P的单协议域名局部正向结果。'
        '下一项直接对应既定B1-B：相同事件与划分下，用完整方向/包长/时间序列和统计融合，'
        '同步检验强post、post预训练、P、G。它回答顺序结构的用途，不预设配对必胜。'
        '序列分支当前尚未启动，工程先导及完整预算仍需按其计划分别确认。','',
        '## 11. 可复现产物','',
        '- [原自动外层报告](../../outputs/proxytracer-baseline/run-01/stat/full/a01/evaluation/report.md)',
        '- [完整指标、混淆矩阵、逐协议/seed/轮次及错误翻转](../../outputs/proxytracer-baseline/run-01/stat/full/a01/evaluation/summary.json)',
        '- [完整运行收据](../../outputs/proxytracer-baseline/run-01/stat/full/a01/complete.json)',
        '- [独立完成核验](../../outputs/proxytracer-baseline/run-01/stat/reviews/completion-audit-20261112-a01.json)',
        '- [置信度和选择诊断](../../outputs/proxytracer-baseline/run-01/stat/reviews/complete-a01/diagnostics/confidence-and-selection.json)',
        '- [全部无标签预测封存](../../outputs/proxytracer-baseline/run-01/stat/full/a01/evaluation/predictions-complete.json)',
        '- [内层阶段预览](B1-A-interim-analysis-20261111.md)',
        '- [实施计划](../../plan/ProxyTracer-B1-rich-input-performance-plan-20261111.md)',
        '- [报告与绘图代码](../../eval/proxytracer_baseline/render_complete_report.py)',''])
    target=c.DOC/'B1-A-complete-results-analysis-20261112.md'
    c.require(not target.exists(),'new final review report')
    c.first.atomic(target,('\n'.join(lines)+'\n').encode('utf-8'))
    receipt=c.put(c.OUT/'reviews/complete-report-a01.json',dict(passed=True,
        completed=c.desc(home/'complete.json'),summary=completed['evaluation']['summary'],
        independent_audit=c.desc(audit_path),diagnostics=c.desc(diagnostics_path),
        report=c.desc(target),figure=c.desc(chart),source=c.desc(Path(__file__).resolve()),
        training_runs=0,inference_runs=0,raw_feature_reads=0))
    print(receipt)


if __name__=='__main__':
    render()
