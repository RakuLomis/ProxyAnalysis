"""Reproducible post hoc review of sealed PAD1 legal-C scalar diagnostics.

This separate namespace never imports the frozen experiment, torch, a model,
or a raw H/pre/U package.  It authenticates a completion/report/diagnostic
receipt chain, projects only named scalar columns, and writes new review
artifacts.  Results must not select samples, heads, alpha, or later training.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import os

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

VERSION = 'PAD1-posthoc-sealed-scalar-diagnostic-review-v1'
ARMS = ('PC-LIN', 'PC-LOCAL4', 'PC-FOURIER8')
PARENT_COLUMNS = ['role_id', 'scope_id', 'scope_kind', 'arm', 'held_group',
    'local_visit', 'content_id', 'baseline_kind', 'PP_absolute_status',
    'zero_cost_standard', 'ID_cost_standard', 'same_content_nonself_cost_standard',
    'cross_content_cost_standard', 'all_nonself_cost_standard', 'marginal_cost_standard',
    'ID_rank', 'ID_tied_candidates', 'error_energy', 'correction_energy',
    'inner_product', 'cosine', 'gain_MSE']
SOURCE_COLUMNS = ['role_id', 'scope_id', 'scope_kind', 'arm', 'held_group',
    'path', 'baseline_kind', 'parent_correspondence', 'CF_RMSE', 'centered_CF_RMSE',
    'standard_all_group_mean_RMSE', 'raw_all_group_mean_RMSE']
BRANCH_COLUMNS = ['arm', 'path', 'held_group', 'linear_squared_norm',
    'nonlinear_squared_norm', 'twice_cross_term', 'total_squared_norm']
TASK_COLUMNS = ['role_id', 'scope_id', 'scope_kind', 'arm', 'held_group',
    'recipient', 'donor', 'identity', 'baseline_kind', 'task_score_squared_sum',
    'parent_mean_CE', 'eight_view_mean_CE', 'truth_post_CE']
ZERO_COLUMNS = ['role_id', 'scope_id', 'scope_kind', 'arm', 'held_group',
    'local_visit', 'baseline_kind', 'zero_task_score_squared_sum',
    'zero_parent_mean_CE', 'zero_eight_view_mean_CE', 'truth_post_CE']


def require(condition, message):
    if not bool(condition):
        raise RuntimeError(message)


def clean(value):
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    if isinstance(value, np.generic):
        return clean(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def ratio(numerator, denominator):
    return None if float(denominator) == 0. else float(numerator / denominator)


def distribution(series):
    values = pd.to_numeric(series, errors='coerce').dropna()
    if len(values) == 0:
        return dict(records=0)
    return clean(dict(records=len(values), mean=values.mean(), median=values.median(),
        q05=values.quantile(.05), q95=values.quantile(.95), minimum=values.min(),
        maximum=values.max(), positive_records=int((values > 0).sum()),
        positive_fraction=float((values > 0).mean())))


def concentration(frame):
    """Top ceil(0.1*n) error-energy records, with explicit realized fraction.

    Aggregate kind/head sets have n=3840, so the top set is exactly 10%.
    Scope sets have n=16, so ceil selects 2 records (12.5%); this is labeled
    explicitly and is not reported as an exact scope decile.
    """
    ordered = frame.sort_values(['error_energy', 'role_id', 'scope_id', 'local_visit'],
        ascending=[False, True, True, True], kind='mergesort')
    count = max(1, math.ceil(.1 * len(ordered)))
    top, remainder = ordered.iloc[:count], ordered.iloc[count:]
    total_gain = float(ordered.gain_MSE.sum())
    boundary = float(top.error_energy.iloc[-1])
    return clean(dict(requested_fraction=.1, selection_rule='ceil(0.1*n); deterministic metadata tie break',
        selected_records=count, total_records=len(ordered), actual_fraction=count / len(ordered),
        boundary_error_energy=boundary,
        records_tied_at_boundary=int((ordered.error_energy == boundary).sum()),
        total_gain_sum=total_gain, selected_gain_sum=float(top.gain_MSE.sum()),
        selected_share_of_net_gain=ratio(float(top.gain_MSE.sum()), total_gain),
        selected_mean_gain=float(top.gain_MSE.mean()),
        remainder_mean_gain=None if len(remainder) == 0 else float(remainder.gain_MSE.mean()),
        gain_error_energy_correlation=ordered.gain_MSE.corr(ordered.error_energy)))


def parent_summary(frame):
    require(frame.scope_kind.nunique() == frame.arm.nunique() == 1,
            'Review parent summary requires one kind/head')
    kind = str(frame.scope_kind.iloc[0]); candidates = 4 if kind == 'content' else 16
    result = dict(scope_kind=kind, arm=str(frame.arm.iloc[0]), records=len(frame),
        baseline_kind='unshifted_M8', candidate_count=candidates,
        rank_uniform_scale_reference=(candidates + 1) / 2,
        rank_one_uniform_scale_reference=1. / candidates,
        rank_mean=float(frame.ID_rank.mean()), rank_one_records=int((frame.ID_rank == 1).sum()),
        rank_one_fraction=float((frame.ID_rank == 1).mean()),
        rank_last_records=int((frame.ID_rank == candidates).sum()),
        rank_last_fraction=float((frame.ID_rank == candidates).mean()),
        rank_reference_is_not_a_randomization_test=True,
        top_error_energy_records=concentration(frame))
    for column in ['zero_cost_standard', 'ID_cost_standard', 'same_content_nonself_cost_standard',
            'cross_content_cost_standard', 'all_nonself_cost_standard', 'marginal_cost_standard',
            'error_energy', 'correction_energy', 'inner_product', 'cosine', 'gain_MSE',
            'nonself_minus_ID_MSE', 'marginal_minus_ID_MSE']:
        result[column] = distribution(frame[column])
    return result


def oracle_summary(frame):
    available = frame[frame.oracle_status.eq('complete')]
    advantage = float(available.marginal_minus_ID_MSE.mean()) if len(available) else None
    gap = float(available.ID_minus_oracle_MSE.mean()) if len(available) else None
    return clean(dict(groups=len(frame), complete_groups=len(available),
        ID_minus_oracle_MSE=distribution(available.ID_minus_oracle_MSE),
        oracle_cost_MSE=distribution(available.oracle_cost_MSE),
        ID_optimal_within_1e_10_records=int((available.ID_minus_oracle_MSE <= 1e-10).sum()),
        ID_optimal_within_1e_10_fraction=None if not len(available) else float(
            (available.ID_minus_oracle_MSE <= 1e-10).mean()),
        ID_fraction_of_marginal_to_oracle_improvement=None if gap is None else ratio(advantage, advantage + gap),
        alpha_star_unrestricted=distribution(frame.alpha_star_unrestricted),
        score_only=True, training_or_H_upper_bound=False))


def run(root):
    root = Path(root).resolve()
    out = root / 'outputs/parent-assignment-alignment-20261026/run-01'
    destination = out / 'full/review'
    target = destination / 'diagnostic-review.json'
    require(not target.exists(), 'Refusing to overwrite an existing diagnostic review')
    source_hashes = {}

    def relative(path):
        return Path(path).resolve().relative_to(root).as_posix()

    def digest(path):
        require(Path(path).suffix in {'.json', '.parquet', '.md', '.py'},
                'Review can read only named scalar/metadata/source files')
        h = hashlib.sha256()
        with Path(path).open('rb') as handle:
            for part in iter(lambda: handle.read(1024 * 1024), b''):
                h.update(part)
        return h.hexdigest()

    def json_read(path, expected=None):
        actual = digest(path)
        require(expected is None or actual == expected, 'Review JSON source SHA mismatch: ' + relative(path))
        source_hashes[relative(path)] = actual
        return json.loads(Path(path).read_text(encoding='utf-8-sig'))

    def member(receipt, path):
        key = relative(path)
        require(key in receipt.get('files', {}), 'Review source is not producer sealed: ' + key)
        actual = digest(path)
        require(actual == receipt['files'][key], 'Review table/member SHA mismatch: ' + key)
        source_hashes[key] = actual
        return actual

    def table_read(receipt, path, columns):
        member(receipt, path)
        return pq.read_table(path, columns=columns).to_pandas()

    completion = json_read(out / 'full/completion.json')
    require(completion.get('passed') is True and completion.get('diagnostic_scopes') == 480
            and completion.get('probe_scopes') == 240, 'Review requires completed PAD1 scope')
    report = json_read(root / completion['report_receipt'], completion['report_receipt_sha256'])
    require(report.get('passed') is True and report.get('full_experiment_complete') is True,
            'Review requires accepted complete report')
    document = root / 'docs/parent-assignment-alignment/assignment-alignment-diagnostics.md'
    member(report, document)
    global_path = out / 'full/diagnostics-complete.json'
    global_key = relative(global_path)
    require(global_key in report['aggregate_inputs'], 'Report must authenticate the global diagnostic seal')
    global_receipt = json_read(global_path, report['aggregate_inputs'][global_key])
    require(global_receipt.get('passed') is True and global_receipt.get('roles') == 60
            and global_receipt.get('scopes') == 480 and global_receipt.get('content') == 240
            and global_receipt.get('business') == 240 and global_receipt.get('parent_cost_rows') == 230400
            and global_receipt.get('task_cost_rows') == 46080, 'Review exact global diagnostic counts')
    markers = sorted(root / key for key in global_receipt['files'] if key.endswith('/complete.json')
        and (root / key).resolve().is_relative_to((out / 'diagnostics').resolve()))
    require(len(markers) == 480, 'Review requires all 480 legal-C scope seals')
    parents, groups, source, branches, tasks, zeros = [], [], [], [], [], []
    scope_sources = {}
    for marker in markers:
        member(global_receipt, marker)
        receipt = json_read(marker)
        require(receipt.get('passed') is True
                and receipt.get('version') == 'PAD1-frozen-legal-C-diagnostics-v1',
                'Review accepted immutable scope diagnostic version')
        summary_path = marker.parent / 'summary.json'
        member(global_receipt, summary_path); member(receipt, summary_path)
        summary = json_read(summary_path)
        rid, sid, kind = summary['role_id'], summary['scope_id'], summary['scope_kind']
        require(receipt['role_id'] == rid and receipt['scope_id'] == sid
                and summary['baseline_kind'] == 'unshifted_M8'
                and summary['PP_absolute_status'] == 'NA_no_scope_PP_shift', 'Review baseline/scope identity')
        prediction_path = marker.parent / 'predictions-complete.json'
        member(receipt, prediction_path)
        prediction = json_read(prediction_path)
        require(prediction['role_id'] == rid and prediction['scope_id'] == sid
                and prediction.get('held_target_post_consumed') is False,
                'Review verifies inherited prediction-before-truth barrier')
        used = [relative(marker), relative(summary_path), relative(prediction_path)]
        def frame(name, columns):
            path = marker.parent / name
            value = table_read(receipt, path, columns); used.append(relative(path))
            if 'role_id' in value:
                require(set(value.role_id) == {rid} and set(value.scope_id) == {sid},
                        'Review table role/scope ownership')
            if 'baseline_kind' in value:
                require(set(value.baseline_kind) == {'unshifted_M8'}, 'Review exact raw M8 baseline')
            return value
        p = frame('target-parent-summary.parquet', PARENT_COLUMNS)
        require(len(p) == 48 and set(p.arm) == set(ARMS)
                and not p.duplicated(['arm', 'local_visit']).any(), 'Review exact three-head/16-parent records')
        p['nonself_minus_ID_MSE'] = p.all_nonself_cost_standard - p.ID_cost_standard
        p['marginal_minus_ID_MSE'] = p.marginal_cost_standard - p.ID_cost_standard
        require(np.max(np.abs(p.gain_MSE - (p.zero_cost_standard - p.ID_cost_standard))) <= 1e-10,
                'Review parent gain scalar replay')
        parents.append(p)
        s = frame('source-distribution-diagnostics.parquet', SOURCE_COLUMNS)
        require(set(s.path) == {'S'} and not s.parent_correspondence.any(),
                'Review S has no same-parent truth')
        source.append(s)
        b = frame('head-activity.parquet', BRANCH_COLUMNS)
        b['role_id'], b['scope_id'], b['scope_kind'] = rid, sid, kind
        require(np.max(np.abs(b.linear_squared_norm + b.nonlinear_squared_norm
                    + b.twice_cross_term - b.total_squared_norm)) <= 1e-8,
                'Review frozen own-head branch energy identity')
        branches.append(b)
        audit_path = marker.parent / 'alignment-audits.json'
        member(receipt, audit_path); audits = json_read(audit_path); used.append(relative(audit_path))
        require(audits.get('passed') is True, 'Review accepted assignment algebra audits')
        for g in audits['groups']:
            selected = p[p.arm.eq(g['arm']) & p.held_group.eq(g['held_group'])]
            require(len(selected) == (4 if kind == 'content' else 16), 'Review exact donor group size')
            oracle = g.get('oracle', {})
            groups.append(dict(role_id=rid, scope_id=sid, scope_kind=kind, arm=g['arm'],
                held_group=g['held_group'], parent_records=len(selected),
                nonself_minus_ID_MSE=float(selected.nonself_minus_ID_MSE.mean()),
                marginal_minus_ID_MSE=float(selected.marginal_minus_ID_MSE.mean()),
                gain_MSE=float(selected.gain_MSE.mean()), oracle_status=oracle.get('status', 'not_run'),
                ID_minus_oracle_MSE=oracle.get('ID_minus_oracle_MSE'), oracle_cost_MSE=oracle.get('cost_MSE'),
                alpha_star_unrestricted=g.get('alpha_star_unrestricted')))
        if kind == 'content':
            t = frame('target-task-costs.parquet', TASK_COLUMNS)
            z = frame('target-task-parent-summary.parquet', ZERO_COLUMNS)
            require(len(t) == 192 and len(z) == 48, 'Review complete legal content probe scalars')
            tasks.append(t); zeros.append(z)
        scope_sources[sid] = {path: source_hashes[path] for path in used}
    p = pd.concat(parents, ignore_index=True); g = pd.DataFrame(groups)
    s = pd.concat(source, ignore_index=True); b = pd.concat(branches, ignore_index=True)
    t = pd.concat(tasks, ignore_index=True); z = pd.concat(zeros, ignore_index=True)
    require(len(p) == 23040 and len(g) == 3600 and len(t) == 46080
            and p.scope_id.nunique() == 480, 'Review full scalar record coverage')
    aggregate, per_scope = [], []
    for (kind, arm), subset in p.groupby(['scope_kind', 'arm'], sort=True):
        record = parent_summary(subset)
        group = g[g.scope_kind.eq(kind) & g.arm.eq(arm)]
        record['group_gain_MSE'] = distribution(group.gain_MSE)
        record['group_nonself_minus_ID_MSE'] = distribution(group.nonself_minus_ID_MSE)
        record['oracle'] = oracle_summary(group)
        aggregate.append(record)
    for (rid, sid, arm), subset in p.groupby(['role_id', 'scope_id', 'arm'], sort=True):
        record = parent_summary(subset)
        record.update(role_id=rid, scope_id=sid, source_hashes=scope_sources[sid])
        group = g[g.scope_id.eq(sid) & g.arm.eq(arm)]
        record['group_gain_MSE'] = distribution(group.gain_MSE)
        record['group_nonself_minus_ID_MSE'] = distribution(group.nonself_minus_ID_MSE)
        record['oracle'] = oracle_summary(group)
        per_scope.append(record)
    task_summary = []
    for arm, subset in t.groupby('arm', sort=True):
        zero = z[z.arm.eq(arm)]
        for identity, selected in subset.groupby('identity'):
            task_summary.append(dict(arm=arm, assignment='ID' if identity else 'nonself',
                records=len(selected), **{column: float(selected[column].mean()) for column in
                    ['task_score_squared_sum', 'parent_mean_CE', 'eight_view_mean_CE', 'truth_post_CE']}))
        task_summary.append(dict(arm=arm, assignment='ZERO', records=len(zero),
            task_score_squared_sum=float(zero.zero_task_score_squared_sum.mean()),
            parent_mean_CE=float(zero.zero_parent_mean_CE.mean()),
            eight_view_mean_CE=float(zero.zero_eight_view_mean_CE.mean()),
            truth_post_CE=float(zero.truth_post_CE.mean())))
    source_summary = s.groupby(['scope_kind', 'arm'], sort=True)[
        ['CF_RMSE', 'centered_CF_RMSE', 'standard_all_group_mean_RMSE', 'raw_all_group_mean_RMSE']].mean().reset_index()
    branch_summary = b.groupby(['scope_kind', 'arm', 'path'], sort=True)[
        ['linear_squared_norm', 'nonlinear_squared_norm', 'twice_cross_term', 'total_squared_norm']].mean().reset_index()
    branch_summary['nonlinear_direct_fraction_of_total'] = branch_summary.nonlinear_squared_norm / branch_summary.total_squared_norm
    branch_summary['cross_fraction_of_total'] = branch_summary.twice_cross_term / branch_summary.total_squared_norm
    script_path = Path(__file__).resolve(); source_hashes[relative(script_path)] = digest(script_path)
    result = clean(dict(passed=True, version=VERSION, baseline_kind='unshifted_M8',
        analysis_status='post_hoc_descriptive; no new confirmatory interval or independent sample',
        prohibited_feedback='Do not write results back to sample/head/alpha/seed selection, fitting, or H method choice',
        PP_absolute_status='NA_no_scope_PP_shift', raw_H_reads=0, target_U_numeric_reads=0,
        tensor_loads=0, model_loads=0, new_fits=0,
        counts=dict(scopes=480, content_scopes=240, business_scopes=240, parent_records=23040,
                    group_records=3600, task_cost_records=46080, per_scope_head_summaries=len(per_scope)),
        weighting='equal parent records; scopes have 16 parents, content scopes have four equal groups',
        interpretation_cautions=[
            'Repeated role/scope parent records are not independent visits or new content.',
            'Individual raw-M8 ranks/gains/concentration depend on the missing PP scope shift.',
            'Complete-bijection and marginal squared-cost contrasts are invariant to a common group translation.',
            'Rank scale references are descriptive and are not exchangeability tests.',
            'Oracle is score-only for the fixed candidate set, not a deployment or H bound.',
            'Signed average margins are constrained by group-centered d; task squared cost and CE remain separate.',
            'This review reads PAD1 S distribution summaries, not any S same-parent target.'],
        aggregate_parent_and_oracle=aggregate, per_scope_head=per_scope,
        task_score_and_CE=task_summary, source_distribution=source_summary.to_dict('records'),
        branch_energy=branch_summary.to_dict('records'), source_hashes=source_hashes))
    destination.mkdir(parents=True, exist_ok=True)
    require(destination.resolve().is_relative_to((out / 'full/review').resolve()), 'Review writes only the new review directory')
    group_path = destination / 'diagnostic-group-review.parquet'
    require(not group_path.exists(), 'Refusing to overwrite existing group review')
    g.to_parquet(group_path, index=False)
    result['output_hashes'] = {relative(group_path): digest(group_path)}
    temporary = target.with_suffix('.json.tmp')
    with temporary.open('w', encoding='utf-8', newline='\n') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        handle.write('\n'); handle.flush(); os.fsync(handle.fileno())
    os.replace(temporary, target)
    return dict(passed=True, output=relative(target), sha256=digest(target),
        source_files=len(source_hashes), per_scope_head_summaries=len(per_scope),
        group_records=len(g), tensor_loads=0, model_loads=0, new_fits=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    options = parser.parse_args()
    print(json.dumps(run(options.root), ensure_ascii=False, sort_keys=True))
