"""HTG1 outer continuation after all twenty META policies are sealed."""

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys
import time
import traceback

from . import meta_run, run


c = run.c


def wait_for_meta(meta, hard_seconds, wait):
    started = time.monotonic()
    while not c.fs(meta/'complete.json').exists():
        c.require(not c.fs(meta/'stop.json').exists(), 'HTG1 META stopped before policy seal')
        c.require(wait and time.monotonic()-started < hard_seconds, 'HTG1 all META policies required before P3')
        time.sleep(20)
    desc = c.descriptor(meta/'complete.json')
    seal = c.verify_receipt(meta/'complete.json')
    c.require(seal['experiment'] == 'HTG1' and seal['stage'] == 'HTG1-meta-policies-complete'
              and seal['outer_training_authorized'] and seal['actual_H_reads'] == 0 and seal['groups'] == 20
              and seal['hard_seconds'] == hard_seconds, 'HTG1 exact sealed P2 continuation authority')
    return desc, seal


def _project_remaining(role_rows, prior_outer):
    closeout = 1200
    prior_physical = 60
    prior_role = (prior_outer-closeout-12*prior_physical)/60
    c.require(prior_role > 0, 'HTG1 positive pre-registered outer fit allowance')
    role_seconds = [sum(row['timings'][key] for key in ('C16', 'material', 'heads')) for row in role_rows]
    physical_seconds = [row['timings']['physical'] for row in role_rows if row['physical'] is not None]
    return (60-len(role_rows))*max([prior_role, *role_seconds]) + \
        (12-len(physical_seconds))*max([prior_physical, *physical_seconds]) + closeout


def _report(attempt, policy_path, result):
    evaluation = result['evaluation']
    score = evaluation['summary']
    summary = c.auth_json(c.ROOT/c.canonical(score['path']), score['sha256'], 'HTG1 report scores')
    policies = c.read(policy_path)
    lines = [
        '# HTG1 完整实验结果', '',
        '## 设计与执行', '',
        'HOA1 的条件中心、宽度和谱基保持冻结。Phys 用独立 C9→C3 的硬输出能量评分拟合三状态概率。'
        'Task 从各自 Phys 出发，用合法 META query-post 上充分拟合六分类 LR 的隐式梯度调整概率，'
        '并保留预登记的 5% 物理评分恶化上限。每父访问枚举三个状态、每状态八个硬解码视图。', '',
        f"开发共 {len(policies['groups'])} 组政策。完整 H 共 {summary['roles']} 个角色、"
        f"{summary['outer_models']} 个模型端点、{summary['distinct_visits']} 次物理访问和 "
        f"{summary['independent_contents']} 个内容。访问使用 Z167，推理只读真实 post。"
        '实际 H-post 和 H 标签分别在全模型和全预测封存后释放。', '',
        '## 预登记主比较', '',
        '四项比较使用同一组分层内容簇 bootstrap 样本，单项覆盖率 98.75%。区间条件于本次固定模型。', '',
        '| 比较 | ΔF1_U（pp） | 98.75% 区间（pp） | 下界为正 |',
        '| --- | ---: | ---: | :---: |',
    ]
    names = ('Task-P − Phys-P', 'Task-P − L-P-4', 'Task-P − K00-M24',
             '(Task-P − Phys-P) − (Task-Perm − Phys-Perm)')
    for name, row in zip(names, summary['primary_comparisons'], strict=True):
        lines.append(f"| {name} | {100*row['estimate']:+.2f} | "
                     f"[{100*row['lower']:+.2f}, {100*row['upper']:+.2f}] | {'是' if row['positive'] else '否'} |")
    lines.extend(['', '## H 指标与 C 代价', '',
                  'C 代价相对 L-P-4 和 S4 分别筛查，总体允许下降 1 pp、各部署允许下降 2 pp。', ''])
    for ref in ('L-P-4', 'S4'):
        rows = [row for row in summary['C_cost'] if row['reference'] == ref]
        lines.append(f"- 相对 {ref}，C 实践筛查通过 {sum(row['passed'] for row in rows)}/{len(rows)} 项。")
    physical_paths = [row['physical'] for row in result['roles'] if row['physical']]
    lines.extend(['', '## 独立物理面板与产物', '',
                  f'实际目标 f0 面板共 {len(physical_paths)} 个 C12→C4 角色。每角色另用独立种子抽取 '
                  'M64，按连接报告十二轴 CRPS、按访问报告分块能量评分及尾部。该面板仅用于独立物理评分。', '',
                  '- [完整 H 汇总](statistics/summary.json)',
                  '- [逐臂指标](statistics/overall.csv)',
                  '- [部署分项](statistics/deployment.csv)',
                  '- [业务分项](statistics/business.csv)',
                  '- [混淆矩阵](statistics/confusion.csv)',
                  '- [逐内容错误翻转](statistics/flips_content.csv)',
                  '- [角色、物理面板及审计索引](results.json)', '',
                  'H 是同批历史数据的完整内部验证，结论限于对 HOA1 三状态概率的干预。'])
    path = attempt/'report.md'
    c.atomic(path, ('\n'.join(lines)+'\n').encode('utf-8'))
    return path


def _audits(events, records, recovery=None):
    forbidden = ('H_pre_reads', 'query_pre_reads', 'target_U_training_numeric_reads')
    c.require([e['sequence'] for e in events] == list(range(1, len(events)+1)) and
              not any(e.get(k, 0) for e in events for k in forbidden), 'HTG1 ordered P3 log and forbidden routes zero')
    by_role = {row['role_id']: row for row in records}
    checks = [e for e in events if e['operation'] == 'HTG1_outer_physical_truth_release']
    imported = [] if recovery is None else [recovery['physical_event']]
    c.require(not ({e['role_id'] for e in checks} & {e['role_id'] for e in imported}),
              'HTG1 recovered physical score needs no repeated C4 read')
    checks += imported
    c.require(len(checks) == 12 and len({e['role_id'] for e in checks}) == 12
              and {e['role_id'] for e in checks} == {r['role_id'] for r in records if r['physical']},
              'HTG1 fixed twelve actual target C4 physical releases')
    for e in checks:
        item = by_role[e['role_id']]['physical']
        doc = c.auth_json(c.ROOT/c.canonical(item['path']), item['sha256'], 'HTG1 physical score independent readback')
        c.require(doc['forecast'] == e['receipt'] and doc['truth_visits'] == 16,
                  'HTG1 actual C4 forecast-before-truth association')
    return dict(passed=True, events=len(events), physical_C4=len(checks), inherited_physical_C4=len(imported), H_pre_reads=0,
                query_pre_reads=0, target_U_training_numeric_reads=0)


def outer(attempt, meta, hard, forecast, wait, old=None, repair_start=None):
    from eval.pcst_connection_crps_audit import runtime

    run.bind()
    if wait:
        queue = attempt.parent/f'{attempt.name}-waiting-for-meta.json'
        c.immutable(queue, dict(experiment='HTG1', stage='awaiting-sealed-P2', meta_attempt=c.rel(meta),
                                hard_seconds=hard, forecast_seconds=forecast, H_reads=0))
        print('HTG1 P3 queued until all twenty META groups are sealed', flush=True)
    desc, previous = wait_for_meta(meta, hard, wait)
    c.require(previous['forecast_seconds'] == forecast, 'HTG1 same approved cumulative estimate gate')
    inherited = previous['activity_seconds']
    recovery_prior = None
    c.require((old is None) == (repair_start is None) and (old is None or not wait),
              'HTG1 recovery requires an explicit prior attempt and activity anchor')
    if old is not None:
        from . import recover_outer

        recovery_prior = recover_outer.prior_activity(old, desc, previous, hard, forecast)
        repair_seconds = (datetime.now(timezone.utc)-repair_start).total_seconds()
        c.require(repair_seconds >= 0, 'HTG1 repair activity anchor precedes launch')
        inherited = recovery_prior+repair_seconds
    meta_contract = c.bound(previous, meta/'contract.json', 'HTG1 same source-scoped contract')
    pilot_desc = meta_contract['approved_pilot']
    pilot = c.auth_json(c.ROOT/c.canonical(pilot_desc['path']), pilot_desc['sha256'], 'HTG1 original engineering seal')
    remaining = pilot['timing']['estimated_outer_seconds']
    c.require(inherited+remaining <= forecast, 'HTG1 enough approved forecast before P3')
    c.ensure_directory(attempt.parent)
    c.fs(attempt).mkdir(exist_ok=False)
    clock = meta_run.MetaClock(attempt, inherited, hard, forecast)
    stage, monitor = 'P3-authentication', None
    try:
        clock.checkpoint(stage, estimated_cumulative_seconds=clock.activity()+remaining)
        from . import inventory
        book = inventory.build()
        torch, env = runtime.numeric_runtime()
        c.require(env == book['ptv_state']['ancestry']['original_runtime'], 'HTG1 exact certified CUDA64 environment')
        from eval.paired_conditional_spectral_transport_pcst1 import legacy_support
        from . import outer_data, outer_evaluation, outer_tasks

        source, live = run.freeze(attempt)
        core = c.verify_receipt(meta/'source-complete.json')['live']
        for name in ('data.py', 'material.py', 'feedback.py', 'pilot_tasks.py', 'inventory.py'):
            path = c.rel(Path(__file__).with_name(name))
            c.require(live[path] == core[path], 'HTG1 exact source-to-target generation and risk coordinate code')
        synthetic = outer_evaluation.engineering()
        c.require(synthetic['passed'], 'HTG1 full scoring and permissions synthetic acceptance')
        policies = c.bound(previous, meta/'policies.json', 'HTG1 fixed task and physical policy application')['groups']
        recovery_contract = None
        if old is not None:
            from . import tests_role_seal

            old_source = c.verify_receipt(old/'source-complete.json')['live']
            patched = {c.rel(Path(__file__).with_name(name)) for name in ('outer_run.py', 'outer_tasks.py')}
            added = {c.rel(Path(__file__).with_name(name)) for name in ('recover_outer.py', 'tests_role_seal.py')}
            c.require(set(live) == set(old_source) | added
                      and all(live[p] == old_source[p] for p in set(old_source)-patched),
                      'HTG1 recovery changed only role sealing and continuation in existing source files')
            synthetic['role_seal'] = tests_role_seal.engineering()
            c.require(synthetic['role_seal']['passed'], 'HTG1 fresh and imported role sealing synthetic acceptance')
            recovery_contract = dict(previous_stop=c.descriptor(old/'stop.json'),
                                     prior_activity_seconds=recovery_prior,
                                     repair_activity_seconds=repair_seconds,
                                     source_before=c.descriptor(old/'source-complete.json'),
                                     updated_paths=sorted(patched), new_paths=sorted(set(live)-set(old_source)),
                                     synthetic=synthetic['role_seal'])
        contract = attempt/'contract.json'
        c.immutable(contract, dict(passed=True, experiment='HTG1', stage='full-outer', plan=c.descriptor(run.PLAN),
                                   source=source, policies=desc, hard_seconds=hard, forecast_seconds=forecast,
                                   inherited_seconds=inherited, reserve_seconds=run.RESERVE, recovery=recovery_contract,
                                   actual_H_pre_allowed=False, query_pre_allowed=False,
                                   target_U_training_numeric_allowed=False,
                                   actual_H_post_allowed='after all models', actual_H_labels_allowed='after all predictions',
                                   roles=list(sorted(book['outer_roles']))))
        reader = outer_data.OuterReader(book, desc)
        c.science_authorized = lambda: dict(role_ids=book['ptv_roster']['roles'], full_authorized=True)
        math = legacy_support.load(book['ptv_state']['ptv_inventory'], book['ptv_state']['legacy_cert'])
        references = outer_evaluation.reference_entries(book)
        with c.private_common():
            from eval.pseudo_target_rotation_ptv1.engineering import _GPU
        monitor = _GPU()
        monitor.start()
        rows, recovery = [], None
        if old is not None:
            stage = 'P3-sealed-role-reuse'
            row, recovery = recover_outer.restore_role(old, attempt, book, desc, hard, forecast)
            rows.append(row)
            c.progress('HTG1-P3-role-reused', role_id=row['role_id'], roles_completed=1, fit_count=0)
        stage = 'P3-C16-training'
        for rid, role in sorted(book['outer_roles'].items()):
            if recovery is not None and rid == rows[0]['role_id']:
                continue
            clock.guard()
            group = f"{role['outer']}/{role['target']}"
            clock.checkpoint(stage, roles_completed=len(rows), last_role=rid, total_roles=60)
            row = outer_tasks.train_role(role, book['outer_kernel_scopes'][rid], reader, math, attempt, policies[group])
            rows.append(row)
            remainder = _project_remaining(rows, remaining)
            projected = clock.activity()+remainder
            clock.checkpoint(stage, roles_completed=len(rows), last_role=rid, total_roles=60,
                             estimated_cumulative_seconds=projected)
            c.progress('HTG1-P3-role-complete', role_id=rid, roles_completed=len(rows),
                       estimated_cumulative_seconds=projected)
            if projected > forecast:
                raise TimeoutError('HTG1 outer role cost exceeds approved cumulative forecast gate')
        c.require(len(rows) == 60 and len({r['role_id'] for r in rows}) == 60, 'HTG1 complete actual outer model roster')
        for path, digest in live.items():
            c.checked(c.ROOT/path, digest, 'HTG1 unchanged code before H')
        new = [dict(role_id=e['role_id'], arm=e['arm'], model=e['model'], complete=e['complete'])
               for row in rows for e in row['endpoints']]
        c.require(len(new) == 300 and len(references) == 120, 'HTG1 all 420 role endpoints')
        registry = attempt/'model-registry.json'
        c.immutable(registry, dict(passed=True, experiment='HTG1', entries=[*references, *new]))
        model_seal = attempt/'models-complete.json'
        c.seal(model_seal, [registry, contract, *[c.ROOT/row['complete']['path'] for row in rows],
                            *[c.ROOT/ep['complete']['path'] for ep in new]], experiment='HTG1',
               stage='HTG1-outer-models-complete', roles=60, endpoints=420, actual_H_reads=0,
               prediction_label_reads=0)
        c.verify_receipt(model_seal)
        stage = 'P3-sealed-H-evaluation'
        clock.checkpoint(stage, roles_completed=len(rows), total_roles=60)
        evaluation = outer_evaluation.run(attempt, book, c.descriptor(model_seal))
        clock.closing = True
        stage = 'P4-closeout'
        gpu = monitor.finish()
        monitor = None
        gpu.update(peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                   peak_reserved_bytes=torch.cuda.max_memory_reserved())
        log = attempt/'access-log.snapshot.jsonl'
        events = clock.snapshot_log(log)
        audit = _audits(events, rows, recovery)
        audit['H_barriers'] = outer_evaluation.audit_access(events, evaluation, book['outer_roles'])
        result = attempt/'results.json'
        payload = dict(passed=True, experiment='HTG1', roles=rows, evaluation=evaluation, recovery=recovery,
                       synthetic=synthetic, access=audit, gpu=gpu, activity_seconds=clock.activity())
        c.immutable(result, payload)
        report = _report(attempt, meta/'policies.json', payload)
        mark = attempt/'complete.json'
        files = [contract, log, registry, model_seal, result, report, c.ROOT/source['path'],
                 c.ROOT/evaluation['statistics']['path']]
        c.seal(mark, files, experiment='HTG1', stage='HTG1-full-complete', roles=60, endpoints=420,
               actual_H_evaluated=True, H_pre_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0,
               activity_seconds=clock.activity())
        c.verify_receipt(mark)
        clock.checkpoint('complete', complete=c.descriptor(mark))
        c.progress('HTG1-full-complete', complete=c.descriptor(mark), activity_seconds=clock.activity())
    except BaseException as exc:
        clock.closing = True
        if monitor is not None:
            monitor.finish()
        c.immutable(attempt/'stop.json', dict(passed=False, stage=stage, error=str(exc),
                    error_type=type(exc).__name__, traceback=traceback.format_exc(), activity_seconds=clock.activity()))
        clock.snapshot_log(attempt/'stop-access-log.jsonl')
        clock.checkpoint('stopped', failed_stage=stage, reason=str(exc))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt', type=int, choices=range(1, 100), required=True)
    parser.add_argument('--meta-attempt', type=int, choices=range(1, 100), required=True)
    parser.add_argument('--hard-hours', type=float, required=True)
    parser.add_argument('--forecast-hours', type=float, required=True)
    parser.add_argument('--wait-meta', action='store_true')
    parser.add_argument('--recover-from-attempt', type=int, choices=range(1, 100))
    parser.add_argument('--repair-start-utc', type=datetime.fromisoformat)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    outer(run.OUT/'outer'/f'a{args.attempt:02d}', run.OUT/'meta'/f'a{args.meta_attempt:02d}',
          args.hard_hours*3600, args.forecast_hours*3600, args.wait_meta,
          old=None if args.recover_from_attempt is None else run.OUT/'outer'/f'a{args.recover_from_attempt:02d}',
          repair_start=args.repair_start_utc)
