"""Metadata-only engineering closeout. No Torch, training, query, or H reader."""
from __future__ import annotations
import csv
import io
import json
import math
from pathlib import Path
import time
import common as c
import forecast_closeout

def span(seconds):
    seconds=int(round(seconds));return f'{seconds//3600}小时{seconds%3600//60}分{seconds%60}秒'

def execute():
    clock=c.Clock();c.initialize(clock);clock.closing=True
    with clock.phase('metadata-only-independent-verified-budget-closeout'):
        parent=c.verify_receipt(c.OUT/'P0-P2-complete.json')
        independent=c.read(c.OUT/'independent-closeout.json')
        c.require(independent['passed'] and independent['scientific_candidates']==72
            and independent['tensor_decodes']==0 and independent['model_fits']==0,'independent no-tensor72 candidate readback')
        cfg=c.read(c.OUT/'inventory.json')
        entries=c.read(c.OUT/'P2-endpoint-registry.json')['endpoints']
        timing=c.read(c.OUT/'timing.json');gpu=c.read(c.OUT/'runtime/gpu.json')['summary']
        replay=c.read(c.OUT/'runtime/serial-parallel-replay.json');qual=c.read(c.OUT/'P2-acceptance.json')
        schema=c.read(c.OUT/'P0-source-schema-certificate.json')
        c.require(schema.get('passed') is True,'ancestrally authenticated Z167 physical-layout certificate')
        cost=forecast_closeout.build(entries,timing['scopes'],clock.activity())
        cost['recommended_cumulative_hard_seconds']=math.ceil(cost['suggested_cumulative_hard_seconds']/3600)*3600
        cost['recommended_forecast_gate_seconds']=.8*cost['recommended_cumulative_hard_seconds']
        cost['source_scheduler_policy']='retain verified four-stream policy; measured4-vs1 speedup1.0306 only, not4x'
        c.immutable(c.OUT/'P2-forecast-stratified-v2.json',cost)
        stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(cost['rows'][0]));writer.writeheader();writer.writerows(cost['rows'])
        c.atomic(c.OUT/'P2-timing-strata-v2.csv',stream.getvalue().encode('utf-8'))
        repair=c.read(c.OUT/'engineering-repair-contract.json')
        for name,h in repair['old_stops'].items():c.checked(c.ROOT/name,h,'original engineering stop retained unchanged')
        launch_stop=c.OUT/'independent-verification-stop.json'
        c.require(c.fs(launch_stop).exists(),'external verifier launch stop retained')
        # Verify own candidate receipts individually, including any partial ones;
        # this count is independent of the controller's in-memory scope list.
        receipt_paths=list(c.fs(c.OUT/'scopes').glob('**/models/*.complete.json'))
        c.require(len(receipt_paths)==72,'on-disk accepted candidates reconcile with complete registry')
        for path in receipt_paths:c.verify_receipt(path)
        doc='# MFP1：局部MoE读出与MUR后训练结合——P0—P2详细验收报告\n\n'
        doc+='日期：2026-11-01。状态：**工程先导及独立封存验收通过，完整120任务源内实验等待累计预算确认。未读取source-query或实际H，尚无新业务F1结果。**\n\n'
        doc+='## 1. 本轮实际检验了什么\n\n'
        doc+='固定CC1 native M8、原Z167-POS与MUR父政策，在共享167维线性主路上增加固定门控的T11局部专家。真实X/T的192访问参考决定门控尺度、中心、带宽和有限秩白化；输入只来自每条实际视图自己的post167。四风险为S、均匀P0、已选MUR权重PW、同机制Group及其冻结政策GW。\n\n'
        doc+='输出为`W*x + V*psi(x) + b`；原W-L2=.0025，新增V-L2=.0025*kappa，kappa=1/10/100，bias不罚、tau=0。门控三个固定seed，K≤4，局部块最多36维。本轮没有新生成器、傅里叶分支、GAN、恢复损失或新评分。\n\n'
        doc+='## 2. 冻结数据、权限和来源\n\n'
        doc+='原六业务、四TCP、五折全局内容划分保持；同内容全部部署、重复、两侧与内部flow整体划分。P/G风险精确继承1488行X/A/N/T、每类质量1/6和总生成质量1/30；S继承其原336行完整风险。\n\n'
        doc+='P0认证120个source作用域、20组冻结政策及480个OFF逻辑来源。基础与已选描述合计注册600条，实际独立历史参数文件582个；这些是注册引用数，不是本轮新增模型数。新参数只在固定四作用域加载和拟合。\n\n'
        doc+='补充的物理布局证书沿已有认证祖先追溯到PQ2表示代码，独立确认T11为96:107、F/Uup/Udown/下行零箱索引106/98/99/27；未读取特征schema之外的张量，也未现场给新训练文件授权。证书见`P0-source-schema-certificate.json`。\n\n'
        doc+='本轮实际H、H-pre、query-pre、目标U训练数值及source-query读取均为0。116条受限数值读取事件与封存日志一致；继承日志缺失计数的新包装明确标为“由封闭source能力推断”，没有补写旧事件。首次持久预算起点前的人工检查保留覆盖缺口，并计入300秒保守额度，不能称为完整逐open系统审计。\n\n'
        doc+='## 3. 实际执行规模\n\n| 角色组 | 实际query部署（本轮未评价） | 门控seed数 | 新候选头 | 作用域总秒 |\n|---|---|---:|---:|---:|\n'
        for t in timing['scopes']:
            doc+=f"| {t['excluded_deployment']} | {t['query_deployment']} | {len(t['seeds'])} | {t['endpoints']} | {t['total_seconds']:.3f} |\n"
        doc+='\n合计72个唯一候选、16个历史OFF独立风险重放、8次数值重放拟合。合成检查及其拟合另计工程时间，不作为科学端点。全部72个候选在磁盘receipt、主注册表和独立核验之间一致，没有只凭完整scope的内存计数判断产物。\n\n'
        doc+='## 4. 数值验收\n\n| 指标 | 实测 | 原门 |\n|---|---:|---:|\n'
        doc+=f"| 最大原W/V/b坐标梯度 | {qual['max_original_gradient']:.12g} | ≤1e-5 |\n"
        doc+=f"| 最大目标独立重放误差 | {qual['max_objective_replay_error']:.12g} | <1e-10 |\n"
        doc+=f"| 最大梯度独立重放误差 | {qual['max_gradient_replay_error']:.12g} | <1e-10 |\n"
        doc+=f"| 最大LBFGS更新 | {max(e['lbfgs_updates'] for e in entries)} | ≤1024阶段更新 |\n"
        doc+=f"| 最大函数评价 | {max(e['function_evaluations'] for e in entries)} | ≤20000 |\n"
        doc+=f"| 使用Newton的候选 | {sum(e['newton_updates']>0 for e in entries)} | 最多32更新 |\n"
        doc+='\n独立进程仅使用stdlib和不解码的SHA核验，检查72个模型、6份basis、16个OFF证书、全部直接成员、源作用域权限和预算。没有导入Torch、重推理或重新训练。局部有效秩34—36，不通过增加秩或更改阈值消除困难模态。\n\n'
        doc+='## 5. 工程停止与同目标修订\n\n'
        doc+='1. run-01在真实训练前因严格确定性模式不支持CUDA cumsum停止。后用CUDA64下三角乘法计算等价CDF；边界选择和NumPy公式核验通过，未关闭严格确定性。\n'
        doc+='2. run-02在首个真实参考的白化检查停止，尚无新候选头。Gram/EIGH白化协方差误差1.2818e-7未过1e-8门；同一数学定义的加权设计薄SVD维持rank35及原阈值，误差6.7541e-12。之后新增条件数约1e9的合成检查。\n'
        doc+='3. 新适配器为继承数值日志明确计数来源，旧日志和停止记录不回写。\n'
        doc+='4. 首次独立核验进程因启动时缺少workspace环境变量，路径重复而退出；补齐启动环境后核验通过，不改模型或验收器。该退出记录保留。\n\n'
        doc+='这些修订、前置开发和收尾全部继承同一3600秒预算，未重新起算。旧两个停止记录及诊断均保留；不是将它们改判成功。\n\n'
        doc+='## 6. CUDA与执行效率\n\n'
        fit=gpu['fit']
        doc+=f"- 生产训练、门控、特征与数值重放为CUDA float64，TF32关闭，无CPU训练回退。\n- 拟合窗口设备利用率均值{fit['utilization_mean']:.2f}%，峰值{fit['utilization_max']:.0f}%；设备显存峰值{fit['memory_peak_MiB']:.0f}MiB。\n- Torch峰值allocated {gpu['torch_peak_allocated_MiB']:.1f}MiB、reserved {gpu['torch_peak_reserved_MiB']:.1f}MiB。\n"
        doc+=f"- 固定四风险重放：串行{replay['serial_seconds']:.3f}s，四流{replay['parallel_seconds']:.3f}s，速度比{replay['speedup']:.4f}。四风险logits、概率和目标差均为0。\n"
        doc+='\n四流只在该小重放组快约3%，不能声称四倍提速或统计稳定的吞吐优势。先导实际上始终使用四流，并没有自动搜索或切换更快并发；未来完整合同应明确沿用已验收调度。设备采样不具有本进程独占归因。小型凸头的CPU调度、线搜索和同步会限制利用率，增加占用率本身不是效率结论。\n\n'
        doc+='## 7. 详细计时\n\n| 阶段 | 实测秒 |\n|---|---:|\n'
        for phase in timing['phases']:doc+=f"| {phase['phase']} | {phase['seconds']:.3f} |\n"
        doc+=f"\n候选拟合窗口合计{sum(t['fit_wall_seconds'] for t in timing['scopes']):.3f}s；不含8次额外重放。首作用域及先导修复前后的开发活动均计入累计。原P2完成时累计{span(c.read(c.OUT/'P2-budget-snapshot.json')['activity_seconds'])}，最终预算交接另记收尾后的累计值。\n\n"
        doc+='## 8. 修订后的完整source预计\n\n'
        doc+='原P2 forecast仅用平均四流吞吐，且剩余准备次数未计三个部分完成作用域。保留旧文件；本报告采用新的144格风险×kappa×角色×seed账本：72个兼容候选复用，剩4248个；116全新作用域＋3个补seed作用域，共119次加载、354份剩余basis。\n\n'
        doc+='| 场景 | 剩余活动 | 含当前活动的累计 | 依据 |\n|---|---:|---:|---|\n'
        for name,title,why in [('typical','典型','同风险/正则均值＋实测pooled重叠'),('conservative','经验保守','同风险/正则最大耗时＋pooled重叠＋20%'),('min_scope_overlap_stress','较低并行重叠压力场景','同风险/正则最大耗时＋最小scope重叠＋20%')]:
            z=cost[name];doc+=f"| {title} | {span(z['remaining_seconds'])} | {span(z['cumulative_activity_seconds'])} | {why} |\n"
        doc+='\n三种均显式预留1200秒用于完整调度、兼容读回、前向、选择、评分、统计及报告；此项是估计，不是已测时间。仅测f0/G0/i1，后续折／mask可能出现未见长尾；这些是经验预测，不是严格最坏上界。三seed及M8不增加独立内容数。\n\n'
        doc+=f"**建议完整source累计硬上限{span(cost['recommended_cumulative_hard_seconds'])}，预计门{span(cost['recommended_forecast_gate_seconds'])}，包含全部已发生工程活动。**完整轮仅120个source任务，实际H继续禁止。等待用户确认的时间不计活动；恢复须以封存累计为基数，不能继续用初始墙钟把等待时间算入。\n\n"
        doc+='## 9. 后续范围与当前结论\n\n'
        doc+='工程与数值资格已经建立；业务有效性尚未评价。获预算确认后，需另立source-only恢复合同，核验复用72候选及OFF来源，补齐其余4248候选与剩余scope/seed，再按全局模型封存→query post预测→预测封存→标签评分→有限正则选择的顺序完成。\n\n'
        doc+='原LR、同容量S、Group、固定kappa及选后结果全部报告。若未显示新增用途，不自动开启傅里叶、增加专家或放大材料质量。完整H仍需独立合同，历史H不变成新的外部盲测。\n\n'
        doc+='机器可读证据：`P2-acceptance.json`、`independent-closeout.json`、`P0-source-schema-certificate.json`、`P2-forecast-stratified-v2.json`、`P2-timing-strata-v2.csv`；旧`P2-forecast.json`及全部停止记录保持。\n'
        report=c.DOC/'P0-P2-engineering-cuda-timing-report-verified.md';c.atomic(report,doc.encode('utf-8'))
    # Close the activity ledger before presenting the next budget question.
    final_budget=dict(passed=True,charged_activity_seconds=clock.activity(),hard_seconds=3600,
        activity_closed_unix=time.time(),waiting_for_confirmation_counts_as_activity=False,
        required_next_base='inherit charged_activity_seconds, then start a new activity session',
        old_origin_kept=True,full_source_authorized=False,H_authorized=False)
    c.immutable(c.OUT/'budget-handoff-complete.json',final_budget)
    c.event(operation='engineering_verified_closeout',new_training=0,source_query_reads=0,H_reads=0)
    source_files=[Path(__file__),Path(forecast_closeout.__file__)]
    c.seal(c.OUT/'verified-closeout-complete.json',[
        c.OUT/'P0-P2-complete.json',c.OUT/'independent-closeout.json',c.OUT/'P0-source-schema-certificate.json',
        c.OUT/'P2-forecast-stratified-v2.json',c.OUT/'P2-timing-strata-v2.csv',c.OUT/'budget-handoff-complete.json',
        c.OUT/'engineering-repair-contract.json',launch_stop,report,*source_files,c.OUT/'logs'/(clock.session+'.jsonl')],
        full_source_authorized=False,H_authorized=False,scientific_candidates=72,new_training_in_closeout=0,
        source_query_reads=0,H_reads=0,activity_seconds=final_budget['charged_activity_seconds'],
        report=c.rel(report),recommended_hard_seconds=cost['recommended_cumulative_hard_seconds'],
        recommended_gate_seconds=cost['recommended_forecast_gate_seconds'])
    print(c.data_bytes(dict(passed=True,report=c.rel(report),activity_seconds=final_budget['charged_activity_seconds'],
        remaining_typical_seconds=cost['typical']['remaining_seconds'],remaining_conservative_seconds=cost['conservative']['remaining_seconds'],
        remaining_stress_seconds=cost['min_scope_overlap_stress']['remaining_seconds'],
        recommended_hard_seconds=cost['recommended_cumulative_hard_seconds'],recommended_gate_seconds=cost['recommended_forecast_gate_seconds'])).decode())
    return 0

if __name__=='__main__':raise SystemExit(execute())
