"""Recover the F1 closeout from the exact sealed endpoints, with no numerical decoding."""
from collections import Counter
import json
from pathlib import Path

from . import full_registry as reg, full_runner as runner


c = reg.c
STOP_REASON = 'Unexpected F1 numerical projection: RFD1_training_tensor'
LEGACY = {'RFD1_training_tensor': 'core', 'RFD1_native_M8': 'P_N'}


def _audit_legacy(rows, roles, state):
    """Check two legal historical read event types by their original direct capability."""
    cfg = state['ptv_inventory']['inherited_metadata']['cfg']
    historical = {r['id']: r for r in roles if r['is_historical_direction']}
    verified_hashes, verified, classified = set(), set(), []
    for row in rows:
        operation = row['operation']
        if operation == 'opaque_authentication':
            verified_hashes.add((row['path'], row['sha256']))
        if operation not in LEGACY:
            classified.append(row)
            continue
        role = historical[row['scope_id']]
        entry = cfg['entries'][role['id']][LEGACY[operation]]
        key = (role['id'], operation)
        c.require(key not in verified and entry['path'] == row['path'] and row['numeric'] is True
                  and row['data_scope'] == 'legal-training' and cfg['fixed'][entry['path']] == entry['sha256']
                  and (entry['path'], entry['sha256']) in verified_hashes, 'exact historical numeric training capability')
        c.checked(c.ROOT/entry['path'], entry['sha256'], 'independent old training input bytes only')
        if operation == 'RFD1_training_tensor':
            marker = c.auth_json(c.ROOT/entry['complete'], entry['complete_sha256'], 'old training bundle producer')
            c.require(row['level'] == 'source' and row['sha256'] == entry['sha256']
                      and marker['passed'] and marker['files'][entry['path']] == entry['sha256'],
                      'exact source training bundle previously sealed')
        else:
            meta = c.auth_json(c.ROOT/entry['metadata_path'], entry['metadata_sha256'], 'old Z167 M8 sidecar')
            c.require(row['rows'] == entry['expected_rows'] == 1152 and row['columns'] == entry['columns']
                      and row['filtered_before_materialization'] and meta['sha256'] == entry['sha256']
                      and set(row['filter_protocols']) == set(role['sources'])
                      and set(row['filter_contents']) == set(role['train_contents']), 'source-only historical M8')
        verified.add(key)
        # Only the in-memory dispatch flag changes, after verification. The
        # original event, including both numerical flags, stays in the seal.
        classified.append(dict(row, numeric=False))
    c.require(verified == {(rid, operation) for rid in historical for operation in LEGACY},
              'all and only registered historical baseline reads')
    return classified, dict(Counter(operation for _, operation in verified))


def _read_rows(path):
    return [json.loads(line) for line in c.fs(path).read_text(encoding='utf-8').splitlines()]


def _record(home):
    marker = home/'complete.json'
    seal = c.verify_receipt(marker)
    row = c.bound(seal, home/'record.json', 'sealed completed F1 record')
    return dict(row, complete=c.descriptor(marker))


def _report(path, data):
    t = data['timing']
    def minutes(key):
        return f'{t[key]/60:.2f} 分钟'

    lines = [
        '# PCST2-HOA1-FULL F0–F1 工程验收和预算', '',
        'F0 已认证 1,080 个历史分类端点、上一轮 16 个 C9 模型与 12 个 T 切分。'
        'F1 四部署固定样本完成 8 个 T/S 切分，新增 16 个 C9 生成器、8 个 C12 生成器和 8 个 Z167 分类头。'
        '12 个参照风险和训练尺度完成数值重放。13 项 CUDA／CPU 合成验收通过。', '',
        '## 停止与恢复', '',
        '第一次执行在拟合完成后的收尾审计停止。审计器未识别旧 RFD1 合法训练包与原 K00 M8 的读取记录。'
        '恢复按原冻结角色、训练内容、协议、路径、schema 和文件哈希重新认证两条记录，再重放审计。'
        '原始日志与停止收据保留。本次恢复只读取元数据与派生计时，模型、生成材料和数值端点均原样复用。', '',
        '## 分项实测', '',
        '| 项目 | P90 |', '| --- | ---: |',
        f'| C9 单臂拟合 | {t["C9_per_arm_p90"]:.3f} 秒 |',
        f'| C12 两臂拟合与读回 | {t["C12_pair_p90"]:.3f} 秒 |',
        f'| T/S 切分非拟合部分 | {t["TS_nonfit_p90"]:.3f} 秒 |',
        f'| 分类角色非生成器部分 | {t["training_nonfit_p90"]:.3f} 秒 |', '',
        '| 伪目标 | C12 双臂及写盘 | 两臂 M8＋风险 | 两个新 LR | 原风险重放 |',
        '| --- | ---: | ---: | ---: | ---: |',
    ]
    for row in data['training']:
        p = row['phase_seconds']
        values = (p['C12_fits_and_archive'], p['M8_and_risk'], p['new_LR_wall'],
                  p['reference_risk_and_coordinate_replay'])
        lines.append('| '+row['role_id'].split('/')[-1]+' | '+' | '.join(f'{v:.3f} 秒' for v in values)+' |')
    lines += ['', '生成器、M64、M8 和新 LR 采用 CUDA float64。首次收尾停止时，F1 GPU 采样尚未落盘，'
              '本轮实测利用率和显存峰值记为缺失。固定 12 先导曾实测 GPU 平均 60.2%、峰值 74%，属于另一轮采样。', '',
              '## 预算及权限', '',
              f'本阶段新增活动 {minutes("engineering_seconds")}。包含固定 12 先导的累计活动为 {minutes("cumulative_seconds")}。'
              f'完整轮保守预计剩余 {minutes("remaining_conservative_seconds")}，累计 {minutes("projected_cumulative_seconds")}。'
              '预计保留原每角色 15 秒及 30 分钟评分、收尾预留，另按 T/S 非拟合 P90 计入 S 子面板。', '',
              '建议累计 5 小时硬上限、4 小时预计门，留 5 分钟收尾。正式轮从这些合格端点续接。'
              '实际 H、源内 query、query-pre 和目标 U 训练数值读取均为零。正式分类评价待预算确认。', '']
    c.require(not c.fs(path).exists(), 'immutable recovered engineering report')
    c.atomic(path, '\n'.join(lines).encode('utf-8'))


def recover():
    runner.bind()
    previous = reg.OUT/'engineering/f1-01'
    home = reg.OUT/'engineering/f1-r1'
    clock = runner._start(home)
    try:
        stop = c.read(previous/'stop.json')
        c.require(stop['passed'] is False and stop['stage'] == 'F1-independent-closeout'
                  and stop['error'] == STOP_REASON and not c.fs(previous/'complete.json').exists(),
                  'recognized existing stopped closeout only')
        f0_path = reg.OUT/'preparation/f0-01/complete.json'
        f0_desc = dict(path=c.rel(f0_path), sha256='596997c5b97c6934aa65f65a9c26a14514ac633e571a6f45d2f518d5e268188e')
        state, roster, _ = runner.load_preparation(f0_desc)
        roles = {r['id']: r for r in state['ptv_inventory']['roles']}
        scopes = {s['scope_id']: s for s in state['scopes']}
        roles = [roles[k] for k in roster['first_roles']]
        scopes = [scopes[k] for k in roster['first_scopes']]
        source = c.verify_receipt(previous/'source-complete.json')
        for name, digest in source['live'].items():
            c.checked(c.ROOT/name, digest, 'same sources as stopped F1 numerical run')
        access_path, stop_log = previous/'access-log.snapshot.jsonl', previous/'stop-access-log.jsonl'
        rows = _read_rows(access_path)
        after_stop = _read_rows(stop_log)
        c.require(after_stop[:len(rows)] == rows and len({row['session_id'] for row in rows}) == 1,
                  'same original numerical run audit')
        events, historical_reads = _audit_legacy(rows, roles, state)
        audit = dict(runner.audit_access(events, roles, scopes), verified_legacy_training_reads=historical_reads)
        training = [_record(previous/'roles'/c.digest(role['id'])[:20]) for role in roles]
        records = [_record(previous/'upstream/scopes'/scope['scope_id']) for scope in scopes]
        fits = [fit for row in records for fit in row['fits']]
        upstream = c.verify_receipt(previous/'upstream/complete.json')
        c.require(upstream['T_scopes'] == upstream['S_scopes'] == len(records) == 8 and len(fits) == 16
                  and len(training) == 4 and all(row['new_heads'] == row['generator']['fits'] == 2 for row in training)
                  and all(reg.member(upstream, reg.path(row['complete'])) == row['complete'] for row in records),
                  'exact already completed 8 T/S, 24 generators and 8 LR endpoints')
        synthetic = c.read(previous/'synthetic.json')
        c.require(synthetic['passed'] and synthetic['tests'] >= 13, 'original engineering synthetic acceptance')
        clock.closing = True
        timing = runner._timing(clock, fits, records, training, {'new_C9_keys': len({fit['key'] for fit in fits})})
        result = home/'engineering-results.json'
        data = dict(passed=True, audit=audit, training=training, upstream_fits=fits, upstream_records=records,
                    timing=timing, gpu=dict(status='original_process_samples_not_sealed'),
                    synthetic_tests=synthetic['tests'], no_model_or_kernel_tensor_decodes=True, no_fits=True)
        c.immutable(result, data)
        report = reg.DOC/'PCST2-HOA1-FULL-F0-F1-engineering-20261108.md'
        _report(report, data)
        complete = home/'complete.json'
        c.seal(complete, [f0_path, previous/'source-complete.json', previous/'synthetic.json', result, report,
                         previous/'stop.json', access_path, stop_log, previous/'upstream/complete.json',
                         Path(__file__), *(reg.path(r['complete']) for r in [*records, *training])],
               experiment=reg.EXPERIMENT, phase='F1', full_authorized=False, recovered_without_fitting=True,
               cumulative_seconds=clock.cumulative(), timing=timing, report=c.descriptor(report))
        c.verify_receipt(complete)
        clock.checkpoint('F1-recovered', complete=c.descriptor(complete))
        c.progress('HOA1-full-F1-recovered', complete=c.descriptor(complete), report=c.descriptor(report), timing=timing)
    except BaseException as exc:
        runner._stop(clock, 'F1-closeout-recovery', exc)
        raise


if __name__ == '__main__':
    recover()
