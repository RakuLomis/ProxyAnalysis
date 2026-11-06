"""DPA1 P0 and the fixed engineering pilot. Only training-side inputs are opened."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import math
import re
import time
import traceback

import common as c


PTV_FINAL = 'c3539dc472002219c4d0f8fde7eb02893df2a3775efd07b4a49edfc90be1eaf1'
PTV_P0 = 'b918ca36156ccd9fc0a63444c4276ef5699d37780d439ef162fa7c8df47ada7c'
PERMISSIONS = dict(actual_H_reads=0, actual_H_pre_reads=0, query_pre_reads=0,
                   target_U_training_numeric_reads=0, source_query_prediction_decodes=0,
                   source_query_label_decodes=0, new_LR_fits=0, new_kernel_fits=0,
                   new_M8_generations=0, new_model_inference=0)


def direct(parent, path, purpose):
    name = c.rel(path)
    c.require(name in parent['files'], 'direct producer membership ' + name)
    return c.auth_json(path, parent['files'][name], purpose)


def sources():
    """Authenticate registered metadata and seals, with no numeric predictions."""
    final_path = c.FULL / 'complete.json'
    final = c.auth_json(final_path, PTV_FINAL, 'accepted PTV1 complete anchor')
    c.require(final['completed'] and final['passed'] and final['roles'] == 360
              and final['logical_endpoints'] == 1440, 'complete PTV1 source experiment')
    p0_path = c.PTV / 'P0/complete.json'
    p0 = c.auth_json(p0_path, PTV_P0, 'accepted PTV1 original role registry seal')
    inventory = direct(p0, c.PTV / 'P0/inventory.json', 'exact PTV1 role and access metadata')
    model_path = c.FULL / 'models-complete.json'
    models = direct(final, model_path, 'PTV1 model barrier metadata')
    registry = direct(models, c.FULL / 'model-registry.json', 'PTV1 accepted model registry metadata')
    p_path = c.FULL / 'predictions-complete.json'
    pred = direct(final, p_path, 'PTV1 complete prediction barrier metadata')
    m_path = c.FULL / 'scored-inputs-complete.json'
    merged = direct(final, m_path, 'PTV1 closed scoring input metadata')
    report_path = c.FULL / 'statistics/complete.json'
    report = direct(final, report_path, 'PTV1 original statistics seal metadata')
    c.require(registry['passed'] and registry['logical_endpoint_count'] == 1440
              and len(registry['records']) == 1440 and registry['role_count'] == 360,
              'complete registered endpoint matrix')
    c.require(pred['new_prediction_rows'] == 23040 and pred['labels_read'] is False
              and pred['models_complete'] == c.descriptor(model_path) and merged['total_rows'] == 34560
              and merged['old_rows'] == 11520 and report['historical_exact_replay'],
              'closed PTV1 evaluation and exact historical replay')
    identity = c.FULL / 'statistics/scored-predictions.parquet'
    desc = dict(path=c.rel(identity), sha256=report['files'][c.rel(identity)])
    inputs = {key: c.descriptor(path) for key, path in (
        ('PTV1_final', final_path), ('PTV1_P0', p0_path), ('PTV1_models', model_path),
        ('PTV1_predictions', p_path), ('PTV1_scored_inputs', m_path), ('PTV1_statistics', report_path))}
    inputs['future_scored_archive'] = desc
    return inventory, registry, inputs


def forecast(rows, clock, phases):
    """Conservative estimate with measured and unmeasured items separate."""
    by_kind = {key: [r['wall_seconds'] for r in rows if r['is_historical_direction'] == key]
               for key in (True, False)}
    c.require({key: len(v) for key, v in by_kind.items()} == {True: 12, False: 24},
              'projection uses the fixed old12 and rotated24')
    component = {}
    for historical, remaining, label in ((True, 108, 'historical'), (False, 216, 'rotated')):
        values = sorted(by_kind[historical])
        component[label] = dict(remaining_roles=remaining, observed_roles=len(values),
            mean_seconds=sum(values)/len(values), maximum_seconds=max(values),
            p90_seconds=values[math.ceil(.9*len(values))-1],
            projected_conservative_seconds=remaining*2*max(values))
    work = sum(v['projected_conservative_seconds'] for v in component.values())
    i_o = sum(row['seconds'] for row in phases if row['phase'] in ('P0-provenance', 'P0-material-lineage'))
    core = next(row['seconds'] for row in phases if row['phase'] == 'synthetic-numeric-and-isolation')
    # Full scoring remains unmeasured. Its engineering, capability and closeout
    # costs are explicitly distinct from the role material timing.
    carry = dict(provenance_reauthentication_seconds=2*i_o, synthetic_replay_seconds=2*core,
                 full_scoring_report_and_integration_allowance_seconds=1200., closeout_reserve_seconds=c.RESERVE)
    conservative = work + sum(carry.values())
    accumulated = clock.activity()
    hard = max(2700., math.ceil((accumulated+conservative)/(.8*900.))*900.)
    return dict(available=True, full_round_authorized=False, observed=component, planned_overhead=carry,
                estimated_remaining_conservative_seconds=conservative,
                estimated_cumulative_conservative_seconds=accumulated+conservative,
                activity_charged_at_estimation_seconds=accumulated, recommended_hard_seconds=hard,
                recommended_forecast_gate_seconds=.8*hard, observed_new_LR=0, expected_new_LR=0,
                scoring_payload_time_measured=False, historical_branches_all_sampled=False)


def _time(value):
    sec = round(value)
    return f'{sec//3600} 小时 {(sec%3600)//60} 分 {sec%60} 秒'


def readback_states(attempt, fixed_ids, q3_names):
    states = c.read(attempt / 'state-registry.json')
    parents = c.read(attempt / 'q3-support-ledger.json')
    cells = c.read(attempt / 'q3-cells.json')
    by_state = {row['role_id']: row for row in states}
    c.require(len(states) == len(by_state) == 36 and set(by_state) == set(fixed_ids), 'readback exact fixed role IDs')
    unique_parents = {(row['role_id'], row['parent_token']) for row in parents}
    c.require(len(unique_parents) == len(parents) == 5184, 'readback unique authorized parents')
    totals = Counter(row['role_id'] for row in parents)
    c.require(totals == {sid: 144 for sid in fixed_ids}, 'readback exact parents per role')
    groups = defaultdict(list)
    for row in parents:
        inside = not any(row[name+suffix] for name in q3_names for suffix in ('_below', '_above'))
        c.require(inside == row['in_range'] and row['views_per_parent'] == 8, 'readback Q3 and view semantics')
        if row['is_U']:
            groups[row['role_id'], row['source_deployment'], row['class_id']].append(row)
    keys = {(row['role_id'], row['source_deployment'], row['class_id']) for row in cells}
    c.require(keys == set(groups) and len(keys) == len(cells) == 144, 'readback exact U cells')
    counts = defaultdict(list)
    for cell in cells:
        sid = cell['role_id']
        group = groups[sid, cell['source_deployment'], cell['class_id']]
        count = sum(row['in_range'] for row in group)
        c.require(len(group) == 12 and count == cell['in_range'] and count/12 == cell['coverage'],
                  'readback content-repeated support coverage')
        counts[sid].append(count)
    for sid, record in by_state.items():
        minimum = min(counts[sid])
        c.require(len(counts[sid]) == 4 and minimum == record['min_in_range']
                  and record['support_score'] == minimum/12 and record['gate_enabled'] == (minimum >= 6)
                  and record['candidate_arm'] == ('K11P' if minimum >= 6 else 'K00P'), 'readback exact gate')
    return dict(passed=True, roles=len(states), parents=len(parents), U_cells=len(cells),
                fixed_threshold=.5, recomputed_from_sealed_ledgers=True, real_outcomes_decoded=0)


def render(summary):
    out = ['# DPA1 P0 与固定工程先导', '',
           '状态为工程通过，完整轮等待预算合同。先导范围是 f0/i1 的 36 个角色。', '',
           '| 项目 | 实测 |', '| --- | --- |',
           f'| 历史角色 | {summary["counts"]["historical"]}/12 |',
           f'| 新增角色 | {summary["counts"]["rotated"]}/24 |',
           f'| 训练父访问 | {summary["counts"]["parents"]:,} |',
           f'| U 父访问 | {summary["counts"]["U_parents"]:,} |',
           f'| 固定规则选择 K11P 的角色 | {summary["counts"]["gate_enabled"]} |',
           f'| 固定规则选择 K00P 的角色 | {summary["counts"]["gate_disabled"]} |', '',
           '启用数衡量规则覆盖。策略开发反馈及确认结果的解码计数均为零。新增拟合、生成和推理计数均为零。', '',
           '## 工程与隔离验收', '',
           '封存了完整范围和仅新增方向范围的拆分。严格双留出按策略目标部署单列开发和确认角色。',
           '合成验收覆盖六类混淆矩阵、36 格与 24 格、两项主比较的共享内容抽样、全回退及非法身份拒绝。',
           '实际 H、H-pre、query-pre 和目标 U 训练数值的访问计数为零。', '',
           '| 阶段 | 秒 |', '| --- | ---: |']
    for p in summary['phases']:
        out.append(f'| {p["phase"]} | {p["seconds"]:.3f} |')
    f = summary['forecast']
    out += ['', '## 完整轮预算建议', '',
            f'保守预计剩余 {_time(f["estimated_remaining_conservative_seconds"])}，含先导累计预计 {_time(f["estimated_cumulative_conservative_seconds"])}。',
            f'建议累计硬上限 {_time(f["recommended_hard_seconds"])}，保守预计门 {_time(f["recommended_forecast_gate_seconds"])}。',
            '角色外推采用分组先导最大耗时的两倍。历史三类生产者的计时覆盖与缺口单列。真实评分、报告和集成使用事前预留。', '',
            '其余拆分、状态、父访问、工程证明和预算细项见本次封存。', '']
    return '\n'.join(out).encode('utf-8')


def run(name):
    attempt = c.OUT / 'pilot' / name
    clock = c.PilotClock(attempt)
    c.initialize(clock)
    c.ensure_directory(attempt.parent)
    c.fs(attempt).mkdir(exist_ok=False)
    c.immutable(attempt / 'start.json', dict(experiment='DPA1', mode='fixed-engineering-pilot',
        planned_roles=36, activity_anchor=c.ACTIVE_START, hard_seconds=c.PILOT_LIMIT,
        reserve_seconds=c.RESERVE, user_authorized_start=True, full_round_authorized=False,
        source_query_outcomes_allowed=False, plan=c.descriptor(c.PLAN)))
    rows = []
    try:
        import scopes
        with clock.phase('P0-provenance'):
            inventory, registry, ancestry = sources()
            scope_registry = scopes.build(inventory)
            c.immutable(attempt / 'scope-registry.json', scope_registry)
            scope_proof = scopes.audit(c.read(attempt / 'scope-registry.json'), inventory)
            c.immutable(attempt / 'scope-verification.json', scope_proof)
            c.immutable(attempt / 'PTV1-ancestry.json', ancestry)
        with clock.phase('P0-material-lineage'):
            import assets
            assets_proof = assets.stage(inventory, registry, attempt_dir=attempt)
            c.immutable(attempt / 'material-lineage.json', assets_proof)
            reader = assets.configure(assets_proof, scope_registry['pilot_ids'])
        source_files = [c.CODE / name for name in ('common.py', 'pilot.py', 'scopes.py', 'q3.py', 'assets.py', 'metrics.py')]
        code_dir = attempt / 'source-snapshot'
        snapshots = []
        for source in source_files:
            copied = code_dir / source.name
            c.atomic(copied, c.fs(source).read_bytes())
            c.require(c.sha(copied) == c.sha(source), 'exact frozen code snapshot')
            snapshots.append(copied)
        p0 = attempt / 'P0-complete.json'
        c.seal(p0, [attempt / name for name in ('start.json', 'scope-registry.json', 'scope-verification.json',
              'PTV1-ancestry.json', 'material-lineage.json')]+snapshots, experiment='DPA1',
              phase='P0', permissions=PERMISSIONS, source_query_outcomes_allowed=False)
        c.progress('DPA1-P0-complete', roles=360, pilot_roles=36, source_query_decodes=0)
        with clock.phase('synthetic-numeric-and-isolation'):
            import pandas
            import pyarrow
            import torch
            import metrics
            import q3
            c.require(torch.cuda.is_available(), 'CUDA64 statistics replay is available')
            torch.set_num_threads(1)
            synthetic = dict(scopes=scopes.engineering(), q3=q3.engineering(), metrics=metrics.engineering(inventory),
                             runtime=dict(pandas=pandas.__version__, arrow=pyarrow.__version__, torch=torch.__version__,
                                          CUDA=torch.version.cuda, gpu=torch.cuda.get_device_name(0)))
            c.immutable(attempt / 'engineering.json', synthetic)
        by_id = {r['id']: r for r in inventory['roles']}
        labels = inventory['inherited_metadata']['cfg']['content_labels']
        parents, cells = [], []
        with clock.phase('fixed36-training-state'):
            for sid in scope_registry['pilot_ids']:
                c.guard()
                tick = time.perf_counter()
                role = by_id[sid]
                data = reader.read(role)
                timing = time.perf_counter() - tick
                result = q3.build(role, content_labels=labels, **data)
                state = result['state']
                c.require(state['passed'] and state['role_id'] == sid and len(result['parents']) == 144
                          and len(result['cells']) == 4, 'fixed pilot parent and state certification')
                rows.append(dict(state, read_seconds=timing, wall_seconds=time.perf_counter()-tick))
                parents.extend(result['parents'])
                cells.extend(result['cells'])
                c.progress('DPA1-state-passed', role_id=sid, done=len(rows), total=36, seconds=rows[-1]['wall_seconds'])
        with clock.phase('training-state-seal'):
            c.require(len(rows)==36 and len(parents)==5184 and len(cells)==144, 'exact fixed36 ledgers')
            for name, value in [('state-registry.json', rows), ('q3-support-ledger.json', parents), ('q3-cells.json', cells)]:
                c.immutable(attempt / name, value)
            check = readback_states(attempt, scope_registry['pilot_ids'], q3.Q3_NAMES)
            c.immutable(attempt / 'state-readback.json', check)
            state_complete = attempt / 'state-complete.json'
            c.seal(state_complete, [attempt / name for name in ('state-registry.json', 'q3-support-ledger.json',
                   'q3-cells.json', 'state-readback.json', 'engineering.json', 'P0-complete.json')],
                   experiment='DPA1', phase='fixed36-states', permissions=PERMISSIONS)
            c.verify_receipt(state_complete)
        clock.closing = True
        stats = dict(historical=sum(row['is_historical_direction'] for row in rows),
                     rotated=sum(not row['is_historical_direction'] for row in rows),
                     parents=len(parents), U_parents=sum(row['is_U'] for row in parents),
                     gate_enabled=sum(row['gate_enabled'] for row in rows),
                     gate_disabled=sum(not row['gate_enabled'] for row in rows))
        c.require(stats['U_parents']==1728, 'fixed U parent support')
        estimate = forecast(rows, clock, clock.phases)
        summary = dict(passed=True, experiment='DPA1', phase='fixed-engineering-pilot', attempt=attempt.name,
                       counts=stats, phases=clock.phases, forecast=estimate, permissions=PERMISSIONS,
                       scope_proof=scope_proof, source_seals=ancestry, inherited_audit_gaps=inventory['known_audit_gaps'],
                       full_round_authorized=False)
        c.immutable(attempt / 'summary.json', summary)
        c.immutable(attempt / 'full-budget-forecast.json', estimate)
        doc = c.DOC / f'engineering-pilot-{attempt.name}-20261105.md'
        c.atomic(doc, render(summary))
        access = attempt / 'access-log.snapshot.jsonl'
        c.atomic(access, c.fs(c.OUT / 'access-log.jsonl').read_bytes())
        complete = attempt / 'complete.json'
        c.seal(complete, [state_complete, attempt / 'summary.json', attempt / 'full-budget-forecast.json', doc, access],
               experiment='DPA1', phase='fixed-engineering-pilot', fixed_roles=36,
               cumulative_activity_seconds=clock.activity(), full_round_authorized=False, permissions=PERMISSIONS)
        c.verify_receipt(complete)
        status = clock.checkpoint('engineering-pilot-completed')
        c.progress('DPA1-pilot-complete', **stats, activity_seconds=status['activity_seconds'],
                   report=c.descriptor(doc), complete=c.descriptor(complete))
        return True
    except BaseException as exc:
        clock.closing = True
        c.immutable(attempt / 'stop.json', dict(passed=False, phase=clock.stage, accepted_roles=len(rows),
            type=type(exc).__name__, reason=str(exc), traceback=traceback.format_exc(),
            cumulative_activity_seconds=clock.activity(), permissions=PERMISSIONS))
        clock.checkpoint('engineering-pilot-stopped')
        c.progress('DPA1-pilot-stopped', reason=str(exc), accepted_roles=len(rows))
        return False


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('attempt', nargs='?', default='p0-01')
    name = parser.parse_args().attempt
    c.require(re.fullmatch(r'p0-\d\d', name), 'canonical pilot attempt name')
    raise SystemExit(0 if run(name) else 1)
