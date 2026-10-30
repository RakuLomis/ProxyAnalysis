"""CC1 Chinese full report and honest engineering closeout, without training."""
from common import *
from evaluate import CANDIDATE, COMPARISONS, EXPLORATORY


def table(d):
    return d.to_markdown(index=False, floatfmt='.6f') if len(d) else '本阶段没有可报告的记录。'


def _read_if(path, default=None):
    return read(path) if path.exists() else ({} if default is None else default)


def _verify(path):
    marker = read(path)
    require(marker.get('passed') is True, 'Report requires an accepted complete phase')
    for p, h in marker.get('files', {}).items():
        checked(ROOT/p, h, 'report-sealed-input')
    return marker


def _inventory():
    outer, probes, kernels, statuses = [], [], [], []
    for folder, rows in [(OUT/'models/outer', outer), (OUT/'models/probe', probes)]:
        for p in folder.rglob('*.pt'):
            side = p.with_suffix('.json')
            info = _read_if(side)
            log = info.get('optimizer', {})
            rows.append(dict(path=rel(p), role_id=info.get('role_id', ''),
                             arm=info.get('arm', p.stem), t=info.get('t', log.get('t')),
                             accepted=bool(log.get('accepted', False)),
                             max_gradient=log.get('max_gradient'),
                             objective=log.get('objective'),
                             lbfgs_updates=log.get('lbfgs_updates'),
                             newton_updates=log.get('newton_updates'),
                             function_evaluations=log.get('function_evaluations'),
                             seconds=log.get('seconds')))
    for p in (OUT/'kernels').rglob('complete.json'):
        info = read(p)
        if info.get('passed'):
            kernels.append(dict(path=rel(p), task_id=info.get('task_id'),
                                kind=info.get('kind'), logical_ridge=info.get('logical_ridge', 0),
                                seconds=info.get('seconds', 0)))
    for p in (OUT/'stages').glob('*.json'):
        info = read(p)
        statuses.append(dict(stage=p.stem, passed=info.get('passed', False),
                             seconds=info.get('seconds')))
    return dict(outer_models=pd.DataFrame(outer), source_probes=pd.DataFrame(probes),
                kernels=pd.DataFrame(kernels), stages=pd.DataFrame(statuses))


def _failures():
    rows = []
    for p in sorted((OUT/'failures').glob('*.json')):
        info = read(p)
        # Never dump failed query-pre atomic records, raw tensors or a complete
        # worker payload into the human report.
        rows.append(dict(file=rel(p), exception_type=info.get('type', ''),
                         reason=info.get('exception', info.get('error', '')),
                         task_id=info.get('task_id', ''), method=info.get('method', ''),
                         automatic_retry=info.get('automatic_retry', False)))
    return pd.DataFrame(rows)


def _phase_table():
    paths = [
        ('契约', 'manifests/seal.json'),
        ('固定先导模型', 'pilot/source-models-complete.json'),
        ('固定先导生成', 'pilot/source-predictions-complete.json'),
        ('固定先导真实post预测', 'pilot/source-real-predictions-complete.json'),
        ('固定先导离线评分', 'pilot/source-diagnostics-complete.json'),
        ('工程预算放行', 'pilot/promotion.json'),
        ('120源内模型/池/探针', 'source-models-complete.json'),
        ('120源内生成预测', 'source-predictions-complete.json'),
        ('120源内真实post预测', 'source-real-predictions-complete.json'),
        ('120源内离线诊断', 'source-diagnostics-complete.json'),
        ('正式全部模型', 'models/complete.json'),
        ('正式全部H-post预测', 'predictions/complete.json'),
        ('正式统一H评分', 'scores/complete.json')]
    rows = []
    for name, path in paths:
        p = OUT/path
        info = _read_if(p)
        rows.append(dict(phase=name, marker=path, exists=p.exists(),
                         passed=bool(info.get('passed', info.get('complete', False))),
                         tasks=len(info.get('task_ids', []))))
    return pd.DataFrame(rows)


def _cost_section(inventory):
    ledger = _read_if(OUT/'cost-ledger.json')
    pilot = _read_if(OUT/'pilot/promotion.json')
    concurrency = _read_if(OUT/'pilot/concurrency.json')
    counts = dict(accepted_outer_files=len(inventory['outer_models']),
                  source_probe_files=len(inventory['source_probes']),
                  kernel_completed_scopes=len(inventory['kernels']),
                  registered_main_LR_cap=540, registered_engineering_LR_cap=100,
                  registered_logical_Ridge_cap=5400,
                  engineering_LR_fits=concurrency.get('additional_LR_fits', 0),
                  activity_seconds_recorded=ledger.get('activity_seconds'),
                  pilot_activity_seconds_recorded=ledger.get('pilot_seconds'),
                  full_cap_seconds=28800, pilot_cap_seconds=3600,
                  forecast_gate_seconds=23040)
    if len(inventory['kernels']):
        counts['completed_kernel_logical_Ridge'] = int(inventory['kernels'].logical_ridge.sum())
    return ('### 已登记与实际计算量\n\n```json\n' +
            json.dumps(counts, ensure_ascii=False, indent=2) + '\n```\n\n'
            '上述文件数、逻辑拟合数和物理求解次数不是同一数量。兼容缓存复用不增加独立数据；'
            '源内LOCO、生成64视图、聚合和审计均占用活动预算，不能仅按420个最终小LR估算。'
            '报告撰写时最新活动值以cost-ledger为准，结束前尚未记账的当前阶段须由主调最终补记。\n\n'
            '### 工程及预算先导记录\n\n```json\n' +
            json.dumps(pilot, ensure_ascii=False, indent=2) + '\n```\n\n'
            '### CUDA并发实测\n\n```json\n' +
            json.dumps(concurrency, ensure_ascii=False, indent=2) + '\n```\n\n'
            '并发仅改变数值执行，不新增方法候选；只有通过参数与原目标重放且吞吐更优的配置才启用。'
            '先导GPU占用不等于整个运行的平均占用；未监测的阶段不补造利用率。\n')


def _source_section():
    marker = OUT/'source-diagnostics-complete.json'
    path = OUT/'source-diagnostics/summary.parquet'
    if not marker.exists() or not path.exists():
        return ('完整120任务源内诊断尚未形成接受封存；不把固定四任务pilot或部分内容当作完整结果。\n', None)
    info = _verify(marker)
    require(info['task_count'] == 120 and info.get('source_only') is True,
            'Full source diagnostic report scope changed')
    d = pd.read_parquet(path)
    overall = d[d.summary_level == 'overall'].copy()
    cols = [c for c in ['method', 'subset', 'tasks', 'query_exposures', 'visits', 'contents',
        'ALL167_crps_mean_standardized', 'ALL167_energy', 'T11_crps_mean_standardized',
        'Q60_crps_mean_standardized', 'ALL167_coverage80', 'ALL167_coverage90',
        'margin_MSE', 'expected_CE', 'real_CE', 'signed_CE_gap',
        'absolute_expected_CE_gap', 'zero_mass_expected_MAE',
        'mean_vs_center_MSE_standardized'] if c in overall]
    body = ('这部分是120个**合法源内伪目标任务**的离线共同真值诊断，不是实际目标H结果。'
            '每任务18训练内容、两个源144访问、伪目标C48访问、query24访问；'
            'query有16次校准业务新内容访问和8次未校准业务新内容访问。'
            '实际外层目标整部署不参与这些任务。\n\n'
            'query内容从中心、其每个LOCO残差donor、尺度、CORAL及固定t=4探针全部排除。'
            '生成前封存全部模型/池/探针，真实post在生成封存后打开，标签仅在完整预测后评分。'
            'M=64评分流与M=8训练流独立；所有draw仍归于原访问，不是新内容。\n\n' +
            table(overall[cols]) + '\n\n'
            'CRPS与energy采用有限经验分布的M² V统计量；coverage是有限预测集合的描述值，'
            '不是潜在连续信道的严格覆盖保证。期望CE和真实CE的有符号差、绝对差同时保留；'
            '生成样本更容易被探针识别不等于生成更真实。\n\n'
            'summary.parquet还保存query-deployment、role-target、deployment-cross和business层。'
            '**query_deployment才是该源内查询流量所属部署；role_target仅为组织角色。**'
            '源内科学指标不回写模型、K/M/seed或正式t，也不作为局部显著性放行门。\n')
    return body, overall[cols]


def _confusions():
    main, all_arms = [], []
    for proto in PROTOCOLS:
        for group in MASKS:
            for arm in ARMS:
                p = OUT/'scores/confusion'/proto/group/(arm+'.parquet')
                cm = pd.read_parquet(p)
                text = ('### ' + proto + ' / ' + group + ' / ' + arm + '\n\n' +
                        table(cm) + '\n\n')
                all_arms.append(text)
                if arm == CANDIDATE:
                    main.append(text)
    legend = '\n'.join(str(j) + ': ' + label for j, label in enumerate(LABELS))
    intro = ('# CC1完整混淆矩阵\n\n行是真实类别，pred0–pred5是预测类别；'
             '每矩阵先合并五外折，共120次该部署访问，未只截取U子矩阵。\n\n```text\n' +
             legend + '\n```\n\n')
    textfile(DOC/'confusion-matrices-all.md', intro+''.join(all_arms))
    textfile(DOC/'confusion-matrices-main.md', intro+''.join(main))


def closeout(reason, exception_type=None):
    """Stop report: metadata/counts only; never opens an unsealed query/score."""
    inventory = _inventory()
    phases, failures = _phase_table(), _failures()
    body = ('# CC1执行停止结项记录\n\n'
            '本文件记录工程/预算停止，不代替完整科学评价；原停止文件、已接受端点和旧PQ1/PQ2结果保持原样。\n\n'
            '## 本次停止\n\n```json\n' + json.dumps(dict(
                reason=str(reason), exception_type=exception_type,
                recorded_unix=time.time(), automatic_restart=False), ensure_ascii=False, indent=2) +
            '\n```\n\n## 阶段封存状态\n\n' + table(phases) + '\n\n'
            '没有正式统一H评分封存时，不报告正式H收益；源内四任务先导和120伪目标诊断均不能替代实际H。'
            '没有执行的角色不算回退、失败模型或已完成模型。\n\n'
            '## 原始停止记录索引\n\n' + table(failures) + '\n\n'
            '## 已接受端点与预算\n\n' + _cost_section(inventory) + '\n\n'
            '## 已完成原子阶段\n\n' + table(inventory['stages']) + '\n\n'
            '## 结果适用边界\n\n本轮按固定CC1计划执行，未因停止调整模型、M/K、small质量、正则、数据权限或数值门。'
            '本报告不自行授权恢复。若涉及支持域溢出、权限/哈希冲突、原数值门或预算不足，'
            '须先定位并由用户决定；不自动丢样本、重抽残差、降低精度或跳过G。\n')
    path = DOC/'execution-closeout.md'
    textfile(path, body)
    write(OUT/'closeout-report.json', dict(passed=False, reason=str(reason),
        exception_type=exception_type, report=rel(path), report_sha256=sha(path),
        completed_outer_files=len(inventory['outer_models']),
        completed_source_probe_files=len(inventory['source_probes']),
        formal_score_sealed=(OUT/'scores/complete.json').exists(),
        automatic_restart=False, old_results_modified=False))
    return path


def run():
    _verify(OUT/'scores/complete.json')
    require((OUT/'predictions/complete.json').exists(), 'Report before formal prediction seal')
    pooled = pd.read_parquet(OUT/'scores/pooled.parquet')
    deploy = pd.read_parquet(OUT/'scores/deployments.parquet')
    business = pd.read_parquet(OUT/'scores/business-U.parquet')
    worst = pd.read_parquet(OUT/'scores/worst-deployment.parquet')
    classes = pd.read_parquet(OUT/'scores/classes.parquet')
    flips = pd.read_parquet(OUT/'scores/error-flip-summary.parquet')
    flip_deploy = pd.read_parquet(OUT/'scores/error-flips-by-deployment.parquet')
    flip_business = pd.read_parquet(OUT/'scores/error-flips-by-business.parquet')
    known = pd.read_parquet(OUT/'scores/known-zero-cases.parquet')
    primary = pd.DataFrame(read(OUT/'scores/primary.json')['comparisons'])
    exploratory = pd.DataFrame(read(OUT/'scores/exploratory.json')['comparisons'])
    cost = read(OUT/'scores/C-cost.json')
    primary['interpretation'] = ['区间全正' if row.lower > 0 else
                                 '区间全负' if row.upper < 0 else '仍不确定'
                                 for row in primary.itertuples()]
    inventory = _inventory()
    source_body, source_table = _source_section()
    tables = {
        'pooled': pooled, 'primary': primary, 'exploratory': exploratory,
        'deployments': deploy, 'business-U': business,
        'classes': classes, 'worst-deployment': worst,
        'error-flips': flips, 'error-flips-by-deployment': flip_deploy,
        'error-flips-by-business': flip_business,
        'outer-model-numerics': inventory['outer_models'],
        'source-probe-numerics': inventory['source_probes']}
    if source_table is not None:
        tables['source-diagnostics'] = source_table
    for name, frame in tables.items():
        textfile(DOC/'tables'/(name+'.md'), table(frame)+'\n')
    _confusions()
    cfg = contract()
    configuration = dict(
        task_unit='visit, not flow/capture', protocols=PROTOCOLS, labels=LABELS,
        visits=480, contents=30, matched_exclusive_TCP_connections=23566,
        outer_roles=60, source_diagnostic_tasks=120, representation='Z167-POS',
        connection_inputs=10, pre_visit_context=3, center_design_columns=14,
        center_outputs=12, ridge_alpha=1, ridge_intercept_penalized=False,
        K_contents=K_CONTENT, M_train=M_TRAIN, M_score=M_SCORE, seed=SEED,
        small_beta=.1, source_probe_t=4, outer_t='frozen same-role PQ2 POS-S choice',
        LR_weight_L2='.0005 * (1+t) * ||W||_F^2', LR_bias_penalized=False,
        CUDA_dtype='float64', LBFGS_phase_max=1024, Newton_max=32,
        max_iter=4000, max_eval=20000, original_gradient_gate=1e-5,
        objective_gradient_replay_gate=1e-10,
        H_pre_allowed=False, target_U_training_numeric_allowed=False,
        actual_H_historically_studied=True)
    methods = pd.DataFrame([
        dict(method='CC-P-C', center='上下文真配', residual='无；单中心', training_views=1),
        dict(method='CC-G-C', center='上下文匿名组', residual='无；单中心', training_views=1),
        dict(method='CC-P-I', center='上下文真配', residual='每连接独立donor整向量', training_views=8),
        dict(method='CC-P-V', center='上下文真配', residual='每访问共同donor块；预定主候选', training_views=8),
        dict(method='CC-P-SHUF', center='上下文真配', residual='P-V逐连接跨视图置换', training_views=8),
        dict(method='CC-G-I', center='上下文匿名组', residual='匿名乘积，每连接独立块', training_views=8),
        dict(method='CC-G-V', center='上下文匿名组', residual='匿名乘积，每访问共同块', training_views=8)])
    steps = pd.DataFrame([
        dict(step='P0', operation='冻结PQ2、native字段、fold、旧t、代码和权限；训练scope先过滤后选数值'),
        dict(step='P1', operation='原10连接输入加入3个pre访问条件，14列Ridge，保留解码前12维中心'),
        dict(step='P2', operation='C内内容LOCO建原编码残差：P同连接；G独立访问/连接乘积'),
        dict(step='P3', operation='K=8内容局部池；解析中心化；I/V/SHUF按固定随机键采样后冻结decode'),
        dict(step='P4/P5', operation='120源内模型/池/探针封存，64视图预测封存，再真实post、标签和概率诊断'),
        dict(step='P6', operation='60实际角色，7新方法、相同尺度/t与small质量；420最终LR封存'),
        dict(step='P7', operation='全模型后H-post预测、18720行封存，再H标签与6项家族统一评分')])
    numeric = inventory['outer_models']
    numeric_summary = pd.DataFrame([dict(
        arm=arm, accepted_models=int(g.accepted.sum()), model_files=len(g),
        maximum_original_gradient=float(g.max_gradient.max()),
        maximum_LBFGS_updates=float(g.lbfgs_updates.max()),
        maximum_Newton_updates=float(g.newton_updates.max()),
        total_fit_seconds=float(g.seconds.sum()))
        for arm, g in numeric.groupby('arm', sort=False)]) if len(numeric) else pd.DataFrame()
    keep_known = [k for k in ['arm', 'content_id', 'F', 'p0_U_down', 'Fpos_U_down',
        'correct', 'prediction', 'confidence', 'true_probability', 'CE',
        'input_max_abs_standardized', 'POS_U_down_P50'] if k in known]
    body = ('# CC1上下文条件信道与访问联合残差：完整实验报告\n\n'
            '## 1. 状态与研究问题\n\n'
            '全部注册的60实际外层角色已完成统一H-post业务评价。本报告将固定源内先导、'
            '120任务源内诊断与完整实际H结果分开；不将局部恢复、概率分布评分或工程通过当成分类收益。'
            'PQ1、PQ2与旧停止记录均未改写。\n\n'
            '研究问题是：加入pre访问组成条件，并在生成训练材料中保留访问内联合波动，'
            '能否在相同Z167-POS表示、真实数据和small质量下改善真实留出post分类？'
            '这是对条件遗漏与共同波动的检验，不预设它们是此前收益不足的唯一原因。\n\n'
            '## 2. 数据、标签和隔离\n\n'
            '四个实际TCP部署为SS、VLESS、Trojan、VMess。六业务为Bing搜索、MDN文档、'
            'GitHub仓库、Wikipedia文章、YouTube搜索和YouTube播放。'
            '30个全局内容，每类5个内容，每部署每内容4次重复，共480访问、23566对共同有效排他TCP连接。'
            '**分类对象是访问；连接用于生成访问摘要。**\n\n'
            '五个全局内容折中，同内容的全部协议、重复、两侧、连接和登记实体整体划分。'
            '每外层角色使用三个源288访问、目标C四业务16内容64访问；'
            '目标U两业务8训练内容32访问两侧均禁止。H为六个留出内容24访问，仅在全部模型封存后读取post。'
            'G0遮蔽GitHub/YouTube搜索，G1遮蔽Bing/Wikipedia，G2遮蔽MDN/YouTube播放。'
            'IP、端口、SNI、URL文本、协议身份及配对身份不作为数值分类输入。\n\n'
            '13方法×60角色×24查询=18720行角色预测，仍只有480次不同访问、30个不同内容。'
            '源内诊断的2880次任务查询暴露、生成draw、角色和重复均不是新增独立内容。\n\n'
            '## 3. 表示、模型与配置\n\n```json\n' +
            json.dumps(configuration, ensure_ascii=False, indent=2) + '\n```\n\n'
            '固定表示为H107加60维正支撑等权分位数，H96首箱保留零质量。'
            '三个pre访问条件为log(1+F)、log(1+总唯一字节)、下行唯一字节为零的连接比例。'
            '它们只进入连接中心/残差局部池，不新增分类器维度，也不从真实post或标签取得。\n\n'
            '中心拟合内容—访问—连接等权，Ridge alpha=1、截距不惩罚；各LOCO独立拟合尺度。'
            '随机残差在原12维编码单位上添加，之后才调用冻结解码；必要摘要合法性不等于可生成合法TCP会话。\n\n'
            '## 4. 方法矩阵与训练资源\n\n' + table(methods) + '\n\n'
            '六冻结参照为同表示S、RawPre-small、P0、G0，以及ALL-S、ALL-RawPre-small。'
            '前四者用于同表示解释；ALL参照只作描述，不把跨表示差异归因给精确关联。\n\n'
            'P残差来自内容外同连接误差；G仅保留各侧内部访问结构，以独立访问/连接乘积表示匿名控制，'
            '不读取P残差或恢复跨侧身份。K=8局部内容等权，精确减去其解析残差均值。'
            'P-I/P-V具有相同每连接理论边际，P-SHUF精确保留P-V每连接的有限整向量集合而改变同步组合。\n\n'
            '随机方法每源pre访问生成8个完整访问，辅助总质量不变，每视图质量是原辅助质量的1/8。'
            '最终随机槽2944行（288主post＋288 CORAL＋2304生成＋64 C）；中心槽928行。'
            '真实训练访问仍352，所有方法每类CE质量1/6。'
            '不先平均视图再计算一次CE，不因视图增加扩大数据或标签权限。\n\n'
            '## 5. 执行步骤与封存\n\n' + table(steps) + '\n\n' + table(_phase_table()) + '\n\n'
            '固定工程先导为f0/G0四实际角色及各自第一个源内任务；先导不读取实际H/U。'
            '源内诊断结果不回选方法，外层沿用PQ2同角色POS-S的t/尺度/CORAL。'
            '原LR、隐式反馈或GAN实验没有在本轮重新开启。\n\n'
            '## 6. 数值验收与计算记录\n\n' + table(numeric_summary) + '\n\n' +
            _cost_section(inventory) + '\n\n'
            '## 7. 源内跨业务与概率诊断（不是实际H）\n\n' + source_body + '\n\n'
            '## 8. 完整实际H总体结果\n\n' + table(pooled) + '\n\n'
            'F1_U来自完整六类混淆矩阵，先合并五内容折，再对四部署和三个遮蔽等权；'
            '不是把全部角色当独立样本平均，也不是只保留两类的二分类F1。\n\n'
            '## 9. 六项预登记主比较\n\n' + table(primary) + '\n\n'
            '30全局内容按六业务分层，每类五内容共享重采样10000次；六比较Bonferroni'
            '99.1667%双侧区间，分位点0.0041666667/0.9958333333。'
            '区间条件于固定模型，不包含重训练变异，也不是外部盲测。'
            '不同项目分别限定整体效力、精确身份、分布生成和共同波动归因；'
            '不把某项正向区间挪给另一未通过命题。\n\n'
            '## 10. 预登记解释性比较\n\n' + table(exploratory) + '\n\n'
            '这些为95%解释性区间，不能在看结果后替换六项主家族或更换主候选。\n\n'
            '## 11. 部署与业务分项\n\n' + table(deploy) +
            '\n\n### 最差部署\n\n' + table(worst) +
            '\n\n### U业务F1\n\n' + table(business.pivot(index='business', columns='arm', values='F1').reset_index()) +
            '\n\n逐部署×遮蔽×业务F1见[tables/classes.md](tables/classes.md)。'
            'YouTube、MDN或某部署的负向分项不删去，也不以删除业务改善主结果。\n\n'
            '## 12. 概率质量与错误翻转\n\n' +
            table(pooled[[c for c in ['arm', 'CE_U', 'Brier_U', 'CE_C', 'Brier_C',
                'max_CE_U', 'max_CE_C', 'wrong_confidence_U', 'wrong_confidence_C'] if c in pooled]]) +
            '\n\n上述max_CE是部署/遮蔽最大值的等权平均，单访问极值保存在scored-visits中；'
            'CE/Brier不能从argmax或F1反推。\n\n' + table(flips) +
            '\n\nrepaired表示参照错、候选对；added_error表示参照对、候选错。'
            'U行每比较480次查询暴露；C行960次角色暴露，不能称960次不同访问。'
            'F1依赖类别错误结构，不一定随净正确数同幅变化。'
            '分部署、业务和内容记录完整保存，见tables/error-flips-by-deployment.md、'
            'tables/error-flips-by-business.md及输出error-flips-by-content.parquet。\n\n'
            '### 已知SS Bing零质量异常（不删除）\n\n' + table(known[keep_known]) + '\n\n'
            '## 13. C业务实践代价\n\n```json\n' +
            json.dumps(cost, ensure_ascii=False, indent=2) + '\n```\n\n'
            '主筛查相对同表示S：C总体F1代价≤1个百分点、每部署≤2个百分点；'
            '同时列出相对P0和RawPre的成本。这是点估计实践筛查，不是统计非劣效结论。\n\n'
            '## 14. 混淆矩阵、产物和复现\n\n'
            '主候选12矩阵见[主候选混淆矩阵](confusion-matrices-main.md)；'
            '所有13方法的156矩阵见[完整混淆矩阵](confusion-matrices-all.md)。'
            '每矩阵行是真实六业务，列为预测六业务，每部署/遮蔽先合并五折120访问。\n\n'
            '运行入口为eval/context_conditional_channel/run.py（如主调已生成）；'
            '数据/代码哈希和权限在manifests/contract.json；'
            '生成规则、种子和donor审计保留于kernels/views/source-predictions。'
            '正式predictions/complete.json必须先于H标签，scores/complete.json封存本轮统计输入与输出。'
            '本报告不执行重训练或重新选参。\n\n'
            '## 15. 结论边界与停止规则\n\n'
            '本轮给出的数据仍是历史同批四TCP部署的内部验证，H已被反复研究；'
            '没有验证未见协议、未见配置、跨日期、真实DIRECT或无索引在线分段。'
            '访问窗口依赖既有离线关联和browser观测；注册实体跨折审计不等于普遍物理TCP重建已经完成。\n\n'
            '经验离散核不自动给真实目标所有原子正概率；必要可行解码、概率评分、恢复误差和F1分别评价。'
            '访问共享项不被解释成已识别的拥塞、握手或协议内部状态。'
            '协议与节点/路径未随机化，称为协议约束的部署条件模型，而非纯协议因果效应。\n\n'
            '若整体有效但G或SHUF比较不确定，只保留已支持的效力并收紧机制归因；'
            '若不确定或不利，本轮按注册范围结项，不默认继续调K/M/seed/β。'
            '旧PQ1/PQ2区间和结果不改写，也不把不同轮分别通过的比较拼成同一方法全部通过。\n\n'
            '## 16. 保留的停止/恢复记录\n\n' + table(_failures()) + '\n')
    textfile(DOC/'complete-report.md', body)
    files = {rel(p): sha(p) for p in DOC.rglob('*') if p.is_file() and
             p.name != 'execution-closeout.md'}
    marker = dict(passed=True, files=files, report_sha256=sha(DOC/'complete-report.md'),
                  report=rel(DOC/'complete-report.md'), old_results_modified=False,
                  formal_H_evaluation=True, source_diagnostics_separate=True,
                  outer_roles=60, source_tasks=120, predictions=18720,
                  actual_activity_seconds_at_report=elapsed())
    write(OUT/'report-complete.json', marker)
    return marker
