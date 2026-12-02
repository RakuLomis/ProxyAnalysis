"""Read-only BN1 P0--P2 closeout; no numerical model execution or retraining."""
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
import hashlib,json,os,xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/proxytracer-ptt-full/bn1/run-01'
DOC=ROOT/'docs/proxytracer-ptt-full/BN1-P0-P2-results-report-20261115.md'
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def ref(path):
    path=Path(path);return dict(path=path.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
def checked(value):
    path=ROOT/value['path'];assert ref(path)==value
    # Tensor artifacts are hash-verified here, never decoded or model-loaded.
    return read(path) if path.suffix=='.json' else None
def put(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    assert path.read_bytes()==raw
    return ref(path)
def flatten(events):
    for row in events:
        if 'operations' in row:yield from flatten(row['operations'])
        else:yield row


def main():
    p0=read(OUT/'p0/complete.json');dref=ref(OUT/'diagnostic/complete.json');d=checked(dref)
    eref=ref(OUT/'engineering/actual/complete.json');e=checked(eref)
    nref=ref(OUT/'engineering/normalization-synthetic.json');n=checked(nref)
    assert p0['passed'] and d['passed'] and e['passed'] and n['passed']
    for reference in p0['files'].values():checked(reference)
    for reference in d['artifacts']:checked(reference)
    source_ref=ref(OUT/'p1/source-manifest.json');source=checked(source_ref)
    for row in source['files']:
        assert ref(ROOT/row['live']['path'])==row['live'] and ref(ROOT/row['archived']['path'])==row['archived']
    seal=checked(d['model_seal']);predseal=checked(d['predictions_seal']);scores=checked(d['scores'])
    assert len(seal['models'])==8 and len(predseal['predictions'])==28 and predseal['model_seal']==d['model_seal']
    models={key:checked(value) for key,value in seal['models'].items()}
    for model in models.values():
        proof=model['parameter_proof']
        assert proof['passed'] and proof['learned_parameters_exact'] and proof['gamma_beta_exact'] and proof['counters_exact']
        assert proof['independent_BN_objects']==17 and model['source_model_unchanged']
        assert ref(ROOT/model['calibrated_snapshot']['path'])==model['calibrated_snapshot']
    events=read(OUT/'control/access-events.json');durable=[];previous=None
    for line in (OUT/'journals/access.jsonl').read_text(encoding='utf-8').splitlines():
        item=json.loads(line)
        payload=json.dumps(item['event'],ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()
        assert item['previous']==previous and hashlib.sha256(payload).hexdigest()==item['sha256']
        previous=item['sha256'];durable.append(item['event'])
    assert durable==events and all(row['sequence']==i+1 for i,row in enumerate(events))
    projections=[row for row in flatten(events) if row['operation']=='bn1_post_field_projection']
    assert projections and all(row['side']=='post' and row['split'] in ('train','validation') for row in projections)
    old=checked(p0['files']['old']);checked(old['Q3']);checked(old['Q4']);checked(old['Q4_P0'])
    suites=ET.parse(OUT/'engineering/pytest.xml').getroot()
    suites=list(suites) if suites.tag=='testsuites' else [suites]
    tests=sum(int(x.get('tests',0)) for x in suites)
    assert tests==6 and all(int(x.get('failures',0))+int(x.get('errors',0))==0 for x in suites)
    process_refs=[];samples=[]
    for path in sorted((OUT/'control').glob('*-process-closeout-*.json')):
        process=read(path);assert process['returncode']==0
        process_refs.append(ref(path));samples.extend(x for x in process['samples'] if 'gpu_percent' in x)
    gpu=dict(samples=len(samples),mean_gpu_percent=sum(x['gpu_percent'] for x in samples)/len(samples),
        peak_gpu_percent=max(x['gpu_percent'] for x in samples),peak_memory_MiB=max(x['memory_MiB'] for x in samples))
    policy=read(OUT/'control/resource-contract.json');elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(policy['start'])).total_seconds()
    assert elapsed<policy['hard_seconds']
    # A has NOT been benchmarked on real pre in this post-only pilot.  Use the
    # previously sealed slower 90-parent A as an explicit conservative proxy.
    q4=read(ROOT/'outputs/proxytracer-ptt-full/q4/run-01/engineering/real-timing.json')
    historical_A=q4['forecast']['A_step_seconds'];inner_A=max(q4['timing']['inner']['A'][1:])
    B=e['timing']['max_steady_B30_seconds'];development=900.;IO_and_closeout=900.
    expected_remaining=300*inner_A+1200*B+development+IO_and_closeout
    conservative_remaining=1.35*(300*historical_A+1200*B)+development+IO_and_closeout
    forecast=dict(new_A_assets=3,new_B_fits=6,new_A_updates=300,new_B_updates=1200,
        BN1_measured_B30_seconds=B,new_policy_real_A_measured=False,
        expected_historical_inner_A_seconds=inner_A,conservative_historical_final_A_seconds=historical_A,
        additional_execution_development_seconds=development,IO_validation_and_closeout_seconds=IO_and_closeout,
        expected_remaining_seconds=expected_remaining,conservative_remaining_seconds=conservative_remaining,
        expected_cumulative_seconds=elapsed+expected_remaining,conservative_cumulative_seconds=elapsed+conservative_remaining,
        proposed_hard_seconds=18000,proposed_forecast_seconds=14400,source_P3_budget_approved=False,
        policy='A proxy from old sealed Q4; first actual A timing admission still required; no F1-driven adjustments')
    stats={}
    for model in models.values():stats[model['statistics']['path']]=checked(model['statistics'])
    assert len(stats)==4
    support=[]
    for path,stat in stats.items():
        support.append(dict(path=path,inner_repeat=stat['inner_repeat'],parents=stat['parents'],packet_rows=stat['packet_rows'],
            fallback_fields=[f for f,v in stat['fields'].items() if v['fallback']],
            zero_variance_fields=[f for f,v in stat['fields'].items() if v['variance']==0],
            minimum_N=min(v['N'] for v in stat['fields'].values()),maximum_N=max(v['N'] for v in stat['fields'].values())))
    summary_rows=[];case_rows=[];class_rows=[]
    for method,result in scores['combined_inner_validation'].items():
        for variant,measured in result['metrics'].items():
            summary_rows.append(f"| {method} | {variant} | {measured['macro_F1']:.4%} | {measured['accuracy']:.4%} | {measured['CE']:.6f} | {measured['Brier']:.6f} |")
            for row in measured['per_class']:
                class_rows.append(f"| {method} | {variant} | {row['label']} | {row['support']} | {row['F1']:.4%} |")
    for key,result in scores['per_case'].items():
        for variant,measured in result['metrics'].items():
            cm=measured['confusion'];mdn=cm[1][1];support_mdn=sum(cm[1])
            case_rows.append(f"| {key} | {variant} | {mdn}/{support_mdn} | {measured['macro_F1']:.4%} | {measured['CE']:.6f} | {measured['Brier']:.6f} |")
    field_rows=[]
    for value in models['final-PV']['parameter_proof']['fields']:
        field_rows.append(f"| {value['field']} | {value['N']} | {value['missing_zero_rows']} | {value['old_mean']:.6g} | {value['fixed_mean']:.6g} | {value['old_variance']:.6g} | {value['fixed_variance']:.6g} |")
    flip_summary={}
    for method,result in scores['combined_inner_validation'].items():
        errors=[row for row in result['flips'] if row['new_error']]
        repaired=[row for row in result['flips'] if row['repaired']]
        flip_summary[method]=dict(repaired=result['repaired'],new_errors=result['new_errors'],
            new_error_by_truth=dict(Counter(row['truth'] for row in errors)),
            repaired_by_truth=dict(Counter(row['truth'] for row in repaired)))
    audit=put(OUT/'closeout/independent-audit.json',dict(passed=True,activity_seconds=elapsed,
        original_results_unchanged=True,source=source_ref,source_files_checked=len(source['files']),
        calibrated_models=8,unique_statistics=4,prediction_blocks=28,prediction_rows=d['prediction_rows'],
        model_barrier=d['model_seal'],prediction_barrier=d['predictions_seal'],score=d['scores'],
        source_P3_business_fits=0,real_pre_reads=0,outer_test_reads=0,
        engineering_only_updates=dict(synthetic_A=2,synthetic_B=4,real_B=5),
        pytest=dict(tests=tests,failures=0,source=ref(OUT/'engineering/pytest.xml')),
        GPU=gpu,process_closeouts=process_refs,population_support=support,flip_summary=flip_summary,forecast=forecast))
    text=f'''# PTT-BN1 P0—P2：固定总体统计工程先导与冻结校准报告

日期：2026-11-15。状态：P0—P2完成，无实验停止；P3的三内折新A/B重训尚未启动，完整Q4融合矩阵也未启动。

## 1. 核心结果

**固定统计实现通过了工程验收，但只给旧权重更换总体统计没有带来源内验证提升。**

最终P-V在自身90训练post上的MDN从0/15恢复到5/15，宏F1从51.64%到58.34%；S-V的MDN从9/15到14/15，但总体宏F1从55.96%到54.55%。

合并三内折的90次验证访问：S-V宏F1从62.26%到57.61%，P-V从69.04%到66.12%。这些是**旧权重冻结校准结果**，不是“从A到B都按固定统计重新训练”的结果；也不是外层重复1的测试性能。

## 2. 问题与受控范围

Q4已表明，固定旧P-V权重，仅在训练侧使用批BN统计能将MDN恢复到14/15。BN1检验一种可以冻结部署的替代：仅用角色训练post，精确计算真实BN输入总体矩，然后正常eval，不再依赖测试批统计。

当前模型仅用Q3的128维头字段访问模型；没有加入STAT178。原五专家、29字段、512基础预算、2048微批、mask和损失均保留；归一化政策独立于Q4输入融合。

只有17个独立BN、34个affine标量与51个独立运行buffer。根共享嵌入与五专家形成102条BN别名路径，按对象身份去重。统计位于数值字段BN1d(1)→Linear之前。

## 3. 数据、模型与权限

- VLESS、DOM5；原外层重复2／3／4共90训练访问，重复1的30外层测试访问禁止数值读取。
- 2个旧最终B100模型，仅评价各自90训练post。
- 6个旧内层Conservative-rate B100模型，各60训练post构造统计，30内层验证post只应用固定统计。
- 三折验证合并支持90个物理访问、30内容。纯post、配对及旧／新变换共享这些访问，不能按预测行增加独立样本量。
- 本轮所有真实pre、外层测试及PCAP读取为0。六份旧验证OOF直接认证复用。
- 冻结诊断总计8个旧模型、4套训练post统计、28预测块、1440逻辑预测行；22个新前向块，6个旧OOF复用。

## 4. 固定总体统计定义

每字段只统计其所属专家自然活动时，真正进入BN的codec后FP32值，包括活动专家中的字段缺失填0。不是仅取observed行，不按class质量、连接权重、SSL view或共享别名重复加权。

FP32输入提升FP64，用Chan合并N、均值及M2；N≥2时v=M2/N，N<2预登记回退mu=0、v=1。原eps=1e-5不变，零方差保留0，不裁剪、不增加方差下限。4套真实统计没有N<2回退字段。

固定层保留gamma／beta，前向在train／eval均使用相同总体矩；`model.train()`不能重新开启统计更新。冻结旧权重诊断中，gamma／beta和所有其他参数保持原值，num_batches_tracked也保留。

## 5. 工程验收

| 检查 | 结果 |
|---|---|
| FP64总体矩与拼接、顺序、CPU/CUDA参照 | 通过；最大差{n['FP64_population_max_abs']:.3e} |
| 17唯一BN／102别名／34 affine／51buffer | 通过 |
| 缺失0、presence、N0/N1、常量与重复访问拒绝 | 通过 |
| train/eval归一化输出及梯度 | 完全一致 |
| gamma／beta梯度与更新，固定buffer及counter不变 | 通过；真实B30全部17字段affine发生更新 |
| 合成A四view及B retain／two-pass | 通过原1e-4门 |
| 真实B30梯度／参数最大绝对差 | {e['retained_two_pass']['gradient_max_abs']:.3e}／{e['retained_two_pass']['parameter_max_abs']:.3e} |
| 1024／2048／4096微批、访问重排 | 通过；重排logit最大差{e['visit_reordering_logits_max_abs']:.3e} |
| 固定BN checkpoint恢复／普通BN误加载拒绝 | 通过 |
| Reader与诊断合成pytest | {tests}项通过；Reader另含7个合成权限案例 |

工程短程更新只发生在可丢弃副本：合成A共2步、合成B共4步（含归一化单元的1步），真实B共5步；这些不是P3训练端点。冻结诊断本身0更新、0 backward。

## 6. 执行与封存顺序

1. 认证旧Q3／Q4封存及8模型B100成员。
2. 冻结新实现与复用来源，完成归一化合成和真实post数值验收。
3. 用训练post构造四套总体矩，封存8份校准模型副本。
4. 全部模型封存后，生成28块原／校准正常eval预测；六旧OOF只读复用。
5. 全部预测封存后统一评分。
6. 独立核对来源、参数／counter不变、审计哈希链和权限，形成当前报告。

无失败后放宽数值门，无更换epoch、seed、字段、样本或归一化候选，无测试批统计。八模型校准只允许running_mean／running_var改变。报告首个纯读取脚本曾将.pt误作JSON解码，失败和源码已单独保留；只修复报告取数类型分派，没有重跑训练、推理或评分。

## 7. 合并内层验证结果

CE和Brier按验证访问平均，宏F1按五类平均；CE口径不同于旧OOF选参的类别等权CE，不能直接混用两套CE数字。

| 旧权重程序 | 推理变换 | 宏F1 | Accuracy | CE | Brier |
|---|---|---:|---:|---:|---:|
'''+ '\n'.join(summary_rows)+'''

P-V修复2次、增加4次错误；S-V修复1次、增加4次错误。P-V的MDN验证正确数11→12，但Bing正确数9→6，宏F1净下降2.92个百分点；S-V的MDN12→13，但Wikipedia9→6、Bing6→5，宏F1净下降4.65个百分点。不能只报告MDN。

## 8. 逐模型／逐折完整结果

final行仅为旧最终模型的训练侧诊断；inner-validation行才是本轮源内留出预测。没有外层测试行。

| 旧模型／分组 | 推理变换 | MDN正确数 | 宏F1 | CE | Brier |
|---|---|---:|---:|---:|---:|
'''+ '\n'.join(case_rows)+'''

## 9. 五类分项：合并90验证访问

| 程序 | 变换 | 域名 | 支持数 | F1 |
|---|---|---|---:|---:|
'''+ '\n'.join(class_rows)+'''

## 10. 最终P-V的17字段统计账本

N是实际进入该BN的训练输入行数。缺失0仍计入N。方差为总体方差；这些差异是描述性账本，不是已证明哪个字段导致了MDN退化。

| 字段 | N | 缺失0数 | 原EMA均值 | 固定均值 | 原EMA方差 | 固定方差 |
|---|---:|---:|---:|---:|---:|---:|
'''+ '\n'.join(field_rows)+f'''

全部4角色×17字段的N、mu、M2、总体／无偏方差差异、gain及原EMA差异另存统计与模型完整表。没有使用真实pre来修正这些统计。

## 11. 结果解释

Q4的14/15使用每个训练微批自身统计；BN1的5/15使用训练post总体统计。两者归一化函数不同，不能要求后者复现前者。旧权重曾适应逐微批变换，事后替换总体矩也改变了其他类别的边界。

本轮已证明：固定统计的工程路径有效、可部署且不依赖待测批组成；旧权重更换统计具有局部MDN修复，同时带来其他错误。尚未证明：该新政策下重新训练的模型能够获得业务增益。

按既定方案，冻结校准不是新训练的业务放行门。下一项有限问题仍是：在从A到B都使用相同固定统计、允许参数重新适应时，F-S／F-P是否优于原E-S／E-P？不能把“原模型事后替换不够”升级为“固定统计训练无效”，也不能反过来保证重训会成功。

## 12. CUDA、耗时与活动预算

归一化合成约{n['seconds']:.2f}秒，真实工程约{e['timing']['total_seconds']:.2f}秒，8模型冻结诊断约{d['seconds']:.2f}秒。开发、认证、单元测试、过程及收尾均计入本轮独立时钟。

真实B30三步：'''+ '／'.join(f'{x:.4f}' for x in e['timing']['steady_B30_seconds'])+f'''秒。真实retain验收峰值allocated约{e['peak_allocated_bytes']/1024**3:.2f}GiB；过程GPU平均{gpu['mean_gpu_percent']:.2f}%、峰值{gpu['peak_gpu_percent']:.0f}%，驱动显存峰值{gpu['peak_memory_MiB']:.0f}MiB。过程平均包括CPU数据载入、认证及封存，不是活跃CUDA核阶段的占用率。

报告封存时累计活动约{elapsed/60:.2f}分钟，低于1小时先导上限，未重开旧Q4预算。

## 13. P3预算建议：尚待确认

固定三内折、Conservative-rate、A100／B100，不搜索；新增3份A、6份B，共300次A和1200次B更新，旧对照B100兼容端点复用。模型仍为Q3头字段128维，Q4融合继续暂缓。

- 新BN1真实B30实测上界：{B:.4f}秒。
- P0—P2禁止真实pre，因此没有新政策真实A计时；预计用历史内层A {inner_A:.4f}秒，保守外推用更慢的历史90访问A {historical_A:.4f}秒，不能称为BN1实测。
- 额外P3执行器／阶段权限适配预留{development/60:.0f}分钟；IO／验证／报告／收尾另留{IO_and_closeout/60:.0f}分钟。
- 预计剩余约{expected_remaining/3600:.2f}小时，保守剩余约{conservative_remaining/3600:.2f}小时。
- 含已发生先导预计累计约{(elapsed+expected_remaining)/3600:.2f}小时，保守累计约{(elapsed+conservative_remaining)/3600:.2f}小时。

保守累计已接近原建议的3.2小时预计候选，建议确认累计5小时硬上限、4小时预计门，包含本轮所有先导活动；这只是待确认的资源建议，不是已批准的放宽。若后续开发或首个实际A的计时使保守预计超门，应保留成果并停止，不自动加预算、删对照或缩短训练。预算不代表必须跑满，也不保证所有角色必定完成。

## 14. 交付路径与结论边界

- 新代码：`eval/proxytracer_ptt_bn1/`。
- 计划：`plan/ProxyTracer-PTT-BN1-consistent-normalization-pilot-plan-20261115.md`。
- 工程：`outputs/proxytracer-ptt-full/bn1/run-01/engineering/actual/complete.json`。
- 八模型与预测封存：`diagnostic/models-complete.json`、`diagnostic/predictions-complete.json`。
- 完整评分：`diagnostic/scores.json`。
- 独立核验：`closeout/independent-audit.json`。

本轮为P0—P2工程和冻结校准结项。P3新模型训练、Q4融合完整矩阵、外层测试、多协议及未知URL任务均未在本轮执行；原结果保留。
'''
    DOC.parent.mkdir(parents=True,exist_ok=True)
    with DOC.open('x',encoding='utf-8') as f:f.write(text)
    close=put(OUT/'closeout/complete.json',dict(passed=True,status='P0_P2_complete_awaiting_P3_budget',report=ref(DOC),
        independent_audit=audit,engineering=eref,normalization=nref,diagnostic=dref,source=source_ref,
        source_P3_business_fits=0,outer_test_reads=0,real_pre_reads=0,old_results_preserved=True,
        activity_seconds=(datetime.now(timezone.utc)-datetime.fromisoformat(policy['start'])).total_seconds(),forecast=forecast))
    print(json.dumps(dict(complete=close,report=ref(DOC),forecast=forecast,GPU=gpu),ensure_ascii=False))


if __name__=='__main__':main()
