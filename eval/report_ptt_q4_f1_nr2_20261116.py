"""Read-only NR2 evidence verification and Markdown closeout; no Torch import."""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import hashlib, json, os

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01/nr2/run-01'
REPORT = ROOT/'docs/proxytracer-ptt-full/Q4-F1-NR2-stable-pooling-engineering-report-20261116.md'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode()).hexdigest()


def ref(path):
    return dict(path=path.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def checked(item):
    assert set(item) == {'path', 'sha256'}
    path = ROOT/item['path']
    assert ref(path) == item, path
    return read(path) if path.suffix == '.json' else path


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write((json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode())
        stream.flush(); os.fsync(stream.fileno())
    return ref(path)


def fmt(v):
    return f'{v:.9g}'


def main():
    execution = read(OUT/'closeout/execution-complete.json')
    root = checked(execution['complete'])
    assert execution['returncode'] == 0 and root['passed'] and not root['production_started']
    p0 = checked(root['p0'])
    manifest = checked(p0['files']['source_manifest'])
    for row in manifest['files']:
        for key in ('live', 'archived'):
            assert ref(ROOT/row[key]['path']) == row[key], row
    expected_roster = {r['live']['path'] for r in manifest['files'] if r['live']['path'].startswith('eval/proxytracer_ptt_q4_f1_nr2/')}
    assert expected_roster == {p.relative_to(ROOT).as_posix() for p in (ROOT/'eval/proxytracer_ptt_q4_f1_nr2').glob('*.py')}
    original_stop = checked(p0['files']['original_stop'])
    assert original_stop['status'] == 'stopped'
    resources = checked(p0['files']['resources'])
    previous = checked(resources['inheritance'])
    assert previous['activity_seconds'] == resources['inherited_activity_seconds'] == 3322.48394
    book = checked(p0['files']['inventory'])
    roles = checked(p0['files']['roles'])
    role = roles['roles']['2']
    train_ids = set(role['expected_train_ids'])
    assert len(train_ids) == 60
    events = read(OUT/'control/access-events.json')
    lines = [json.loads(line) for line in (OUT/'journals/access.jsonl').read_text().splitlines()]
    assert events == [v['event'] for v in lines]
    previous_hash = None
    flat = []
    def flatten(row):
        flat.append(row)
        for sub in row.get('operations', []): flatten(sub)
    for number, row in enumerate(lines, 1):
        assert row['previous'] == previous_hash and row['sha256'] == digest(row['event'])
        assert row['event']['sequence'] == number
        previous_hash = row['sha256']; flatten(row['event'])
    accesses = [v for v in flat if 'session_id' in v and 'side' in v]
    assert accesses
    for row in accesses:
        assert row['split'] == 'train' and row['session_id'] in train_ids
        assert row['inner_repeat'] == 2 and row['scope_id'] == 'S1-DOM-vless-1'
        if row['side'] == 'pre': assert row['phase'] == 'A' and row['arm'] == 'Full-P'
        assert row.get('outer_test_reads', 0) == 0
    source_refs = [v['source'] for v in accesses if 'source' in v]
    for value in {v['path']: v for v in source_refs}.values():
        assert ref(ROOT/value['path'])['sha256'] == value['sha256']
    pool = checked(root['pooling']); synthetic = checked(root['synthetic'])
    real = {key: checked(value) for key, value in root['real'].items()}
    timing = checked(root['timing']); budget = checked(root['budget'])
    assert pool['passed'] and synthetic['passed'] and timing['passed']
    assert all(r['passed'] and r['validation_reads'] == r['test_reads'] == 0 for r in real.values())
    assert root['physical_disposable_A_updates'] + root['physical_disposable_B_updates'] == 25
    case_rows = []
    for home in sorted((OUT/'comparisons').iterdir()):
        value = read(home/'complete.json'); assert value['passed']
        if 'evidence' in value: checked(value['evidence'])
        case_rows.append(value)
    assert len(case_rows) == 8
    for value in timing['receipts'].values():
        endpoint = checked(value)
        assert endpoint['passed'] and not endpoint['production_complete']
        for row in endpoint['step_audits']:
            assert row['audit']['pooling_policy'] == resources['pooling_policy']
    gpu_samples = checked(execution['samples'])
    assert not list((OUT/'stops').glob('*.json'))
    counters = Counter((v['operation'], v['side']) for v in accesses)
    verification = put(OUT/'closeout/independent-results-audit.json', dict(passed=True,
        metadata_and_saved_evidence_only=True, model_or_tensor_loads=0, new_optimizer_steps=0,
        source_files=len(manifest['files']), source_roster_exact=True,
        original_stop=p0['files']['original_stop'], original_stop_preserved=True,
        top_level_journal_events=len(events), nested_events=len(flat), access_events=len(accesses),
        unique_training_parents=len({v['session_id'] for v in accesses}),
        pre_only_phase_A=True, all_reads_legal_i2_train=True, validation_reads=0, test_reads=0,
        source_references_verified=len({v['path'] for v in source_refs}),
        cases=8, disposable_optimizer_updates=25, production_started=False,
        access_counts=[dict(operation=k[0], side=k[1], count=n) for k,n in sorted(counters.items())],
        complete=execution['complete'], execution=ref(OUT/'closeout/execution-complete.json')))
    rows = []
    coords = []
    for key, value in real.items():
        for phase in ('B', 'A'):
            a = value[phase]
            rows.append(f"| {key} | {phase} | {a['visits']} | {a['loss']:.9f} | {fmt(a['gradient_max_abs'])} | {fmt(a['parameter_max_abs'])} | 通过 |")
        a = value['A']['NR1_coordinate']['sides']; left, right = a['left'], a['right']
        coords.append(f"| {key} | {fmt(left['gradient_after_clip'])} | {fmt(right['gradient_after_clip'])} | {fmt(abs(left['final']-right['final']))} |")
    buckets = []
    for b in timing['buckets']:
        buckets.append(f"| {b['label']} | {b['cold_seconds']:.3f} | {b['warm_min_seconds']:.3f}–{b['warm_max_seconds']:.3f} | {b['endpoint_total_seconds']:.3f} |")
    layout = timing['eval_layout']; rb = timing['typed_snapshot_readback']
    now = datetime.now(timezone.utc)
    activity = resources['inherited_activity_seconds'] + (now-datetime.fromisoformat(resources['start'])).total_seconds()
    full_estimate = activity + budget['conservative_remaining_seconds']
    report = f'''# Q4-F1-NR2：固定次序分段汇聚数值修订与工程验收报告

日期：2026-11-16。范围：源内工程先导；**完整业务训练尚未启动，本轮没有新的F1／CE／Brier成绩。**

## 1. 结项结论

批准的单一候选`ordered-parent-segment-fp64-accumulate-v1`已完成R0—R5：局部CUDA算子、完整融合合成A/B、三次预登记真实B30前缀＋A6、三桶稳态计时、typed checkpoint与正常eval布局核验全部通过原门。共25次可丢弃优化器更新，工程端点不能用于生产初始化。

这解决了本轮登记范围的retain／two-pass数值验收问题；不撤销原停止，不声称整个GAT／CUDA程序逐位确定，也不声称分类性能已经改善。原Q4-F1与NR1源码、停止和结果保持原样。

## 2. 继承问题与修订目的

原Q4-F1真实A6比较曾在`transport.projector.0.weight[124,97]`出现约1.239907e-4一步参数差，超过原`atol=rtol=1e-4`。NR1的一次复核没有再次超门，但证明了约1e-9量级的近零梯度差会被原AdamW的一步归一化放大；clip前全局范数小于5，不能将其解释为梯度裁剪造成。

NR2只改变访问汇聚的浮点执行：替代重复parent索引上的`index_add`，按固定parent段及微批顺序求和。没有增加另一数值候选、改变AdamW的eps／学习率、跳过projector、改变clip或放宽验收门。

继承封存活动3322.48394秒（55分22.484秒）；用户追加45分钟后累计硬上限6300秒（105分钟），保留300秒收尾。新增活动从UTC 07:28:45开始计算，用户等待不计入。

## 3. 数值政策与模型设置

先以原FP32生成包权重，再保留原FP32逐包乘积；只在求和临时量中使用FP64：

\\[
w_p=\\operatorname{{FP32}}[1/(F_i n_{{if}})],\\qquad
z_p=\\operatorname{{FP32}}(w_ph_p),\\qquad
H_i=\\operatorname{{FP32}}\\left[\\sum_{{k\\uparrow}}\\sum_{{p\\in i\\cap k}}^{{\\rm fixed}}\\operatorname{{FP64}}(z_p)\\right].
\\]

两遍回放的伴随仍为原FP32的`w_p*g_parent`。没有以FP64重新计算权重，没有额外除以连接数、包数或访问数，也没有改变包送入编码器的顺序。

| 项目 | 本轮固定配置 |
|---|---|
| 任务 | DOM5，VLESS；仅原i2合法训练成员用于工程 |
| 编码与融合 | 原29字段／五专家PTT128＋STAT178编码64；192维融合及直接统计分支 |
| 归一化 | 原FixedPopulation BN、同折训练post codec与STAT尺度 |
| 数值 | 模型参数／输入／损失／AdamW状态FP32；仅汇聚内部FP64，输出FP32 |
| 包处理 | 基础包预算512，2048包微批；自然presence与原连接等权 |
| A | 四view、mask0.15、温度0.2，真实同次访问配对，原合法负例；分类路径冻结且不执行 |
| B | 原post类等质量CE；分类路径及统计分支正常更新 |
| 优化器 | AdamW；A学习率0.0003，B学习率0.00015，decay1e-4；clip5，dropout0.3 |
| seed | 20261112；R3固定同一i2初始化与成员，独立建立副本 |
| 比较门 | 原loss门1e-5；参数／梯度／logits／AdamW张量atol=rtol=1e-4；固定buffer与RNG按原规则精确比较 |
| 新身份 | `typed_q4_f1_nr2`及新pooling policy；旧loader资格不替代本轮 |

环境未安装或升级依赖：Pytorch312，Torch {root['runtime']['torch']}，CUDA {root['runtime']['cuda']}，pandas {root['runtime']['pandas']}，pyarrow {root['runtime']['pyarrow']}，{root['runtime']['gpu']}。

## 4. 实施次序与计数

| 阶段 | 内容 | A更新 | B更新 | 结果 |
|---|---|---:|---:|---|
| R0 | 继承旧封存、权限成员及新源码冻结 | 0 | 0 | 通过 |
| R1 | CUDA局部算子、CPU／CUDA64参考及伴随 | 0 | 0 | 通过 |
| R2 | 合成完整融合retain／two-pass，各A/B一组 | 2 | 2 | 通过 |
| R3 | 固定三次B30前缀＋A6，每组双执行 | 6 | 6 | 全三次通过 |
| R4 | A60三步、J-S B30三步、J-P B30三步及读回 | 3 | 6 | 通过 |
| 合计 | 全部为工程更新 | 11 | 14 | 25次 |

附加CPU局部单元检查10项通过；CUDA合成fit接口检查拒绝15种错误身份，确认工程A不能初始化生产B，检查本身无优化器更新。R1没有实际训练访问读取。

## 5. 局部算子结果

- 对独立CPU64参考最大误差：{pool['forward_cpu_fp64_max_abs']}。
- 对独立CUDA64参考最大误差：{pool['forward_device_fp64_max_abs']}。
- 三次伴随最大误差：{pool['vjp_max_abs']}；三次固定输入重放逐位相同。
- 覆盖单包、不等长parent、跨微批parent、尾包、局部无parent、多连接、缺失专家零坐标及正负抵消。
- 原FP32权重质量的最大舍入差为{fmt(pool['original_weight_mass_max_abs'])}；没有借本轮改写原权重。

这只验证局部算子，不将局部逐位重放提升为整模型确定性结论。

## 6. 三次真实完整对照

每次均执行原i2、同一B30成员、同一A6成员及seed。比较全部model与transport参数和梯度，AdamW所有状态、固定buffer／counter、RNG、访问表征及B logits；不是仅检查历史失败坐标。

| 次数 | 阶段 | 访问数 | loss（工程目标） | 最大梯度绝对差 | 最大参数绝对差 | 原完整门 |
|---|---|---:|---:|---:|---:|---|
{chr(10).join(rows)}

三个A的最大参数差均小于1e-4；三个B也全部通过原逐元素门。R3不是分类测试，loss不对应新的业务性能。

历史失败坐标的实际数值：

| 次数 | retain clip后梯度 | replay clip后梯度 | 一步参数绝对差 |
|---|---:|---:|---:|
{chr(10).join(coords)}

**近零梯度差仍然存在**，第一组甚至出现小量正负号差异；因此不能说已消除所有反向浮点差异。三次固定测试均达原门，支持该执行政策进入完整源内比较，不能保证任意后续更新都相同。

## 7. 推理布局及typed封存

| 检查 | 最大logit绝对差 | 结论 |
|---|---:|---|
| 2048对1024包eval微批 | {fmt(layout['packet_partition_max_abs'])} | 通过 |
| 同一训练父访问拆分批次 | {fmt(layout['parent_batch_split_max_abs'])} | 通过 |
| 父访问排列 | {fmt(layout['parent_permutation_max_abs'])} | 通过 |
| 新typed B构建／FixedBN／严格恢复后读回 | {fmt(rb['maximum_abs_logit_error'])} | 通过 |

只用30个合法训练post做这些重放，没有读取验证post、验证pre或外层重复1。工程A只初始化同政策的工程J-P，工程typed B按production用途加载会被拒绝。读取没有增加优化器步骤，也没有改变live模型状态／模式或固定buffer。

## 8. CUDA与计时

下表冷步为第一步，暖步只取第二、第三步。端点总耗时包含该端点准备及封存，但不代表全轮所有固定开销。

| 桶 | 冷步秒 | 暖步秒范围 | 三步端点总秒 |
|---|---:|---:|---:|
{chr(10).join(buckets)}

父进程2秒间隔的整卡采样：平均利用率{execution['gpu']['mean_percent']:.2f}%，峰值{execution['gpu']['peak_percent']:.0f}%，峰值显存{execution['gpu']['peak_memory_MiB']:.0f} MiB。该均值覆盖合成、真实比较、构建、封存与CPU间隙，不等于纯训练kernel利用率，也不包括此前开发时间。

本轮未另开并行模型、CUDA Graph或改变微批来追求利用率；其目标是保持原训练等价性。A60四view的回放约11秒／步，B30约1.5—1.8秒／步，显著不同，不能用B桶成本外推A。

## 9. 权限、来源与独立核验

独立元数据检查已验证{len(manifest['files'])}份live／archive源码及目录名单，原停止SHA保持不变；验证{len(events)}条顶层hash链事件、{len(flat)}条展开事件，{len(accesses)}条含session／side的访问记录均属于原i2的60个合法训练父访问。pre仅在A、Full-P出现。相关底层缓存／事件来源的SHA逐份复核。

没有重新扫描PCAP，没有验证／外层读取，没有新业务评分；保存的张量证据仅作hash核验，此独立收尾不加载模型／核张量，也不执行forward。

## 10. 活动与完整轮预算建议

执行完成封存时累计活动{execution['activity_seconds']:.3f}秒（{execution['activity_seconds']/60:.2f}分钟）；截至本报告生成计时点累计约{activity/60:.2f}分钟，仍在105分钟先导内。最终可继承活动以另存的结项账本为准，包含本报告与最后核验，不用较早执行快照少计收尾。

原下一阶段是完整三内折：3份A100（300更新）＋6份B100（1200更新），全部新训练；工程资产不能冒充正式端点。90次内折验证post只在全部正式模型封存后读取；外层重复1仍需另立合同。

采用本轮暖步最大值A={budget['A_step_seconds']:.3f}秒、B={budget['B_step_seconds']:.3f}秒，纯更新估计约{(300*budget['A_step_seconds']+1200*budget['B_step_seconds'])/60:.1f}分钟；固定保守外推为1.35倍更新成本＋15分钟I/O、评价与收尾，剩余约{budget['conservative_remaining_seconds']/60:.1f}分钟（约2小时19分）。加当前活动，累计约{full_estimate/3600:.2f}小时，仍只是经验估计。

建议另行批准完整阶段累计**5小时硬上限、4小时保守预计门**，包含已发生先导并保留5分钟收尾。该预算建议不自动授权新训练；若新恢复合同的调度实现与最终报告成本使预计超门，先封存再报告。

## 11. 结论与下一节点

NR2的固定候选在登记的三次真实序列及其余工程范围内通过原数值门，已补齐本轮P1的算子／融合／布局／typed读回／计时证据。原停止有效；旧BN1、NR1及任何旧分类成绩不改写。

下一节点是完整三内折源内业务比较的预算确认与独立恢复合同。届时仍需从新政策的生产初始化完整训练，比较J-P与J-S及原E/H／STAT178参照。**不能由本次工程通过推断J-P超过纯post，更不能推断外层泛化。**

## 12. 主要产物

- 实现：`eval/proxytracer_ptt_q4_f1_nr2/`；报告生成／独立核验：`eval/report_ptt_q4_f1_nr2_20261116.py`。
- 工程根封存：`{execution['complete']['path']}`，SHA256 `{execution['complete']['sha256']}`。
- 独立核验：`{verification['path']}`，SHA256 `{verification['sha256']}`。
- 资源合同、冻结源码：`{p0['files']['resources']['path']}`、`{p0['files']['source_manifest']['path']}`。
- R1／R2／三次R3／三桶R4、8份逐例结果和首组完整张量证据均在本轮输出目录。
- 原停止：`{p0['files']['original_stop']['path']}`，SHA256 `{p0['files']['original_stop']['sha256']}`。
- 全部依赖版本、模型、损失、数据权限、AdamW与原门保持；内部求和FP64的数值变化已明确登记。
'''
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    with REPORT.open('x', encoding='utf-8', newline='\n') as stream: stream.write(report)
    activity = resources['inherited_activity_seconds'] + (datetime.now(timezone.utc)-datetime.fromisoformat(resources['start'])).total_seconds()
    assert activity < 6300
    closeout = put(OUT/'closeout/results-complete.json', dict(passed=True,
        status='engineering_complete_awaiting_full_budget', complete=execution['complete'],
        independent_audit=verification, report=ref(REPORT), report_builder=ref(Path(__file__).resolve()),
        activity_seconds=activity, hard_seconds=6300, inherited_activity_seconds=3322.48394,
        new_activity_seconds=activity-3322.48394, disposable_A_updates=11, disposable_B_updates=14,
        production_started=False, validation_reads=0, outer_test_reads=0, original_stops_preserved=True,
        full_budget_not_yet_approved=True))
    print(json.dumps(dict(passed=True,report=ref(REPORT),closeout=closeout,activity_seconds=activity), ensure_ascii=False))


if __name__ == '__main__': main()
