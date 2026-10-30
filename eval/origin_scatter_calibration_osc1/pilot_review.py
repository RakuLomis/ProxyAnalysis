"""Read-only OSC1 corrected-pilot review, using owned sealed derivatives.

Run only after P2-RR1 closure. The caller must use a separate review access log
and activity ledger so that this review cannot mutate a previously sealed log.
No model tensors, kernels, generator inputs, query values or labels are opened.
"""
from __future__ import annotations

import hashlib
import json
import math
import time

import numpy as np
import pandas as pd

VERSION = 'OSC1-corrected-pilot-owned-review-v1'


def _owned(path, common):
    path = common.fs(path).resolve()
    common.require(path.is_relative_to(common.fs(common.OUT).resolve()),
                   'OSC1 pilot review only owns current-run derivatives')
    return path


def _read(path, common, purpose):
    common.guard()
    path = _owned(path, common)
    value = common.read(path)
    common.audit_read(operation='owned_metadata_read', numerical=False, accepted=True,
                      path=common.rel(path), sha256=common.sha(path), purpose=purpose)
    return value


def _member(receipt, path, common, purpose, parquet=False):
    path = _owned(path, common)
    name = common.rel(path)
    common.require(name in receipt['files'], 'OSC1 review direct-member receipt: ' + name)
    common.checked(path, receipt['files'][name], purpose)
    common.audit_read(operation='owned_derived_table_read' if parquet else 'owned_metadata_read',
                      numerical=parquet, accepted=True, path=name,
                      sha256=receipt['files'][name], purpose=purpose)
    return pd.read_parquet(path) if parquet else common.read(path)


def _json_records(frame):
    # JSON serialization makes pandas/NumPy missing values explicit nulls.
    return json.loads(frame.to_json(orient='records', double_precision=15))


def _finite(value):
    if value is None or isinstance(value, (str, bool)):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _audit_fields(record):
    keys = ('max_gradient', 'raw_max_gradient', 'objective_replay_error', 'gradient_replay_error',
            'independent_objective_error', 'independent_gradient_error',
            'independent_autograd_objective_error', 'independent_autograd_gradient_error')
    return {key: _finite(record.get(key)) for key in keys}


def run(cfg, common):
    """Produce corrected-12 training/policy/geometry/solver tables; no execution."""
    common.guard()
    started = time.perf_counter()
    root = common.OUT
    output = root / 'post-pilot-review/diagnostics'
    marker = output / 'complete.json'
    corrected_path = root / 'P2-RR1-complete.json'
    common.require(common.fs(corrected_path).is_file(), 'OSC1 review requires completed corrected P2-RR1')
    accepted = common.sealed(corrected_path)
    common.require(accepted['passed'] and accepted['pilot_tasks'] == 12
                   and accepted['full_authorized'] is False, 'OSC1 corrected pilot acceptance only')
    common.audit_read(operation='owned_metadata_read', numerical=False, accepted=True,
                      path=common.rel(corrected_path), sha256=common.sha(corrected_path),
                      purpose='OSC1 corrected P2-RR1 authority')
    recovery_path = root / 'engineering/pilot-selection-recovery.json'
    recovery = _read(recovery_path, common, 'OSC1 fixed pilot membership correction')
    common.checked(root / 'contract.json', recovery['original_contract_sha256'], 'OSC1 preserved contract identity')
    common.checked(common.ROOT / recovery['execution_manifest'], recovery['execution_manifest_sha256'],
                   'OSC1 corrected execution source manifest')
    expected = [t for t in cfg['source_tasks'] if int(t['outer']) == 0 and int(t['inner_index']) == 0]
    ids = [t['id'] for t in expected]
    common.require(len(ids) == len(set(ids)) == 12 and set(ids) == set(recovery['pilot_source_ids'])
                   and len({(t['role_target'], str(t['group'])) for t in expected}) == 12
                   and recovery['original_acceptance_invalid_for_OSC1_pilot_membership'],
                   'OSC1 fixed f0-inner0-four-roles-three-masks membership')
    timing = _member(accepted, root / 'pilot-RR1-task-timing.parquet', common,
                     'OSC1 corrected twelve completed timings', parquet=True)
    common.require(len(timing) == 12 and set(timing.source_task_id) == set(ids),
                   'OSC1 corrected receipt timing members match fixed tasks')
    inputs = dict(corrected_acceptance_sha256=common.sha(corrected_path),
                  recovery_sha256=common.sha(recovery_path), fixed_task_ids=sorted(ids),
                  code_sha256=common.sha(__file__))
    if common.fs(marker).exists():
        previous = common.sealed(marker)
        common.require(previous['version'] == VERSION and previous['inputs'] == inputs,
                       'OSC1 immutable review input identity')
        return _member(previous, output / 'summary.json', common, 'OSC1 existing review summary')

    p0 = _read(root / 'P0/origin-training-moments-complete.json', common, 'OSC1 owned P0 ledger receipt')
    moments = _member(p0, root / 'P0/origin-training-moments.parquet', common,
                      'OSC1 owned original-coordinate training ledger', parquet=True)
    selected = moments.loc[moments.source_task_id.isin(ids) & moments.scope.eq('U')].copy()
    common.require(len(selected) == 12*4*2*4 and selected.source_task_id.nunique() == 12,
                   'OSC1 complete corrected-pilot U training moment cells')
    keys = ['source_task_id', 'class_id', 'block']
    rr = selected.loc[selected.material.eq('RR'), keys + ['T_T', 'T_B', 'T_W']].rename(
        columns={'T_T':'RR_T_T', 'T_B':'RR_T_B', 'T_W':'RR_T_W'})
    ratios = selected.loc[selected.material.isin(['SRC-RP0', 'SRC-RG0'])].merge(
        rr, on=keys, how='left', validate='many_to_one')
    ratios['total_trace_ratio_RR'] = np.nan
    nonzero = ratios.RR_T_T > 1e-12*np.maximum(1., ratios.RR_T_T.abs())
    ratios.loc[nonzero, 'total_trace_ratio_RR'] = ratios.loc[nonzero, 'T_T'] / ratios.loc[nonzero, 'RR_T_T']
    macro = selected.groupby(['material','block'], as_index=False).agg(
        cells=('source_task_id','size'), tasks=('source_task_id','nunique'),
        total_trace_mean=('T_T','mean'), between_trace_mean=('T_B','mean'),
        within_trace_mean=('T_W','mean'), within_fraction_macro=('rho_W','mean'),
        mean_RR_RMS=('mean_RR_RMS','mean'), mean_RR_distance_squared=('mean_RR_distance_squared','mean'))
    totals = selected.groupby(['material','block'], as_index=False)[['T_T','T_W']].sum()
    totals['within_fraction_trace_weighted'] = np.where(totals.T_T > 1e-12, totals.T_W/totals.T_T, np.nan)
    macro = macro.merge(totals[['material','block','within_fraction_trace_weighted']],
                        on=['material','block'], validate='one_to_one')
    ratio_macro = ratios.groupby(['material','block'], as_index=False).agg(
        ratio_to_RR_macro=('total_trace_ratio_RR','mean'),
        ratio_to_RR_min=('total_trace_ratio_RR','min'), ratio_to_RR_max=('total_trace_ratio_RR','max'))

    policy_rows = []; geometry_frames = []; endpoint_rows = []
    source_receipts = []
    for task in expected:
        common.guard()
        tid = task['id']
        identity = dict(source_task_id=tid, role_target=task['role_target'],
                        query_deployment=task['query_deployment'], group=task['group'])
        cal_dir = root / 'calibration' / hashlib.sha256(tid.encode()).hexdigest()[:20]
        cal_marker = cal_dir / 'complete.json'
        cal_done = common.sealed(cal_marker)
        common.require(cal_done['passed'] and cal_done['task_id'] == tid,
                       'OSC1 owned C policy scope')
        policies = _member(cal_done, cal_dir / 'policy.json', common, 'OSC1 corrected-pilot C-only coefficients')
        for kind in ('P','G'):
            value = policies[kind].get('policy', policies[kind])
            policy_rows.append(dict(identity, kind=kind, **value))
        mat_dir = root / 'materials' / tid
        mat_done = _read(mat_dir / 'complete.json', common, 'OSC1 owned transformed material receipt')
        common.require(mat_done['passed'] and mat_done['source_task_id'] == tid
                       and mat_done['C_rows_unchanged'] and mat_done['labels_and_mass_unchanged'],
                       'OSC1 geometry original training contract')
        geometry = _member(mat_done, mat_dir / 'geometry.parquet', common,
                           'OSC1 corrected-pilot frozen BW/TC geometry', parquet=True)
        common.require(len(geometry) == 12 and set(geometry.source_task_id) == {tid},
                       'OSC1 complete two-business two-material three-design geometry')
        geometry_frames.append(geometry)
        model_dir = root / 'models' / tid
        model_done = _read(model_dir / 'complete.json', common, 'OSC1 owned model-task receipt')
        common.require(model_done['passed'] and model_done['source_task_id'] == tid and model_done['models'] == 32,
                       'OSC1 corrected-pilot thirty-two accepted endpoints')
        registry = _member(model_done, model_dir / 'registry.json', common, 'OSC1 owned model registry')['endpoints']
        replay = _member(model_done, model_dir / 'reference-replay.parquet', common,
                         'OSC1 owned independent old-reference replay', parquet=True)
        common.require(len(registry) == 32 and len(replay) == 16, 'OSC1 full new and old endpoint inventories')
        lookup = {(r['material'],r['rule'],int(r['seed'])):r for r in replay.to_dict('records')}
        for endpoint in registry:
            row = dict(identity, endpoint_id=endpoint['endpoint_id'], material=endpoint['material'],
                       design=endpoint['design'], rule=endpoint['rule'], seed=int(endpoint['seed']),
                       logical_new_design=endpoint['design'] in ('BW','TC'),
                       new_fit=bool(endpoint.get('new_fit')), accepted=bool(endpoint['accepted']))
            opt = endpoint['optimizer']
            if endpoint['design'] == 'O':
                audit = lookup[(endpoint['material'],endpoint['rule'],int(endpoint['seed']))]
                row['audit_source'] = 'owned-independent-reference-replay'
            else:
                side = _member(model_done, common.ROOT / endpoint['metadata_path'], common,
                               'OSC1 owned new-design endpoint numerical sidecar')
                common.require(common.sha(common.ROOT / endpoint['metadata_path']) == endpoint['metadata_sha256'],
                               'OSC1 registry-sidecar direct SHA')
                audit = side['independent_replay']
                row['audit_source'] = 'owned-endpoint-independent-replay'
            row.update(_audit_fields(audit))
            row['optimizer_max_gradient'] = _finite(opt.get('max_gradient'))
            row['optimizer_objective_replay_error'] = _finite(opt.get('objective_replay_error'))
            row['optimizer_gradient_replay_error'] = _finite(opt.get('gradient_replay_error'))
            common.require(row['accepted'] and row['max_gradient'] is not None and row['max_gradient'] <= 1e-5,
                           'OSC1 preserved original-coordinate stationary gate')
            replay_values = [value for key,value in row.items() if 'error' in key and value is not None]
            common.require(all(0. <= value < 1e-10 for value in replay_values),
                           'OSC1 preserved numerical replay gates')
            endpoint_rows.append(row)
        source_receipts.extend([cal_marker, mat_dir/'complete.json', model_dir/'complete.json'])
    policy = pd.DataFrame(policy_rows)
    policy_summary_rows = []
    for (deployment, kind), part in policy.groupby(['query_deployment','kind'], sort=True):
        policy_summary_rows.append(dict(query_deployment=deployment,kind=kind,tasks=len(part),
            alpha_B_mean=float(part.alpha_B.mean()),alpha_B_min=float(part.alpha_B.min()),alpha_B_max=float(part.alpha_B.max()),
            alpha_W_mean=float(part.alpha_W.mean()),alpha_W_min=float(part.alpha_W.min()),alpha_W_max=float(part.alpha_W.max()),
            alpha_B_zero=int(part.alpha_B.eq(0).sum()),alpha_W_zero=int(part.alpha_W.eq(0).sum()),
            identity=int(part.identity.sum()),expansion_not_tested=int(part.expansion_not_tested.sum()),
            B_C_mean=float(part.B_C.mean()),W_C_mean=float(part.W_C.mean()),R_C_mean=float(part.R_C.mean()),
            policy_trace_error_max=float(part.policy_trace_error.max()),
            branch_counts=json.dumps(part.branch.value_counts().to_dict(),sort_keys=True)))
    policy_by_deployment = pd.DataFrame(policy_summary_rows)
    geometry = pd.concat(geometry_frames, ignore_index=True)
    errors = pd.json_normalize(geometry.errors).rename(columns=lambda x:'geometry_' + x + '_error')
    geometry = pd.concat([geometry.drop(columns=['errors']), errors], axis=1)
    geom_keys = ['source_task_id','material','class_id']
    pairs = geometry.loc[geometry.design.eq('BW'), geom_keys + ['T_T','mean_square_norm']].merge(
        geometry.loc[geometry.design.eq('TC'), geom_keys + ['T_T','mean_square_norm']],
        on=geom_keys, validate='one_to_one', suffixes=('_BW','_TC'))
    pairs['BW_TC_trace_error'] = (pairs.T_T_BW-pairs.T_T_TC).abs()
    pairs['BW_TC_mean_square_norm_error'] = (pairs.mean_square_norm_BW-pairs.mean_square_norm_TC).abs()
    geometry_summary = geometry.groupby(['material','design'],as_index=False).agg(
        cells=('source_task_id','size'),mean_error_max=('geometry_mean_error','max'),
        between_covariance_error_max=('geometry_between_error','max'),
        within_covariance_error_max=('geometry_within_error','max'),
        total_trace_mean=('T_T','mean'),between_trace_mean=('T_B','mean'),within_trace_mean=('T_W','mean'))
    endpoints = pd.DataFrame(endpoint_rows)
    common.require(len(endpoints) == 384 and endpoints.endpoint_id.nunique() == 384
                   and int(endpoints.logical_new_design.sum()) == 192,
                   'OSC1 corrected pilot 192 old and 192 new-design endpoints')
    error_columns = [c for c in endpoints if c.endswith('error')]
    endpoint_summary = endpoints.groupby(['logical_new_design','rule'],as_index=False).agg(
        endpoints=('endpoint_id','size'),actual_new_fits=('new_fit','sum'),
        max_original_coordinate_gradient=('max_gradient','max'),
        max_optimizer_gradient=('optimizer_max_gradient','max'))
    outputs = {'training-origin-U-cells':selected,'training-origin-U-summary':macro,
               'generated-vs-RR-matched-cells':ratios,'generated-vs-RR-ratio-summary':ratio_macro,
               'policy-endpoints':policy,'policy-by-deployment':policy_by_deployment,
               'geometry-cells':geometry,'geometry-summary':geometry_summary,
               'BW-TC-matched-trace':pairs,'endpoint-numerical-cells':endpoints,
               'endpoint-numerical-summary':endpoint_summary}
    paths = []
    for name, frame in outputs.items():
        common.guard()
        path = output / (name + '.parquet')
        common.save_frame(frame, path);paths.append(path)
    summary = dict(passed=True,version=VERSION,inputs=inputs,corrected_pilot_tasks=12,
        endpoint_count=384,old_logical_endpoints=192,new_design_logical_endpoints=192,
        actual_new_fits=int(endpoints.new_fit.sum()),training_U_moment_cells=len(selected),
        policy_endpoints=len(policy),geometry_cells=len(geometry),
        original_coordinate_gradient_max=float(endpoints.max_gradient.max()),
        replay_error_maxima={key:float(endpoints[key].max()) for key in error_columns if endpoints[key].notna().any()},
        BW_TC_trace_error_max=float(pairs.BW_TC_trace_error.max()),
        BW_TC_mean_square_norm_error_max=float(pairs.BW_TC_mean_square_norm_error.max()),
        origin_U_summary=_json_records(macro),generated_RR_ratios=_json_records(ratio_macro),
        policies_by_deployment=_json_records(policy_by_deployment),geometry_summary=_json_records(geometry_summary),
        tables={name:common.rel(output/(name+'.parquet')) for name in outputs},
        no_training=True,no_model_tensor_reads=True,no_kernel_tensor_reads=True,
        no_query_reads=True,actual_H_reads=0,target_U_training_numeric_reads=0,
        seconds=time.perf_counter()-started,legacy_initial_pilot_membership_preserved=True,
        old_endpoint_checks='owned independent-replay table; no historical sidecar/tensor reopened')
    summary_path = output / 'summary.json'
    common.write(summary_path, summary)
    common.seal(marker, paths + [summary_path, corrected_path, recovery_path] + source_receipts,
                passed=True,version=VERSION,inputs=inputs,no_training=True,no_query_reads=True,
                no_tensor_reads=True,seconds=time.perf_counter()-started)
    return summary
