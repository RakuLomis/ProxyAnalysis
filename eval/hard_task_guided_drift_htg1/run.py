"""HTG1 metadata preparation and fixed twelve-role CUDA engineering pilot."""

import argparse
from collections import Counter
import importlib
import os
from pathlib import Path
from statistics import median
import sys
import time
import traceback
import unittest

from eval.paired_conditional_spectral_transport_pcst1 import common as c


OUT = c.ROOT/'outputs/hard-task-guided-drift-htg1/run-01'
DOC = c.ROOT/'docs/hard-task-guided-drift-htg1'
PLAN = c.ROOT/'plan/HTG1-hard-output-task-guided-drift-plan-20261109.md'
HARD, RESERVE = 3600, 300


class Clock(c.Clock):
    def __init__(self, attempt, inherited):
        self.attempt = attempt
        self.prelaunch = inherited
        self.start = time.monotonic()
        self.closing = False
        self.phases = []
        c._io.initialize(self)

    def guard(self):
        if self.activity() >= HARD - (0 if self.closing else RESERVE):
            raise TimeoutError('HTG1 pilot activity limit or closeout reserve reached')
        if not self.closing and c.fs(OUT/'control/stop-request.json').exists():
            raise InterruptedError('HTG1 requested safe stop')

    def checkpoint(self, stage, **fields):
        c.write(self.attempt/'progress.json', dict(experiment='HTG1', stage=stage, pid=os.getpid(),
                activity_seconds=self.activity(), hard_seconds=HARD, reserve_seconds=RESERVE, **fields))


def bind():
    c.OUT, c.DOC, c.PLAN = OUT, DOC, PLAN
    c._io.OUT, c._io.DOC, c._io.PLAN = OUT, DOC, PLAN


def freeze(attempt):
    live, paths = {}, []
    for file in sorted(Path(__file__).parent.glob('*.py')):
        target = attempt/'source-snapshot'/file.name
        c.atomic(target, c.fs(file).read_bytes())
        live[c.rel(file)] = c.sha(target)
        paths.append(target)
    marker = attempt/'source-complete.json'
    c.seal(marker, paths, experiment='HTG1', live=live)
    return c.descriptor(marker), live


def preflight(attempt):
    from . import inventory

    book = inventory.build()
    c.require(len(book['meta_roles']) == 120 and len(book['outer_roles']) == 60
              and len(book['pilot_ids']) == len(set(book['pilot_ids'])) == 12,
              'HTG1 fixed 120 META, 60 H and 12 engineering tasks')
    p0 = attempt/'P0.json'
    contract = dict(passed=True, experiment='HTG1', phase='P0-metadata', metadata_only=True,
                    plan=c.descriptor(PLAN), receipts=book['receipts'], counts=book['counts'],
                    hard_seconds=HARD, reserve_seconds=RESERVE, pilot_role_ids=list(book['pilot_ids']),
                    meta_roster_sha256=c.digest(book['meta_roles']), outer_roster_sha256=c.digest(book['outer_roles']),
                    META_post_allowed='same-role hard materials sealed',
                    META_label_allowed='same-role exact post membership and hard materials sealed',
                    actual_H_allowed=False, actual_H_pre_allowed=False, query_pre_allowed=False,
                    target_U_training_numeric_allowed=False, H_payload_reads=0, numeric_decodes=0)
    c.immutable(p0, contract)
    c.seal(attempt/'P0-complete.json', [p0], stage='P0', metadata_only=True, new_fits=0)
    c.verify_receipt(attempt/'P0-complete.json')
    return book


def _tests():
    modules = [importlib.import_module(f'{__package__}.{name}')
               for name in ('tests_material', 'tests_feedback')]
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(module) for module in modules)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    c.require(result.wasSuccessful() and not result.skipped and result.testsRun >= 4,
              'HTG1 complete CPU/CUDA synthetic numerical acceptance')
    return result.testsRun


def audit(events, rows):
    c.require([e['sequence'] for e in events] == list(range(1, len(events)+1)), 'HTG1 ordered access journal')
    forbidden = ('actual_H_reads', 'H_reads', 'H_pre_reads', 'query_pre_reads', 'target_U_training_numeric_reads')
    c.require(not any(e.get(k, 0) for e in events for k in forbidden), 'HTG1 forbidden numerical reads zero')
    known = {r['role_id']: r for r in rows}
    seen = {'post': set(), 'label': set()}
    for row in events:
        name = row['operation']
        if name not in ('HTG1_META_post', 'HTG1_META_label'):
            continue
        role, side = row['role_id'], name.rsplit('_', 1)[1]
        c.require(role in known and role not in seen[side] and row['proof'] == known[role]['preparation']
                  and row['rows'] == 24 and (side == 'post' or role in seen['post']),
                  'HTG1 exact post then matching label feedback after preparation')
        seen[side].add(role)
    physical = [row for row in events if row['operation'] == 'RCA1_held_C_post_after_replay']
    c.require(seen['post'] == seen['label'] == set(known) and len(physical) == len(known)
              and {r['role_id'] for r in physical} == set(known), 'HTG1 exact independent held-C and META panel')
    return dict(passed=True, events=len(events), operations=dict(Counter(e['operation'] for e in events)),
                META_post=len(seen['post']), META_labels=len(seen['label']), legal_C3_post=len(physical),
                actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)


def _estimate(rows, preparations, book):
    numerical = [r['numerical_seconds'] for r in rows]
    prep = [sum(p['timing'].values()) for p in preparations]
    fd = [p['wall_seconds'] for r in rows for arm in r['arms'].values() for p in arm['differences']]
    # Each point re-solves four perturbed LR problems plus the central point.
    # Charging a full point to three solves overestimates the cost of a full fit.
    solve_reserve = max(2., max(fd)/3)
    c9_missing = len({tuple(spec['C9']['train'])+(book['meta_roles'][rid]['target'],)
                      for rid, spec in book['meta_kernel_scopes'].items() if spec['C9']['fits'] is None})
    inner = 1680*solve_reserve + 120*max(12., max(prep)) + 2*c9_missing*15
    outer = (60+12)*2*25 + 60*5*solve_reserve + 60*max(20., max(prep)) + 1200
    return dict(role_numerical_median_seconds=median(numerical), role_numerical_max_seconds=max(numerical),
                preparation_median_seconds=median(prep), preparation_max_seconds=max(prep),
                difference_point_max_seconds=max(fd), budget_per_LR_seconds=solve_reserve,
                assumed_missing_META_C9_unique=c9_missing, assumed_legacy_fit_seconds_per_C9_arm=15,
                assumed_legacy_fit_seconds_per_outer_arm=25, estimated_META_seconds=inner,
                estimated_outer_seconds=outer, estimated_full_remaining_seconds=inner+outer,
                includes_full_H_role_fitting_and_scoring=True)


def _report(attempt, payload):
    timing, gpu = payload['timing'], payload['gpu']
    rows = payload['roles']
    out = DOC/f'HTG1-{attempt.name}-engineering-20261109.md'
    lines = ['# HTG1 P0–P1 来源、CUDA 与数值先导', '',
             f'- 固定角色 {len(rows)}。每角色真配、置换各核验零点和非零点，共 {len(rows)*4} 个点。',
             f'- 通过 {payload["synthetic_tests"]} 项合成检查。每个实际方向用两个步长充分重拟合。',
             f'- {payload["access"]["META_post"]} 份真实伪目标 post 和同量标签用于先导任务反馈。'
             '实际 H、query-pre、目标 U 训练数值读数为零。',
             f'- 真实硬材料先导新增旧配方上游拟合 {sum(p["new_kernels"] for p in payload["preparations"])} 次。',
             f'- 已计入活动 {payload["activity_seconds"]/60:.2f} 分钟。CUDA 采样均值 '
             f'{gpu["mean_utilization_percent"]:.1f}%，峰值 {gpu["max_utilization_percent"]:.1f}%，'
             f'PyTorch 峰值分配 {gpu["peak_allocated_bytes"]/2**20:.0f} MiB。', '',
             '## 分项耗时与完整轮预算', '',
             f'- 每角色材料准备中位 / 最大 {timing["preparation_median_seconds"]:.2f} / '
             f'{timing["preparation_max_seconds"]:.2f} 秒。',
             f'- 每角色实际数值核验中位 / 最大 {timing["role_numerical_median_seconds"]:.2f} / '
             f'{timing["role_numerical_max_seconds"]:.2f} 秒。',
             f'- 单点全差分验收最大 {timing["difference_point_max_seconds"]:.2f} 秒。'
             f'预计按每次 LR {timing["budget_per_LR_seconds"]:.2f} 秒记账。',
             f'- META 预计 {timing["estimated_META_seconds"]/60:.1f} 分钟，'
             f'外层及收尾预计 {timing["estimated_outer_seconds"]/60:.1f} 分钟，'
             f'剩余合计约 {timing["estimated_full_remaining_seconds"]/3600:.2f} 小时。', '',
             '完整轮估计按候选上限计费，包含缺失的 C9、C16 与外层物理面板的拟合。新 C16 成本是估算，'
             '需在正式合同中保留按首批实测更新预算的门。先导只判定来源、数值、权限和计算可行性。', '']
    c.atomic(out, '\n'.join(lines).encode('utf-8'))
    return out


def run(attempt, inherited, *, metadata_only=False):
    from eval.pcst_connection_crps_audit import runtime

    bind()
    c.ensure_directory(attempt.parent)
    c.fs(attempt).mkdir(exist_ok=False)
    clock = Clock(attempt, inherited)
    stage, monitor = 'P0-metadata', None
    try:
        clock.checkpoint(stage)
        book = preflight(attempt)
        if metadata_only:
            clock.checkpoint('P0-complete', counts=book['counts'])
            c.progress('HTG1-P0-complete', counts=book['counts'], activity_seconds=clock.activity())
            return
        stage = 'P1-CUDA-synthetic'
        clock.checkpoint(stage)
        torch, env = runtime.numeric_runtime()
        c.require(env == book['ptv_state']['ancestry']['original_runtime'], 'HTG1 frozen CUDA runtime')
        from eval.pcst_hard_output_alignment import formal, full_runner
        from . import pilot_tasks
        from eval.paired_conditional_spectral_transport_pcst1 import materials
        synthetic = _tests()
        source, live = freeze(attempt)
        roles = [book['meta_roles'][rid] for rid in book['pilot_ids']]
        specs = book['meta_kernel_scopes']
        scopes = [specs[role['id']]['C9']['forecast'] for role in roles]
        c.require(all(scope is not None for scope in scopes), 'HTG1 pilot existing sealed C9 forecast authority')
        authority = dict(experiment='HTG1', role_ids=book['ptv_roster']['roles'], full_authorized=True)
        math, actual = formal._training_authority(book['ptv_state'], authority)
        reader = full_runner.ScopedReader(actual, roles, scopes)
        read_check = actual._reader.engineering()
        c.require(read_check['passed'], 'HTG1 PTV package filter synthetic acceptance')
        with c.private_common():
            from eval.pseudo_target_rotation_ptv1.engineering import _GPU
        monitor = _GPU()
        monitor.start()
        rows, prep, cache = [], [], {}
        for role, scope in zip(roles, scopes):
            stage = 'P1-hard-materials'
            clock.checkpoint(stage, roles_completed=len(rows), last_role=role['id'])
            prepared = pilot_tasks.prepare_role(role, specs[role['id']], reader, math, attempt,
                                                book['ptv_state']['ptv_inventory'], cache, scope)
            prep.append(prepared['meta'])
            stage = 'P1-actual-feedback-differences'
            clock.checkpoint(stage, roles_completed=len(rows), last_role=role['id'])
            checked = pilot_tasks.check_role(role, prepared, book['evaluation_entries'][role['id']], math)
            rows.append(checked)
            clock.checkpoint(stage, roles_completed=len(rows), last_role=role['id'])
            c.progress('HTG1-P1-role-complete', roles=len(rows), role_id=role['id'],
                       seconds=checked['numerical_seconds'])
        clock.closing = True
        stage = 'P1-closeout'
        gpu = monitor.finish()
        monitor = None
        gpu.update(peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                   peak_reserved_bytes=torch.cuda.max_memory_reserved())
        log = attempt/'access-log.snapshot.jsonl'
        checked_access = audit(clock.snapshot_log(log), rows)
        for path, digest in live.items():
            c.checked(c.ROOT/path, digest, 'HTG1 unchanged executed source')
        timing = _estimate(rows, prep, book)
        result = attempt/'results.json'
        data = dict(passed=True, roles=rows, preparations=prep, environment=env, access=checked_access,
                    gpu=gpu, synthetic_tests=synthetic, read_synthetic=read_check,
                    activity_seconds=clock.activity(), timing=timing, full_authorized=False)
        c.immutable(result, data)
        report = _report(attempt, data)
        mark = attempt/'complete.json'
        c.seal(mark, [attempt/'P0-complete.json', c.ROOT/source['path'], log, result, report,
                      *(c.ROOT/r['complete']['path'] for r in rows)],
               experiment='HTG1', stage='P1-pilot-complete', roles=len(rows), full_authorized=False,
               activity_seconds=clock.activity(), report=c.descriptor(report), timing=timing)
        c.verify_receipt(mark)
        clock.checkpoint('P1-complete', complete=c.descriptor(mark), roles_completed=len(rows))
        c.progress('HTG1-P1-complete', complete=c.descriptor(mark), report=c.descriptor(report), timing=timing)
    except BaseException as exc:
        clock.closing = True
        if monitor is not None:
            monitor.finish()
        c.immutable(attempt/'stop.json', dict(passed=False, stage=stage, error=str(exc),
                    error_type=type(exc).__name__, traceback=traceback.format_exc(), activity_seconds=clock.activity()))
        clock.snapshot_log(attempt/'stop-access-log.jsonl')
        clock.checkpoint('stopped', failed_stage=stage, reason=str(exc))
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('prepare', 'pilot'))
    parser.add_argument('--attempt', type=int, choices=range(1, 100), required=True)
    parser.add_argument('--inherited-seconds', type=float, default=0.)
    options = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    c.require(0 <= options.inherited_seconds < HARD-RESERVE, 'HTG1 valid inherited activity')
    run(OUT/('preparation' if options.phase == 'prepare' else 'engineering')/f'p{options.attempt:02d}',
        options.inherited_seconds, metadata_only=options.phase == 'prepare')


if __name__ == '__main__':
    main()
