"""Q4-F1 pilot closeout from sealed bytes; no model/inference/training imports."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01'
DOC=ROOT/'docs/proxytracer-ptt-full/Q4-F1-P0-P1-engineering-and-budget-20261116.md'


def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def ref(p):return dict(path=Path(p).relative_to(ROOT).as_posix(),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def checked(r):
    p=ROOT/r['path'];assert p.resolve().is_relative_to(ROOT.resolve()) and ref(p)==r
    return read(p) if p.suffix=='.json' else None
def put(p,v):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(v,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)+'\n').encode()
    with p.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    assert p.read_bytes()==raw
    return ref(p)
def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+
        ['| '+' | '.join(map(str,r))+' |' for r in rows])


def main():
    pilot_ref=ref(OUT/'pilot-complete.json');pilot=checked(pilot_ref)
    execution=read(OUT/'closeout/execution-complete.json')
    assert pilot['passed'] and execution['returncode']==0 and not pilot['production_started']
    p0=checked(pilot['p0']);roles=checked(p0['files']['roles']);cache=checked(p0['files']['caches'])
    book=checked(p0['files']['inventory']);byid={r['session_id']:r for r in book['visits']}
    engineering=checked(pilot['engineering']);coordinates=checked(pilot['coordinates'])
    budget=checked(pilot['budget']);scheduler=checked(pilot['scheduler_synthetic'])
    assert cache['counts']==dict(pre=90,post=90) and coordinates['new_LR_fits']==0
    assert scheduler['A_assets']==3 and scheduler['B_models']==6 and scheduler['optimizer_updates']==0
    source=checked(pilot['source_manifest']);source_checks=0
    for row in source['files']:
        checked(row['live']);checked(row['archived']);source_checks+=1
    synthetic=checked(engineering['synthetic']);real=checked(engineering['real_equivalence'])
    timing=checked(engineering['timing'])
    assert synthetic['passed'] and real['passed'] and timing['passed']
    for value in timing['receipts'].values():
        endpoint=checked(value)
        assert endpoint['passed'] and not endpoint['production_complete'] and endpoint['fixed_buffer_proof']['passed']
        assert endpoint['validation_reads']==endpoint['outer_test_reads']==0
        for r in endpoint['snapshots'].values():checked(r)
        if 'asset' in endpoint:checked(endpoint['asset'])
    events=read(OUT/'control/access-events.json');previous=None;durable=[]
    for line in (OUT/'journals/access.jsonl').read_text(encoding='utf-8').splitlines():
        item=json.loads(line);raw=json.dumps(item['event'],sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()
        assert item['previous']==previous and hashlib.sha256(raw).hexdigest()==item['sha256']
        previous=item['sha256'];durable.append(item['event'])
    assert durable==events
    def flatten(rows):
        for row in rows:
            if 'operations' in row:yield from flatten(row['operations'])
            else:yield row
    numerical=[r for r in flatten(events) if 'side' in r and 'session_id' in r]
    for row in numerical:
        assert row['split']=='train'
        inner=row['inner_repeat'];role=roles['roles'][str(inner)]
        assert row['session_id'] in role['expected_train_ids'] and byid[row['session_id']]['repetition']!=1
        assert row['side']=='post' or (row['side']=='pre' and row['phase']=='A' and row['arm']=='Full-P')
    assert all(r['passed'] and r['bitwise_equal'] for r in coordinates['roles'].values())
    policy=read(OUT/'control/resource-contract.json')
    activity=(datetime.now(timezone.utc)-datetime.fromisoformat(policy['start'])).total_seconds()
    assert activity<policy['hard_seconds']
    audit_ref=put(OUT/'closeout/independent-audit.json',dict(passed=True,pilot=pilot_ref,
        source_pairs_checked=source_checks,journal_records=len(events),numerical_projections=len(numerical),
        all_pre_only_current_train_A=True,validation_reads=0,outer_test_reads=0,
        raw_stat_cache_certificates=180,compatible_BN_populations=3,LR_scales_bitwise_equal=3,
        production_started=False,new_training_or_inference_in_report=False,activity_seconds=activity,
        original_results_preserved=True))
    timing_rows=[[r['label'],r['visits'],*['%.4f'%x for x in r['step_seconds']],
                 '%.3f'%r['endpoint_total_seconds']] for r in timing['buckets']]
    eq_rows=[]
    for source_name,result in (('合成',synthetic),('真实训练侧',real)):
        for phase in ('A','B'):
            v=result[phase]
            eq_rows.append([source_name,phase,v['visits'],f"{v['gradient_max_abs']:.3e}",
                            f"{v['parameter_max_abs']:.3e}",v['fixed_buffers_and_counters_exact']])
    gpu=execution['gpu'];stops=sorted(p.name for p in (OUT/'stops').glob('*.json'))
    text=f'''# Q4-F1 P0—P1：固定BN行为融合工程验收及预算报告

日期：2026-11-16。状态：P0与P1完成；完整三内折生产训练尚未启动，等待预算确认。

## 1. 完成内容

- 已认证三折的60训练／30验证成员，精确复用三份头字段codec和固定BN总体矩。
- 已认证Q4完整W统计缓存90访问×pre/post共180份，保留当前角色授权；没有重扫PCAP。
- 已固定历史STAT178-LR的L3政策、lambda=0.01；三折当前train-post scaler与原LR的mu／scale逐位一致，旧参考可复用，无新LR拟合。
- 已完成固定BN＋融合192的合成与真实训练输入CUDA retain／two-pass核验、typed资产／checkpoint接口、训练侧eval布局、完整合成调度及短程稳态计时。
- 工程资产全部标为非生产；没有新的验证F1，也没有读取外层测试或验证pre。

## 2. 模型和数据合同

PTT原五专家／29字段／128维头字段表征，连接内及访问连接等权汇聚；增加完整同侧W事件的STAT178→64统计编码器，拼接为192维，融合类别头加独立STAT178→5直接线性路径。

17个字段BN使用本折训练post总体矩，gamma／beta可训练，buffer／counter固定。A为192→128→64投影及64→128→64残差预测器，原四view、温度0.2、mask0.15；B按原规则重置分类头，全部骨干与统计分支联合更新。推理仅post。

本轮范围是VLESS DOM5、重复2／3／4的三内折。生产阶段每折60训练／30验证，共90不同验证访问、30已知URL内容；外层重复1的30访问仍关闭。当前先导数值仅使用合法训练成员。

配置保持Conservative-rate、seed20261112；A lr0.0003、B lr0.00015、AdamW decay1e-4、clip5、dropout0.3、2048包微批、CUDA FP32。STAT尺度仍用原CUDA64正式归约；未改依赖版本或数值门。

## 3. 工程步骤与结果

1. P0认证历史封存、三折成员、头字段坐标、180份STAT缓存及固定LR政策。
2. 三折训练post尺度重放，与旧LR模型二进制中的尺度独立核对。
3. 合成稀疏专家输入、固定BN融合结构及A/B梯度重放。
4. 真实A6与B30训练输入retain／two-pass核验；不对全尺寸A60保留四view完整图。
5. 全尺寸A60、JS B30、JP B30各三次短程更新；工程A只初始化工程JP-B。
6. 验证新typed checkpoint、训练post eval布局和全矩阵合成屏障。
7. 封存计时、来源、权限、退出码和GPU采样，独立读取结果生成本报告。

{table(['输入','阶段','访问数','梯度最大绝对差','参数最大绝对差','固定buffer精确'],eq_rows)}

上述比较保持相同微批、mask、dropout RNG、目标和AdamW。沿用原atol=rtol=1e-4；统计编码每view一次、B类别及直接路径各一次，PTT独自重放VJP。工程通过表示数值与权限正确，不表示业务分类已提高。

## 4. 稳态计时

{table(['桶','访问数','冷步秒','暖步1秒','暖步2秒','端点总秒'],timing_rows)}

端点总时间包含初始化、当前训练字段／统计准备、哈希与保存。完整A60和有限A6验收分别记账，不把A6耗时冒充生产A60成本。

## 5. CUDA利用率

GPU为{pilot['runtime']['gpu']}，Torch{pilot['runtime']['torch']}、CUDA{pilot['runtime']['cuda']}。

执行期采样平均利用率{gpu['mean_percent']:.2f}%，峰值{gpu['peak_percent']:.0f}%，驱动显存峰值{gpu['peak_memory_MiB']:.0f}MiB。采样包括准备、哈希、保存及模型切换，且为整卡口径；不是单个kernel的SM占用率。神经训练与推理验收均在CUDA上执行，没有CPU训练回退。

保留two-pass和2048包微批。统计在访问级一次计算，未复制到每包；本轮没有用AMP、更改批量、增加模型并发或CUDA Graph换取吞吐。

## 6. 完整轮工作量及预算建议

剩余生产为3份A100＋6份B100，即300个A更新＋1200个B更新。工程短程资产不作为生产初始化；旧BN1头字段参照和历史EMA／LR参考通过身份核验后直接复用。

- 实测代理A暖步上界：{budget['A_warm_max_seconds']:.4f}秒；B暖步上界：{budget['B_warm_max_seconds']:.4f}秒。
- 训练循环保守代理约{budget['conservative_training_proxy_seconds']/60:.1f}分钟。
- 含准备、参考核验、训练轨迹eval、模型／预测封存、统一评分及收尾，经验剩余约{budget['empirical_remaining_seconds']/60:.1f}分钟。
- 保守剩余约{budget['conservative_remaining_seconds']/60:.1f}分钟，先导结项时保守累计约{budget['conservative_cumulative_seconds']/3600:.2f}小时。
- 截至本报告的累计工程活动约{activity/60:.2f}分钟；独立先导上限1小时，剩余约{(3600-activity)/60:.2f}分钟。本报告后空闲时间不继续计入已封存活动。

建议按计划采用完整轮累计5小时硬上限、4小时预计门，包含本轮全部活动并预留5分钟收尾。该资源政策尚待用户确认；先导通过不会自动开放完整训练或外层测试。

预算将所有生产工作重新计数，没有把工程三步计作生产A100，也没有把旧未用额度转移过来。正式恢复时应使用当前结项活动作为继承值，重新锚定活动时钟，排除人工等待时间。

## 7. 权限、封存和限制

独立核验{source_checks}组live／archive源码、{len(events)}条持久访问记录及{len(numerical)}次字段／统计投影。真实pre仅当前Pair A训练，validation数值、validation-pre及outer-test读取均为0。

停止记录：{', '.join(stops) if stops else '无数值执行停止'}。开发期合成测试原失败及其JUnit记录保留，不改写为首次即通过。

完整合成调度经过3个A、6个B、六模型屏障、六预测屏障及统一评分读回；这些为合成记录，0次真实生产更新。不能把合成产物与真实业务结果混装。

本轮尚未回答J-P能否超过J-S、BN1头字段FP或旧EMA EP。完整训练后将同时报告这些比较及强STAT178-LR参照；历史LR的选择OOF不构成新独立测试。

## 8. 产物

- 计划：`plan/ProxyTracer-PTT-Q4-F1-fixed-BN-behavior-fusion-plan-20261116.md`
- 新代码：`eval/proxytracer_ptt_q4_f1/`
- P0：`outputs/proxytracer-ptt-full/q4-f1/run-01/p0/complete.json`
- 先导：`pilot-complete.json`；工程：`engineering/run-01/complete.json`
- 坐标核验：`coordinates/complete.json`；分桶预算：`engineering/budget.json`
- 执行及GPU：`closeout/execution-complete.json`、`closeout/gpu-samples.json`
- 独立审查：`closeout/independent-audit.json`

原Q1—Q4、BN1及历史结果保持不变。报告代码只认证封存字节、读取已有JSON，不加载模型、不重推理、不重训或重评分。
'''
    DOC.parent.mkdir(parents=True,exist_ok=True)
    with DOC.open('x',encoding='utf-8') as f:f.write(text)
    result=put(OUT/'closeout/results-complete.json',dict(passed=True,pilot=pilot_ref,audit=audit_ref,
        report=ref(DOC),activity_seconds=activity,hard_seconds=3600,production_started=False,
        full_budget_pending=True,old_results_preserved=True))
    print(json.dumps(dict(complete=result,report=ref(DOC),activity_seconds=activity,forecast=budget)))


if __name__=='__main__':main()
