"""Completed-source interpretation using sealed JSON/CSV only; no new scoring."""
import os
os.environ['KTA1_OUTPUT_RELATIVE']='outputs/n-slot-loss-smoothing-nls1/run-01/full'
os.environ['KTA1_DOCUMENT_RELATIVE']='docs/n-slot-loss-smoothing-nls1'
os.environ['NLS1_EXECUTION_STAGE']='source-full'
import time
from pathlib import Path
import common as c
import full_runtime as rt

def table(headers,rows):
    def fmt(v):return f'{v:.6f}' if isinstance(v,float) else str(v)
    return '\n'.join(['|'+'|'.join(headers)+'|','|'+'|'.join(['---']*len(headers))+'|',
        *['|'+'|'.join(fmt(v) for v in row)+'|' for row in rows]])

def main():
    rt.authorize();clock=rt.Clock();clock.closing=True;c.initialize(clock);clock.guard()
    receipt=c.verify_receipt(c.OUT/'complete.json');summary=c.read(c.OUT/'summary.json')
    proof=c.read(c.OUT/'independent-verification.json');c.require(receipt['execution_passed'] and proof['passed'],'complete accepted source experiment')
    modelseal=c.verify_receipt(c.OUT/'models-complete.json');predseal=c.verify_receipt(c.OUT/'predictions-complete.json')
    evaluation=c.verify_receipt(c.OUT/'evaluation/complete.json');ev=summary['evaluation_summary']
    c.require(len(ev['comparisons'])==5 and ev['prediction_rows']==20160 and not summary['actual_H_completed'],'same fixed source-only results')
    points={r['arm']:r for r in ev['performance']};numerics=proof['endpoint_rows']
    report=c.read(c.OUT/'report-index.json')['report']
    record=dict(passed=True,metadata_only=True,model_tensor_decodes=0,new_training=0,new_inference=0,new_scoring=0,new_statistics=0,
        old_results_preserved=True,source_only=True,actual_H_completed=False,
        source_roles=120,accepted_A1=360,reused_pilot=36,new_full_fits=324,old_references=480,
        score_rows=20160,independent_contents=18,independent_visits=288,
        max_new_gradient=max(r['max_gradient'] for r in numerics),
        max_objective_replay_error=max(r['objective_replay_error'] for r in numerics),
        max_gradient_replay_error=max(r['gradient_replay_error'] for r in numerics),
        top_seal_members=len(receipt['files']),model_seal_members=len(modelseal['files']),
        prediction_seal_members=len(predseal['files']),evaluation_seal_members=len(evaluation['files']),
        primary_comparisons=ev['comparisons'],C_cost_all_passed=ev['all_C_practice_cost_passed'],
        complete=c.descriptor(c.OUT/'complete.json'),report=report,activity_seconds=clock.activity(),
        decision='close_fixed_N_temperature_quarter_candidate_no_automatic_H_or_temperature_search')
    c.immutable(c.OUT/'closeout-review.json',record)
    labels={'C1':'主候选−旧L-P','C2':'主候选−同K11原CE','C3':'主候选−同温度K00','C4':'主候选−同温度PERM','C5':'核×损失交互'}
    lines=['# NLS1完整源内结果：结项解读','',
        '**完整120任务已正常结束，数值、来源、封存和统计验收均通过。固定N温度0.25没有建立分类增量；按预登记规则关闭这一候选，保留原CE结果，不自动推进实际H或搜索温度。**','',
        '## 1. 实际完成的实验','',
        '原167维、实际M8、四槽质量与LR不变，只对生成槽使用0.25×CE(z/0.25,y)。三核均接受相同对照，真实X/A/T普通CE，W-L2=0.0025且bias不罚；推理原z及softmax(z)。','',
        '复用36个先导A1，新增324个LR；合计360个A1及480个旧引用，共840端点。全部模型封存后读取120份source-post，全8640条新预测封存后读取120份标签和11520条旧参考预测。20160评分行仍对应18内容、288次不同访问；未执行实际H。','',
        '## 2. 七管线完整成绩','',
        table(['方法','F1_U（%）','F1_C（%）','完整六类F1（%）','CE_U','Brier_U'],
            [[r['arm'],100*r['F1_U'],100*r['F1_C'],100*r['F1_all'],r['CE_U'],r['Brier_U']] for r in ev['performance']]),'',
        '## 3. 五项主比较','',
        table(['对比','ΔF1_U（pp）','99%下界（pp）','99%上界（pp）','正向支持'],
            [[labels[r['comparison']],100*r['delta_F1_U'],100*r['lower99'],100*r['upper99'],r['supported_positive']] for r in ev['comparisons']]),'',
        '五项点估计均为负，全部区间跨零。结论是未建立增量，且点估计不利；不能改写为五项统计显著退化、等效，或所有损失干预均无效。共享18内容分层bootstrap10000次，五项各99%区间及同draw交互，64次CPU重放误差约3.33e−16。','',
        '## 4. 干预没有修复目标边界','',
        '保持同一K11材料，只将原CE改成低温损失：960个U角色事件修复1次、新增7次，U→C由240增至246，真实类别margin平均下降约0.1070。相对旧L-P则修复9次、新增23次，U→C由232增至246。','',
        'K11的U-CE从0.774600上升至0.792240，Brier从0.369052上升至0.379491。这次不是分类提升伴随概率代价：U分类点估计和概率质量同时恶化。K00和PERM在同一低温政策下也有相同方向的U表现变化。','',
        table(['同材料A1−A0','ΔF1_U（pp）','ΔCE_U','ΔBrier_U'],
            [[k,100*(points[k+'_A1']['F1_U']-points[k+'_A0']['F1_U']),
                points[k+'_A1']['CE_U']-points[k+'_A0']['CE_U'],
                points[k+'_A1']['Brier_U']-points[k+'_A0']['Brier_U']] for k in ('K00P','K11P','K11Pperm')]),'',
        '这些同材料分项是完整结果的描述，未另造确认性区间。C实践代价10/10通过，不能替代U主效力检验。主候选相对S仍有+2.6636pp的描述性U-F1差，但不证明A1优于原CE或特别利用了新核。','',
        '## 5. 怎样解释这一负结果','',
        '训练诊断已经确认竞争熵降低、实际梯度发生变化，全部新目标也通过充分求解政策下的数值验收。因此，不能把结果归为“干预根本没实施”或继续默认增加求解步数就会奏效。','',
        '低温同时改变方向、范数及对已分离/未分离生成行的相对强调；它不会自动给真实U提供正margin。本轮没有支持这种固定竞争风险能修复生成→真实的边界迁移，也没有支持新核×低温的正交互。它仍不能唯一识别残差噪声、条件中心、类别支撑或源组成中哪一项是原因。','',
        '不能把概率恶化一律归因于过度自信。已有分项显示正确样本的分离度也可能下降；不同正确/错误集合的平均置信度具有组成变化，完整逐事件账本才是对应证据。','',
        '## 6. 数值、CUDA和成本','',
        table(['项目','实际值'],[['接受A1模型',360],['最大新目标梯度',record['max_new_gradient']],
            ['最大目标重放误差',record['max_objective_replay_error']],['最大梯度重放误差',record['max_gradient_replay_error']],
            ['剩324模型阶段墙钟（秒）',summary['timings'][1]['seconds']],
            ['完整轮子进程主体（秒）',summary['session_seconds']],
            ['本补充生成前累计活动（分钟）',clock.activity()/60],
            ['累计硬上限（分钟）',240]]),'',
        f"CUDA float64、四streams。训练窗口设备平均利用率{summary['gpu']['fit']['utilization_mean']:.2f}%、峰{summary['gpu']['fit']['utilization_max']:.0f}%，设备显存采样峰{summary['gpu']['fit']['memory_peak_MiB']:.0f}MiB。小凸模型、线搜索同步和I/O限制占用；设备采样不等于进程独占。",'',
        '完整轮实际主体约5分钟；累计活动另外包含先导、全流程开发、认证与结项，不应把4小时预算当作实际运行时长。本轮没有停止或收尾错误。等待确认时间已排除，旧预算和封存没有重置。','',
        '## 7. 结项与可保留的证据','',
        '保留K00-A0/原L-P及KTA1既有配对核证据；关闭的仅是“生成槽固定0.25缩放CE”这一候选。它没有否定代理关联、概率漂移建模或其他任务风险的可能用途。','',
        '不因为某个比较仍允许小幅正收益就自动追加温度或margin网格。若未来重新提出干预，应由新的具体假设与独立合同启动，而非继续修补本轮直到提分。','',
        '- [包含设计、配置、步骤、全部结果和CSV的完整报告](F:/Program/VSCode/MyGit/ProxyAnalysis/docs/n-slot-loss-smoothing-nls1/full-results-report-20261104.md)。',
        '- 运行完成：`outputs/n-slot-loss-smoothing-nls1/run-01/full/complete.json`。',
        '- 独立核验：同目录`independent-verification.json`。',
        '- 本补充元数据核验：同目录`closeout-review.json`。']
    path=c.DOC/'full-results-interpretation-20261104.md';c.require(not c.fs(path).exists(),'new interpretation, sealed report not modified')
    c.atomic(path,('\n'.join(lines)+'\n').encode('utf8'))
    c.seal(c.OUT/'final-review-complete.json',[c.OUT/'closeout-review.json',path,c.OUT/'complete.json',c.CODE/'full_closeout_review.py'],
        source_full_completed=True,actual_H_completed=False,new_scoring=0,new_statistics=0,activity_seconds=clock.activity())
    c.immutable(c.OUT/'closure-status.json',dict(passed=True,source_full_completed=True,actual_H_completed=False,
        fixed_candidate_closed=True,temperature_search_authorized=False,outer_H_authorized=False,
        activity_seconds=clock.activity(),closed_unix=time.time(),confirmation_wait_charged=False,
        final_review=c.descriptor(c.OUT/'final-review-complete.json'),report=c.descriptor(path)))
    clock.checkpoint('source-full-reviewed-candidate-closed',fixed_candidate_closed=True,actual_H_completed=False)
    print(c.data_bytes(dict(passed=True,report=c.descriptor(path),activity_seconds=clock.activity(),
        fixed_candidate_closed=True,actual_H_completed=False)).decode())

if __name__=='__main__':main()
