"""CMB1 full-run reports from sealed aggregate evidence only.

Entry point: ``generate(summary=None, statistics=None, *, out=None, doc=None,
status=None)``. ``summary`` is an optional execution-summary mapping (or JSON
path); ``statistics`` is the directory written by ``full_evaluate.score`` or
its aggregate-result mapping. Defaults point to the CMB1 run's ``full`` tree.
The three global barriers and independent statistics replay are still required
when mappings are supplied. Before then only a status report is emitted.

This module imports neither the training runtime nor Torch. It never opens H
features, scored visits, model payloads, error-pack tensors or raw traffic.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import uuid


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'outputs/conditional-mean-bias-20261025/run-01'
DOC = ROOT / 'docs/conditional-mean-bias'
PROTOCOLS = ['shadowsocks', 'vless', 'trojan', 'vmess']
KINDS = ['CONST', 'LIN', 'LOCAL4', 'FOURIER8']
NEW_ARMS = [p + '-' + k for p in ['P', 'G'] for k in KINDS] + [
    'P-LOCAL4-GroupTarget', 'P-FOURIER8-GroupTarget']
OLD_ARMS = ['PP', 'G-FULL', 'RR', 'RP', 'RG', 'S', 'L-P']
ARMS = NEW_ARMS + OLD_ARMS
PRIMARY = [('P-LIN', 'P-CONST'), ('P-LOCAL4', 'P-LIN'),
           ('P-FOURIER8', 'P-LIN'), ('P-LOCAL4', 'G-LOCAL4'),
           ('P-FOURIER8', 'G-FOURIER8'), ('P-LOCAL4', 'S'), ('P-FOURIER8', 'S')]
LABELS = ['bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback']
SHORT = ['Bing搜索', 'MDN文档', 'GitHub仓库', 'Wikipedia文章', 'YouTube搜索', 'YouTube播放']
STAT_TABLES = {'pooled': 'pooled', 'deployment': 'deployment',
               'summary': 'deployment-mask', 'classes': 'classes',
               'business': 'business', 'business_U': 'business-U',
               'deployment_business': 'deployment-business', 'content': 'content',
               'confusion': 'confusion', 'crossings': 'C-U-crossings',
               'flips': 'error-flips', 'flip_summary': 'error-flip-summary'}
PILOT_SECONDS = 1008.951
HARD_SECONDS = 19.5 * 3600
GATE_SECONDS = 15.6 * 3600


def _fs(path):
    value = str(Path(path).absolute())
    if os.name == 'nt' and not value.startswith('\\\\?\\'):
        value = '\\\\?\\UNC\\' + value[2:] if value.startswith('\\\\') else '\\\\?\\' + value
    return Path(value)


def _read(path):
    return json.loads(_fs(path).read_text(encoding='utf-8-sig'))


def _optional(path):
    return _read(path) if _fs(path).exists() else {}


def _digest(path):
    h = hashlib.sha256()
    with _fs(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def _display(path):
    p = Path(path).resolve()
    return p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix()


def _write(path, text, roots):
    path = Path(path).resolve()
    if not any(path.is_relative_to(Path(root).resolve()) for root in roots):
        raise RuntimeError('Report output outside configured report roots')
    _fs(path.parent).mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex[:8] + '.tmp')
    _fs(temporary).write_text(text, encoding='utf-8')
    os.replace(_fs(temporary), _fs(path))


def _cell(value, digits=6):
    if value is None:
        return 'NA'
    if isinstance(value, float):
        return f'{value:.{digits}f}' if math.isfinite(value) else 'NA'
    if isinstance(value, (dict, list, tuple)):
        value = json.dumps(value, ensure_ascii=False, default=str)
    return str(value).replace('|', '\\|').replace('\n', ' ')


def _table(records, digits=6):
    if records is None:
        return '尚无封存记录。\n'
    if hasattr(records, 'to_dict'):
        records = records.to_dict('records')
    records = list(records)
    if not records:
        return '尚无封存记录。\n'
    columns = list(dict.fromkeys(k for row in records for k in row))
    lines = ['| ' + ' | '.join(columns) + ' |', '| ' + ' | '.join(['---'] * len(columns)) + ' |']
    lines.extend('| ' + ' | '.join(_cell(row.get(k), digits) for k in columns) + ' |' for row in records)
    return '\n'.join(lines) + '\n'


def _scalars(value, prefix=''):
    result = []
    for key, item in value.items() if isinstance(value, dict) else []:
        key = prefix + '.' + key if prefix else str(key)
        if isinstance(item, dict):
            result.extend(_scalars(item, key))
        elif isinstance(item, (str, bool, int, float)) or item is None:
            result.append(dict(field=key, value=item))
    return result


def _frame_records(frame):
    return frame.to_dict('records') if hasattr(frame, 'to_dict') else list(frame or [])


def _metric_rows(frame):
    rows = []
    percentages = {'F1_U', 'F1_C', 'F1_all', 'F1', 'accuracy', 'accuracy_U', 'accuracy_C',
                   'worst_deployment_F1_U'}
    keys = ['target', 'group', 'arm', 'label_id', 'scope', 'F1_U', 'F1_C', 'F1_all', 'F1',
            'accuracy_U', 'accuracy_C', 'accuracy', 'correct_U', 'correct_C', 'correct',
            'errors_U', 'errors_C', 'errors', 'n_U', 'n_C',
            'CE_U', 'CE_C', 'CE', 'Brier_U', 'Brier_C', 'Brier',
            'max_CE_U', 'max_CE_C', 'max_CE', 'wrong_confidence_U', 'wrong_confidence_C',
            'wrong_confidence', 'worst_deployment_F1_U']
    for row in _frame_records(frame):
        record = {}
        for key in keys:
            if key in row:
                value = row[key]
                record[key + '_pct' if key in percentages else key] = (
                    100 * float(value) if key in percentages and value is not None else value)
        if record:
            rows.append(record)
    return rows


def _barriers(out):
    rows, values = [], {}
    for name in ['models-complete', 'predictions-complete', 'statistics-complete']:
        path = out / 'full' / (name + '.json')
        value = _optional(path)
        values[name] = value
        rows.append(dict(barrier=name, exists=_fs(path).exists(), passed=value.get('passed') is True,
                         receipt=_display(path)))
    # Bind only small JSON barriers. The classifier and prediction payloads
    # themselves are the independent verifier's responsibility, never opened
    # here merely to render a report.
    predicted = values['predictions-complete']
    if predicted.get('models_complete_sha256') is not None:
        path = out / 'full/models-complete.json'
        if not _fs(path).exists() or _digest(path) != predicted['models_complete_sha256']:
            raise RuntimeError('Prediction/model report barrier binding changed')
    statistics = values['statistics-complete']
    for name in ['complete.json', 'verification.json']:
        path = out / 'full/statistics' / name
        expected = statistics.get('files', {}).get(_display(path))
        if statistics.get('passed') is True and expected is None:
            raise RuntimeError('Global statistics barrier lacks report receipt authority')
        if expected is not None and (not _fs(path).exists() or _digest(path) != expected):
            raise RuntimeError('Global statistics report barrier binding changed')
    return rows, values


def _statistics(source, out):
    """Read aggregate tables, never row-level H predictions or features."""
    import pandas as pd
    if isinstance(source, dict):
        directory = out / 'full/statistics'
        if _optional(directory / 'complete.json').get('passed') is True:
            # A convenience in-memory result never replaces the independently
            # bound on-disk result used for a final scientific report.
            return _statistics(directory, out)
        result = dict(source)
        result['receipt'] = {}
        result['verification'] = {}
        return result, []
    directory = Path(source) if source is not None else out / 'full/statistics'
    receipt = _optional(directory / 'complete.json')
    verification = _optional(directory / 'verification.json')
    expected = verification.get('statistics_complete_sha256')
    if expected is not None and _digest(directory / 'complete.json') != expected:
        raise RuntimeError('Independent report statistics binding changed')
    result = dict(receipt=receipt, verification=verification)
    used = []
    # The scoring receipt authorizes only aggregate files used below. Do not
    # hash/read arbitrary receipt members, which may include model tensors.
    files = receipt.get('files', {})
    for key, stem in STAT_TABLES.items():
        path = directory / (stem + '.parquet')
        if not _fs(path).exists():
            result[key] = []
            continue
        expected = files.get(_display(path), files.get(path.name))
        if receipt.get('passed') is True and expected is None:
            raise RuntimeError('Report statistic missing sealed authority: ' + _display(path))
        if expected is not None and _digest(path) != expected:
            raise RuntimeError('Sealed report statistic changed: ' + _display(path))
        with _fs(path).open('rb') as handle:
            result[key] = pd.read_parquet(handle)
        used.append(path)
    for key, name in [('primary', 'primary-mechanism.json'), ('costs', 'C-cost.json')]:
        path = directory / name
        result[key] = _optional(path)
        if _fs(path).exists():
            expected = files.get(_display(path), files.get(path.name))
            if receipt.get('passed') is True and expected is None:
                raise RuntimeError('Report statistic missing sealed authority: ' + _display(path))
            if expected is not None and _digest(path) != expected:
                raise RuntimeError('Sealed report statistic changed: ' + _display(path))
            used.append(path)
    used.extend(p for p in [directory / 'complete.json', directory / 'verification.json'] if _fs(p).exists())
    return result, used


def _complete_evidence(stats, barriers):
    issues = [name for name, item in barriers.items() if item.get('passed') is not True]
    receipt = stats.get('receipt', {})
    verify = stats.get('verification', {})
    if receipt.get('passed') is not True:
        issues.append('statistics/complete.json')
    if verify.get('passed') is not True:
        issues.append('独立统计重放')
    for key, expected in [('rows', 24480), ('roles', 60), ('arms', 17), ('logical_endpoints', 1020)]:
        if receipt.get(key) != expected:
            issues.append('statistics receipt ' + key)
    for key in STAT_TABLES:
        if not _frame_records(stats.get(key)):
            issues.append('统计输出 ' + key)
    arms = [r.get('arm') for r in _frame_records(stats.get('pooled'))]
    if len(arms) != 17 or set(arms) != set(ARMS):
        issues.append('完整17臂合并成绩')
    primary = stats.get('primary', {})
    comparisons = primary.get('comparisons', [])
    if primary.get('family') != 7 or len(comparisons) != 7:
        issues.append('七项比较家族')
    else:
        for row, (candidate, reference) in zip(comparisons, PRIMARY):
            if row.get('terms') != {candidate: 1, reference: -1}:
                issues.append('预登记比较顺序或系数')
                break
    if primary.get('draws', primary.get('bootstrap_draws')) != 10000:
        issues.append('10000共同内容簇抽样')
    if primary.get('seed', primary.get('bootstrap_seed')) != 20261025:
        issues.append('固定统计seed')
    return list(dict.fromkeys(issues))


def _contrast_rows(primary):
    rows = []
    for row in primary.get('comparisons', []):
        lo, hi = float(row['CI_low']), float(row['CI_high'])
        state = '支持该项正向差异' if lo > 0 else ('显示该项负向差异' if hi < 0 else '方向未建立；不等于等效')
        rows.append(dict(comparison=row['name'], delta_F1_U_pp=100 * float(row['delta_F1_U']),
                         CI_low_pp=100 * lo, CI_high_pp=100 * hi, interpretation=state))
    return rows


def _cost_rows(costs):
    if isinstance(costs, dict):
        costs = costs.get('arms', [])
    rows = []
    for item in costs or []:
        row = dict(arm=item['arm'], overall_C_cost_pp=100 * float(item['overall_C_F1_cost']))
        row.update({key + '_cost_pp': 100 * float(value) for key, value in item.get('deployment_C_cost', {}).items()})
        row['practice_screen_passed'] = item.get('passed')
        rows.append(row)
    return rows


def _stops(out):
    rows = []
    for directory in [out / 'stops', out / 'full/stops']:
        for path in sorted(directory.glob('*.json')) if _fs(directory).exists() else []:
            value = _read(path)
            rows.append(dict(path=_display(path), stage=value.get('stage'),
                             type=value.get('type'), error=value.get('error', value.get('reason')),
                             activity_seconds=value.get('activity_seconds')))
    return rows


def _runtime(out, summary):
    # The original activity ledger is the single budget authority. Its pilot
    # subtotal is frozen; full_seconds is added without resetting activity.
    ledger = _optional(out / 'cost-ledger.json')
    activity = ledger.get('activity_seconds', summary.get('activity_seconds'))
    return ledger, activity


def _diagnostics(out):
    """Stream sealed legal-C aggregate outputs; no raw/latent/error tensors."""
    import pandas as pd
    summaries, errors, spectra, margins = [], [], [], []
    directory = out / 'diagnostics'
    for marker in sorted(directory.rglob('complete.json')) if _fs(directory).exists() else []:
        receipt = _read(marker)
        if receipt.get('passed') is not True:
            continue
        if not receipt.get('version', '').startswith('CMB1-C-transfer'):
            continue
        for stem in ['summary.json', 'errors.parquet', 'finite-cf.parquet', 'margins.parquet']:
            if not _fs(marker.parent / stem).exists():
                raise RuntimeError('Sealed legal-C scope missing report member: ' + _display(marker.parent / stem))
        path = marker.parent / 'summary.json'
        value = _optional(path)
        if value:
            expected = receipt.get('files', {}).get(_display(path))
            if expected is None or _digest(path) != expected:
                raise RuntimeError('Legal-C summary missing sealed authority: ' + _display(path))
            summaries.append(value)
        files = receipt.get('files', {})
        for stem, destination in [('errors', errors), ('finite-cf', spectra), ('margins', margins)]:
            path = marker.parent / (stem + '.parquet')
            if not _fs(path).exists():
                continue
            expected = files.get(_display(path), files.get(path.name))
            if expected is None or _digest(path) != expected:
                raise RuntimeError('Legal-C report source missing sealed authority: ' + _display(path))
            with _fs(path).open('rb') as handle:
                frame = pd.read_parquet(handle)
            # Each scope is aggregated before the next is opened.
            keys = [k for k in ['scope_kind', 'arm', 'path', 'mode'] if k in frame]
            numeric = [k for k in frame if (k.endswith('_RMSE') or k.endswith('_signed_mean')
                       or k in ['raw_error', 'centered_error', 'modulus_error', 'error'])
                       and k not in keys]
            if keys and numeric:
                destination.extend(frame.groupby(keys, dropna=False, sort=False)[numeric].mean().reset_index().to_dict('records'))
    def average(rows):
        if not rows:
            return []
        frame = pd.DataFrame(rows)
        keys = [k for k in ['scope_kind', 'arm', 'path', 'mode'] if k in frame]
        return frame.groupby(keys, dropna=False, sort=False).mean(numeric_only=True).reset_index().to_dict('records')
    identifiers = {r.get('scope_id') for r in summaries}
    kinds = {k: len({r.get('scope_id') for r in summaries if r.get('scope_kind') == k})
             for k in ['content', 'business']}
    return dict(summaries=summaries, errors=average(errors), spectra=average(spectra), margins=average(margins),
                completed_scopes=len(identifiers), complete=len(identifiers) == 480 and
                kinds == {'content': 240, 'business': 240})


def _figures(stats, doc):
    """Python plots of existing aggregates; no new estimates or model choice."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    pooled = {r['arm']: r for r in _frame_records(stats['pooled'])}
    files = []
    directory = doc / 'figures'
    _fs(directory).mkdir(parents=True, exist_ok=True)
    figure, axes = plt.subplots(2, 1, figsize=(12, 8), layout='constrained')
    positions = list(range(len(ARMS)))
    axes[0].bar(positions, [100 * pooled[a]['F1_U'] for a in ARMS], color='#277DA1')
    axes[1].bar(positions, [100 * pooled[a]['F1_C'] for a in ARMS], color='#90BE6D')
    for axis, scope in zip(axes, ['U', 'C']):
        axis.set_xticks(positions, ARMS, rotation=35, ha='right')
        axis.set_ylabel(scope + ' six-class macro-F1 (%)')
        axis.set_ylim(0, 100)
    path = directory / 'CMB1-all-seventeen-methods.png'
    figure.savefig(_fs(path), dpi=180)
    plt.close(figure)
    files.append(path)
    comparisons = _contrast_rows(stats['primary'])
    figure, axis = plt.subplots(figsize=(11, 5), layout='constrained')
    for i, row in enumerate(comparisons):
        axis.plot([row['CI_low_pp'], row['CI_high_pp']], [i, i], color='#277DA1')
        axis.plot(row['delta_F1_U_pp'], i, 'o', color='#277DA1')
    axis.axvline(0, color='gray', linestyle='--')
    axis.set_yticks(range(7), [r['comparison'] for r in comparisons])
    axis.set_xlabel('U macro-F1 difference (percentage points); 99.2857143% intervals')
    path = directory / 'CMB1-registered-seven-contrasts.png'
    figure.savefig(_fs(path), dpi=180)
    plt.close(figure)
    files.append(path)
    return files


def _design():
    body = '## 2. 数据、权限与独立样本\n\n'
    body += ('SS、VLESS、Trojan、VMess四TCP部署，六业务、30全局内容、每内容每部署四重复，480次不同访问。'
             '五内容外折×四目标部署×三C/U遮蔽共60角色；同内容全部部署、重复、两侧及内部连接整体同折。'
             '每角色三源24内容/288访问；目标C四业务16内容/64访问，目标U两业务8内容/32训练访问的两侧数值均禁用。'
             'H为六内容24访问；所有正式端点封存后只读post推理，所有预测封存后才读标签评分。\n\n'
             '每臂1,440条角色化预测中U为480、C为960，仍只对应480次不同访问。视图、角色、连接、'
             '核和重复拟合均不增加独立内容数。G使用独立组侧数据，只共享内容token，不恢复repeat映射或逐访问桥。'
             '报告只读取封存汇总，不重新读取H特征。\n\n')
    body += '## 3. 方法、材料与固定配置\n\n'
    body += ('冻结CC1生成器、M=8、seed20261019、K=8残差池、12维codec及Z167-POS（H96/T11/Q60-POS）。'
             '新修正替换原PTP共同平移，原raw M8为权威，旧delta只逆去一次作核对。'
             'CONST来自本轮严格LOCO误差，其估计路径与旧PP不同，二者差异不能全部归给条件非线性。\n\n')
    body += _table([
        dict(item='q3', fixed='log1p(F)、log1p(sum unique bytes)、zero-down fraction；无标签/ID/域名/部署数值输入'),
        dict(item='上下文尺度', fixed='当前训练C加权总体SD，低于1e-10置1；与CC1子核自己的context尺度分开'),
        dict(item='LOCAL4', fixed='最多4中心；seed20261025；单次加权kmeans++；最多100步；tol1e-10；固定软门控'),
        dict(item='FOURIER8', fixed='seed20261025；固定8对sin/cos；频率不学习、不按H选择'),
        dict(item='输出头', fixed='167输出加权平方风险＋统一设计谱EDF Ridge；截距不惩罚；不额外除以167或n'),
        dict(item='EDF', fixed='rank>2非截距EDF=2；rank1/2取rank/2；rank0为CONST代数别名'),
        dict(item='新头数值门', fixed='原梯度∞≤1e-8；原方程/独立重放相对误差≤1e-10'),
        dict(item='正式干预', fixed='先逐源父算g(q)，每业务48父等权平均Delta，再向全部八视图施加同一业务常量'),
        dict(item='新LR', fixed='完整W/b重训；sum(w CE)+.0005(1+t_r)||W||²；bias不正则；继承角色尺度和t'),
        dict(item='分类质量', fixed='C64行各1/96；U768视图行各1/2304；每类1/6、总1；不再除以832'),
        dict(item='原NR2', fixed='1024 LBFGS＋最多32 Newton；max_iter4000/max_eval20000；原梯度∞≤1e-5，重放差<1e-10'),
        dict(item='设备', fixed='Pytorch312；训练/回归/推理CUDA float64；元数据、统计及报告可CPU'),
    ]) + '\n'
    body += ('P/G各CONST、LIN、LOCAL4、FOURIER8与两个P-GroupTarget共十新臂；PP、G-FULL、RR、RP、RG、S、L-P七旧参照全部保留。'
             'S/L-P继承各自原风险，不能冒称与新臂相同训练槽。P-GroupTarget只换新回归目标，保持P核、q尺度、设计、lambda和质量；'
             '验证截距相等及系数差恒等式，不能将其称为完全无配对或post-only。\n\n'
             'C的特征、标签、质量和顺序逐元素保持；每业务U中心化行及父内八视图差保持，误差≤1e-10。'
             '不把g(mean q)当成mean g(q)，不裁负、不重归一、不回投物理可行域。逐父修正仅为离线诊断，不代表正式材料干预。\n\n')
    body += '## 4. 实施步骤与嵌套隔离\n\n'
    body += ('P0注册60角色、来源、scope DAG和权限；P1固定f0/G0四部署完成40最终LR、120头、328新完整核与合法C工程先导；'
             '批准恢复后P2/P3补齐正式严格LOCO及480个外诊断scope，P4认证全部1,020逻辑端点，P5完成全臂预测封存和一次评分，'
             'P6独立统计重放、保留旧停止并结项。\n\n'
             '正式16内容修正的误差来自15内容完整残差核，其供体中心继续排除自身。内容外/业务外各240个12内容scope，'
             '训练误差来自内部11内容完整核，最小供体中心10内容。每个LOCO先产raw167，再转到父scope统一post尺度；'
             '业务外留出四内容在全部部署拟合中排除，不能切旧full-C误差表冒充严格嵌套。\n\n'
             '600新最终LR含合格的40先导端点，420旧逻辑端点只有模型、尺度、t、风险、成员、SHA和预测完全兼容才复用。'
             '完整核不是其中的LOCO中心；中心缓存命中不等于完整残差池命中。原子预测封存后才开放其held C-post。\n\n')
    return body


def _runtime_body(out, summary, ledger, activity):
    body = '## 5. 累计预算、实际计时、恢复与CUDA\n\n'
    body += ('完整轮累计硬上限19.5小时（70,200秒），保守预计门15.6小时（56,160秒）。'
             '已发生先导1,008.951秒计入同一累计额度；没有在恢复时归零。固定收尾额及单scope启动前最坏成本检查继续生效。\n\n')
    if activity is not None:
        body += f'报告前累计活动 **{float(activity):.3f}秒（{float(activity)/3600:.6f}小时）**，最终报告和退出仍由调用方记账。\n\n'
    else:
        body += '尚无本轮累计活动台账，不能以预计或先导时间填成实际全轮成本。\n\n'
    body += _table([dict(field=k, value=ledger.get(k)) for k in
                    ['pilot_seconds', 'full_seconds'] if k in ledger], 3) + '\n'
    recovery = _optional(out / 'manifests/full-recovery-contract.json')
    if recovery:
        body += '恢复合同中的批准额度及先导计费绑定：\n\n'
        body += _table(_scalars(recovery.get('budget', {})), 3) + '\n'
    body += _table([{k: row.get(k) for k in ['stage', 'status', 'mode', 'seconds', 'activity_seconds'] if k in row}
                    for row in ledger.get('stages', [])], 3) + '\n'
    body += _table(_scalars(summary.get('forecast', summary.get('budget', {}))), 3) + '\n'
    body += ('累计活动按并发墙钟记录，嵌套原子操作的component_sum用于定位成本，不能再次相加。'
             '原计划675,840新增M8摘要行依赖兼容旧抽样；先导固定新CMB1诊断键的预计为921,600摘要/115,200父查询。'
             '不同purpose/key的旧抽样不冒充共同随机数；实际物理生成、逻辑拟合和缓存复用须分别记账。\n\n')
    runtime = summary.get('runtime', {})
    if runtime:
        body += _table(_scalars(runtime), 3) + '\n'
    gpu = _optional(out / 'full/engineering/GPU-latest.json') or _optional(out / 'engineering/GPU-latest.json')
    body += '### CUDA观测\n\n' + _table(_scalars(gpu), 4) + '\n'
    body += ('监测覆盖其记录的计算、排序、哈希、I/O和评分阶段；低利用率不等于数值失败，显存占满也不等于吞吐。'
             '没有为占用率改变精度、生成算法或验收门。未另证实的并行/Graph路径不能写成已启用。\n\n'
             '### 恢复、旧停止与交接缺口\n\n'
             '历史停止文件全部保留，未封存工作不能复用。首次批量已计算16中心而只有1个成功落盘；其余15个未封存，'
             '先导4,456逻辑中心包含该1个恢复中心与4,455个后续新求解，不能据此省略失败计算成本。'
             'Windows路径补丁与源码冻结交错的原source-handoff gap保留；后续以新修订独立重放128条P/G误差行认证复用，'
             '不回写为原记录从无缺口。恢复合同、来源链、封存哈希和独立重放继续约束复用。\n\n')
    body += _table(_stops(out), 3) + '\n'
    return body


def _diagnostic_documents(diag):
    source = '# CMB1 合法C条件误差与迁移诊断\n\n'
    source += f"已封存外scope：{diag['completed_scopes']}/480；完整状态：{diag['complete']}。\n\n"
    source += ('以下为当前父scope坐标内、合法C的描述性误差，各scope训练集和尺度不同。'
               '源pre路径S与目标pre路径T分开；原单位和标准单位、H96/T11/Q60分开；局部MSE不能替代H分类。'
               '逐父诊断可改变父间形状，正式材料只施加业务常量，两种模式不能混写。\n\n')
    source += _table(diag['errors']) + '\n## 合法probe margin\n\n' + _table(diag['margins']) + '\n'
    source += ('业务外留出真类无合法训练支持，其真类margin依约为NA；不借见过held内容的full-C或实际H probe补齐。'
               '内容外probe只在训练成员、尺度、t和原风险兼容时复用MGD1。各scope均值为描述，角色化组数不增加独立样本。\n')
    cf = '# CMB1 有限特征函数与编码层边界\n\n'
    cf += _table(diag['spectra']) + '\n'
    cf += ('24个冻结有限频点只描述有限投影。业务常量平移应只改变原点相位，模长及中心化特征函数保持；'
           '逐父诊断不受相同不变量约束。有限频点不能识别完整分布、协议状态、真实LTI传递函数或信息论可逆性。\n\n'
           'U0为decode预测中心后汇聚；U2为完整decode八视图分别汇聚再平均，等于回归使用的m0。'
           'U1先平均decoded连接再汇聚若未通过原整数验证即记NA，不取整、不绕过validate；U1−U0和U2−U1随之NA。'
           '真实post round-trip仅作合法C诊断，不注入生成材料，不据此更换codec。\n')
    return source, cf


def generate(summary=None, statistics=None, *, out=None, doc=None, status=None):
    """Write a complete report, or an honest stopped/partial status report.

    ``summary`` may include activity_seconds, forecast/budget, runtime and
    counts. ``statistics`` accepts the full_evaluate aggregate mapping or a
    directory. Supplying either does not bypass sealed completion barriers.
    ``status`` is descriptive text and cannot force completion. No training,
    tensor loading, raw H read, inference or bootstrap occurs here.
    """
    out, doc = Path(out or OUT), Path(doc or DOC)
    if isinstance(summary, (str, Path)):
        summary = _read(summary)
    if summary is None:
        summary = _optional(out / 'full/execution-summary.json') or _optional(out / 'full/progress.json')
    summary = dict(summary)
    barriers, seals = _barriers(out)
    stats, inputs = _statistics(statistics, out)
    issues = _complete_evidence(stats, seals)
    classification_complete = not issues
    diag = _diagnostics(out) if classification_complete else None
    if diag is not None and not diag['complete']:
        issues.append('240内容外及240业务外合法C诊断scope')
    ledger, activity = _runtime(out, summary)
    complete = not issues
    roots = [out, doc]
    document = '# CMB1 条件均值偏差：' + ('完整实验报告' if complete else '完整轮状态报告') + '\n\n'
    document += '## 1. 完成状态与主要结果\n\n'
    if complete:
        document += ('已完成十新臂和七旧参照、60角色、1,020逻辑端点、24,480条角色化预测及独立统计重放。'
                     '600新最终LR含认证复用先导；420旧参照按兼容合同复用。全部17臂一并报告，不按H选择赢家。\n\n')
        document += _table(_contrast_rows(stats['primary']), 4) + '\n'
    else:
        document += ('**完整实验尚未通过全部封存/独立验收门，本文件只报告实际进度。** '
                     '未运行角色/scope为not_run，不是阴性结果、精确基线回退或已完成的业务检验。\n\n')
        document += '待完成证据：' + '；'.join(issues) + '。\n\n'
    if status:
        document += '运行状态：' + str(status) + '。\n\n'
    if classification_complete and not complete:
        document += (f"分类预测与统计已封存，合法C外诊断仅{diag['completed_scopes']}/480。"
                     '当前仍为全轮未完成状态，保留全部固定工作范围。\n\n')
    document += _table(barriers) + '\n' + _table(_scalars(summary.get('counts', {})), 0) + '\n'
    document += _design() + _runtime_body(out, summary, ledger, activity)
    docs, figures = [], []
    if complete:
        source, cf = _diagnostic_documents(diag)
        document += ('## 6. 全部十七臂H业务结果\n\nF1/准确率为百分比，CE/Brier原值越低越好。'
                     '合并表correct/errors为各部署×遮蔽五折合并计数再等权平均；下文错误流向另给全角色原计数。\n\n')
        document += _table(_metric_rows(stats['pooled'])) + '\n'
        document += '![十七臂结果](figures/CMB1-all-seventeen-methods.png)\n\n'
        document += '## 7. 唯一七项主要家族\n\n' + _table(_contrast_rows(stats['primary'])) + '\n'
        document += ('各项99.2857143%双侧区间，名义95% Bonferroni家族目标；10,000次、seed20261025，'
                     '每业务五独立内容有放回抽五次，所有方法、部署、重复、遮蔽共享内容乘数。'
                     '先合五折完整六类混淆矩阵，再计算F1_U并对部署×遮蔽等权；C→U假阳性保留，不改成U二分类。'
                     'NumPy独立重放同一抽样和差异。区间条件于固定模型，不包含重训练变异或长期方法搜索。'
                     'PP/RR/RP/RG/L-P和GroupTarget均为解释性比较，不按最好结果扩家族；跨零不等效。\n\n'
                     '![七项区间](figures/CMB1-registered-seven-contrasts.png)\n\n')
        document += '## 8. 全部署与逐业务\n\n' + _table(_metric_rows(stats['deployment'])) + '\n'
        document += '逐业务使用该业务作为U的遮蔽组，不与其C成绩混合；分项为描述性结果。\n\n'
        document += _table(_metric_rows(stats['business_U'])) + '\n'
        document += '## 9. C代价、概率质量与错误去向\n\n' + _table(_cost_rows(stats.get('costs', {}))) + '\n'
        document += ('正代价表示相对S损失。总体1个百分点、单部署2个百分点仅为预定实践筛查，'
                     '不是统计非劣效证明，不用于事后删臂。CE、Brier、最大CE、错误置信度与分类决策分别阅读。\n\n')
        import pandas as pd
        crossings = pd.DataFrame(_frame_records(stats['crossings']))
        if len(crossings):
            values = [k for k in ['U_correct', 'U_to_C', 'U_to_U_error', 'C_correct', 'C_to_U', 'C_to_C_error'] if k in crossings]
            document += _table(crossings.groupby('arm', sort=False)[values].sum().reset_index(), 0) + '\n'
        flips = pd.DataFrame(_frame_records(stats['flips']))
        if len(flips):
            keys = [k for k in ['candidate', 'reference', 'is_U'] if k in flips]
            values = [k for k in ['repaired', 'added_error', 'changed'] if k in flips]
            document += _table(flips.groupby(keys, sort=False)[values].sum().reset_index(), 0) + '\n'
        document += '## 10. 条件误差、有限CF与编码层\n\n'
        document += f"合法C外scope封存 **{diag['completed_scopes']}/480**；完整：**{diag['complete']}**。\n\n"
        document += ('见[条件误差迁移](conditional-error-transfer.md)与[有限特征函数](finite-characteristic-functions.md)。'
                     '业务外真类margin依约NA，U1未通过原整数验证即NA。恢复/有限CF改善不能代替H收益，'
                     '目标pre诊断改善也不能自动外推正式源pre应用。\n\n')
        document += '## 11. 独立验收\n\n' + _table(_scalars(stats['verification'])) + '\n'
        figures = _figures(stats, doc)
        appendices = [('conditional-error-transfer.md', source), ('finite-characteristic-functions.md', cf),
                      ('deployment-business-results.md', '# CMB1 全部署、遮蔽与业务结果\n\n'
                       + _table(_metric_rows(stats['summary'])) + '\n## 逐类\n\n' + _table(_metric_rows(stats['classes']))
                       + '\n## 部署与业务\n\n' + _table(_metric_rows(stats['deployment_business']))
                       + '\n## 全业务（含其C/U角色）\n\n' + _table(_metric_rows(stats['business']))
                       + '\n## 逐内容\n\ncorrect为该部署/遮蔽内容内正确比例；并非新增独立样本。\n\n'
                       + _table(stats['content'])
                       + '\n## 逐部署错误翻转\n\n' + _table(stats['flip_summary'], 0)),
                      ('confusion-matrices.md', '# CMB1 完整六类混淆\n\n行真值、列预测；角色化计数不增加独立访问。\n\n'
                       + _table(stats['confusion'], 0))]
        for name, value in appendices:
            path = doc / name
            _write(path, value, roots)
            docs.append(path)
    else:
        document += '## 6. 业务结果与统计\n\n完整封存及独立重放前，不发布部分H-F1、CE/Brier或比较区间来决定其余角色是否继续。\n\n'
    document += '## 12. 结论范围、负结果与停止边界\n\n'
    document += ('CONST有用不等于条件非线性有增量；LIN优于CONST而LOCAL/Fourier不优于LIN时，只支持简单条件化。'
                 '内容外改善而业务外未改善时，不能声称跨业务偏差关系已建立；相对GroupTarget接近不能证明实例身份无价值，'
                 '也不能与不同基础核的P−G混同。接近RP仍须同时阅读RR、S与L-P，不把位置修复包装成全面胜出。\n\n'
                 '本轮最多支持当前q3、固定门控/基、收缩及类别常量平移程序。有限频点不能识别完整分布、协议状态、'
                 '精确传递函数或真实流量可逆性；pre是代理入口，不是真实直连反事实。30内容已被多轮研究，'
                 '本轮封存不能消除历史研究选择，也不是外部日期、未见配置或在线无索引验证。\n\n'
                 '数值、权限、来源或预算不合格时保留停止与实际成本，未完成工作不记阴性；不放宽门、删臂或借H重选频率、'
                 '专家数、seed、lambda或生成器。此候选结项后冻结，不自动开启扩大方法的分支。\n')
    names = ['complete-report.md', 'design-steps-results-analysis.md'] if complete else ['full-status-report.md']
    for name in names:
        path = doc / name
        _write(path, document, roots)
        docs.append(path)
    receipt_path = out / 'full/reports' / ('complete.json' if complete else 'status.json')
    receipt = dict(passed=True, classification_complete=classification_complete,
                   full_experiment_complete=complete, report=_display(doc / names[0]),
                   new_training=False, raw_H_feature_reads=0, tensor_loads=0, issues=issues,
                   activity_seconds_at_report=activity, files={_display(p): _digest(p) for p in [*docs, *figures]},
                   aggregate_inputs={_display(p): _digest(p) for p in inputs})
    _write(receipt_path, json.dumps(receipt, ensure_ascii=False, indent=2, allow_nan=False) + '\n', roots)
    return dict(passed=True, classification_complete=classification_complete,
                full_experiment_complete=complete, report=_display(doc / names[0]),
                receipt=_display(receipt_path), files=[_display(p) for p in [*docs, *figures]], issues=issues)


def run():
    """Compatibility with report-style stage runners."""
    return generate()


if __name__ == '__main__':
    print(json.dumps(generate(), ensure_ascii=False))
