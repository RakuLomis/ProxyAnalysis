"""Detailed Chinese PCGR1 report and publication-neutral result figures."""
from common import *


def _table(d, digits=6):
    return d.to_markdown(index=False, floatfmt='.' + str(digits) + 'f')


def _md(path, value):
    p = Path(path)
    require(p.resolve().is_relative_to(DOC.resolve()), 'Report output outside documentation root')
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding='utf-8')


def _figure_paths():
    d = DOC / 'figures'
    d.mkdir(parents=True, exist_ok=True)
    return d


def _figures(pooled, primary, secondary, deployment):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9,
                         'pdf.fonttype': 42, 'svg.fonttype': 'none', 'savefig.dpi': 180})
    folder = _figure_paths()
    ps = pooled.set_index('arm').loc[ARMS]
    paths = []
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6), layout='constrained')
    axes[0].bar(np.arange(7), 100 * ps.F1_U, color=['#777777'] * 6 + ['#2166ac'])
    axes[0].set_ylabel('F1 U (%)'); axes[0].set_title('Full six-class estimand')
    axes[0].set_ylim(max(0., float(100 * ps.F1_U.min()) - 3), min(100., float(100 * ps.F1_U.max()) + 2))
    axes[1].bar(np.arange(7), ps.CE_U, color='#4d9221'); axes[1].set_ylabel('Cross entropy U')
    axes[2].bar(np.arange(7), ps.Brier_U, color='#b35806'); axes[2].set_ylabel('Brier U')
    for ax in axes:
        ax.set_xticks(np.arange(7), ARMS, rotation=55, ha='right'); ax.grid(axis='y', alpha=.2); ax.set_axisbelow(True)
    for suffix in ['png', 'pdf']:
        p = folder / ('pooled-results.' + suffix); fig.savefig(p); paths.append(p)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8), layout='constrained')
    for ax, family, title in [(axes[0], primary, 'Primary: Pair-Cov-Reg (99% intervals)'),
                               (axes[1], secondary, 'Secondary: Pair-M2-Reg (98.75% intervals)')]:
        cc = family['comparisons']; ys = np.arange(len(cc))
        for y, c in zip(ys, cc):
            ax.plot(100 * np.array([c['CI_low'], c['CI_high']]), [y, y], color='#2166ac', lw=2)
            ax.scatter(100 * c['delta_F1_U'], y, color='#2166ac', zorder=3)
        ax.axvline(0, color='0.4', lw=1); ax.set_yticks(ys, [c['reference'] for c in cc]); ax.invert_yaxis()
        ax.set_title(title); ax.set_xlabel('Delta F1 U (percentage points)'); ax.grid(axis='x', alpha=.2)
    for suffix in ['png', 'pdf']:
        p = folder / ('comparison-intervals.' + suffix); fig.savefig(p); paths.append(p)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8.6, 4.2), layout='constrained')
    for arm in ARMS:
        vals = deployment[deployment.arm == arm].set_index('target').loc[PROTOCOLS, 'F1_U']
        ax.plot(PROTOCOLS, 100 * vals, marker='o', label=arm, lw=1.5)
    ax.set_ylabel('F1 U (%)'); ax.set_xlabel('Target deployment'); ax.grid(alpha=.2); ax.legend(ncol=2, fontsize=8)
    for suffix in ['png', 'pdf']:
        p = folder / ('deployment-results.' + suffix); fig.savefig(p); paths.append(p)
    plt.close(fig)
    return paths


def _endpoint_metadata(roles):
    rows = []
    for r in roles:
        for arm in ARMS:
            p = OUT / 'models/endpoints' / r['id'] / (arm + '.json')
            m = read(p)
            coefficient = m.get('lambda2', m.get('selected_lambda2', m.get('lambda_2')))
            rows.append(dict(role_id=r['id'], target=r['target'], group=r['group'], arm=arm,
                             lambda2=coefficient, alias=(m.get('kind') == 'historical-S-alias' or
                                                       bool(m.get('alias', m.get('is_alias', False)))),
                             source=m.get('source', m.get('kind', 'see sealed endpoint metadata'))))
    return pd.DataFrame(rows)


def _family_conclusion(family):
    positives = [c['reference'] for c in family['comparisons'] if c['positive_increment']]
    negatives = [c['reference'] for c in family['comparisons'] if c['negative_increment']]
    uncertain = [c['reference'] for c in family['comparisons'] if not c['positive_increment'] and not c['negative_increment']]
    parts = []
    if positives: parts.append('相对 ' + '、'.join(positives) + ' 的区间完全为正')
    if negatives: parts.append('相对 ' + '、'.join(negatives) + ' 的区间完全为负')
    if uncertain: parts.append('相对 ' + '、'.join(uncertain) + ' 的区间包含零')
    return '；'.join(parts) + '。'


def _fit_costs():
    """Read accepted optimizer metadata, not model tensors or training rows."""
    rows = []
    for p in sorted((OUT / 'models/fits').rglob('*.json')):
        m = read(p)
        o = m.get('optimizer', {})
        if not o:
            continue
        require(o.get('accepted') is True, 'Unaccepted fit cannot enter cost summary')
        rows.append(dict(arm=m.get('arm'), scope=m.get('scope'), lambda2=m.get('lambda2'),
                         seconds=float(o.get('seconds', 0.)), lbfgs_updates=int(o.get('lbfgs_updates', 0)),
                         newton_updates=int(o.get('newton_updates', 0)),
                         max_gradient=float(o.get('max_gradient', 0.))))
    d = pd.DataFrame(rows)
    if d.empty:
        return d, pd.DataFrame(columns=['arm', 'scope', 'fits', 'sum_seconds', 'mean_seconds'])
    grouped = d.groupby(['arm', 'scope'], dropna=False).agg(
        fits=('seconds', 'size'), sum_seconds=('seconds', 'sum'), mean_seconds=('seconds', 'mean'),
        maximum_seconds=('seconds', 'max'), Newton_trigger_rate=('newton_updates', lambda x: float((x > 0).mean())),
        maximum_original_gradient=('max_gradient', 'max')).reset_index()
    return d, grouped


def run():
    from evaluate import _seal
    with stage('P5_complete_report'):
        for name in ['models', 'predictions', 'scores', 'diagnostics']:
            _seal(OUT / name / 'complete.json')
        verification = read(OUT / 'verification.json')
        require(verification['passed'] is True, 'Independent verification before final report')
        c = contract()
        pooled = pd.read_parquet(OUT / 'scores/pooled.parquet')
        deployment = pd.read_parquet(OUT / 'scores/deployment.parquet')
        mask = pd.read_parquet(OUT / 'scores/deployment-mask.parquet')
        classes = pd.read_parquet(OUT / 'scores/classes.parquet')
        flips = pd.read_parquet(OUT / 'scores/error-flips.parquet')
        geom = pd.read_parquet(OUT / 'diagnostics/C-score-geometry-pooled.parquet')
        primary, secondary = read(OUT / 'scores/primary.json'), read(OUT / 'scores/secondary.json')
        cost = read(OUT / 'scores/C-cost.json')
        metadata = _endpoint_metadata(c['roles'])
        save(metadata, OUT / 'reports/endpoint-summary.parquet')
        figures = _figures(pooled, primary, secondary, deployment)
        order = pooled.set_index('arm').loc[ARMS].reset_index()
        maincols = ['arm', 'F1_U', 'F1_C', 'F1_all', 'CE', 'CE_U', 'CE_C',
                    'Brier', 'Brier_U', 'Brier_C', 'worst_deployment_F1_U']
        classmean = classes.groupby(['arm', 'label_id'], sort=False).F1.mean().reset_index()
        flipmean = flips.groupby(['candidate', 'reference', 'is_U']).agg(
            repaired=('repaired', 'sum'), added_error=('added_error', 'sum'), changed=('changed', 'sum'),
            rows=('repaired', 'size')).reset_index()
        costtable = pd.DataFrame([dict(arm=x['arm'], overall_C_F1_cost=x['overall_C_F1_cost'],
                                      passed=x['passed'], **{p: x['deployment_C_cost'][p] for p in PROTOCOLS})
                                  for x in cost['arms']])
        lambdas = metadata.groupby(['arm', 'lambda2'], dropna=False).size().reset_index(name='roles')
        ledger = read(OUT / 'cost-ledger.json') if (OUT / 'cost-ledger.json').exists() else {}
        fit_costs, grouped_costs = _fit_costs()
        save(fit_costs, OUT / 'reports/physical-fit-costs.parquet')
        body = '# PCGR1 跨部署配对一致性几何正则：完整实验报告\n\n'
        body += '日期：2026-10-24。状态：全部60角色、七臂、420个逻辑模型端点和10,080条H-post预测已封存并完成独立统计重放。\n\n'
        body += '## 1. 实验目的与结论摘要\n\n'
        body += ('本轮在固定167维表示和完整StrongPost三槽风险上，将合法目标C的跨侧变化几何加入分类器二次正则。'
                 '唯一主候选为Pair-Cov-Reg；Pair-M2-Reg是独立登记的次要家族，不在结果出现后互换主次。\n\n')
        body += '主家族：' + _family_conclusion(primary) + '\n\n次要家族：' + _family_conclusion(secondary) + '\n\n'
        body += _table(order[maincols]) + '\n\n![七臂总体结果](figures/pooled-results.png)\n\n'
        body += '## 2. 数据、分类对象与隔离方式\n\n'
        body += ('分类对象是一次访问，而不是连接或PCAP分片。固定30个全局内容、六类业务、四个TCP部署、四次重复，'
                 '合计480次不同访问和23,566对共同有效排他TCP连接。五个内容外折×四目标部署×三个遮蔽组形成60角色。'
                 '同一内容的全部部署、重复、两侧和内部连接整体进入同一外折。\n\n'
                 '每正式角色有三源288次真实post访问，目标C的16内容64次访问，目标U训练部分8内容32次访问（两侧数值不使用），'
                 'H为六个全局留出内容24次访问。每臂1,440条角色化预测对应同一480次访问；不能将1,440、10,080或连接数当独立样本量。\n\n'
                 '内层沿用两个源内容折，每折216个源post、216个CORAL计算行和48个C-post计算行，共480行；'
                 '72个源query访问用于选择lambda2。外层640计算行由288源post、288源CORAL和64目标C-post组成。\n\n')
        body += '六业务：' + '；'.join(LABELS) + '。部署：' + '、'.join(PROTOCOLS) + '。\n\n'
        body += '## 3. 表示、材料、目标和模型配置\n\n'
        body += ('固定Z167-POS=96维物理直方图＋11维绝对总量＋60维正支撑分位数。均值与总体标准差只由当前作用域真实源post和C-post拟合，'
                 'pre/post几何使用同一个post尺度。分类输入不含IP、端口、SNI、URL字符串或协议/内容身份坐标。\n\n'
                 '各业务质量均为1/6。U业务的source-post和source-CORAL各为1/12；C业务三槽分别为1/24、1/24、1/12；'
                 '三个槽总质量各1/3。损失为加权CE之和，不再除计算行数。本轮没有原生成路线的1/30合成槽。\n\n'
                 '分类器是六类线性softmax，bias不正则；目标为加权CE＋lambda1||W||²＋(lambda2/5)||P6 W L||²。'
                 'lambda1=0.0005(1+t)，t从历史Z167-POS选择认证复用。矩阵非退化时迹归一化为167，原始迹≤1e-12时登记合法零矩阵。\n\n'
                 '六个几何臂分别为单位阵、C-post内容内重复差、匿名4×4组差的M2/Cov、真实同次差的M2/Cov。'
                 '协方差是全C的总体差分协方差，不等于纯重复噪声。归一化和选参不同，Cov/M2差不能单独归因为均值项。\n\n'
                 '每臂独立从[0,0.0005,0.0025,0.01,0.05,0.25]以两内折共144个query预测的CE选参；1e-12内并列优先较小lambda2。'
                 '零系数及合法零矩阵是原S同目标别名，直接认证复用，不重训制造数值差异。\n\n'
                 'Pytorch312、CUDA float64，最多1024次LBFGS＋32次Newton，原坐标最大梯度≤1e-5，独立目标/梯度重放误差<1e-10；'
                 '依赖、数据权限、基础L2及验收政策保持登记定义。\n\n')
        body += '## 4. 具体执行步骤\n\n'
        body += ('1. P0：认证历史合同、源码、包和S端点，建立独立权限及启动链路，复核内外层材料与几何匿名多重集。\n'
                 '2. P1：合成代数/梯度/Hessian/CUDA检查和固定真实工程先导，记录串行与最多八streams的吞吐及完整预算。\n'
                 '3. P2：补齐六几何臂五个非零候选及两个内折；独立数值验收后封存全60角色选择。\n'
                 '4. P3：拟合或认证复用全部最终端点，420逻辑模型全局封存后读取H-post，只投影visit_id及167输入列。\n'
                 '5. 全10,080预测封存后读取H-label，计算完整六类混淆及共享内容簇区间；C几何仅作冻结诊断。\n'
                 '6. P5：独立复核哈希、覆盖、精确S别名、混淆、错误翻转、实践代价和固定seed bootstrap，再生成本报告。\n\n')
        body += '## 5. 正式比较与统计定义\n\n'
        body += ('每部署×遮蔽组合合并五折120条预测后构造完整6×6混淆矩阵，再计算U两类及C四类F1，最后12个cell等权。'
                 'C→U误报保留在完整混淆矩阵，不另做简化二分类。CE与Brier的all/U/C范围分别列明。\n\n'
                 '按六业务各五内容分层、有放回抽取30个全局内容簇，10,000次共享重数，seed=20261024。'
                 '主家族五项各99%双侧区间；次要家族四项各98.75%，两个家族分别控制。区间条件于固定模型。\n\n')
        body += '### 5.1 唯一确认性主家族\n\n' + _table(pd.DataFrame(primary['comparisons'])) + '\n\n'
        body += '### 5.2 预登记次要家族\n\n' + _table(pd.DataFrame(secondary['comparisons'])) + '\n\n'
        body += '![预登记区间](figures/comparison-intervals.png)\n\n'
        body += '## 6. 部署、遮蔽、逐业务与错误翻转\n\n'
        body += '### 6.1 各部署（遮蔽等权）\n\n' + _table(deployment) + '\n\n![部署分项](figures/deployment-results.png)\n\n'
        body += '### 6.2 各业务F1（部署与遮蔽等权，描述性）\n\n' + _table(classmean) + '\n\n'
        body += '### 6.3 修复与新增错误\n\n'
        body += ('下表是角色化预测计数，同一次访问在三个遮蔽及多个比较中复用；不代表额外独立内容。'
                 '逐内容、逐访问和两方法置信度已保留在error-flips.parquet。\n\n') + _table(flipmean) + '\n\n'
        body += '### 6.4 C实践代价（相对同轮S）\n\n'
        body += '总体F1_C代价上限0.01，各部署上限0.02；只作最终筛查，不据此在H上回退或重新选参。\n\n' + _table(costtable) + '\n\n'
        body += '## 7. 选择政策与C几何机制诊断\n\n'
        body += '### 7.1 lambda2选择分布\n\n' + _table(lambdas) + '\n\n'
        body += ('### 7.2 共同C几何交叉评价\n\n所有七臂的同一W在相同原始Pair-M2、Pair-Cov、Group及PostRep矩阵上交叉评价；'
                 'raw_relative_score_squared是||相对logit差||²总体均值（或对应协方差量），除5项另列，归一化量不与原始量混用。\n\n')
        body += _table(geom[['arm', 'evaluated_geometry', 'raw_relative_score_squared',
                             'raw_per_contrast', 'normalized_per_contrast', 'mean_score_squared']]) + '\n\n'
        body += ('k=1/5/10的权重能量与谱惩罚贡献详见C-topk-energy.parquet。若k切中并列特征值，包含完整并列子空间；'
                 '零几何/零权重标记未定义，不制造除零比例。C是训练校准范围，这些值不能替代H上的泛化分类结论。\n\n')
        body += '## 8. 计算成本、封存和核验\n\n'
        body += ('下表按新命名空间中已接受的唯一物理拟合文件统计；零系数逻辑别名不重复计数，'
                 '吞吐重复求解和其他工程活动仍以工程记录及总活动台账单列，不与正式候选数混同。\n\n')
        body += _table(grouped_costs) + '\n\n'
        body += '预算台账（本报告阶段开始时的已封存记录；最终完整活动时间以cost-ledger.json为准）：\n\n```json\n'
        body += json.dumps(ledger, ensure_ascii=False, indent=2) + '\n```\n\n独立核验：\n\n```json\n'
        body += json.dumps(verification, ensure_ascii=False, indent=2) + '\n```\n\n'
        body += '## 9. 结论层级与结束边界\n\n'
        body += ('主要判断以Pair-Cov-Reg的五项预登记比较及C代价为准。若只超过S而没有超过Iso，只能支持本轮额外正则政策；'
                 '若超过Iso但未超过PostRep，配对几何相对单侧重复几何的独立用途尚未建立；只有相对Group-Cov的相应对照支持时才讨论精确身份增量。'
                 '大量选零和区间跨零不等于等效，也不证明所有配对方法无用。\n\n'
                 '本轮是同批历史数据上的完整内部验证；实际H从未读取pre，目标U训练数值未参与拟合。'
                 '结果不自动推广到未见配置、跨日期、共享carrier或无索引在线分段。旧Joint-DFC、Prob-Pair、Mean-Align等结果及其原统计家族保持不变。\n\n'
                 '## 10. 产物索引\n\n'
                 '- `models/complete.json`：420逻辑模型端点及来源哈希。\n'
                 '- `predictions/visits.parquet`、`complete.json`：全部post-only概率、logp、logit及屏障。\n'
                 '- `scores/`：总体、部署×遮蔽、逐类、完整混淆、错误翻转、C代价、两项家族和bootstrap。\n'
                 '- `diagnostics/`：仅C的原始/归一化几何交叉值、权重范数和固定top-k谱能量。\n'
                 '- `verification.json`：独立覆盖、哈希、别名及统计重放收据。\n')
        path = DOC / 'complete-report.md'
        _md(path, body)
        # Detailed deployment-mask table is an appendix, not omitted by averaging.
        _md(DOC / 'deployment-mask-results.md', '# PCGR1 部署×遮蔽完整分项\n\n' + _table(mask) + '\n')
        files = {str(p.relative_to(ROOT)).replace('\\', '/'): sha(p) for p in [path, DOC / 'deployment-mask-results.md', *figures]}
        write(OUT / 'reports/complete.json', dict(passed=True, report=str(path.relative_to(ROOT)).replace('\\', '/'),
              report_sha256=sha(path), figures=len(figures), files=files))
        progress('PCGR1_report_complete', report=str(path), primary=primary['comparisons'])
        return path
