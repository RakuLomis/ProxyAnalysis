"""Read sealed pilot JSON/hashes; interpret training only, never fit or query."""
import statistics,time
import common as c
import runtime

def stats(values):
    v=sorted(values);return dict(min=v[0],median=statistics.median(v),mean=statistics.mean(v),max=v[-1],n=len(v))

def table(headers,rows):
    def fmt(v):return f'{v:.7g}' if isinstance(v,float) else str(v)
    return '\n'.join(['|'+'|'.join(headers)+'|','|'+'|'.join(['---']*len(headers))+'|',
        *['|'+'|'.join(fmt(x).replace('|','\\|') for x in row)+'|' for row in rows]])

def main():
    runtime.authorize();clock=runtime.Clock();clock.closing=True;c.initialize(clock);clock.guard()
    receipt=c.verify_receipt(c.OUT/'pilot-complete.json');summary=c.read(c.OUT/'pilot-summary.json')
    proof=c.read(c.OUT/'independent-verification.json');c.require(receipt['execution_passed'] and proof['passed'],'accepted pilot')
    c.verify_receipt(c.OUT/'models-complete.json');c.verify_receipt(c.OUT/'P0/complete.json')
    metas=[];diags=[];aliases=[]
    for entry in summary['endpoints']:
        c.verify_receipt(c.ROOT/entry['complete']['path'])
        metas.append(c.auth_json(c.ROOT/entry['metadata']['path'],entry['metadata']['sha256'],'sealed accepted pilot metadata'))
    for row in summary['role_records']:
        aliases.append(c.auth_json(c.ROOT/row['alias']['path'],row['alias']['sha256'],'sealed pilot exact aliases'))
        diags.append(c.auth_json(c.ROOT/row['diagnostics']['path'],row['diagnostics']['sha256'],'sealed training-only diagnosis'))
    c.require(len(metas)==36 and len(diags)==len(aliases)==12,'complete fixed pilot')
    for alias in aliases:
        s=alias['S'];c.require(s['ordinary']['objective']==s['low_temperature']['objective']
            and s['ordinary']['max_gradient']==s['low_temperature']['max_gradient'],'independent JSON S exact alias check')
    numerical=dict(max_new_gradient=max(m['audit']['max_gradient'] for m in metas),
        max_objective_replay_error=max(m['audit']['objective_replay_error'] for m in metas),
        max_gradient_replay_error=max(m['audit']['gradient_replay_error'] for m in metas),
        lbfgs_updates=stats([m['solver_log']['lbfgs_updates'] for m in metas]),
        function_evaluations=stats([m['solver_log']['function_evaluations'] for m in metas]),
        newton_models=sum(m['solver_log']['newton_updates']>0 for m in metas),
        fit_seconds=stats([m['solver_log']['seconds'] for m in metas]),
        task_seconds_sum=sum(m['solver_log']['seconds'] for m in metas),
        real_training_phase_wall_seconds=summary['timings'][-1]['seconds'])
    groups=[];risks=[]
    for kernel in ('K00P','K11P','K11Pperm'):
        rows=[r for d in diags for r in d['gradient_comparison'] if r['kernel']==kernel]
        oldH=[];newH=[];oldshare=[];newshare=[]
        for r in rows:
            old=r['ordinary'];new=r['low_temperature']
            a=next(x for x in old['partitions'] if x['subset']=='all');b=next(x for x in new['partitions'] if x['subset']=='all')
            oldH.append(a['wrong_class_conditional_entropy']);newH.append(b['wrong_class_conditional_entropy'])
            oldwrong=next(x for x in old['partitions'] if x['subset']=='wrong')['weighted_loss']
            newwrong=next(x for x in new['partitions'] if x['subset']=='wrong')['weighted_loss']
            oldshare.append(oldwrong/old['loss']);newshare.append(newwrong/new['loss'])
        groups.append(dict(kernel=kernel,gradient_cosine=stats([r['gradient_cosine'] for r in rows if r['gradient_cosine'] is not None]),
            gradient_norm_ratio=stats([r['low_temperature']['gradient']['norm']/r['ordinary']['gradient']['norm'] for r in rows]),
            ordinary_wrong_class_entropy=statistics.mean(oldH),low_temperature_wrong_class_entropy=statistics.mean(newH),
            ordinary_wrong_rows_loss_share=statistics.mean(oldshare),low_temperature_wrong_rows_loss_share=statistics.mean(newshare)))
        rows=[m['same_material_two_objectives'] for m in metas if m['kernel']==kernel]
        risks.append(dict(kernel=kernel,
            new_target_change=statistics.mean(r['A1_J025']['objective']-r['A0_J025']['objective'] for r in rows),
            common_CE_change=statistics.mean(r['A1_J1']['objective']-r['A0_J1']['objective'] for r in rows),
            common_CE_residual_gradient=stats([r['A1_J1']['max_gradient'] for r in rows])))
    original=summary['forecast']
    # Full scheduling/evaluation implementation is not finished by this P1.
    # Charge an explicit allowance rather than calling it measured training time.
    remaining_development_allowance=1200.
    revised=dict(passed=True,original_forecast=c.descriptor(c.OUT/'pilot-summary.json'),
        remaining_new_LR=324,original_measured_and_allowance_forecast=original,
        additional_full_scheduler_evaluation_implementation_allowance_seconds=remaining_development_allowance,
        additional_allowance_is_measured=False,
        predicted_remaining_seconds=original['predicted_remaining_seconds']+remaining_development_allowance,
        conservative_remaining_seconds=original['conservative_remaining_seconds']+remaining_development_allowance,
        conservative_cumulative_seconds=clock.activity()+original['conservative_remaining_seconds']+remaining_development_allowance,
        proposed_full_hard_seconds=14400,proposed_full_conservative_seconds=11520,
        includes_all_pilot_activity=True,confirmation_wait_charged=False,
        user_confirmation_required=True,full_round_authorized=False,estimate_not_guarantee=True)
    c.immutable(c.OUT/'full-budget-recommendation.json',revised)
    result=dict(passed=True,metadata_only=True,pilot_models=36,roles=12,A0_aliases=36,S_aliases=12,
        numerical=numerical,training_gradient_groups=groups,same_material_target_changes=risks,
        source_query_reads=0,old_predictions_decoded=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        new_fits=0,new_inference=0,new_data_decodes=0,business_results_available=False,
        original_complete=c.descriptor(c.OUT/'pilot-complete.json'),forecast=c.descriptor(c.OUT/'full-budget-recommendation.json'),
        activity_seconds=clock.activity())
    c.immutable(c.OUT/'postpilot-analysis.json',result)
    lines=['# NLS1先导：结果解读与完整轮预算建议','',
        '**P0—P1已完成：固定12角色、36个新A1模型全部通过工程与数值验收。尚未读取source-query，因此没有本轮业务F1、CE或Brier结论。完整轮未启动。**','',
        '## 1. 这次实际执行了什么','',
        '三核K00P/K11P/K11Pperm使用相同固定材料、原1488行、原质量1/30和167维。仅N槽采用0.25×CE(z/0.25,y)，真实X/A/T普通CE、W-L2=0.0025及bias无罚保持。模型仍是六类LR，后续推理用原始z及softmax(z)。','',
        '元数据认证覆盖120角色、360个旧三核模型及120个S。真实读取与新拟合仅原12个先导角色：36个A1、36个A0别名及12个无N的S精确别名。没有新核或新M8。','',
        '## 2. 数值验收','',table(['项目','结果'],[
            ['新目标接受模型','36/36'],['最大新目标原坐标梯度',numerical['max_new_gradient']],
            ['最大目标重放误差',numerical['max_objective_replay_error']],
            ['最大梯度重放误差',numerical['max_gradient_replay_error']],
            ['LBFGS更新范围',str(numerical['lbfgs_updates']['min'])+'—'+str(numerical['lbfgs_updates']['max'])],
            ['LBFGS中位更新',numerical['lbfgs_updates']['median']],
            ['函数评价范围',str(numerical['function_evaluations']['min'])+'—'+str(numerical['function_evaluations']['max'])],
            ['需要Newton收尾的模型',numerical['newton_models']]]),'',
        '保持4000迭代、20000函数评价、1024 LBFGS阶段及最多32 Newton；新目标梯度门1e−5、目标/梯度重放门1e−10。新模型在共同原CE下不驻点是目标改变的预期可能性，不能据此拒绝正确的新目标解。','',
        '## 3. 低温是否真正改变了训练竞争','',
        '下表在同一个冻结K00接收器处、只对原N训练行计算；不使用query，不是训练后的业务收益。范数比为低温/普通，表中为跨12角色中位数。','',
        table(['材料','梯度余弦中位','范数比中位','范数比最大','错类熵普通','错类熵低温','错误行损失份额普通','错误行损失份额低温'],
            [[r['kernel'],r['gradient_cosine']['median'],r['gradient_norm_ratio']['median'],r['gradient_norm_ratio']['max'],
                r['ordinary_wrong_class_entropy'],r['low_temperature_wrong_class_entropy'],
                r['ordinary_wrong_rows_loss_share'],r['low_temperature_wrong_rows_loss_share']] for r in groups]),'',
        '竞争熵确实降低，但K11合计梯度方向变化较小；K00部分角色的范数变化较大。故该干预不是“只旋转方向”，名义N质量保持也不代表有效训练作用保持。错误生成行的损失份额升高，是损失构成变化，不证明其对真实post有益。','',
        '## 4. 各自目标与共同原CE的取舍','',
        table(['材料','A1−A0：同一低温目标','A1−A0：共同原CE目标','A1在共同CE下最大残余梯度'],
            [[r['kernel'],r['new_target_change'],r['common_CE_change'],r['common_CE_residual_gradient']['max']] for r in risks]),'',
        '这里只在同一种材料、同一种目标内比较两个模型；不把低温目标绝对值较小当作更优。零logits处新旧定义本身就相差约0.044794。最终效力仍须完整120任务的真实post评价。','',
        '## 5. CUDA、实际耗时及预算','',
        table(['阶段','秒'],[[r['phase'],r['seconds']] for r in summary['timings']]),'',
        f"真实训练阶段含加载、别名、诊断和批次清理的墙钟为{numerical['real_training_phase_wall_seconds']:.2f}秒。36个任务内部拟合时间之和{numerical['task_seconds_sum']:.2f}秒是并行重叠量，不能当作额外墙钟。",'',
        f"数值窗口设备GPU平均{summary['gpu']['fit']['utilization_mean']:.2f}%、峰{summary['gpu']['fit']['utilization_max']:.0f}%；全进程设备峰{summary['gpu']['all']['utilization_max']:.0f}%，显存采样峰{summary['gpu']['all']['memory_peak_MiB']:.0f}MiB。全部生产数值使用CUDA float64和四持久streams，设备采样不代表进程独占。",'',
        '小LR、动态线搜索同步、原坐标验收及认证I/O限制利用率；先导求解成本已经较低，本轮不以增加模型/视图填满显卡。','',
        '### 完整轮预算需补齐的部分','',
        '旧先导摘要的执行外推保留：剩324个LR，拟合保守约418秒、剩余作用域准备保守约110秒。query/标签I/O、旧预测复用、推理、统计和收尾合计1740秒是明确的未实测预留，不是完整路径测量。','',
        '本补充再加入1200秒完整调度与评价实现/交接预留，并将本次复核、报告成本继续计入。不能把完整轮后续开发从预算中漏掉。','',
        table(['预算项目','秒','分钟'],[
            ['当前活动（本文生成前）',clock.activity(),clock.activity()/60],
            ['预计剩余（含开发预留）',revised['predicted_remaining_seconds'],revised['predicted_remaining_seconds']/60],
            ['保守剩余（含开发预留）',revised['conservative_remaining_seconds'],revised['conservative_remaining_seconds']/60],
            ['保守累计',revised['conservative_cumulative_seconds'],revised['conservative_cumulative_seconds']/60],
            ['建议累计硬上限',14400,240],['建议保守预计门',11520,192]]),'',
        '建议沿用方案的累计4小时硬上限、3.2小时保守预计门，包含已经发生的全部NLS1活动；实际预计不是要运行4小时。估计包含预留且不保证完成，完整轮仍需用户确认。等待确认期间不计活动；后续恢复时继承本次最新关闭累计，不从15:19连续计算用户等待时间。','',
        '## 6. 完整轮将回答什么','',
        '复用36个合格A1，补324个；认证复用480旧端点。全部模型封存后，才读source-query-post，并在新预测全封存后释放标签/解码旧评分参考。完整七管线、五项比较和共享内容簇bootstrap保持。','',
        '它将检验K11-A1能否超过旧L-P、自身A0、同温度K00/PERM，以及核×损失交互是否有支持。若只见通用低温主效应，不宣布特别利用配对条件；若无增量，关闭固定0.25候选，不自动搜索其它温度。','',
        '实际H、H-pre、query-pre与目标U训练数值继续禁止。即使完整源内轮正向，也需单独定义外层H合同；当前没有外层结论。','',
        '## 7. 报告和封存','',
        '- [36端点完整工程、数值、计时报告](F:/Program/VSCode/MyGit/ProxyAnalysis/docs/n-slot-loss-smoothing-nls1/pilot-report-20261104.md)。',
        '- `outputs/n-slot-loss-smoothing-nls1/run-01/pilot-complete.json`：原先导封存。',
        '- `full-budget-recommendation.json`：含后续开发预留的预算建议。',
        '- `postpilot-analysis.json`及`postpilot-review-complete.json`：只读复核及本文封存。',
        '- 独立核验未发现停止或收尾异常，旧KSI1和KTA1封存保持不变。']
    target=c.DOC/'pilot-results-and-full-budget-20261104.md';c.require(not c.fs(target).exists(),'new postpilot report')
    c.atomic(target,('\n'.join(lines)+'\n').encode('utf8'))
    c.seal(c.OUT/'postpilot-review-complete.json',[c.OUT/'postpilot-analysis.json',c.OUT/'full-budget-recommendation.json',
        target,c.OUT/'pilot-complete.json',c.CODE/'closeout_review.py'],metadata_only=True,pilot_passed=True,
        accepted_models=36,source_query_reads=0,full_round_started=False,activity_seconds=clock.activity())
    clock.checkpoint('awaiting-full-budget-reviewed',accepted_models=36,pilot_closed=True)
    print(c.data_bytes(dict(passed=True,report=c.descriptor(target),activity_seconds=clock.activity(),
        numerical=numerical,groups=groups,forecast=revised)).decode())

if __name__=='__main__':main()
