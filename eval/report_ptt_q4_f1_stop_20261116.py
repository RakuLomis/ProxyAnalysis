"""Read-only engineering-stop closeout; never restarts any numeric work."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01'
DOC=ROOT/'docs/proxytracer-ptt-full/Q4-F1-P0-P1-stop-analysis-20261116.md'


def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def ref(p):return dict(path=Path(p).relative_to(ROOT).as_posix(),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def checked(r):
    p=ROOT/r['path'];assert p.resolve().is_relative_to(ROOT.resolve()) and ref(p)==r
    return read(p) if p.suffix=='.json' else None
def put(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    with p.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    return ref(p)


def main():
    execution=read(OUT/'closeout/execution-stopped.json')
    stop_path=OUT/'stops/20261116T031522978600Z.json';stop=read(stop_path)
    assert execution['returncode']==1 and stop['error_type']=='AssertionError'
    assert not (OUT/'pilot-complete.json').exists() and not (OUT/'engineering/run-01/complete.json').exists()
    p0=read(OUT/'p0/complete.json');coords=read(OUT/'coordinates/complete.json')
    synthetic_path=OUT/'engineering/run-01/synthetic/complete.json';synthetic=read(synthetic_path)
    assert p0['passed'] and synthetic['passed'] and coords['passed']
    for value in coords['roles'].values():assert value['passed'] and value['bitwise_equal']
    for value in p0['files'].values():checked(value)
    source=read(OUT/'p1-source/source-manifest.json');source_checks=0
    for row in source['files']:
        checked(row['live']);checked(row['archived']);source_checks+=1
    events=read(OUT/'control/access-events.json');previous=None;durable=[]
    for line in (OUT/'journals/access.jsonl').read_text(encoding='utf-8').splitlines():
        item=json.loads(line)
        digest=hashlib.sha256(json.dumps(item['event'],ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        assert item['previous']==previous and item['sha256']==digest
        previous=item['sha256'];durable.append(item['event'])
    assert durable==events
    def flat(rows):
        for row in rows:
            if 'operations' in row:yield from flat(row['operations'])
            else:yield row
    roles=checked(p0['files']['roles'])
    projections=[r for r in flat(events) if 'side' in r and 'session_id' in r]
    for row in projections:
        assert row['split']=='train' and row['session_id'] in roles['roles'][str(row['inner_repeat'])]['expected_train_ids']
        assert row['side']=='post' or (row['side']=='pre' and row['phase']=='A' and row['arm']=='Full-P')
    policy=read(OUT/'control/resource-contract.json')
    activity=(datetime.now(timezone.utc)-datetime.fromisoformat(policy['start'])).total_seconds()
    assert activity<policy['hard_seconds']
    a,b=synthetic['A'],synthetic['B'];gpu=execution['gpu']
    text=f'''# Q4-F1 P0—P1：实施进展、数值停止原因与恢复边界

日期：2026-11-16。状态：P0完成；P1部分完成，在真实A6的retain／two-pass参数一致性检查处停止。完整实验未启动，本报告不重启任何训练或推理。

## 1. 主要判断

此次停止是**工程数值门未通过**，不是融合模型的分类负结果，也不是预算耗尽。

真实A6的一处参数在一步AdamW更新后，retain与two-pass的差为：

```text
shape元素数：24576
索引：(124, 97)
绝对差：0.00012399069964885712
报告相对差：0.014855444431304932
原验收：atol=1e-4，rtol=1e-4
```

原门没有放宽。程序保留停止记录并退出，未执行后续A60／JS-B30／JP-B30三步计时，未产生生产A100／B100，也没有验证F1或外层结果。

## 2. 已完成的工作

| 阶段 | 状态 | 可复用内容 |
|---|---|---|
| P0历史封存与成员 | 完成 | BN1-P3、Q4、历史B1来源，三折60／30成员 |
| 头字段坐标与BN | 完成认证 | 三份codec及三份固定总体矩；不重新估计 |
| STAT178缓存 | 完成认证 | 重复2／3／4的90访问×pre/post，共180份 |
| 历史强LR政策 | 完成冻结 | L3、lambda=0.01，不新增搜索 |
| 三折STAT178尺度 | 完成 | 当前训练post与旧LR的mu／scale逐位一致 |
| CPU合成／接口 | 完成 | 最终13项pytest通过；首轮失败JUnit保留 |
| CUDA合成A/B | 完成 | 原1e-4门、固定BN、RNG／AdamW和分支调用检查 |
| 真实训练侧B30 | 执行至函数返回 | 随后进入A6；没有独立完整结果封存，不能登记为可复用合格端点 |
| 真实训练侧A6 | 未通过 | 参数一致性门停止；没有完整real-equivalence封存 |
| 三桶稳态计时／真实typed B快照 | 未执行 | 无实测完整轮预算资格 |
| 生产／验证／外层 | 未执行 | 读取权限仍关闭 |

首轮CPU测试8通过、1失败：工程收尾前预算guard计数不完整。随后补齐收尾guard，并增加启动进度字段与资源边界检查，最终13项通过。此修订未改变模型、目标、权限或数值门；原JUnit保留。

P0只认证历史元数据与文件字节，没有加载核或模型张量。P1尺度阶段只在合法训练post生成当前三折尺度，读取旧LR的mu／scale核验坐标，没有执行LR分类或重新评分。

## 3. 本轮实现的模型与范围

新融合结构保持原五专家、29字段、PTT128访问汇聚，并加入完整同侧W事件的STAT178→64分支、192维融合分类头以及STAT178→5直接线性路径。

17个字段BN应用BN1封存的同折训练post总体矩；gamma／beta可训练，运行buffer及counter固定。A采用融合192维上的原四view对比目标；B只用post CE，并共同训练编码器、统计分支和分类头。新代码与旧Q4／BN1目录分离，没有改写历史源码和结果。

计划生产仍是DOM5、VLESS、三内折60训练／30验证、Conservative-rate、seed20261112、A100／B100；A lr0.0003、B lr0.00015、AdamW decay1e-4、clip5、dropout0.3、2048包微批。当前停止未改变这些设置。

同URL其他重复属于合法训练；本实验预定是已知URL的新访问识别，不是未知URL或64URL分类。此次尚无新的分类成绩。

## 4. 已通过CUDA合成检查

| 阶段 | 合成访问数 | 梯度最大绝对差 | 参数最大绝对差 | retain秒 | two-pass秒 |
|---|---:|---:|---:|---:|---:|
| A | {a['visits']} | {a['gradient_max_abs']:.3e} | {a['parameter_max_abs']:.3e} | {a['retained_seconds']:.4f} | {a['replay_seconds']:.4f} |
| B | {b['visits']} | {b['gradient_max_abs']:.3e} | {b['parameter_max_abs']:.3e} | {b['retained_seconds']:.4f} | {b['replay_seconds']:.4f} |

同时通过：固定buffer／counter、affine实际梯度和更新、统计每view一次、A分类路径未使用、B两条logit路径参与、合成checkpoint重建及正常eval分区检查。

合成registry在推理检查时记录的requires_grad=False属于推理状态；训练可学性由A/B更新副本中的affine非零梯度和参数变化验证，不表示生产训练会冻结affine。

完整调度的合成重放覆盖3个A、6个B及模型／预测／评分屏障；它没有执行真实生产更新。

## 5. 当前失败可以定位到哪里

堆栈明确在`engineering.compare_step`中，真实A的retain与two-pass均执行一步更新后，进入逐参数比较时失败。不是STAT尺度认证、缓存权限、文件读取或业务评分失败。

根据固定结构，128×192的24576元素参数与融合transport的`projector.0.weight`形状一致，索引亦匹配。原异常没有保存参数全名、两侧具体梯度、裁剪系数或AdamW状态，因此本报告只把它列为**静态结构定位候选**，不冒充已经取得逐参数数值证据。

控制流支持：此前同次A的RNG及loss比较已通过；失败参数自身的梯度close检查先于参数检查。它不证明后续全部梯度或AdamW状态也已通过，因为函数在此中止。真实B30虽先返回，其详情未独立落盘，不能事后补成完整已验收记录。

候选解释是FP32前向／VJP归约微差，经裁剪或AdamW在某些小梯度坐标放大。但当前产物没有保存所需数组，尚不能判定是近零梯度、符号变化、归约次序还是其他实现差异。不能据一处失败自动认定只是容差太严，也不能直接调整optimizer epsilon或忽略该层。

## 6. 更新计数与审计限制

源码和执行位置显示：合成A/B各retain一次、two-pass一次，共4个可丢弃优化步；真实B及真实A也分别执行两种路径至optimizer更新后，共另4步。这8步全部是工程副本，不是生产训练。

其中只有合成4步有完整合成验收封存；真实4步没有完整real-equivalence结果。此计数依据执行控制流，不能替代缺失的逐步状态记录。

逐字节核对了{source_checks}组执行源码live／archive、{len(events)}条持久日志及{len(projections)}次字段／统计投影。全部数值访问属于当前合法训练成员，pre仅Pair A，验证／外层读取0。没有PCAP重扫。旧Q1—Q4与BN1结果保留。

## 7. CUDA和预算

失败子进程执行期间整卡采样平均利用率{gpu['mean_percent']:.2f}%，峰值{gpu['peak_percent']:.0f}%，驱动显存峰值{gpu['peak_memory_MiB']:.0f}MiB。该短窗口含模型装配和缓存准备，不能代表未执行的A60稳态吞吐，也不能据此承诺完整轮耗时。

数值停止活动为{stop['activity_seconds']:.3f}秒，父进程收尾为{execution['activity_seconds']:.3f}秒，均包含开发、认证及此前先导。本报告结项活动约{activity:.3f}秒（{activity/60:.2f}分钟），未达到独立1小时上限。

停止原因是数值门，而非预算。原计划的完整轮5小时／4小时只是待实测确认建议；A60／B30三桶计时未完成，不能按已验收预算启动生产。后续恢复应继承本次结项活动，排除人工等待时间，不重新取得一整小时。

## 8. 下一步有限修复范围（尚未执行）

1. 保留原stop、源码快照、合成结果及三折坐标认证，不改判通过。
2. 在独立诊断版本中补充失败前逐参数证据：参数名／shape、两侧初值、原始及裁剪后梯度、裁剪系数、Adam一阶／二阶矩和一步更新。
3. 固定相同真实A6成员、seed、输入、mask、微批、loss、优化器与原验收门，仅做一次有界retain／two-pass重放，不换更容易通过的成员或seed。
4. 用原AdamW公式独立重放失败坐标，区分梯度误差和优化器放大；高精度计算仅作离线数值参照，不擅自更换正式训练精度。
5. 只有取得具体证据后才提出同目标数值执行修订；不放宽1e-4，不改epsilon、正则、loss、mask、clip或移除transport。
6. 修订若通过，再补真实B独立封存、typed checkpoint及三桶计时，最后提交完整轮预算。此轮停止时不自动重启。

这是一项数值验收未完成的先导，尚不能判断融合输入是否改善基础分类，也不能把它作为配对学习的业务负结果。

## 9. 产物

- 计划：`plan/ProxyTracer-PTT-Q4-F1-fixed-BN-behavior-fusion-plan-20261116.md`
- P0：`outputs/proxytracer-ptt-full/q4-f1/run-01/p0/complete.json`
- 三折尺度：`coordinates/complete.json`
- 已通过合成：`engineering/run-01/synthetic/complete.json`
- 最终CPU测试：`engineering/pytest-a02.xml`
- 原停止：`stops/20261116T031522978600Z.json`
- 执行／GPU：`closeout/execution-stopped.json`、`closeout/gpu-samples.json`
- 冻结源码：`p1-source/source-manifest.json`

本报告仅复核已有字节和JSON，未执行任何新优化、模型前向、评分或恢复。
'''
    DOC.parent.mkdir(parents=True,exist_ok=True)
    with DOC.open('x',encoding='utf-8') as f:f.write(text)
    result=put(OUT/'closeout/stop-analysis-complete.json',dict(passed=True,
        status='stop_analyzed_numeric_acceptance_pending',original_stop=ref(stop_path),
        source_manifest=ref(OUT/'p1-source/source-manifest.json'),report=ref(DOC),
        activity_seconds=activity,hard_seconds=3600,source_pairs_checked=source_checks,
        access_records=len(events),numerical_projections=len(projections),
        old_results_preserved=True,production_started=False,pilot_engineering_passed=False,
        new_training_or_inference_in_report=False,automatic_restart=False))
    print(json.dumps(dict(complete=result,report=ref(DOC),activity_seconds=activity),ensure_ascii=False))


if __name__=='__main__':main()
