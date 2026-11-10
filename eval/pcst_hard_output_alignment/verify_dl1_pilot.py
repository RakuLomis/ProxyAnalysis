"""Independently read the DL1 pilot seals and summarize the fixed engineering panel."""

import argparse
from collections import Counter
import json
from statistics import mean

from . import downlink_runner as run


c, reg = run.c, run.reg


def verify(desc):
    run.bind()
    home = reg.path(desc).parent
    seal = reg.read(desc, 'DL1 accepted pilot completion for independent check')
    c.require(seal['passed'] and seal['stage'] == 'pilot-complete', 'DL1 independent complete pilot')
    c.verify_receipt(reg.path(desc))
    data = c.bound(seal, home/'results.json', 'DL1 independent pilot result')
    p0 = c.bound(seal, home/'P0-complete.json', 'DL1 independent metadata gate')
    contract = c.bound(p0, home/'contract.json', 'DL1 pilot scope policy')
    log = reg.member(seal, home/'access-log.snapshot.jsonl')
    events = [json.loads(line) for line in c.fs(c.checked(reg.path(log), log['sha256'],
                                                           'DL1 original read journal')).read_text('utf-8').splitlines()]
    run._audit(events, pilot=True)
    c.require(data['evaluation_test']['passed'] and data['synthetic'] == 6 and data['new_generator_fits'] == 0,
              'DL1 complete synthetic panel and no new generator fit')
    roles = {row['role_id']: run._reuse_role(row) for row in data['roles']}
    scopes = {row['scope_id']: row for row in data['diagnostics']}
    book = run.inventory()
    c.require(set(roles) == set(contract['role_ids']) and len(roles) == 4
              and set(scopes) == set(contract['scopes']) and len(scopes) == 8,
              'DL1 fixed pilot scope roster')

    witnesses = {}
    truth_events = {e['barrier']['sha256']: e for e in events if e['operation'] == 'RCA1_held_C_post_after_replay'}
    for sid, row in scopes.items():
        run.bound(seal, row['complete'])
        local = reg.read(row['complete'], 'DL1 original accepted diagnostic receipt')
        run.bound(local, row['pre_truth'])
        before = reg.read(row['pre_truth'], 'DL1 diagnostic forecast seal')
        proof = c.bound(before, reg.path(row['pre_truth']).with_name('pre-truth-proof.json'),
                        'DL1 frozen fit membership and forecasts')
        split = book['scopes'][sid]['split']
        role = book['scopes'][sid]['role']
        held = truth_events[row['pre_truth']['sha256']]
        c.require(proof['split'] == split and proof['truth_decoded'] is False and held['role_id'] == role['id']
                  and set(held['held_contents']) == set(split['held']) and row['paths'] == ['T', 'S']
                  and len(row['rows']) == 18, 'DL1 exact pretruth barrier and matched panel')
        for name in split['held']:
            opaque = c.digest(['RCA1-content', name])[:16]
            witness = proof['witnesses'][opaque]
            excluded = set(split['held']) if split['scheme'] == 'MIX' else {name}
            contents = set(role['train_contents']) - excluded
            c.require(set(witness['train_contents']) == contents and witness['train_rows'] == 8*len(contents)
                      and set(witness['source_protocols']) == set(role['sources'])
                      and witness['fit_audit']['accepted'], 'DL1 six-class witness train membership')
            witnesses.setdefault(role['id'], set()).add(tuple(sorted(contents)))
    c.require(len(truth_events) == len(scopes), 'DL1 exactly one legal C3-post score release per scope')

    reads = Counter()
    for event in events:
        if event['operation'] != 'PTV1_training_component_projection':
            continue
        rid, pack = event['consumer_role_id'], event['package']
        role = book['roles'][rid]
        contents = set(event['filter_contents'])
        c.require(rid in roles and event['filtered_before_numeric_materialization'], 'DL1 registered Arrow row filter')
        if pack.startswith('source-'):
            c.require(set(event['filter_protocols']) <= set(role['sources'])
                      and (contents == set(role['train_contents']) or
                           (pack == 'source-post' and tuple(sorted(contents)) in witnesses[rid])),
                      'DL1 exact legal source training or witness projection')
        elif pack == 'C-post':
            c.require(contents == set(role['C_contents']), 'DL1 C12 only summary fitting')
        else:
            c.require(pack == 'C-paired' and contents <= set(role['C_contents']) and
                      (len(contents) == 12 or any(contents == set(book['scopes'][sid]['split']['train'])
                       for sid, r in scopes.items() if r['role_id'] == rid)), 'DL1 registered C9/C12 pair projection')
        reads[pack] += 1
    return seal, data, reads


def report(desc):
    seal, data, reads = verify(desc)
    model_times = [r['seconds'] for r in data['roles']]
    scope_times = [r['seconds'] for r in data['diagnostics']]
    remaining = 356*max(15., max(model_times)) + 64*max(10., max(scope_times)) + 1200
    rows = [r for scope in data['diagnostics'] for r in scope['rows']]
    lines = [
        '# DL1 下行字节定向替换工程先导', '',
        '四个固定分类角色的八个 CUDA LR 已通过原数值验收。K00 原样替换、K00 及 HOA1 供体的原风险指纹均精确重放。'
        '两个新臂仅替换下行唯一字节和 wire 字节。冻结生成器复用，分类槽、标签、权重和尺度一致。', '',
        f'六项单元验收及一项完整的合成评分与封存时序验收通过。真实诊断完成八个固定 C9/C3 切分和 '
        f'{sum(r["witness_fits"] for r in data["diagnostics"])} 个源侧参考头。实际 H、query-post、query-pre、'
        'query 标签和目标 U 训练数值读取均为零。', '',
        '## 固定留出面板', '',
        '下表等权汇总切分内内容单元。T 路径使用合法同访问连接对，S 路径按同内容比较分布。'
        '边际是同一个固定参考头对真实业务与校准业务竞争类的分数差。均值仅作先导描述。', '',
        '| 训练材料 | T 下行 W 标准化 CRPS | T 下行 U 标准化 CRPS | T 竞争边际 CRPS | S 竞争边际 CRPS |',
        '| --- | ---: | ---: | ---: | ---: |',
    ]
    for arm in ('K00', 'P', 'Perm'):
        t = [r for r in rows if r['arm'] == arm and r['path'] == 'T']
        s = [r for r in rows if r['arm'] == arm and r['path'] == 'S']
        values = [mean(r['physical_crps_std'][a] for r in t) for a in ('W_down', 'U_down')]
        values += [mean(r['margin_metrics']['vs_calibrated']['margin_crps'] for r in group) for group in (t, s)]
        lines.append('| ' + arm + ' | ' + ' | '.join(f'{x:.6f}' for x in values) + ' |')
    gpu = data['gpu']
    lines += ['', '## 工程计时', '',
              f'- 四个分类角色每个用时 {min(model_times):.2f}–{max(model_times):.2f} 秒。',
              f'- 八个 T/S 诊断切分每个用时 {min(scope_times):.2f}–{max(scope_times):.2f} 秒。',
              f'- 含保留的首次调度初始化停止，累计进程活动约 {seal["activity_seconds"]/60:.2f} 分钟。',
              f'- CUDA 利用率采样均值 {gpu["mean_utilization_percent"]:.1f}%，峰值 '
              f'{gpu["max_utilization_percent"]:.1f}%，PyTorch 峰值已分配显存 '
              f'{gpu["peak_allocated_bytes"]/2**20:.1f} MiB。',
              f'- 按较保守的单角色与单切分耗时，并加 20 分钟评分与收尾，完整轮剩余约 '
              f'{remaining/60:.1f} 分钟。',
              '', '完整业务效力仍由 360 角色真实源内 query 的两项预登记比较判断。', '']
    path = run.DOC/'DL1-P0-P2-engineering-20261109.md'
    c.atomic(path, '\n'.join(lines).encode('utf-8'))
    summary = dict(passed=True, pilot=desc, reads=dict(reads), estimated_remaining_seconds=remaining,
                   estimated_cumulative_seconds=remaining+seal['activity_seconds'], report=c.descriptor(path))
    result = reg.path(desc).parent/'P2-independent.json'
    c.immutable(result, summary)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('attempt', type=int)
    parser.add_argument('sha256')
    options = parser.parse_args()
    path = run.OUT/'engineering'/f'p{options.attempt:02d}'/'complete.json'
    report(dict(path=c.rel(path), sha256=options.sha256))
