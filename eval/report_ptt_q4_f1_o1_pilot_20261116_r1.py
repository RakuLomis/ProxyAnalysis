"""Metadata/byte-only pilot closeout; no model load, inference or training."""
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
import hashlib,json,os

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01/o1/run-01'
REPORT=ROOT/'docs/proxytracer-ptt-full/Q4-F1-O1-P0-P1-engineering-and-budget-report-20261116-r1.md'


def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def ref(p):return dict(path=p.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def checked(v,decode=True):
    assert set(v)=={'path','sha256'}
    p=ROOT/v['path'];assert ref(p)==v,p
    return read(p) if decode else p
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
def put(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:
        f.write((json.dumps(v,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode())
        f.flush();os.fsync(f.fileno())
    return ref(p)
def table(headers,rows):
    return '| '+' | '.join(headers)+' |\n| '+' | '.join(['---']*len(headers))+' |\n'+''.join('| '+' | '.join(map(str,row))+' |\n' for row in rows)


def main():
    execution=read(OUT/'closeout/execution-complete.json');root=checked(execution['complete'])
    assert execution['returncode']==0 and root['passed'] and root['status']=='pilot_complete_awaiting_formal_budget'
    p0=checked(root['p0']);policy=checked(p0['files']['resources']);role=checked(p0['files']['role'])
    source=checked(p0['files']['source_manifest'])
    for row in source['files']:
        for key in ('live','archived'):checked(row[key],False)
    expected={r['live']['path'] for r in source['files'] if r['live']['path'].startswith('eval/proxytracer_ptt_q4_f1_o1/')}
    assert expected=={p.relative_to(ROOT).as_posix() for p in (ROOT/'eval/proxytracer_ptt_q4_f1_o1').glob('*.py')}
    old=checked(p0['files']['original_stop']);assert old['status']=='stopped'
    coord=checked(root['coordinates']);codec=checked(coord['files']['codec']);scale=checked(coord['files']['stat_scale']);bn=checked(coord['files']['statistics'])
    assert codec['train_post_ids']==scale['train_post_ids']==bn['train_post_ids']==sorted(role['expected_train_ids'])
    assert len(codec['train_post_ids'])==90 and bn['inner_repeat'] is None and bn['fit_side']=='post'
    assert bn['codec_sha256']==digest(codec) and coord['pre_coordinate_fit_reads']==coord['test_numeric_reads']==0
    events=read(OUT/'control/access-events.json');lines=[json.loads(v) for v in (OUT/'journals/access.jsonl').read_text().splitlines()]
    assert events==[v['event'] for v in lines]
    flat=[];previous=None
    def expand(v):
        flat.append(v)
        for s in v.get('operations',[]):expand(s)
    for n,v in enumerate(lines,1):
        assert v['previous']==previous and v['sha256']==digest(v['event']) and v['event']['sequence']==n
        previous=v['sha256'];expand(v['event'])
    accesses=[v for v in flat if 'session_id' in v and 'side' in v]
    counts=Counter()
    for a in accesses:
        assert a['session_id'] in role['expected_train_ids'] and a['session_id'] not in role['test_ids']
        assert a['split']=='train' and a.get('inner_repeat') is None
        if a['side']=='pre':assert a['phase']=='A' and a['arm']=='Full-P'
        if a.get('phase')=='B':assert a['side']=='post'
        counts[(a.get('phase','BN-coordinates'),a['side'])]+=1
    assert len({v['session_id'] for v in accesses})==90
    real={key:checked(v) for key,v in root['real'].items()};timing=checked(root['timing']);budget=checked(root['budget'])
    assert len(real)==3 and all(v['passed'] for v in real.values()) and timing['passed']
    assert root['physical_disposable_A_updates']==9 and root['physical_disposable_B_updates']==12
    for v in timing['receipts'].values():
        e=checked(v);ctx=e['identity_context']
        assert e['passed'] and not e['production_complete'] and ctx['engineering'] and ctx['inner_repeat'] is None
        assert ctx['training_role']=='outer-final90' and ctx['train_visit_count']==90 and ctx['batches_per_B_epoch']==3
        assert e['physical_A_updates']+e['physical_B_updates']==3
        if ctx['phase']=='B':
            assert ctx['learning_rate']==.00015 and ctx['arm'] in ('Full-SUP','Full-P')
        for row in e['step_audits']:
            assert row['audit']['passed'] and row['audit']['optimizer_steps']==1
            assert row['audit']['pooling_policy']==policy['pooling_policy']
    assert not list((OUT/'stops').glob('*.json'))
    from eval.proxytracer_ptt_q4_f1_o1_control import synthetic_acceptance
    control=put(OUT/'synthetic/independent-control-replay-r1.json',synthetic_acceptance())
    audit=put(OUT/'closeout/results-audit-r1.json',dict(passed=True,metadata_and_bytes_only=True,
        source_files=len(source['files']),live_and_archive_hash_checks=2*len(source['files']),source_roster_exact=True,
        original_stop=p0['files']['original_stop'],old_stop_preserved=True,train_coordinate_members=90,
        coordinates_post_only=True,journal_roots=len(events),expanded_events=len(flat),numeric_access_operations=len(accesses),
        unique_training_visits=90,pre_only_paired_A=True,B_post_only=True,test_numeric_reads=0,
        phase_access_counts=[dict(phase=k[0],side=k[1],count=n) for k,n in sorted(counts.items())],
        engineering_A_updates=9,engineering_B_updates=12,production_updates=0,
        model_tensor_loads=0,new_optimizer_updates=0,independent_control_replay=control,
        pilot=execution['complete'],execution=ref(OUT/'closeout/execution-complete.json')))
    now=datetime.now(timezone.utc);activity=(now-datetime.fromisoformat(policy['start'])).total_seconds()
    remaining_entry_allowance=1800.
    forecast=put(OUT/'closeout/full-budget-recommendation-r1.json',dict(passed=True,
        immutable_numeric_forecast=root['budget'],numeric_execution_remaining_seconds=budget['conservative_remaining_seconds'],
        additional_full_entry_engineering_allowance_seconds=remaining_entry_allowance,
        conservative_total_remaining_seconds=budget['conservative_remaining_seconds']+remaining_entry_allowance,
        current_activity_seconds=activity,
        conservative_full_cumulative_seconds=activity+budget['conservative_remaining_seconds']+remaining_entry_allowance,
        proposed_hard_seconds=10800,proposed_forecast_gate_seconds=8640,reserve_seconds=300,
        formal_budget_approved=False,original_numeric_budget_json_unchanged=True))
    numeric=[]
    for n,v in real.items():
        for phase in ('B','A'):
            a=v[phase];numeric.append([n,phase,a['visits'],f"{a['loss']:.9f}",f"{a['gradient_max_abs']:.9g}",f"{a['parameter_max_abs']:.9g}",'通过'])
    times=[]
    for v in timing['buckets']:
        times.append([v['label'],f"{v['cold_seconds']:.3f}",f"{v['warm_min_seconds']:.3f}–{v['warm_max_seconds']:.3f}",f"{v['endpoint_total_seconds']:.3f}"])
    rb=timing['typed_snapshot_readback'];layout=timing['eval_layout']
    pure=100*budget['A_step_seconds']+600*budget['B_step_seconds']
    report=rf'''# Q4-F1-O1：P0—P1工程、权限、CUDA计时与完整预算报告

日期：2026-11-16。状态：**本轮登记的训练侧工程先导完成；正式final90训练和外层30访问评价尚未启动。**

## 1. 结论

已完成只读P0、90训练post新坐标、59项CPU合成检查、三次预登记真实A/B数值对照、A90／J-S B30／J-P B30三桶计时、typed读回、训练post布局及独立访问日志核验。原门全部通过，共21次可丢弃优化器更新。

本轮没有新的F1、CE或Brier成绩。3步工程终态不能初始化正式生产模型；原NR2源内85.6323%／81.3300%结果保持不变。

下一节点是正式预算确认。建议累计3小时硬上限、2.4小时保守预计门，含本轮已发生先导，预留5分钟收尾。完整正式入口与外层数值投影需在新恢复合同下接线、冻结和验收，不能把当前永久拒绝测试的先导Reader直接开放使用。

## 2. 用户批准的范围

执行计划：`plan/ProxyTracer-PTT-Q4-F1-O1-fixed-fusion-outer-validation-plan-20261116.md`。

P0—P1独立累计上限3600秒，正常工作保留300秒收尾；从UTC 12:18:34（北京时间20:18:34）起计开发、认证、测试、CUDA、I/O及报告活动，不继承原实验活动或剩余额度。

保持PTT／STAT178融合、NR2数值政策、RECIPE、seed20261112、loss、AdamW／clip及原门不变。本阶段只允许原重复2／3／4的90个训练访问。外层重复1的30个访问只核验证书及字节hash，不decode字段、事件或raw178。

## 3. 固定final90身份及训练计数

| 项目 | 新身份 |
|---|---|
| scope | S1-DOM-vless-1，DOM5，VLESS |
| training_role | outer-final90 |
| inner_repeat | null，不冒充某个内折 |
| 训练访问 | 90，重复2／3／4 |
| 外层元数据 | 30，重复1，先导无数值权限 |
| 正式A100 | 100更新，每epoch全部90访问 |
| 正式每份B100 | 300更新，每epoch3批，每批30访问 |
| 正式最小矩阵 | 1A＋2B，合计700更新，另保留固定LR参照 |
| typed schema | typed_q4_f1_o1 |
| readout／pooling | 原NR2融合192／ordered-parent-segment-fp64-accumulate-v1 |

B生产计数、epoch末第三批、`3*epoch`、`steps//3`／`steps%3`、部分epoch及90成员核验均已适配。工程B3步为完整epoch1、partial=false；旧200步／两批epoch身份会被拒绝。

合成90访问日程验证A100=100批、B100=300批，每epoch每访问一次。B每batch一条/URL，原全局类质量乘3后五类各0.2、总和1，不额外除以30、90或5。

## 4. 代码与来源保护

新增包：`eval/proxytracer_ptt_q4_f1_o1/`，输出：`outputs/proxytracer-ptt-full/q4-f1/run-01/o1/run-01/`。

- 模型、trainer、pooling直接引用已冻结NR2实现，不重写科学计算。
- 新fit及typed资格仅适配final90成员和三批epoch，保持科学helpers不变；CPU AST／接口检查已通过。
- 新Reader借用原认证字段／统计算法，先导capability的test_ids和validation_ids均为空；test、validation及所有test seal入口永久拒绝，cache命中也先检查。
- 新runtime、p0、freeze、pilot和launch具有独立一小时资源及单次启动标记；未启动旧时钟或覆盖旧输出。
- 全部{len(source['files'])}份live／archive源码核验一致，原停止SHA保持。独立控制重放代码在报告期另存，只作无数据的控制流程验收，没有参与21次数值训练；未来正式入口须重新冻结完整实际执行来源。

## 5. P0认证结果

1. NR2完整源内训练、报告、audit与source均认证成功。
2. final训练90／test30访问ID不交叉，30 URL在训练／测试都存在，每训练URL重复为2／3／4，测试重复1；本轮仍是已见URL的新访问。
3. 原post120／train-pre90字段证书链可复用。测试30份只读取证书与做byte hash；未读取selected包值。无需全量重扫PCAP。
4. 已认证90×pre/post的训练STAT178证书链；未提前生成测试post统计。
5. 固定STAT178-LR的final90元数据、L3／lambda0.01、类别、训练ID及模型字节认证成功；没有加载LR张量或旧外层预测。张量坐标／推理兼容性仍待正式恢复核验，不提前称完全复用。
6. 历史Q3 DOM参考仅冻结既有根／module引用，未decode其外层预测。它的不同seed和历史选择身份保留。

物理连接全局排他性没有被访问ID核对替代，也没有新增一份虚假的flow零交集结论。

## 6. 90训练post新坐标

codec、STAT178尺度和17个FixedPopulation BN人口矩均使用同一90个训练post，`inner_repeat=null`。未使用训练pre拟合词表／尺度，未使用测试post适配，也没有平均三份内折坐标。

总拟合用时 **{coord['seconds']:.3f}秒**，复用合法字段和raw178缓存，不执行神经训练forward。

| 坐标 | 文件SHA256 |
|---|---|
| codec | `{coord['files']['codec']['sha256']}` |
| STAT178尺度 | `{coord['files']['stat_scale']['sha256']}` |
| FixedPopulation BN | `{coord['files']['statistics']['sha256']}` |

三者均含同一完整90成员；BN codec digest匹配。归一化、17个affine、constant/floor及不裁剪政策保持。

## 7. 合成验收

- fit身份、训练计数、snapshot进度及科学helpers：44项CPU检查通过。
- Reader成员、阶段、side及缓存权限：14项CPU检查通过。
- final90 A／B日程和类质量：1项CPU检查通过；合计59项。
- 工程A不能初始化生产B；旧inner／header／错误数量／partial身份拒绝。
- 独立无数据完整控制重放通过：A＋JS＋JP合格后模型seal，三臂预测后prediction-seal，随后评分；13种错误顺序／权限操作被拒绝。该重放没有读取实际外层或执行CUDA，并不替代未来正式测试投影接口的实际来源认证。

## 8. 三次真实retain／two-pass对照

每序列固定final90初始化及新坐标：先用固定B30前缀比较，再用排序前三URL、训练重复2／3的A6比较。未根据结果换成员、seed或门。

{table(['序列','阶段','访问数','loss（工程目标）','最大梯度绝对差','最大参数绝对差','原完整门'],numeric)}

比较覆盖全部model／transport参数和梯度、AdamW状态、loss、RNG、固定buffer、各路径调用和输出，atol=rtol=1e-4，loss门1e-5；三次全部通过。

这是工程等价性证据，不是新业务分类成绩，也不证明整个CUDA网络逐位确定。

## 9. 三桶CUDA计时与typed读回

{table(['桶','冷步秒','暖步秒范围','三步端点总秒'],times)}

两个B端点均恰好3步、epoch1且partial=false。工程A只能初始化本轮同90角色工程J-P，不能供生产使用。

| 检查 | 最大logit绝对差 | 结果 |
|---|---:|---|
| typed构建／FixedBN／严格state读回 | {rb['maximum_abs_logit_error']:.9g} | 通过 |
| 2048对1024包eval微批 | {layout['packet_partition_max_abs']:.9g} | 通过 |
| 训练访问拆分批次 | {layout['parent_batch_split_max_abs']:.9g} | 通过 |
| 父访问排列 | {layout['parent_permutation_max_abs']:.9g} | 通过 |

重放仅使用30个合法训练post；未改live参数、运行模式、buffer或counter，生产用途加载工程snapshot被拒绝。

整卡2秒采样：平均利用率 **{execution['gpu']['mean_percent']:.2f}%**，峰值 **{execution['gpu']['peak_percent']:.0f}%**，峰值显存 **{execution['gpu']['peak_memory_MiB']:.0f} MiB**。平均覆盖构建、数据准备、对照、封存和空隙，不能视作纯训练kernel占用；峰值还包含retain参考的显存，不应直接当成生产two-pass常驻量。

本轮没有为占满显存而开启并发、AMP或CUDA Graph；执行政策未变。A90四view暖步比B30单view明显更慢，必须分项外推。

## 10. 权限与更新计数独立核验

| 类别 | A更新 | B更新 | 合计 |
|---|---:|---:|---:|
| 三次A6／B30双执行 | 6 | 6 | 12 |
| A90／JS-B30／JP-B30三步计时 | 3 | 6 | 9 |
| 全部先导 | 9 | 12 | 21 |

所有模型均工程资格，生产更新0。{len(events)}条journal根hash链、{len(flat)}条展开事件及{len(accesses)}次访问操作通过，均只涉及90个合法训练访问；pre仅配对A，B全post，无validation／test数值投影。原停止与所有旧结果保留。

## 11. 实际活动与正式预算建议

执行完成封存活动 **{execution['activity_seconds']:.3f}秒（{execution['activity_seconds']/60:.2f}分钟）**；截至报告生成计时点约{activity/60:.2f}分钟，完整报告与最后核验仍计入本轮一小时。最后可继承值以`closeout/results-complete.json`为准，不用较早750秒快照漏计报告期活动。

实测生产外推：

\[
100\times{budget['A_step_seconds']:.6f}+600\times{budget['B_step_seconds']:.6f}
\approx{pure:.1f}\text{{秒}}\approx{pure/60:.1f}\text{{分钟}}.
\]

这只是更新循环代理。原不可变`budget.json`另按1.35倍更新＋900秒I/O、坐标认证、推理／评分与收尾预留，得到数值执行保守剩余 **{budget['conservative_remaining_seconds']/60:.1f}分钟**。

为避免漏计尚未完成的正式入口／全局封存调度／外层post统计投影接线与合成验收，另显式预留 **30分钟**。调整后的完整剩余保守估计约 **{(budget['conservative_remaining_seconds']+remaining_entry_allowance)/60:.1f}分钟**；加当前已发生活动累计约 **{(activity+budget['conservative_remaining_seconds']+remaining_entry_allowance)/3600:.2f}小时**。该补充不覆盖或改写原数值外推。

建议采用累计 **3小时硬上限、2.4小时保守预计门**，含已发生先导，保留5分钟收尾；尚未获正式批准。估计不是必然完成承诺，若实测正式入口或读取成本使预计超门，先封存再报告，不通过改模型、少训一批或放宽数值门解决。

## 12. 可以复用与尚需完成

可复用：本次认证的source／成员信息、训练字段与raw178证书、90-post codec／BN／STAT尺度、合成与工程核验记录、LR元数据及模型字节来源。

不可作为正式模型复用：三步工程A、两个三步B、三次retain／replay副本；正式需从固定初始化完成1份A100和2份B300。

正式预算确认后仍须：

1. 冻结新完整恢复合同、累计活动及正式源码；完成可恢复全局调度和实际外层post入口的授权／合成验收。
2. 认证新90训练坐标与来源兼容后复用；LR完成张量／坐标核验，不满足则按已固定L3目标最多重拟合一次，不搜索。
3. 完成100A＋600B更新，独立封存全部正式模型。
4. 才开放原30个测试post，认证／生成同schema的STAT178，使用训练尺度，不读test-pre。
5. 全预测封存后一次评分，报告主JP−JS、LR参照、完整CM、翻转、CE/Brier及已登记配对区间。

本轮训练侧工程通过只是进入该正式比较的前提，不推出外层性能、不保证超过85.63%，也不强化未知URL或跨协议结论。

## 13. 文件入口

- 实施包：`eval/proxytracer_ptt_q4_f1_o1/`。
- pilot根：`{execution['complete']['path']}`，SHA256 `{execution['complete']['sha256']}`。
- 独立核验：`{audit['path']}`；补充预算：`{forecast['path']}`。
- 90-post坐标及三次完整对照／typed／布局证据均在本轮输出目录。
- 报告生成与复核：`eval/report_ptt_q4_f1_o1_pilot_20261116_r1.py`。
- 独立无数据控制重放：`eval/proxytracer_ptt_q4_f1_o1_control.py`；正式运行前须纳入其实际执行源码冻结，不能把本次合成引用当成生产model seal。
'''
    REPORT.parent.mkdir(parents=True,exist_ok=True)
    with REPORT.open('x',encoding='utf-8',newline='\n') as f:f.write(report)
    activity=(datetime.now(timezone.utc)-datetime.fromisoformat(policy['start'])).total_seconds()
    assert activity<3600
    final=put(OUT/'closeout/results-complete-r1.json',dict(passed=True,status='pilot_complete_awaiting_formal_budget',
        pilot=execution['complete'],execution=ref(OUT/'closeout/execution-complete.json'),audit=audit,previous_closeout=ref(OUT/'closeout/results-complete.json'),
        report=ref(REPORT),budget_recommendation=forecast,independent_control=control,
        report_builder=ref(Path(__file__).resolve()),control_source=ref(ROOT/'eval/proxytracer_ptt_q4_f1_o1_control.py'),
        activity_seconds=activity,hard_seconds=3600,execution_activity_seconds=execution['activity_seconds'],
        physical_disposable_A_updates=9,physical_disposable_B_updates=12,
        production_started=False,test_numeric_reads=0,old_results_and_stops_preserved=True,
        full_budget_approved=False))
    print(json.dumps(dict(passed=True,report=ref(REPORT),closeout=final,activity_seconds=activity),ensure_ascii=False))


if __name__=='__main__':main()
