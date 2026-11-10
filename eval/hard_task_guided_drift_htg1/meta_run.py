"""HTG1 P2 fixed group training from the independently accepted engineering pilot."""

import argparse
import math as scalar_math
import os
from pathlib import Path
import time
import traceback

from . import run, verify_pilot


c = run.c


class MetaClock(run.Clock):
    def __init__(self, attempt, inherited, hard, forecast):
        self.hard, self.forecast = hard, forecast
        super().__init__(attempt, inherited)

    def guard(self):
        if self.activity() >= self.hard - (0 if self.closing else run.RESERVE):
            raise TimeoutError('HTG1 full activity hard limit or closeout reserve reached')
        if not self.closing and c.fs(run.OUT/'control/stop-request.json').exists():
            raise InterruptedError('HTG1 full run requested safe stop')

    def checkpoint(self, stage, **fields):
        c.write(self.attempt/'progress.json', dict(experiment='HTG1', stage=stage, pid=os.getpid(),
                activity_seconds=self.activity(), hard_seconds=self.hard, forecast_seconds=self.forecast,
                reserve_seconds=run.RESERVE, **fields))


def _source(attempt):
    live, paths = {}, []
    names = ('data.py', 'feedback.py', 'held_c.py', 'inventory.py', 'material.py', 'meta_run.py',
             'pilot_tasks.py', 'policy.py', 'run.py', 'tests_policy.py', 'verify_pilot.py')
    for name in names:
        file = Path(__file__).with_name(name)
        target = attempt/'source-snapshot'/name
        c.atomic(target, c.fs(file).read_bytes())
        live[c.rel(file)] = c.sha(target)
        paths.append(target)
    marker = attempt/'source-complete.json'
    c.seal(marker, paths, experiment='HTG1', stage='P2-source', live=live)
    return marker, live


def _audit(events, rows, reused):
    c.require([e['sequence'] for e in events] == list(range(1, len(events)+1)), 'HTG1 P2 contiguous access log')
    forbidden = ('actual_H_reads', 'H_reads', 'H_pre_reads', 'query_pre_reads', 'target_U_training_numeric_reads')
    c.require(not any(e.get(k, 0) for e in events for k in forbidden), 'HTG1 P2 forbidden numerical reads zero')
    posts, labels, held = set(), set(), set()
    for e in events:
        op = e['operation']
        if op in ('HTG1_source_C3_post', 'RCA1_held_C_post_after_replay'):
            rid = e['role_id']
            c.require(rid not in reused and rid not in held, 'HTG1 one C3 truth release per newly prepared role')
            held.add(rid)
        elif op in ('HTG1_META_post', 'HTG1_META_label'):
            rid = e['role_id']
            c.require(rid in rows and e['proof'] == rows[rid] and e['rows'] == 24
                      and (rid in held or rid in reused), 'HTG1 exact prepared legal META read')
            if op == 'HTG1_META_post':
                c.require(rid not in posts, 'HTG1 one post read per role')
                posts.add(rid)
            else:
                c.require(rid in posts and rid not in labels, 'HTG1 one same-role label read after post')
                labels.add(rid)
    c.require(posts == labels == set(rows) and held == set(rows)-reused, 'HTG1 complete P2 source read roster')
    return dict(passed=True, META_post=len(posts), META_labels=len(labels), held_C_post=len(held),
                inherited_held_C=len(reused), actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)


def run_meta(attempt, pilot, pilot_sha, hard, forecast):
    from eval.pcst_connection_crps_audit import runtime

    run.bind()
    verified = verify_pilot.verify(pilot, pilot_sha)
    c.require(verified == c.read(pilot/'independent-verification.json'), 'HTG1 previously accepted independent pilot')
    inherited = verified['activity_seconds']
    initial_estimate = inherited+verified['timing']['estimated_full_remaining_seconds']
    c.require(scalar_math.isfinite(hard) and scalar_math.isfinite(forecast)
              and inherited < initial_estimate <= forecast < hard-run.RESERVE, 'HTG1 explicit full budgets')
    c.ensure_directory(attempt.parent)
    c.fs(attempt).mkdir(exist_ok=False)
    clock = MetaClock(attempt, inherited, hard, forecast)
    stage = 'P2-source-authentication'
    try:
        clock.checkpoint(stage, estimated_cumulative_seconds=initial_estimate)
        from . import inventory
        book = inventory.build()
        torch, env = runtime.numeric_runtime()
        c.require(env == book['ptv_state']['ancestry']['original_runtime'], 'HTG1 original CUDA64 environment')
        from eval.pcst_hard_output_alignment import formal, full_runner
        from . import data, pilot_tasks, policy

        source, live = _source(attempt)
        old_src = c.verify_receipt(pilot/'source-complete.json')['live']
        for name in ('data.py', 'feedback.py', 'material.py'):
            rel = c.rel(Path(__file__).with_name(name))
            c.require(live[rel] == old_src[rel], 'HTG1 identical hard-bank and numerical core for pilot reuse')
        contract = attempt/'contract.json'
        c.immutable(contract, dict(passed=True, experiment='HTG1', stage='full-META', hard_seconds=hard,
                                   forecast_seconds=forecast, inherited_seconds=inherited, reserve_seconds=run.RESERVE,
                                   approved_pilot=verified['pilot'], policy_groups=book['policy_groups'],
                                   plan=c.descriptor(run.PLAN), source=c.descriptor(source),
                                   meta_roster_sha256=c.digest(book['meta_roles']), actual_H_allowed=False,
                                   query_pre_allowed=False, target_U_training_numeric_allowed=False))
        all_roles = book['meta_roles']
        specs = book['meta_kernel_scopes']
        frozen = c.read(pilot/'results.json')
        reused = {row['role_id']: row['preparation'] for row in frozen['roles']}
        c.require(set(reused) == set(book['pilot_ids']), 'HTG1 exact prepared fixed twelve')
        engine, core = formal._training_authority(book['ptv_state'], dict(experiment='HTG1',
                          role_ids=book['ptv_roster']['roles'], full_authorized=True))
        scopes = [pilot_tasks.holdout_scope(role, specs[rid]['C9']) for rid, role in all_roles.items()]
        reader = full_runner.ScopedReader(core, list(all_roles.values()), scopes)
        rows, policies, group_files, measured_group = {}, {}, [], []
        base_remaining = verified['timing']['estimated_META_seconds']
        outer_remaining = verified['timing']['estimated_outer_seconds']
        for group, role_ids in sorted(book['policy_groups'].items()):
            clock.guard()
            started = time.perf_counter()
            stage = 'P2-META-hard-materials'
            arms = {arm: [] for arm in data.SHORT}
            cache = {}
            for rid in role_ids:
                clock.checkpoint(stage, group=group, roles_completed=len(rows), last_role=rid,
                                 groups_completed=len(policies))
                role = all_roles[rid]
                if rid in reused:
                    prepared = pilot_tasks.restore_prepared(role, reused[rid])
                else:
                    prepared = pilot_tasks.prepare_role(role, specs[rid], reader, engine, attempt,
                         book['ptv_state']['ptv_inventory'], cache, specs[rid]['C9']['forecast'])
                rows[rid] = prepared['prepared']
                query = data.read_meta(role, book['evaluation_entries'][rid], rows[rid])
                for arm in data.SHORT:
                    arms[arm].append(policy.from_prepared(prepared, query, arm))
            cache.clear()
            stage = 'P2-finite-gate-updates'
            details = {}
            for arm, roles in arms.items():
                clock.checkpoint(stage, group=group, arm=arm, roles_completed=len(rows), groups_completed=len(policies))
                fitted = policy.fit_policy(roles, engine.head, guard=clock.guard)
                details[arm] = dict(physical_eta=fitted.physical_eta.tolist(), task_eta=fitted.task_eta.tolist(),
                                    audit=fitted.audit)
            torch.cuda.synchronize()
            marker_path = attempt/'groups'/f'{group.replace("/", "-")}.json'
            c.immutable(marker_path, dict(passed=True, group=group, roles=role_ids,
                                          preparations={rid: rows[rid] for rid in role_ids}, arms=details))
            group_files.append(marker_path)
            policies[group] = {arm: {k: details[arm][k] for k in ('physical_eta', 'task_eta')} for arm in data.SHORT}
            measured_group.append(time.perf_counter()-started)
            remaining = (20-len(policies))*max(base_remaining/20, max(measured_group))+outer_remaining
            cumulative = clock.activity()+remaining
            clock.checkpoint(stage, groups_completed=len(policies), roles_completed=len(rows),
                             estimated_cumulative_seconds=cumulative)
            c.progress('HTG1-P2-group-complete', group=group, groups_completed=len(policies),
                       roles_completed=len(rows), estimated_cumulative_seconds=cumulative)
            if cumulative > forecast:
                raise TimeoutError('HTG1 measured source cost exceeds approved cumulative forecast gate')
        c.require(len(policies) == 20 and set(rows) == set(all_roles), 'HTG1 full frozen META policy matrix')
        clock.closing = True
        stage = 'P2-policy-closeout'
        log = attempt/'access-log.snapshot.jsonl'
        read_audit = _audit(clock.snapshot_log(log), rows, set(reused))
        result = attempt/'policies.json'
        c.immutable(result, dict(passed=True, experiment='HTG1', groups=policies, group_roles=book['policy_groups'],
                                 access=read_audit, activity_seconds=clock.activity()))
        marker = attempt/'complete.json'
        c.seal(marker, [result, contract, source, log, *group_files],
               experiment='HTG1', stage='HTG1-meta-policies-complete', groups=20,
               outer_training_authorized=True, actual_H_reads=0, hard_seconds=hard,
               forecast_seconds=forecast, activity_seconds=clock.activity())
        c.verify_receipt(marker)
        clock.checkpoint('P2-complete', complete=c.descriptor(marker))
    except BaseException as exc:
        clock.closing = True
        c.immutable(attempt/'stop.json', dict(passed=False, stage=stage, error=str(exc),
                    error_type=type(exc).__name__, traceback=traceback.format_exc(), activity_seconds=clock.activity()))
        clock.snapshot_log(attempt/'stop-access-log.jsonl')
        clock.checkpoint('stopped', failed_stage=stage, reason=str(exc))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt', type=int, choices=range(1, 100), required=True)
    parser.add_argument('--pilot-attempt', type=int, choices=range(1, 100), required=True)
    parser.add_argument('--pilot-sha', required=True)
    parser.add_argument('--hard-hours', type=float, required=True)
    parser.add_argument('--forecast-hours', type=float, required=True)
    args = parser.parse_args()
    run_meta(run.OUT/'meta'/f'a{args.attempt:02d}', run.OUT/'engineering'/f'p{args.pilot_attempt:02d}',
             args.pilot_sha, args.hard_hours*3600, args.forecast_hours*3600)
