"""HOA1-FULL metadata preparation and fixed F1 engineering acceptance."""
import argparse
from collections import Counter
from datetime import datetime
import importlib
from statistics import median
import time
import traceback
import unittest

from . import full_registry as reg


c = reg.c
INHERITED = 675.2563129155897
ACTIVE_START = '2026-11-08T15:30:36+08:00'
LOCAL_LIMIT, RESERVE = 1800, 300


class Clock(c.Clock):
    def __init__(self, attempt):
        self.attempt = attempt
        self.inherited = INHERITED
        self.prelaunch = time.time() - datetime.fromisoformat(ACTIVE_START).timestamp()
        c.require(self.prelaunch >= 0, 'registered new activity origin precedes execution')
        self.start = time.monotonic()
        self.closing = False
        self.phases = []
        c._io.initialize(self)

    def cumulative(self):
        return self.inherited + self.activity()

    def guard(self):
        if self.activity() >= (LOCAL_LIMIT if self.closing else LOCAL_LIMIT-RESERVE):
            raise TimeoutError('HOA1 engineering activity limit or closeout reserve')
        if not self.closing and c.fs(reg.OUT/'control/stop-request.json').exists():
            raise InterruptedError('HOA1 full-study safe stop requested')

    def checkpoint(self, stage, **extra):
        c.write(self.attempt/'progress.json', dict(experiment=reg.EXPERIMENT, stage=stage,
                engineering_seconds=self.activity(), cumulative_seconds=self.cumulative(), **extra))


def bind():
    c.OUT, c.DOC, c.PLAN = reg.OUT, reg.DOC, reg.PLAN
    c._io.OUT, c._io.DOC, c._io.PLAN = reg.OUT, reg.DOC, reg.PLAN


class ScopedReader:
    """Permit only four roles, their full C, and the eight scheduled C9/C3 splits."""
    def __init__(self, reader, roles, scopes):
        self.reader = reader
        self._reader = reader._reader
        self.roles = {r['id']: r for r in roles}
        self.splits = {rid: {'train': set(), 'held': set()} for rid in self.roles}
        for scope in scopes:
            split = scope['split']
            for key in ('train', 'held'):
                self.splits[scope['role']['id']][key].add(tuple(sorted(split[key])))

    def _scope(self, role):
        c.require(self.roles.get(role['id']) == role, 'only four registered F1 roles')
        self.reader._scope(role)

    def target_atomic(self, role, kind='P', contents=None):
        self._scope(role)
        c.require(kind == 'P' and (contents is None or
                  tuple(sorted(contents)) in self.splits[role['id']]['train'] or
                  set(contents) == set(role['C_contents'])), 'F1 registered C9 or C12 fitting scope')
        return self.reader.target_atomic(role, kind=kind, contents=contents)

    def target_pre(self, role, contents):
        self._scope(role)
        c.require(tuple(sorted(contents)) in self.splits[role['id']]['held'], 'F1 registered held C3 pre')
        return self.reader.target_pre(role, contents)

    def package(self, role, name):
        self._scope(role)
        c.require(name in ('source-pre', 'source-post', 'C-post'), 'F1 three Z167 risk packages only')
        return self.reader.package(role, name)

    def source_atomic(self, role):
        self._scope(role)
        return self.reader.source_atomic(role)

    def clear_cache(self):
        self.reader.clear_cache()


def _start(home):
    c.ensure_directory(home.parent)
    c.fs(home).mkdir(exist_ok=False)
    return Clock(home)


def _stop(clock, stage, exc):
    clock.closing = True
    stop = clock.attempt/'stop.json'
    c.immutable(stop, dict(passed=False, stage=stage, error_type=type(exc).__name__,
                error=str(exc), traceback=traceback.format_exc(), cumulative_seconds=clock.cumulative()))
    clock.snapshot_log(clock.attempt/'stop-access-log.jsonl')
    # Progress remains available at the hard limit without a guarded hash call.
    c.progress('HOA1-full-engineering-stopped', phase=stage, reason=str(exc), stop=c.rel(stop))


def prepare(home):
    bind()
    clock = _start(home)
    try:
        with clock.phase('F0-metadata-authentication'):
            _, roster, refs, fits, old, seal = reg.prepare(home, clock)
        c.progress('HOA1-F0-complete', complete=seal, refs=sum(map(len, refs['references'].values())),
                   reused_C9_fits=len(fits), reused_T=len(old), engineering_roles=roster['first_roles'],
                   activity_seconds=clock.cumulative())
    except BaseException as exc:
        _stop(clock, 'F0', exc)
        raise


def load_preparation(desc):
    from . import preparation

    seal = reg.read(desc, 'F1 F0 completed metadata-only authority')
    c.require(seal['passed'] and seal['phase'] == 'F0' and seal['metadata_only']
              and not seal['full_authorized'], 'confirmed limited engineering capability')
    home = reg.path(desc).parent
    contract = c.bound(seal, home/'contract.json', 'frozen F0 contract')
    roster = c.bound(seal, home/'scope-registry.json', 'frozen HOA1 source roster')
    reuse = c.bound(seal, home/'reuse-inventory.json', 'frozen HOA1 predecessor inventory')
    state, ancestry, _ = preparation._verified_history()
    c.require(contract['plan'] == c.descriptor(reg.PLAN) and roster == reg.roster(state)
              and contract['roster_digest'] == c.digest(roster) and reuse['ancestry'] == ancestry
              and contract['inherited_seconds'] == INHERITED and contract['engineering_hard_seconds'] == LOCAL_LIMIT
              and contract['reserve_seconds'] == RESERVE and not any(contract['prohibited'].values()),
              'unchanged registered design and separate authority')
    return state, roster, reuse


def _freeze(home):
    code = reg.PLAN.parents[1]/'eval/pcst_hard_output_alignment'
    sources = {'full_runner.py', 'full_registry.py', 'full_training.py', 'full_upstream.py'}
    sources.update(src.name for src in code.glob('tests_full*.py') if 'evaluation' not in src.name)
    live = {}
    frozen = []
    for name in sorted(sources):
        path = code/name
        data = c.fs(path).read_bytes()
        out = home/'source-snapshot'/name
        c.atomic(out, data)
        live[c.rel(path)] = c.sha(out)
        frozen.append(out)
    mark = home/'source-complete.json'
    c.seal(mark, frozen, experiment=reg.EXPERIMENT, live=live)
    return c.descriptor(mark)


def _tests(home, env):
    names = ('tests_physical', 'tests_assessment', 'tests_fit')
    code = reg.PLAN.parents[1]/'eval/pcst_hard_output_alignment'
    names += tuple(src.stem for src in sorted(code.glob('tests_full*.py')) if 'evaluation' not in src.name)
    suite = unittest.TestSuite()
    for name in names:
        module = importlib.import_module(f'eval.pcst_hard_output_alignment.{name}')
        suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    c.require(result.wasSuccessful() and not result.skipped and result.testsRun >= 8,
              'all selected engineering checks executed and passed')
    out = home/'synthetic.json'
    c.immutable(out, dict(passed=True, tests=result.testsRun, modules=list(names), env=env, real_data_reads=0))
    return out


def audit_access(events, roles, scopes):
    c.require([row['sequence'] for row in events] == list(range(1, len(events)+1)), 'unbroken activity audit')
    allowed = {r['id']: r for r in roles}
    scopes_by_id = {(s['role']['id'], s['split']['scheme'], s['split']['slot']): s for s in scopes}
    train_sets = {r['id']: {tuple(sorted(r['C_contents']))} for r in roles}
    for scope in scopes:
        train_sets[scope['role']['id']].add(tuple(sorted(scope['split']['train'])))
    numbers = Counter()
    held_seen = set()
    candidate_barriers = {}
    for event in events:
        name = event['operation']
        c.require(all(event.get(k, 0) == 0 for k in (
            'H_reads', 'actual_H_reads', 'query_pre_reads', 'query_label_reads', 'source_query_reads',
            'source_query_post_reads', 'source_query_numeric_reads', 'target_U_training_numeric_reads')),
            'F1 prohibits query, actual H and target U numerical access')
        c.require('source_query' not in name and 'query_label' not in name, 'F1 query route disabled')
        if name == 'PTV1_training_component_projection':
            role = allowed[event['consumer_role_id']]
            pack = event['package']
            got = tuple(sorted(event['filter_contents']))
            c.require(event['filtered_before_numeric_materialization'], 'Arrow projection filtered first')
            if pack.startswith('source-'):
                c.require(pack in ('source-pre', 'source-post', 'source-pre-flow')
                          and got == tuple(sorted(role['train_contents']))
                          and set(event['filter_protocols']) <= set(role['sources']), 'source training only')
            elif pack == 'C-post':
                c.require(got == tuple(sorted(role['C_contents'])), 'C-post Z167 full C only')
            else:
                c.require(pack == 'C-paired' and got in train_sets[role['id']], 'registered C9/C12 pair only')
            numbers[pack] += 1
        elif name == 'PCST1_C_pre_projection':
            c.require(event['role_id'] in allowed and event['content_count'] == 3
                      and event['visits'] == 12 and event['filtered_before_numeric'], 'held C3 pre only')
            numbers['held_pre'] += 1
        elif name == 'HOA1_candidates_sealed_before_truth':
            key = event['role_id'], event['split'], event['slot']
            scope = scopes_by_id[key]
            c.require(key not in candidate_barriers and event['scope_id'] == scope['scope_id']
                      and set(event['paths']) == {'T', 'S'}, 'complete F1 candidate T/S forecast barrier')
            candidate_barriers[key] = event['receipt']
        elif name in ('RCA1_held_C_post_after_replay', 'PCST1_held_C_post_after_forecast',
                      'HOA1_F2_held_C_post_after_forecast'):
            key = event['role_id'], event['split'], event['slot']
            row = scopes_by_id[key]
            c.require(key not in held_seen and set(event['held_contents']) == set(row['split']['held']),
                      'one exact allowed C3 truth projection per scored scope')
            barrier = event['barrier']
            seal = reg.read(barrier, 'F1 independent forecast-before-truth proof')
            c.require(seal['passed'] and seal.get('truth_decoded', False) is False and key in candidate_barriers
                      and seal['candidates'] == candidate_barriers[key], 'held C3 authorized by both seals')
            held_seen.add(key)
            numbers['held_post'] += 1
        elif event.get('numeric') is True or name == 'PCST1_post_bag_projection':
            raise RuntimeError(f'Unexpected F1 numerical projection: {name}')
    c.require(held_seen == set(scopes_by_id) and numbers['held_pre'] >= 8 and numbers['source-pre-flow'] >= 4,
              'complete F1 allowed projection ledger')
    return dict(projections=dict(numbers), events=len(events), H=0, source_query=0, query_pre=0, target_U=0)


def _p90(values):
    from math import ceil

    ordered = sorted(values)
    return ordered[max(ceil(.9*len(ordered))-1, 0)]


def _timing(clock, fitted, records, training, upstream):
    c9 = [x['seconds'] for x in fitted]
    c12 = [x['phase_seconds']['C12_fits_and_archive'] for x in training]
    material = [sum(v for k, v in x['phase_seconds'].items() if k != 'C12_fits_and_archive') for x in training]
    # Record C12 first fits as a pair. F1 timing includes extra old-risk replays.
    # Conservatively retain the original allowances until measured costs exceed them.
    c9_per_arm = max(6.055543400114402, _p90(c9))
    c12_pair = max(2*c9_per_arm*4/3, _p90(c12))
    role_nonfit = max(15, _p90(material))
    base_scope = 2.454235800076276
    s_extra = _p90([r['phase_seconds']['total']-r['phase_seconds']['C9_fit_or_restore'] for r in records])
    remaining = ((88 - upstream['new_C9_keys'])*(2*c9_per_arm+.3) + (120 - len(training))*c12_pair
                 + (276-len(records))*base_scope + (72-len(records))*s_extra
                 + (360-len(training))*role_nonfit + 1800)
    return dict(cumulative_seconds=clock.cumulative(), engineering_seconds=clock.activity(),
                C9_per_arm_p90=_p90(c9), C12_pair_p90=_p90(c12), training_nonfit_p90=_p90(material),
                C9_per_arm_median=median(c9), C12_pair_median=median(c12),
                TS_nonfit_p90=s_extra, remaining_conservative_seconds=remaining,
                projected_cumulative_seconds=clock.cumulative()+remaining, proposed_hard_seconds=18000,
                proposed_forecast_seconds=14400, reserve_seconds=RESERVE)


def _report(home, data):
    ti = data['timing']
    def mins(seconds):
        return f'{seconds/60:.2f} 分钟'

    lines = [
        '# PCST2-HOA1-FULL F0–F1 工程与预算验收', '',
        'F0 冻结 360 个训练角色、288 个 T 切分、72 个 S 切分以及五臂 167 维评价。'
        '已认证 1,080 个历史分类端点、16 个旧 C9 生成器和 12 个旧 T 切分。', '',
        '## 固定工程先导', '',
        f'- 四部署各一个角色。完成 {len(data["training"])} 个 C12 作用域及 {len(data["upstream_records"])} 个 T/S 切分。',
        f'- 新 C9 生成器 {len(data["upstream_fits"])} 个，C12 生成器 8 个，接受新分类头 8 个。',
        f'- CUDA 合成验收 {data["synthetic_tests"]} 项。原配置、尺度、基础槽、模型风险重放与数值门通过。',
        '- 实际 H、query-post、query-pre、query 标签、目标 U 训练数值读取为零。', '',
        '## 分项计时', '',
        '| 项目 | 实测 |', '| --- | ---: |',
        f'| 单 C9 新拟合 P90 | {ti["C9_per_arm_p90"]:.3f} 秒 |',
        f'| C12 两臂拟合 P90（含读回） | {ti["C12_pair_p90"]:.3f} 秒 |',
        f'| 固定 T/S 切分非拟合 P90 | {ti["TS_nonfit_p90"]:.3f} 秒 |',
        f'| 分类角色非生成器部分 P90 | {ti["training_nonfit_p90"]:.3f} 秒 |',
        f'| 本轮新增活动（含实现） | {mins(ti["engineering_seconds"])} |',
        f'| 含固定12的累计活动 | {mins(ti["cumulative_seconds"])} |',
        f'| 保守剩余预计 | {mins(ti["remaining_conservative_seconds"])} |',
        f'| 保守累计预计 | {mins(ti["projected_cumulative_seconds"])} |', '',
        f'显卡采样 {data["gpu"]["sample_count"]} 次，利用率均值 '
        f'{data["gpu"]["mean_utilization_percent"]}%，峰值 {data["gpu"]["max_utilization_percent"]}%。', '',
        '预算使用实测 P90 与原预留的较大值，另计 S 补充面板与 30 分钟评分收尾。'
        'T/S 非拟合耗时整体作为 S 额外耗时估计，留有余量。建议完整轮累计 5 小时硬上限，'
        '4 小时保守预计门，预留 5 分钟收尾。实测先导端点可在独立复用认证后接入全轮。', '',
        '本轮工程先导的真值限于已登记 C3。业务主终点由 360 角色正式评价产生。', '',
    ]
    out = reg.DOC/'PCST2-HOA1-FULL-F0-F1-engineering-20261108.md'
    c.require(not c.fs(out).exists(), 'new engineering report is immutable')
    c.atomic(out, '\n'.join(lines).encode('utf-8'))
    return out


def engineering(home, desc):
    bind()
    clock = _start(home)
    phase = 'F1-authentication'
    gpu = None
    try:
        state, roster, reuse = load_preparation(desc)
        role_map = {r['id']: r for r in state['ptv_inventory']['roles']}
        scope_map = {r['scope_id']: r for r in state['scopes']}
        roles = [role_map[k] for k in roster['first_roles']]
        scopes = [scope_map[k] for k in roster['first_scopes']]
        source = _freeze(home)
        from eval.pcst_connection_crps_audit import runtime

        torch, env = runtime.numeric_runtime()
        c.require(env == state['ancestry']['original_runtime'], 'unchanged approved numerical environment')
        phase = 'F1-synthetic'
        synthetic = _tests(home, env)
        from eval.pcst_connection_crps_audit import run as replay_run
        from . import full_training, full_upstream
        with c.private_common():
            from eval.pseudo_target_rotation_ptv1.engineering import _GPU

        runtime_math, base = replay_run._math(state)
        reader = ScopedReader(base, roles, scopes)
        gpu = _GPU()
        gpu.start()
        phase = 'F1-M64-TS'
        clock.checkpoint(phase)
        upstream = full_upstream.run(state, reader, runtime_math, home,
                                     pilot_receipt=dict(path=c.rel(reg.PILOT/'complete.json'), sha256=reg.PILOT_SHA),
                                     identity=source['sha256'], pilot_fits=reuse['fits'],
                                     pilot_records=reuse['T'], scope_ids=tuple(roster['first_scopes']),
                                     S_scope_ids=frozenset(roster['S_scopes']),
                                     progress=lambda **kw: c.progress('HOA1-full-F1-upstream', **kw))
        records, fitted = upstream['records'], upstream['fits']
        c.require(len(records) == 8 and 0 < len(fitted) <= 16, 'fixed F1 T/S matrix')
        phase = 'F1-C12-M8-LR'
        training, cache = [], {}
        for role in roles:
            clock.checkpoint(phase, roles_completed=len(training))
            output = home/'roles'/c.digest(role['id'])[:20]
            row = full_training.train_role(role, state['ptv_inventory'], reader, runtime_math, cache, output,
                                           reuse['references'][role['id']], guard=c.guard, replay_controls=True)
            training.append(row)
            c.progress('HOA1-full-F1-role-complete', role=role['id'], roles=len(training),
                       timing=row['phase_seconds'])
            reader.clear_cache()
        c.require(len(cache) == 4 and len(training) == 4
                  and all(row['new_heads'] == row['fit_count'] == 2 for row in training), 'four distinct C12 scopes')
        clock.closing = True
        phase = 'F1-independent-closeout'
        telemetry = gpu.finish()
        gpu = None
        telemetry.update(peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                         peak_reserved_bytes=torch.cuda.max_memory_reserved())
        log = home/'access-log.snapshot.jsonl'
        audit = audit_access(clock.snapshot_log(log), roles, scopes)
        c.verify_receipt(reg.path(source))
        frozen = reg.read(source, 'unchanged F1 source after numerical acceptance')
        for name, digest in frozen['live'].items():
            c.checked(c.ROOT/name, digest, 'F1 executed source unchanged')
        receipts = [reg.path(row['complete']) for row in [*training, *records]]
        for path in receipts:
            c.verify_receipt(path)
        timing = _timing(clock, fitted, records, training, upstream)
        data = dict(passed=True, audit=audit, training=training, upstream_fits=fitted, upstream_records=records,
                    timing=timing, gpu=telemetry, synthetic_tests=c.read(synthetic)['tests'])
        result = home/'engineering-results.json'
        c.immutable(result, data)
        report = _report(home, data)
        complete = home/'complete.json'
        c.seal(complete, [reg.path(desc), reg.path(source), synthetic, result, report, log, *receipts],
               experiment=reg.EXPERIMENT, phase='F1', full_authorized=False,
               cumulative_seconds=clock.cumulative(), timing=timing, report=c.descriptor(report))
        c.verify_receipt(complete)
        clock.checkpoint('F1-complete', complete=c.descriptor(complete))
        c.progress('HOA1-full-F1-complete', complete=c.descriptor(complete), report=c.descriptor(report), timing=timing)
    except BaseException as exc:
        if gpu is not None:
            gpu.finish()
        _stop(clock, phase, exc)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('prepare', 'engineering'))
    parser.add_argument('--f0-sha')
    parser.add_argument('--attempt', type=int, choices=range(1, 10), default=1)
    options = parser.parse_args()
    if options.phase == 'prepare':
        prepare(reg.OUT/'preparation'/f'f0-{options.attempt:02d}')
    else:
        c.require(options.f0_sha is not None, 'F1 requires frozen F0 digest')
        desc = dict(path=c.rel(reg.OUT/'preparation/f0-01/complete.json'), sha256=options.f0_sha)
        engineering(reg.OUT/'engineering'/f'f1-{options.attempt:02d}', desc)


if __name__ == '__main__':
    main()
