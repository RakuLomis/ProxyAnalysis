"""GBD1 design, configuration, execution, and complete-result reporting.

All numbers and direction statements come from completed frozen statistics.
The module does not fit, generate, open H packages, select a candidate, or
change a numerical acceptance rule.
"""
if __package__:
    from .common import *
else:
    from common import *

SHORT = ['Bing search', 'MDN document', 'GitHub repository', 'Wikipedia article',
         'YouTube search', 'YouTube video']
CANDIDATE = 'P-ONE-E-B5'


def _table(d, digits=4):
    def value(x):
        if isinstance(x, (float, np.floating)):
            return f'{x:.{digits}f}' if np.isfinite(x) else '未定义'
        return str(x).replace('|', '\\|').replace('\n', ' ')
    rows = ['| ' + ' | '.join(map(str, d.columns)) + ' |',
            '| ' + ' | '.join(['---'] * len(d.columns)) + ' |']
    rows.extend('| ' + ' | '.join(value(x) for x in row) + ' |'
                for row in d.itertuples(index=False, name=None))
    return '\n'.join(rows) + '\n'


def _metrics(d):
    names = [c for c in ['target', 'arm', 'F1_U', 'F1_C', 'F1_all', 'CE_U', 'CE_C',
                         'CE', 'Brier_U', 'Brier_C', 'worst_deployment_F1_U'] if c in d]
    out = d[names].copy()
    for c in ['F1_U', 'F1_C', 'F1_all', 'worst_deployment_F1_U']:
        if c in out:
            out[c] *= 100
            out = out.rename(columns={c: c + ' (%)'})
    return out


def _contrasts(family):
    out = []
    for item in family['comparisons']:
        formula = ' '.join(('+' if coefficient > 0 else '−') + arm
                           for arm, coefficient in item['terms'].items())
        state = '正向' if item['positive_increment'] else ('负向' if item['negative_increment'] else '方向未定')
        out.append(dict(name=item['name'], contrast=formula,
                        delta_F1_U_pp=100 * item['delta_F1_U'], CI_low_pp=100 * item['CI_low'],
                        CI_high_pp=100 * item['CI_high'], registered_interval_result=state))
    return pd.DataFrame(out)


def _optional_frame(path):
    p = OUT / path
    return pd.read_parquet(p) if p.exists() else None


def _scalar_table(frame):
    """Do not expand per-parameter vector objects into thousand-column tables."""
    chosen = []
    for c in frame:
        values = frame[c].dropna()
        if not len(values) or not isinstance(values.iloc[0], (list, tuple, dict, np.ndarray)):
            chosen.append(c)
    return frame[chosen]


def _figures(pooled, family_map, crossings):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'axes.spines.top': False, 'axes.spines.right': False})
    root = DOC / 'figures'
    root.mkdir(parents=True, exist_ok=True)
    paths = []
    indexed = pooled.set_index('arm')
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.1), sharey=True)
    for axis, material in zip(axes, ['P', 'G', 'Post']):
        arms = [f'{material}-ONE-{g}-{p}' for g in ['M', 'E'] for p in ['F', 'B5']]
        values = indexed.loc[arms].F1_U.to_numpy() * 100
        axis.bar(['M-F', 'M-B5', 'E-F', 'E-B5'], values,
                 color=['#90A4AE', '#277DA1', '#EDAE49', '#D1495B'])
        axis.set_title(material + ' material; ONE')
        axis.set_ylim(0, 100)
        axis.tick_params(axis='x', rotation=20)
    axes[0].set_ylabel('U macro-F1 (%)')
    fig.tight_layout()
    p = root / 'geometry-bias-four-corners.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    paths.append(p)
    focus = ['P-ONE-M-F', 'P-ONE-M-B1', 'P-ONE-M-B5', 'P-ONE-M-SB6',
             'P-ONE-E-B5', 'P-ONE-E-SB6', 'P-FULL-LR', 'S', 'L-P']
    fig, axis = plt.subplots(figsize=(10, 4.6))
    x = np.arange(len(focus))
    a = indexed.loc[focus]
    axis.bar(x - .18, a.F1_U.to_numpy() * 100, .36, label='U macro-F1', color='#277DA1')
    axis.bar(x + .18, a.F1_C.to_numpy() * 100, .36, label='C macro-F1', color='#90BE6D')
    axis.set_xticks(x, focus, rotation=35, ha='right')
    axis.set_ylabel('Macro-F1 (%)')
    axis.set_ylim(0, 100)
    axis.legend(frameon=False)
    fig.tight_layout()
    p = root / 'intercept-scale-direction.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    paths.append(p)
    fig, axes = plt.subplots(2, 1, figsize=(9.4, 7.5), gridspec_kw={'height_ratios': [2, 1.1]})
    for axis, name in zip(axes, ['mechanism', 'business']):
        family = family_map[name]
        items = family['comparisons']
        y = np.arange(len(items))[::-1]
        lo = np.asarray([r['CI_low'] for r in items]) * 100
        hi = np.asarray([r['CI_high'] for r in items]) * 100
        delta = np.asarray([r['delta_F1_U'] for r in items]) * 100
        axis.hlines(y, lo, hi, color='#277DA1', linewidth=2)
        axis.plot(delta, y, 'o', color='#D1495B')
        axis.axvline(0, color='0.4', linestyle='--', linewidth=1)
        axis.set_yticks(y, [r['name'] for r in items])
        axis.set_title(f"{name} family; {100 * family['coverage']:.4f}% individual intervals")
        axis.set_xlabel('U macro-F1 contrast (percentage points)')
    fig.tight_layout()
    p = root / 'two-registered-families.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    paths.append(p)
    totals = crossings.groupby('arm', sort=False)[['U_correct', 'U_to_C', 'U_to_U_error']].sum()
    focus = ['P-ONE-M-F', 'P-ONE-M-B1', 'P-ONE-M-B5', 'P-ONE-M-SB6',
             'P-ONE-E-B5', 'P-FULL-LR', 'Post-ONE-E-B5', 'S']
    fig, axis = plt.subplots(figsize=(10, 4.8))
    bottom = np.zeros(len(focus))
    for key, title, color in [('U_correct', 'Correct U', '#90BE6D'),
                               ('U_to_C', 'U predicted as C', '#D1495B'),
                               ('U_to_U_error', 'Wrong U class', '#EDAE49')]:
        values = totals.loc[focus, key].to_numpy(int)
        axis.bar(focus, values, bottom=bottom, label=title, color=color)
        bottom += values
    axis.set_ylabel('Roleized U predictions (480 per method)')
    axis.tick_params(axis='x', rotation=30)
    axis.legend(frameon=False, loc='upper center', bbox_to_anchor=(.5, 1.15), ncol=3)
    fig.tight_layout()
    p = root / 'U-error-flow.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    paths.append(p)
    return paths


def _conclusions(family_map):
    sections = []
    for name, title in [('mechanism', '机制'), ('business', '业务')]:
        lines = []
        for result in family_map[name]['comparisons']:
            status = ('预登记区间全部高于零，支持本项正向差异' if result['positive_increment'] else
                      '预登记区间全部低于零，显示本项负向差异' if result['negative_increment'] else
                      '预登记区间跨零，方向未获可靠支持；不等于等效')
            lines.append('- ' + result['name'] + '：' + status + '。')
        sections.append(title + '家族：\n\n' + '\n'.join(lines))
    return '\n\n'.join(sections)


def run():
    statsroot = OUT / 'statistics'
    statseal = sealed(statsroot / 'complete.json')
    require(statseal['rows'] == 46080 and statseal['logical_endpoints'] == 1920 and statseal['arms'] == 32,
            'Report requires complete GBD1 matrix')
    verify_path = OUT / 'verification/statistics-complete.json'
    require(verify_path.exists() and read(verify_path)['passed'], 'Report requires independent statistics replay')
    pooled = pd.read_parquet(statsroot / 'pooled.parquet')
    deployment = pd.read_parquet(statsroot / 'deployment.parquet')
    cells = pd.read_parquet(statsroot / 'deployment-mask.parquet')
    business = pd.read_parquet(statsroot / 'business-U.parquet')
    classes = pd.read_parquet(statsroot / 'classes.parquet')
    confusion = pd.read_parquet(statsroot / 'confusion.parquet')
    crossing = pd.read_parquet(statsroot / 'C-U-crossings.parquet')
    flips = pd.read_parquet(statsroot / 'error-flips.parquet')
    cost = read(statsroot / 'C-cost.json')
    family_map = {name: read(statsroot / ('primary-' + name + '.json')) for name in ['mechanism', 'business']}
    fit_summary = _optional_frame('fits/training-summary.parquet')
    risk_chain = _optional_frame('diagnostics/risk-chain.parquet')
    geometry = _optional_frame('geometry/summary.parquet')
    require(fit_summary is not None and risk_chain is not None and geometry is not None,
            'Complete report requires frozen training, risk-chain and geometry summaries')
    engineering_path = OUT / 'engineering/acceptance.json'
    engineering = read(engineering_path) if engineering_path.exists() else None
    ledger = read(OUT / 'cost-ledger.json') if (OUT / 'cost-ledger.json').exists() else {}
    figures = _figures(pooled, family_map, crossing)
    view = pooled.set_index('arm')
    candidate, base = view.loc[CANDIDATE], view.loc['P-ONE-M-F']
    core = pooled.set_index('arm').loc[ARMS[:24]].reset_index()
    controls = pooled.set_index('arm').loc[ARMS[24:]].reset_index()
    body = '# GBD1 几何—截距—判别方向解绑定：完整实验报告\n\n'
    body += ('本报告由本轮完整封存预测与独立核验生成。CC1生成器、PTP1/MPD1材料和旧结果均未改变；'
             '没有按H回选几何、读出自由度或候选方法。\n\n')
    body += '## 1. 完成范围与总体结果\n\n'
    body += (f"预登记业务候选 **{CANDIDATE}** 的U-F1为 **{100 * candidate.F1_U:.4f}%**，"
             f"旧P原型规则P-ONE-M-F为 {100 * base.F1_U:.4f}%，差 {100 * (candidate.F1_U - base.F1_U):+.4f} 个百分点。"
             f"强post S为 {100 * view.loc['S', 'F1_U']:.4f}%，L-P为 {100 * view.loc['L-P', 'F1_U']:.4f}%。\n\n")
    body += _conclusions(family_map) + '\n\n'
    body += ('恢复旧P低基线与超过公平post是两个不同结论；不能从32个方法中事后选最高者替换业务候选。'
             '四角交互是F1尺度上的几何×偏置作用，不是失败原因的百分比拆账。\n\n')
    body += '## 2. 数据、权限和实验单位\n\n'
    body += ('使用SS/VLESS/Trojan/VMess四TCP部署；六业务、30全局内容、每内容每部署四次访问，共480次不同访问。'
             '五内容折×四目标部署×三业务遮蔽组形成60角色，所有重复、两侧和内部连接随内容整体划分。\n\n'
             '每正式角色三源24内容/288访问，目标C四类16内容/64访问；目标U训练两侧数值禁止读取。'
             'H为六个全局留出内容/24访问；全模型封存后仅post进入推理，全预测封存后才读内容和标签评分。'
             '源内query-pre不使用，也不新增源内gamma/超参数选择。\n\n'
             '32方法×60角色=1,920逻辑端点、46,080条角色化预测。每方法1,440预测仍只对应480次不同访问，'
             '其中480条U、960条C；生成视图、计算行和拟合次数不增加独立样本量。\n\n')
    body += '## 3. 固定材料与训练权重\n\n'
    body += ('表示固定Z167-POS=H96+T11+Q60-POS。直接读取MPD1已封存的material_raw、成员与支持；'
             'P/G沿用CC1八视图和原随机流；只对U来源施加材料自身原PTP1共同平移。'
             '原post尺度、原gamma及实际使用的收缩协方差不重新估计。\n\n')
    body += _table(pd.DataFrame([
        dict(material='P/G', C_rows=64, C_row_mass='1/96', U_rows=768, U_row_mass='1/2304', total_rows=832),
        dict(material='Post', C_rows=64, C_row_mass='1/96', U_rows=96, U_row_mass='1/288', total_rows=160),
    ])) + '\n'
    body += ('每类总质量1/6、总质量1，损失为sum_i mass_i CE_i，不再除以计算行数。'
             '不是StrongPost三槽风险，也不是small风险。原型支持包含自身训练行是本合同的一部分，不临时改成LOCO。'
             '内容/部署/父访问/view只用于来源与质量审计，不进入数值分类器。\n\n')
    body += '## 4. 模型定义与配置\n\n'
    configuration = pd.DataFrame([
        ('几何M', '原Sigma_gamma的逆作用，通过Cholesky求解；不加jitter'),
        ('几何E', 'kappa I，kappa=trace(Sigma_gamma^-1)/167=||L^-1||_F^2/167'),
        ('支持', 'ONE每类一个；CONTENT每类四内容中心/各1/4；h固定1'),
        ('F', '原型固定规则，基础先验1/6'),
        ('B5', '五维零和相对类别偏置；同匹配材料CE；偏置无L2/无限幅'),
        ('B1', '仅P-ONE-M，一个U/C共同相对偏移；不改变U内/C内排序'),
        ('SB6', 'P-ONE的M/E各一臂；a>=0乘原W0，加五维相对截距'),
        ('FULL', 'P/G/Post各一个原标准坐标LR，不按M/E或ONE/CONTENT重复拟合'),
        ('正则', 'SB6/FULL原W的L2，lambda=.0005(1+t_r)；bias不惩罚'),
        ('新拟合', 'B5 720+B1 60+SB6 120+G/Post FULL120=1,020；P-FULL认证复用'),
        ('先导复用', 'f0/G0四部署68次新拟合合格后计入总数，剩余952'),
        ('FULL数值', '1024 LBFGS+最多32 Newton；max_iter4000/max_eval20000；原梯度<=1e-5'),
        ('低维数值', '解析Newton/主动集；最多128接受更新、2000评价、每步25回溯'),
        ('设备', 'Pytorch312，CUDA float64；原权重尺度与质量不改变'),
    ], columns=['项目', '固定配置'])
    body += _table(configuration) + '\n'
    body += r"$$q_y(x)=\log(1/6)+\operatorname{LSE}_j[\log\pi_{yj}+x^TAz_{yj}-\tfrac12z_{yj}^TAz_{yj}],\quad\ell^{B5}=q+\beta,\quad\mathbf1^T\beta=0.$$" + '\n\n'
    body += ('F/B5在ONE嵌套风险表中使用同一类中心化W0的常数L2；B5实际求解只需CE。'
             'SB6以a=1、b=b0+beta_B5嵌入相应B5；a=0保留并验KKT，不通过softplus排除边界。'
             'CONTENT非线性混合不放入ONE的线性风险包含链。\n\n')
    body += '## 5. 实施步骤、工程与计算成本\n\n'
    body += ('P0认证父材料、60个P-FULL指纹和NR2来源；P1固定四角色完成68拟合并检查工程/预算，不看H；'
             'P2完成剩余拟合、风险/来源核验并封存所有端点；P3全量H-post六类推理和预测封存；'
             'P4预测封存后统一评分，完成两个家族、错误分析、独立NumPy及原风险核验。\n\n')
    if ledger:
        body += (f"报告生成前已登记累计活动 {ledger.get('activity_seconds', 0.) / 60:.3f} 分钟，"
                 f"先导 {ledger.get('pilot_seconds', 0.) / 60:.3f} 分钟；本阶段收尾将另记入台账。\n\n")
        stages = pd.DataFrame(ledger.get('stages', []))
        if len(stages):
            body += _table(stages[[c for c in ['stage', 'status', 'mode', 'seconds'] if c in stages]], 3) + '\n'
    if engineering is not None:
        body += f"工程记录：`{rel(engineering_path)}`；通过标志 {engineering.get('passed', '见原回执')}。\n\n"
    if fit_summary is not None:
        body += f"训练汇总已落盘 {len(fit_summary)} 行，完整标量日志见 [训练摘要附表](fits-summary.md)。其行数不包含所有额外工程重放。\n\n"
    body += ('科学候选无新种子或参数搜索。小型模型吞吐、I/O、CUDA、统计与收尾分别计时；'
             '低显卡利用率不自动说明CPU回退，也不能用占满显存代替工程效率证据。\n\n')
    body += '## 6. 全部24个主要四格结果\n\nF1为百分比，CE/Brier为原值且越低越好。\n\n'
    body += _table(_metrics(core)) + '\n![四角比较](figures/geometry-bias-four-corners.png)\n\n'
    body += '## 7. 全部八个控制与参照\n\n' + _table(_metrics(controls)) + '\n'
    body += '![截距幅度方向](figures/intercept-scale-direction.png)\n\n'
    body += '## 8. 两个独立统计家族\n\n'
    for name, title in [('mechanism', '机制'), ('business', '业务')]:
        family = family_map[name]
        body += f"### {title}家族\n\n{family['family']}项，各{100 * family['coverage']:.7f}%双侧区间；下表单位百分点。\n\n"
        body += _table(_contrasts(family)) + '\n'
    body += ('四列交互在每次共享内容bootstrap中直接组合四方法F1，再取分位数；不是相减两个区间。'
             '两家族分别具有名义95%目标，不能声称合并九项仍具有相同95%覆盖。\n\n')
    body += '![两家族区间](figures/two-registered-families.png)\n\n'
    body += ('统计固定10,000次、seed20261024，六业务各自五个内容有放回抽五次；相同内容乘数用于所有部署/遮蔽/方法。'
             '各部署×遮蔽先合并五折完整混淆矩阵，再平均U类F1及12个部署×遮蔽单元。'
             'C→U误报保留在F1的precision项中，不改成U二分类。\n\n')
    body += '## 9. 部署与业务分项\n\n以下是描述性分项，不扩展正式比较家族。\n\n'
    focus = ['P-ONE-M-F', 'P-ONE-M-B1', 'P-ONE-M-B5', 'P-ONE-M-SB6', 'P-ONE-E-B5',
             'P-ONE-E-SB6', 'P-FULL-LR', 'Post-ONE-E-B5', 'G-ONE-E-B5', 'S', 'L-P']
    body += _table(_metrics(deployment[deployment.arm.isin(focus)])) + '\n'
    bus = business[business.arm.isin(focus)].pivot(index='label_id', columns='arm', values='F1')
    bus = bus.reindex(LABELS)[focus] * 100
    bus.index = SHORT
    body += '业务表仅使用该业务作为U的遮蔽组，不混入其作为C的结果。\n\n'
    body += _table(bus.reset_index(names='business')) + '\n'
    body += '## 10. 错误流向、修复和新增\n\n'
    totals = crossing.groupby('arm', sort=False)[['U_correct', 'U_to_C', 'U_to_U_error',
                                                 'C_correct', 'C_to_U', 'C_to_C_error']].sum().reset_index()
    body += _table(totals, 0) + '\n![U错误流向](figures/U-error-flow.png)\n\n'
    change = flips.groupby(['candidate', 'reference', 'is_U'], sort=False)[['repaired', 'added_error', 'changed']].sum().reset_index()
    change['net_correct'] = change.repaired - change.added_error
    body += _table(change, 0) + '\n'
    body += ('交互不是一对预测之间的翻转，不能为它虚构“修复数”；其四个角的成对翻转由对应比较分别呈现。'
             '不同方法可能修复和新增相似数量错误，F1还会受错误去向影响。\n\n')
    body += '## 11. 训练目标、幅度与几何诊断\n\n'
    body += ('B5的训练平均类别预测质量接近1/6是CE驻点核验，不是实际H已校准的证据。'
             'B1仅移动U−C相对分数；B5额外允许类别特异偏移；SB6还可缩放方向；FULL最后可旋转边界。\n\n')
    if risk_chain is not None:
        scalar = _scalar_table(risk_chain)
        body += f"已保存 {len(risk_chain)} 行风险链，完整逐角色结果见 [风险链附表](risk-chain.md)。\n\n"
        flags = [c for c in scalar if c.endswith('passed') or c.endswith('_pass') or c.endswith('_within_tolerance')]
        if flags:
            body += _table(pd.DataFrame([dict(check=c, passed=int(scalar[c].fillna(False).astype(bool).sum()),
                                              rows=len(scalar)) for c in flags]), 0) + '\n'
    else:
        body += '未找到预定风险链文件；此处不声明嵌套风险核验已经完成，需与全局验收回执核对。\n\n'
    if geometry is not None:
        scalar = _scalar_table(geometry)
        body += '几何来源及迹匹配摘要：\n\n'
        body += _table(scalar) + '\n'
    body += ('精确最优时ONE满足J_FULL≤J_SB6≤J_B5≤J_F，但有限驻点门不等于目标误差上界。'
             '原目标/梯度重放门维持1e-10；风险近似次序另按预登记tau_order=1e-6×max(1,|J_left|,|J_right|)诊断。'
             '这不是要求H-F1也有同样单调次序。\n\n'
             '偏置margin差应逐行等于beta_y−beta_k；CONTENT的类偏置不改变类内责任。'
             '裸截距不解释为协议字节开销；法向量近零时角度未定义，a=0不伪装成保留可解释方向。\n\n')
    body += '## 12. C代价与概率质量\n\n'
    costs = []
    for result in cost['arms']:
        costs.append(dict(arm=result['arm'], overall_C_cost_pp=100 * result['overall_C_F1_cost'],
                         **{p + '_cost_pp': 100 * result['deployment_C_cost'][p] for p in PROTOCOLS},
                         passed=result['passed']))
    body += _table(pd.DataFrame(costs)) + '\n'
    body += ('正代价表示相对S损失；总体1个百分点、各部署2个百分点是实践筛查，不是统计非劣效证明，不据此删臂。'
             'CE/Brier及过度自信与F1分开解释：截距或幅度能改善某项指标，并不保证其他指标同时改善。\n\n')
    body += '## 13. 独立核验与结论边界\n\n'
    verification = read(verify_path)
    body += (f"独立NumPy统计核验通过：{verification['passed']}；bootstrap最大差 "
             f"{verification['errors']['bootstrap']:.3g}，两家族区间最大差 "
             f"{max(verification['interval_max_errors'].values()):.3g}。独立核验只读封存标注预测，不读H-pre或目标U训练值。\n\n")
    body += ('本轮检查的是合法材料能否教会可迁移的读出修正。若匹配训练风险下降而真实H仍差，'
             '不意味着真实目标分布不存在更好的截距或方向，而是当前材料没有教会这种修正。'
             'E优于M只能说明这项预定各向同性替换对当前读出有效，不能泛化为马氏距离一般无用。\n\n'
             '整体读出修复与配对相对Post/Group的业务增量分开报告。未通过某项主比较不抹去其他独立成立结果；'
             'CONTENT或FULL即使更高也不事后替换主候选。H已多次研究，当前仍为同批历史队列内部复核，不是外部盲测。\n\n'
             '完成后冻结32臂和两个家族，不自动加偏置正则、温度、PCA、对角度量、专家或生成能力。\n\n')
    body += '附表：[部署/遮蔽/业务](deployment-business-results.md)、[完整混淆矩阵](confusion-matrices.md)、[训练摘要](fits-summary.md)、[风险链](risk-chain.md)。\n'
    docs = []
    for name in ['complete-report.md', 'design-steps-results-analysis.md']:
        p = DOC / name
        textfile(p, body)
        docs.append(p)
    auxiliary = '# GBD1 全部部署/遮蔽/业务分项\n\nF1为比例；scope明确各行属于C或U。\n\n'
    auxiliary += '## 部署×遮蔽\n\n' + _table(cells)
    auxiliary += '\n## 逐业务\n\n' + _table(classes)
    auxiliary += '\n## 部署均值\n\n' + _table(deployment)
    p = DOC / 'deployment-business-results.md'
    textfile(p, auxiliary)
    docs.append(p)
    cmtext = '# GBD1 完整六类混淆矩阵\n\n行是真值、列是预测。跨部署/遮蔽汇总每方法1,440条角色化预测，不是1,440次不同访问。\n\n'
    for arm in ARMS:
        cm = confusion[confusion.arm == arm].groupby(['true_label', 'predicted_label'])['count'].sum().unstack('predicted_label')
        cm = cm.reindex(index=range(6), columns=range(6), fill_value=0)
        cm.index, cm.columns = SHORT, SHORT
        cmtext += '## ' + arm + '\n\n' + _table(cm.reset_index(names='truth'), 0) + '\n'
    p = DOC / 'confusion-matrices.md'
    textfile(p, cmtext)
    docs.append(p)
    for name, frame, title in [('fits-summary.md', fit_summary, '训练标量日志'),
                                ('risk-chain.md', risk_chain, '逐角色ONE风险链')]:
        value = '# GBD1 ' + title + '\n\n'
        value += _table(_scalar_table(frame)) if frame is not None else '预定源文件未找到；不填入推断结果。\n'
        p = DOC / name
        textfile(p, value)
        docs.append(p)
    files = [*docs, *figures]
    write(OUT / 'reports/complete.json', dict(passed=True, report=rel(docs[0]), rows=46080,
        logical_endpoints=1920, arms=32, source_or_H_feature_reads=0, new_training=False,
        statistics_complete_sha256=sha(statsroot / 'complete.json'),
        independent_statistics_receipt_sha256=sha(verify_path), files={rel(p): sha(p) for p in files}))
    return dict(passed=True, report=rel(docs[0]), files=[rel(p) for p in files])
