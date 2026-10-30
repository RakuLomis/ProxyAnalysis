"""PTP1 detailed Chinese design, execution and complete-result report.

Reporting consumes sealed results and metadata only.  It does not fit, select,
alter a prototype, or read H-pre/target-U training values.
"""
if __package__:
    from .common import *
else:
    from common import *


def _evaluate_module():
    if __package__:
        from . import evaluate
    else:
        import evaluate
    return evaluate


def _table(d, digits=6):
    if len(d) == 0:
        return '无本范围记录。'
    return d.to_markdown(index=False, floatfmt='.' + str(digits) + 'f')


def _md(path, body):
    path = Path(path)
    require(path.resolve().is_relative_to(DOC.resolve()), 'Report outside new documentation root')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding='utf-8')


def _family_text(primary):
    pos = [r['reference'] for r in primary['comparisons'] if r['positive_increment']]
    neg = [r['reference'] for r in primary['comparisons'] if r['negative_increment']]
    unsure = [r['reference'] for r in primary['comparisons']
              if not r['positive_increment'] and not r['negative_increment']]
    text = []
    if pos:
        text.append('相对 ' + '、'.join(pos) + ' 的预登记99%区间完全为正')
    if neg:
        text.append('相对 ' + '、'.join(neg) + ' 的区间完全为负')
    if unsure:
        text.append('相对 ' + '、'.join(unsure) + ' 的区间包含零，增量尚不确定')
    return '；'.join(text) + '。'


def _figures(pooled, deployment, primary):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9,
                         'pdf.fonttype': 42, 'svg.fonttype': 'none', 'savefig.dpi': 180})
    folder = DOC / 'figures'
    folder.mkdir(parents=True, exist_ok=True)
    paths, order = [], pooled.set_index('arm').loc[ARMS]
    colors = ['#2166ac' if arm == 'P-Proto-Cal' else '#777777' for arm in ARMS]
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.3), layout='constrained')
    for ax, metric, title in zip(axes, ['F1_U', 'CE_U', 'Brier_U'],
                                ['Uncalibrated-business F1 (%)', 'U cross entropy', 'U Brier']):
        vals = order[metric] * (100 if metric == 'F1_U' else 1)
        ax.bar(np.arange(len(ARMS)), vals, color=colors)
        ax.set_xticks(np.arange(len(ARMS)), ARMS, rotation=55, ha='right')
        ax.set_title(title)
        ax.grid(axis='y', alpha=.2)
        ax.set_axisbelow(True)
    for ext in ['png', 'pdf']:
        p = folder / ('pooled-results.' + ext)
        fig.savefig(p)
        paths.append(p)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4.3), layout='constrained')
    for index, c in enumerate(primary['comparisons']):
        ax.plot(100 * np.array([c['CI_low'], c['CI_high']]), [index, index], color='#2166ac', lw=2)
        ax.scatter(100 * c['delta_F1_U'], index, color='#2166ac', zorder=3)
    ax.axvline(0, color='.4', lw=1)
    ax.set_yticks(range(5), [c['reference'] for c in primary['comparisons']])
    ax.invert_yaxis()
    ax.set_xlabel('P-Proto-Cal minus reference: delta U F1 (percentage points)')
    ax.set_title('Registered five-comparison family: 99% intervals')
    ax.grid(axis='x', alpha=.2)
    for ext in ['png', 'pdf']:
        p = folder / ('registered-intervals.' + ext)
        fig.savefig(p)
        paths.append(p)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(9, 4.6), layout='constrained')
    for arm in ARMS:
        vals = deployment[deployment.arm == arm].set_index('target').loc[PROTOCOLS, 'F1_U']
        ax.plot(PROTOCOLS, 100 * vals, marker='o', lw=1.5, label=arm)
    ax.set_ylabel('U F1 (%)')
    ax.grid(alpha=.2)
    ax.legend(ncol=2, fontsize=8)
    for ext in ['png', 'pdf']:
        p = folder / ('deployment-results.' + ext)
        fig.savefig(p)
        paths.append(p)
    plt.close(fig)
    return paths


def _gamma_table():
    """Read selection metadata when present; never materialize a model tensor."""
    folder = OUT / 'selection'
    choices = []
    for filename in ['gamma-selections.parquet', 'selections.parquet', 'selected.parquet', 'choices.parquet']:
        p = folder / filename
        if p.exists():
            frame = pd.read_parquet(p)
            for col in ['gamma', 'selected_gamma']:
                if col in frame:
                    require(len(frame) == 60, 'Shared gamma selection coverage in report')
                    return frame.groupby(col).size().reset_index(name='roles')
    for p in sorted(folder.glob('*/choice.json')):
        m = read(p)
        if 'gamma' in m or 'selected_gamma' in m:
            choices.append(m.get('gamma', m.get('selected_gamma')))
    if choices:
        require(len(choices) == 60, 'Shared gamma metadata role coverage')
        return pd.Series(choices, name='gamma').value_counts().sort_index().rename_axis('gamma').reset_index(name='roles')
    return pd.DataFrame(columns=['gamma', 'roles'])


def _metadata_costs():
    rows = []
    for p in sorted((OUT / 'models').rglob('P-Matched-LR.json')):
        m = read(p)
        opt = m.get('optimizer', m.get('numeric', {}))
        if not isinstance(opt, dict):
            continue
        if opt:
            rows.append(dict(path=rel(p), role_id=m.get('role_id', p.parent.name),
                seconds=float(opt.get('seconds', 0)),
                lbfgs_updates=int(opt.get('lbfgs_updates', 0)),
                newton_updates=int(opt.get('newton_updates', 0)),
                max_gradient=float(opt.get('max_gradient', 0))))
    return pd.DataFrame(rows)


def _diagnostic_inventory():
    rows = []
    folder = OUT / 'diagnostics'
    if not folder.exists():
        return pd.DataFrame(columns=['artifact', 'rows', 'columns'])
    for p in sorted(folder.rglob('*.parquet')):
        # Metadata-only Arrow footer inventory; no tensor or pre materialization.
        import pyarrow.parquet as parquet
        metadata = parquet.ParquetFile(p)
        rows.append(dict(artifact=rel(p), rows=metadata.metadata.num_rows,
                         columns=', '.join(metadata.schema_arrow.names)))
    return pd.DataFrame(rows)


def run():
    ev = _evaluate_module()
    with stage('P4_complete_report'):
        endpoints, expected_rows = ev._counts()
        for name in ['models', 'predictions', 'scores']:
            ev._seal(OUT / name / 'complete.json')
        verification = read(OUT / 'verification.json')
        require(verification['passed'] is True, 'Independent verification must precede complete report')
        pooled = pd.read_parquet(OUT / 'scores/pooled.parquet')
        deploy = pd.read_parquet(OUT / 'scores/deployment.parquet')
        mask = pd.read_parquet(OUT / 'scores/deployment-mask.parquet')
        classes = pd.read_parquet(OUT / 'scores/classes.parquet')
        business = pd.read_parquet(OUT / 'scores/business-U.parquet')
        flips = pd.read_parquet(OUT / 'scores/error-flips.parquet')
        crossings = pd.read_parquet(OUT / 'scores/C-U-crossings.parquet')
        primary, costs = read(OUT / 'scores/primary.json'), read(OUT / 'scores/C-cost.json')
        order = pooled.set_index('arm').loc[ARMS].reset_index()
        figures = _figures(pooled, deploy, primary)
        flip_summary = flips.groupby(['candidate', 'reference', 'is_U']).agg(
            repaired=('repaired', 'sum'), added_error=('added_error', 'sum'),
            changed=('changed', 'sum'), rows=('repaired', 'size')).reset_index()
        costtable = pd.DataFrame([dict(arm=item['arm'], overall_C_F1_cost=item['overall_C_F1_cost'],
            passed=item['passed'], **{p: item['deployment_C_cost'][p] for p in PROTOCOLS}) for item in costs['arms']])
        gamma = _gamma_table()
        fitcost = _metadata_costs()
        diagnostics = _diagnostic_inventory()
        ledgerpath = OUT / 'cost-ledger.json'
        ledger = read(ledgerpath) if ledgerpath.exists() else {}
        stages = pd.DataFrame(ledger.get('stages', []))
        if len(stages):
            stages = stages[[k for k in ['stage', 'status', 'seconds', 'unix'] if k in stages]]
        save(fitcost, OUT / 'reports/matched-LR-costs.parquet')
        save(gamma, OUT / 'reports/gamma-selection-counts.parquet')
        save(diagnostics, OUT / 'reports/diagnostic-inventory.parquet')
        maincols = ['arm', 'F1_U', 'F1_C', 'F1_all', 'CE', 'CE_U', 'CE_C',
                    'Brier', 'Brier_U', 'Brier_C', 'worst_deployment_F1_U']
        percent = order[maincols].copy()
        for col in ['F1_U', 'F1_C', 'F1_all', 'worst_deployment_F1_U']:
            percent[col] *= 100
        compare = pd.DataFrame(primary['comparisons'])
        for col in ['delta_F1_U', 'CI_low', 'CI_high']:
            compare[col] *= 100
        body = '# PTP1 配对漂移驱动类别原型传输：完整实验报告\n\n'
        body += '日期：2026-10-24。状态：全部60正式角色、八臂、480逻辑端点与11,520条H-post预测完成封存及独立统计复核。\n\n'
        body += '## 1. 研究问题与结果摘要\n\n'
        body += ('本轮直接检验：利用合法目标C的真实pre/post关联预测目标post类别位置，能否构成更好的post-only六分类规则。'
                 '唯一主候选为P-Proto-Cal；不与S融合、不新增small槽、不压制跨侧变化方向。CC1生成器及历史结果保持不变。\n\n')
        body += _family_text(primary) + '\n\n'
        body += '下表F1列为百分数；CE、Brier保留原值，越低越好。\n\n' + _table(percent) + '\n\n'
        body += '![总体分类与概率质量](figures/pooled-results.png)\n\n'
        body += '## 2. 数据、分类对象与任务隔离\n\n'
        body += ('分类对象为一次访问。固定六业务、30个全局内容、四TCP部署SS/VLESS/Trojan/VMess、每内容四重复，'
                 '共480次不同访问及23,566对共同有效排他TCP连接。五个内容外折×四目标部署×三个业务遮蔽形成60正式角色。'
                 '同一内容在全部部署、重复、两侧和内部连接上整体划分，没有随机拆flow。\n\n'
                 '每正式角色：三源24训练内容×四重复=288源访问；目标C四业务16内容64访问；目标U训练部分两业务8内容32访问的两侧数值禁用。'
                 'H为全局留出六内容24访问，只以post进入冻结分类器。每臂1,440条角色化H预测仍对应480次不同访问，不把重复角色、生成视图或连接当独立样本。\n\n'
                 '合法源内任务为每正式角色两个，共120个；每作用域两个源部署18训练内容144访问、伪目标C12内容48访问，'
                 'query六内容24访问，其中U八访问。每正式角色用于共同gamma选择的U-query只有16次访问、四内容。'
                 '实际目标部署不参与源内query；role_target与query_deployment分别记账。\n\n')
        body += '六业务：' + '；'.join(LABELS) + '。\n\n'
        body += '## 3. 八臂、训练资源与推理结构\n\n'
        arms = pd.DataFrame([
            ['S', '历史StrongPost', '原三槽post风险', '认证引用60'],
            ['L-P', '历史CC1 CC-P-V', '原small生成风险，非H96 P-small', '认证引用60'],
            ['P-Proto-Cal', '真实C中心；U为P-V源预测中心＋自身平移', '共享post协方差LDA', '解析构造60'],
            ['P-Proto-0', '真实C中心；U为P-V源预测中心，不平移', '共享post协方差LDA', '解析构造60'],
            ['G-Proto-Cal', '真实C中心；U为匿名G-V源预测中心＋自身平移', '共享post协方差LDA', '解析构造60'],
            ['Post-Proto-Cal', '真实C中心；U为源post-CORAL中心＋自身平移', '共享post协方差LDA', '解析构造60'],
            ['RawPre-Proto-Cal', '真实C中心；U为源pre中心＋自身平移', '共享post协方差LDA', '解析构造60'],
            ['P-Matched-LR', '与P-Proto-Cal相同校准材料', '原风险CUDA LR，无白化', '新拟合60'],
        ], columns=['方法', '类别中心或训练材料', '分类器', '正式端点'])
        body += _table(arms) + '\n\n'
        body += ('输入固定Z167-POS=H96＋T11＋Q60-POS。均值和总体标准差只由合法真实源post与目标C-post拟合，'
                 '标准差≤1e-12取1，无新增裁剪或特征重选。没有IP、端口、SNI、URL字符串、协议身份或C/U身份分类输入。\n\n'
                 '所有八臂推理只读取167维post；原型分类器是线性判别函数，不调用生成器、不获取该测试访问的pre。'
                 'RawPre/G虽然训练使用另一侧信息，推理接口仍是post-only。纯post训练控制是Post-Proto-Cal和S。\n\n')
        body += '## 4. 生成、原型与内容外平移的具体步骤\n\n'
        body += ('1. 认证历史完整P/G核、M8源视图和C四折子核。只从权威完成索引取得来源，不现场补白名单；'
                 'CMA1旧held目标C-pre云不复用为本轮held源C-pre云。\n'
                 '2. 每源父访问生成八个完整连接集合，按原12维必要可行域解码并分别汇聚167维后求视图均值，'
                 '再对源部署、内容、重复等权聚合类别中心。禁止先平均pre或生成原子再分箱。\n'
                 '3. C四折子核在排除held目标内容后封存，再用同内容源pre作新query。Post控制也逐折排除held内容重新拟合尺度和CORAL；'
                 'RawPre不借用P/G映射。\n'
                 '4. 每折预测中心封存后才读取对应真实held C-post中心，在原始167维单位计算真实减预测误差。'
                 '先按每类内容等权、再四个C业务等权得到各方法独立平移，最后转换到完整作用域尺度。\n'
                 '5. 仅U中心施加本方法平移，C中心始终用真实C中心。强度固定1，不根据H启用或裁剪。\n\n'
                 '正式四折各held四内容，每C类一个；源内四折各held三内容、缺一个C业务，按实际存在的cell汇总，'
                 '不补零也不改成三折。该安排保留K=8及donor-LOCO资格。\n\n'
                 '校准是分类坐标上的共同平移，不声称其为精确协议开销；平移后原型不强制处于物理摘要可行域，不做隐含截断。\n\n')
        body += '## 5. 共同度量、选择和匹配LR配置\n\n'
        body += ('每部署×业务内按内容及重复等权计算归一化总体中心矩，再业务等权、业务内可见部署等权汇总Sigma_post。'
                 '不把跨部署均值差并入类内噪声，不以默认n−1替换这个协方差公式。\n\n'
                 '`Sigma_gamma=(1-gamma)Sigma_post+gamma*trace(Sigma_post)/167*I`，gamma固定候选0.25/0.5/0.75/1。'
                 '只由每正式角色两个合法源内Post-Proto-Cal的U-query CE选择一次，任务等权；1e-12内并列取较大gamma。'
                 '同角色五个原型臂共享尺度、协方差和gamma，不给P/G单独挑度量。\n\n'
                 'LDA同时解`Sigma_gamma w_y=mu_y`，bias为`−0.5 mu_y^T w_y+log(1/6)`；使用Cholesky与线性求解，不显式求逆。'
                 'H上比较全部六类分数，不能事先判断该访问属于C还是U。\n\n'
                 'P-Matched-LR每角色832行：64真实C-post＋96个U源父访问各八视图。C类每访问质量1/(6×16)，'
                 'U类每父访问质量1/(6×48)，每view再除8；总质量1、各类1/6，损失不再除行数。'
                 '其类均值须与P-Proto-Cal中心一致。目标为加权CE＋0.0005(1+t_r)||W||²，bias不惩罚；'
                 't由历史S认证来源冻结，不重新选择、不默认全为4。LDA/LR材料相同，但统计假设和风险不同。\n\n')
        body += '共同gamma选择分布：\n\n' + _table(gamma) + '\n\n'
        if gamma.empty:
            body += '具体gamma记录以封存selection资产为准；当前报告读取器未发现聚合选择表，不据模型张量反推。\n\n'
        body += '## 6. 工程执行、数值门与权限屏障\n\n'
        body += ('P0完成注册、资产兼容、源码冻结、控制文件读回和最小启动/退出；P1固定f0/G0四部署，不按业务成绩选样，'
                 '以gamma=0.5作工程原型，并对固定i0源内任务验证四点度量。先导不以局部F1或恢复误差为放行门。\n\n'
                 'P2补全120源内Post作用域和480解析候选、60共同gamma选择，再构造全部正式原型和匹配LR。'
                 '全部480模型端点封存后读取H-post投影；全部11,520预测封存后才读取H标签统一评分。\n\n'
                 '依赖沿用Pytorch312，pandas/Arrow先于Torch导入，实际数值计算CUDA float64。LR保留原目标、'
                 '最多1024 LBFGS＋32 Newton、max_iter=4000/max_eval=20000、原坐标最大梯度≤1e-5、目标/梯度重放<1e-10。'
                 'LDA保留协方差对称门、tau>1e-12、Cholesky状态、线性方程相对残差≤1e-10、'
                 '仿射分数与马氏形式一致性及概率和≤1e-12；不为难角色追加jitter或放宽门。\n\n')
        body += '## 7. 完整H主比较与统计口径\n\n'
        body += ('每部署×遮蔽先合并五折为120预测的完整6×6混淆矩阵，再取U两类/C四类F1，最后12个cell等权。'
                 '保留C→U误报对U precision的影响，不改成简化二分类。CE、Brier分别报告all/U/C。\n\n'
                 '六业务各五内容分层重采样，30个全局内容共享重数，10,000次bootstrap，seed=20261024。'
                 '五项主比较每项99%双侧区间属于同一主家族。L-P与P-Matched-LR只作描述，不补造显著性。\n\n')
        body += '下面增量和区间单位为百分点：\n\n' + _table(compare) + '\n\n'
        body += '![五项主比较](figures/registered-intervals.png)\n\n'
        body += '## 8. 部署、业务、C/U竞争与错误翻转\n\n'
        body += '### 8.1 部署分项（遮蔽等权；数值为比例）\n\n' + _table(deploy) + '\n\n'
        body += '![部署分项](figures/deployment-results.png)\n\n'
        body += '### 8.2 逐业务U-F1（只含该类被遮蔽为U的组合；比例）\n\n' + _table(business) + '\n\n'
        body += ('完整逐业务表在`classes.parquet`明确标注scope=C/U；不能将跨三个遮蔽平均、混合C/U的逐类数值称为纯U表现。\n\n'
                 '### 8.3 修复错误与新增错误\n\n角色化预测可能在多个遮蔽及比较中复用，以下计数不是新增独立采集。\n\n')
        body += _table(flip_summary) + '\n\n'
        cross = crossings.groupby('arm', sort=False)[['C_to_U', 'U_to_C', 'C_to_C_error', 'U_to_U_error']].sum().reset_index()
        body += '### 8.4 C/U竞争边界（角色化错误计数）\n\n' + _table(cross) + '\n\n'
        body += '### 8.5 C实践代价\n\n'
        body += ('相对S总体C-F1代价不超过1pp，每部署三个遮蔽等权后不超过2pp。该筛查不表示每个cell都安全，也不是统计非劣检验；'
                 '不据此回选另一个H方法。下表代价为比例。\n\n') + _table(costtable) + '\n\n'
        body += '## 9. 原型与校准诊断索引\n\n'
        body += ('完整C预测中心、内容外误差、P/G/Post/Raw独立平移、各块欧氏/共同马氏距离及类间margin按封存诊断产物保留。'
                 '若包含H-post类均值误差，只能在预测与评分封存后作离线诊断，不读取H-pre，不回写训练/原型/平移或gamma。'
                 '少量H内容均值不是精确目标分布。\n\n') + _table(diagnostics) + '\n\n'
        body += '## 10. 活动预算、拟合成本与独立核验\n\n'
        body += ('批准先导上限1小时、完整轮累计活动上限8小时、保守预计门6.4小时，包含认证、失败、先导和收尾。'
                 '新增源OOF主规模为184,320访问视图行；300个LDA不是全轮成本，不能只按60个小LR估时。'
                 '并发时每模型耗时相加不等于墙钟时间，缓存复用也不等于新增独立数据。\n\n')
        body += '已完成阶段的活动台账（报告自身最终成本由上层完成收据追加）：\n\n' + _table(stages) + '\n\n'
        body += '匹配LR已保存优化器元数据：\n\n' + _table(fitcost) + '\n\n'
        body += '独立核验收据：\n\n```json\n' + json.dumps(verification, ensure_ascii=False, indent=2) + '\n```\n\n'
        body += '## 11. 结论层级与结束范围\n\n'
        body += (_family_text(primary) + '\n\n'
                 'P相对S及Post控制的比较回答整体效力，相对G回答精确对应管线增量，相对未校准P回答共同平移用途。'
                 '相同材料LR检验读出方式，但不属于新确认性家族。中心误差降低不代替分类增益，'
                 '区间跨零不表示等效；U改善也须与C代价、概率质量同时报告。\n\n'
                 '这是同批历史数据上的完整内部评价，H已被前序研究使用；固定模型bootstrap不是外部验证。'
                 '本轮不自动推广至Hy2/共享carrier、未见配置、异批次、真实DIRECT或无索引在线访问分段。'
                 '不根据结果继续扩大gamma、改变平移、重选业务或覆盖旧结果。\n\n')
        body += '## 12. 产物索引\n\n'
        body += ('- `models/complete.json`：480逻辑端点，300新LDA、60新LR及120历史引用。\n'
                 '- `selection/`：120合法源内作用域、480个gamma候选、60共同选择。\n'
                 '- `predictions/`：11,520完整概率/logp/logit、历史概率重放和读取屏障。\n'
                 '- `scores/`：总体、部署×遮蔽、逐类scope、完整混淆、跨C/U错误、内容错误、五项主区间及共享bootstrap。\n'
                 '- `diagnostics/`：原型、独立平移和来源诊断；不是新训练材料。\n'
                 '- `verification.json`：独立NumPy概率、混淆、误差翻转和固定bootstrap复算。\n')
        path = DOC / 'complete-report.md'
        _md(path, body)
        appendix = DOC / 'deployment-mask-results.md'
        _md(appendix, '# PTP1 部署×遮蔽完整结果\n\n数值为比例；全部五折合并后评分。\n\n' + _table(mask) + '\n')
        classpath = DOC / 'business-scope-results.md'
        _md(classpath, '# PTP1 逐部署×遮蔽×业务结果\n\n明确区分该业务在本遮蔽中属于C还是U。\n\n' + _table(classes) + '\n')
        files = {rel(p): sha(p) for p in [path, appendix, classpath, *figures]}
        for p in (OUT / 'reports').glob('*.parquet'):
            files[rel(p)] = sha(p)
        write(OUT / 'reports/complete.json', dict(passed=True, report=rel(path), report_sha256=sha(path),
              roles=60, endpoints=endpoints, predictions=expected_rows, files=files,
              no_new_training=True, no_H_pre=True, no_target_U_training=True))
        progress('PTP1_complete_report', report=rel(path), primary=primary['comparisons'])
        return path
