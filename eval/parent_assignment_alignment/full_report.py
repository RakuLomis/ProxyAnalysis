"""PAD1 complete reports from sealed JSON and aggregate Parquet only.

The report has no inference, resampling, model loading or raw-H capability.
Producer seals may mention tensors: only the named outer JSON seals and the
aggregate members actually used here are hashed, never their tensor payloads.
``common`` owns ROOT, including when this source runs from a frozen snapshot.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import uuid

if __package__:
    from . import common as c
else:
    import common as c

ROOT, OUT, DOC = c.ROOT, c.OUT, c.DOC
ARMS, PRIMARY = list(c.ARMS), list(c.PRIMARY)
HEADS = ['PC-' + head for head in c.HEAD_KINDS]
PILOT_SECONDS = 252.36772630002815
HARD_SECONDS, GATE_SECONDS = 17100., 13680.
DIAGNOSTIC_VERSION = 'PAD1-frozen-legal-C-diagnostics-v1'
SEALS = ['models-complete', 'diagnostics-complete', 'probes-complete',
         'predictions-complete', 'scoring-input-complete', 'statistics-complete']
STAT_TABLES = {
    'pooled': 'pooled', 'deployment': 'deployment', 'summary': 'deployment-mask',
    'classes': 'classes', 'business': 'business', 'business_U': 'business-U',
    'deployment_business': 'deployment-business', 'content': 'content',
    'confusion': 'confusion', 'crossings': 'C-U-crossings', 'flips': 'error-flips',
    'flip_summary': 'error-flip-summary', 'content_errors': 'content-errors',
    'allseed_distribution': 'allseed-distribution',
    'finite_assignment_summary': 'finite-assignment-summary', 'progression': 'progression',
}
STAT_ROWS = dict(pooled=43, deployment=172, summary=516, classes=3096,
                 business=258, business_U=258, deployment_business=1032,
                 content=15480, confusion=18576, crossings=516, flips=73440,
                 flip_summary=1224, content_errors=61920, allseed_distribution=24,
                 finite_assignment_summary=6, progression=15)


def _fs(path):
    return c.fs(path)


def _read(path):
    if Path(path).suffix.lower() != '.json':
        raise RuntimeError('PAD1 report JSON reader rejects non-JSON payload')
    return json.loads(_fs(path).read_text(encoding='utf-8-sig'))


def _optional(path):
    return _read(path) if _fs(path).exists() else {}


def _canonical(value):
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
    if Path(path).suffix.lower() not in {'.json', '.parquet', '.md', '.png'}:
        raise RuntimeError('PAD1 report refuses to open a tensor/model/raw payload')
    digest = hashlib.sha256()
    with _fs(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def _display(path):
    path = Path(path).resolve()
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()


def _write(path, value):
    path = c.writable(path)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex[:8] + '.tmp')
    _fs(temporary).write_text(value, encoding='utf-8')
    c.replace(temporary, path)


def _records(value):
    if value is None:
        return []
    return value.to_dict('records') if hasattr(value, 'to_dict') else list(value)


def _cell(value, digits=6):
    if value is None:
        return 'NA'
    if isinstance(value, float):
        return f'{value:.{digits}f}' if math.isfinite(value) else 'NA'
    if isinstance(value, (dict, list, tuple, set)):
        value = json.dumps(_canonical(value), ensure_ascii=False, sort_keys=True, allow_nan=False)
    return str(value).replace('|', '\\|').replace('\n', ' ')


def _table(value, digits=6):
    rows = [{str(key): item for key, item in row.items()} for row in _records(value)]
    if not rows:
        return '尚无封存记录；未运行项目为not_run，不记作阴性结果。\n'
    columns = list(dict.fromkeys(key for row in rows for key in row))
    lines = ['| ' + ' | '.join(columns) + ' |', '| ' + ' | '.join('---' for _ in columns) + ' |']
    lines.extend('| ' + ' | '.join(_cell(row.get(key), digits) for key in columns) + ' |' for row in rows)
    return '\n'.join(lines) + '\n'


def _scalars(value, prefix=''):
    """Keep source/endpoint registries out of Markdown cells and status reports."""
    rows = []
    omitted = {'files', 'fixed', 'endpoint_registry', 'scope_dag', 'reuse_endpoints',
               'snapshot_files', 'source_files', 'pcv_diagnostics', 'probe_assets'}
    for key, item in value.items() if isinstance(value, dict) else []:
        field = (prefix + '.' if prefix else '') + str(key)
        if str(key) in omitted:
            rows.append(dict(field=field + '.members', value=len(item)))
        elif isinstance(item, dict):
            rows.extend(_scalars(item, field))
        elif isinstance(item, (list, tuple)):
            rows.append(dict(field=field, value=item if len(item) <= 12 and
                             all(not isinstance(v, (dict, list, tuple)) for v in item)
                             else str(len(item)) + ' records; see bound JSON'))
        else:
            rows.append(dict(field=field, value=item))
    return rows


def _authority(receipt, path, *, required=True):
    files = receipt.get('files', {})
    expected = files.get(_display(path), files.get(str(path), files.get(Path(path).name)))
    if expected is None:
        if required:
            raise RuntimeError('PAD1 report member lacks sealed authority: ' + _display(path))
        return False
    if not _fs(path).exists() or _digest(path) != expected:
        raise RuntimeError('PAD1 sealed aggregate/report member changed: ' + _display(path))
    return True


def _binding(source, field, path, issues):
    expected = source.get(field)
    if not expected or not _fs(path).exists():
        issues.append('missing seal binding ' + field)
    elif _digest(path) != expected:
        raise RuntimeError('PAD1 report seal binding changed: ' + field)


def _barriers(out):
    rows, values, inputs, issues = [], {}, [], []
    for name in SEALS:
        path = out / 'full' / (name + '.json')
        value = _optional(path)
        values[name] = value
        rows.append(dict(barrier=name, exists=_fs(path).exists(), passed=value.get('passed') is True,
                         receipt=_display(path)))
        if _fs(path).exists():
            inputs.append(path)
    for name, field, target in [
            ('predictions-complete', 'models_complete_sha256', 'models-complete'),
            ('scoring-input-complete', 'predictions_complete_sha256', 'predictions-complete'),
            ('statistics-complete', 'scoring_input_sha256', 'scoring-input-complete')]:
        if values[name].get('passed') is True:
            _binding(values[name], field, out / 'full' / (target + '.json'), issues)
    models = values['models-complete']
    if models.get('passed') is True:
        for name in ['diagnostics-complete', 'probes-complete']:
            _authority(models, out / 'full' / (name + '.json'))
    stats = values['statistics-complete']
    if stats.get('passed') is True:
        for name in ['complete.json', 'verification.json']:
            _authority(stats, out / 'full/statistics' / name)
    # Contracts and source snapshots are JSON provenance, never model readers.
    contract_path = out / 'manifests/full-recovery-contract.json'
    cfg = _optional(contract_path)
    if cfg:
        inputs.append(contract_path)
        contract_seal_path = out / 'manifests/full-recovery-seal.json'
        contract_seal = _optional(contract_seal_path)
        if contract_seal.get('passed') is not True:
            issues.append('accepted full authorization seal')
        _binding(contract_seal, 'sha256', contract_path, issues)
        if _fs(contract_seal_path).exists():
            inputs.append(contract_seal_path)
        budget = cfg.get('budget', {})
        if (cfg.get('full_authorized') is not True or cfg.get('arms') != ARMS
                or budget.get('hard_seconds') != HARD_SECONDS
                or budget.get('conservative_gate_seconds') != GATE_SECONDS
                or abs(float(budget.get('inherited_activity_seconds', -1)) - PILOT_SECONDS) > 1e-9):
            issues.append('full authorization / 43 rules / cumulative budget')
        for name in ['models-complete', 'predictions-complete', 'scoring-input-complete', 'statistics-complete']:
            if values[name].get('passed') is True:
                _binding(values[name], 'contract_sha256', contract_path, issues)
    else:
        issues.append('full-recovery-contract.json')
    return rows, values, inputs, issues, cfg


def _parquet(path, columns=None):
    import pandas as pd
    with _fs(path).open('rb') as handle:
        return pd.read_parquet(handle, columns=columns)


def _parquet_shape(path):
    import pyarrow.parquet as pq
    with _fs(path).open('rb') as handle:
        value = pq.ParquetFile(handle)
        return value.metadata.num_rows, value.schema_arrow.names


def _statistics(out, seals):
    directory = out / 'full/statistics'
    receipt = _optional(directory / 'complete.json')
    verify = _optional(directory / 'verification.json')
    result = dict(receipt=receipt, verification=verify, parquet_rows={})
    inputs, issues = [], []
    # Even already-written H aggregates remain hidden before the global seal.
    visible = (seals.get('statistics-complete', {}).get('passed') is True
               and receipt.get('passed') is True)
    if visible:
        _binding(receipt, 'scoring_input_sha256', out / 'full/scoring-input-complete.json', issues)
        _binding(verify, 'statistics_complete_sha256', directory / 'complete.json', issues)
    for key, stem in STAT_TABLES.items():
        path = directory / (stem + '.parquet')
        result[key] = []
        if not visible or not _fs(path).exists():
            continue
        _authority(receipt, path)
        rows, _ = _parquet_shape(path)
        result['parquet_rows'][key] = rows
        # These two are visit-level audit evidence. Bind and count them; the
        # rendered report uses sealed error-flip-summary/content aggregates.
        if key not in {'flips', 'content_errors'}:
            result[key] = _parquet(path)
        inputs.append(path)
    for key, name in [('primary', 'primary-mechanism.json'), ('costs', 'C-cost.json')]:
        path = directory / name
        result[key] = {}
        if visible and _fs(path).exists():
            _authority(receipt, path)
            result[key] = _read(path)
            inputs.append(path)
    inputs.extend(path for path in [directory / 'complete.json', directory / 'verification.json']
                  if _fs(path).exists())
    return result, inputs, issues


def _same_terms(actual, expected):
    return (isinstance(actual, dict) and set(actual) == set(expected)
            and all(isinstance(actual[k], (int, float)) and math.isfinite(actual[k])
                    and abs(float(actual[k]) - float(v)) <= 1e-15 for k, v in expected.items()))


def _complete_evidence(stats, seals):
    issues = [name for name in SEALS if seals.get(name, {}).get('passed') is not True]
    counts = {
        'models-complete': dict(trained_classifiers=2160, reused=420, endpoints=2580, roles=60, arms=43),
        'diagnostics-complete': dict(scopes=480, content=240, business=240,
                                     parent_cost_rows=230400, task_cost_rows=46080),
        'probes-complete': dict(scopes=240, probes=240, new_fits=0),
        'predictions-complete': dict(rows=61920, new_rows=51840, historical_rows=10080,
                                     endpoints=2580, roles=60, arms=43, H_labels_read=False),
        'scoring-input-complete': dict(rows=61920, endpoints=2580, roles=60, arms=43),
        'statistics-complete': dict(rows=61920, endpoints=2580, roles=60, arms=43,
                                    family=9, independent_statistics_passed=True,
                                    bootstrap_draws=10000, bootstrap_seed=20261026),
    }
    for name, expected in counts.items():
        for key, value in expected.items():
            actual = seals.get(name, {}).get(key)
            if actual != value or isinstance(value, bool) and actual is not value:
                issues.append(name + ' count/policy ' + key)
    for name, field in [('predictions-complete', 'models_complete_sha256'),
                        ('scoring-input-complete', 'predictions_complete_sha256'),
                        ('statistics-complete', 'scoring_input_sha256')]:
        if not seals.get(name, {}).get(field):
            issues.append(name + ' binding ' + field)
    receipt, verify = stats.get('receipt', {}), stats.get('verification', {})
    if receipt.get('passed') is not True:
        issues.append('statistics/complete.json')
    if (verify.get('passed') is not True or verify.get('primary_family') != 9
            or verify.get('specified_error_flip_pairs', verify.get('all_pairwise_error_flips')) != 51
            or not verify.get('statistics_complete_sha256')):
        issues.append('independent NumPy replay: nine contrasts / 51 registered error pairs')
    expected = dict(rows=61920, roles=60, arms=43, logical_endpoints=2580, different_visits=480,
                    contents=30, primary_comparisons=9, bootstrap_draws=10000, bootstrap_seed=20261026,
                    registered_error_pairs=51, error_flip_rows=73440, MIX_implementations=8,
                    REP_implementations=3, conditional_on_fixed_finite_assignments=True)
    for key, value in expected.items():
        if receipt.get(key) != value:
            issues.append('statistics receipt ' + key)
    if not receipt.get('scoring_input_sha256'):
        issues.append('statistics scoring seal SHA')
    for key, expected_rows in STAT_ROWS.items():
        if stats.get('parquet_rows', {}).get(key) != expected_rows:
            issues.append('statistics aggregate rows ' + key)
    arms = [row.get('arm') for row in _records(stats.get('pooled'))]
    if len(arms) != 43 or set(arms) != set(ARMS):
        issues.append('all 43 fixed rules in pooled results')
    primary = stats.get('primary', {})
    comparisons = primary.get('comparisons', [])
    if primary.get('family') != 9 or len(comparisons) != 9:
        issues.append('unique nine-comparison family')
    else:
        for row, spec in zip(comparisons, PRIMARY):
            if row.get('name') != spec['name'] or not _same_terms(row.get('terms'), spec['terms']):
                issues.append('registered comparison order/name/multiweight coefficients')
            values = [row.get(k) for k in ['delta_F1_U', 'CI_low', 'CI_high']]
            if (not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values)
                    or values[1] > values[2]):
                issues.append('finite primary estimates and ordered intervals')
    for key, expected in [('draws', 10000), ('seed', 20261026)]:
        if primary.get(key) != expected:
            issues.append('primary bootstrap ' + key)
    if not isinstance(primary.get('coverage'), (int, float)) or abs(primary['coverage'] - (1 - .05 / 9)) > 1e-12:
        issues.append('99.444444% two-sided Bonferroni interval')
    for key in ['probabilities_averaged', 'matrices_pooled_across_models']:
        if primary.get(key) is not False:
            issues.append('primary policy ' + key)
    costs = stats.get('costs', {})
    if costs.get('reference') != 'S' or costs.get('overall_limit') != .01 or costs.get('deployment_limit') != .02:
        issues.append('C-cost relative to S and frozen 1pp/2pp practice limits')
    if {row.get('arm') for row in costs.get('arms', [])} != set(ARMS):
        issues.append('all 43 C-cost screens')
    return list(dict.fromkeys(issues))


def _scope_averages(frame, kind, metrics, *, categories=False):
    """First average within a scope, retaining no parent, donor or truth rows."""
    if not len(frame):
        return []
    keys = [key for key in ['arm', 'path'] if key in frame]
    if not keys:
        raise RuntimeError('PAD1 diagnostic aggregate lacks head identity')
    available = [key for key in metrics if key in frame]
    if not available:
        raise RuntimeError('PAD1 diagnostic aggregate lacks registered metrics')
    subsets = [('all', frame)]
    if categories:
        subsets = [('ID', frame[frame.identity]), ('nonself', frame[~frame.identity]),
                   ('marginal_including_self', frame)]
        if 'same_content' in frame:
            subsets += [('same_content_nonself', frame[frame.same_content & ~frame.identity]),
                        ('cross_content', frame[~frame.same_content])]
    rows = []
    for category, selected in subsets:
        if not len(selected):
            continue
        result = selected.groupby(keys, dropna=False, sort=False)[available].mean().reset_index()
        for row in result.to_dict('records'):
            rows.append(dict(scope_kind=kind, assignment=category, **row))
    return rows


def _diagnostics(out, global_receipt, probe_receipt):
    """Consume only each scope's sealed scalar summaries and narrow tables."""
    import pandas as pd
    inputs, issues, summaries = [], [], []
    tables = {key: [] for key in ['parents', 'recovery_blocks', 'task', 'task_zero',
                                 'margins', 'scalar_margins', 'source_distribution', 'branches', 'alpha', 'oracle']}
    directory = out / 'diagnostics'
    if global_receipt.get('passed') is not True:
        return dict(complete=False, completed_scopes=0, roles=0, kinds=dict(content=0, business=0),
                    parent_cost_rows=0, task_cost_rows=0, inputs=[], issues=['global legal-C diagnostic seal'],
                    **tables)
    markers = []
    for key in global_receipt.get('files', {}):
        path = (ROOT / key).resolve()
        if path.is_relative_to(directory.resolve()) and path.name == 'complete.json':
            markers.append(path)
    specs = [
        ('parents', 'target-parent-summary.parquet',
         ['zero_cost_standard', 'ID_cost_standard', 'same_content_nonself_cost_standard',
          'cross_content_cost_standard', 'all_nonself_cost_standard', 'marginal_cost_standard',
          'ID_rank', 'ID_tied_candidates', 'error_energy', 'correction_energy',
          'inner_product', 'cosine', 'gain_MSE'], False),
        ('recovery_blocks', 'target-parent-costs.parquet',
         ['cost_standard', 'cost_raw', *['cost_' + unit + '_' + block
           for unit in ['standard', 'raw'] for block in ['all', 'H96', 'T11', 'Q60']]], True),
        ('source_distribution', 'source-distribution-diagnostics.parquet',
         ['CF_RMSE', 'centered_CF_RMSE', *[unit + '_' + block + '_group_mean_RMSE'
           for unit in ['standard', 'raw'] for block in ['all', 'H96', 'T11', 'Q60']]], False),
        ('branches', 'head-activity.parquet',
         ['linear_squared_norm', 'nonlinear_squared_norm', 'twice_cross_term', 'total_squared_norm'], False),
    ]
    content_specs = [
        ('task', 'target-task-costs.parquet',
         ['task_score_squared_sum', 'parent_mean_CE', 'eight_view_mean_CE', 'truth_post_CE'], True),
        ('task_zero', 'target-task-parent-summary.parquet',
         ['zero_task_score_squared_sum', 'zero_parent_mean_CE', 'zero_eight_view_mean_CE', 'truth_post_CE'], False),
        ('margins', 'target-task-margins.parquet',
         ['predicted_margin', 'truth_margin', 'margin_error', 'eight_view_mean_margin'], True),
    ]
    for marker in sorted(set(markers)):
        _authority(global_receipt, marker)
        receipt = _read(marker)
        if receipt.get('passed') is not True or receipt.get('version') != DIAGNOSTIC_VERSION:
            issues.append('unaccepted PAD1 diagnostic scope ' + _display(marker))
            continue
        summary_path = marker.parent / 'summary.json'
        prediction_path = marker.parent / 'predictions-complete.json'
        _authority(global_receipt, summary_path)
        _authority(receipt, summary_path)
        _authority(receipt, prediction_path)
        summary, prediction = _read(summary_path), _read(prediction_path)
        kind = summary.get('scope_kind')
        role, scope = summary.get('role_id'), summary.get('scope_id')
        parent_rows = 192 if kind == 'content' else 768
        task_rows = 192 if kind == 'content' else 0
        legal = (kind in {'content', 'business'} and role and scope
                 and summary.get('passed') is True and summary.get('version') == DIAGNOSTIC_VERSION
                 and receipt.get('role_id') == prediction.get('role_id') == role
                 and receipt.get('scope_id') == prediction.get('scope_id') == scope
                 and prediction.get('passed') is True and prediction.get('held_target_post_consumed') is False
                 and summary.get('heads') == 3 and summary.get('parent_cost_rows') == parent_rows
                 and summary.get('task_cost_rows') == task_rows and summary.get('parent_rows') == 48
                 and summary.get('baseline_kind') == prediction.get('baseline_kind') == 'unshifted_M8'
                 and summary.get('PP_absolute_status') == 'NA_no_scope_PP_shift'
                 and summary.get('S_parent_correspondence') is False and summary.get('full_C_delta_used') is False
                 and summary.get('new_probe_fits') == summary.get('new_head_fits') == summary.get('new_generation') == 0
                 and summary.get('H_pre_reads') == summary.get('H_post_reads') == summary.get('target_U_training_numeric_reads') == 0
                 and summary.get('probe_reused') is (kind == 'content')
                 and summary.get('business_task_status') == ('available' if kind == 'content' else 'NA'))
        if not legal:
            issues.append('legal-C scope coverage/permissions/baseline ' + str(scope))
            continue
        inputs.extend([marker, summary_path, prediction_path])
        if kind == 'content':
            path = marker.parent / 'probe-audit.json'
            _authority(receipt, path)
            _authority(probe_receipt, path)
            probe = _read(path)
            if (probe.get('role_id') != role or probe.get('scope_id') != scope
                    or probe.get('reused') is not True or probe.get('new_probe_fits') != 0):
                issues.append('frozen probe scope and zero-fit audit ' + str(scope))
            inputs.append(path)
        for key, name, metrics, categories in specs + (content_specs if kind == 'content' else []):
            path = marker.parent / name
            _authority(receipt, path)
            row_count, names = _parquet_shape(path)
            common = [key for key in ['role_id', 'scope_id', 'scope_kind', 'arm', 'path',
                                     'baseline_kind', 'parent_correspondence', 'identity', 'same_content'] if key in names]
            identities = ['recipient', 'donor'] if key == 'margins' else []
            frame = _parquet(path, list(dict.fromkeys(common + identities + [key for key in metrics if key in names])))
            for column, expected in [('role_id', role), ('scope_id', scope), ('scope_kind', kind),
                                     ('baseline_kind', 'unshifted_M8')]:
                if column in frame and not frame[column].eq(expected).all():
                    issues.append('diagnostic table identity ' + name + ' ' + str(scope))
            if key in {'parents', 'recovery_blocks', 'task', 'task_zero', 'margins'}:
                expected_rows = {'parents': 48, 'recovery_blocks': parent_rows, 'task': task_rows,
                                 'task_zero': 48, 'margins': task_rows * 5}[key]
                if row_count != expected_rows or set(frame.arm) != set(HEADS) or set(frame.path) != {'T'}:
                    issues.append('diagnostic scalar table coverage ' + name + ' ' + str(scope))
            elif key == 'source_distribution':
                if set(frame.path) != {'S'} or not frame.parent_correspondence.eq(False).all():
                    issues.append('S distribution must have no same-parent truth ' + str(scope))
            if key == 'margins':
                frame['absolute_margin_error'] = frame.margin_error.abs()
                frame['squared_margin_error'] = frame.margin_error ** 2
                metrics = [*metrics, 'absolute_margin_error', 'squared_margin_error']
                pair_keys = ['arm', 'path', 'recipient', 'donor', 'identity']
                grouped = frame.groupby(pair_keys, dropna=False, sort=False)
                if not grouped.size().eq(5).all():
                    issues.append('five competitors per legal-C receiver/donor ' + str(scope))
                # min(y-minus-competitor) = y-minus-max-other.  Minimize the
                # generated and true-post margins independently, then compare;
                # min(margin_error) is a different and invalid quantity.
                scalar = grouped[['predicted_margin', 'truth_margin']].min().reset_index().rename(columns={
                    'predicted_margin': 'generated_true_minus_max_other',
                    'truth_margin': 'truth_true_minus_max_other'})
                scalar['scalar_margin_error'] = scalar.generated_true_minus_max_other - scalar.truth_true_minus_max_other
                scalar['absolute_scalar_margin_error'] = scalar.scalar_margin_error.abs()
                scalar['squared_scalar_margin_error'] = scalar.scalar_margin_error ** 2
                tables['scalar_margins'].extend(_scope_averages(scalar, kind,
                    ['generated_true_minus_max_other', 'truth_true_minus_max_other', 'scalar_margin_error',
                     'absolute_scalar_margin_error', 'squared_scalar_margin_error'], categories=True))
            tables[key].extend(_scope_averages(frame, kind, metrics, categories=categories))
            inputs.append(path)
        path = marker.parent / 'alignment-audits.json'
        _authority(receipt, path)
        audits = _read(path)
        groups = audits.get('groups', [])
        if audits.get('passed') is not True or len(groups) != (12 if kind == 'content' else 3):
            issues.append('alignment algebra audit coverage ' + str(scope))
        for group in groups:
            if group.get('passed') is not True or group.get('common_translation_verified') is not True:
                issues.append('alignment identities/common-translation audit ' + str(scope))
            for row in group.get('alpha_curve', []):
                tables['alpha'].append(dict(scope_kind=kind, arm=group.get('arm'), alpha=row['alpha'],
                    gain_MSE=row['gain_MSE'], alpha_star_unrestricted=group.get('alpha_star_unrestricted')))
            oracle = group.get('oracle', {})
            tables['oracle'].append(dict(scope_kind=kind, arm=group.get('arm'), status=oracle.get('status', 'not_run'),
                ID_minus_oracle_MSE=oracle.get('ID_minus_oracle_MSE'), cost_MSE=oracle.get('cost_MSE')))
        inputs.append(path)
        summaries.append(summary)
    identities = {(row['role_id'], row['scope_id']) for row in summaries}
    kinds = {kind: sum(row['scope_kind'] == kind for row in summaries) for kind in ['content', 'business']}
    role_scopes = {}
    for row in summaries:
        role_scopes.setdefault(row['role_id'], []).append(row['scope_kind'])
    exact_roles = len(role_scopes) == 60 and all(values.count('content') == values.count('business') == 4
                                               for values in role_scopes.values())
    totals = {key: sum(row[key] for row in summaries) for key in ['parent_cost_rows', 'task_cost_rows']}
    complete = (len(identities) == len(summaries) == 480 and kinds == dict(content=240, business=240)
                and exact_roles and totals == dict(parent_cost_rows=230400, task_cost_rows=46080) and not issues)
    for key, rows in tables.items():
        frame = pd.DataFrame(rows)
        keys = [name for name in ['scope_kind', 'arm', 'path', 'assignment', 'alpha', 'status'] if name in frame]
        tables[key] = (frame.groupby(keys, dropna=False, sort=False).mean(numeric_only=True).reset_index().to_dict('records')
                       if len(frame) and keys else [])
    return dict(complete=complete, completed_scopes=len(identities), roles=len(role_scopes), kinds=kinds,
                inputs=inputs, issues=issues, **totals, **tables)


def _metrics(value):
    percentages = {'F1_U', 'F1_C', 'F1_all', 'F1', 'accuracy', 'accuracy_U', 'accuracy_C',
                   'worst_deployment_F1_U'}
    rows = []
    for source in _records(value):
        row = {}
        for key, item in source.items():
            is_percentage = key in percentages or any(key == name + '_' + suffix
                for name in percentages for suffix in ['mean', 'std', 'min', 'max'])
            row[key + '_pct' if is_percentage else key] = 100 * float(item) if is_percentage and item is not None else item
        rows.append(row)
    return rows


def _contrasts(primary):
    rows = []
    for item in primary.get('comparisons', []):
        lo, hi = float(item['CI_low']), float(item['CI_high'])
        rows.append(dict(comparison=item['name'], terms=item['terms'], delta_F1_U_pp=100 * item['delta_F1_U'],
            CI_low_pp=100 * lo, CI_high_pp=100 * hi,
            interpretation='支持当前分配的该项正向增量' if lo > 0 else '该项显示当前分配较差' if hi < 0
                           else '方向未建立；不等于等效'))
    return rows


def _costs(costs):
    rows = []
    for item in costs.get('arms', []):
        row = dict(arm=item['arm'], overall_C_cost_pp=100 * item['overall_C_F1_cost'], practice_screen_passed=item.get('passed'))
        row.update({str(key) + '_C_cost_pp': 100 * value for key, value in item.get('deployment_C_cost', {}).items()})
        rows.append(row)
    return rows


def _design():
    body = '## 研究设计、冻结配置及实施步骤\n\n'
    body += ('PAD1检验同一冻结修正集合中，当前父访问分配是否比同内容跨重复REP、同业务同源部署MIX和经验边际MARG'
             '更有恢复、冻结判别与完整学习用途。四TCP部署SS/VLESS/Trojan/VMess，六业务，30全局内容，'
             '每内容每部署四重复，共480访问。五内容外折×四目标部署×三遮蔽＝60角色；同内容全部部署、重复、'
             '两侧和连接整体同折。三源288访问；目标C为四业务16内容64访问；目标U为两业务8内容32训练访问，两侧数值禁止。'
             '每角色H六内容24访问。2,580模型端点、480合法C诊断、240probe先全局封存，再读H-post推理；'
             '61,920条预测全部封存后才读H标签。角色、四重复与八视图不扩大30独立内容的统计单位。\n\n')
    body += _table([
        dict(item='特征与输入', value='167维H96＋T11＋正支撑Q60；冻结pre q3、原尺度、LOCAL门控、Fourier频率/系数；身份/地址/SNI不作新增推理特征'),
        dict(item='遮蔽', value='G0: GitHub/YouTube搜索；G1: Bing/Wikipedia；G2: MDN/YouTube视频'),
        dict(item='43规则', value='PP/RR/S/L-P 4＋三头各ID 1、REP 3、MIX 8、MARG 1＝43'),
        dict(item='新LR及复用', value='REP540＋MIX1440＋MARG180＝2160新LR，含36个合格先导；PCV PP及三个ID共240＋RR/S/L-P180＝420复用；总2580'),
        dict(item='正式中心化', value='同一源U业务48父按原质量中心化d；之后在业务×源部署16父内分配，REP进一步限制同内容4父；不改16父中心化'),
        dict(item='原PP', value='BASE分类器使用PCV充分重拟合PP端点；旧PP共同平移、M8、mu/scale/t、标签、C行、父内八视图差及原质量不变'),
        dict(item='REP', value='规范元数据SHA顺序的1/2/3位循环；三次分别训练，每父各接收其他三个重复一次；三头共用映射'),
        dict(item='MIX', value='seed2026102701…2026102708；独立元数据SHA子流，16父均匀排列拒绝固定点，最多4096次；不筛自然重复/旧有利单环'),
        dict(item='MARG', value='每接收者×八视图显式展开同块16供体，含自身1/16；64＋12288＝12352行，C行1/96、U行1/36864；不是平均概率或平均修正后算CE'),
        dict(item='质量与alpha', value='每份风险质量1、每类1/6，正式alpha=1；常规832行＝C64＋源U96父×8；不裁剪/归一/重估PP或生成器'),
        dict(item='完整LR风险', value='sum_i mass_i CE(Wx_i+b,y_i)＋0.0005(1+t_r)||W||_F²；bias不惩罚，L2只一次，不额外除行数'),
        dict(item='数值合同', value='CUDA float64；原NR2、1024次LBFGS阶段及最多32次Newton收尾、max_iter4000/max_eval20000；原坐标梯度∞≤1e-5，目标/梯度重放<1e-10；无CPU拟合回退'),
        dict(item='合法C', value='240内容外＋240业务外scope，每scope16父；T按local_visit与内容精确接真值；未平移M8、未中心化error_standard；诊断held组4/16父中心化区别于正式源U48父'),
        dict(item='冻结判别', value='复用240原probe、零新fit；原风险144行＝真实C48＋CORAL源U96，排除查询内容；六类中心化logit平方和不再除167或6'),
    ]) + '\n'
    body += ('P0固定合同、来源、全部映射及源码；P1固定f0/SS/G0、f0/VLESS/G1、f0/Trojan/G2、f0/VMess/G0，'
             '完成36新LR及八诊断；P0/P1仅工程验收、未读实际H。用户随后授权累计17,100秒硬上限/13,680秒预计门，'
             '包含已发生252.367726秒。P2补余2,124新LR、认证420旧端点、完成480诊断与240probe；'
             'P3模型→H-post预测→61,920预测屏障→标签评分；P4共享内容bootstrap、独立NumPy重放、报告和计账退出。'
             '不以局部MSE、CF、某seed或f0业务结果筛臂、选alpha或放松数值门。\n\n')
    return body


def _diagnostic_text(diag):
    body = '# PAD1 合法C分配、判别及分布诊断\n\n'
    body += (f"封存scope {diag['completed_scopes']}/480，内容外{diag['kinds']['content']}/240、"
             f"业务外{diag['kinds']['business']}/240；父成本{diag['parent_cost_rows']}/230400，"
             f"task成本{diag['task_cost_rows']}/46080。\n\n")
    body += ('诊断基线统一为**unshifted_M8**。e=(真实同父post−未平移M8父均值)/scope scale，'
             'C_std=||e_i−d_j||²/167，C_raw=||scale(e_i−d_j)||²/167；H96/T11/Q60各按自身维数。'
             '以下先均匀汇总scope内组/父，再均匀汇总同类scope，属描述性均值。修复收益gain_MSE='
             '(2e·d−||d||²)/167，正数为改善；不能与旧corrected-minus-baseline符号混用。\n\n'
             '**PP绝对误差、逐父排名/余弦/收益以及绝对CE/margin均为NA_no_scope_PP_shift。**'
             '不借full-C平移，也不以本表未平移数值冒充PP。共同平移不改变等质量完整双射/边际与ID的组平均平方成本差，'
             'd严格组中心化时也不改变组G(alpha)及解析最优alpha；它会改变逐父绝对成本/排名，'
             '不保证CE训练风险、重训分类器或H-F1不变。\n\n')
    body += ('图表图例：诊断PC-LIN/PC-LOCAL4/PC-FOURIER8分别对应正式分类ID-LIN/ID-LOCAL4/ID-FOURIER8的冻结修正头；'
             '诊断held组中心化仍区别于正式源U48父材料。\n\n')
    body += '## T同父描述性恢复与供体排名\n\n' + _table(diag['parents']) + '\n'
    body += ('排名为升序中名次，逐行容差1e-12×max(1,最大绝对代价)，平局数保留；零范数余弦为NA。'
             '内容外不存在跨内容供体，其跨内容项为NA。\n\n')
    body += '## 完整分配代价及167/H96/T11/Q60\n\n' + _table(diag['recovery_blocks']) + '\n'
    body += '## 冻结六类判别成本、父均值CE与八视图平均CE\n\n' + _table(diag['task']) + '\n' + _table(diag['task_zero']) + '\n'
    body += ('task-score为||P6 W_eff(e−d)||²，P6=I−11ᵀ/6，W_eff=W_probe diag(scale_scope/scale_probe)。'
             '原raw前向与坐标表达已在评分器逐scope重放；bias/mu只在分数差中抵消，绝对CE使用完整冻结预处理。'
             '业务外task/CE/margin为NA；没有为其拟合probe。\n\n')
    body += '## 真类对其余五类的margin及相对真实post误差\n\n' + _table(diag['margins']) + '\n'
    body += ('完整五竞争类margin向量保留在封存附件，报告汇总其有符号/绝对/平方误差。'
             '下表标量为报告从同一接收者×供体五竞争类margin分别取最小值得到的派生读数：'
             '生成/真实post各自的真类分数减最高其他类分数，再求两者差；不是对五个margin_error取最小值。'
             '该派生读数只用已封存合法C评分，不拟合模型。\n\n')
    body += _table(diag['scalar_margins']) + '\n'
    body += '更高置信度或margin不自动表示更正确。\n\n'
    body += '## 仅评分期alpha与最优双射\n\n' + _table(diag['alpha']) + '\n' + _table(diag['oracle']) + '\n'
    body += ('alpha仅固定展示0/0.5/1/1.5/2和无约束解析alpha*=sum(w e·d)/sum(w||d||²)，可以为负，零能量为NA。'
             '未用这些结果重训或选正式alpha。oracle只在封存合法C矩阵上求完整双射，包含ID；'
             'not_run/not_available不填成零，也不输出训练路由或H结果。八视图平方误差恒等式不推广成CE恒等式。\n\n')
    body += '## S组均值、有限CF与自身分支\n\n' + _table(diag['source_distribution']) + '\n' + _table(diag['branches']) + '\n'
    body += ('S源pre生成路径与目标post没有同父真值，只报告组均值/分布；不按重复号伪造恢复误差或真类margin。'
             'CF来自scope训练C-only的24冻结频点，不识别完整分布或真实传递函数。'
             '各头内部线性平方范数＋非线性平方范数＋两倍交叉项构成修正范数；'
             'LOCAL/Fourier减独立LIN不能解释成自身非线性分支。\n')
    return body


def _runtime(out, summary, cfg):
    ledger_path = out / 'cost-ledger.json'
    ledger = _optional(ledger_path)
    activity = ledger.get('activity_seconds', summary.get('activity_seconds'))
    body = '## 累计预算、CUDA与来源计账\n\n'
    body += ('用户授权累计硬上限17,100秒（4.75小时）、预计门13,680秒（3.8小时），'
             '包含P0/P1及独立审计已发生252.36772630002815秒。源码编写本身不作实验执行成本；'
             '启动、认证、数值计算、数据处理、导入、修复、监测、报告与退出由worker连续计入。\n\n')
    body += (f'报告快照累计活动 **{float(activity):.6f}秒**；最终成本以关闭后的cost-ledger为准。\n\n'
             if activity is not None else '当前无实测累计台账；预算或预计不能代填实际活动。\n\n')
    body += _table(_scalars({key: value for key, value in ledger.items() if key != 'stages'})) + '\n'
    body += _table(ledger.get('stages', [])) + '\n'
    for key in ['forecast', 'budget', 'runtime', 'timing', 'timings', 'solver_summary', 'resource_summary']:
        if key in summary:
            body += _table(_scalars(summary[key], key)) + '\n'
    gpu_path = out / 'full/engineering/GPU-latest.json'
    if not _fs(gpu_path).exists():
        gpu_path = out / 'engineering/GPU-latest.json'
    gpu = _optional(gpu_path)
    body += _table(_scalars(gpu, 'GPU')) + '\n'
    body += ('常规与MARG风险质量、容量及验收政策相同，计算成本分别计账；'
             '连续活动是并发墙钟，嵌套分项不能重复加入总额。低GPU利用率或显存未占满不能据此改变精度或求解器。\n\n')
    source_path = None
    source = summary.get('source_manifest', cfg.get('execution_source_manifest', cfg.get('source_manifest')))
    if isinstance(source, str):
        candidate = ROOT / source
        if candidate.suffix == '.json' and _fs(candidate).exists():
            source_path = candidate
            expected = summary.get('source_manifest_sha256', cfg.get('execution_source_sha256'))
            if expected is not None and _digest(candidate) != expected:
                raise RuntimeError('PAD1 report execution source snapshot binding changed')
            body += '执行源码快照：`' + _display(candidate) + '`，SHA256=`' + _digest(candidate) + '`。\n\n'
    stops = []
    inputs = [p for p in [ledger_path, gpu_path, source_path] if p is not None and _fs(p).exists()]
    for directory in [out / 'stops', out / 'full/stops']:
        for path in sorted(directory.glob('*.json')) if _fs(directory).exists() else []:
            row = _read(path)
            stops.append(dict(path=_display(path), stage=row.get('stage'), type=row.get('type'),
                              reason=row.get('error', row.get('reason')), activity_seconds=row.get('activity_seconds')))
            inputs.append(path)
    body += '### 已保存停止记录\n\n' + _table(stops) + '\n'
    body += ('PCV完整结果、旧停止与CMB历史来源/审计边界继续保留；本轮不改写旧记录。'
             '预算/来源/数值停止表示实现未完成，不能解释为科学负结果。\n\n')
    return body, activity, inputs


def _interpretation(stats):
    body = '## 三层证据与结论解释\n\n'
    rows = []
    by_name = {row['name']: row for row in stats['primary']['comparisons']}
    pooled = {row['arm']: row for row in _records(stats['pooled'])}
    for head in c.HEAD_KINDS:
        family = [by_name['ID-' + head + '-mean-' + policy] for policy in ['REP', 'MIX', 'MARG']]
        supported = [policy for policy, row in zip(['REP', 'MIX', 'MARG'], family) if row['CI_low'] > 0]
        rows.append(dict(head=head, ID_minus_PP_F1_U_pp=100 * (pooled['ID-' + head]['F1_U'] - pooled['PP']['F1_U']),
                         supported_assignment_comparisons=','.join(supported) or 'none',
                         ID_minus_S_F1_U_pp=100 * (pooled['ID-' + head]['F1_U'] - pooled['S']['F1_U']),
                         ID_minus_LP_F1_U_pp=100 * (pooled['ID-' + head]['F1_U'] - pooled['L-P']['F1_U'])))
    body += _table(rows) + '\n'
    body += ('上表ID−PP/S/L-P仅为当前固定结果的描述性差，旧PCV确认性结论仍按原报告范围保留。'
             '九主要区间分别检验同内容重复、同业务同部署一般分配及边际扰动；'
             'ID未胜REP时，细访问分配用途尚未建立；胜MIX但未胜REP与内容层分配解释相容。'
             '恢复较好但task-score/H未支持，不能用恢复对齐替代任务用途；oracle较好而ID差，'
             '仅说明固定修正集合存在更好评分期恢复分配。MARG/MIX改善PP且ID没有额外优势，与一般扰动/训练风险正则化解释相容。'
             '只有ID对REP/MIX/MARG均获得支持且优于PP，才有保留当前分配的有限业务证据，仍需检查S/L-P、概率质量与C代价。'
             '区间跨零表示方向未建立，不证明等效，也不等于无信息。\n\n')
    return body


def _figures(stats, doc):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    pooled = {row['arm']: row for row in _records(stats['pooled'])}
    directory = c.writable(doc / 'figures' / 'PAD1-all-43-rules.png').parent
    figure, axes = plt.subplots(2, 1, figsize=(16, 9), layout='constrained')
    for axis, key, color in zip(axes, ['F1_U', 'F1_C'], ['#277DA1', '#4D908E']):
        axis.bar(range(len(ARMS)), [100 * pooled[arm][key] for arm in ARMS], color=color)
        axis.set_xticks(range(len(ARMS)), ARMS, rotation=70, ha='right', fontsize=7)
        axis.set_ylabel(key + ' (%)')
        axis.grid(axis='y', alpha=.2)
    overview = directory / 'PAD1-all-43-rules.png'
    figure.savefig(_fs(overview), dpi=170)
    plt.close(figure)
    figure, axis = plt.subplots(figsize=(11, 6), layout='constrained')
    rows = stats['primary']['comparisons']
    for index, row in enumerate(rows):
        axis.plot([100 * row['CI_low'], 100 * row['CI_high']], [index, index], color='#277DA1', lw=2)
        axis.scatter([100 * row['delta_F1_U']], [index], color='#F3722C', zorder=3)
    axis.set_yticks(range(len(rows)), [row['name'] for row in rows])
    axis.invert_yaxis()
    axis.axvline(0, color='#555555', lw=1)
    axis.set_xlabel('Delta F1_U (percentage points); 99.444444% two-sided interval')
    axis.grid(axis='x', alpha=.2)
    contrasts = directory / 'PAD1-nine-assignment-contrasts.png'
    figure.savefig(_fs(contrasts), dpi=170)
    plt.close(figure)
    return [overview, contrasts]


def _generate(summary, status, out, doc):
    if isinstance(summary, (str, Path)):
        summary = _read(summary)
    summary_path = out / 'full/execution-summary.json'
    summary = dict(summary if summary is not None else (_optional(summary_path) or _optional(out / 'full/progress.json')))
    barriers, seals, inputs, issues, cfg = _barriers(out)
    stats, stat_inputs, stat_issues = _statistics(out, seals)
    issues.extend(stat_issues)
    issues.extend(_complete_evidence(stats, seals))
    classification_complete = not issues
    diag = _diagnostics(out, seals['diagnostics-complete'], seals['probes-complete'])
    if not diag['complete']:
        issues.append('480 legal-C scopes / 240 probes / diagnostic aggregate readback')
    issues.extend(diag['issues'])
    issues = list(dict.fromkeys(issues))
    complete = not issues
    runtime, activity, runtime_inputs = _runtime(out, summary, cfg)
    body = '# PAD1 父访问修正分配对齐：' + ('完整实验报告' if complete else '完整轮状态报告') + '\n\n日期：2026-10-26。\n\n'
    if complete:
        body += ('固定43规则、60角色、2,160新LR（含36先导复用）、420历史端点、2,580端点、'
                 '480合法C诊断、240复用probe、61,920预测及独立统计重放全部通过封存与读回。'
                 '全部固定规则共同报告。\n\n')
        body += _table(_contrasts(stats['primary'])) + '\n'
    else:
        body += ('**完整实验尚未通过所有封存、计数及独立验收门；当前为partial。**'
                 '未运行项目保留not_run，不作为回退基线或科学负结果。\n\n待补证据：' + '；'.join(issues) + '。\n\n')
    if status is not None:
        body += '运行状态：' + _cell(status) + '。\n\n'
    body += _table(barriers, 0) + '\n' + _table(_scalars(summary.get('counts', {})), 0) + '\n'
    for name in SEALS:
        body += '### ' + name + '\n\n' + _table(_scalars(seals[name]), 4) + '\n'
    body += _design() + runtime
    docs, figures = [], []
    if complete:
        body += '## 全43规则H业务结果\n\nF1/准确率为百分比；CE/Brier为原值，越低越好；计数保留统计表的角色等权口径。\n\n'
        body += _table(_metrics(stats['pooled'])) + '\n'
        body += '## 九项预登记多权重比较\n\n' + _table(_contrasts(stats['primary'])) + '\n'
        body += ('10,000次、seed20261026，六业务分层共享30全局内容簇bootstrap。每次先为43个完整模型分别构造完整六类混淆矩阵，'
                 '合五折再算F1_U，对部署×遮蔽等权；REP三次/MIX八seed各自F1算完后才取均值形成contrast。'
                 '不合池不同模型混淆、不平均概率、不按访问选赢家。九项为一个名义95% Bonferroni家族，'
                 '各99.444444%双侧区间，分位点0.05/(2×9)及上补。区间条件于固定模型和八固定MIX，'
                 '不包含重训或长期方法选择不确定性；不以seed作独立样本、t检验或精确随机化p值。\n\n')
        body += '## 全seed分布、有限分配与PP→ID/REP/MIX/MARG\n\n' + _table(_metrics(stats['allseed_distribution'])) + '\n'
        body += _table(_metrics(stats['finite_assignment_summary'])) + '\n' + _table(_metrics(stats['progression'])) + '\n'
        body += ('逐seed范围及标准差仅描述固定八分配；REP/MIX均值是完整模型指标均值，不能当成一个可部署分类器。'
                 '新规则与PP/RR/S/L-P的补充比较不扩展确认性家族，也不替换ID主问题。\n\n')
        body += '## 部署、业务及相对S的C代价\n\n' + _table(_metrics(stats['deployment'])) + '\n'
        body += _table(_metrics(stats['business_U'])) + '\n' + _table(_costs(stats['costs'])) + '\n'
        body += ('C代价正数为相对S损失，总体≤1pp且各部署≤2pp是最终实践筛查；不作统计非劣效证明，不逐折删除模型。'
                 '保留最差部署、U正确数、CE/Brier、最大CE、错误置信度及C→U/U→C。\n\n')
        body += '## C/U错误流向及固定51对错误翻转\n\n' + _table(stats['crossings'], 0) + '\n'
        body += _table(stats['flip_summary'], 0) + '\n'
        body += ('51对＝每头ID对REP3/MIX8/MARG/PP/RR/S/L-P共16对，三头48对，再加三头MARG−PP。'
                 '每对1,440角色行，共73,440；不扩展43×42全有向比较。逐访问表只作为封存审计，报告只显示汇总。\n\n')
        body += '## 合法C恢复、判别与分布\n\n' + _table(diag['parents']) + '\n' + _table(diag['task']) + '\n'
        body += ('诊断及alpha/oracle详见[合法C诊断附件](assignment-alignment-diagnostics.md)。'
                 '全部为未平移M8；PP绝对诊断缺项为NA_no_scope_PP_shift，S没有同父误差，业务外没有task/CE/margin。\n\n')
        body += _interpretation(stats)
        body += '## 独立重放\n\n' + _table(_scalars(stats['verification'])) + '\n'
        try:
            figures = _figures(stats, doc)
        except ImportError:
            body += 'Matplotlib不可用；两个可选图记not_available，封存数值表完整保留。\n\n'
        if figures:
            body += '![全部43规则](figures/PAD1-all-43-rules.png)\n\n![九项比较](figures/PAD1-nine-assignment-contrasts.png)\n\n'
        appendices = [
            ('deployment-business-results.md', '# PAD1 部署、遮蔽及业务结果\n\n' + _table(_metrics(stats['summary']))
             + '\n## 逐类\n\n' + _table(_metrics(stats['classes'])) + '\n## 部署×业务\n\n'
             + _table(_metrics(stats['deployment_business'])) + '\n## 全业务（保留各C/U角色）\n\n'
             + _table(_metrics(stats['business'])) + '\n## 逐内容汇总\n\n' + _table(stats['content'])),
            ('confusion-and-error-flips.md', '# PAD1 六类混淆与51对错误翻转\n\n行真值、列预测；角色化计数不扩大独立样本。\n\n'
             + _table(stats['confusion'], 0) + '\n## C/U流向\n\n' + _table(stats['crossings'], 0)
             + '\n## 固定51对\n\n' + _table(stats['flip_summary'], 0)),
            ('assignment-alignment-diagnostics.md', _diagnostic_text(diag)),
            ('seed-distribution-and-progression.md', '# PAD1 固定分配与逐seed结果\n\n'
             + _table(_metrics(stats['allseed_distribution'])) + '\n' + _table(_metrics(stats['finite_assignment_summary']))
             + '\n' + _table(_metrics(stats['progression']))),
        ]
        for name, value in appendices:
            path = doc / name
            _write(path, value)
            docs.append(path)
    else:
        body += ('## H业务结果与统计\n\n所有固定模型、预测、评分、统计和合法C证据齐备前，'
                 '不发布部分H-F1、CE/Brier或区间，不以部分分数决定是否继续其他角色。\n\n')
        body += f"合法C聚合读回：{diag['completed_scopes']}/480 scope，{diag['roles']}/60角色。\n\n"
    body += ('## 结论范围与停止规则\n\n完整H是同批历史数据的内部验证；新随机化和共享bootstrap不消除30内容多轮研究选择。'
             '本轮仅适用于冻结q3/头/门控/频率、原PP、alpha=1和当前LR。'
             '不声称合法会话、完整分布恢复、真实LTI传递、信息论可逆、未见日期/配置或在线泛化。'
             '报告完成后不自动换seed、调alpha、重训g、扩专家/频率或另选有利分配。\n')
    names = ['complete-report.md', 'design-steps-results-analysis.md'] if complete else ['full-status-report.md']
    for name in names:
        path = doc / name
        _write(path, body)
        docs.append(path)
    receipt_path = out / 'full/reports' / ('complete.json' if complete else 'status.json')
    inputs = list(dict.fromkeys([*inputs, *stat_inputs, *diag['inputs'], *runtime_inputs,
                                *([summary_path] if _fs(summary_path).exists() else [])]))
    receipt = dict(passed=True, classification_complete=classification_complete,
        full_experiment_complete=complete, status='complete' if complete else 'partial', report=_display(doc / names[0]),
        new_training=False, CUDA_training=False, tensor_loads=0, raw_H_feature_reads=0, H_pre_reads=0,
        target_U_training_numeric_reads=0, diagnostic_scopes=diag['completed_scopes'], issues=issues,
        activity_seconds_at_report=activity, files={_display(path): _digest(path) for path in [*docs, *figures]},
        aggregate_inputs={_display(path): _digest(path) for path in inputs})
    _write(receipt_path, _dump(receipt))
    return dict(passed=True, classification_complete=classification_complete, full_experiment_complete=complete,
        status=receipt['status'], report=_display(doc / names[0]), receipt=_display(receipt_path),
        files=[_display(path) for path in [*docs, *figures]], issues=issues)


def generate(summary=None, status=None):
    """Write complete artifacts only when every fixed scientific seal passes."""
    return _generate(summary, status, OUT, DOC)


def synthetic_test():
    """Tiny retained workspace fixture; no TEMP, historical data, tensor or H."""
    mixed = {0: {'inner': {1: 'a', '2': 'b'}}, 'x': [None, {3: True}]}
    assert json.loads(_dump(mixed)) == {'0': {'inner': {'1': 'a', '2': 'b'}}, 'x': [None, {'3': True}]}
    assert 'inner' in _table([dict(nested=mixed)])
    assert _scalars({0: {1: 'ok'}}) == [dict(field='0.1', value='ok')]
    assert _same_terms(PRIMARY[0]['terms'], PRIMARY[0]['terms'])
    assert not _same_terms({next(iter(PRIMARY[0]['terms'])): 1}, PRIMARY[0]['terms'])
    contrast = _contrasts(dict(comparisons=[dict(name='x', terms={'a': 1, 'b': -1},
                            delta_F1_U=.01, CI_low=-.02, CI_high=.03)]))[0]
    assert contrast['delta_F1_U_pp'] == 1 and '不等于等效' in contrast['interpretation']
    assert _complete_evidence({}, {})
    registry = _table(_scalars(dict(endpoint_registry=[dict(model='no render')] * 2580)))
    assert '2580' in registry and 'no render' not in registry
    root = OUT / 'full/engineering' / ('report-synthetic-' + uuid.uuid4().hex)
    result = _generate(dict(counts=mixed), 'synthetic incomplete matrix', root / 'out', root / 'doc')
    assert result['status'] == 'partial' and result['full_experiment_complete'] is False
    assert _fs(root / 'doc/full-status-report.md').exists()
    assert not _fs(root / 'doc/complete-report.md').exists()
    receipt = _read(root / 'out/full/reports/status.json')
    assert receipt['tensor_loads'] == receipt['raw_H_feature_reads'] == receipt['H_pre_reads'] == 0
    path = root / 'aggregate.json'
    _write(path, '{}\n')
    seal = dict(files={_display(path): _digest(path)})
    assert _authority(seal, path)
    _write(path, '{"changed": true}\n')
    rejected = False
    try:
        _authority(seal, path)
    except RuntimeError:
        rejected = True
    assert rejected
    rejected_tensor = False
    try:
        _digest(root / 'unavailable.pt')
    except RuntimeError:
        rejected_tensor = True
    assert rejected_tensor
    return dict(passed=True, synthetic_only=True, workspace_fixture=_display(root), tests=12,
                actual_H_reads=0, tensor_loads=0, training=False, retained_fixture=True)


def run():
    return generate()


if __name__ == '__main__':
    print(_dump(generate()), end='')
