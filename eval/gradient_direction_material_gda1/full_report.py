"""GDA1 full source-development report from supplied sealed results only."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
import common as c

PERCENT={'F1_U','F1_C','F1_all','accuracy','worst_query_deployment_F1_U','delta_F1_U','delta_F1_C','delta_F1_all','delta_accuracy','pooled_role_event_class_F1','recall','lower_allowed'}

def _format(value,field):
    if value is None or (isinstance(value,(float,np.floating)) and not np.isfinite(value)):return 'NA'
    if isinstance(value,(bool,np.bool_)):return '是' if value else '否'
    if isinstance(value,(int,np.integer)):return str(value)
    if isinstance(value,(float,np.floating)):
        v=float(value)*(100 if field in PERCENT else 1)
        return f'{v:.6f}'
    return str(value).replace('|','\\|').replace('\n',' ')

def _table(frame,fields,labels=None):
    rows=frame.to_dict('records') if isinstance(frame,pd.DataFrame) else list(frame)
    labels=labels or fields
    if not rows:return '无对应行。\n'
    lines=['| '+' | '.join(labels)+' |','| '+' | '.join('---' for _ in fields)+' |']
    lines+=['| '+' | '.join(_format(row.get(k),k) for k in fields)+' |' for row in rows]
    return '\n'.join(lines)+'\n'

def _block(value):return '```json\n'+json.dumps(c.clean(value),ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n```\n'

def build(cfg,result,timing,qualification,gpu,artifacts=None):
    """Write only the new GDA1 report; no historical report/data reads."""
    summary=result['summary'];tables=result['tables'];selection=result['selection']
    c.require(summary['passed'] and summary['source_development_only'] and summary['H_reads']==0,'completed source-only analysis')
    metrics=tables['selected_summary'];comparisons=tables['primary_comparisons'];fixed=tables['fixed_candidate_summary'];cost=tables['C_practical_cost']
    lookup={r['comparison']:r for r in comparisons.to_dict('records')}
    gp=metrics[metrics.method.eq('GP')].iloc[0]
    uniform=metrics[metrics.method.eq('uniform')].iloc[0]
    ce=lookup['GP-CE'];base=lookup['GP-uniform'];xi=lookup['GP-XI'];gg=lookup['GP-GG'];gs=lookup['GP-GS']
    qualitative=[]
    if base['delta_F1_U']>1e-12 and ce['delta_F1_U']>1e-12:
        qualitative.append('同父梯度评分在本轮开发选择后，U-F1点估计同时高于均匀与旧CE差评分。它可保留为后续独立合同候选；本轮没有确认性区间，不能据点估计称为正式增益。')
    elif base['delta_F1_U']<=1e-12:
        qualitative.append('同父梯度评分的选后U-F1点估计未超过均匀材料。本轮没有建立这一评分替换的分类改善，应保留完整控制结果，不自动扩大权重范围或生成剂量。')
    else:
        qualitative.append('同父梯度评分相对均匀材料的开发U-F1点估计为正，但相对原CE差评分并未形成同向优势；单纯改变评分含义的增量仍有限。')
    if xi['delta_F1_U']<=1e-12:qualitative.append('GP未在开发U-F1上超过输入余弦控制，现有结果不足以将作用归因于梯度方向超出普通输入几何的价值。')
    if gg['delta_F1_U']<=1e-12 or gs['delta_F1_U']<=1e-12:qualitative.append('组级或评分归属置换控制至少有一项未被GP点估计超过，因此精确评分身份的独立增量尚不能据此成立。')
    qualitative.append('GP的C实践范围'+('全部通过' if summary['GP_all_C_practical_cost_passed'] else '未全部通过')+'；该筛查分别相对uniform和S4、按真实query部署进行，只描述本轮开发结果。')
    s=['# GDA1：判别梯度方向材料评分——完整源内实验报告',
       '日期：2026-10-31。本文报告120个源内任务的固定对照、开发选择和真实source-query评价；不包含实际H结果。',
       '## 1. 核心结果',
       '本轮只改变父访问评分及其固定三方向权重政策，全部使用同一份P生成材料。下表F1、准确率为百分数；相应差为百分点；CE为自然对数损失，Brier为六类平方误差之和。所有主指标先合并两inner的完整六类混淆矩阵，再三mask及20政策组等权。',
       _table(metrics,['method','CE','Brier','F1_U','F1_C','F1_all','accuracy','worst_query_deployment_F1_U'],['方法','CE','Brier','U-F1 %','C-F1 %','六类F1 %','正确率 %','最差query部署U-F1 %']),
       '\n'.join(qualitative),
       '## 2. 研究问题与既有结果的关系',
       'MUD1发现旧P权重政策的gross CE改善主要发生在错误→错误状态，实际类别改变很少。GDA1据此检验：在冻结S-4参照下，用生成M8与同父真实源post的数据梯度方向一致性替代CE大小差，是否更能产生真实post业务分类用途。',
       '本轮的判别梯度分数是训练内、参考相关的局部一致性，不是某个训练父访问的因果效用，不是验证集影响函数，也不是充分重训后的精确收益导数。没有新增双层优化、Hessian求导、生成器训练或神经网络容量。',
       '## 3. 数据、任务和独立单位',
       '| 项目 | 固定配置 |\n| --- | --- |\n| 部署 | SS、VLESS、Trojan、VMess四个TCP部署 |\n| 原队列 | 30内容×4部署×4重复=480次不同访问 |\n| 业务 | Bing搜索、MDN文档、GitHub仓库、Wikipedia文章、YouTube搜索、YouTube播放 |\n| 划分 | 五折全局内容；同内容的部署、重复、两侧及flow整体划分 |\n| source任务 | 120=5折×4实际排除部署×3mask×2inner |\n| 每任务训练资源 | 两源144访问＋伪目标C48访问 |\n| 每任务查询 | 六内容24访问，每类4，U8/C16 |\n| 所有source-query不同内容/访问 | 18内容、288次访问 |\n| 原表示 | Z167-POS=H96+T11+Q60-POS |',
       '46080条逻辑评分行、角色复用、M8和候选方向均不是新增独立样本；它们不能用作独立重复来缩小区间。source-query同时承担有限政策选择，因此选后结果属于开发证据。',
       '## 4. 角色目标与实际query部署',
    ]
    mapping=[]
    for excluded in sorted({x['excluded_deployment'] for x in cfg['source_tasks']}):
        rows=[x for x in cfg['source_tasks'] if x['excluded_deployment']==excluded]
        mapping.append(dict(role_target=excluded,query_deployment=','.join(sorted({x['query_deployment'] for x in rows})),tasks=len(rows)))
    s.append(_table(mapping,['role_target','query_deployment','tasks'],['实际排除目标／角色组织','query真实伪目标部署','任务数']))
    s+=['role_target／excluded_deployment用于合法政策隔离，不是该组query真正来自的部署。报告中的部署分项使用query_deployment。不能把source中的outer字段当作实际H评价。',
       '## 5. 原风险与模型配置',
       '分类器保持六类LR，167输入，6×167权重和6偏置。t=4，lambda_x=0.0025，bias不惩罚，tau=0。生成器、尺度、P native M8、X/A/N/T行序和原质量均固定。',
       '| 每类内部质量（再乘1/6） | X真实源post | A原CORAL源post | T真实伪目标C-post | N原P生成M8 |\n| --- | ---: | ---: | ---: | ---: |\n| C四类 | 1/4 | 9/40 | 1/2 | 1/40 |\n| U两类 | 1/2 | 9/20 | 0 | 1/20 |',
       '总生成质量恒为1/30，source原风险1488行。损失是sum(mass_i×CE_i)+0.0025||W||²，不再除以行数、父数、M8或类别数。所有臂共用P材料；GG不是旧G生成器，GS不是完全无配对的整条管线。',
       '## 6. 梯度评分和数值约定',
       r'令a(x)=[x;1]，H(x,y)=(softmax(S4(x))−onehot_y)a(x)^T，保留6×168原坐标数据梯度。它包括bias列，不包含L2梯度或训练质量，不在Cholesky预条件坐标计算。',
       'GP先对同父八视图的H取等权平均，再与同父X行H取Frobenius余弦。GG将同内容×源部署四个真实X梯度先按原父质量平均，得到匿名组中心；组中心包含当前重复。XI比较平均生成augmented输入与同父真实augmented输入的余弦。CE沿原生成平均CE减同父真实X CE。',
       '教师S-4及全部参数固定，评分不是OOF。对所需范数≤1e−12的未定义方向，该家族业务×源部署cell整体回到乘子1；不加分母epsilon、不删除父访问。NaN/Inf及超出登记舍入范围的余弦为工程错误。',
       '每业务×源部署内，按原生成父质量标准化，u=tanh(psi×z)，w=1+0.5(u−weighted_mean(u))/(1+abs(weighted_mean(u)))。psi仅−1、0、+1；最终乘子[0.5,1.5]，cell总质量和父内M8共同乘子保持。',
       'GS对每个GP方向的最终乘子按既有种子2026103102跨内容循环置换，保持业务、源部署、重复位置、乘子集合及质量。它先拟合两个非零候选，最后继承GP方向，不单独用query选择更有利的置换。',
       '## 7. 对照矩阵、预算和实际执行',
       '| 方法 | 评分／分配 | 与GP的比较目的 |\n| --- | --- | --- |\n| uniform | 原L-P-4均匀父乘子 | 是否改善有效旧方案 |\n| CE | 原CE差 | 是否改善评分定义 |\n| GP | 同父数据梯度方向 | 主候选 |\n| GG | 同内容同部署梯度中心 | 精确实例目标是否必要 |\n| XI | 同父输入余弦 | 是否超出普通输入几何 |\n| GS | GP最终乘子归属置换 | 条件分配是否有作用 |\n| S4 | 冻结纯post参照 | 单侧监督参照 |',
       '候选有1800个家族×方向逻辑端点，但零方向共享uniform；去重后1320个候选风险，含360个可兼容旧CE及uniform。新拟合上限960，其中先导192、剩余最多768。另120个S4为冻结参照，不新增教师训练。逻辑候选43200行，加S4为46080；非重复候选31680行，加S4为34560。实际新拟合、别名及重推理数量见工程/完整验收，不能把逻辑端点称作新训练次数。',
       '执行顺序为：恢复合同与源码认证→先导端点核验复用→剩余96任务充分拟合→全部模型和逻辑别名封存→META-post推理及兼容旧预测复用→全部预测封存→META标签评分→固定政策选择→完整诊断及独立封存。实际H没有进入任何阶段。',
       '## 8. 固定选择规则及全部方向',
       '20个(outer,excluded_deployment)政策组各包含三mask×两inner六任务。CE、GP、GG、XI分别最小化完整六类CE，共80次有限选择；GS继承20次GP选择。并列容差1e−12，优先0、−1、+1。不同外层折、实际排除目标及遮蔽角色的目标C不得越权池化。',
       '候选包含uniform，因此同一开发集上的选后CE不升是选择规则的直接结果；它不是评分有效性的独立证据。不把两个inner互换包装成新的独立验证。',
       _table(fixed,['family','psi','CE','Brier','F1_U','F1_C','F1_all'],['家族','固定方向','CE','Brier','U-F1 %','C-F1 %','六类F1 %']),
       _table(summary['selection_frequencies'],['family','psi','groups'],['家族','选中方向','20组数量']),
    ]
    direction_rows=[]
    for key,choices in selection['choices'].items():
        sid=cfg['policy_groups'][key][0];query=next(x['query_deployment'] for x in cfg['source_tasks'] if x['id']==sid)
        direction_rows.append(dict(policy_group=key,query_deployment=query,**choices))
    s.append(_table(direction_rows,['policy_group','query_deployment','CE','GP','GG','XI','GS'],['政策组','query部署','CE ψ','GP ψ','GG ψ','XI ψ','GS跟随ψ']))
    s+=['## 9. 主要开发比较',
       _table(comparisons,['comparison','delta_F1_U','delta_F1_C','delta_F1_all','delta_CE','delta_Brier','repair_count','new_error_count','WW_changed','prediction_changed','F1_U_positive_groups','F1_U_equal_groups','F1_U_negative_groups'],['比较','ΔU-F1 pp','ΔC-F1 pp','Δ六类F1 pp','ΔCE','ΔBrier','修复','新增错误','WW换类','预测换类','U-F1正组','零组','负组']),
       '差值始终为GP减参照；F1正值改善，CE/Brier负值改善。没有新bootstrap、确认性区间、p值或等效性判断。所有比较共用有限内容，不能把组数或预测行数当作独立重复。',
       '## 10. 真实query部署分项及C实践范围',
       _table(tables['selected_query_deployment_metrics'],['method','query_deployment','F1_U','F1_C','F1_all','CE','Brier'],['方法','真实query部署','U-F1 %','C-F1 %','六类F1 %','CE','Brier']),
       _table(cost,['method','reference','aggregation','query_deployment','delta_F1_C','lower_allowed','passed'],['方法','参照','范围','query部署','ΔC-F1 pp','允许下限pp','通过']),
       '实践范围分别相对uniform和S4：总体C-F1代价不超过1pp，各真实query部署不超过2pp。两套参照单独列出；只描述开发结果，不能替代未来实际H上的实践筛查，也不用于删除本轮不利角色。',
       '## 11. 业务分项和完整混淆矩阵',
       _table(tables['selected_business_metrics'],['method','label','role_query_events','correct','recall','pooled_role_event_class_F1'],['方法','真实业务','角色事件','正确','召回 %','汇总角色事件类别F1 %']),
       '上表将同业务角色事件汇总，用于定位类别错误；它与主指标按mask、政策组等权的F1口径不同。完整6×6计数保存在selected_confusion，全部候选mask混淆矩阵保存在candidate_mask_confusion，不做只保留U真类行的简化二分类。',
       '## 12. 错误修复、概率变化和C/U竞争',
       'RC为错误→正确，NE为正确→错误，CC为正确→正确，WW为错误→错误。准确率净变化满足修复减新增；F1不可按四格相加。下表为CE对完整六类原质量的加权贡献，空状态贡献0、状态内均值NA。gross比例以所有改善／损害的绝对量为分母，不除以净ΔCE。',
    ]
    loss=tables['state_loss_contributions'];s.append(_table(loss[loss.loss.eq('CE')&loss.subset.eq('all')],['comparison','decision_state','count','conditional_loss_change','weighted_contribution','gross_gain','gross_harm','gross_gain_share'],['比较','状态','角色事件','状态内ΔCE','加权ΔCE贡献','gross改善','gross损害','gross改善份额']))
    cu=[];pairs=tables['paired_visit_changes']
    for comparison,p in pairs.groupby('comparison',sort=False):
        u=p.is_U.to_numpy(bool);a=p.predicted_U_before.to_numpy(bool);b=p.predicted_U_after.to_numpy(bool)
        cu.append(dict(comparison=comparison,C_to_U_before=int((~u&a).sum()),C_to_U_after=int((~u&b).sum()),U_to_C_before=int((u&~a).sum()),U_to_C_after=int((u&~b).sum())))
    s.append(_table(cu,['comparison','C_to_U_before','C_to_U_after','U_to_C_before','U_to_C_after'],['比较','原C→U','新C→U','原U→C','新U→C']))
    s+=['C→U误报减少可改善U precision，即使新的C预测仍然错误；WW跨集合也可改变F1而不改变正确数。完整三维真类×原预测×新预测和truth_U×predU_before×predU_after×状态保存在对应派生表。',
       '## 13. 工程与独立数值验收',_block(qualification),_block(result['audit']),
       '沿用原NR2政策：max_iter=4000、max_eval=20000、1024次LBFGS阶段、最多32次Newton收尾。原坐标最大梯度≤1e−5，原目标与梯度重放误差<1e−10；未更换L2坐标、bias政策或业务风险。',
       '## 14. CUDA利用率、实际计时与预算',_block(gpu),_block(timing),
       '拟合、评分梯度与模型推理均使用CUDA float64；TF32关闭。GPU小型矩阵、线搜索及同步、输入认证、文件I/O和审计成本分开计时。全程显存与设备利用率不是业务资格门。累计预算包含先导、后续实现和活动，等待用户确认的间隔不计活动；原停止及先导封存保持。',
       '## 15. 结论与后续边界',
       '\n'.join(qualitative),
       '当前是同批历史数据上的源内开发轮。不存在新的实际H、跨日期、未见配置或外部内容验证；教师训练内高梯度相似不能证明可迁移效用。本轮不自动启动H，不根据query结果换评分、扩大三点库、修改生成比例或增加网络。',
       '若GP主要改变概率而不改善真实source-query分类，应收束当前固定参照父权重候选；若点估计及对应控制支持，可另行制定独立H合同。后者也只能是新的历史内部验证，不能回写本轮为外部盲测。',
       '## 16. 结果文件与复核入口',
       '计划：`plan/GDA1-gradient-direction-material-score-source-plan-20261031.md`。配置：`plan/GDA1_arm_manifest_v1.json`。运行：`outputs/gradient-direction-material-gda1/run-01/full/`。所有参数、评分、政策、逻辑别名、预测、标签评分、预算、日志和源码快照均由本轮封存凭据绑定。',
    ]
    if artifacts:s.append(_block(artifacts))
    else:s.append('机器可读表：'+', '.join('`'+k+'`' for k in sorted(tables))+ '。')
    training_scores=summary.get('training_scores',result.get('training_score_summary'))
    if training_scores:
        s+=['## 17. 训练侧评分几何与M8抵消',
            '以下仅对原训练侧已保存评分诊断作汇总，不使用query-pre，不更新评分或政策。跨作用域出现的相同父访问仍为重复角色事件，相关性和分位数不作为独立样本检验。',
            _table(training_scores['equal_scope_correlations'],['left','right','source_scopes','valid_scope_correlations','mean_scope_Pearson','mean_scope_Spearman'],['评分','参照量','作用域数','可定义相关数','scope等权Pearson','scope等权Spearman']),
            _table(training_scores['distributions'],['quantity','parent_role_events','valid_parent_role_events','missing_parent_role_events','mean','min','Q05','Q50','Q95','max'],['量','父角色事件','有效','缺失','均值','最小','Q05','Q50','Q95','最大']),
            '梯度方向与输入相似性接近可解释一部分共同排序，但相关性不是两种训练政策等效的证明；M8先平均梯度会发生抵消，其大小仅作定位，不据此删视图或改强度。']
    path=c.DOC/'complete-source-design-results-report.md';c.atomic(path,('\n\n'.join(s)+'\n').encode('utf-8'))
    return path
