"""Render and seal the complete HOA1 source-only study from accepted summaries."""

from math import isfinite
from pathlib import Path

from . import full_registry as reg


c = reg.c
REPORT = reg.DOC/'PCST2-HOA1-FULL-complete-20261108.md'
ARMS = ('K00P', 'PCST-P', 'PCST-Perm', 'PCST2-P', 'PCST2-Perm')
PHYSICAL_AXES = tuple(f'{name}_{direction}' for name in ('W', 'P', 'U', 'E', 'R_unique', 'R_packet')
                      for direction in ('up', 'down'))
CORE_AXES = ('W_up', 'W_down', 'U_down')
PRIMARY = 'HOA1-P-167'
T_METRICS = (
    ('physical_crps_std', '12 轴标准化 CRPS'),
    ('selected_hard_log_crps_std', '三轴 log1p CRPS'),
    ('encoded_latent_crps', '解码前编码 CRPS'),
    ('encoded_hard_crps', '硬重编码 CRPS'),
    ('conditional_cf_mse', '条件谱 MSE'),
    ('joint_cf_mse', '联合谱 MSE'),
)
MATCHED_METRICS = (
    ('visit_crps_std', '访问标准化 CRPS'),
    ('visit_energy_std', '访问标准化能量'),
    ('marginal_cf_mse', '边际谱 MSE'),
    ('parent_moment_mse', '父内谱矩 MSE'),
)


def _table(headers, rows):
    return ['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join(['---']*len(headers)) + ' |',
            *['| ' + ' | '.join(map(str, row)) + ' |' for row in rows], '']


def _fmt(value, *, signed=False):
    return format(value, '+.6g' if signed else '.6g') if isinstance(value, (int, float)) and isfinite(value) else '—'


def _pct(value):
    return f'{value*100:.2f}%' if isinstance(value, (int, float)) and isfinite(value) else '—'


def _pp(value):
    return f'{value*100:+.3f}' if isinstance(value, (int, float)) and isfinite(value) else '—'


def _time(seconds):
    if not isinstance(seconds, (int, float)) or not isfinite(seconds):
        return '—'
    h, left = divmod(round(seconds), 3600)
    m, s = divmod(left, 60)
    return f'{h} 小时 {m} 分 {s} 秒' if h else f'{m} 分 {s} 秒'


def _title(section):
    return '/'.join(str(section[k]) for k in ('scheme', 'target', 'business') if section.get(k))


def _link(name, desc, report):
    import os

    relative = os.path.relpath(reg.path(desc), report.parent).replace('\\', '/')
    return f'[{name}]({relative})'


def _t_table(panel):
    return _table(['留出/伪目标部署', '角色×内容单元', '方法', *[text for _, text in T_METRICS]],
                  ([_title(row), row['paired_cells'], arm, *[_fmt(row['arm_means'][arm].get(k)) for k, _ in T_METRICS]]
                   for row in panel for arm in ARMS))


def _t_contrasts(panel):
    return _table(['留出/伪目标部署', '参照', *[text for _, text in T_METRICS]],
                  ([_title(row), comparison['control'],
                    *[f'{_fmt(comparison["metrics"][k]["mean"], signed=True)} '
                      f'({_pct(comparison["metrics"][k]["lower_fraction"])})' for k, _ in T_METRICS]]
                   for row in panel for comparison in row['contrasts']))


def _mechanism(upper):
    full = next(x for x in upper['all_T'] if x['scheme'] == 'ALL' and x.get('target') is None
                and x.get('business') is None)
    candidate, original, base = (full['arm_means'][arm] for arm in ('PCST2-P', 'PCST-P', 'K00P'))
    axes, extrema = full['axis_means'], full['axis_extrema']
    lines = [
        '## 2. 上游 T 路径的硬输出与谱误差', '',
        f'完整 T 面板上，原 PCST-P 到 HOA1-P 的三轴对数 CRPS 从 '
        f'{_fmt(original["selected_hard_log_crps_std"])} 到 {_fmt(candidate["selected_hard_log_crps_std"])}，'
        f'全 12 轴标准化硬 CRPS 从 {_fmt(original["physical_crps_std"])} 到 '
        f'{_fmt(candidate["physical_crps_std"])}，独立联合谱 MSE 从 {_fmt(original["joint_cf_mse"])} '
        f'到 {_fmt(candidate["joint_cf_mse"])}。K00P 的对应分数为 '
        f'{_fmt(base["selected_hard_log_crps_std"])}、{_fmt(base["physical_crps_std"])} '
        f'和 {_fmt(base["joint_cf_mse"])}。评分均以越低越好。', '',
        '以下差值按相同角色×切分×内容配对。括号中为候选误差较低的单元比例。'
        '角色、切分和同内容重复不作为独立样本。', '',
    ]
    pooled = [x for x in upper['all_T'] if not x.get('target') and not x.get('business')]
    deployment = [x for x in upper['all_T'] if x.get('target') and not x.get('business')]
    lines += _t_table(pooled)
    lines += _t_contrasts(pooled + deployment)
    lines += ['### 12 个硬物理坐标', '',
              '各列先按访问、内容的同一层级质量聚合。原量纲每一轴单独比较。'
              '字节轴用字节，包、事件和段轴用各自的计数。', '']
    for key, label in (('physical_crps_raw', '原单位 CRPS'), ('physical_crps_std', 'C9 标准化 CRPS')):
        lines += _table([label, *ARMS], ([axis, *[_fmt(axes[a][axis][key]) for a in ARMS]]
                                        for axis in PHYSICAL_AXES))
    lines += _table(['字节轴', '方法', '预测最大', '真值最大', 'C9 真值最大', '超 C9 最大质量',
                     '真零预测为正', '真正预测为零'],
                    ([axis, arm, *[_fmt(extrema[arm][axis][name]) for name in
                                   ('maximum_prediction', 'maximum_truth', 'C9_maximum_truth')],
                      *[_pct(axes[arm][axis][name]) for name in ('predicted_above_C9_max',
                                                                 'truth_zero_predicted_positive',
                                                                 'truth_positive_predicted_zero')]]
                     for axis in CORE_AXES for arm in ARMS))
    lines += ['### 固定先导与新增切分', '',
              '固定 12 含既知 SS/Bing 尾部压力单元，单列保留。其余 276 按原登记清单评价。', '']
    for title, key in (('固定先导 12 切分', 'pilot_T'), ('其余 276 切分', 'new_T')):
        lines += [f'**{title}**', '']
        lines += _t_table([x for x in upper[key] if not x.get('target') and not x.get('business')])
    sensitivity = upper.get('tail_sensitivity', [])
    if sensitivity:
        lines += ['### 同清单尾部敏感性', '',
                  '每个留出方案用原 PCST-P 标准化物理 CRPS 排名取前三个单元。'
                  '五臂同时移除同三个单元，仅用于敏感性。', '']
        lines += _table(['留出', '方法', '完整单元', '保留单元', '完整 CRPS', '同清单剔除后 CRPS'],
                        ([x['scheme'], arm, x['full_cells'], x['retained_cells'],
                          _fmt(x['full'][arm]), _fmt(x['omit_same3'][arm])]
                         for x in sensitivity for arm in ARMS))
    decoding = upper.get('encoded_decode_delta', [])
    if decoding:
        lines += _table(['留出', '方法', '同 C9 编码空间硬重编码减解码前 CRPS'],
                        ([x['scheme'], x['arm'], _fmt(x['encoded_hard_minus_latent'], signed=True)] for x in decoding))
    business = upper.get('T_business', [])
    if business:
        lines += ['### 上游业务分项', '']
        lines += _table(['留出/伪目标部署/业务', '角色×内容单元', '方法', '12 轴标准化 CRPS', '联合谱 MSE'],
                        ([_title(x), x['cells'], x['arm'], _fmt(x['metrics'].get('physical_crps_std')),
                          _fmt(x['metrics'].get('joint_cf_mse'))]
                         for x in business if x['arm'] in ('K00P', 'PCST-P', 'PCST2-P')))
    return lines


def _matched(rows):
    lines = ['## 3. 同真值的 T/S 迁移', '',
             '72 个固定切分中，T 由目标 C3-pre 生成，S 改用两个源部署中的同内容 pre。'
             '均采用对应目标 C3-post 袋。S 只比较按内容可对照的访问级指标，'
             '条件和联合谱的逐连接对应只在 T 可用。每格依次为 T、S、S−T。', '']
    lines += _table(['留出/伪目标部署', '匹配单元', '方法', *[label for _, label in MATCHED_METRICS]],
                    ([_title(row), row['matched_cells'], row['arm'],
                      *[f'{_fmt(row["means"]["T"].get(k))} / {_fmt(row["means"]["S"].get(k))} / '
                        f'{_fmt(row["S_minus_T"].get(k), signed=True)}' for k, _ in MATCHED_METRICS]]
                     for row in rows if row.get('target') is None or row['arm'] in ('K00P', 'PCST2-P')))
    return lines


def _business(stats):
    def metrics(row, key='arm'):
        return [row[key], *[_pct(row[k]) for k in ('F1_U', 'F1_C', 'F1_all')],
                *[_fmt(row[k]) for k in ('CE_U', 'CE_C', 'CE_all', 'Brier_U', 'Brier_C', 'Brier_all')]]

    comparisons = stats['primary_comparisons']
    costs = stats['C_cost']
    lines = [
        '## 4. 固定 Z167 的源内业务分类', '',
        f'全部 {stats["roles"]} 角色、{stats["prediction_rows"]:,} 条评分记录覆盖 '
        f'{stats["independent_contents"]} 个不同内容和 {stats["distinct_physical_visits"]} 次物理访问。'
        '每个部署方向×遮蔽格先以六类混淆矩阵计算类 F1，再对 36 格等权。'
        '四项比较共享按业务分层的 10,000 次内容簇抽样，区间条件于当前冻结模型。', '',
    ]
    headings = ['方法', 'U-F1', 'C-F1', '全类 F1', 'U-CE', 'C-CE', '全类 CE', 'U-Brier', 'C-Brier', '全类 Brier']
    lines += _table(headings, (metrics(row) for row in stats['performance']))
    lines += _table(['方法', '最差部署 U-F1', '最差方向 U-F1'],
                    ([x['arm'], _pct(x['worst_deployment_F1_U']), _pct(x['worst_direction_F1_U'])]
                     for x in stats['performance']))
    lines += ['### 四项预登记主比较', '']
    lines += _table(['比较', '候选减参照', 'U-F1 差（pp）', '98.75% 区间（pp）', 'C-F1 差（pp）', '证据'],
                    ([row['comparison'], row['candidate']+' − '+row['reference'], _pp(row['delta_F1_U']),
                      f'[{_pp(row["lower"])}, {_pp(row["upper"])}]', _pp(row['delta_F1_C']),
                      '支持正增量' if row['lower'] > 0 else '支持负差' if row['upper'] < 0 else '方向未确定']
                     for row in comparisons))
    lines += _table(['C 筛查参照', '伪目标部署', 'C-F1 差（pp）', '允许下降（pp）', '判定'],
                    ([x['reference'], x['level'], _pp(x['delta_F1_C']), f'{x["allowed_loss"]*100:.0f}',
                      '通过' if x['passed'] else '超出'] for x in costs))
    lines += ['### 部署与方向分项', '']
    lines += _table(['伪目标部署', *headings], ([row['query_deployment'], *metrics(row)]
                                               for row in stats['deployment_performance']))
    lines += _table(['排除部署→伪目标', '方法', 'U-F1', 'C-F1', 'U-CE', 'U-Brier'],
                    ([f'{x["excluded_deployment"]}→{x["query_deployment"]}', x['arm'], _pct(x['F1_U']),
                      _pct(x['F1_C']), _fmt(x['CE_U']), _fmt(x['Brier_U'])]
                     for x in stats['direction_performance'] if x['arm'] == PRIMARY))
    lines += _table(['角色集合', *headings], ([segment, *metrics(row)]
                                              for segment, key in (('历史 120', 'historical_performance'),
                                                                   ('新增 240', 'rotated_performance'))
                                              for row in stats[key]))
    lines += ['### 配对错误修复与新增', '']
    lines += _table(['比较', '范围', '事件', '修复', '新增错误', '同时错误', '参照→候选 U→C', '参照→候选 C→U'],
                    ([x['comparison'], x['subset'], x['events'], x['repaired'], x['new_error'], x['both_wrong'],
                      f'{x["reference_U_to_C"]}→{x["candidate_U_to_C"]}',
                      f'{x["reference_C_to_U"]}→{x["candidate_C_to_U"]}'] for x in stats['error_flips']))
    return lines


def _interpretation(stats):
    comparisons = {r['reference']: r for r in stats['primary_comparisons']}
    passed = {arm for arm, r in comparisons.items() if r['supported_positive']}
    if {'PCST-P-167', 'K00-167'} <= passed:
        point = 'U-F1 相对原谱生成和已有 K00 生成方案均有正增量证据。'
    elif 'PCST-P-167' in passed:
        point = 'U-F1 相对原谱生成有正增量证据。与 K00 的比较未达到正向标准。'
    elif 'K00-167' in passed:
        point = 'U-F1 相对 K00 有正增量证据。原谱生成比较仍需按单项区间解释。'
    else:
        point = '相对原谱生成和 K00，四项家族中的两条主比较均未建立 U-F1 正增量。'
    identity = ('同结构置换比较支持精确连接绑定的分类增量。' if 'HOA1-Perm-167' in passed
                else '同结构置换比较未建立精确连接绑定的分类增量。')
    practice = ('相对 S 的 U-F1 比较和相对 S、K00 的全部 C 代价筛查均通过。'
                if 'S-167' in passed and all(r['passed'] for r in stats['C_cost']) else
                '相对强 post 的分类证据与 C 代价分别保留。')
    return ['## 6. 结论范围', '', f'{point}{identity}{practice}', '',
            '上游 T、源输入 S 和真实 query 分类回答不同的问题。连接误差下降的价值以 T 账本衡量，'
            '更换生成入口后的迁移以 S/T 表衡量，业务效果以真实 source-query 评分衡量。'
            '本研究是同批数据的伪目标轮换。实际 H、query-pre 和目标 U 训练侧数值均在访问范围之外。', '']


def _tails(upper):
    details = upper.get('distribution_details', [])
    contrasts = upper.get('distribution_contrasts', [])
    if not details:
        return ['上游分布明细未在当前汇总中封存。先导 12 切分继续仅用原兼容指标。', '']
    pooled = [row for row in details if row['scheme'] == 'ALL' and row.get('target') is None]
    lines = ['### 物理分位数、覆盖及尾部贡献', '',
             f'以下来自 {pooled[0]["cells"] if pooled else 0} 个有完整明细的角色×内容单元。'
             'P95/P99 先按内容对 M64 混合样本取加权分位数，再跨单元平均。'
             '50%/90% 是同连接中心预测区间对真值的经验覆盖。', '']
    lines += _table(['字节轴', '方法', '预测 P95', '预测 P99', '真值 P99', '中位标准化 CRPS',
                     '50% 覆盖', '90% 覆盖', '最差 1% 的 CRPS 份额'],
                    ([axis, row['arm'], *[_fmt(row['axes'][axis].get(k)) for k in
                                          ('forecast_p95_raw', 'forecast_p99_raw', 'truth_p99_raw',
                                           'weighted_median_crps_std')],
                      *[_pct(row['axes'][axis].get(k)) for k in ('coverage50', 'coverage90', 'top_1pct_crps_share')]]
                     for axis in CORE_AXES for row in pooled))
    lines += _table(['留出', '参照', '样本质量较优', '数值相同', '较差'],
                    ([_title(row), row['control'], *[_pct(row['mean_standardized_across_axes'][k])
                                                     for k in ('better_weight', 'equal_weight', 'worse_weight')]]
                     for row in contrasts if row.get('target') is None))
    return lines


def _runtime(training, evaluated, runtime, access, contract):
    elapsed = runtime.get('activity_seconds', runtime.get('cumulative_seconds'))
    limit = contract.get('hard_seconds', contract.get('hard_limit_seconds'))
    gate = contract.get('forecast_gate_seconds', contract.get('forecast_seconds'))
    gpu = runtime.get('gpu', {})
    lines = ['## 5. 认证、访问与资源', '',
             f'F3 登记 {training["logical_endpoints"]:,} 个逻辑端点。'
             f'新增合格分类头 {training["fits"]:,} 个，复用 F1 {training["reused_f1_heads"]:,} 个、'
             f'历史参照 {training["reference_heads"]:,} 个。'
             f'C12 作用域 {training["C12_scopes"]:,} 个，F1 后拟合 C12 生成器 {training["new_C12_fits"]:,} 个。', '',
             f'F4 新两臂推理 {evaluated["candidate_rows"]:,} 条，复用历史无标签 logits '
             f'{evaluated["reused_reference_rows"]:,} 条，参考模型回放 {evaluated["replayed_reference_rows"]:,} 条。'
             '全部模型封存后开放 query-post 的 Z167 窄列，全部 logits 封存后才读取源内真值。'
             '历史参照的统计点估计和全部共同 bootstrap 抽样按原封存核验。', '']
    lines += _table(['项目', '记录'],
                    [['累计活动', _time(elapsed)], ['硬上限', _time(limit)], ['保守预计门', _time(gate)],
                     ['留作收尾', _time(contract.get('reserve_seconds'))],
                     ['新角色训练调度活动', _time(training.get('training_wall_seconds'))],
                     ['RTX 采样平均/峰值', ' / '.join(
                         f'{_fmt(gpu.get(k))}%' for k in ('mean_utilization_percent', 'max_utilization_percent'))],
                     ['设备显存采样峰值（MiB）', _fmt(gpu.get('max_observed_memory_used_MiB'))],
                     ['模型封存后 query-post 投影次数', _fmt(access.get('query_post_reads'))],
                     ['预测封存后 query 标签文件次数', _fmt(access.get('query_label_file_reads'))]])
    phases = training.get('phase_seconds', {}) | runtime.get('phase_seconds', {}) | evaluated.get('timings', {})
    if phases:
        lines += _table(['计时项', '活动'], ([name, _time(seconds)] for name, seconds in sorted(phases.items())))
    return lines


def render(upper, training, evaluated, stats, runtime, access, contract, links):
    """Build Markdown from verified derived records with no data or model readers."""
    lines = [
        '# PCST2-HOA1-FULL 硬输出对齐与固定 Z167 实验报告', '',
        '## 1. 设计与实施', '',
        'HOA1 将 RCA1 定位出的硬输出误差纳入训练。PCST1 的四项谱损失、三状态、32 个隐藏单元、'
        '24 个训练频点、400 步 CUDA64 AdamW、学习率 0.002 和矩阵 L2 0.0001 沿用原配置。'
        '新增权重 0.25 的三轴对数 CRPS，只对 W_up、W_down、U_down 提供直接输出监督。'
        'PQ2 硬整数解码用于计分前向，梯度通过固定方向、零分支和段数的连续影子。'
        '真配与同访问整连接置换共享数据范围、目标边际、访问袋、权重、初始化、随机数和解码器。', '',
        '上游先在合法 C9 配对拟合，在每个目标 C3-post 读取前封存预测。'
        '固定 72 切分同时做 S 源输入。下游每个角色用完整 C12 拟合，在合法源 pre 上生成 M8，'
        '用同一 H96＋T11＋Q60 汇聚和六类凸头比较材料。生成总质量 1/30，原正则 0.0025，'
        'bias 无惩罚。五臂只用 167 维，旧 215 维结果属于独立表示实验。', '',
        f'上游完整 T {upper["T_scopes"]} 切分，S {upper["S_scopes"]} 切分。'
        'T 的三组历史模型与新两臂均对照同一连接真值，S 保留内容级比较。'
        '新分类端点通过风险与梯度重放门后统一封存。', '',
    ]
    lines += _mechanism(upper)
    lines += _tails(upper)
    lines += _matched(upper['matched_S_T'])
    lines += _business(stats)
    lines += _runtime(training, evaluated, runtime, access, contract)
    lines += _interpretation(stats)
    lines += ['## 7. 封存材料', '']
    for title, reference in links.items():
        lines.append(f'- {title} {reference}')
    return '\n'.join(lines) + '\n'


def _positive(desc, purpose):
    seal = reg.read(desc, purpose)
    c.require(seal['passed'] is True and isinstance(seal['files'], dict), 'HOA1 positive reporting source')
    return seal


def run(attempt, upstream, training, evaluated, stats, *, runtime, access, contract, report_path=None):
    """Produce an immutable report from already completed full-study barriers."""
    attempt = Path(attempt).absolute()
    report = REPORT if report_path is None else Path(report_path).absolute()
    c.require(attempt.parent == c.OUT/'formal' and report.is_relative_to(reg.DOC)
              and not c.fs(report).exists(), 'HOA1 fresh completion document')
    inputs = dict(upstream=upstream['complete'], training=training['models_complete'],
                  predictions=evaluated['predictions_complete'], scored=evaluated['scored_complete'],
                  statistics=stats['complete'])
    seals = {key: _positive(desc, 'HOA1 report source '+key) for key, desc in inputs.items()}
    c.require(seals['upstream']['T_scopes'] == 288 and seals['upstream']['S_scopes'] == 72
              and seals['training']['roles'] == 360 and seals['training']['logical_endpoints'] == 1800
              and seals['predictions']['rows'] == seals['scored']['total_rows'] == seals['statistics']['prediction_rows'] == 43200
              and seals['predictions']['models_complete'] == inputs['training']
              and seals['scored']['predictions_complete'] == inputs['predictions']
              and seals['statistics']['files'].get(inputs['scored']['path']) == inputs['scored']['sha256']
              and access['passed'] is True
              and all(access[k] == 0 for k in ('actual_H_reads', 'query_pre_reads', 'target_U_training_numeric_reads')),
              'HOA1 complete F2–F5 evidence and exact ordered ancestry')
    for desc in (inputs['upstream'], inputs['training'], inputs['statistics']):
        c.require(reg.path(desc).is_relative_to(attempt), 'HOA1 report belongs to the complete current attempt')
    summary_anchors = {'upstream': upstream['summary'], 'statistics': stats['summary']}
    for key, desc in summary_anchors.items():
        c.require(seals[key]['files'].get(desc['path']) == desc['sha256'],
                  'HOA1 summary is directly bound to its phase receipt')
    upper = reg.read(summary_anchors['upstream'], 'HOA1 report complete upstream summary')
    statistics = reg.read(summary_anchors['statistics'], 'HOA1 report complete source-query statistics')
    c.require(upper['passed'] and statistics['passed'] and len(statistics['primary_comparisons']) == 4
              and len(statistics['C_cost']) == 10 and not statistics['actual_H_evaluated'],
              'HOA1 complete report estimands and actual-H boundary')
    references = {
        '上游 T/S 账本': summary_anchors['upstream'],
        '下游完整统计及业务分项': inputs['statistics'],
        '分类端点登记': training['registry'],
        '全模型封存': inputs['training'],
        '全预测封存': inputs['predictions'],
        '评分输入封存': inputs['scored'],
    }
    stat_dir = reg.path(stats['summary']).parent
    for title, name in (('按业务汇总', 'overall_business.csv'), ('逐业务错误修复', 'error_flips_by_deployment_business.csv'),
                        ('六类混淆矩阵', 'confusion_overall.csv'), ('方向分项混淆矩阵', 'confusion_by_cell.csv')):
        references[title] = reg.member(seals['statistics'], stat_dir/name)
    links = {title: _link('查看封存文件', desc, report) for title, desc in references.items()}
    text = render(upper, training, evaluated, statistics, runtime, access, contract, links)
    c.atomic(report, text.encode('utf-8'))
    home = attempt/'report'
    summary = home/'summary.json'
    c.immutable(summary, dict(passed=True, experiment=reg.EXPERIMENT, upstream=summary_anchors['upstream'],
                              training=inputs['training'], statistics=summary_anchors['statistics'],
                              access=access, runtime=runtime, report=c.descriptor(report)))
    complete = home/'complete.json'
    c.seal(complete, [report, summary, *(reg.path(d) for d in inputs.values()),
                      *(reg.path(d) for d in summary_anchors.values())],
           experiment=reg.EXPERIMENT, phase='F5-report', T_scopes=288, S_scopes=72, roles=360,
           logits=43200, primary_comparisons=4, actual_H_evaluated=False)
    c.verify_receipt(complete)
    return dict(report=c.descriptor(report), complete=c.descriptor(complete), summary=c.descriptor(summary))
