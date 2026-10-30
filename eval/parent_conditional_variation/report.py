"""JSON-only PCV1 P0/P1 report; never opens a model or numeric payload.

Producer receipts are checked only for the JSON member being displayed.  Calling
common.sealed on a model/diagnostic scope here would unnecessarily open tensors
and Parquet files, so this module deliberately does not do that.
"""
import math
import statistics
from pathlib import Path

import common as c


def _cell(value, digits=5):
    if isinstance(value, float):
        text = f'{value:.{digits}f}' if math.isfinite(value) else 'NA'
    elif isinstance(value, (dict, list, tuple, set)):
        text = c.json.dumps(c.canonical(value), ensure_ascii=False, sort_keys=True,
                            allow_nan=False)
    else:
        try:
            text = str(value if isinstance(value, (str, int, bool)) or value is None
                       else c.scalar(value))
        except TypeError:
            text = str(value)
    return text.replace('|', '\\|').replace('\n', ' ')


def _table(rows, columns=None, digits=5):
    rows = list(rows)
    if not rows:
        return '尚无记录；未运行项目不记作阴性结果。\n'
    columns = columns or list(dict.fromkeys(k for row in rows for k in row))
    lines = ['| ' + ' | '.join(str(k) for k in columns) + ' |',
             '| ' + ' | '.join('---' for _ in columns) + ' |']
    lines.extend('| ' + ' | '.join(_cell(row.get(k), digits) for k in columns) + ' |'
                 for row in rows)
    return '\n'.join(lines) + '\n'


def _scalars(value, prefix=''):
    rows = []
    if isinstance(value, dict):
        for key, item in value.items():
            field = (prefix + '.' if prefix else '') + str(key)
            if isinstance(item, dict):
                rows.extend(_scalars(item, field))
            else:
                rows.append(dict(field=field, value=item))
    return rows


def _json(path):
    path = Path(path).resolve()
    c.require(path.is_relative_to(c.OUT.resolve()) and path.suffix == '.json',
              'PCV1 report accepts only JSON in the new output root')
    return c.read(path)


def _json_member(path, marker):
    """Authenticate one JSON member without reading other producer payloads."""
    receipt = _json(marker)
    c.require(receipt.get('passed') is True, 'PCV1 report producer not accepted')
    digest = receipt.get('files', {}).get(c.rel(path))
    c.require(isinstance(digest, str), 'PCV1 report JSON missing from producer seal')
    c.checked(path, digest, 'JSON report input')
    return _json(path)


def _acceptance(argument):
    path = c.OUT / 'engineering/acceptance.json'
    markers = [path.with_name('complete.json'), path.with_name('acceptance-complete.json')]
    marker = next((p for p in markers if p.exists()), None)
    c.require(marker is not None, 'PCV1 report requires sealed engineering acceptance')
    value = _json_member(path, marker)
    if isinstance(argument, (str, Path)):
        c.require(Path(argument).resolve() == path.resolve(),
                  'PCV1 report acceptance must be the new-run engineering receipt')
    elif argument is not None:
        c.require(c.canonical(argument) == value, 'PCV1 acceptance argument differs from sealed JSON')
    return value


def _model_rows():
    rows = []
    directory = c.OUT / 'models'
    for path in sorted(directory.rglob('*.json')) if directory.exists() else []:
        if path.stem not in c.MATERIAL_ARMS:
            continue
        marker = path.parent / 'complete.json'
        if not marker.exists():
            continue
        value = _json_member(path, marker)
        log = value.get('optimizer', value.get('log', value))
        rows.append(dict(role_id=value.get('role_id', path.parent.name),
                         arm=value.get('arm', path.stem),
                         accepted=log.get('accepted', log.get('passed', False)),
                         objective=log.get('objective'),
                         max_gradient=log.get('max_gradient'),
                         objective_replay_error=log.get('objective_replay_error'),
                         gradient_replay_error=log.get('gradient_replay_error'),
                         seconds=value.get('seconds', log.get('seconds')),
                         json_sha256=c.sha(path)))
    return rows


def _diagnostic_rows():
    rows = []
    directory = c.OUT / 'diagnostics'
    fields = ['role_id', 'scope_id', 'scope_kind', 'target', 'heads',
              'parent_error_rows', 'finite_cf_rows', 'distribution_rows',
              'true_class_margin_available', 'business_true_margin', 'seconds']
    for path in sorted(directory.rglob('summary.json')) if directory.exists() else []:
        marker = path.with_name('complete.json')
        if not marker.exists():
            continue
        value = _json_member(path, marker)
        rows.append(dict(passed=value.get('passed') is True,
                         **{key: value.get(key) for key in fields},
                         json_sha256=c.sha(path)))
    return rows


def _timings():
    rows = []
    directory = c.OUT / 'timings'
    for path in sorted(directory.glob('*.json')) if directory.exists() else []:
        value = _json(path)
        if isinstance(value.get('seconds'), (int, float)):
            rows.append(value)
    grouped = {}
    for row in rows:
        grouped.setdefault(str(row.get('kind', 'operation')), []).append(float(row['seconds']))
    summary = [dict(kind=key, count=len(values), component_sum_seconds=sum(values),
                    mean_seconds=statistics.mean(values), median_seconds=statistics.median(values),
                    maximum_seconds=max(values)) for key, values in sorted(grouped.items())]
    return rows, summary


def _completion_state(acceptance, models, diagnostics):
    unique_models = {(r['role_id'], r['arm']) for r in models if r.get('accepted') is True}
    unique_scopes = {(r['role_id'], r['scope_id']) for r in diagnostics if r.get('passed') is True}
    zeros = ['H_reads', 'H_pre_reads', 'H_post_reads', 'target_U_training_numeric_reads',
             'new_complete_kernels', 'new_kernel_fits', 'new_center_Ridge',
             'new_logical_center_Ridge', 'new_head_fits', 'new_M8_generation']
    clean = all(acceptance.get(key, 0) == 0 for key in zeros)
    complete = (acceptance.get('passed') is True and len(unique_models) == 36
                and len(unique_scopes) == 8 and clean
                and acceptance.get('full_experiment_started') is False)
    return dict(status='engineering_complete' if complete else 'partial',
                engineering_passed=complete, accepted_LR=len(unique_models),
                accepted_diagnostic_scopes=len(unique_scopes), expected_LR=36,
                expected_diagnostic_scopes=8, full_experiment_started=False,
                full_authorization_required=True)


def _document(acceptance, state, ledger, models, diagnostics, timing, gpu, stops):
    activity = float(ledger.get('activity_seconds', 0.))
    forecast = acceptance.get('forecast', acceptance.get('forecast_components', {}))
    body = '# PCV1 P0/P1 工程、计时与预算先导报告\n\n日期：2026-10-26。\n\n'
    body += ('本轮授权为独立累计1小时的P0/P1：固定f0/G0四目标部署，'
             '九种材料×四角色＝36个完整LR与8个合法C诊断scope。'
             '**没有新的H-F1；完整轮预算仍待用户确认。**\n\n')
    body += '## 当前完成状态\n\n' + _table(_scalars(state)) + '\n'
    body += ('完整工程验收需要36个封存合格LR、8个封存诊断和权限/来源/数值门全部通过。'
             'partial或未运行表示实施范围未完成，不表示方法无收益；诊断误差或CF的优劣不作为工程放行门。\n\n')
    body += '## 固定设计与不变量\n\n'
    body += ('从认证旧PP的datasets[P].x直接复制，保留其旧共同平移；'
             '在标准化坐标加alpha=1的冻结头父修正，并在源U业务内按原父质量中心化。'
             '保持832行、64个C行、768个源U视图、每类质量1/6、总质量1、原mu/scale/t及成员顺序。'
             '类别均值、父内八视图差、C行和质量须通过原阈值；CONST及alpha=0精确重放PP。\n\n'
             '固定seed20261026的业务×源部署内单环映射由LIN/LOCAL4/FOURIER8共用；'
             '本轮不拟合新kernel、中心Ridge或g，不生成新M8，不添加LIN-PGT。'
             'LR继承原风险和NR2，CUDA float64，原梯度∞≤1e-5、目标/梯度重放误差<1e-10。\n\n')
    body += _table([dict(item='充分重拟合臂', value=c.MATERIAL_ARMS),
                    dict(item='认证旧端点', value=c.OLD_ARMS),
                    dict(item='正式注册', value='12臂；九项主要比较；本先导不评价H'),
                    dict(item='完整轮规模', value='540新LR＋180旧端点＝720；17,280角色化预测'),
                    dict(item='冻结头复用', value='300正式＋2,400诊断；新增核/Ridge/g/M8为0')]) + '\n'
    body += '## 工程验收（封存JSON）\n\n' + _table(_scalars(acceptance)) + '\n'
    body += '## 已封存LR日志\n\n' + _table(models) + '\n'
    body += '## 已封存合法C诊断\n\n' + _table(diagnostics) + '\n'
    body += ('这里只展示新的逐父中心化误差诊断的工程摘要；held-pre自身中心化属于离线形状诊断。'
             '业务外真类margin为NA；源S路径没有逐父真值，不能制造同父恢复误差。\n\n')
    body += '## 连续活动与分项计时\n\n'
    body += (f'截至该台账快照累计活动{activity:.3f}秒（{activity/60:.3f}分钟）；'
             '累计硬上限3600秒，收尾预留150秒。报告、GPU监测和进程退出继续计入同一活动账，'
             '最终累计值以关闭后的cost-ledger.json为准。\n\n')
    body += _table(ledger.get('stages', []), digits=3) + '\n'
    body += _table(timing, digits=4) + '\n'
    body += ('分项计时可嵌套，component_sum不能再次加入连续活动总账。'
             '没有为提高GPU利用率改变精度、生成算法、优化门或审计范围。\n\n')
    body += '## CUDA观测\n\n' + _table(_scalars(gpu), digits=3) + '\n'
    body += '## 完整预算建议\n\n'
    if forecast:
        body += _table(_scalars(forecast), digits=3) + '\n'
    else:
        body += '尚无已封存的完整分项预计；不能据36个LR的均值承诺完整预算。\n\n'
    body += ('完整轮应按先导分项最大成本、剩余LR/诊断/材料及认证数量、固定收尾额和1.25安全系数估计，'
             '将已消耗活动纳入累计B，并满足预计≤0.8B。完整B仍需用户确认；旧CMB1的19.5小时额度不自动继承。'
             '已通过合同认证的先导端点可计入全轮。\n\n')
    body += '## 停止记录与历史边界\n\n' + _table(stops, digits=3) + '\n'
    body += ('CMB1的科学模型、预测、评分和统计已完成，但P7在整数键格式化处停止，行政completion缺失；'
             '原停止、源码交接审计缺口（source-handoff gap）及失败成本全部保留。'
             'PCV1依据封存科学链认证输入，不伪造旧completion，不重启CMB1。\n\n'
             '本先导没有实际H读取或目标U训练数值读取路径，也没有H业务分类结果。'
             '类别均值保持不保证分类改善；非零修正/CF变化只说明材料发生变化。'
             '完整H评价与九项新家族统计属于后续授权范围。\n')
    return body


def generate(acceptance=None):
    """Write a faithful engineering report from the new run's sealed JSON only."""
    accepted = _acceptance(acceptance)
    marker = c.OUT / 'reports/pilot-complete.json'
    if marker.exists():
        previous = _json(marker)
        c.require(previous.get('passed') is True and previous.get('acceptance_sha256') ==
                  c.sha(c.OUT / 'engineering/acceptance.json'), 'PCV1 report immutable acceptance')
        paths = [c.DOC / name for name in
                 ['pilot-engineering-report.md', 'P0-P1-engineering-timing-budget-report.md']]
        c.require(set(previous.get('files', {})) == {c.rel(p) for p in paths},
                  'PCV1 report immutable file membership')
        for path in paths:
            c.checked(path, previous['files'][c.rel(path)], 'PCV1 existing report')
        return dict(passed=True, status=previous['status'],
                    engineering_passed=previous['engineering_passed'],
                    report=previous['report'], files=[c.rel(p) for p in paths])
    models, diagnostics = _model_rows(), _diagnostic_rows()
    state = _completion_state(accepted, models, diagnostics)
    ledger_path = c.OUT / 'cost-ledger.json'
    ledger = _json(ledger_path) if ledger_path.exists() else dict(activity_seconds=0., stages=[])
    _, timing = _timings()
    gpu_path = c.OUT / 'engineering/GPU-latest.json'
    gpu = _json(gpu_path) if gpu_path.exists() else {}
    directory = c.OUT / 'stops'
    stops = [dict(path=c.rel(p), **_json(p)) for p in sorted(directory.glob('*.json'))] if directory.exists() else []
    body = _document(accepted, state, ledger, models, diagnostics, timing, gpu, stops)
    files = []
    for name in ['pilot-engineering-report.md', 'P0-P1-engineering-timing-budget-report.md']:
        path = c.DOC / name
        c.textfile(path, body)
        c.require(c.fs(path).read_text(encoding='utf-8') == body, 'PCV1 report text readback')
        files.append(path)
    c.seal(marker, files, **state, pilot_engineering_passed=state['engineering_passed'],
           report=c.rel(files[0]), actual_H_reads_in_report=0, tensor_loads_in_report=0,
           acceptance_sha256=c.sha(c.OUT / 'engineering/acceptance.json'),
           source_handoff_gap_retained=True, CMB1_P7_stopped_retained=True)
    return dict(passed=True, **state, report=c.rel(files[0]), files=[c.rel(p) for p in files])


run = generate
