"""Render the fixed C9/C3 pilot from its in-memory sealed summaries."""

from math import isfinite
from statistics import median

from eval.paired_conditional_spectral_transport_pcst1 import common as c

from .assessment import ARMS, SELECTED


FIELDS = (
    ('physical_crps_raw', '物理原单位 CRPS'),
    ('physical_crps_std', 'C9 标准化 CRPS'),
    ('selected_hard_log_crps_std', '三轴 log1p CRPS'),
    ('encoded_latent_crps', '解码前编码 CRPS'),
    ('encoded_hard_crps', '解码后编码 CRPS'),
    ('conditional_cf_mse', '独立条件谱 MSE'),
    ('joint_cf_mse', '独立联合谱 MSE'),
)
AXIS_FIELDS = (
    ('physical_crps_raw', '原单位 CRPS'),
    ('physical_crps_std', '标准化 CRPS'),
    ('hard_log_crps_std', 'log1p CRPS'),
    ('predicted_above_C9_max', '超训练最大值占比'),
    ('truth_zero_predicted_positive', '真零预测正的质量'),
    ('truth_positive_predicted_zero', '真正预测零的质量'),
)


def _num(value, signed=False):
    return format(value, '+.6g' if signed else '.6g') if isinstance(value, (int, float)) and isfinite(value) else '—'


def _duration(seconds):
    if not isinstance(seconds, (int, float)) or not isfinite(seconds):
        return '—'
    hours, remainder = divmod(round(seconds), 3600)
    minutes, remainder = divmod(remainder, 60)
    return (f'{hours} 小时 ' if hours else '') + f'{minutes} 分 {remainder} 秒'


def _table(rows, header):
    return ['| ' + ' | '.join(header) + ' |', '| ' + ' | '.join(['---'] * len(header)) + ' |',
            *['| ' + ' | '.join(map(str, row)) + ' |' for row in rows], '']


def _scope(row):
    return f'{row["scheme"]}/{row["target"]}' if row['target'] else row['scheme']


def _signed_delta(value):
    return f'{_num(value["mean"], True)} ({100 * value["lower_fraction"]:.1f}%)'


def _fit_rows(fits):
    for fit in fits:
        audit = fit['audit']
        before, after = audit['initial'], audit['final']
        g0, g1 = before['gradients'], after['gradients']
        def change(a, b):
            return f'{_num(a)} → {_num(b)}'

        yield [fit['arm'], str(fit['key'])[:12], _duration(fit['seconds']),
               change(before['spectral_with_l2'], after['spectral_with_l2']),
               change(before['hard_log_crps'], after['hard_log_crps']),
               change(g0['spectral_with_l2_norm'], g1['spectral_with_l2_norm']),
               change(g0['weighted_physical_surrogate_norm'], g1['weighted_physical_surrogate_norm']),
               _num(max(g0['gradient_additivity_max_abs'], g1['gradient_additivity_max_abs'])),
               ', '.join(_num(value) for value in audit['physical_scales'])]


def _render(summary, fits, records, timing, gpu, contract):
    experiment = contract.get('experiment', 'PCST2-HOA1')
    aggregate = next(row for row in summary if row['scheme'] == 'ALL' and row['target'] is None)
    prior = aggregate['arm_means']['PCST-P']
    new = aggregate['arm_means']['PCST2-P']
    sample_support = (f'{len(records)} 个固定切分、{len(fits)} 次新生成器拟合、'
                      f'{aggregate["paired_cells"]} 个切分×内容评分单元、'
                      f'{aggregate["independent_contents"]} 个不同留出内容。')
    lines = [f'# {experiment} 硬输出对齐先导报告', '', sample_support, '',
             '## 1. 实验设计和执行顺序', '',
             '- 沿用 PCST1 的三状态、32 个隐藏单元、24 个训练频率、原四项谱目标、矩阵 L2 0.0001，以及 400 步 CUDA float64 AdamW，学习率 0.002。',
             '- 只加一项权重 0.25 的三轴 `log1p` CRPS，坐标为 `W_up`、`W_down`、`U_down`。尺度来自各作用域合法 C9 真实 post，按内容、访问、连接逐层等权。真配和同访问内整连接置换共用尺度、初始参数和抽样流。',
             '- PQ2 整数解码直接参与辅助项前向。两个独立噪声批次各为每状态四个均匀样本，状态混合权重显式积分。反向在硬方向、零掩码和方向段数固定时，通过连续余量提供代理梯度。',
             '- 每个新作用域在 C9 训练。对留出 C3 的入口生成 M64 后先封存新预测，重放冻结 K00P、PCST-P、PCST-Perm，再读取同连接的 C3 真实出口窄列并评分。冻结臂重放在共同真值和口径下核验。',
             '- 先导沿用 RCA1 的回顾性选样，含已知尾部切分。访问内平均连接误差、内容内平均访问误差，再对表中切分×内容单元等权汇总。评分只覆盖 T 路径。', '',
             '## 2. 冻结真值上的预测结果', '',
             f'合并固定切分，旧 PCST-P 到 PCST2-P 的物理标准化 CRPS 为 '
             f'{_num(prior["physical_crps_std"])} → {_num(new["physical_crps_std"])}，'
             f'三轴 log1p CRPS 为 {_num(prior["selected_hard_log_crps_std"])} → '
             f'{_num(new["selected_hard_log_crps_std"])}，独立联合谱 MSE 为 '
             f'{_num(prior["joint_cf_mse"])} → {_num(new["joint_cf_mse"])}。以上误差越低越好。', '']
    lines.extend(_table(
        ([ _scope(row), row['paired_cells'], arm, *[_num(row['arm_means'][arm][key]) for key, _ in FIELDS]]
         for row in summary for arm in ARMS),
        ['留出/伪目标部署', '评分单元', '方法', *[label for _, label in FIELDS]],
    ))
    lines.extend(['### 同内容差值', '',
                  '每格给出 PCST2-P 减参照的配对均值，括号内为差值小于零的评分单元比例。'
                  '表中比例和差值用于描述，不能将重复出现的内容当成相互独立的显著性证据。', ''])
    lines.extend(_table(
        ([_scope(row), contrast['control'], *[_signed_delta(contrast['metrics'][key]) for key, _ in FIELDS]]
         for row in summary if row['target'] is None for contrast in row['contrasts']),
        ['留出', '参照', *[label for _, label in FIELDS]],
    ))
    axis_means = aggregate.get('axis_means', {})
    axis_extrema = aggregate.get('axis_extrema', {})
    if axis_means:
        lines.extend(['### 三个物理轴与尾部', '',
                      '三个坐标分别报告。尾部列为固定切分范围内的最大值，零方向两列为联合事件质量。', ''])
        lines.extend(_table(
            ([axis, arm, *[_num(axis_means[arm][axis].get(key)) for key, _ in AXIS_FIELDS],
              *[_num(axis_extrema.get(arm, {}).get(axis, {}).get(key))
                for key in ('maximum_prediction', 'maximum_truth', 'maximum_raw_crps', 'largest_connection_crps_share')]]
             for axis in SELECTED for arm in ARMS),
            ['轴', '方法', *[label for _, label in AXIS_FIELDS], '预测最大', '真值最大', '单连接 CRPS 最大', '单连接最大贡献占比'],
        ))
    lines.extend(['### 三轴配对变化', ''])
    lines.extend(_table(
        ([_scope(row), axis, contrast['control'],
          *[_signed_delta(contrast['axes'][axis][key]) for key, _ in AXIS_FIELDS[:3]]]
         for row in summary if row['target'] is None for axis in SELECTED for contrast in row['contrasts']),
        ['留出', '轴', '参照', *[label for _, label in AXIS_FIELDS[:3]]],
    ))
    lines.extend(['## 3. 训练及梯度核验', '',
                  '起点和终态用同一独立抽样流复测。物理梯度栏显示已乘 0.25 的代理梯度 L2 范数。'
                  '梯度加性误差衡量同一次计算中总梯度与分项加权和的最大绝对差。', ''])
    lines.extend(_table(_fit_rows(fits),
                        ['方法', '拟合键前缀', '活动时间', '谱目标＋L2', '辅助 log1p CRPS', '谱梯度',
                         '加权物理梯度', '梯度加性误差', 'C9 三轴尺度']))
    source = fits[0]['audit']['frozen_source_sha256'] if fits else {}
    if source:
        lines.extend(_table(([key, f'`{value}`'] for key, value in sorted(source.items())),
                            ['原 PCST1 源码', 'SHA256']))
    lines.extend(['## 4. CUDA 与预算', ''])
    lines.extend(_table([
        ['GPU 采样次数', _num(gpu.get('sample_count'))],
        ['CUDA 平均利用率 / 最高利用率（%）', f'{_num(gpu.get("mean_utilization_percent"))} / {_num(gpu.get("max_utilization_percent"))}'],
        ['显卡已用显存采样峰值（MiB）', _num(gpu.get('max_observed_memory_used_MiB'))],
        ['PyTorch 分配 / 保留峰值（MiB）', ' / '.join(_num(gpu[key]/2**20) if gpu.get(key) is not None else '—'
                                                   for key in ('peak_allocated_bytes', 'peak_reserved_bytes'))],
        ['先导累计活动', _duration(timing.get('activity_seconds'))],
        ['新拟合中位数 / P90', f'{_duration(median(fit["seconds"] for fit in fits) if fits else None)} / '
                                f'{_duration(timing.get("p90_fit_seconds"))}'],
        ['切分非拟合部分 P90', _duration(timing.get('p90_scope_nonfit_seconds'))],
        ['完整轮预计剩余', _duration(timing.get('estimated_remaining_full_seconds'))],
        ['完整轮保守累计预计', _duration(timing.get('conservative_full_total_seconds'))],
        ['建议完整轮累计硬上限', _duration(timing.get('recommended_full_hard_seconds'))],
    ], ['项目', '实测或估算']))
    for assumption in timing.get('full_budget_assumptions', []):
        lines.append(f'- {assumption}')
    lines.append('')
    lines.extend(_table(
        ([str(row['scope_id'])[:20], _duration(row.get('seconds')), _duration(row.get('replay_seconds')),
          _duration(row.get('forecast_seconds')), _duration(row.get('score_seconds')),
          ', '.join(sorted({key[:12] for key in row.get('fit_keys', [])}))] for row in records),
        ['切分', '总耗时', '冻结臂重放', '候选预测', '计分', '候选拟合键前缀'],
    ))
    lines.extend(['## 5. 结论适用范围', '',
                  '先导比较的是已知 C 内的未见内容和连接级分布，报告同时保留物理数值、谱形状和精确对应控制的结果。'
                  '这里的切分为工程诊断选样，分数不能估计完整队列的总体效果。', '',
                  '本轮未拟合分类器。完整阶段需单独确认预算，再固定原 167 维比较生成材料，'
                  '依序封存训练、source-query post 预测和标签评分。实际 H、query-pre 和目标 U 训练数值不在本轮读数范围。', ''])
    return '\n'.join(lines)


def report(path, summary, fits, records, timing, gpu, contract):
    c.atomic(path, _render(summary, fits, records, timing, gpu, contract).encode('utf-8'))
    return c.descriptor(path)
