"""PCV1 full reports from authenticated JSON and aggregate Parquet only.

``generate`` never trains, opens tensors, reads raw H, infers, scores visits or
resamples.  Supplied mappings are conveniences, never completion authority.
The root comes from ``common`` so a frozen source snapshot keeps the active
``PCV1_WORKSPACE_ROOT`` rather than deriving a workspace from snapshot depth.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
import uuid

import common as c


ROOT, OUT, DOC = c.ROOT, c.OUT, c.DOC
ARMS = list(c.ARMS)
PRIMARY = list(c.PRIMARY)
DIAGNOSTIC_ARMS = ['ZERO', *c.HEAD_NAMES]
STAT_TABLES = {
    'pooled': 'pooled', 'deployment': 'deployment', 'summary': 'deployment-mask',
    'classes': 'classes', 'business': 'business', 'business_U': 'business-U',
    'deployment_business': 'deployment-business', 'content': 'content',
    'confusion': 'confusion', 'crossings': 'C-U-crossings', 'flips': 'error-flips',
    'flip_summary': 'error-flip-summary', 'content_errors': 'content-errors',
}
PILOT_SECONDS, HARD_SECONDS, GATE_SECONDS = 237.12240570003632, 11700., 9360.
DIAGNOSTIC_VERSION = 'PCV1-frozen-parent-centered-C-diagnostic-v1'


def _fs(path):
    return c.fs(path)


def _read(path):
    if Path(path).suffix != '.json':
        raise RuntimeError('PCV1 report JSON reader rejects non-JSON payload')
    return json.loads(_fs(path).read_text(encoding='utf-8-sig'))


def _optional(path):
    return _read(path) if _fs(path).exists() else {}


def _canonical(value):
    """Canonicalize nested integer keys before any sorted JSON formatting."""
    if isinstance(value, dict):
        return {str(key): _canonical(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_canonical(item) for item in value]
    if isinstance(value, set):
        return [_canonical(item) for item in sorted(value, key=str)]
    if isinstance(value, Path):
        return str(value)
    if hasattr(value, 'item'):
        return _canonical(value.item())
    return value


def _dump(value):
    return json.dumps(_canonical(value), ensure_ascii=False, sort_keys=True,
                      indent=2, allow_nan=False) + '\n'


def _digest(path):
    """Hash a named aggregate/report member; never traverse a producer seal."""
    if Path(path).suffix.lower() not in {'.json', '.parquet', '.md', '.png'}:
        raise RuntimeError('PCV1 report refuses to open a numeric/model/raw payload')
    digest = hashlib.sha256()
    with _fs(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def _display(path):
    path = Path(path).resolve()
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()


def _write(path, value, roots):
    path = Path(path).resolve()
    if not any(path.is_relative_to(Path(root).resolve()) for root in roots):
        raise RuntimeError('PCV1 report write outside configured output/document roots')
    _fs(path.parent).mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex[:8] + '.tmp')
    _fs(temporary).write_text(value, encoding='utf-8')
    c.replace(temporary, path)


def _cell(value, digits=6):
    if value is None:
        return 'NA'
    if isinstance(value, float):
        return f'{value:.{digits}f}' if math.isfinite(value) else 'NA'
    if isinstance(value, (dict, list, tuple, set)):
        value = json.dumps(_canonical(value), ensure_ascii=False, sort_keys=True, allow_nan=False)
    return str(value).replace('|', '\\|').replace('\n', ' ')


def _records(value):
    if value is None:
        return []
    if hasattr(value, 'to_dict'):
        return value.to_dict('records')
    return list(value)


def _table(value, digits=6):
    rows = _records(value)
    if not rows:
        return '尚无封存记录；未运行项目不记作阴性结果。\n'
    columns = list(dict.fromkeys(str(key) for row in rows for key in row))
    rows = [{str(key): item for key, item in row.items()} for row in rows]
    lines = ['| ' + ' | '.join(columns) + ' |', '| ' + ' | '.join('---' for _ in columns) + ' |']
    lines.extend('| ' + ' | '.join(_cell(row.get(key), digits) for key in columns) + ' |' for row in rows)
    return '\n'.join(lines) + '\n'


def _scalars(value, prefix=''):
    rows = []
    for key, item in value.items() if isinstance(value, dict) else []:
        field = (prefix + '.' if prefix else '') + str(key)
        if isinstance(item, dict):
            rows.extend(_scalars(item, field))
        else:
            rows.append(dict(field=field, value=item))
    return rows


def _authority(receipt, path, *, required=True):
    files = receipt.get('files', {})
    expected = files.get(_display(path), files.get(Path(path).name, files.get(str(path))))
    if expected is None:
        if required:
            raise RuntimeError('PCV1 report member lacks sealed authority: ' + _display(path))
        return False
    if not _fs(path).exists() or _digest(path) != expected:
        raise RuntimeError('PCV1 sealed report member changed: ' + _display(path))
    return True


def _barriers(out):
    rows, values, inputs = [], {}, []
    for name in ['frozen-heads-complete', 'diagnostics-complete', 'models-complete',
                 'predictions-complete', 'scoring-input-complete', 'statistics-complete']:
        path = out / 'full' / (name + '.json')
        value = _optional(path)
        values[name] = value
        rows.append(dict(barrier=name, exists=_fs(path).exists(), passed=value.get('passed') is True,
                         receipt=_display(path)))
        if _fs(path).exists():
            inputs.append(path)
    prediction = values['predictions-complete']
    expected = prediction.get('models_complete_sha256')
    if expected is not None and (_digest(out / 'full/models-complete.json') != expected):
        raise RuntimeError('PCV1 prediction/model barrier binding changed')
    scoring = values['scoring-input-complete']
    expected = scoring.get('predictions_complete_sha256')
    if expected is not None and _digest(out / 'full/predictions-complete.json') != expected:
        raise RuntimeError('PCV1 scoring/prediction barrier binding changed')
    statistics = values['statistics-complete']
    if statistics.get('passed') is True:
        for name in ['complete.json', 'verification.json']:
            _authority(statistics, out / 'full/statistics' / name)
        expected = statistics.get('scoring_input_sha256')
        if expected is not None and _digest(out / 'full/scoring-input-complete.json') != expected:
            raise RuntimeError('PCV1 statistics/scoring barrier binding changed')
    models = values['models-complete']
    if models.get('passed') is True:
        for name in ['diagnostics-complete.json', 'frozen-heads-complete.json']:
            _authority(models, out / 'full' / name)
    return rows, values, inputs


def _statistics(source, out):
    import pandas as pd
    directory = out / 'full/statistics'
    if isinstance(source, dict):
        # The sealed disk result always wins over an in-memory convenience.
        if _optional(directory / 'complete.json').get('passed') is not True:
            return dict(source, receipt={}, verification={}), []
    elif source is not None:
        directory = Path(source).resolve()
        if not directory.is_relative_to(out.resolve()):
            raise RuntimeError('PCV1 report statistics must belong to the current output root')
    receipt = _optional(directory / 'complete.json')
    verify = _optional(directory / 'verification.json')
    expected = verify.get('statistics_complete_sha256')
    if expected is not None and _digest(directory / 'complete.json') != expected:
        raise RuntimeError('PCV1 independent statistics receipt binding changed')
    result, inputs = dict(receipt=receipt, verification=verify), []
    for key, stem in STAT_TABLES.items():
        path = directory / (stem + '.parquet')
        result[key] = []
        if _fs(path).exists():
            if receipt.get('passed') is True:
                _authority(receipt, path)
                with _fs(path).open('rb') as handle:
                    result[key] = pd.read_parquet(handle)
                inputs.append(path)
    for key, name in [('primary', 'primary-mechanism.json'), ('costs', 'C-cost.json')]:
        path = directory / name
        result[key] = {}
        if _fs(path).exists() and receipt.get('passed') is True:
            _authority(receipt, path)
            result[key] = _read(path)
            inputs.append(path)
    inputs.extend(path for path in [directory / 'complete.json', directory / 'verification.json'] if _fs(path).exists())
    return result, inputs


def _complete_evidence(stats, barriers):
    issues = [name for name, value in barriers.items() if value.get('passed') is not True]
    receipt, verify = stats.get('receipt', {}), stats.get('verification', {})
    heads = barriers.get('frozen-heads-complete', {})
    for key, expected in [('roles', 60), ('scopes', 540), ('frozen_heads_replayed', 2700), ('new_head_fits', 0)]:
        if heads.get(key) != expected:
            issues.append('frozen heads receipt ' + key)
    diagnostics = barriers.get('diagnostics-complete', {})
    for key, expected in [('roles', 60), ('scopes', 480), ('content', 240), ('business', 240)]:
        if diagnostics.get(key) != expected:
            issues.append('diagnostics receipt ' + key)
    models = barriers.get('models-complete', {})
    counts = {'trained_classifiers': models.get('trained_classifiers'),
              'reused': models.get('reused', models.get('reused_classifiers', models.get('reused_endpoints'))),
              'arms': models.get('arms'),
              'endpoints': models.get('endpoints', models.get('logical_endpoints'))}
    for key, expected in [('trained_classifiers', 540), ('reused', 180), ('arms', 12), ('endpoints', 720)]:
        if counts[key] != expected:
            issues.append('models receipt ' + key)
    predictions = barriers.get('predictions-complete', {})
    for key, expected in [('rows', 17280), ('new_rows', 12960), ('historical_rows', 4320),
                          ('endpoints', 720), ('roles', 60), ('arms', 12), ('H_labels_read', False)]:
        if predictions.get(key) != expected:
            issues.append('predictions receipt ' + key)
    for receipt_name, field in [('predictions-complete', 'models_complete_sha256'),
                                ('scoring-input-complete', 'predictions_complete_sha256'),
                                ('statistics-complete', 'scoring_input_sha256')]:
        if not barriers.get(receipt_name, {}).get(field):
            issues.append(receipt_name + ' binding ' + field)
    if receipt.get('passed') is not True:
        issues.append('statistics/complete.json')
    if verify.get('passed') is not True or not verify.get('statistics_complete_sha256'):
        issues.append('绑定评分封存的独立NumPy统计重放')
    if verify.get('primary_family') != 9 or verify.get('all_pairwise_error_flips') != 132:
        issues.append('独立重放九家族及132项两两错误翻转')
    if not receipt.get('scoring_input_sha256'):
        issues.append('统计输入评分屏障SHA')
    for key, expected in [('rows', 17280), ('roles', 60), ('arms', 12),
                          ('logical_endpoints', 720), ('different_visits', 480),
                          ('contents', 30), ('primary_comparisons', 9)]:
        if receipt.get(key) != expected:
            issues.append('statistics receipt ' + key)
    for key in STAT_TABLES:
        if not _records(stats.get(key)):
            issues.append('统计输出 ' + key)
    arms = [row.get('arm') for row in _records(stats.get('pooled'))]
    if len(arms) != 12 or set(arms) != set(ARMS):
        issues.append('完整12臂合并成绩')
    primary = stats.get('primary', {})
    comparisons = primary.get('comparisons', [])
    if primary.get('family') != 9 or len(comparisons) != 9:
        issues.append('唯一九项主要比较家族')
    else:
        for row, (candidate, reference) in zip(comparisons, PRIMARY):
            if _canonical(row.get('terms')) != {candidate: 1, reference: -1}:
                issues.append('预登记九比较顺序及系数')
                break
    if primary.get('draws', primary.get('bootstrap_draws')) != 10000:
        issues.append('10000次共同内容簇抽样')
    if primary.get('seed', primary.get('bootstrap_seed')) != 20261026:
        issues.append('统计seed20261026')
    if not isinstance(primary.get('coverage'), (int, float)) or abs(primary['coverage'] - (1 - .05 / 9)) > 1e-12:
        issues.append('99.444444%双侧家族区间')
    costs = stats.get('costs', {})
    if costs.get('reference') != 'S' or costs.get('overall_limit') != .01 or costs.get('deployment_limit') != .02:
        issues.append('相对S的C代价')
    return list(dict.fromkeys(issues))


def _diagnostics(out, global_receipt=None):
    """Stream only legal-C aggregate metrics; no per-parent truth/vector read."""
    import pandas as pd
    summaries, inputs, issues = [], [], []
    tables = {key: [] for key in ['errors', 'spectra', 'distribution', 'branches']}
    directory = out / 'diagnostics'
    members = [('errors', 'parent-errors.parquet'), ('spectra', 'finite-cf.parquet'),
               ('distribution', 'distribution-summary.parquet'), ('branches', 'branch-contributions.parquet')]
    for marker in sorted(directory.rglob('complete.json')) if _fs(directory).exists() else []:
        receipt = _read(marker)
        if receipt.get('passed') is not True or receipt.get('version') != DIAGNOSTIC_VERSION:
            continue
        if global_receipt and global_receipt.get('passed') is True:
            _authority(global_receipt, marker)
        summary_path, prediction_path = marker.parent / 'summary.json', marker.parent / 'predictions-complete.json'
        if not summary_path.exists() or not prediction_path.exists():
            issues.append('诊断缺少summary/prediction seal ' + _display(marker.parent))
            continue
        _authority(receipt, summary_path)
        if global_receipt and global_receipt.get('passed') is True:
            _authority(global_receipt, summary_path)
        _authority(receipt, prediction_path)
        value, prediction = _read(summary_path), _read(prediction_path)
        kind, role, scope = value.get('scope_kind'), value.get('role_id'), value.get('scope_id')
        legal = (value.get('passed') is True and value.get('version') == DIAGNOSTIC_VERSION
                 and kind in {'content', 'business'} and role and scope
                 and receipt.get('role_id') == role and receipt.get('scope_id') == scope
                 and prediction.get('passed') is True and prediction.get('role_id') == role
                 and prediction.get('scope_id') == scope and prediction.get('held_target_post_consumed') is False
                 and value.get('heads') == 5 and value.get('zero_reference') is True
                 and value.get('S_parent_correspondence') is False and value.get('T_permutation_registered') is False
                 and value.get('full_C_delta_used') is False and value.get('probe_added') is False
                 and value.get('business_true_margin') == 'NA'
                 and value.get('delta_MSE_direction') == 'corrected-minus-baseline; negative-is-better'
                 and all(value.get(key) == 0 for key in ['H_pre_reads', 'H_post_reads', 'target_U_training_numeric_reads']))
        if not legal:
            issues.append('诊断权限/父对应合同 ' + str(scope))
            continue
        expected_groups = 4 if kind == 'content' else 1
        if (value.get('parent_error_rows') != 6 * expected_groups
                or value.get('finite_cf_rows') != 12 * expected_groups
                or value.get('distribution_rows') != 12 * expected_groups
                or value.get('parent_vector_rows') != 96 or value.get('true_post_parents') != 16):
            issues.append('诊断summary父/表覆盖 ' + str(scope))
            continue
        local = {}
        for key, name in members:
            path = marker.parent / name
            if not path.exists():
                issues.append('诊断缺少聚合 ' + _display(path))
                break
            _authority(receipt, path)
            with _fs(path).open('rb') as handle:
                frame = pd.read_parquet(handle)
            if any(name in frame and not frame[name].eq(expected).all()
                   for name, expected in [('role_id', role), ('scope_id', scope), ('scope_kind', kind)]):
                issues.append('诊断聚合scope身份 ' + str(scope))
                break
            if 'scope_kind' not in frame:
                frame['scope_kind'] = kind
            if key == 'errors':
                if (len(frame) != 6 * expected_groups or set(frame.get('arm', [])) != set(DIAGNOSTIC_ARMS)
                        or set(frame.get('path', [])) != {'T'} or not frame.parent_correspondence.eq(True).all()):
                    issues.append('同父误差必须为T及五头加ZERO ' + str(scope))
                    break
            elif key in {'spectra', 'distribution'}:
                if (len(frame) != 12 * expected_groups or set(frame.get('path', [])) != {'S', 'T'}
                        or set(frame.get('arm', [])) != set(DIAGNOSTIC_ARMS)
                        or not frame.loc[frame.path == 'S', 'parent_correspondence'].eq(False).all()
                        or not frame.loc[frame.path == 'T', 'parent_correspondence'].eq(True).all()):
                    issues.append('S/T分布表覆盖 ' + str(scope))
                    break
            elif key == 'branches':
                if (len(frame) != 10 * expected_groups or set(frame.get('path', [])) != {'S', 'T'}
                        or set(frame.get('arm', [])) != set(c.HEAD_NAMES)):
                    issues.append('五头自身分支覆盖 ' + str(scope))
                    break
            keys = [name for name in ['scope_kind', 'arm', 'path', 'relation'] if name in frame]
            numeric = [name for name in frame.select_dtypes(include='number') if name not in keys]
            local[key] = frame.groupby(keys, dropna=False, sort=False)[numeric].mean().reset_index().to_dict('records') if keys and numeric else []
            inputs.append(path)
        if len(local) != len(members):
            continue
        summaries.append(value)
        inputs.extend([marker, summary_path, prediction_path])
        for key, rows in local.items():
            tables[key].extend(rows)
    identifiers = {(value['role_id'], value['scope_id']) for value in summaries}
    kinds = {kind: len({(value['role_id'], value['scope_id']) for value in summaries if value['scope_kind'] == kind})
             for kind in ['content', 'business']}
    role_scopes = {}
    for value in summaries:
        role_scopes.setdefault(value['role_id'], set()).add((value['scope_kind'], value['scope_id']))
    exact_roles = (len(role_scopes) == 60 and all(
        len([item for item in scopes if item[0] == 'content']) == 4
        and len([item for item in scopes if item[0] == 'business']) == 4 for scopes in role_scopes.values()))
    complete = (len(identifiers) == len(summaries) == 480 and kinds == {'content': 240, 'business': 240}
                and exact_roles and not issues)
    for key, rows in tables.items():
        frame = pd.DataFrame(rows)
        keys = [name for name in ['scope_kind', 'arm', 'path', 'relation'] if name in frame]
        tables[key] = (frame.groupby(keys, dropna=False, sort=False).mean(numeric_only=True).reset_index().to_dict('records')
                       if keys and len(frame) else [])
    return dict(summaries=summaries, completed_scopes=len(identifiers), kinds=kinds, roles=len(role_scopes),
                complete=complete, issues=issues, inputs=inputs, **tables)


def _metrics(value):
    percentages = {'F1_U', 'F1_C', 'F1_all', 'F1', 'accuracy', 'accuracy_U', 'accuracy_C', 'worst_deployment_F1_U'}
    rows = []
    for source in _records(value):
        row = {}
        for key, item in source.items():
            row[key + '_pct' if key in percentages else key] = 100 * float(item) if key in percentages and item is not None else item
        rows.append(row)
    return rows


def _contrasts(primary):
    rows = []
    for item in primary.get('comparisons', []):
        lo, hi = float(item['CI_low']), float(item['CI_high'])
        rows.append(dict(comparison=item['name'], delta_F1_U_pp=100 * float(item['delta_F1_U']),
                         CI_low_pp=100 * lo, CI_high_pp=100 * hi,
                         interpretation='支持该项正向差异' if lo > 0 else '显示该项负向差异' if hi < 0 else '方向未建立；不等于等效'))
    return rows


def _costs(costs):
    rows = []
    for item in costs.get('arms', []):
        row = dict(arm=item['arm'], overall_C_cost_pp=100 * float(item['overall_C_F1_cost']), practice_screen_passed=item.get('passed'))
        row.update({str(key) + '_C_cost_pp': 100 * float(value) for key, value in item.get('deployment_C_cost', {}).items()})
        rows.append(row)
    return rows


def _flip_totals(value):
    """Display counts aggregated over visits, never a scored-visit listing."""
    import pandas as pd
    frame = pd.DataFrame(_records(value))
    keys = [key for key in ['candidate', 'reference', 'is_U'] if key in frame]
    values = [key for key in ['repaired', 'added_error', 'changed'] if key in frame]
    return frame.groupby(keys, dropna=False, sort=False)[values].sum().reset_index() if len(frame) and keys and values else []


def _stops(out):
    rows = []
    for directory in [out / 'stops', out / 'full/stops']:
        for path in sorted(directory.glob('*.json')) if directory.exists() else []:
            value = _read(path)
            rows.append(dict(path=_display(path), stage=value.get('stage'), type=value.get('type'),
                             reason=value.get('error', value.get('reason')), activity_seconds=value.get('activity_seconds')))
    return rows


def _design():
    body = '## 实验设计与实施步骤\n\n'
    body += ('SS、VLESS、Trojan、VMess四TCP部署，六业务、30全局内容、每内容每部署四重复，共480次不同访问。'
             '五内容外折×四目标部署×三C/U遮蔽＝60角色；同内容全部部署、重复、两侧与连接整体同折。'
             '每角色三源24内容/288访问；目标C四业务16内容/64访问；目标U两业务8内容/32训练访问的两侧数值禁用。'
             'H为六内容24访问；全部720端点封存后才读H-post推理，全部17,280预测封存后才读标签评分。'
             '每臂1,440条角色化预测仍只对应480次访问，角色、重复和八视图不增加独立内容数。\n\n')
    body += _table([
        dict(item='固定矩阵', value=ARMS), dict(item='本轮LR', value='PP及八新材料×60＝540，含认证复用36个先导LR'),
        dict(item='历史参照', value='RR/S/L-P各60，共180逻辑端点；继承各自原风险'),
        dict(item='冻结头', value='正式300＋诊断2400＝2700逻辑复用；新核/中心Ridge/回归头/M8生成均为0'),
        dict(item='材料', value='从认证旧PP datasets[P].x直接复制，保留旧共同平移；标准坐标加alpha=1的父中心化修正'),
        dict(item='父修正', value='d_i=g(q_i)−sum_j omega_j g(q_j)，按源U业务中心化；由原八行质量求父质量'),
        dict(item='质量与不变量', value='832行＝C64＋源U96父×8；每类1/6，总1；C/质量/标签/顺序/类别均值/父内视图差保持'),
        dict(item='冻结上下文', value='原始pre q3进入冻结训练C尺度/LOCAL门控/Fourier基；标签/父token/部署不作g输入'),
        dict(item='固定环控制', value='角色×U业务×源部署16父内单环，seed20261026；三种PERM共用映射，整条167维修正移动'),
        dict(item='充分LR', value='sum(mass CE)+0.0005(1+t_r)||W||²；bias不惩罚，不额外除832；完整W/b重训'),
        dict(item='数值门', value='CUDA float64，原NR2；原梯度∞≤1e-5，目标/梯度重放差<1e-10；材料relative≤1e-10'),
        dict(item='不新增分支', value='CONST/alpha0为精确PP代数核验；无LIN-PGT或PGT-PERM，无新probe，无T侧置换'),
    ]) + '\n'
    body += ('P0冻结计划、权限、有限库存与来源；P1固定f0/G0四部署完成36LR和8诊断；'
             '完整轮P2补齐540LR、180历史端点与480合法C外scope；P3依次通过模型、预测、标签评分屏障；'
             'P4进行独立NumPy重放、报告与关闭。未封存工作不可复用，不按H、诊断RMSE或CF中途删臂。\n\n'
             '材料保持类别中心而允许父间协方差/距离变化，不裁负、不重归一、不回投物理可行域。'
             'LOCAL/Fourier自带线性块且收缩分配不同，内部非线性块不能解释为该模型减独立LIN。'
             'PGT只替换冻结头回归目标，基础P核/尺度/设计/lambda/质量共同，不能称为全管线无配对。\n\n')
    return body


def _runtime(out, summary):
    ledger = _optional(out / 'cost-ledger.json')
    activity = ledger.get('activity_seconds', summary.get('activity_seconds'))
    body = '## 累计预算、计时、CUDA及来源\n\n'
    body += ('本轮累计硬上限11,700秒（3.25小时），保守预计门9,360秒（2.6小时）。'
             '继承已发生先导237.12240570003632秒，后续导入、修复、认证、模型、诊断、报告、监测及退出持续累计。'
             '其中30秒为**已计保守项，历史细节未独立证实**；该保守项和总账可核验，不能写成精确实测墙钟。'
             '见[先导计费来源说明](pilot-provenance-note.md)。\n\n')
    body += (f'报告快照累计活动 **{float(activity):.6f}秒**；最终累计以关闭后的cost-ledger.json为准。\n\n'
             if activity is not None else '当前无实际累计台账，不能以预算或预计填成实际成本。\n\n')
    body += _table(_scalars({key: value for key, value in ledger.items() if key != 'stages'}), 4) + '\n'
    body += _table(ledger.get('stages', []), 4) + '\n'
    body += _table(_scalars(summary.get('forecast', summary.get('budget', {}))), 4) + '\n'
    body += _table(_scalars(summary.get('runtime', {})), 4) + '\n'
    gpu = _optional(out / 'full/engineering/GPU-latest.json') or _optional(out / 'engineering/GPU-latest.json')
    body += '### CUDA观测\n\n' + _table(_scalars(gpu), 4) + '\n'
    body += ('连续活动为并发墙钟，嵌套component_sum只定位成本，不能重复加入总额。'
             '小型LR、哈希、I/O及评分可有低GPU利用率；不因此改变精度、优化门、生成器或审计范围。'
             '只有记录及独立验收支持的并发路径才能称为启用，不预设32并发或CUDA Graph。\n\n'
             '### 旧停止、交接缺口与本轮停止\n\n'
             'CMB1科学模型、预测、评分及统计完成链可作为认证来源；旧P7整数键格式化停止、行政completion缺失、'
             'source-handoff gap和既有失败成本继续保留。本轮不伪造旧completion，不把交接缺口回写为从无缺口，'
             '不为旧行政收尾重跑科学实验。报表递归规范化整数键，新的来源以封存SHA及独立重放为准。\n\n')
    body += _table(_stops(out), 4) + '\n'
    return body, activity


def _diagnostic_text(diag):
    body = '# PCV1 合法C逐父中心化误差与分布诊断\n\n'
    body += f"封存scope：{diag['completed_scopes']}/480；内容外{diag['kinds']['content']}/240，业务外{diag['kinds']['business']}/240；完整：{diag['complete']}。\n\n"
    body += ('只有P/T路径有真实同父post。以local_visit连接同父，先形成167维误差e_i=b_i−m_i^0，再在各held_group内'
             '用同一单独归一化权重中心化e和g。RMSE先对每父残差平方再平均，禁止先对父取均值。'
             'ΔMSE＝修正后−未修正，**负值表示改善**。以下分别保留standard/raw及all/H96/T11/Q60；'
             '每scope先均匀汇总held_group，再均匀汇总同类scope，数值是描述性均值。\n\n')
    body += '## T同父误差\n\n' + _table(diag['errors']) + '\n'
    body += ('内容外每业务四重复，主要反映内容内变化；业务外四内容十六访问，反映内容与重复共同变化。'
             'T使用held-pre自身中心化，属于离线形状诊断，不能冒称与正式源U48父中心化相同。'
             'ZERO为零修正，五个P/PGT头不新增T-PERM设计。\n\n')
    body += '## S/T组均值与分布\n\n' + _table(diag['distribution']) + '\n'
    body += ('S源父与目标post没有同父真值；S仅比较组均值/分布，禁止广播目标均值或按repeat伪造父恢复误差。'
             '本轮没有新增分类probe；业务外真类margin为NA，不借full-C或H补齐。\n\n')
    body += '## 有限特征函数\n\n' + _table(diag['spectra']) + '\n'
    body += ('频率为冻结scope训练C-only的8方向×3倍率，seed20261026。父修正允许centered CF变化，'
             '不能沿用旧业务常量平移的centered CF不变断言。24有限频点不识别完整分布、协议状态、真实LTI传递函数或可逆性。\n\n')
    body += '## 自身模型内部中心化分支\n\n' + _table(diag['branches']) + '\n'
    body += ('线性平方范数、非线性平方范数及两倍交叉项共同构成该模型修正范数。'
             '非零d/CF变化只证明材料改变，不能证明更接近真实分布；诊断优劣不是业务继续运行或放行门。\n')
    return body


def _figures(stats, doc):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    directory = doc / 'figures'
    _fs(directory).mkdir(parents=True, exist_ok=True)
    pooled = {row['arm']: row for row in _records(stats['pooled'])}
    figure, axes = plt.subplots(2, 1, figsize=(12, 7), layout='constrained')
    positions = list(range(len(ARMS)))
    for axis, key, color in zip(axes, ['F1_U', 'F1_C'], ['#277DA1', '#90BE6D']):
        axis.bar(positions, [100 * pooled[arm][key] for arm in ARMS], color=color)
        axis.set_xticks(positions, ARMS, rotation=32, ha='right')
        axis.set_ylabel(key + ' (%)')
        axis.grid(axis='y', alpha=.2)
    overview = directory / 'PCV1-all-twelve-arms.png'
    figure.savefig(_fs(overview), dpi=170)
    plt.close(figure)
    rows = stats['primary']['comparisons']
    figure, axis = plt.subplots(figsize=(11, 6), layout='constrained')
    for index, row in enumerate(rows):
        low, high, value = [100 * float(row[key]) for key in ['CI_low', 'CI_high', 'delta_F1_U']]
        axis.plot([low, high], [index, index], color='#277DA1', lw=2)
        axis.scatter([value], [index], color='#F3722C', zorder=3)
    axis.set_yticks(range(len(rows)), [row['name'] for row in rows])
    axis.invert_yaxis()
    axis.axvline(0, color='#555555', lw=1)
    axis.set_xlabel('Delta F1_U (percentage points); 99.444444% two-sided interval')
    axis.grid(axis='x', alpha=.2)
    contrasts = directory / 'PCV1-registered-nine-contrasts.png'
    figure.savefig(_fs(contrasts), dpi=170)
    plt.close(figure)
    return [overview, contrasts]


def generate(summary=None, statistics=None, *, out=None, doc=None, status=None):
    """Generate complete artifacts only after all fixed evidence is sealed.

    Missing completion evidence yields a partial status report. Hash changes
    raise rather than silently replacing sealed evidence. ``status`` cannot
    force completion; no training, CUDA work or scientific recomputation runs.
    """
    out, doc = Path(out or c.OUT).resolve(), Path(doc or c.DOC).resolve()
    if isinstance(summary, (str, Path)):
        summary = _read(summary)
    summary = dict(summary if summary is not None else
                   (_optional(out / 'full/execution-summary.json') or _optional(out / 'full/progress.json')))
    barriers, seals, inputs = _barriers(out)
    stats, stat_inputs = _statistics(statistics, out)
    expected = stats.get('receipt', {}).get('scoring_input_sha256')
    if expected is not None and _digest(out / 'full/scoring-input-complete.json') != expected:
        raise RuntimeError('PCV1 aggregate statistics scoring input binding changed')
    issues = _complete_evidence(stats, seals)
    classification_complete = not issues
    diag = _diagnostics(out, seals.get('diagnostics-complete'))
    if not diag['complete']:
        issues.append('240内容外＋240业务外合法C逐父诊断及其预测屏障')
    issues.extend(diag['issues'])
    issues = list(dict.fromkeys(issues))
    complete = not issues
    runtime, activity = _runtime(out, summary)
    body = '# PCV1 父条件变化：' + ('完整实验报告' if complete else '完整轮状态报告') + '\n\n日期：2026-10-26。\n\n'
    if complete:
        body += ('已完成固定12臂、60角色、540本轮充分拟合LR（含36个先导复用）、180历史参照端点、'
                 '720逻辑端点、17,280角色化预测、480合法C诊断和独立统计重放。'
                 '所有固定臂共同报告，不按H选模型或筛掉负结果。\n\n')
        body += _table(_contrasts(stats['primary']), 5) + '\n'
    else:
        body += ('**完整实验尚未通过全部封存及独立验收门；当前为partial。**'
                 '未运行角色/scope为not_run，不记作阴性、精确基线回退或完成的业务检验。\n\n')
        body += '待补证据：' + '；'.join(issues) + '。\n\n'
    if status:
        body += '运行状态：' + str(status) + '。\n\n'
    body += _table(barriers) + '\n' + _table(_scalars(summary.get('counts', {})), 0) + '\n'
    for name in ['frozen-heads-complete', 'diagnostics-complete', 'models-complete', 'predictions-complete',
                 'scoring-input-complete']:
        body += _table(_scalars({key: value for key, value in seals[name].items() if key != 'files'}), 4) + '\n'
    body += _design() + runtime
    docs, figures = [], []
    if complete:
        body += '## 十二臂总体H业务结果\n\nF1与准确率为百分比，CE/Brier保留原值，越低越好。\n\n'
        body += _table(_metrics(stats['pooled'])) + '\n![全部十二臂](figures/PCV1-all-twelve-arms.png)\n\n'
        body += '## 唯一九项主要比较及独立重放\n\n' + _table(_contrasts(stats['primary'])) + '\n'
        body += ('九项构成一个名义95% Bonferroni家族，各项99.444444%双侧区间，分位点0.05/(2×9)及其上补。'
                 '10,000次、seed20261026，六业务内各五独立内容有放回抽五次；30内容乘数在所有臂、部署、遮蔽及重复间共享。'
                 '先合五折完整六类混淆矩阵，再算F1_U并对部署×遮蔽等权；C→U假阳性保留。'
                 '独立NumPy重放抽样、点值及九区间。区间条件于固定模型，不含重训练、单环置换随机性或长期方法搜索。'
                 '其他PP/RR/L-P/LIN-PERM比较及全部两两错误翻转为解释性，不能升级为新的确认性家族；跨零不证明等效。\n\n'
                 '![九项区间](figures/PCV1-registered-nine-contrasts.png)\n\n')
        body += '## 全部署、逐业务与C代价\n\n' + _table(_metrics(stats['deployment'])) + '\n'
        body += '逐业务U成绩只用该业务作为U的遮蔽组，分项为描述性结果。\n\n' + _table(_metrics(stats['business_U'])) + '\n'
        body += _table(_costs(stats['costs'])) + '\n'
        body += ('C代价相对S，正数表示损失；总体≤1个百分点且各部署≤2个百分点为预定实践筛查，'
                 '不构成统计非劣效证明，也不用作内部逐折删臂门。CE/Brier、最大CE及错误置信度与F1共同阅读。\n\n')
        body += '## C/U错误流向及修复代价\n\n' + _table(stats['crossings'], 0) + '\n'
        body += _table(_flip_totals(stats['flips']), 0) + '\n'
        body += '## 合法C逐父误差、有限CF与分支\n\n'
        body += ('480/480外scope完整，详见[逐父误差及分布诊断](parent-centered-diagnostics.md)。'
                 'ΔMSE负值表示改善；S无同父误差，业务外真类margin为NA。诊断改善不替代H业务收益。\n\n')
        body += '## 独立验收证据\n\n' + _table(_scalars(stats['verification'])) + '\n'
        figures = _figures(stats, doc)
        appendices = [
            ('deployment-business-results.md', '# PCV1 部署、遮蔽与业务结果\n\n' + _table(_metrics(stats['summary']))
             + '\n## 逐类\n\n' + _table(_metrics(stats['classes'])) + '\n## 部署与业务\n\n' + _table(_metrics(stats['deployment_business']))
             + '\n## 全业务（保留C/U角色）\n\n' + _table(_metrics(stats['business']))
             + '\n## 逐内容\n\n内容内correct比例不增加独立样本。\n\n' + _table(stats['content'])
             + '\n## 逐内容错误\n\n' + _table(stats['content_errors'])
             + '\n## 全部两两错误翻转（部署×遮蔽×C/U合计）\n\n' + _table(stats['flip_summary'], 0)),
            ('confusion-matrices.md', '# PCV1 完整六类混淆与错误流向\n\n行真值、列预测，保留C→U；角色化计数不增加独立访问。\n\n'
             + _table(stats['confusion'], 0) + '\n## C/U流向\n\n' + _table(stats['crossings'], 0)
             + '\n## 修复及新增错误\n\n' + _table(stats['flip_summary'], 0)),
            ('parent-centered-diagnostics.md', _diagnostic_text(diag)),
        ]
        for name, value in appendices:
            path = doc / name
            _write(path, value, [out, doc])
            docs.append(path)
    else:
        body += ('## 业务结果与统计\n\n全部封存、独立统计重放及480诊断齐备前，不发布部分H-F1、'
                 'CE/Brier或比较区间来决定其余角色是否继续。\n\n')
        body += f"当前合法诊断scope：{diag['completed_scopes']}/480，角色：{diag['roles']}/60。\n\n"
    body += '## 结论范围与停止边界\n\n'
    body += ('PC-LIN优于PP而LOCAL/Fourier未优于LIN时，只支持简单父条件化，非线性增量未建立。'
             '候选优于对应PERM支持业务×源部署内条件分配的用途，但单固定环不构成置换检验，也不排除部署层机制。'
             '优于PGT仅支持新增回归目标中逐访问身份的用途；不能解释为全管线配对的独立贡献。'
             '修正/CF非零而H无增量表示结构进入材料但当前读出未获益。仅从旧CMB1回升、未优于PP，不能称相对PP的增量；'
             '优于PP但未优于S/L-P时，原强业务目标仍未闭合。F1、概率质量及C代价的取舍全部保留。\n\n'
             '本轮只评价固定q3、冻结门控/频率/头、alpha=1及当前LR程序；不声称合法协议会话、完整分布恢复、'
             '真实LTI传递或信息论可逆性。pre是代理入口，30内容已有多轮历史研究，bootstrap不消除长期选择，'
             '不证明外部日期、未见配置或在线无索引泛化。来源、权限、数值或预算失败保留停止及实际成本；'
             '未完成不作科学负结果，不放宽门或借H改alpha、seed、频率、专家数、lambda与生成器。\n')
    names = ['complete-report.md', 'design-steps-results-analysis.md'] if complete else ['full-status-report.md']
    for name in names:
        path = doc / name
        _write(path, body, [out, doc])
        docs.append(path)
    receipt_path = out / 'full/reports' / ('complete.json' if complete else 'status.json')
    inputs = list(dict.fromkeys([*inputs, *stat_inputs, *diag['inputs']]))
    receipt = dict(passed=True, classification_complete=classification_complete, full_experiment_complete=complete,
                   status='complete' if complete else 'partial', report=_display(doc / names[0]),
                   new_training=False, CUDA_training=False, tensor_loads=0, raw_H_feature_reads=0,
                   diagnostic_scopes=diag['completed_scopes'], issues=issues, activity_seconds_at_report=activity,
                   files={_display(path): _digest(path) for path in [*docs, *figures]},
                   aggregate_inputs={_display(path): _digest(path) for path in inputs})
    _write(receipt_path, _dump(receipt), [out, doc])
    return dict(passed=True, classification_complete=classification_complete, full_experiment_complete=complete,
                status=receipt['status'], report=_display(doc / names[0]), receipt=_display(receipt_path),
                files=[_display(path) for path in [*docs, *figures]], issues=issues)


def synthetic_test():
    """Pure, small report checks for the root's single authorized test stage."""
    mixed = {0: {'inner': {1: 'a', '2': 'b'}}, 'x': [None, {3: True}]}
    assert json.loads(_dump(mixed)) == {'0': {'inner': {'1': 'a', '2': 'b'}}, 'x': [None, {'3': True}]}
    assert 'inner' in _table([{'nested': mixed}])
    assert _scalars({0: {1: 'ok'}}) == [{'field': '0.1', 'value': 'ok'}]
    rows = _contrasts({'comparisons': [dict(name='x', delta_F1_U=.01, CI_low=-.02, CI_high=.03)]})
    assert rows[0]['delta_F1_U_pp'] == 1 and '不等于等效' in rows[0]['interpretation']
    assert _complete_evidence({}, {})
    stats = {key: [dict(arm=arm)] for key in STAT_TABLES for arm in ['PP']}
    stats['pooled'] = [dict(arm=arm) for arm in ARMS]
    stats['receipt'] = dict(passed=True, rows=17280, roles=60, arms=12, logical_endpoints=720,
                            different_visits=480, contents=30, primary_comparisons=9,
                            scoring_input_sha256='synthetic')
    stats['verification'] = dict(passed=True, statistics_complete_sha256='synthetic',
                                 primary_family=9, all_pairwise_error_flips=132)
    stats['primary'] = dict(family=9, coverage=1 - .05 / 9, draws=10000, seed=20261026,
                            comparisons=[dict(terms={left: 1, right: -1}) for left, right in PRIMARY])
    stats['costs'] = dict(reference='S', overall_limit=.01, deployment_limit=.02)
    seals = {key: dict(passed=True) for key in ['frozen-heads-complete', 'diagnostics-complete',
                                              'models-complete', 'predictions-complete',
                                              'scoring-input-complete', 'statistics-complete']}
    seals['frozen-heads-complete'].update(roles=60, scopes=540, frozen_heads_replayed=2700, new_head_fits=0)
    seals['diagnostics-complete'].update(roles=60, scopes=480, content=240, business=240)
    seals['models-complete'].update(trained_classifiers=540, reused=180, arms=12, endpoints=720)
    seals['predictions-complete'].update(rows=17280, new_rows=12960, historical_rows=4320,
                                        endpoints=720, roles=60, arms=12, H_labels_read=False,
                                        models_complete_sha256='synthetic')
    seals['scoring-input-complete']['predictions_complete_sha256'] = 'synthetic'
    seals['statistics-complete']['scoring_input_sha256'] = 'synthetic'
    assert _complete_evidence(stats, seals) == []
    stats['primary']['family'] = 7
    assert '唯一九项主要比较家族' in _complete_evidence(stats, seals)
    # The Windows sandbox's system TEMP may create directories that a child
    # cannot subsequently resolve/remove.  Keep this tiny synthetic fixture
    # under the authorized workspace, retaining it as audit evidence.
    root = OUT / 'full/engineering' / ('report-synthetic-' + uuid.uuid4().hex)
    _fs(root).mkdir(parents=True, exist_ok=False)
    result = generate({'counts': mixed}, out=root / 'out', doc=root / 'doc')
    assert result['status'] == 'partial' and result['full_experiment_complete'] is False
    assert (root / 'doc/full-status-report.md').exists()
    assert not (root / 'doc/complete-report.md').exists()
    receipt = _read(root / 'out/full/reports/status.json')
    assert receipt['tensor_loads'] == receipt['raw_H_feature_reads'] == 0
    member = root / 'aggregate.json'
    member.write_text('{}', encoding='utf-8')
    sealed = dict(files={member.name: _digest(member)})
    assert _authority(sealed, member)
    member.write_text('{"changed":true}', encoding='utf-8')
    rejected = False
    try:
        _authority(sealed, member)
    except RuntimeError:
        rejected = True
    assert rejected
    return dict(passed=True, tests=10, actual_H_reads=0, tensor_loads=0, training=False)


def run():
    return generate()


if __name__ == '__main__':
    print(_dump(generate()), end='')
