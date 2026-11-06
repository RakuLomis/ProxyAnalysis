"""Read-only MUR1 interpretation and display copy; no fitting or resampling."""
from __future__ import annotations
import csv
import json
from pathlib import Path
import common as c

FULL=c.OUT/'full'

def csv_rows(name):
    p=FULL/'statistics'/name
    receipt=c.read(FULL/'statistics/complete.json')
    c.checked(p,receipt['files'][c.rel(p)],'sealed result table for interpretation')
    with c.fs(p).open(encoding='utf-8-sig',newline='') as h:return list(csv.DictReader(h))

def main():
    complete=c.read(FULL/'complete.json');c.require(complete['passed'] and complete['status']=='complete','completed experiment')
    summary=c.read(FULL/'statistics/summary.json');status=c.read(FULL/'final-status.json')
    integrity=c.read(FULL/'postrun-analysis/integrity-audit-20261031.json')
    policy=c.read(FULL/'postrun-analysis/policy-and-risk-audit-20261031.json')
    zero=c.read(FULL/'postrun-analysis/bootstrap-zero-support-diagnostic.json')
    allrows={r['arm']:r for r in summary['overall']};main=allrows['P11'];old=allrows['P00']
    comparisons=summary['primary_comparisons'];pweights=policy['outer_weights']['P10'];loss=policy['outer_training_risk']['P11']
    dep=csv_rows('deployment-metrics.csv');business=csv_rows('business-metrics.csv');flips=csv_rows('error-flip-summary.csv');events=csv_rows('global-event-counts.csv')
    ordered=['S4','P00','P10','P01','P11','G00','G11','PD11','PS11']
    label={'P00':'旧L-P-4','P10':'效用重加权','P01':'仅参考KL','P11':'重加权＋KL','G00':'均匀Group','G11':'Group＋政策/KL','PD11':'普通post难度＋KL','PS11':'父权重置换＋KL','S4':'纯post强参照'}
    names={'H1':'P10−P00','H2':'P01−P00','H3':'权重×KL差中差','H4':'P11−P00','H5':'P11−S4','H6':'P11−G11','H7':'P11−PD11','H8':'P11−PS11'}
    lines=['# MUR1完整实验结果解读','',
      '日期：2026-10-31。状态：完整实验及报告均已完成，监督进程正常退出，exit code=0。','',
      '## 1. 核心判断','',
      f"**固定L-P平台上的父效用重加权出现小幅正向信号，联合候选P11的U-F1为{main['F1_U']*100:.5f}%，比旧L-P高{(main['F1_U']-old['F1_U'])*100:.5f}个百分点；但99.375%家族区间为[0,1.10063]个百分点，没有满足预登记的严格正下界要求。**",
      'P11相对S4的优势为+2.21985个百分点，区间[+0.32617,+4.23181]，是八项比较中唯一严格为正者。这属于整条配对增强管线相对纯post的效力；其中已有L-P的贡献不能全部归给本轮重加权和KL。',
      '相对Group、普通post难度和父权重置换控制的额外收益均未建立。KL单独没有显示业务或概率质量优势；在加权背景中的细小F1变化，来自C误报结构改变。','',
      '## 2. 完成情况、数据与计数','',
      '- 120个META开发任务、60个正式outer角色全部完成；1620个逻辑模型端点和38880条逻辑预测完整。',
      '- 完整H为30个全局内容、480次不同访问；每臂1440条角色事件包含U480/C960。META使用18内容、288次不同访问作政策开发，不算独立验证。',
      '- 原CC1、native M8、Z167-POS、L-P风险配方、原W L2=.0025和数值门保持。分类单位是父访问，最终推理只读post。',
      '- 本次正式新fit972：META648、outer324；真正复用先导102个参数（META72、outer30），另6个是同风险精确别名。',
      '- 先导132个新fit中30个仅作为工程证据。因此连同先导，共1104个物理新fit；1620不是新训练模型数。人工合成拟合另计。',
      '- 累计活动52分52秒，包含先导23分48秒；完整新会话29分4秒，其中持久worker约18分20秒，其余包含调度代码整合及核验。','',
      '只读独立核验了1942份receipt、7012个不同成员SHA，全部一致；16040条运行事件序号连续。META和H各自模型→预测→标签顺序正确。H-pre、query-pre、目标U训练数值读取为0。',
      '10000次既有bootstrap的NumPy/CUDA独立重放通过，最大差1.11e−16；原坐标梯度与目标重放门全部通过。本次解释没有重训、重新推理或重抽bootstrap。','',
      '## 3. 本轮实际改变了什么','',
      '原风险固定C类内部生成2.5%、U类生成5%，全局生成质量1/30；X真实源post、A CORAL、T真实目标C各行质量不动。',
      'P/G的候选分数为同父M8在冻结S4上的平均CE减真实source-post CE；D控制只有真实source-post难度。按业务×源部署标准化，ψ∈{−1,0,+1}；父权重有界，单元内质量守恒，同父M8共同移动。',
      '政策分别在20组(外折,实际目标部署)的合法六个META任务上选择；选择标准为完整六类等权CE。P10/P11权重完全相同。',
      'KL固定τ=.05，仅在真实source-post与target-C-post保护S4概率，方向KL(pS||pθ)。它不增加新测试观测，也不改变生成材料本身。','',
      '## 4. 九臂结果','', '| 方法 | 含义 | U-F1% | C-F1% | 六类F1% | U-CE | U-Brier |','|---|---|---:|---:|---:|---:|---:|']
    for arm in ordered:
        r=allrows[arm];lines.append(f"| {arm} | {label[arm]} | {100*r['F1_U']:.5f} | {100*r['F1_C']:.5f} | {100*r['F1_all']:.5f} | {r['CE_U']:.6f} | {r['Brier_U']:.6f} |")
    lines += ['', 'F1_U从完整六类混淆矩阵计算，C→U假阳性保留在precision分母中。先在每部署×遮蔽组内汇总五折，再等权平均十二单元；不是只在U行上做二分类。','',
      '## 5. 八项正式比较','', '| 比较 | 点差pp | 99.375%区间pp | 判断 |','|---|---:|---|---|']
    for r in comparisons:
        lo,hi=r['lower'],r['upper']
        decision='严格正向' if lo>0 else '严格负向' if hi<0 else '端点触零，未达严格方向门' if lo==0 or hi==0 else '跨零，增量不确定'
        lines.append(f"| {names[r['name']]} | {100*r['estimate']:+.6f} | [{100*lo:+.6f}, {100*hi:+.6f}] | {decision} |")
    lines += ['', 'H1/H2/H3/H4/H8的端点是**精确等于0**，不是显示精度将一个小正数舍入为0。原自动报告统称“跨零”不够精确；这里据已封存数值区分“触零”和真正跨过正负两侧，正式通过标志完全不变。','',
      '## 6. 为什么主比较的下界正好是零','',
      f"读取原封存10000次bootstrap结果，P11−P00有{zero['H4_positive_draws']}次为正、{zero['H4_zero_draws']}次精确为零、{zero['H4_negative_draws']}次为负。没有重新抽样或修改区间。",
      '使U-F1改善的变化集中在四个内容：MDN HTTP首页、MDN Cookies、Wikipedia DNS、YouTube bicycle maintenance搜索。两者为真实U修复，另外两者是C样本不再误报为U，改善U precision。',
      f"原重采样中有{zero['all_support_absent_draws']}次同时没有抽到这四个内容，这些抽样差值全部精确为零。零质量{zero['H4_zero_fraction']*100:.2f}%超过登记的单侧尾概率0.3125%，因此校正区间下界落在零点。",
      '这解释了本轮信号的稀疏性：增量集中在少量内容，没有形成覆盖更多独立内容的证据。9928/10000不是成功概率或p值，不能据此改门宣称已通过。零下界也不是对总体无损害的证明。','',
      '## 7. 重加权确实进入了模型，但干预规模受原small风险限制','',
      '| 家族 | ψ=−1 | ψ=0 | ψ=+1 |','|---|---:|---:|---:|',
      '| P效用 | 7 | 0 | 13 |','| G效用 | 7 | 3 | 10 |','| 普通post难度 | 8 | 2 | 10 |','',
      f"P的20组全部选择非零方向，60角色P10/P11完整权重detail相同。P乘子实际范围{pweights['multiplier_summary']['min']:.6f}—{pweights['multiplier_summary']['max']:.6f}；ESS保留率中位{pweights['ESS_after_over_before']['median']*100:.2f}%。",
      '13组选择增权相对更困难的生成父，7组反向，因此结果不支持把政策概括为“只留下S最喜欢的简单生成物”。',
      f"但生成槽只有总风险的1/30。完整hard-risk质量L1变化均值为{pweights['hard_risk_generated_mass_L1_change']['mean']:.9f}，半L1重分配质量约{pweights['hard_risk_mass_redistributed_TV']['mean']*100:.4f}%。这是一项实际生效、规模有限的干预。",
      '从[0.5,1.5]倍数和总生成质量1/30可知，理论L1变化上限1/60，半L1上限1/120。这个尺度边界不推出F1必须小，也不证明放大权重就能改善。',
      'META选择包含uniform候选，选后开发CE降低是有限库最小化的结果，不能当独立泛化成功；P/G/D的合法开发反馈与完整H效力必须分开。','',
      '## 8. KL的实际作用','',
      f"P11训练侧60角色均值：hard CE={loss['hard_CE']['mean']:.9f}，raw protect KL={loss['protect_KL']['mean']:.9f}，τKL={loss['weighted_protect_KL']['mean']:.9f}，W L2={loss['regularization']['mean']:.9f}，总J={loss['objective']['mean']:.9f}。",
      f"逐角色τKL/J再平均为{loss['weighted_KL_over_total_objective_mean_of_role_ratios']*100:.5f}%；均值相除为{loss['weighted_KL_over_total_objective_ratio_of_role_means']*100:.5f}%，两种口径不混用。小目标占比不等于零梯度或无作用，也不构成应增大τ的依据。",
      '实际决策中，P11与P10的480条U事件类别预测完全相同；960条C事件只有3次类别变化，修复2、新增1。C→U误报34→33，故U-F1还能增加0.10150个百分点。',
      '在均匀背景，P01相对P00反而减少1条U正确，U-F1下降0.17361个百分点；在加权背景KL有小幅正F1点差。差中差+0.27511pp触零，尚不能称已建立协同机制。',
      'KL在均匀、加权两种背景都略抬高U-CE和U-Brier；概率质量保护未获得支持。P11的U-CE相对P00也微升，而U-Brier微降，不能称所有概率指标一致改善。','',
      '## 9. 错误翻转与分项来源','', '| 参照 | U修复 | U新增错 | C修复 | C新增错 |','|---|---:|---:|---:|---:|']
    for ref in ['P00','P10','S4','PS11']:
        u=next(r for r in flips if r['reference']==ref and r['is_U']=='True');covered=next(r for r in flips if r['reference']==ref and r['is_U']=='False')
        lines.append(f"| P11 vs {ref} | {u['repaired']} | {u['new_error']} | {covered['repaired']} | {covered['new_error']} |")
    lines += ['', '相对P00：U正确393→395，C正确872→872；C→U 35→33，U→C 84→82，C内部错误53→55。C准确率相同不意味着对U precision的影响相同。',
      '两条U修复分别为SS的Wikipedia DNS、VLESS的MDN Cookies。不是大量U访问获得恢复。整体相对P00共12条角色预测变化，对应11次不同访问、10个内容；其中真正改善U-F1的内容支持是上一节的四个。','',
      '| 实际H部署 | P00 U-F1% | P11 U-F1% | 差pp | 相对S4差pp |','|---|---:|---:|---:|---:|']
    for protocol in ['shadowsocks','vless','trojan','vmess']:
        lookup={r['arm']:r for r in dep if r['query_deployment']==protocol}
        oldf=float(lookup['P00']['F1_U']);newf=float(lookup['P11']['F1_U']);strong=float(lookup['S4']['F1_U'])
        lines.append(f"| {protocol} | {oldf*100:.5f} | {newf*100:.5f} | {(newf-oldf)*100:+.5f} | {(newf-strong)*100:+.5f} |")
    lines += ['', '分部署比较为描述性结果，没有另行追加确认性家族。Trojan的增量主要是C侧误报减少；VMess的U-F1没有变化。相对S4的整体优势很大一部分来自SS，不宜概括成各部署等幅提高。','',
      '| U业务 | P00 F1% | P11 F1% | 差pp |','|---|---:|---:|---:|']
    for label_id in sorted({r['label_id'] for r in business}):
        lookup={r['arm']:r for r in business if r['label_id']==label_id and r['scope']=='U'}
        av=float(lookup['P00']['F1']);bv=float(lookup['P11']['F1']);lines.append(f'| {label_id} | {av*100:.5f} | {bv*100:.5f} | {(bv-av)*100:+.5f} |')
    lines += ['', '只有MDN与Wikipedia的U-F1发生正变化，其余四业务不变。相对S4也不是所有业务都改善。','',
      '## 10. C代价与概率质量','',
      'P11相对P00总体C-F1下降0.01659pp；部署差为SS+0.14493、VLESS−0.23721、Trojan+0.42946、VMess−0.40354pp。全部满足总体不超过1pp、各部署不超过2pp的实践代价范围。',
      '该筛查是实践尺度判断，不是统计等效或无害性证明。相对S4的总体C-F1提高1.16369pp。',
      'P11相对P00的U-CE变化约+0.000152、U-Brier约−0.000843；相对P10则分别约+0.001210、+0.000488。业务F1的小幅提高与概率质量不会自动同步。','',
      '## 11. 本轮应如何结项','',
      '1. **保留正式正结果**：完整P11管线相对同资源纯post S4具有业务用途，C代价可接受。',
      '2. **保留小幅正向候选**：父效用重加权在当前H上修复了少量访问，P11点值高于旧L-P；新增收益的严格家族支持尚未形成。',
      '3. **限制机制主张**：材料使用、KL协同、精确对应和新增父条件分配的独立增量都没有通过各自比较；不能将H5全部归功于新模块。',
      '4. **不再以数值未完成解释结果**：所有模型原数值资格通过，P政策全部非零；当前属于有效完成的科学检验。',
      '5. 原L-P继续作为既有基线；P11可作为冻结的轻量候选保留。本轮不据H改ψ、τ、统计门或选择最有利部署，也不自动扩大同类搜索。','',
      '若继续，重点应是既有小幅收益能否在未反复分析的内容或批次上重复，保持同资源Group/普通难度/置换控制；无需把本轮触零区间改造成成功后才推进。当前H属于历史数据完整内部评价，不能据此声称外部盲测或跨新配置泛化。','',
      '## 12. 文档与证据','',
      '- 完整设计/配置/步骤/全部结果：`full-experiment-report-final.md`；原自动封存报告`full-experiment-report.md`保持不动。',
      '- 本分析依据：`outputs/material-utility-reference-mur1/run-01/full/postrun-analysis/`内完整性、政策风险和零点支持诊断JSON。',
      '- 原完成凭据：`full/complete.json`；正式统计：`full/statistics/complete.json`。所有正式区间和通过标志未改。',
      '- 原自动报告阶段表中的`science_complete_report_pending`是生成报告时的快照；实际最终状态为`complete`，监督退出0。最终展示副本仅修正文档状态和触零措辞。','']
    analysis=c.DOC/'results-analysis-20261031.md';c.atomic(analysis,'\n'.join(lines).encode('utf-8'))
    original=c.DOC/'full-experiment-report.md';expected=complete['files'][c.rel(original)];c.checked(original,expected,'original immutable automatic report')
    display=original.read_text(encoding='utf-8').replace('| status | science_complete_report_pending |','| status | complete |')
    parts=display.splitlines();inside=False;index=0
    for i,line in enumerate(parts):
        if line.startswith('## 7.'):inside=True
        elif inside and line.startswith('## 8.'):inside=False
        if inside and line.startswith('| ') and line.endswith('|') and len(line.split('|'))==7:
            try:float(line.split('|')[2].strip())
            except ValueError:continue
            r=comparisons[index];index+=1
            if r['lower']==0 or r['upper']==0:
                cells=line.split('|');cells[-2]=' 区间端点触零，未形成严格方向证据 ';parts[i]='|'.join(cells)
    c.require(index==8,'exactly8 existing comparison display rows')
    parts += ['', '## 展示副本说明', '', '本文件由完整封存报告生成；只将阶段状态更新为最终complete，并明确区分区间“触零”与真正“跨零”。未改变模型、点值、区间、统计规则或原封存报告。进一步解释见同目录results-analysis-20261031.md。','']
    final=c.DOC/'full-experiment-report-final.md';c.atomic(final,'\n'.join(parts).encode('utf-8'))
    evidence=dict(passed=True,analysis=c.rel(analysis),display_report=c.rel(final),original_report_sha256=expected,science_changed=False,new_training=False,new_inference=False,bootstrap_regenerated=False,formal_intervals_changed=False,integrity_audit_sha256=c.sha(FULL/'postrun-analysis/integrity-audit-20261031.json'),policy_audit_sha256=c.sha(FULL/'postrun-analysis/policy-and-risk-audit-20261031.json'),zero_diagnostic_sha256=c.sha(FULL/'postrun-analysis/bootstrap-zero-support-diagnostic.json'),final_status= status,primary_comparisons=comparisons)
    p=FULL/'postrun-analysis/analysis-evidence.json';c.immutable(p,evidence)
    c.seal(FULL/'postrun-analysis/complete.json',[analysis,final,p,FULL/'postrun-analysis/integrity-audit-20261031.json',FULL/'postrun-analysis/policy-and-risk-audit-20261031.json',FULL/'postrun-analysis/bootstrap-zero-support-diagnostic.json',Path(__file__)],new_training=False,new_inference=False,formal_results_unchanged=True)
    print(json.dumps(dict(passed=True,analysis=c.rel(analysis),display_report=c.rel(final),old_report_unchanged=c.sha(original)==expected),ensure_ascii=False))

if __name__=='__main__':main()
