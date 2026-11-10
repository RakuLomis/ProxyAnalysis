"""Publish the complete PCST1 report from the sealed upstream and scoring summaries."""
import math
import time

from . import common as c
from .pilot import ARMS


def _source(info, purpose):
    desc, seal_desc = info['summary'], info['complete']
    seal_path = c.ROOT / c.canonical(seal_desc['path'])
    seal = c.auth_json(seal_path, seal_desc['sha256'], purpose+' receipt')
    c.require(seal['passed'] and seal['files'].get(desc['path']) == desc['sha256'],
              'report depends on a sealed summary')
    path = c.ROOT / c.canonical(desc['path'])
    value = c.auth_json(path, desc['sha256'], purpose+' summary')
    c.require(value['passed'], 'accepted report input')
    return value, seal_path, path


def _pct(value):
    return f'{100*value:.2f}%'


def _pp(value):
    return f'{100*value:+.2f}'


def _duration(value):
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        return '未登记'
    hours, remainder = divmod(round(value), 3600)
    minutes, seconds = divmod(remainder, 60)
    return (f'{hours} 小时 ' if hours else '') + f'{minutes} 分 {seconds} 秒'


def _table(rows, header):
    return ['| '+' | '.join(header)+' |', '| '+' | '.join(['---']*len(header))+' |',
            *['| '+' | '.join(map(str, row))+' |' for row in rows], '']


def _link(path, text):
    return f'[{text}]({path.as_posix()})'


def _reading(summary):
    main = {r['comparison']: r for r in summary['primary_comparisons']}
    costs = summary['C_cost']
    lines = []
    for name, dim in (('C1', 167), ('C2', 215)):
        selected = [x for x in costs if x['candidate'] == f'PCST-P-{dim}']
        scope = '固定原表示' if dim == 167 else '统一谱扩展表示'
        if main[name]['lower'] > 0:
            cost = '且该列的 C 代价通过实践筛查' if all(r['passed'] for r in selected) else '但 C 代价超出至少一项实践范围'
            lines.append(f'- 在{scope}下，相对同列 K00P 的 U-F1 增量有家族区间支持，{cost}。')
        elif main[name]['upper'] < 0:
            lines.append(f'- 在{scope}下，相对同列 K00P 的 U-F1 下降有家族区间支持。')
        else:
            lines.append(f'- 在{scope}下，相对同列 K00P 的 U-F1 增量仍不确定。')
    if main['C4']['lower'] > 0:
        lines.append('- 在 215 维新管线中，同访问内真配相对置换有额外用途。归因限于已经共享访问对应的连接身份。')
    elif main['C4']['upper'] < 0:
        lines.append('- 在 215 维新管线中，真配相对同访问置换的 U-F1 下降有家族区间支持。')
    else:
        lines.append('- 215 维真配与同访问置换的主比较尚未确定精确连接绑定的增量。')
    if main['C3']['lower'] > 0:
        lines.append('- 215 维真配相对拥有同一谱块的强 post 基线获得有支持的 U-F1 增量。')
    elif main['C3']['upper'] < 0:
        lines.append('- 215 维真配相对拥有同一谱块的强 post 基线有明确的 U-F1 损失。')
    else:
        lines.append('- 215 维真配相对拥有同一谱块的强 post 基线仍有区间不确定性。')
    return [*lines, '', '区间条件于封存模型与同批 18 个独立 query 内容。完整源内结果涵盖四个既有 TCP 部署。实际 H 需要独立合同。', '']


def _upstream_table(upstream):
    rows = upstream['by_regime']
    c.require(len(rows) == 12 and all(len(r['metrics']) for r in rows), 'complete upstream aggregate')
    fields = ('visit_crps_std', 'visit_energy_std', 'marginal_cf_mse', 'conditional_cf_mse',
              'joint_cf_mse', 'parent_moment_mse', 'physical_crps_std', 'hard_vs_latent_cf_mse')
    names = ('访问 CRPS', '访问能量', '边际谱 MSE', '条件谱 MSE', '联合谱 MSE',
             '父内谱矩 MSE', '连接 CRPS', '解码前后谱 MSE')

    def item(value):
        return f'{value:.6g}' if value is not None else '—'

    return _table([[r['scheme'], r['path'], r['arm'], r['rows'], *[item(r['metrics'].get(k)) for k in fields]]
                   for r in rows], ['留出', '路径', '方法', '角色内容次数', *names])


def _render(attempt, downstream, upstream, runtime, stats_path, upstream_path):
    report = [
        '# PCST1 完整源内实验报告', '',
        f'运行标识 {attempt.name}。完成 {downstream["roles"]} 个角色和 '
        f'{downstream["logical_endpoints"]:,} 个逻辑分类端点，共 {downstream["prediction_rows"]:,} 条评分记录。'
        f'数据支持为 {downstream["independent_contents"]} 个独立内容和 '
        f'{downstream["distinct_physical_visits"]} 次物理访问。', '',
        '## 1. 设计与配置', '',
        '- 四个目标伪部署轮换，按内容划分训练与留出。每角色包含两种源部署、一个伪目标和一个排除部署。'
        '原 120 个历史角色与 240 个新增轮换角色分别报告。',
        '- 在每个目标 C 上拟合 3 状态、32 隐藏单元的条件谱生成器。三带共 24 个频率，固定 400 次 CUDA64 AdamW 更新，'
        '学习率 0.002，显式矩阵 L2 为 0.0001。条件谱、联合谱、边际谱和父访问内异连接谱各占四分之一。'
        '连续编码拟合后用 PQ2 硬解码生成 12 维整数原子。',
        '- 分类使用 S、K00P、新真配和同访问内连接置换四种材料，各评估原 167 维和附加连接谱的 215 维。'
        '增广采用 8 视图及原 1/30 生成质量，凸头保留六类、权重 L2 0.0025、bias 无惩罚。'
        '扩展谱块单独缩放并执行 CORAL，原 167 维坐标保留。',
        '- 每个部署方向与遮蔽组先汇集 10 个角色的六类混淆矩阵，再提取 U-F1。36 格等权汇总。'
        '四项主比较共用同一组按业务分层的全局内容重采样，共 10,000 次。每条双侧区间覆盖率 98.75%，家族标称覆盖率 95%。',
        '', '## 2. 步骤与权限', '',
        '先核验并复用 36 角色先导端点，随后封存其余训练材料与模型。上游的合法 C 留出预测先于对应 C 真值读取。'
        '全模型封存后提取查询 post 谱袋并推理，全部预测封存后再读标签。最后在封存评分产品上计算统计量。'
        '实际 H、query-pre 和目标 U 训练数值保持关闭。', '',
        '## 3. 下游总体与主比较', '',
    ]
    indexed = {v['arm']: v for v in downstream['performance']}
    report += _table([
        [a, _pct(r['F1_U']), _pct(r['F1_C']), _pct(r['F1_all']), f"{r['CE_U']:.6f}",
         f"{r['CE_C']:.6f}", f"{r['Brier_U']:.6f}", f"{r['Brier_C']:.6f}", _pct(r['worst_deployment_F1_U'])]
        for a in ARMS for r in [indexed[a]]
    ], ['方案', 'U-F1', 'C-F1', '全类 F1', 'U-CE', 'C-CE', 'U-Brier', 'C-Brier', '最差部署 U-F1'])
    report += _table([
        [r['comparison'], r['candidate']+' − '+r['reference'], _pp(r['delta_F1_U']),
         f"[{_pp(r['lower'])}, {_pp(r['upper'])}]",
         '支持正增量' if r['lower'] > 0 else '支持负增量' if r['upper'] < 0 else '区间包含 0']
        for r in downstream['primary_comparisons']
    ], ['登记编号', '比较', 'U-F1 差值（百分点）', '98.75% 区间（百分点）', '区间判断'])
    report += _reading(downstream)
    report += ['## 4. 方向、谱扩展与错误分项', '']
    deployments = {(v['arm'], v['query_deployment']): v for v in downstream['deployment_performance']}
    dep_order = sorted({d for _, d in deployments})
    hist = {v['arm']: v for v in downstream['historical_performance']}
    rotated = {v['arm']: v for v in downstream['rotated_performance']}
    report += _table([
        [a, *[_pct(deployments[a, d]['F1_U']) for d in dep_order],
         _pct(hist[a]['F1_U']), _pct(rotated[a]['F1_U'])]
        for a in ARMS
    ], ['U-F1', *dep_order, '历史 120 角色', '新增 240 角色'])
    report += _table([
        [r['comparison'], r['candidate']+' − '+r['reference'] if r['candidate'] is not None
         else 'PCST 与 K00 的谱扩展增量之差', _pp(r['delta_F1_U']),
         f"[{_pp(r['lower'])}, {_pp(r['upper'])}]"]
        for r in downstream['secondary_comparisons']
    ], ['描述性编号', '比较', 'U-F1 差值（百分点）', '点态 95% 范围（百分点）'])
    report += _table([
        [r['comparison'], r['subset'], r['repaired'], r['new_error'],
         f"{r['reference_U_to_C']}→{r['candidate_U_to_C']}" if r['subset'] == 'U' else
         f"{r['reference_C_to_U']}→{r['candidate_C_to_U']}", f"{r['delta_CE']:+.6f}",
         f"{r['delta_Brier']:+.6f}"]
        for r in downstream['error_flips'] if r['comparison'].startswith('C') and r['subset'] != 'all'
    ], ['主比较', '真实业务组', '修复', '新增错误', 'U→C 或 C→U', 'CE 差', 'Brier 差'])
    report += _table([
        [r['candidate'], r['reference'], r['level'], _pp(r['delta_F1_C']),
         f"{100*r['allowed_loss']:.0f}", '通过' if r['passed'] else '超限']
        for r in downstream['C_cost']
    ], ['候选', '同列参照', '范围', 'C-F1 差值（百分点）', '允许下降（百分点）', '实践筛查'])
    report += [
        '全类概率指标、逐业务、方向、完整六类混淆矩阵和预测错误流向见表格。'
        + ' '.join(_link(stats_path.parent / f'{name}.csv', title) for name, title in (
            ('overall', '总体指标'), ('overall_business', '业务分项'), ('direction_metrics', '方向分项'),
            ('confusion_by_cell', '混淆矩阵'), ('error_flows', '错误流向'))), '',
        '## 5. 上游留出诊断', '',
        '上游比较采用 36 个固定角色，每角色四个 LOBO 切分和四个 MIX 切分。'
        '每个切分使用九个训练内容，余下三个内容分别沿 T 和 S 路径生成 M64。'
        'T 路径具有已认证的目标访问 pre/post 连接关联，S 路径只在内容级比较真实 post 袋。'
        '独立频率和硬解码后的分布评分提供描述性机制证据，业务用途由第 3 节的独立终点衡量。', '',
        *_upstream_table(upstream),
        '逐内容、LOBO−MIX 匹配差异、硬解码差异及散布账本见封存摘要。'+_link(upstream_path, '上游诊断摘要'), '',
        '## 6. 工程与预算', '',
        f'累计活动 {_duration(runtime.get("activity_seconds"))}，硬上限 {_duration(runtime.get("hard_seconds"))}，'
        f'保守预计门 {_duration(runtime.get("forecast_gate_seconds"))}。', '',
    ]
    for name, key in [('新训练角色', 'trained_roles'), ('新拟合分类头', 'new_fits'),
                      ('复用先导端点', 'pilot_endpoints_reused'), ('复用旧基线端点', 'legacy_endpoints_reused')]:
        if key in runtime:
            report.append(f'- {name} {runtime[key]}。')
    phase_rows = [[key, _duration(value)] for key, value in runtime.get('phase_seconds', {}).items()
                  if isinstance(value, (int, float))]
    if phase_rows:
        report += ['', *_table(phase_rows, ['阶段', '时间'])]
    gpu = runtime.get('gpu') or {}
    if isinstance(gpu.get('mean_utilization_percent'), (int, float)):
        report.append(f'GPU 平均利用率 {gpu["mean_utilization_percent"]:.1f}%。')
    report += ['', '全部统计及 bootstrap 原始记录通过阶段收据绑定。'+_link(stats_path, '统计摘要'), '']
    return '\n'.join(report)


def run(attempt, statistics, *, evaluation, upstream, full_runtime):
    """Write Markdown and an immutable receipt once both endpoints are sealed."""
    started = time.perf_counter()
    downstream, stats_seal, stats_path = _source(statistics, 'downstream statistics')
    up, upstream_seal, upstream_path = _source(upstream, 'upstream evaluation')
    scoring_seal = c.ROOT / c.canonical(evaluation['scored_complete']['path'])
    c.checked(scoring_seal, evaluation['scored_complete']['sha256'], 'report scoring receipt')
    report = c.DOC / f'full-results-{attempt.name}-20261106.md'
    runtime_path = attempt / 'report-runtime.json'
    c.require(not c.fs(report).exists(), 'new full report must have its own immutable attempt')
    c.immutable(runtime_path, full_runtime)
    c.atomic(report, _render(attempt, downstream, up, full_runtime, stats_path, upstream_path).encode('utf-8'))
    marker = attempt / 'report-complete.json'
    c.seal(marker, [report, runtime_path, stats_seal, upstream_seal, scoring_seal],
           experiment='PCST1', phase='P4-report', source_only=True, actual_H_evaluated=False)
    c.verify_receipt(marker)
    return dict(report=c.descriptor(report), complete=c.descriptor(marker),
                seconds=time.perf_counter()-started)
