"""Read-only NR1 evidence report; no new model loads, training or inference."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01/nr1/run-01'
DOC=ROOT/'docs/proxytracer-ptt-full/Q4-F1-NR1-numerical-diagnostic-20261116-r1.md'


def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def ref(p):return dict(path=Path(p).relative_to(ROOT).as_posix(),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def checked(r):
    p=ROOT/r['path'];assert p.resolve().is_relative_to(ROOT.resolve()) and ref(p)==r
    return read(p) if p.suffix=='.json' else None
def put(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(v,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)+'\n').encode()
    with p.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    return ref(p)


def main():
    complete=read(OUT/'complete.json');assert complete['passed'] and not complete['production_started']
    p0=checked(complete['p0']);diagnostic=checked(complete['diagnostic'])
    a=checked(diagnostic['A6']);b=checked(diagnostic['B30_prefix']);checked(a['evidence'])
    source=checked(p0['files']['source_manifest']);source_checks=0
    for row in source['files']:
        checked(row['live']);checked(row['archived']);source_checks+=1
    checked(p0['files']['old_stop']);checked(p0['files']['old_execution'])
    preserve=checked(p0['files']['preservation'])
    checked(preserve['artifacts']['original_report'])
    roles=checked(p0['files']['roles']);events=read(OUT/'control/access-events.json')
    previous=None;durable=[]
    for line in (OUT/'journals/access.jsonl').read_text(encoding='utf-8').splitlines():
        row=json.loads(line)
        digest=hashlib.sha256(json.dumps(row['event'],ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        assert row['previous']==previous and row['sha256']==digest
        previous=row['sha256'];durable.append(row['event'])
    assert events==durable
    def flat(values):
        for value in values:
            if 'operations' in value:yield from flat(value['operations'])
            else:yield value
    projected=[r for r in flat(events) if 'side' in r and 'session_id' in r]
    for row in projected:
        assert row['split']=='train' and row['session_id'] in roles['roles']['2']['expected_train_ids']
        assert row['side']=='post' or (row['side']=='pre' and row['phase']=='A' and row['arm']=='Full-P')
    assert diagnostic['registered_sequences']==1 and diagnostic['physical_disposable_updates']==4
    x,y=a['original_coordinate']['retain'],a['original_coordinate']['replay']
    predicted=a['target_FP64_predicted_cross_path_difference'];actual=a['target_actual_cross_path_difference']
    max_param=max(v['max_abs'] for v in a['parameter_checks'].values())
    max_grad=max(v['max_abs'] for v in a['gradient_checks'].values())
    max_header=max(v['max_abs'] for v in a['output_checks']['header_representations'])
    policy=read(OUT/'control/resource-contract.json')
    activity=policy['inherited_activity_seconds']+(datetime.now(timezone.utc)-datetime.fromisoformat(policy['start'])).total_seconds()
    assert activity<policy['hard_seconds']
    audit=put(OUT/'closeout/report-audit-r1.json',dict(passed=True,source_pairs_checked=source_checks,
        access_records=len(events),numerical_projections=len(projected),registered_sequences=1,
        disposable_updates=4,original_stop_preserved=True,production_started=False,
        validation_reads=0,outer_test_reads=0,no_model_load_or_new_inference_in_report=True,
        activity_seconds=activity,hard_seconds=3600))
    text=fr'''# Q4-F1-NR1：固定A6数值诊断与AdamW放大量分析

日期：2026-11-16。状态：唯一登记的B30前缀＋A6重放及证据封存完成。未修改模型、损失、优化器超参数、正式训练精度或原验收门；没有启动完整实验。

## 1. 本轮结论

**本次没有复现原1.2399e-4参数超门，但在同一个坐标上，直接测到了“极小梯度差经首步AdamW放大为较大参数差”的现象。**

原停止仍有效。本轮仪器化可以改变CUDA同步／调度，不能把一次未复现改写成已修复，也不能反推原失败时未保存的梯度。原P1完整工程资格仍未获得。

## 2. 固定实验流程

1. 继承上一结项1824.346673秒，独立续跑仍受原3600秒累计上限及300秒收尾预留约束，排除用户等待时间。
2. 认证原停止、原报告、P0、三份已通过尺度、合成结果及原130份源码；冻结新诊断代码。
3. 使用原i2合法60训练成员及相同初始化，先执行原B30 retain／two-pass前缀，保持其末态RNG。
4. 从未被B副本更新的原模型，按原排序选择前三URL的两个训练重复，形成同一A6；mask、seed、2048微批和transport初始化顺序保持。
5. A左右路径仍调用原train_step_fusion及AdamW，外部记录clip前后梯度、参数、m/v/step及header／fusion／transport输出。
6. 比较前先封存完整CPU证据，再计算原1e-4误差检查及离线FP64首步公式；不再重放第二次。

本轮新执行4次可丢弃工程更新（B两次、A两次）、1个登记序列，0个生产端点；无业务标签评分或模型选择。CPU合成测试5项通过，包含首步公式、记录值不被修改、预算／单次令牌；原fixture命名空间失败JUnit也保留。

## 3. 原坐标完整证据

参数：`{a['target_parameter']}`，shape={a['target_shape']}，坐标={a['target_index']}。

| 量 | retain | two-pass |
|---|---:|---:|
| 初值 | {x['initial']:.16g} | {y['initial']:.16g} |
| clip前梯度 | {x['raw_gradient']:.12e} | {y['raw_gradient']:.12e} |
| clip后梯度 | {x['clipped_gradient']:.12e} | {y['clipped_gradient']:.12e} |
| 全局梯度范数 | {x['gradient_norm_before_clip']:.12g} | {y['gradient_norm_before_clip']:.12g} |
| clip系数 | {x['clip_coefficient']:.12g} | {y['clip_coefficient']:.12g} |
| Adam一阶矩 | {x['exp_avg']:.12e} | {y['exp_avg']:.12e} |
| Adam二阶矩 | {x['exp_avg_sq']:.12e} | {y['exp_avg_sq']:.12e} |
| 更新后权重 | {x['final']:.16g} | {y['final']:.16g} |
| FP64从梯度预测权重 | {x['fp64_from_gradient']:.16g} | {y['fp64_from_gradient']:.16g} |
| FP64从m/v预测权重 | {x['fp64_from_moments']:.16g} | {y['fp64_from_moments']:.16g} |

这一坐标的两侧梯度都为负，**本次没有符号翻转**。梯度差仅{abs(x['clipped_gradient']-y['clipped_gradient']):.12e}，但参数更新后的路径差达到{actual:.12e}。

两侧范数均小于clip5，clip系数均为1。因此本次坐标的放大量不能归因于实际梯度裁剪；这不等于旧失败时的clip情况已经被恢复。

## 4. 独立AdamW公式核验

当前首步m0=v0=0，betas=(0.9,0.999)，lr=0.0003、weight_decay=0.0001、eps=1e-8。理想FP64首步为：

\[
p_1=(1-3\times10^{{-8}})p_0
-0.0003\frac{{g}}{{|g|+10^{{-8}}}}.
\]

g取正式更新实际使用的clip后梯度。另从保存的m/v按偏差校正公式重放，不假设FP32 foreach应与FP64逐位一致。

- 实际跨路径权重差：**{actual:.12e}**。
- 由两侧梯度按FP64公式预测的跨路径差：**{predicted:.12e}**。
- 两种差值的残余：**{abs(actual-predicted):.12e}**。
- 全部128×192目标权重中，FP64梯度公式与实际retain／replay更新最大差分别为{x['fp64_gradient_replay_max_abs']:.3e}／{y['fp64_gradient_replay_max_abs']:.3e}。

这支持一个具体判断：**在本次重放中，参数差基本由输入梯度的微差经AdamW首步归一化放大解释，未见需要用“AdamW更新公式执行错误”解释的残差。**它没有证明原先1.2399e-4超门的唯一原因，因为旧失败未保存同类数组。

不因此改变eps、学习率、clip或容差；那些操作会改变既定更新政策。

## 5. 本次路径比较

| 检查 | 本次结果 |
|---|---|
| RNG终态 | {a['RNG_equal']} |
| loss绝对差 | {a['loss_abs']:.12e} |
| 全部已比较梯度最大绝对差 | {max_grad:.12e} |
| 全部参数最大绝对差 | {max_param:.12e} |
| 原参数门的违规参数数 | {len(a['offending_parameters'])} |
| 四view header最大差 | {max_header:.12e} |
| 完整原工程资格 | **未获得** |

同一坐标仍是本次最大参数差位置；本次5.9019e-5低于原门，原失败1.2399e-4则超门。记录器未改变目标或随机数，但增加了张量复制／记录，可改变CUDA时序；单次结果不足以估计出现率或确认确定性来源。

header和fusion存在约1e-7量级路径差，原损失在FP32报告中相同。它们与共享投影层梯度抵消、归约／反向累积顺序的关系值得针对性修订，但本轮没有用额外实验唯一分离这些来源。

本轮只完成诊断合同，未执行完整原A的所有后置资格检查、真实typed B最终重放或A60／两种B30三桶计时。因此不能把`diagnostic_complete=True`当作P1完成。

## 6. 预算、权限及结果保持

唯一诊断执行收尾累计活动为{read(OUT/'closeout/execution-complete.json')['activity_seconds']:.3f}秒；本报告结项活动约{activity:.3f}秒（{activity/60:.2f}分钟），原上限3600秒。该报告后人工等待时间不继续累积到本轮。

认证{source_checks}组源码、{len(events)}条访问哈希记录和{len(projected)}次数值投影；全部数值均属于原i2训练成员，pre仅Pair A。validation、validation-pre和外层数值读取为0，未新增PCAP提取。原停止／报告／坐标及旧结果保持原字节。

## 7. 下一步应修什么

下一项候选应限制为**同一目标下的数值执行稳定性修订**：关注header汇聚与共享投影层梯度累积，而不是换模型、放宽门或改Adam epsilon。

本轮提供了明确的修复靶点，但尚未选定或授权一种新执行政策。任何确定性归约、局部更高精度累积或checkpoint/VJP路径替换，都需独立登记并在原门下验证，不能直接替换正式训练然后宣称成功。

原P1的真实验收、typed checkpoint与三桶计时仍需补完。累计先导剩余额度有限，续跑前应明确剩余工程范围和追加预算；完整业务实验继续关闭。

## 8. 复核产物

- 诊断合同：`plan/ProxyTracer-PTT-Q4-F1-NR1-finite-numerical-diagnostic-20261116.md`
- 诊断完成：`outputs/proxytracer-ptt-full/q4-f1/run-01/nr1/run-01/complete.json`
- 完整A证据：`diagnostic/A6-full-evidence.pt`
- 命名参数及离线公式分析：`diagnostic/A6-analysis.json`
- 独立B前缀记录：`diagnostic/B30-prefix.json`
- 继承、源码、资源：`p0/complete.json`
- 执行／GPU及本报告核验：`closeout/`

本报告仅从封存JSON与文件字节整理，没有重新加载模型、执行前向、重训或重评分。

报告r1仅修正初版公式字符串转义，初版报告及其封存保留；所有实验值仍取同一已封存诊断结果。
'''
    DOC.parent.mkdir(parents=True,exist_ok=True)
    with DOC.open('x',encoding='utf-8') as f:f.write(text)
    final=put(OUT/'closeout/results-complete-r1.json',dict(passed=True,report=ref(DOC),audit=audit,
        diagnostic_complete=ref(OUT/'complete.json'),activity_seconds=activity,hard_seconds=3600,
        original_stop_preserved=True,full_original_engineering_qualification=False,
        production_started=False,new_model_or_inference_in_report=False))
    print(json.dumps(dict(complete=final,report=ref(DOC),activity_seconds=activity),ensure_ascii=False))


if __name__=='__main__':main()
