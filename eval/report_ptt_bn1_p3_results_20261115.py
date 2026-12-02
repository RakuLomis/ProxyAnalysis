"""BN1-P3 sealed-source-result report; no model loading, prediction or scoring."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os
from time import perf_counter

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/proxytracer-ptt-full/bn1/p3/run-01'
DOC=ROOT/'docs/proxytracer-ptt-full/BN1-P3-complete-results-20261115.md'
def ref(p):return dict(path=Path(p).relative_to(ROOT).as_posix(),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def checked(r):
    p=ROOT/r['path'];assert ref(p)==r
    return read(p) if p.suffix=='.json' else None
def put(p,v):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);raw=(json.dumps(v,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    with p.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    assert p.read_bytes()==raw
    return ref(p)


def main():
    report_started=perf_counter()
    complete_ref=ref(OUT/'complete.json');complete=checked(complete_ref);assert complete['passed']
    scores=checked(complete['score']);models=checked(complete['model_seal']);preds=checked(complete['predictions_seal'])
    assert len(complete['A_assets'])==3 and len(models['models'])==6 and len(preds['predictions'])==6
    As=[checked(r) for r in complete['A_assets'].values()];Bs=[checked(r) for r in models['models'].values()]
    assert sum(x['physical_A_updates'] for x in As)==300 and sum(x['physical_B_updates'] for x in Bs)==1200
    sources=0
    for endpoint in As+Bs:
        assert endpoint['production_complete'] and endpoint['fixed_buffer_proof']['passed'] and endpoint['fixed_buffer_proof']['counters_exact']
        source=checked(endpoint['source_manifest'])
        for row in source['files']:
            checked(row['live']);checked(row['archived']);sources+=1
        for r in endpoint['snapshots'].values():checked(r)
        if 'asset' in endpoint:checked(endpoint['asset'])
    events=read(OUT/'control/access-events.json');previous=None;durable=[]
    for line in (OUT/'journals/access.jsonl').read_text(encoding='utf-8').splitlines():
        item=json.loads(line);raw=json.dumps(item['event'],sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()
        assert item['previous']==previous and hashlib.sha256(raw).hexdigest()==item['sha256']
        previous=item['sha256'];durable.append(item['event'])
    assert durable==events
    def flatten(rows):
        for r in rows:
            if 'operations' in r:yield from flatten(r['operations'])
            else:yield r
    projections=[r for r in flatten(events) if r['operation']=='bn1_p3_field_projection']
    assert all(r['split'] in ('train','validation') and (r['side']=='post' or (r['split']=='train' and r['phase']=='A' and r['arm']=='Full-P')) for r in projections)
    for r in projections:
        if r['split']=='validation':assert r['validation_seal']==complete['model_seal']
    table=[];class_table=[];comparison=[];fold=[]
    names={'ES':'原EMA纯post','EP':'原EMA配对','FS':'固定统计纯post','FP':'固定统计配对'}
    for method in ('ES','EP','FS','FP'):
        m=scores['methods'][method]
        table.append(f"| {method} {names[method]} | {m['macro_F1']:.4%} | {m['accuracy']:.4%} | {m['CE']:.6f} | {m['Brier']:.6f} |")
        for x in m['per_class']:class_table.append(f"| {method} | {x['label']} | {x['support']} | {x['F1']:.4%} |")
    for key,x in scores['comparisons'].items():
        comparison.append(f"| {key} | {100*x['delta']['macro_F1']:+.4f} | {x['repaired']} | {x['new_errors']} | {x['delta']['CE']:+.6f} | {x['delta']['Brier']:+.6f} |")
    for key,x in scores['per_fold'].items():
        a,b=x['metrics']['old_eval'],x['metrics']['fixed_eval']
        fold.append(f"| {key} | {a['macro_F1']:.4%} | {b['macro_F1']:.4%} | {x['repaired']} | {x['new_errors']} |")
    policy=read(OUT/'control/resource-contract.json')
    # Reuse the sealed activity; a later report invocation must not count idle time.
    elapsed=complete['activity_seconds']+perf_counter()-report_started
    audit=put(OUT/'closeout/results-audit.json',dict(passed=True,source_checks=sources,A_assets=3,B_models=6,A_updates=300,B_updates=1200,
        model_seal=complete['model_seal'],prediction_seal=complete['predictions_seal'],score=complete['score'],
        field_projections=len(projections),all_real_pre_in_training_A=True,all_validation_after_full_model_seal=True,outer_test_reads=0,
        activity_seconds=elapsed,hard_seconds=18000,old_results_preserved=True,new_model_execution_in_report=False))
    fp=scores['methods']['FP'];fs=scores['methods']['FS'];ep=scores['methods']['EP']
    text=f'''# BN1-P3：固定总体BN统计三内折A/B重训完整报告

日期：2026-11-15。状态：3份新A100、6份新B100、统一源内验证和独立结果核验完成。没有读取外层测试。

## 1. 主要结果

固定统计配对F-P宏F1为{fp['macro_F1']:.4%}，固定统计纯post F-S为{fs['macro_F1']:.4%}；F-P相对原EMA配对E-P变化{100*(fp['macro_F1']-ep['macro_F1']):+.4f}个百分点。

下文为90个源内验证访问、30内容的固定配方结果，不能写成完整外层测试、多协议或未知URL性能。P0—P2旧权重冻结校准下降仍保留，不能与本轮重新训练混装。

## 2. 问题与模型

目标是在不改变原损失和字段架构的条件下，检验从配对A到post微调B均使用相同训练post总体BN统计，是否比原微批BN＋EMA程序更有效。

模型为Q3 header-only PTT-Full128访问级读出：原五专家、29字段、512基础包预算、2048包微批；不加入Q4 STAT178。17个数值字段BN使用合法训练post实际活动专家输入（包括缺失填0）的FP64总体矩，推理应用FP32固定buffer。eps1e-5、gamma/beta及原AdamW作用保留。每个角色的S/P使用同一份统计。

## 3. 数据与权限

VLESS DOM5，原外层重复1的30访问保持禁止；重复2／3／4共90访问依次构成三个60训练／30验证的内折。父访问的包／连接与两侧整体划分。

Pair A只读取当前训练60访问pre/post；B只读取post。六个模型封存后才开放内层验证post；全部新预测封存后统一评分。validation-pre、外层pre/post及STAT178均不进入本轮。

## 4. 固定训练配置与四格对照

Conservative-rate、seed20261112；A100的学习率0.0003，B100为0.00015；AdamW decay1e-4、clip5、dropout0.3。原A四view、同父访问正例、其他URL负例及同URL其他重复排除政策不变。

| 归一化 | 纯post | 配对A＋post B |
|---|---|---|
| 原微批／EMA | E-S，认证复用Q3 B100 | E-P，认证复用Q3 A100/B100 |
| 固定训练post总体矩 | F-S，三份新B100 | F-P，三份新A100＋三份新B100 |

A分类头冻结；B按原seed重置类别头，完整骨干、affine与头联合更新。固定统计buffer及counter逐步不变。没有选择学习率、epoch、seed或BN字段子集，没有业务放行门。

## 5. 执行步骤与核验

1. 继承已封存先导1563.403191秒，新合同累计5小时硬限、4小时预计门，保留5分钟收尾。
2. 认证三角色总体矩、原缓存／codec及六份旧B100 OOF。
3. 完成权限、封存、JSON日志边界及固定buffer合成检查。
4. 每折执行A100、F-S B100、F-P B100；保存轨迹与B训练侧eval，未读取验证数值。
5. 全六模型封存后生成六份新验证预测，再统一评分。
6. 报告程序仅读取封存结果并核对哈希链、源文件及计数，不加载模型或重新评分。

## 6. 合并三折的完整结果

宏F1为五类平均，accuracy／CE／Brier为访问平均。所有方法支持同90个物理访问；逻辑预测360行不是360个独立访问。

| 方法 | 宏F1 | Accuracy | CE | Brier |
|---|---:|---:|---:|---:|
'''+ '\n'.join(table)+'''

## 7. 预定比较与错误翻转

| 比较 | 宏F1差，pp | 修复 | 新增错误 | CE差 | Brier差 |
|---|---:|---:|---:|---:|---:|
'''+ '\n'.join(comparison)+'''

## 8. 各折对照

FS比较旧S，FP比较旧P；不按表现挑选折。

| 新模型／内折 | 原EMA宏F1 | 固定统计宏F1 | 修复 | 新增错误 |
|---|---:|---:|---:|---:|
'''+ '\n'.join(fold)+'''

## 9. 五类分项

| 方法 | 域名 | 支持数 | F1 |
|---|---|---:|---:|
'''+ '\n'.join(class_table)+f'''

## 10. 成本与结论边界

共300次新A更新、1200次新B更新；累计活动约{elapsed/3600:.3f}小时，包含先导、开发、认证、执行和报告。GPU过程与分项计时见执行封存及各拟合complete。完整源、固定buffer、affine变化和训练轨迹均保留。

本轮检验的是固定统计训练政策，以及该政策下完整配对学习程序相对纯post监督的用途。A增加了预训练资源；尚无同预算PostSSL／Group控制，不能把全部差异单独归因于精确身份。已被反复分析的同批内容仍是内部验证，不作外部或首次盲测声明。

Q4行为融合、其余外层重复、多协议、未知URL归属域名仍需独立合同；本轮未自动推进这些范围。

完整混淆矩阵、MDN/Wiki margin与逐访问修复／新增记录：`outputs/proxytracer-ptt-full/bn1/p3/run-01/evaluation/scores.json`。资源恢复合同位于`plan/ProxyTracer-PTT-BN1-P3-recovery-contract-20261115.md`。
'''
    DOC.parent.mkdir(parents=True,exist_ok=True)
    with DOC.open('x',encoding='utf-8') as f:f.write(text)
    final=put(OUT/'closeout/results-complete.json',dict(passed=True,coordinator=complete_ref,report=ref(DOC),
        audit=audit,activity_seconds=elapsed,outer_test_reads=0,new_training_in_report=False))
    print(json.dumps(dict(complete=final,report=ref(DOC),FP_F1=fp['macro_F1'],FS_F1=fs['macro_F1']),ensure_ascii=False))


if __name__=='__main__':main()
