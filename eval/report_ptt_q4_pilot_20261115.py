"""Read sealed Q4 pilot artifacts and produce a detailed, training-free report."""
from pathlib import Path
from collections import Counter
from datetime import datetime,timezone
import hashlib,json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/proxytracer-ptt-full/q4/run-01'
DOC=ROOT/'docs/proxytracer-ptt-full/Q4-pilot-and-MDN-diagnosis-20261115.md'


def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def ref(path):
    path=Path(path);return dict(path=path.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
def checked(reference):
    path=ROOT/reference['path'];assert ref(path)==reference
    return read(path)
def put(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    with path.open('xb') as stream:stream.write(raw)
    assert path.read_bytes()==raw
    return ref(path)
def visit_events(events):
    for row in events:
        if 'operations' in row:yield from visit_events(row['operations'])
        else:yield row


def main():
    started=datetime.now(timezone.utc)
    diagnostic_ref=ref(OUT/'diagnostic/complete.json');diagnostic=checked(diagnostic_ref)
    synthetic_ref=ref(OUT/'engineering/synthetic-training.json');synthetic=checked(synthetic_ref)
    timing_ref=ref(OUT/'engineering/real-timing.json');timing=checked(timing_ref)
    equivalence=checked(timing['real_equivalence'])
    assert diagnostic['passed'] and synthetic['passed'] and timing['passed'] and equivalence['passed']
    for reference in diagnostic['artifacts']:checked(reference)
    finals={};common=[]
    for reference in diagnostic['cases']:
        case=checked(reference)
        if case['case'].startswith('final-'):finals[case['case']]=case
        else:common.append(case)
    allfits=[];source_count=0
    for reference in timing['receipts']:
        fit=checked(reference);assert fit['passed'] and not fit['production_complete']
        source=checked(fit['source'])
        for entry in source['files']:
            assert ref(ROOT/entry['live']['path'])==entry['live']
            assert ref(ROOT/entry['archived']['path'])==entry['archived']
            source_count+=1
        for member in fit['snapshots'].values():assert ref(ROOT/member['path'])==member
        assert fit['pre_B_reads']==fit['test_reads']==fit['validation_reads']==0
        allfits.append(fit)
    a_fits=[]
    for level in ('inner','final'):
        a=read(OUT/'engineering'/level/'JP/A/complete.json')
        assert a['passed'] and not a['production_complete'] and a['physical_A_updates']==3
        assert ref(ROOT/a['asset']['path'])==a['asset']
        source=checked(a['source'])
        for entry in source['files']:
            assert ref(ROOT/entry['live']['path'])==entry['live']
            assert ref(ROOT/entry['archived']['path'])==entry['archived']
            source_count+=1
        a_fits.append(a)
    events=read(OUT/'control/access-events.json')
    previous=None;durable=[]
    for line in (OUT/'journals/access.jsonl').read_text(encoding='utf-8').splitlines():
        record=json.loads(line)
        payload=json.dumps(record['event'],sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()
        digest=hashlib.sha256(payload).hexdigest()
        assert record['previous']==previous and record['sha256']==digest
        durable.append(record['event']);previous=digest
    assert durable==events and all(row['sequence']==i+1 for i,row in enumerate(events))
    flat=list(visit_events(events));projections=[x for x in flat if x['operation'] in ('q4_field_projection','q4_stat_projection')]
    illegal=[x for x in projections if x['split']!='train' or (x['side']=='pre' and x['phase']!='A')]
    assert not illegal
    old=read(OUT/'p0/old-results.json');checked(old['q3']);checked(old['q2_p0'])
    # GPU samples are process-scoped observations, not active-kernel occupancy.
    process=[];samples=[]
    for path in sorted((OUT/'control').glob('*-process-closeout-*.json')):
        value=read(path);process.append(ref(path));samples.extend(r for r in value['samples'] if 'gpu_percent' in r)
    gpu=dict(samples=len(samples),mean_gpu_percent=sum(x['gpu_percent'] for x in samples)/len(samples),
        peak_gpu_percent=max(x['gpu_percent'] for x in samples),peak_memory_MiB=max(x['memory_MiB'] for x in samples))
    p=read(OUT/'control/resource-contract.json')
    elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(p['start'])).total_seconds()
    margins=[]
    for method in ('SV','PV'):
        case=finals['final-'+method]
        for condition in ('eval','bn_batch'):
            rows=checked(case['conditions'][condition])['margins']
            selected=[x for x in rows if x['truth']=='developer.mozilla.org']
            n=len(selected)
            margins.append((method,condition,*[sum(x[k] for x in selected)/n for k in
                                              ('margin','activation_component','bias_component')]))
    mode_rows=[]
    for method in ('SV','PV'):
        for condition,m in finals['final-'+method]['metrics'].items():
            mode_rows.append(f"| {method} | {condition} | {round(15*m['recall_by_class']['developer.mozilla.org'])}/15 | "
                f"{m['prediction_counts']['developer.mozilla.org']} | {m['macro_F1']:.4%} | {m['CE']:.6f} |")
    margin_rows=[f'| {m} | {k} | {z:.6f} | {a:.6f} | {b:.6f} |' for m,k,z,a,b in margins]
    f=timing['forecast'];bucket_rows=[]
    for level,values in timing['timing'].items():
        for key,steps in values.items():
            bucket_rows.append(f"| {level} | {key} | "+' / '.join(f'{x:.4f}' for x in steps)+' |')
    stop_refs=[ref(path) for path in sorted((OUT/'stops').glob('*.json'))]
    audit=dict(passed=True,status='pilot_complete_awaiting_production_contract',activity_seconds=elapsed,
        diagnostic=diagnostic_ref,synthetic=synthetic_ref,timing=timing_ref,real_equivalence=timing['real_equivalence'],
        old_results_unchanged=True,source_reference_checks=source_count,physical_new_A_updates=sum(x['physical_A_updates'] for x in a_fits),
        physical_new_B_updates=sum(x['physical_B_updates'] for x in allfits),frozen_diagnostic_updates=0,
        physical_production_fits=0,heldout_numerical_projections=0,illegal_projections=0,
        event_counts=dict(Counter((x['operation']+'.'+x['side']) for x in projections)),gpu=gpu,
        preserved_stops=stop_refs,process_closeouts=process,forecast=f,report_training_or_inference=False)
    auditref=put(OUT/'closeout/independent-audit.json',audit)
    text=f'''# PTT-Q4先导与MDN边界定位报告

日期：2026-11-15。状态：P0、冻结诊断、融合CUDA与真实训练侧工程先导完成；尚未运行完整DOM／URL训练矩阵，没有新的测试性能。

## 1. 最重要的发现

**Q3最终配对模型的MDN边界丢失与BN训练／推理状态失配高度相关。**固定原权重，只用原90个训练post：正常eval的MDN为0/15；仅开启encoder或分类头dropout均不能恢复；只切换到训练批BN统计并关闭dropout，恢复14/15。

P-V训练宏F1从51.64%到92.32%，CE从0.846607到0.271300。这里的92.32%是冻结权重在训练侧更换统计条件的诊断分数，**不是新的测试性能**，也不是配对优于纯post的正式结论。

原训练权重、原buffer与Q1—Q3成绩全部保持；不把测试切为train-mode，不利用测试样本重估BN。

## 2. 实验范围与数据

- VLESS的120个父访问：重复2／3／4的90访问为外层训练，重复1的30访问为外层测试。
- 三内层各60训练／30验证。DOM5与URL30属于同一批已知URL的新访问识别任务。
- 本轮冻结诊断仅读取训练post；工程数值仅读取合法训练post和Pair-A训练pre。验证／测试数值均未读取，未提取PCAP。
- 诊断5个模型：最终S-V／P-V B100，以及3个内层P-V Conservative B100。最终模型只有B100，没有可回选的B20／B50最终快照。
- 主矩阵仍为旧头字段S-V／P-V与新Joint-S／Joint-P；同划分STAT178-LR保留为参照。

## 3. 冻结诊断设计

共{diagnostic['forward_realizations']}个固定前向条件，耗时{diagnostic['seconds']:.2f}秒，0次更新：

1. 比较连续30访问分批与实际末轮3×30训练分批的eval输出。
2. 拆分encoder dropout、head dropout、全部dropout、BN-batch及完整train模式；四个随机模式各固定3seed。
3. 展开访问128维、LayerNorm、256维头部激活及MDN−Wiki margin。
4. 比较三个内层模型及最终模型在共同训练成员上的分类。

固定seed为2026111501、2026111502、2026111503。所有模式使用独立副本，BN修改只存在于诊断副本。

## 4. 全部模式结果：原90训练post

| 模型 | 条件 | MDN正确数 | 全90中预测MDN数 | 宏F1 | CE |
|---|---|---:|---:|---:|---:|
'''+ '\n'.join(mode_rows)+f'''

单独dropout未恢复P-V的MDN。BN-batch及三个full-train条件均为14/15；余下错误是MDN HTTP Guides Overview的同一训练访问。

## 5. 排除了哪些简单解释

**不是eval分批组装导致。**两布局均满足原atol=rtol=1e-4：S-V最大logit差2.384186e-6、P-V为1.668930e-6，均0/90预测改变。

**不是只改一个固定bias。**真实MDN的平均分数分解：

| 模型 | 条件 | MDN−Wiki margin | 激活贡献 | bias贡献 |
|---|---|---:|---:|---:|
'''+ '\n'.join(margin_rows)+'''

P-V切换BN后bias不变，激活贡献移动约+4.006025；eval的15个MDN margin全部为负，不是少数近零浮点翻转。pooled表示并非完全重合，但其类别几何也随BN状态明显改变。

**也不只是测试泛化。**内层i2/i3/i4在共同60训练访问中分别正确识别7/10、9/10、3/10个MDN；最终P-V在相同成员上均0/10。60→90成员、seed、A资产和轨迹仍混杂，尚未唯一定位哪一个BN层或统计形成过程。

## 6. 新融合模型及上下游接口

PTT原五专家、29字段、128维访问汇聚、512基础包预算均保留。新增完整合法W正载荷事件的STAT178：18总量／方向＋30长度＋30 IAT＋48直方图＋36方向段＋16累计形状。

统计分支为Linear178→64＋LeakyReLU；与PTT128拼接为192维，读出为LN192→Linear256→LeakyReLU→Dropout0.3→LinearK，并保留无bias的STAT178→K直接线性路径。

- Joint-S：仅post CE，全部模块联合更新。
- Joint-P：A以融合192维进行同访问pre/post对比学习，投影192→128→64；A不执行或更新分类头。B重置分类头与直接统计路径，全部模块以post CE联合微调。
- 旧A没有训练新统计分支，不能充当本轮融合A。
- 统计用完整同侧W事件，不由512包估计总量，不包含IP／端口／SNI／域名文本。run是访问方向段，不是原逐TCP stream FR。

## 7. CUDA与数值验收

环境保持Pytorch312，CUDA FP32训练，统计参考及尺度使用原CUDA64政策。合成训练{synthetic['cases_count']}案例通过，最大梯度差'''+f"{max(x['gradient_max_abs'] for x in synthetic['cases']):.3e}"+f'''，最大参数差{max(x['parameter_max_abs'] for x in synthetic['cases']):.3e}。

真实数据同分区retain／two-pass：

| 阶段 | 父访问 | 最大梯度绝对差 | 最大参数绝对差 | 结论 |
|---|---:|---:|---:|---|
| B | {equivalence['B']['visits']} | {equivalence['B']['gradient_max_abs']:.3e} | {equivalence['B']['parameter_max_abs']:.3e} | 通过 |
| A | {equivalence['A']['visits']} | {equivalence['A']['gradient_max_abs']:.3e} | {equivalence['A']['parameter_max_abs']:.3e} | 通过 |

统计分支每view一次、B头一次、A头零次；BN、RNG、AdamW状态与全部梯度均核验。只重放PTT VJP。双侧STAT178 CPU／CUDA重放最大绝对差'''+f"{max(x['maximum_abs_error'] for x in equivalence['CPU_CUDA_STAT178']):.3e}"+f'''。真实retain验收峰值allocated约{equivalence['peak_allocated_bytes']/1024**3:.2f}GiB，不是稳态训练的显存需求。

## 8. 工程修订及保留的停止记录

首次工程在任何模型更新前停止：PTT的post_events含额外columns／archived_post元数据，而B1引用只含path／sha256／rows，整字典比较不兼容。修订后核对三项核心字段及原columns schema，不读取归档H_post；原停止记录保留。

另一个数值细节在合成数据上被确认：恒定log浮点值的NumPy std可能为极小非零，CUDA std为0。生产尺度直接复用原B1 CUDA64 fit_scaler，保持常量scale=1、非恒定floor=0.001政策；NumPy只作独立参考，未更改科学模型。

逐row授权仍执行，审计按批次保留完整roster，并用追加哈希链持久化，减少反复重写全表。合成evaluation检查曾因异常类型断言过窄失败，仅修测试断言后12项通过；系统临时目录权限问题使用新workspace临时目录隔离。未调整依赖。

## 9. 实测分桶、活动与GPU

每个工程桶3次更新；第一步为冷步，后两步用于稳态外推。A／B都不是生产端点，不能混入正式成绩。

| 层次 | 阶段／方法 | 三步耗时，秒 |
|---|---|---|
'''+ '\n'.join(bucket_rows)+f'''

全轮预算前累计活动约{elapsed/60:.2f}分钟，包含开发、认证、失败、修复与收尾；未把人工等待/开发成本从当前保守时钟中扣除。工程资产为2份A短程、4份B短程，共6次A更新、12次B更新；冻结诊断另为0更新。

过程采样：GPU平均{gpu['mean_gpu_percent']:.2f}%、峰值{gpu['peak_gpu_percent']:.0f}%；驱动已用显存峰值{gpu['peak_memory_MiB']:.0f}MiB。该平均包括载入、认证、CPU统计、封存和等待，不是仅CUDA算子执行阶段的占用率。

## 10. 完整轮预算建议与当前关键节点

原矩阵最多28次B拟合、9000次B更新及8份A100。实测外推：

- B保守单步：{f['B_step_seconds']:.3f}秒；A保守单步：{f['A_step_seconds']:.3f}秒。
- 工程结点处预计剩余：{f['expected_remaining_seconds']/3600:.2f}小时；保守剩余：{f['conservative_remaining_seconds']/3600:.2f}小时。
- 工程结点处预计累计：{f['expected_cumulative_seconds']/3600:.2f}小时；保守累计：{f['conservative_cumulative_seconds']/3600:.2f}小时。
- 完整预算未批准，完整训练矩阵未启动；工程模型均不复用作生产初始化。

冻结诊断为BN一致性修订提供了比单纯加输入更直接的证据。建议下一步先独立登记训练／推理一致的BN处理合同，再决定如何与已验收融合结构组合；不能直接将BN-batch当部署推理，也不能把BN修改偷偷混入原输入对照。

如果保持原Q4合同运行完整矩阵，它能回答原BN政策下新增行为证据与配对程序的用途，但不会自动修复已确认的状态失配。无论选择哪条路线，新的完整预算均需按独立合同确定。

## 11. 来源与交付

- 计划：`plan/ProxyTracer-PTT-Q4-boundary-and-behavior-evidence-plan-20261115.md`。
- 新代码：`eval/proxytracer_ptt_q4/`。
- 冻结诊断：`outputs/proxytracer-ptt-full/q4/run-01/diagnostic/complete.json`。
- 真实验收：`engineering/real-equivalence/complete.json`；计时：`engineering/real-timing.json`。
- 独立核验：`closeout/independent-audit.json`。
- 全部停止记录、过程日志、原Q1—Q3产物保留；没有新的验证／测试分数。

报告仅整理封存，不启动新训练或推理。源引用检查{source_count}项通过；各新B资产heldout/pre-B读取为0，权限日志无越权投影。
'''
    DOC.parent.mkdir(parents=True,exist_ok=True)
    with DOC.open('x',encoding='utf-8') as stream:stream.write(text)
    report=ref(DOC)
    complete=put(OUT/'closeout/complete.json',dict(passed=True,status='pilot_complete_awaiting_confirmation',
        report=report,audit=auditref,diagnostic=diagnostic_ref,engineering=timing_ref,
        activity_seconds=(datetime.now(timezone.utc)-datetime.fromisoformat(p['start'])).total_seconds(),
        full_matrix_started=False,production_results_available=False,original_results_preserved=True))
    print(json.dumps(dict(complete=complete,report=report,forecast=f,gpu=gpu),ensure_ascii=False))


if __name__=='__main__':main()
