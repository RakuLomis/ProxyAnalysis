"""Create MPD1 design/configuration/steps/results reports from frozen results.

No result is filled in ahead of execution.  All numeric tables and conclusions
below are derived from the new statistics receipt, never from historical H
feature packages or a new fit.  Figures use the same saved tables.
"""
if __package__:
    from .common import *
else:
    from common import *


SHORT = ['Bing search', 'MDN document', 'GitHub repository', 'Wikipedia article',
         'YouTube search', 'YouTube video']


def _table(frame, decimals=4):
    def cell(value):
        if isinstance(value, (float, np.floating)):
            return f'{value:.{decimals}f}' if np.isfinite(value) else '未定义'
        return str(value).replace('|', '\\|').replace('\n', ' ')
    rows = ['| ' + ' | '.join(map(str, frame.columns)) + ' |',
            '| ' + ' | '.join(['---'] * len(frame.columns)) + ' |']
    rows.extend('| ' + ' | '.join(cell(v) for v in row) + ' |'
                for row in frame.itertuples(index=False, name=None))
    return '\n'.join(rows) + '\n'


def _metric_table(frame):
    cols = [c for c in ['target', 'arm', 'F1_U', 'F1_C', 'F1_all', 'CE_U', 'CE_C',
                         'CE', 'Brier_U', 'Brier_C', 'worst_deployment_F1_U'] if c in frame]
    table = frame[cols].copy()
    for c in ['F1_U', 'F1_C', 'F1_all', 'worst_deployment_F1_U']:
        if c in table:
            table[c] *= 100
            table = table.rename(columns={c: c + ' (%)'})
    return table


def _read_optional(paths):
    for p in paths:
        p = OUT / p
        if p.exists():
            return read(p), p
    return None, None


def figures(pooled, primary, crossings):
    """Static scientific plots; plotting is not an additional model selection."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    figroot = DOC / 'figures'
    figroot.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'axes.spines.top': False, 'axes.spines.right': False})
    generated = []
    focus = ['P-ONE', 'P-CONTENT', 'P-EMP', 'P-GAUSS', 'G-CONTENT', 'Post-CONTENT',
             'Raw-CONTENT', 'P-Matched-LR', 'S', 'L-P']
    a = pooled.set_index('arm').loc[focus]
    fig, ax = plt.subplots(figsize=(9.2, 4.6))
    xpos = np.arange(len(focus))
    ax.bar(xpos - .18, a.F1_U.to_numpy() * 100, .36, label='U macro-F1', color='#277DA1')
    ax.bar(xpos + .18, a.F1_C.to_numpy() * 100, .36, label='C macro-F1', color='#90BE6D')
    ax.set_xticks(xpos, focus, rotation=35, ha='right')
    ax.set_ylabel('Macro-F1 (%)')
    ax.set_ylim(0, 100)
    ax.legend(frameon=False)
    fig.tight_layout()
    p = figroot / 'classification-comparison.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    generated.append(p)
    fig, ax = plt.subplots(figsize=(9.0, 4.0))
    comparison = primary['comparisons']
    y = np.arange(len(comparison))[::-1]
    delta = np.array([x['delta_F1_U'] for x in comparison]) * 100
    low = np.array([x['CI_low'] for x in comparison]) * 100
    high = np.array([x['CI_high'] for x in comparison]) * 100
    ax.hlines(y, low, high, color='#277DA1', linewidth=2)
    ax.plot(delta, y, 'o', color='#D1495B')
    ax.axvline(0, color='0.35', linewidth=1, linestyle='--')
    ax.set_yticks(y, [x['candidate'] + ' - ' + x['reference'] for x in comparison])
    ax.set_xlabel('U macro-F1 difference (percentage points); 99.1667% interval')
    fig.tight_layout()
    p = figroot / 'registered-comparisons.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    generated.append(p)
    fig, ax = plt.subplots(figsize=(7.4, 4.0))
    for material, color in [('P', '#D1495B'), ('G', '#EDAE49'), ('Post', '#277DA1'), ('Raw', '#777777')]:
        arms = [material + '-' + level for level in ['ONE', 'CONTENT', 'EMP']]
        values = pooled.set_index('arm').loc[arms].F1_U.to_numpy() * 100
        ax.plot(['ONE', 'CONTENT', 'EMP'], values, marker='o', label=material, color=color)
    ax.set_ylabel('U macro-F1 (%)')
    ax.set_ylim(0, 100)
    ax.legend(frameon=False, ncol=4)
    fig.tight_layout()
    p = figroot / 'distribution-retention-levels.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    generated.append(p)
    flow = crossings.groupby('arm', sort=False)[['U_correct', 'U_to_C', 'U_to_U_error']].sum()
    focus = ['P-ONE', 'P-01', 'P-10', 'P-CONTENT', 'P-GAUSS', 'P-EMP', 'Post-CONTENT', 'S']
    fig, ax = plt.subplots(figsize=(9.0, 4.2))
    bottom = np.zeros(len(focus))
    for name, title, color in [('U_correct', 'Correct U', '#90BE6D'),
                               ('U_to_C', 'U predicted as C', '#D1495B'),
                               ('U_to_U_error', 'Wrong U class', '#EDAE49')]:
        value = flow.loc[focus, name].to_numpy(int)
        ax.bar(focus, value, bottom=bottom, label=title, color=color)
        bottom += value
    ax.tick_params(axis='x', labelrotation=30)
    ax.set_ylabel('Roleized U predictions (480 per method)')
    ax.legend(frameon=False, loc='upper center', bbox_to_anchor=(.5, 1.15), ncol=3)
    fig.tight_layout()
    p = figroot / 'U-error-flow.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    generated.append(p)
    return generated


def _status_text(primary):
    lines = []
    for item in primary['comparisons']:
        pair = item['candidate'] + ' − ' + item['reference']
        if item['positive_increment']:
            status = '预登记区间全部高于零，支持该项增量'
        elif item['negative_increment']:
            status = '预登记区间全部低于零，显示该项退化'
        else:
            status = '预登记区间跨零，未建立可靠方向；不等于等效'
        lines.append('- ' + pair + '：' + status + '。')
    return '\n'.join(lines)


def run():
    root = OUT / 'statistics'
    receipt = sealed(root / 'complete.json')
    require(receipt['rows'] == 47520 and receipt['logical_endpoints'] == 1980,
            'Report requires complete MPD1 matrix')
    verify_path = OUT / 'verification/statistics-complete.json'
    require(verify_path.exists() and read(verify_path)['passed'], 'Report requires independent statistics replay')
    pooled = pd.read_parquet(root / 'pooled.parquet')
    deployment = pd.read_parquet(root / 'deployment.parquet')
    masks = pd.read_parquet(root / 'deployment-mask.parquet')
    business = pd.read_parquet(root / 'business-U.parquet')
    classes = pd.read_parquet(root / 'classes.parquet')
    confusion = pd.read_parquet(root / 'confusion.parquet')
    crossings = pd.read_parquet(root / 'C-U-crossings.parquet')
    flips = pd.read_parquet(root / 'error-flips.parquet')
    randtable = pd.read_parquet(root / 'random-seed-summary.parquet')
    primary, gap, costs = [read(root / p) for p in ['primary.json', 'gap-recovery.json', 'C-cost.json']]
    random = read(root / 'random-policy.json')
    ledger = read(OUT / 'cost-ledger.json') if (OUT / 'cost-ledger.json').exists() else {}
    engineering, engineering_path = _read_optional(['engineering/acceptance.json',
        'engineering/engineering-acceptance.json', 'engineering/complete.json', 'pilot/engineering-acceptance.json'])
    rff, rff_path = _read_optional(['rff-source/complete.json', 'rff-source/summary.json'])
    files = figures(pooled, primary, crossings)
    docs = []
    core = pooled.set_index('arm').loc[ARMS[:21]].reset_index()
    sensitivity = pooled.set_index('arm').loc[ARMS[21:]].reset_index()
    comparisons = pd.DataFrame(primary['comparisons'])
    for c in ['delta_F1_U', 'CI_low', 'CI_high']:
        comparisons[c] *= 100
    comparisons = comparisons.rename(columns={'delta_F1_U': 'delta_F1_U (pp)',
                                               'CI_low': 'CI_low (pp)', 'CI_high': 'CI_high (pp)'})
    crossings_total = crossings.groupby('arm', sort=False)[['U_correct', 'U_to_C', 'U_to_U_error',
                                                           'C_correct', 'C_to_U', 'C_to_C_error']].sum().reset_index()
    flip_summary = flips.groupby(['candidate', 'reference', 'is_U'], sort=False)[
        ['repaired', 'added_error', 'changed']].sum().reset_index()
    flip_summary['net_correct'] = flip_summary.repaired - flip_summary.added_error
    costrows = []
    for item in costs['arms']:
        costrows.append(dict(arm=item['arm'], overall_C_cost_pp=item['overall_C_F1_cost'] * 100,
                             **{p + '_cost_pp': item['deployment_C_cost'][p] * 100 for p in PROTOCOLS},
                             passed=item['passed']))
    ptable = pooled.set_index('arm')
    current = ptable.loc['P-CONTENT']
    baseline = ptable.loc['P-ONE']
    gapstr = '未定义' if gap['ratio'] is None else f"{100 * gap['ratio']:.4f}%"
    body = '# MPD1 多原型与分布保留：完整实验报告\n\n'
    body += ('本报告依据本轮封存预测与独立统计重放生成；旧 PTP1/CC1 结果、生成器和校准均保持不变。'
             '没有通过 H 选择带宽、随机种子或替换主候选。\n\n')
    body += '## 1. 总体结果与预登记问题\n\n'
    body += (f"预定主候选 P-CONTENT 的 U-F1 为 **{current.F1_U * 100:.4f}%**，"
             f"P-ONE 为 {baseline.F1_U * 100:.4f}%，差 {100 * (current.F1_U - baseline.F1_U):+.4f} 个百分点。"
             f"相对 Post-ONE 的描述性性能缺口回收为 **{gapstr}**；此量不截断，不是信息恢复率或因果贡献率。\n\n")
    body += _status_text(primary) + '\n\n'
    body += ('正式判断分开回答：保留局部结构是否修复旧单中心、修复是否来自 U 分支、是否超出同矩高斯解释、'
             '是否超过同读出 post、是否超过匿名组级控制，以及是否超过强 post。六项不要求同时通过才承认某一项发现。\n\n')
    body += '## 2. 数据、资源权限与实验单位\n\n'
    body += ('沿用四 TCP 部署 SS/VLESS/Trojan/VMess、六业务、30 个全局内容、每内容每部署四次访问，共 480 次不同访问。'
             '五个内容外折×四目标部署×三遮蔽组，共 60 角色；内容、全部重复、连接和两侧整体划分。\n\n'
             '每正式角色：三源库 24 内容/288 访问提供六类；目标 C 为四类/16 内容/64 访问；'
             '目标 U 训练两侧数值禁止；H 为六个全局留出内容/24 访问，仅 post 进入冻结推理。'
             '所有模型规则封存后预测全部 H，预测封存后才读取标签。\n\n'
             '33 臂×60角色=1,980 个逻辑评分端点，47,520 条角色化预测。每方法1,440条预测仅对应480次不同访问，'
             '其中480条角色化U和960条C；生成视图、重复角色及随机种子都不是独立内容。\n\n')
    body += '## 3. 固定配置与模型定义\n\n'
    config = pd.DataFrame([
        ('表示', 'Z167-POS：H96+T11+Q60-POS，167维'),
        ('生成器与M', 'CC1 P-V/G-V冻结，每父访问8视图，认证缓存；不重新生成'),
        ('尺度/平移/共同度量', 'PTP1原角色mu/scale、材料自身delta_raw、原选gamma及Sigma_gamma'),
        ('先验与主带宽', '六类先验1/6；主h=1；h=.5/2仅预定敏感性'),
        ('主候选', 'P-CONTENT，h=1，不据EMP或敏感性结果回选'),
        ('随机控制种子', '20261024/20261025/20261026，全部报告、不做概率集成'),
        ('拟合', '0新LR/神经/生成器拟合；构造支持集和确定性评分器'),
        ('数值', 'Pytorch312、CUDA float64；精确核logsumexp，不以exp后log实现'),
        ('统计', '10,000共享业务分层内容簇bootstrap；seed20261024；六主比较各99.1666667%'),
    ], columns=['项目', '固定设置'])
    body += _table(config) + '\n'
    body += ('先在原表示单位对 U 支持加原材料平移，再按原 post 训练尺度标准化，并以原共同协方差 Cholesky 白化。'
             'C 各类为同一真实目标 C-post 支持。类内总质量为1，六类先验另加log(1/6)，不让支持点数量改变类别先验。\n\n')
    body += r"$$s_y(u)=\log(1/6)+\operatorname{logsumexp}_j[\log\pi_{yj}-\|u-z_{yj}\|^2/(2h^2)].$$" + '\n\n'
    body += ('ONE每类一个原中心；CONTENT每类四个内容条件中心，每中心1/4；EMP保留全部访问或生成视图。'
             '每个C类EMP为16点、每点1/16；P/G每个U类384点、每点1/384；Post/Raw每个U类48点、每点1/48。'
             '四材料三个层级逐类均值必须重放相同的旧中心。\n\n'
             'P-01只将U改为CONTENT，P-10只将C改为CONTENT。P-GAUSS使用CONTENT相同均值和总协方差I+B，'
             '包含类别相关logdet；它匹配CONTENT而非EMP的矩。RAND仅改变父访问分组，保持类均值、组数及源部署比例。\n\n')
    body += '## 4. 实际步骤与工程/预算记录\n\n'
    body += ('P0注册来源、权限、源码和独立命名空间；P1固定f0/G0四部署工程及预算验收，不读正式H；'
             'P2完成60角色支持及均值/矩验证；P3封存全部1,980评分端点；P4全量H-post预测封存后评分；'
             'P5统一统计与独立重放；P6独立源内RFF审计，不改正式分类器。\n\n')
    if ledger:
        body += (f"报告生成前已登记累计活动 {ledger.get('activity_seconds', 0.) / 60:.3f} 分钟，"
                 f"先导 {ledger.get('pilot_seconds', 0.) / 60:.3f} 分钟；报告本阶段收尾时间将在活动台账中另计。\n\n")
        stages = pd.DataFrame(ledger.get('stages', []))
        if len(stages):
            cols = [c for c in ['stage', 'status', 'mode', 'seconds'] if c in stages]
            body += _table(stages[cols], 3) + '\n'
    if engineering:
        body += f"工程验收记录：`{rel(engineering_path)}`。通过标志：{engineering.get('passed', '见原回执')}。\n\n"
    body += ('预算政策：先导累计1小时、全轮累计8小时、保守预计门6.4小时，失败与修复均保留。'
             '本轮不以显存占用率作为正确性或业务效力门；GPU采样只代表对应计时阶段。\n\n')
    body += '## 5. 全部21个主带宽结果\n\nF1单位为百分比；CE/Brier为原值，越低越好。\n\n'
    body += _table(_metric_table(core)) + '\n'
    body += '![主结果](figures/classification-comparison.png)\n\n'
    body += '## 6. 六项预登记主比较\n\n差值与区间单位为百分点。\n\n'
    body += _table(comparisons) + '\n![六项比较](figures/registered-comparisons.png)\n\n'
    body += ('区间由相同内容簇抽样共同计算，条件于固定模型与材料。不能将角色或种子视为新增独立样本。'
             'H已被多轮研究，本轮是同批历史数据完整内部复核，不是外部盲测。\n\n')
    body += '## 7. 保留层级、C/U二乘二与随机控制\n\n'
    body += '![保留层级](figures/distribution-retention-levels.png)\n\n'
    mechanism_arms = ['P-ONE', 'P-01', 'P-10', 'P-CONTENT', 'P-GAUSS', 'P-EMP', *random['arms']]
    body += _table(_metric_table(pooled.set_index('arm').loc[mechanism_arms].reset_index())) + '\n'
    body += ('RAND摘要先分别计算每seed统计量，再求算术平均；不是平均概率得到的集成，也不把种子当内容。'
             '下面95%区间为描述性，未纳入额外家族校正。\n\n')
    body += _table(_metric_table(randtable)) + '\n'
    body += f"RAND三seed平均U-F1描述性95%区间：[{100 * random['descriptive_95_CI'][0]:.4f}，{100 * random['descriptive_95_CI'][1]:.4f}]%。\n\n"
    body += '## 8. 部署与业务分项\n\n以下仅描述分项，不新增确认性检验。\n\n'
    focus = ['P-ONE', 'P-CONTENT', 'P-EMP', 'P-GAUSS', 'Post-CONTENT', 'G-CONTENT', 'S', 'L-P']
    body += _table(_metric_table(deployment[deployment.arm.isin(focus)])) + '\n'
    bus = business[business.arm.isin(focus)].pivot(index='label_id', columns='arm', values='F1')
    bus = bus.reindex(LABELS)[focus] * 100
    bus.index = SHORT
    body += '业务表仅使用该业务作为U的遮蔽组，不混入其作为C的成绩。\n\n'
    body += _table(bus.reset_index(names='business')) + '\n'
    body += '## 9. 错误流向与修复/新增\n\n每方法U共480、C共960条角色化预测，完整六类竞争。\n\n'
    body += _table(crossings_total[crossings_total.arm.isin(ARMS[:21])], 0) + '\n'
    body += '![U流向](figures/U-error-flow.png)\n\n'
    body += _table(flip_summary, 0) + '\n'
    body += '## 10. 预定带宽敏感性：不用于选择主候选\n\n'
    body += _table(_metric_table(sensitivity)) + '\n'
    body += ('ONE不同带宽只缩放相对分数，均匀先验下应保持argmax；其CE/Brier仍可能改变。'
             'CONTENT/EMP带宽会改变局部支持竞争，全部结果保留，不按H选择最优带宽。\n\n')
    body += '## 11. C实践代价\n\n代价为S的C-F1减当前方法；正值为损失。各值单位百分点。\n\n'
    body += _table(pd.DataFrame(costrows)) + '\n'
    body += ('总体1个百分点、各部署2个百分点是登记的实践筛查，不是统计非劣效证明；不用于事后删除实验臂。\n\n')
    body += '### 11.1 均值保持与判别位置诊断\n\n'
    invariance=pd.read_parquet(OUT/'diagnostics/mean-invariance.parquet')
    error_cols=[c for c in invariance if c.endswith('_mean_error')]
    meanchecks=pd.DataFrame([dict(check=c,maximum_relative_error=float(invariance[c].max())) for c in error_cols])
    body += _table(meanchecks,12)+'\n'
    for filename in ['decision-margin-summary.parquet','C-U-score-shift-summary.parquet','true-class-support-summary.parquet']:
        p=OUT/'diagnostics'/filename
        if p.exists():
            a=pd.read_parquet(p)
            if 'arm' in a:
                a=a[a.arm.isin(['P-ONE','P-CONTENT','P-01','P-10','P-GAUSS','P-EMP','Post-CONTENT','S'])]
            body += f'诊断表：`{filename}`。\n\n'+_table(a)+'\n'
    body += ('上述margin始终为同一评分器内部的类别竞争差；原始密度分数跨评分器的整体常数不用于比较信心。'
             'P-01的C分数保持不变仍可能改变C样本预测。更近的正确类局部中心本身不是效力证明，须结合竞争margin及错误翻转。\n\n')
    body += '## 12. RFF近似审计\n\n'
    if rff:
        body += f"独立源内审计完成记录：`{rel(rff_path)}`，通过标志 {rff.get('passed', '见回执')}。\n\n"
        p=OUT/'rff-source/summary.parquet'
        if p.exists():
            a=pd.read_parquet(p)
            cols=['response_absolute_error_mean','kernel_absolute_error_mean','negative_response_fraction',
                  'exact_response_underflow_fraction','relative_error_covered_fraction',
                  'response_argmax_agreement','complete_ranking_agreement']
            grouped=a.groupby(['level','frequency_pairs'],sort=True)[cols].mean().reset_index()
            body += '以下为全部12作用域及三seed等权平均，不选择最佳seed；相对误差另有覆盖限定。\n\n'+_table(grouped)+'\n'
            rp=DOC/'RFF-source-results.md'
            textfile(rp,'# MPD1 源内RFF全部324端点\n\n'+_table(a))
            docs.append(rp)
            body += '完整逐作用域、逐seed结果：[RFF源内附表](RFF-source-results.md)。\n\n'
    else:
        body += '本报告生成时未找到RFF完成回执；这不是RFF通过声明，最终全轮完成需核对调度器所需阶段。\n\n'
    body += ('RFF固定12个f0/i0源内作用域，仅Post材料；D=64/256/1024频率对、三表示、三seed，'
             '324诊断端点/7,776query响应，仍只有六个内容/96不同访问。仅审计核及类别响应近似，不输出正式H分类或CE/Brier。'
             '负响应、近零响应及排序差异必须保留；不静默截断后取log。\n\n')
    body += '## 13. 独立核验、边界与结项\n\n'
    verification = read(verify_path)
    body += (f"独立NumPy统计回放：{verification['passed']}；bootstrap最大差 {verification['errors']['bootstrap']:.3g}，"
             f"主区间最大差 {verification['interval_max_error']:.3g}。核验器只读已封存标注预测，不重新训练或读取H-pre。\n\n")
    body += ('均值保持证明本轮不是通过整体搬移类中心获得变化；但CONTENT相对ONE同时改变高阶形状和类内离散，'
             '只有结合GAUSS、随机组、P-01/P-10与同读出Post，才能限定局部结构的解释。四个内容中心不是已识别的真实流量峰，'
             '责任权重不是协议握手/中继状态。访问摘要之前丢失的包级信息不在本轮问题范围。\n\n'
             '每项主比较按自身区间解释，不要求六项全通过；不把从旧低基线的回升等同于超过强post，'
             '不将RFF近似失败反向当成精确核实现失败。本轮完成后冻结33臂，不自动增加专家、频率、带宽或重新调生成器。\n\n')
    body += ('完整附表： [部署×遮蔽](deployment-mask-results.md)、[逐类别](business-results.md)、'
             '[六类混淆矩阵](confusion-matrices.md)。\n')
    for name in ['complete-report.md', 'MPD1-design-steps-results-analysis-20261024.md']:
        p = DOC / name
        textfile(p, body)
        docs.append(p)
    appendices = [
        ('deployment-mask-results.md', '# MPD1 全部部署×遮蔽结果\n\nF1为比例。\n\n' + _table(masks)),
        ('business-results.md', '# MPD1 全部部署×遮蔽×业务结果\n\n逐行scope明确C或U，F1为比例。\n\n' + _table(classes)),
    ]
    cmtext = '# MPD1 六类混淆矩阵\n\n每个部署×遮蔽先合并五折；表中行是真值，列是预测。'
    cmtext += '跨部署/遮蔽汇总每方法共1,440条角色化预测，不是1,440次不同访问。\n\n'
    for arm in ARMS:
        cm = confusion[confusion.arm == arm].groupby(['true_label', 'predicted_label'])['count'].sum()
        matrix = cm.unstack('predicted_label').reindex(index=range(6), columns=range(6), fill_value=0)
        matrix.index, matrix.columns = SHORT, SHORT
        cmtext += '## ' + arm + '\n\n' + _table(matrix.reset_index(names='truth'), 0) + '\n'
    appendices.append(('confusion-matrices.md', cmtext))
    for name, bodypart in appendices:
        p = DOC / name
        textfile(p, bodypart)
        docs.append(p)
    allfiles = [*docs, *files]
    write(OUT / 'reports/complete.json', dict(passed=True, report=rel(docs[0]),
        rows=47520, logical_endpoints=1980, prediction_statistics_complete_sha256=sha(root / 'complete.json'),
        independent_statistics_receipt_sha256=sha(verify_path), source_or_H_feature_reads=0,
        files={rel(p): sha(p) for p in allfiles}))
    return dict(passed=True, report=rel(docs[0]), files=[rel(p) for p in allfiles])
