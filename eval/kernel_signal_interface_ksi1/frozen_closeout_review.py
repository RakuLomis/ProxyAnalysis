"""JSON/CSV-only final interpretation of the full frozen120 diagnostics."""
import csv,statistics
from io import StringIO
import common as c
import frozen_runtime as rt

LABELS=['Bing搜索','MDN文档','GitHub仓库','Wikipedia文章','YouTube搜索','YouTube播放']

def tab(headers,rows):
    def fmt(x):return f'{x:.6g}' if isinstance(x,float) else str(x)
    return '\n'.join(['|'+'|'.join(headers)+'|','|'+'|'.join(['---']*len(headers))+'|',
        *['|'+'|'.join(fmt(v).replace('|','\\|') for v in row)+'|' for row in rows]])

def mean(rows,key):return statistics.mean(r[key] for r in rows)

def main():
    rt.authorize();clock=rt.Clock();clock.closing=True;c.initialize(clock);clock.guard();directory=rt.DIR
    repaired=c.verify_receipt(directory/'report-repair-r1/complete.json')
    old=c.verify_receipt(directory/'stopped-complete.json');summary=c.read(directory/'summary.json')
    c.require(repaired['execution_passed'] and summary['passed'] and len(summary['roles'])==120,'complete frozen120 before interpretation')
    p1receipt=c.verify_receipt(c.ROOT/summary['P1']['complete']['path'])
    def csvdata(name):
        path=directory/'P1'/name;digest=p1receipt['files'][c.rel(path)]
        return list(csv.DictReader(StringIO(c.checked(path,digest,'sealed P1 full table').read_text(encoding='utf-8-sig'))))
    transitions=csvdata('CE-change-by-transition.csv');deployments=csvdata('by-query_deployment.csv');business=csvdata('by-true_class.csv')
    training=[];query=[];own=[];change=[]
    for item in summary['roles']:
        c.verify_receipt(c.ROOT/item['barrier']['path'])
        t=c.auth_json(c.ROOT/item['training']['path'],item['training']['sha256'],'sealed full frozen risk')
        q=c.auth_json(c.ROOT/item['query']['path'],item['query']['sha256'],'sealed full exact endpoints')
        training.extend(dict(role_id=item['role_id'],**r) for r in t['cross_losses'])
        own.extend(t['own_audits']);change.extend(dict(role_id=item['role_id'],**r) for r in t['material_gradient_changes'])
        for row in q['rows']:
            c.require(row['role_id']==item['role_id'],'query role identity unchanged');query.append(row)
    c.require(len(training)==1080 and len(query)==8640 and len(own)==360,'complete original models/risks/query rows')
    focal=[r for r in query if r['comparison']=='K11P-K00P' and r['is_U']]
    risk=[]
    for model in ('K00P','K11P','K11Pperm'):
        for material in ('K00P','K11P','K11Pperm'):
            rows=[r for r in training if r['model']==model and r['material']==material]
            risk.append(dict(model=model,material=material,n=len(rows),objective=mean(rows,'objective'),N_CE=mean(rows,'N_CE')))
    changes=[]
    for arm in ('K11P','K11Pperm'):
        rows=[r for r in change if r['arm']==arm]
        changes.append(dict(arm=arm,n=len(rows),delta_N_CE=mean(rows,'delta_N_CE'),
            N_CE_lower_roles=sum(r['delta_N_CE']<0 for r in rows),d_norm_median=statistics.median(r['d']['norm'] for r in rows),
            maximum_mass_equivalence_error=max(r['normalized_N_equivalence_error'] for r in rows)))
    block=[]
    for kind in ('both_correct','both_wrong','repair_error','new_error'):
        rows=[r for r in focal if r[kind]]
        block.append(dict(transition=kind,events=len(rows),distinct_visits=len({r['visit_id'] for r in rows}),
            CE_change=mean(rows,'CE_change'),actual_margin_change=mean(rows,'actual_margin_change'),
            fixed_margin_change=mean(rows,'fixed_margin_change'),competitor_changed=sum(r['competitor_changed'] for r in rows),
            **{k:mean(rows,'margin_'+k) for k in ('H96','T11','Q60','bias')}))
    t=[r for r in transitions if (r['candidate'],r['reference'],r['subset'])==('K11P','K00P','U')]
    wrong=next(r for r in t if r['transition']=='wrong_to_wrong')
    repair=next(r for r in t if r['transition']=='wrong_to_correct');harm=next(r for r in t if r['transition']=='correct_to_wrong')
    totals=summary['P1']['summary'];U=next(r for r in totals['comparisons'] if (r['candidate'],r['reference'],r['subset'])==('K11P','K00P','U'))
    result=dict(passed=True,metadata_only=True,repaired_seal=c.descriptor(directory/'report-repair-r1/complete.json'),
        original_stop_preserved=True,source_tasks=120,existing_models=360,risk_cells=1080,exact_comparison_rows=8640,
        distinct_query_visits=totals['distinct_visit_keys'],distinct_query_contents=totals['distinct_content_keys'],
        max_own_gradient=max(r['max_gradient'] for r in own),max_exact_block_sum_error=max(r['exact_sum_error'] for r in query),
        cross_risks=risk,N_changes=changes,U_transition_block_means=block,
        wrong_to_wrong_gross_improvement_share=float(wrong['share_of_subset_gross_improvement']),
        wrong_to_wrong_net_improvement_share=float(wrong['net_CE_improvement_sum'])/U['net_CE_improvement_sum'],
        repair_plus_new_error_net_CE_improvement=float(repair['net_CE_improvement_sum'])+float(harm['net_CE_improvement_sum']),
        new_fits=0,new_features_read=0,new_inference=0,new_bootstrap=0,actual_H_reads=0,
        no_automatic_A1=True,activity_seconds=clock.activity())
    c.immutable(directory/'closeout-analysis.json',result)
    def selected(rows):return [r for r in rows if r['candidate']=='K11P' and r['reference']=='K00P' and r['is_U']=='True']
    lines=['# KSI1完整120源内任务：冻结诊断结果解读', '',
        '**完整冻结诊断已完成。新核确实改变了实际M8的训练要求和真实post分数；当前差距集中在“概率改善没有产生足够修复，同时新增了边界错误”。本轮没有训练新方法，也没有新的H结果。**', '',
        '## 1. 范围与实施', '',
        '固定120个源内角色、K00P（旧L-P）、K11P（完整连接条件核）、K11Pperm（新增条件绑定置换控制），复用360个旧模型、原实际M8及原预测。167维、原1488行、原质量、t=4和W-L2=0.0025均保持。先封存全部训练侧诊断，再进行source-query-post精确端点重放。', '',
        f"共1080格模型×材料风险、8640条历史预测、8640条端点比较；每项比较2880个角色访问事件。统计支持仍是{totals['distinct_content_keys']}个不同内容、{totals['distinct_visit_keys']}次不同访问。三项比较、遮蔽组和重复角色不构成新增独立样本。", '',
        '## 2. 完整队列确认的概率—决策分离', '',
        tab(['比较','子集','事件','ΔCE','ΔBrier','Δmargin','修复','新增错误'],
            [[r['candidate']+'−'+r['reference'],r['subset'],r['events'],r['mean_delta_CE'],r['mean_delta_Brier'],
              r['mean_delta_margin'],r['repaired'],r['new_error']] for r in totals['comparisons']]), '',
        'K11−K00的U→C由232增至240，U内部互判仍为5；C修复12、新增12。上表的修复−新增是净正确事件数，不是F1。继承KTA1既有结果：K11相对旧L-P的F1_U差为−0.5651pp，99%区间[−1.3239,+0.2629]pp；本轮不重新估计该区间。', '',
        f"U上仍错→仍错贡献正向gross CE改善的{100*result['wrong_to_wrong_gross_improvement_share']:.2f}%，贡献净CE改善的{100*result['wrong_to_wrong_net_improvement_share']:.2f}%。二者分母不同。修复与新增错误两格合计的净CE改善为{result['repair_plus_new_error_net_CE_improvement']:.6f}，即这两格整体反而损害概率损失。", '',
        '118个U角色事件margin改善却仍判错。因此，不能把整体CE下降理解为同样多的访问已经接近或跨过正确分类边界。', '',
        '## 3. 真实query部署与业务的分歧', '',
        tab(['query部署','U事件','ΔCE','Δmargin','修复','新增'],
            [[r['query_deployment'],int(r['events']),float(r['mean_delta_CE']),float(r['mean_delta_margin']),
              int(r['repaired']),int(r['new_error'])] for r in selected(deployments)]), '',
        tab(['业务','U事件','ΔCE','Δmargin','修复','新增'],
            [[LABELS[int(r['true_class'])],int(r['events']),float(r['mean_delta_CE']),float(r['mean_delta_margin']),
              int(r['repaired']),int(r['new_error'])] for r in selected(business)]), '',
        '总体概率改善并非四个部署都一致：VMess、Trojan的CE改善抵消了SS、VLESS的损害；Wikipedia新增6次且无修复，MDN修复3次而新增6次。GitHub存在概率与分数改善，却没有类别修复或新增错误，是未跨边界的直接例子。完整内容分项保留在主报告附件，不能将某个内容的模式推广为协议规则。', '',
        '## 4. 新材料是否真正进入了训练', '',
        tab(['冻结模型','实际N材料','角色数','原总目标均值','原质量N-CE均值'],
            [[r['model'],r['material'],r['n'],r['objective'],r['N_CE']] for r in risk]), '',
        tab(['替换材料','在K00处ΔN-CE','N-CE降低角色','梯度差范数中位数','质量换算最大误差'],
            [[r['arm'],r['delta_N_CE'],str(r['N_CE_lower_roles'])+'/120',r['d_norm_median'],r['maximum_mass_equivalence_error']] for r in changes]), '',
        f"360个原模型的最大自身原坐标梯度为{result['max_own_gradient']:.6g}，保持原1e−5门；全部X/A/N/T与原L2均加和重放通过。N仍为1/30，未重复乘alpha或再次除以行数。", '',
        '新材料在K00下的风险升降，只描述旧接收器对替换材料的反应，不能直接比较真实目标U分布距离。非零梯度与不同最终分数表明，关联信息已进入学习流程；不能把当前结果简单归为“关联没有被分类器看到”。', '',
        '## 5. 精确端点分数如何改变边界', '',
        tab(['U状态','事件','不同访问','ΔCE','实际Δmargin','固定竞争Δmargin','H96','T11','Q60','bias','竞争类切换'],
            [[r['transition'],r['events'],r['distinct_visits'],r['CE_change'],r['actual_margin_change'],r['fixed_margin_change'],
              r['H96'],r['T11'],r['Q60'],r['bias'],r['competitor_changed']] for r in block]), '',
        f"全8640条分解的最大精确加和误差为{result['max_exact_block_sum_error']:.6g}。块贡献对应同一个冻结参照竞争类；竞争类切换后的实际margin另列。它们不是隐式导数，也不能据此认定删除某块或改其正则必然改善。", '',
        '新增错误跨多内容、访问和角色；旧结果中生成→真实的任务失配具有异质性，不能用一个全局均值或某一块的平均符号唯一解释。', '',
        '## 6. 这次可以得出的结论与下一步', '',
        '1. 上游变化已经进入实际训练材料和分类分数；“没有利用任何关联”不符合当前证据。',
        '2. 同一核带来的概率收益与边界代价同时存在；总体F1不足可以由未跨界改善和新增错误抵消直接描述。',
        '3. 现有观察仍没有唯一识别一个可通过改权重、删特征块或统一边界补偿解决的原因；不应仅凭本轮就选定这些做法。', '',
        '**建议将KSI1诊断在此结项，不再修导数或自动扩模型。**若继续，只单独登记一种针对生成材料与真实post决策边界失配的受控A1；其干预量必须由合法训练/内层反馈确定，不能把本轮query错误名单、块贡献或标签回写训练。应保留K00/K11×A0/A1、同机会PERM及强post参照，评价是否有交互增量；当前报告不授权或启动A1，也不预设某一损失/权重就是答案。', '',
        '## 7. 封存、修复及成本', '',
        '120任务数值诊断和独立核验一次完成。首次报告拼接因行已含role_id而停止；只修复报告字段合并、增加相同/缺失/冲突身份合成验收，在report-repair-r1重放报告与收尾。原stopped-complete、report-error、源码快照和全部旧结果保留。未重算数值诊断、重新推理或训练。', '',
        f"原诊断进程主体约{summary['session_seconds']:.2f}秒；本补充报告生成前继承累计活动约{clock.activity()/60:.2f}分钟，仍在原1小时上限内。数值窗口设备GPU平均{summary['gpu']['fit']['utilization_mean']:.2f}%、峰值{summary['gpu']['fit']['utilization_max']:.0f}%，显存峰值{summary['gpu']['fit']['memory_peak_MiB']:.0f}MiB。", '',
        '实际H/H-pre、query-pre和目标U训练数值读取均为0。没有新模型、新核、Hessian、隐式导数或bootstrap。', '',
        '- [包含配置、步骤、全部角色与CSV附件的完整报告](F:/Program/VSCode/MyGit/ProxyAnalysis/docs/kernel-signal-interface-ksi1/frozen-full-report-20261104.md)。',
        '- 汇总数值：`outputs/kernel-signal-interface-ksi1/run-01/frozen-full/closeout-analysis.json`。',
        '- 报告恢复封存：`outputs/kernel-signal-interface-ksi1/run-01/frozen-full/report-repair-r1/complete.json`。']
    path=c.DOC/'frozen-full-results-interpretation-20261104.md'
    c.require(not c.fs(path).exists(),'new supplementary frozen120 report')
    c.atomic(path,('\n'.join(lines)+'\n').encode('utf8'))
    c.seal(directory/'final-review-complete.json',[directory/'closeout-analysis.json',path,
        directory/'report-repair-r1/complete.json',c.CODE/'frozen_closeout_review.py'],
        source_frozen_diagnostics_completed=True,roles=120,new_training=0,new_inference=0,original_stop_preserved=True,
        A1_started=False,activity_seconds=clock.activity())
    clock.checkpoint('frozen120-fully-reviewed-closed')
    print(c.data_bytes(dict(passed=True,result=result,report=c.descriptor(path),activity_seconds=clock.activity())).decode())

if __name__=='__main__':main()
