"""MGD1 full-result reporting from frozen statistics and diagnostic receipts."""
if __package__:
    from .common import *
else:
    from common import *

SHORT = ['Bing search', 'MDN document', 'GitHub repository', 'Wikipedia article',
         'YouTube search', 'YouTube video']


def _table(frame, digits=4):
    def cell(value):
        if isinstance(value, (float, np.floating)):
            return f'{value:.{digits}f}' if np.isfinite(value) else '未定义'
        return str(value).replace('|', '\\|').replace('\n', ' ')
    lines = ['| ' + ' | '.join(map(str, frame.columns)) + ' |',
             '| ' + ' | '.join(['---'] * len(frame.columns)) + ' |']
    lines.extend('| ' + ' | '.join(cell(v) for v in row) + ' |'
                 for row in frame.itertuples(index=False, name=None))
    return '\n'.join(lines) + '\n'


def _scalar_table(frame):
    columns = []
    for column in frame:
        values = frame[column].dropna()
        if not len(values) or not isinstance(values.iloc[0], (list, tuple, dict, np.ndarray)):
            columns.append(column)
    return frame[columns]


def _metrics(frame):
    columns = [c for c in ['target', 'arm', 'F1_U', 'F1_C', 'F1_all', 'accuracy_U', 'accuracy_C',
                           'CE_U', 'CE_C', 'CE', 'Brier_U', 'Brier_C', 'worst_deployment_F1_U'] if c in frame]
    out = frame[columns].copy()
    for c in ['F1_U', 'F1_C', 'F1_all', 'accuracy_U', 'accuracy_C', 'worst_deployment_F1_U']:
        if c in out:
            out[c] *= 100
            out = out.rename(columns={c: c + ' (%)'})
    return out


def _contrast_table(primary):
    rows = []
    for result in primary['comparisons']:
        formula = ' '.join(('+' if v > 0 else '−') + a for a, v in result['terms'].items())
        status = '正向' if result['positive_increment'] else '负向' if result['negative_increment'] else '方向未定'
        rows.append(dict(name=result['name'], contrast=formula, delta_F1_U_pp=100 * result['delta_F1_U'],
                         CI_low_pp=100 * result['CI_low'], CI_high_pp=100 * result['CI_high'], conclusion=status))
    return pd.DataFrame(rows)


def _figures(pooled, primary, crossings, quadrant_summary):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'axes.spines.top': False, 'axes.spines.right': False})
    directory = DOC / 'figures'
    directory.mkdir(parents=True, exist_ok=True)
    paths, indexed = [], pooled.set_index('arm')
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.1))
    for axis, metric, title in zip(axes, ['F1_U', 'F1_C'], ['U macro-F1 (%)', 'C macro-F1 (%)']):
        values = np.array([[indexed.loc['PP', metric], indexed.loc['PR', metric]],
                           [indexed.loc['RP', metric], indexed.loc['RR', metric]]]) * 100
        handle = axis.imshow(values, cmap='viridis', vmin=0, vmax=100)
        axis.set_xticks([0, 1], ['P residual', 'R residual'])
        axis.set_yticks([0, 1], ['P mean', 'R mean'])
        axis.set_title(title)
        for i in range(2):
            for j in range(2):
                axis.text(j, i, f'{values[i, j]:.2f}', ha='center', va='center', color='white', fontsize=13)
    fig.colorbar(handle, ax=axes, fraction=.03, pad=.03)
    fig.subplots_adjust(left=.11, right=.9, bottom=.14, top=.86, wspace=.45)
    p = directory / 'mean-residual-four-corners.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    paths.append(p)
    fig, axis = plt.subplots(figsize=(9.1, 4.7))
    items = primary['comparisons']
    y = np.arange(len(items))[::-1]
    lo, hi, delta = [np.asarray([v[key] for v in items]) * 100 for key in ['CI_low', 'CI_high', 'delta_F1_U']]
    axis.hlines(y, lo, hi, linewidth=2, color='#277DA1')
    axis.plot(delta, y, 'o', color='#D1495B')
    axis.axvline(0, color='0.4', linewidth=1, linestyle='--')
    axis.set_yticks(y, [v['name'] for v in items])
    axis.set_xlabel('U macro-F1 contrast (percentage points); 99.2857% intervals')
    fig.tight_layout()
    p = directory / 'registered-seven-contrasts.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    paths.append(p)
    fig, axis = plt.subplots(figsize=(9.3, 4.6))
    x = np.arange(len(ARMS))
    values = indexed.loc[ARMS]
    axis.bar(x - .18, values.F1_U.to_numpy() * 100, .36, label='U macro-F1', color='#277DA1')
    axis.bar(x + .18, values.F1_C.to_numpy() * 100, .36, label='C macro-F1', color='#90BE6D')
    axis.set_xticks(x, ARMS, rotation=30, ha='right')
    axis.set_ylim(0, 100)
    axis.set_ylabel('Macro-F1 (%)')
    axis.legend(frameon=False)
    fig.tight_layout()
    p = directory / 'all-ten-methods.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    paths.append(p)
    fig, axis = plt.subplots(figsize=(8.5, 4.2))
    for stratum, color in [('R_only_correct', '#D1495B'), ('P_only_correct', '#277DA1')]:
        a = quadrant_summary[quadrant_summary.old_quadrant == stratum].set_index('arm').loc[ARMS]
        axis.plot(ARMS, a.correct.to_numpy(), marker='o', label=stratum, color=color)
    axis.set_ylabel('Correct U predictions in fixed old stratum')
    axis.tick_params(axis='x', rotation=30)
    axis.legend(frameon=False)
    fig.tight_layout()
    p = directory / 'old-117-25-retention.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    paths.append(p)
    return paths


def _source_report():
    root = OUT / 'source-diagnostics'
    marker = root / 'complete.json'
    body = '# MGD1 合法C内输入来源诊断\n\n'
    if not marker.exists():
        body += ('本报告生成时附属来源诊断尚未形成完整封存。本节不填入推断数据、不将部分作用域称为全240作用域结果。'
                 '主分类结果独立保留，后续是否恢复附属部分按原合同与预算决定。\n')
        return body, False
    receipt = sealed(marker)
    body += ('仅使用合法校准业务C的内容外划分；S为源pre输入，T为目标C-pre输入，同一个该折条件核；'
             'R为内容外CORAL源post参照，B为封存后才读取的held目标C-post。源与目标同内容不是同次访问。\n\n'
             '不追加汇总了该held真post的full-C平移。原purpose/key不同，有限M8随机流并不完全相同；'
             '因此不能把S/T差异称为已排除Monte Carlo影响的纯输入因果效应。\n\n')
    body += '完成回执标量：\n\n'
    scalars = {k: v for k, v in receipt.items() if not isinstance(v, (list, dict))}
    body += _table(pd.DataFrame([scalars])) + '\n'
    p = root / 'summary.parquet'
    if p.exists():
        frame = _scalar_table(pd.read_parquet(p))
        body += '逐作用域完整摘要：\n\n' + _table(frame) + '\n'
    body += (r"$$e_S=(\nu_S-\nu_T)+(\nu_T-\nu_B),\quad\|e_S\|^2=\|d_{ST}\|^2+\|e_T\|^2+2d_{ST}^{T}e_T.$$" + '\n\n')
    body += ('各块有符号偏差、RMSE、范数、夹角及交叉项应共同阅读；不能把向量范数直接相加计算责任百分比。'
             '近零范数角度未定义。probe固定方向margin只评价业务相关误差，不反向选择主材料。'
             '这是C内未见内容诊断，不是实际目标U恢复，也不是新独立采集。\n')
    return body, True


def _source_core_summary():
    marker = OUT / 'source-diagnostics/complete.json'
    if not marker.exists():
        return '附属来源诊断未完整封存，不提供推断摘要。\n'
    sealed(marker)
    p = OUT / 'source-diagnostics/content-errors.parquet'
    if not p.exists():
        return '来源回执存在，但未找到内容级误差表；本节不填入数字。\n'
    d = pd.read_parquet(p)
    rows = []
    for scope, frame in [('all', d), *[(p, d[d.target == p]) for p in PROTOCOLS]]:
        for source in ['S', 'T', 'R']:
            row = dict(deployment=scope, path=source, roleized_content_records=len(frame))
            for block in ['all', 'H96', 'T11', 'Q60']:
                c = f'standard_{source}_vs_B_{block}_RMSE'
                if c in frame:
                    row[block + '_mean_RMSE'] = float(frame[c].mean())
            rows.append(row)
    body = ('各路径只在合法C内容外评价；下表是每内容RMSE的描述均值，单位为各fold自己的训练post标准差。'
            'roleized_content_records有重复内容/角色，不是独立样本量。\n\n')
    body += _table(pd.DataFrame(rows)) + '\n'
    required = ['source_error_L2', 'source_target_L2', 'target_error_L2', 'cross_term']
    if set(required) <= set(d):
        rows = []
        for scope, frame in [('all', d), *[(p, d[d.target == p]) for p in PROTOCOLS]]:
            total = float(frame.source_error_L2.pow(2).mean())
            between = float(frame.source_target_L2.pow(2).mean())
            target_error = float(frame.target_error_L2.pow(2).mean())
            cross = float(frame.cross_term.mean())
            rows.append(dict(deployment=scope, mean_source_error_squared=total,
                mean_source_target_squared=between, mean_target_error_squared=target_error,
                mean_cross_term=cross, signed_identity_error=total-between-target_error-cross))
        body += ('同核两项误差的平方与交叉项如下。这里对每内容的平方先求均值，'
                 '不是将平均范数再平方；交叉项可能抵消或增强，不解释为责任比例。\n\n')
        body += _table(pd.DataFrame(rows)) + '\n'
    return body


def _source_figures():
    """Only descriptive errors within their own frozen fold coordinates."""
    marker = OUT / 'source-diagnostics/complete.json'
    if not marker.exists():
        return []
    sealed(marker)
    import matplotlib.pyplot as plt
    root, paths = DOC / 'figures', []
    p = OUT / 'source-diagnostics/content-errors.parquet'
    if p.exists():
        d = pd.read_parquet(p)
        blocks = ['H96', 'T11', 'Q60']
        columns = [f'standard_{source}_vs_B_{block}_RMSE' for source in ['S', 'T', 'R'] for block in blocks]
        if set(columns) <= set(d):
            fig, axis = plt.subplots(figsize=(7.9, 4.1))
            x = np.arange(3)
            for offset, source, label, color in [(-.25, 'S', 'Source-pre path', '#D1495B'),
                                                  (0, 'T', 'Target-C-pre path', '#277DA1'),
                                                  (.25, 'R', 'Adapted-source-post', '#90BE6D')]:
                values = [float(d[f'standard_{source}_vs_B_{block}_RMSE'].mean()) for block in blocks]
                axis.bar(x + offset, values, .25, label=label, color=color)
            axis.set_xticks(x, blocks)
            axis.set_ylabel('Mean within-fold per-coordinate RMSE')
            axis.legend(frameon=False)
            fig.tight_layout()
            fp = root / 'C-source-path-block-errors.png'
            fig.savefig(fp, dpi=190)
            plt.close(fig)
            paths.append(fp)
            if 'target' in d:
                fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.0))
                for axis, protocol in zip(axes.flat, PROTOCOLS):
                    part = d[d.target == protocol]
                    for offset, source, label, color in [(-.25, 'S', 'Source-pre', '#D1495B'),
                                                          (0, 'T', 'Target-C-pre', '#277DA1'),
                                                          (.25, 'R', 'Source-post', '#90BE6D')]:
                        value = [float(part[f'standard_{source}_vs_B_{block}_RMSE'].mean()) for block in blocks]
                        axis.bar(x + offset, value, .25, label=label, color=color)
                    axis.set_xticks(x, blocks)
                    axis.set_title(protocol + ': C content-out')
                    axis.set_ylabel('Mean within-fold RMSE')
                axes.flat[0].legend(frameon=False)
                fig.tight_layout()
                fp = root / 'C-source-path-deployment-block-errors.png'
                fig.savefig(fp, dpi=190)
                plt.close(fig)
                paths.append(fp)
    p = OUT / 'source-diagnostics/error-vectors.parquet'
    if p.exists():
        d = pd.read_parquet(p)
        fields = [('source_error_standard', 'S - B', '#D1495B'),
                  ('target_error_standard', 'T - B', '#277DA1'),
                  ('R_error_standard', 'R - B', '#90BE6D')]
        available = [(field, label, color) for field, label, color in fields if field in d]
        if available:
            fig, axis = plt.subplots(figsize=(7.9, 4.1))
            blocks = [('H96', 0, 96), ('T11', 96, 107), ('Q60', 107, 167)]
            width = .75 / len(available)
            for j, (field, label, color) in enumerate(available):
                array = np.stack(d[field].map(np.asarray).to_list())
                values = [float(array[:, lo:hi].mean(1).mean()) for _, lo, hi in blocks]
                axis.bar(np.arange(3) + (j - (len(available) - 1) / 2) * width,
                         values, width, label=label, color=color)
            axis.axhline(0, color='0.4', linewidth=1)
            axis.set_xticks(range(3), [block[0] for block in blocks])
            axis.set_ylabel('Mean signed error in own-fold standardized coordinates')
            axis.legend(frameon=False)
            fig.tight_layout()
            fp = root / 'C-source-path-signed-errors.png'
            fig.savefig(fp, dpi=190)
            plt.close(fig)
            paths.append(fp)
    p = OUT / 'source-diagnostics/probe-margins.parquet'
    if p.exists():
        d = pd.read_parquet(p)
        columns = ['source_error', 'target_error', 'R_error']
        if set(columns) <= set(d):
            fig, axis = plt.subplots(figsize=(7.6, 3.8))
            values = [float(d[c].abs().mean()) for c in columns]
            axis.bar(['Source-pre path', 'Target-C-pre path', 'Adapted-source-post'], values,
                     color=['#D1495B', '#277DA1', '#90BE6D'])
            axis.set_ylabel('Mean absolute fixed-probe class-pair margin error')
            fig.tight_layout()
            fp = root / 'C-source-path-probe-margins.png'
            fig.savefig(fp, dpi=190)
            plt.close(fig)
            paths.append(fp)
    return paths


def _material_variance_figure(material):
    needed = ['original_covariance_trace', 'parent_covariance_trace', 'within_view_covariance_trace']
    if 'arm' not in material or not set(needed) <= set(material):
        return []
    a = material[material.arm == 'Pavg'].dropna(subset=needed).copy()
    if not len(a):
        return []
    if 'target' not in a and 'role_id' in a:
        targets = {r['id']: r['target'] for r in contract()['roles']}
        a['target'] = a.role_id.map(targets)
    if 'target' not in a:
        return []
    import matplotlib.pyplot as plt
    values = a.groupby('target')[needed].mean().reindex(PROTOCOLS)
    fig, axis = plt.subplots(figsize=(8.3, 4.4))
    x = np.arange(len(PROTOCOLS))
    parent = values.parent_covariance_trace.to_numpy(float)
    within = values.within_view_covariance_trace.to_numpy(float)
    axis.bar(x, parent, label='Between-parent trace', color='#277DA1')
    axis.bar(x, within, bottom=parent, label='Within-parent view trace', color='#EDAE49')
    axis.plot(x, values.original_covariance_trace.to_numpy(float), 'kx', label='Original total trace')
    axis.set_xticks(x, PROTOCOLS, rotation=20)
    axis.set_ylabel('Mean standardized P-class population covariance trace')
    axis.legend(frameon=False)
    fig.tight_layout()
    p = DOC / 'figures/parent-and-view-variance.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    return [p]


def run():
    root = OUT / 'statistics'
    receipt = sealed(root / 'complete.json')
    require(receipt['rows'] == 14400 and receipt['logical_endpoints'] == 600 and receipt['arms'] == 10,
            'Complete ten-arm result report')
    verify_path = OUT / 'verification/statistics-complete.json'
    require(verify_path.exists() and read(verify_path)['passed'], 'Independent statistics replay required')
    quadrants_path = OUT / 'diagnostics/old-quadrants/complete.json'
    quadrant_receipt = sealed(quadrants_path)
    pooled = pd.read_parquet(root / 'pooled.parquet')
    deployment = pd.read_parquet(root / 'deployment.parquet')
    cells = pd.read_parquet(root / 'deployment-mask.parquet')
    business = pd.read_parquet(root / 'business-U.parquet')
    classes = pd.read_parquet(root / 'classes.parquet')
    confusion = pd.read_parquet(root / 'confusion.parquet')
    crossings = pd.read_parquet(root / 'C-U-crossings.parquet')
    flips = pd.read_parquet(root / 'error-flips.parquet')
    primary, cost = read(root / 'primary-mechanism.json'), read(root / 'C-cost.json')
    qsummary = pd.read_parquet(OUT / 'diagnostics/old-quadrants/summary.parquet')
    bm = pd.read_parquet(OUT / 'diagnostics/old-quadrants/block-margins.parquet')
    fit_path, material_path = OUT / 'fits/training-summary.parquet', OUT / 'materials/summary.parquet'
    reuse_path = OUT / 'reuse/summary.parquet'
    require(all(p.exists() for p in [fit_path, material_path, reuse_path]), 'Training/material/reuse summaries required')
    fits, material, reuse = [pd.read_parquet(p) for p in [fit_path, material_path, reuse_path]]
    require(len(fits) == 300 and len(reuse) == 300, 'Three hundred main fits and old-endpoint reuse rows')
    indexed = pooled.set_index('arm')
    figures = _figures(pooled, primary, crossings, qsummary)
    source_body, source_complete = _source_report()
    source_figures = _source_figures() if source_complete else []
    for p in source_figures:
        source_body += '\n![' + p.stem + '](figures/' + p.name + ')\n'
    source_body += ('\n源路径图是各自内容外fold坐标内误差的描述汇总，不把不同fold的绝对标准化均值当成一个全局坐标。'
                    '记录、probe竞争类和作用域有重叠，不据图形误差条构造新的独立样本检验。\n')
    figures.extend(source_figures)
    material_figures = _material_variance_figure(material)
    figures.extend(material_figures)
    body = '# MGD1 生成训练材料差距分解与输入来源诊断：完整实验报告\n\n'
    body += ('本报告基于本轮封存模型、全量预测和独立统计核验生成。旧GBD1/PTP1/MPD1/CC1结果保持不变，'
             '不通过局部误差、H表现或旧117条失败记录筛选材料。\n\n')
    body += '## 1. 实验完成范围与主要结果\n\n'
    body += ('主实验完成十臂、60角色、600逻辑端点、14,400条角色化预测；五种新材料各60个完整LR，共300个新主拟合。'
             'PP/RR/G-FULL/S/L-P共300个历史端点认证复用。每方法1,440条预测只对应480次不同访问，不是1,440个独立样本。\n\n')
    body += (f"PP的U-F1为 **{100 * indexed.loc['PP', 'F1_U']:.4f}%**，RR为 **{100 * indexed.loc['RR', 'F1_U']:.4f}%**；"
             f"换R均值但保留P剩余材料的RP为 **{100 * indexed.loc['RP', 'F1_U']:.4f}%**，"
             f"反向PR为 **{100 * indexed.loc['PR', 'F1_U']:.4f}%**。\n\n")
    for result in primary['comparisons']:
        state = ('区间全部高于零，支持该项正向差异' if result['positive_increment'] else
                 '区间全部低于零，显示该项负向差异' if result['negative_increment'] else
                 '区间跨零，方向未获得可靠支持；不等于等效')
        body += '- ' + result['name'] + '：' + state + '。\n'
    body += '\n附属C来源诊断完整封存：**' + ('是' if source_complete else '否，未完成，见专门章节') + '**。\n\n'
    body += '## 2. 数据、权限与独立样本\n\n'
    body += ('沿用SS/VLESS/Trojan/VMess四TCP部署、六业务、30个全局内容、每内容每部署四访问，共480次不同访问。'
             '五内容外折×四目标部署×三C/U遮蔽形成60角色；所有部署、重复、两侧与内部连接随内容整体划分。\n\n'
             '每正式角色三源24内容/288访问；目标C四类16内容/64访问允许原校准及内容外诊断；目标U训练两侧数值均禁止。'
             'H六内容/24访问，仅在全部600模型端点封存后提供post推理；全预测封存后才读标签与内容评分。'
             '每方法480条角色化U、960条C；生成视图、来源probe、角色和拟合次数不增加独立内容。\n\n')
    body += '## 3. 干预材料：只替换U，保持C及学习程序\n\n'
    definition = pd.DataFrame([
        ('PP', 'P', 'P', 'xP', 832, '历史P-FULL'),
        ('RR', 'R', 'R', 'xR', 160, '历史Post-FULL'),
        ('RP', 'R', 'P', 'xP−muP+muR', 832, '新拟合'),
        ('PR', 'P', 'R', 'xR−muR+muP', 160, '新拟合'),
        ('Pavg', 'P', 'P父访问均值', 'mean_view(xP)', 160, '新拟合'),
        ('RPavg', 'R', 'P父访问均值', 'mean_view(xP)−muP+muR', 160, '新拟合'),
        ('RG', 'R', 'G', 'xG−muG+muR', 832, '新拟合'),
    ], columns=['arm', 'mean_source', 'residual_source', 'U_definition', 'training_rows', 'endpoint'])
    body += _table(definition) + '\n'
    body += ('R是合法适配源post材料，不是实际目标U训练post。所有材料继承167维Z167-POS、各自原PTP1平移、'
             '原post标准化及角色t。直接复用GBD1标准坐标，不重复加delta、适配、标准化或生成。\n\n'
             'RP/PR/RG按业务条件均值平移，保留各自中心化行向量、质量和顺序。负值、直方图和变化不触发裁剪、'
             '重归一或物理解码；这是一项表征层材料干预，不声称对应新的合法PCAP。\n\n'
             '父访问平均发生在完整生成、解码、访问聚合及167维表示之后，保留每个U业务48个父访问，'
             '不是将整个业务压成一个原型。RPavg使用原P类均值，归约舍入不通过额外平移补齐。\n\n')
    body += '## 4. 模型、权重和求解配置\n\n'
    configuration = pd.DataFrame([
        ('分类器', '所有新材料充分重训同形式完整LR，不冻结旧W/b'),
        ('目标', 'sum_i w_i CE_i + .0005(1+t_r)||W||²；bias不正则'),
        ('正则/尺度', '角色t和原post标准坐标固定，不按材料重新选正则或白化L2'),
        ('C质量', '64条真实C-post，各1/96，各业务1/6'),
        ('P/G U质量', '768行，每行1/2304，八视图共享父质量'),
        ('R/平均 U质量', '96行，每行1/288，各业务1/6'),
        ('总质量', '1；不再除以832/160/类别数'),
        ('求解', '原NR2：1024 LBFGS+最多32 Newton；max_iter4000/max_eval20000'),
        ('数值门', '原梯度<=1e-5，原目标/梯度重放<1e-10'),
        ('设备', 'Pytorch312，CUDA float64；元数据/I/O/报告可CPU'),
        ('不执行', '生成器/网络扩展、温度、PCA、正则网格、目标U训练或H-pre读取'),
    ], columns=['项目', '固定设置'])
    body += _table(configuration) + '\n'
    body += r"$$J_m(W,b)=\sum_iw_iCE(Wx_i^m+b,y_i)+0.0005(1+t_r)\|W\|_F^2.$$" + '\n\n'
    body += '## 5. 具体实施步骤和计算量\n\n'
    body += ('P0认证父材料、旧端点、C折核与缓存权限；P1固定f0/G0四部署完成20主LR和4probe工程/预算验收，不读H；'
             'P2核验复用先导后补280主LR，封存全部600端点；P3全十臂H-post预测和旧PP/RR全六类分块贡献封存；'
             'P4封存后读取标签，完成七项统计、旧四格/margin、其余236个C内probe和独立复核。\n\n')
    ledger_path = OUT / 'cost-ledger.json'
    if ledger_path.exists():
        ledger = read(ledger_path)
        body += (f"报告前已登记累计活动 {ledger.get('activity_seconds', 0.) / 60:.3f} 分钟，"
                 f"先导 {ledger.get('pilot_seconds', 0.) / 60:.3f} 分钟；报告及最终收尾按活动台账另记。\n\n")
        stages = pd.DataFrame(ledger.get('stages', []))
        if len(stages):
            body += _table(stages[[c for c in ['stage', 'status', 'mode', 'seconds'] if c in stages]], 3) + '\n'
    body += ('主300LR与最多240个附属probe分别记账；缓存补建、生成、工程重放和I/O额外计量。'
             '没有将GBD1耗时直接当成本轮保证，也不以GPU占用替代实际吞吐与数值一致。\n\n')
    body += '## 6. 全部十臂完整H结果\n\nF1/准确率为百分比；CE/Brier原值越低越好。\n\n'
    body += _table(_metrics(pooled)) + '\n![十臂结果](figures/all-ten-methods.png)\n\n'
    body += '![均值与剩余四角](figures/mean-residual-four-corners.png)\n\n'
    body += '## 7. 唯一主要机制家族\n\n'
    body += _table(_contrast_table(primary)) + '\n![七项区间](figures/registered-seven-contrasts.png)\n\n'
    body += ('七项各99.2857143%双侧区间、名义95%Bonferroni家族目标。固定10,000次、seed20261024，'
             '六业务各五个内容有放回抽五次，所有部署/遮蔽/方法共享内容乘数；各部署×遮蔽先合五折完整六类混淆，'
             '再计算U宏F1并对12单元等权。C→U假阳性保留，不能改成U二分类。\n\n'
             '交互按RR−PR−RP+PP逐抽样组合四列F1，再取分位数，不相减区间。'
             '其他对比及S/L-P只描述，不从最好新臂补造确认性比较。不把F1回升除以旧差距当均值责任百分比。\n\n')
    body += '## 8. 部署与业务分项\n\n描述性分项，不扩大统计家族。\n\n'
    body += _table(_metrics(deployment)) + '\n'
    b = business.pivot(index='label_id', columns='arm', values='F1').reindex(LABELS)[ARMS] * 100
    b.index = SHORT
    body += '每业务只使用其作为U的遮蔽组，不与其C成绩混合。\n\n' + _table(b.reset_index(names='business')) + '\n'
    body += '## 9. 完整错误流向及修复/新增\n\n'
    totals = crossings.groupby('arm', sort=False)[['U_correct', 'U_to_C', 'U_to_U_error',
                                                 'C_correct', 'C_to_U', 'C_to_C_error']].sum().reset_index()
    body += _table(totals, 0) + '\n'
    fs = flips.groupby(['candidate', 'reference', 'is_U'], sort=False)[['repaired', 'added_error', 'changed']].sum().reset_index()
    fs['net_correct'] = fs.repaired - fs.added_error
    body += _table(fs, 0) + '\n'
    body += ('旧117仅是Post原本正确而P错误的固定子集；还须保留旧P独有25正确、双对267及双错71。'
             'C-F1变化小不等于C正确率无损，precision/recall及错误去向必须共同阅读。\n\n')
    body += '## 10. 旧四格与H/T/Q/bias分数核算\n\n'
    body += _table(pd.DataFrame([dict(quadrant=q, rows=n) for q, n in quadrant_receipt['strata'].items()]), 0) + '\n'
    body += _table(qsummary) + '\n![旧117与25](figures/old-117-25-retention.png)\n\n'
    body += ('对全部480U固定旧PP最强非真竞争类k，平局取最小类别索引；即使PP原本正确也有固定竞争类。'
             '同一k用于所有新旧方法，不根据新方法改变竞争对象。预测阶段不使用真类/k，只存旧PP/RR六类全部块分数；'
             '全预测封存后才选取y/k。\n\n')
    body += r"$$D=m_{PP}(y,k)-m_{RR}(y,k)=D_{H96}+D_{T11}+D_{Q60}+D_b.$$" + '\n\n'
    body += (f"分块及旧分数加法核验最大绝对误差 {quadrant_receipt['block_score_and_margin_max_absolute_error']:.4g}。"
             '这是固定坐标下已学分数的加法描述，不是特征物理因果、互信息或错误责任比例；不能据此删块或重训。\n\n')
    block_summary = bm.groupby('old_quadrant', sort=False)[['D_H96', 'D_T11', 'D_Q60', 'D_bias', 'D_sum']].agg(['mean', 'median'])
    block_summary.columns = ['_'.join(c) for c in block_summary.columns]
    body += _table(block_summary.reset_index()) + '\n'
    body += '## 11. 材料核验与固定参数Jensen诊断\n\n'
    scalars = _scalar_table(material)
    error_cols = [c for c in scalars if c.endswith('_error') or c.endswith('_relative_error')]
    if error_cols:
        rows = []
        for c in error_cols:
            values = pd.to_numeric(scalars[c], errors='coerce').dropna()
            if len(values):
                rows.append(dict(check=c, observations=len(values), maximum=float(values.max())))
        body += _table(pd.DataFrame(rows)) + '\n'
    body += ('完整材料标量核验、300拟合及300旧端点兼容表见[材料与训练附表](material-interventions.md)。'
             '均值交换中心化向量不变比仅协方差一致更强；Pavg保留父间/内容间/源间结构，只去掉父内八视图波动。\n\n'
             '固定线性参数下平均视图CE不小于父均值CE，这是凸性核验；不保证平均后重训的H-F1更好。'
             '表征层负值未被裁剪，新的移位向量不宣称物理合法。\n\n')
    if material_figures:
        body += ('![父间与父内视图方差](figures/parent-and-view-variance.png)\n\n'
                 '上述trace是训练材料在固定标准坐标下的总体方差分解，不是H错误或因果责任分解。\n\n')
    body += '## 12. C代价与概率质量\n\n'
    costs = [dict(arm=v['arm'], overall_C_cost_pp=100 * v['overall_C_F1_cost'],
                  **{p + '_cost_pp': 100 * v['deployment_C_cost'][p] for p in PROTOCOLS}, passed=v['passed'])
             for v in cost['arms']]
    body += _table(pd.DataFrame(costs)) + '\n'
    body += ('正代价表示相对S损失；总体1个百分点/各部署2个百分点为实践筛查，不是统计非劣效证明，也不用于事后删臂。'
             'CE、Brier、错误置信度与分类决策分别报告，不将某项改善外推为全面改善。\n\n')
    body += '## 13. 合法C的输入来源诊断\n\n'
    body += ('附属来源诊断状态：' + ('已完整封存' if source_complete else '尚未完整封存') + '。详情见[source-input-diagnostics.md](source-input-diagnostics.md)。\n\n')
    body += _source_core_summary() + '\n'
    body += ('同核下S/T/B有符号分解区分输入路径与使用目标pre后的误差，但范数不能作为责任份额相加。'
             '各fold尺度/CORAL/probe排除held内容；不使用含held真值的full-C平移；目标C-pre与held-post具有分离权限。'
             '主材料不因C诊断误差大小或H成绩改变。\n\n')
    body += '## 14. 独立复核与结项边界\n\n'
    verification = read(verify_path)
    body += (f"NumPy独立统计复核通过，bootstrap最大差 {verification['errors']['bootstrap']:.3g}，"
             f"七项区间最大差 {verification['interval_max_error']:.3g}。未重新读取H特征进行评分核验。\n\n")
    body += ('RP修复PP仅说明这一材料位置干预在固定程序中有用途；相对RR/RG的比较回答其他问题，不能相互替代。'
             '区间跨零不等效，位置和剩余结构可能交互，不能把某个F1增量换算成生成器错误的百分比。'
             '相同正则有助于隔离本轮材料干预，但不是各材料的信息论上限。\n\n'
             '30内容H已多次研究，本轮仍为同批历史队列内部评价，不是外部盲测。完成后冻结十臂/七项家族，'
             '不自动追加MoE、傅里叶、更多生成视图、种子或正则网格。\n')
    docs = []
    for name in ['complete-report.md', 'design-steps-results-analysis.md']:
        p = DOC / name
        textfile(p, body)
        docs.append(p)
    aux = '# MGD1 材料、拟合与旧端点兼容\n\n## 材料核验\n\n' + _table(_scalar_table(material))
    aux += '\n## 300新主LR\n\n' + _table(_scalar_table(fits))
    aux += '\n## 300旧逻辑端点复用\n\n' + _table(_scalar_table(reuse))
    appendices = [('material-interventions.md', aux), ('source-input-diagnostics.md', source_body)]
    errorbody = '# MGD1 旧四格与固定竞争类诊断\n\n' + _table(qsummary)
    errorbody += '\n## 分块贡献：旧分数的加法描述，不是因果比例\n\n' + _table(bm)
    appendices.append(('error-quadrants-and-margins.md', errorbody))
    deploybody = '# MGD1 全部署/遮蔽/业务结果\n\nF1为比例，scope明确C/U。\n\n'
    deploybody += _table(cells) + '\n## 逐业务\n\n' + _table(classes)
    appendices.append(('deployment-business-results.md', deploybody))
    cmtext = '# MGD1 完整六类混淆矩阵\n\n行真值、列预测；每方法汇总1,440角色化预测，不是1,440不同访问。\n\n'
    for arm in ARMS:
        cm = confusion[confusion.arm == arm].groupby(['true_label', 'predicted_label'])['count'].sum().unstack('predicted_label')
        cm = cm.reindex(index=range(6), columns=range(6), fill_value=0)
        cm.index, cm.columns = SHORT, SHORT
        cmtext += '## ' + arm + '\n\n' + _table(cm.reset_index(names='truth'), 0) + '\n'
    appendices.append(('confusion-matrices.md', cmtext))
    for name, value in appendices:
        p = DOC / name
        textfile(p, value)
        docs.append(p)
    allfiles = [*docs, *figures]
    write(OUT / 'reports/complete.json', dict(passed=True, report=rel(docs[0]), rows=14400,
        logical_endpoints=600, arms=10, new_training=False, raw_H_feature_reads=0,
        source_diagnostics_complete=source_complete, statistics_complete_sha256=sha(root / 'complete.json'),
        files={rel(p): sha(p) for p in allfiles}))
    return dict(passed=True, report=rel(docs[0]), files=[rel(p) for p in allfiles])
