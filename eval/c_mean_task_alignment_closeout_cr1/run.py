"""CR1 independent closeout only. Never invokes a scientific worker or solver."""
import time
START = time.perf_counter()
import sys
sys.dont_write_bytecode = True
from pathlib import Path
import hashlib
import json
import os
import traceback
import uuid

from interfaces import progress_record, coordinator_record
from verify import Verifier, ORIGINAL, BASE, REPORT_SHA, encoded, inventory, require
import tests

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / BASE / 'closeout-cr1-01'
DOC = ROOT / 'docs/c-mean-task-alignment/full-rr2/closeout-cr1'
OLD = ROOT / ORIGINAL
CAP = 37800.0
LOCAL_CAP = 600.0
PLAN = 'plan/CMA1-closeout-CR1-interface-only-contract-20261021.md'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def write(path, value):
    path = Path(path).resolve()
    require(path.is_relative_to(OUT) or path.is_relative_to(DOC),
            'CR1 write outside new closeout output/report roots')
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with tmp.open('xb') as stream:
            stream.write(encoded(value) + b'\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def write_report(path, text):
    path = Path(path).resolve()
    require(path.is_relative_to(DOC), 'Report path not in new CR1 docs')
    path.parent.mkdir(parents=True, exist_ok=True)
    require(not path.exists(), 'Old CR1 report must not be overwritten')
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(text)
        stream.flush()
        os.fsync(stream.fileno())


class CloseoutJournal:
    """New CR1 records, not replacements for missing original terminal records."""
    def __init__(self, run_id):
        self.path = OUT / 'journal.jsonl'
        self.run_id = run_id
        self.count = 0
        self.last = '0' * 64
        self.receipts = []

    def append(self, event):
        a = dict(id=self.count + 1, run_id=self.run_id, prev_hash=self.last,
                 unix_ns=time.time_ns(), event=event)
        a['hash'] = hashlib.sha256(encoded(a)).hexdigest()
        with self.path.open('ab') as stream:
            stream.write(encoded(a) + b'\n')
            stream.flush()
            os.fsync(stream.fileno())
            byte_end = stream.tell()
        self.count += 1
        self.last = a['hash']
        r = dict(event_id=self.count, entry_hash=a['hash'], byte_end=byte_end,
                 run_id=self.run_id, durably_committed=True)
        self.receipts.append(r)
        write(OUT / 'receipts.json', dict(run_id=self.run_id, entries=self.receipts,
              original_journal_modified=False, original_terminal_receipts_reconstructed=False))
        self.verify()
        return r

    def verify(self):
        previous = '0' * 64
        byte_end = 0
        count = 0
        with self.path.open('rb') as stream:
            for raw in stream:
                require(raw.endswith(b'\n'), 'CR1 journal incomplete tail')
                a = json.loads(raw)
                material = {k: v for k, v in a.items() if k != 'hash'}
                require(a['run_id'] == self.run_id and a['id'] == count + 1 and
                        a['prev_hash'] == previous and
                        hashlib.sha256(encoded(material)).hexdigest() == a['hash'],
                        'CR1 journal hash chain failed')
                byte_end += len(raw)
                r = self.receipts[count]
                require(r['byte_end'] == byte_end and r['entry_hash'] == a['hash'] and
                        r['event_id'] == a['id'], 'CR1 durable receipt failed')
                previous = a['hash']
                count += 1
        require(count == self.count, 'CR1 journal/receipt count mismatch')
        return dict(passed=True, entries=count, last_hash=previous, valid_bytes=byte_end)


def main():
    require(not OUT.exists(), 'Existing CR1 attempt must be preserved; no automatic rerun')
    require(not DOC.exists(), 'Existing CR1 report directory must be preserved')
    OUT.mkdir(parents=True)
    run_id = uuid.uuid4().hex
    observations = {}
    for name in ('finalization.json', 'cost-ledger.json', 'coordinator-state.json', 'completion.json'):
        observations[name] = float(read(OLD / name)['activity_seconds'])
    last = [x for x in (OLD / 'logs/coordinator.stdout.log').read_text(encoding='utf-8').splitlines()
            if x.strip()][-1]
    stdout = json.loads(last)
    observations['logs/coordinator.stdout.log:last'] = float(stdout['activity_seconds'])
    inherited = max(observations.values())

    def activity():
        return inherited + time.perf_counter() - START

    def guard():
        require(time.perf_counter() - START < LOCAL_CAP, 'CR1 finite local 10-minute limit reached')
        require(activity() < CAP, 'Unchanged full cumulative 10.5-hour budget reached')

    def ledger(stage):
        current = activity()
        write(OUT / 'cost-ledger.json', dict(run_id=run_id, stage=stage,
              inherited_highest_observed_activity_seconds=inherited,
              original_observations=observations,
              new_closeout_activity_seconds=time.perf_counter() - START,
              cumulative_activity_seconds=current, full_cap_seconds=CAP,
              conservative_gate_seconds=30240.0, local_safety_limit_seconds=LOCAL_CAP,
              prior_unobserved_process_exit_tail_not_reconstructed=True,
              final_write_and_process_teardown_tail_not_exact_exit=True,
              new_training=0, new_prediction=0, new_scoring=0,
              within_original_cap=current < CAP))

    journal = CloseoutJournal(run_id)
    verifier = Verifier(ROOT, guard)
    try:
        original_state = read(OLD / 'coordinator-state.json')
        original_final = read(OLD / 'finalization.json')
        require(original_state['state'] == 'stopped' and original_final['complete'] is False,
                'Original stopped state changed before closeout')
        before = inventory(OLD)
        write(OUT / 'old-output-inventory-before.json', before)
        contract = dict(version='CMA1-closeout-CR1-interface-only-v1', run_id=run_id,
            plan=PLAN, plan_sha256=digest(ROOT / PLAN), original_run=ORIGINAL,
            original_run_id=original_final['run_id'], original_run_state='stopped',
            original_finalization_complete=False, original_report_sha256=REPORT_SHA,
            original_observations=observations, inherited_activity_seconds=inherited,
            historical_access_audit_complete=False, old_stops_not_relabelled=True,
            no_original_worker_terminal_receipts_reconstructed=True,
            only_two_record_interfaces_changed=True, model_loss_permissions_gates_unchanged=True,
            no_experiment_imports_or_worker_launch=True, new_training=0,
            new_prediction=0, new_scoring=0, actual_H_pre_reads=0,
            target_U_training_numeric_reads=0, full_cap_seconds=CAP,
            local_safety_limit_seconds=LOCAL_CAP)
        write(OUT / 'contract.json', contract)
        code = {p.relative_to(ROOT).as_posix(): digest(p)
                for p in sorted(Path(__file__).parent.glob('*.py'))}
        code[PLAN] = digest(ROOT / PLAN)
        write(OUT / 'execution-code.json', dict(files=code))
        journal.append(coordinator_record(dict(type='independent_closeout_registered',
            run_id=run_id, original_run_id=original_final['run_id'],
            derived_from_sealed_artifacts=True, no_old_terminal_message_replay=True),
            activity_seconds=activity()))
        ledger('registered')

        engineering = tests.run(ROOT, OUT / 'synthetic-interface-tests')
        require(engineering['passed'] is True, 'CR1 record-interface tests did not pass')
        write(OUT / 'interface-tests.json', engineering)
        guard()
        journal.append(progress_record(dict(interface_tests_passed=True),
            stage='record_interface_tests_complete', pid=os.getpid(), unix=time.time(),
            continuation_seconds=time.perf_counter() - START,
            activity_seconds=activity(), pilot_seconds=0.0))
        ledger('record_interfaces_verified')

        scientific = verifier.scientific()
        write(OUT / 'scientific-verification.json', scientific)
        audit = verifier.journal()
        write(OUT / 'original-journal-verification.json', audit)
        # Authenticate, do not resend, the exact two historical error records.
        failure = verifier.old_read('failures/coordinator.json')
        worker_log = verifier.path(verifier.old_name('logs/worker.stderr.log'))
        verifier.digest(verifier.old_name('logs/worker.stderr.log'))
        require("multiple values for keyword argument 'activity_seconds'" in
                worker_log.read_text(encoding='utf-8'), 'Original worker error not preserved')
        require("multiple values for keyword argument 'cumulative_snapshot'" in failure['reason'],
                'Original coordinator error not preserved')
        for name in ('finalization.json', 'coordinator-state.json', 'cost-ledger.json',
                     'progress.json', 'completion.json', 'logs/coordinator.stdout.log'):
            verifier.digest(verifier.old_name(name))
        gaps = dict(original_worker_terminal_message_observed=False,
            original_worker_error_receipt_observed=False,
            original_worker_error_snapshot_reconstructed=False,
            original_coordinator_state='stopped', original_finalization_complete=False,
            historical_IT1_16_scope_access_gap_preserved=True,
            previous_rejected_observation_gaps_preserved=True,
            historical_access_audit_complete=False,
            original_final_scientific_audit_closed_event=747,
            accepted_existing_API_journal_verified=True,
            OS_wide_access_proof=False)
        write(OUT / 'inherited-gaps.json', gaps)
        verified = verifier.recheck()
        after = inventory(OLD)
        require(before == after, 'Original output file set/size/mtime changed during closeout')
        for p, h in code.items():
            require(digest(ROOT / p) == h, 'CR1 code/contract changed during execution')
        preservation = dict(verified, original_file_inventory_unchanged=True,
            original_output_files=len(before), original_stops_preserved=True,
            original_source_indices_verified=True, files=dict(verifier.files))
        write(OUT / 'preservation-verification.json', preservation)
        journal.append(coordinator_record(dict(type='existing_scientific_artifacts_verified',
            tasks=180, alignment_endpoints=540, original_worker_terminal_message_observed=False,
            original_run_still_stopped=True, source_tasks=120, outer_roles=60,
            H_predictions=10080, historical_access_audit_complete=False),
            activity_seconds=activity()))
        ledger('all_existing_seals_verified')
        require('torch' not in sys.modules and 'sklearn' not in sys.modules,
                'Unexpected scientific runtime imported by record-only closeout')

        report_path = DOC / 'complete-report-20261021.md'
        report = f'''# CMA1 CR1：收尾接口修复与独立结项报告

## 结项结论

状态：`closeout_complete_scientific_outputs_preserved`。

原实验的业务计算、阶段封存和报告已完成；CR1 仅修复并验证完成通知与错误上报的记录接口，对既有封存形成独立关闭确认。**没有重训、重预测、重评分，没有改动模型、损失、数据权限、正则或数值验收门。**

原运行仍保持 `stopped`、`finalization.complete=false`，两处 TypeError、旧停止记录和审计缺口均原样保留。新状态不表示原 worker 当时正常退出，也不补造原 worker_done／worker_error 回执。

## 1. 修复内容

- 完成通知原先将调用者的 activity_seconds 与接口固定字段重复传给 dict。CR1 的 progress_record 单独构造规范字段，保留完整 reported_fields；权威计时不被调用者覆盖。
- 错误上报原先将消息已有的 cumulative_snapshot 再次显式传给 dict，掩盖了第一项异常。CR1 的 coordinator_record 单次合并，保留原消息；父计时权威，累计快照仍是累计快照，不重算为增量。
- 旧封存源码没有原位修改。新版本从已核验源码只提取两个函数 AST，仅替换两处消息记录构造器；模型、数值函数和训练入口不加载。
- 合成回归测试在独立目录完成：先重现旧错误，再验证新接口及持久回执。测试事件不是原运行的历史访问证据。

## 2. 既有产物核验

| 项目 | 本次核验结果 |
| --- | --- |
| 作用域 | 180，含 120 源内任务、60 正式角色 |
| 新方法物理 LR／校正端点 | 540／540，原验收记录全部合格 |
| 复用兼容索引 | 72 项，保持原字节、指纹与证书 |
| 正式 H 封存 | 七臂、10,080 行、480 不同访问、30 内容 |
| 原源码／历史保存证明 | SHA 核验通过 |
| 所核验文件 SHA | {len(verifier.files)} 个路径通过，并于收尾复核不变 |
| 原输出目录清单 | {len(before)} 个文件的路径、大小、mtime 保持不变 |
| 原 journal／回执 | 748 条连续哈希链／746 回执，逐项匹配 |
| 本次训练／预测／评分 | 0／0／0 |

六大科学封存、全部任务直接引用及模型／校正／轨迹、原报告已逐字节核验；深层 C-oof pool/cloud 继承原封存和兼容证明，未宣称重新扫描全部历史载荷。PT 只作 SHA 验证，未反序列化；没有运行 CUDA 或训练求解器。

原报告 SHA：`{REPORT_SHA}`。五项正式比较、99% 区间、10,000 次内容 bootstrap 与 C 实践筛查原样保留，未重新计算。

## 3. 原结果未改变

P-Align 的正式 F1_U 为 86.1254%，L-P 为 85.8950%，S 为 84.1563%。P-Align−S 的预定区间为正；相对原 L-P、Raw 和组级对照的新增收益未建立。CR1 是工程结项，不改变这些科学结论。

注意 L-P 指 CC1 的 CC-P-V，不与旧 H96/PQ2 确定性 P-small 混称。

## 4. 停止与审计缺口继续保留

- 原完成通知的 activity_seconds 冲突、错误上报的 cumulative_snapshot 冲突及原 stopped 终态均不改写。
- 原 worker_done 和被接受的 worker_error 终态消息缺失；CR1 没有伪造或重发这些旧回执。
- 旧 IT1 的 16 项初始化访问日志缺口、此前中断／拒绝观察缺口不补造。
- 本次验证支持已有 API 日志与封存的一致性，不是 OS 级全访问证明；historical_access_audit_complete 仍为 false。
- 新 journal 只记录 CR1 当下的核验与关闭事件，与原 run_id 分开。

## 5. 活动记账

继承原终态文件及 stdout 中的最高已观察活动：{inherited:.9f} 秒；不退回较早 completion 记录，不归零，不重计旧训练。

报告写入前本次 CR1 活动约 {time.perf_counter()-START:.3f} 秒，累计观测约 {activity():.3f} 秒；最终观测以新目录 cost-ledger.json 为准，仍受原 37,800 秒（10.5 小时）上限约束。原进程退出尾差及本次最后写盘／退出尾差没有被伪造为精确计时。

## 6. 交付与复核

- 新代码：`eval/c_mean_task_alignment_closeout_cr1/`。
- 新合同：`plan/CMA1-closeout-CR1-interface-only-contract-20261021.md`。
- 新输出：`{OUT.relative_to(ROOT).as_posix()}`。
- 核验文件：interface-tests.json、scientific-verification.json、original-journal-verification.json、preservation-verification.json、inherited-gaps.json。
- 新结项：completion.json、seal.json、journal.jsonl、receipts.json、cost-ledger.json。
- [原结果核查及完整业务分析](../engineering-r1/results-review-20261021.md)。

本报告和新结项是从既有封存派生的独立关闭记录，不属于原运行的报告封存，不替代或修改原失败终态。
'''
        write_report(report_path, report)
        guard()
        require(before == inventory(OLD), 'Original outputs changed while reporting')
        artifacts = [p for p in OUT.rglob('*') if p.is_file() and p.name not in {
            'cost-ledger.json', 'journal.jsonl', 'receipts.json', 'progress.json'}]
        seal = dict(passed=True, files={p.relative_to(ROOT).as_posix(): digest(p) for p in artifacts},
                    report=report_path.relative_to(ROOT).as_posix(), report_sha256=digest(report_path),
                    derived_from_sealed_artifacts=True, historical_access_audit_complete=False,
                    original_run_state_preserved='stopped')
        write(OUT / 'seal.json', seal)
        receipt = journal.append(coordinator_record(dict(type='independent_closeout',
            state='closeout_complete_scientific_outputs_preserved',
            original_run_state='stopped', original_worker_terminal_message_observed=False,
            historical_access_audit_complete=False, seal_sha256=digest(OUT / 'seal.json')),
            activity_seconds=activity()))
        chain = journal.verify()
        write(OUT / 'completion.json', dict(passed=True,
            state='closeout_complete_scientific_outputs_preserved', run_id=run_id,
            original_run_id=original_final['run_id'], original_run_state='stopped',
            original_finalization_complete=False, historical_access_audit_complete=False,
            original_worker_terminal_message_observed=False, derived_from_sealed_artifacts=True,
            scientific_artifacts_mutated=False, training_replayed=False,
            new_training=0, new_prediction=0, new_scoring=0,
            seal_sha256=digest(OUT / 'seal.json'), closeout_receipt=receipt,
            journal_verification=chain, report=seal['report'], report_sha256=seal['report_sha256']))
        ledger('closeout_complete_scientific_outputs_preserved')
        guard()
        print(json.dumps(dict(state='closeout_complete_scientific_outputs_preserved',
            cumulative_activity_seconds=activity(), new_training=0,
            report=seal['report'], old_run_still_stopped=True), ensure_ascii=False))
    except BaseException as exc:
        error = coordinator_record(dict(type='independent_closeout_error',
            reason=str(exc), error_type=type(exc).__name__,
            cumulative_snapshot=True, traceback=traceback.format_exc(),
            original_run_untouched=True, automatic_retry=False), activity_seconds=activity())
        write(OUT / 'failure.json', error)
        journal.append(error)
        ledger('closeout_stopped')
        raise


if __name__ == '__main__':
    main()
