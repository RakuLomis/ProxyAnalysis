"""MFP1 complete source-development Markdown, no persistence or data readers."""
from __future__ import annotations

import json
import math

VERSION = 'MFP1-complete-source-development-report-v1'


def _number(value, digits=5):
    if isinstance(value, float):
        return f'{value:.{digits}f}' if math.isfinite(value) else str(value)
    return str(value)


def _table(rows, columns):
    labels = [label for _, label in columns]
    text = '| '+' | '.join(labels)+' |\n|'+ '|'.join('---' for _ in labels)+'|\n'
    for row in rows:
        text += '| '+' | '.join(_number(row.get(key, '')) for key, _ in columns)+' |\n'
    return text+'\n'


def build(summary, tables, selected=None, engineering=None):
    """Return a standalone report; the authorized caller writes and seals it."""
    if summary.get('evaluation_level') != 'complete_source_development':
        raise RuntimeError('MFP1 full report requires source-development summary')
    overall = tables['overall_metrics'].to_dict('records')
    comparisons = tables['comparisons'].to_dict('records')
    performance = []
    for row in overall:
        performance.append(dict(method=row['method'], U_F1=100*row['F1_U'], C_F1=100*row['F1_C'],
            full_F1=100*row['F1_full'], CE=row['CE_full'], Brier=row['Brier_full'],
            U_CE=row['CE_U'], U_Brier=row['Brier_U'],
            worst_deployment=100*row['worst_deployment_F1_U'],
            seed_min=100*row['F1_U_seed_min'], seed_max=100*row['F1_U_seed_max']))
    selected_performance = [r for r in performance if r['method'].endswith('-SELECTED') or r['method'].endswith('-OFF')]
    result = '# MFP1：固定关联材料、局部读出与后训练政策——完整源内实验报告\n\n'
    result += ('本报告覆盖完整120个合法源内任务。**它是包含有限正则选择的开发评价，不是60角色实际H评价。**'
               '本轮未读取实际H、query-pre或目标U训练数值；CC1生成器、native M8和全部旧结果保持。\n\n')
    result += '## 1. 研究问题与实验设计\n\n'
    result += ('检验在当前L-P充分真实训练背景及small生成质量下，固定post门控的局部判别读出，'
               '是否提供同材料LR、同容量强post及Group管线不能替代的业务用途；同时检查材料政策与读出的交互。'
               '不是重新训练漂移生成器，也不是首次尝试非线性分类。\n\n')
    result += ('四风险为S（原强post）、P0（uniform L-P）、PW（冻结MUR父权重政策）及GW（自身Group材料及其冻结政策）。'
               'PW/GW方向及父质量规则不随新读出重搜。生成槽、标签、行顺序、类别质量与M8整体性保持；tau=0，不加入KL。\n\n')
    result += '## 2. 数据、分类单位与隔离\n\n'
    result += ('源队列由SS、VLESS、Trojan、VMess的六业务构成。120任务对应5折×4排除目标部署×3遮蔽×2inner。'
               '每任务两源144次真实训练访问、伪目标C48次；query24次，含U8/C16。'
               '全部query去重支持18内容、288次访问，单个metric seed有2880条角色事件。\n\n'
               '同内容的各部署、重复、两侧、内部连接及M8整体分折。分类单位是父访问，IP、端口、SNI、URL文本和协议身份不进入数值分类输入。'
               'role_target表示实际排除部署，query_deployment表示本轮真实query来源，二者分别认证，结果按后者报告。\n\n')
    result += '## 3. 模型、材料与选择配置\n\n'
    result += ('输入为Z167-POS=H96+T11+Q60-POS。共享167维主路完整更新；'
               'POST-Q4来自每行实际输入视图的登记四坐标，真实X/T参考拟合固定K≤4软门控。'
               '门控对比×[1;T11]产生最多36维局部块，经真实参考中心化及有限秩白化后得到psi。\n\n'
               '`logits(x)=W x+V psi(x)+b`。目标为`sum(mass*CE)+.0025||W||²+eta||V||²`，bias不惩罚。'
               'eta=.0025×kappa，kappa∈{1,10,100}，另有OFF精确LR参照。'
               '三个固定门控seed为2026110101/02/03；全部完成，既不选最好seed，也不平均概率形成集成。\n\n'
               '数值政策为CUDA float64、可逆预条件化、最多1024步LBFGS及32步Newton收尾；max_iter4000、max_eval20000。'
               '原W/V/b梯度≤1e−5，独立目标和梯度重放误差<1e−10。\n\n')
    result += ('每风险臂在20个(outer fold,实际排除部署)政策组分别选择正则；每组只使用自身六个合法META任务。'
               '选择标准为三seed完整六类CE平均、池化两个inner、三个mask等权。并列容差1e−12，优先OFF、100、10、1。'
               '所有臂获得同一库和选择预算。OFF包含在库中，所以开发CE不升具有构造性，不能单独证明泛化增益。\n\n')
    result += '## 4. 具体执行步骤与完成规模\n\n'
    result += ('1. 认证既有训练风险、MUR政策、尺度及OFF端点，保留所有旧停止记录。\n'
               '2. 完成固定门控、低秩退化、原坐标数值、CUDA并发及预算先导。\n'
               '3. 认证复用兼容先导，只补其余固定候选；全部模型封存后才进行source-query post前向。\n'
               '4. 封存全部原始logits，再开放合法query标签；统一评分、有限选参及源内解释。\n'
               '5. 导出固定kappa、选后管线、seed范围、混淆矩阵、部署／业务分项及错误翻转。\n\n')
    result += (f"科学候选4320个LOCAL头，OFF参考480个逻辑端点，总计{summary['logical_endpoints']}个逻辑端点、"
               f"{summary['logical_predictions']}条逻辑预测。物理新拟合、复用和代数别名应以工程台账分别计数，"
               '不能将逻辑端点数当成新增训练数或独立样本数。\n\n')
    if engineering is not None:
        result += '### 工程、CUDA与预算台账\n\n```json\n'+json.dumps(engineering, ensure_ascii=False, indent=2, default=str)+'\n```\n\n'
    result += '## 5. 主要源内结果：OFF与选后管线\n\n'
    result += _table(selected_performance, [('method', '方法'), ('U_F1', 'U-F1%'), ('C_F1', 'C-F1%'),
        ('full_F1', '六类F1%'), ('CE', '六类CE'), ('Brier', '六类Brier'), ('U_CE', 'U-CE'),
        ('U_Brier', 'U-Brier'), ('seed_min', 'U-F1 seed最小%'), ('seed_max', 'U-F1 seed最大%')])
    result += _table(selected_performance, [('method', '方法'), ('worst_deployment', '最差query部署U-F1%')])
    result += ('F1_U从完整六类混淆矩阵计算，C→U假阳性保留在precision分母；'
               '**主口径继承MUR1/GDA1**：每个政策组×mask先池化两个inner的48条角色事件，'
               '形成完整六类混淆矩阵；三个mask等权，再对20个政策组等权，最后平均三个seed的完整指标。'
               '每seed有60个主指标cell，不先将五折全部混淆矩阵合并后再计算F1。\n\n')
    result += '### 所有固定正则结果\n\n'
    result += _table(performance, [('method', '方法'), ('U_F1', 'U-F1%'), ('C_F1', 'C-F1%'),
        ('full_F1', '六类F1%'), ('CE', '六类CE'), ('Brier', '六类Brier')])
    secondary = [dict(method=row['method'], U_F1=100*row['F1_U'], C_F1=100*row['F1_C'],
                     full_F1=100*row['F1_full'])
                 for row in tables['secondary_pooled_overall_metrics'].to_dict('records')
                 if row['method'].endswith('-SELECTED') or row['method'].endswith('-OFF')]
    result += '### 次要描述口径：先池化实际query部署×mask\n\n'
    result += _table(secondary, [('method', '方法'), ('U_F1', '次要池化U-F1%'),
                                ('C_F1', '次要池化C-F1%'), ('full_F1', '次要池化六类F1%')])
    result += ('该表在实际query部署×mask内先池化五个政策组再计算F1。'
               'F1非线性使其与主口径可能不同；该表仅供诊断，主比较、交互和C实践成本全部采用上方20组等权口径。\n\n')
    result += '## 6. 核心对照与政策×读出交互\n\n'
    changes = [dict(candidate=r['candidate'], reference=r['reference'],
        U_F1_pp=100*r['delta_F1_U'], C_F1_pp=100*r['delta_F1_C'],
        CE=r['delta_CE_full'], Brier=r['delta_Brier_full']) for r in comparisons]
    result += _table(changes, [('candidate', '候选'), ('reference', '参照'), ('U_F1_pp', 'ΔU-F1 pp'),
        ('C_F1_pp', 'ΔC-F1 pp'), ('CE', 'Δ六类CE'), ('Brier', 'Δ六类Brier')])
    interactions = []
    for row in tables['interaction'].to_dict('records'):
        if row['metric'] in ('F1_U', 'F1_C', 'CE_full', 'Brier_full'):
            interactions.append(dict(row, value=row['difference_in_differences']*(100 if row['metric'].startswith('F1') else 1)))
    result += _table(interactions, [('rule', '规则'), ('metric', '指标'), ('value', '差中差（F1为pp）'),
                                    ('interpretation', '解释层级')])
    result += ('共同固定kappa=10的差中差用于固定正则下的结构对照；各臂独立选后的差中差是**选择程序交互**。'
               '本轮不计算确认性家族区间，不把源内开发正差写成实际H上的正式增益。\n\n')
    result += '## 7. 正则选择与seed敏感性\n\n'
    result += _table(tables['regularization_selection_counts'].to_dict('records'),
                     [('arm', '风险'), ('kappa', 'kappa（0为OFF）'), ('policy_groups', '20组中的次数')])
    result += ('逐组四候选完整CE及所选值保存于regularization_selection表；seed_metrics保存全部seed，'
               'OFF的三个metric seed为精确逻辑别名，不是重复拟合或三份新证据。\n\n')
    result += '## 8. 部署、业务与C实践成本\n\n'
    dep = tables['deployment_metrics']
    dep = dep[dep.method.str.endswith('-SELECTED') | dep.method.str.endswith('-OFF')]
    dep_rows = [dict(method=r['method'], deployment=r['query_deployment'], U_F1=100*r['F1_U'],
        C_F1=100*r['F1_C'], CE=r['CE_full'], Brier=r['Brier_full']) for r in dep.to_dict('records')]
    result += _table(dep_rows, [('method', '方法'), ('deployment', 'query实际部署'), ('U_F1', 'U-F1%'),
        ('C_F1', 'C-F1%'), ('CE', '六类CE'), ('Brier', '六类Brier')])
    cost = [dict(r, delta_pp=100*r['delta_C_F1']) for r in tables['C_cost'].to_dict('records')]
    result += _table(cost, [('candidate', '候选'), ('reference', '参照'), ('deployment', '部署'),
        ('delta_pp', 'ΔC-F1 pp'), ('allowed_loss_pp', '容许损失pp'), ('passed', '实践范围')])
    result += ('总体1pp、各部署2pp是整体实践筛查，不是统计等效或逐内部折放行门。'
               'business_metrics与mask_metrics保存六业务、C/U位置及mask分项。\n\n')
    businesses = tables['business_metrics']
    businesses = businesses[businesses.subset.eq('U') & businesses.method.isin(
        ['P0-OFF', 'PW-OFF', 'PW-SELECTED', 'S-SELECTED', 'GW-SELECTED'])]
    business_rows = [dict(method=row['method'], business=row['business'], F1=100*row['F1'],
                         CE=row['CE'], Brier=row['Brier']) for row in businesses.to_dict('records')]
    result += '### 六业务在U位置的分项\n\n'
    result += _table(business_rows, [('method', '方法'), ('business', '业务'), ('F1', 'F1%'),
                                    ('CE', 'CE'), ('Brier', 'Brier')])
    result += '## 9. 错误修复、新增与概率质量\n\n'
    flips = tables['error_flip_summary']
    means = flips.groupby(['candidate', 'reference', 'subset'], sort=False)[
        ['repairs', 'new_errors', 'wrong_class_changed', 'CE_change', 'Brier_change']].mean().reset_index()
    result += _table(means.to_dict('records'), [('candidate', '候选'), ('reference', '参照'), ('subset', '子集'),
        ('repairs', '每seed修复均值'), ('new_errors', '每seed新增错均值'),
        ('wrong_class_changed', '错→错换类均值'), ('CE_change', 'ΔCE'), ('Brier_change', 'ΔBrier')])
    result += ('完整error_changed_events给出content、实际部署、真类、两方预测、confidence、margin及CE/Brier变化。'
               'error_flips_deployment/business/content按seed分别保留，不能将三个seed修复数相加冒充独立访问收益。'
               '主政策组×mask×seed表及次要部署池化表同时记录U→C和C→U，避免只看U召回。\n\n')
    result += ('confidence_by_correctness逐seed保留正确／错误样本的CE、Brier、confidence、真类概率、'
               'margin及置信度≥0.9的错误数；不能只根据训练目标下降推断留出错误不过度自信。\n\n')
    result += '## 10. 结论边界与结束规则\n\n'
    result += ('本轮直接检验固定材料下的局部读出，以及它与冻结父使用政策的结合。'
               '相对弱RFF模型的恢复不能替代对当前LR和同容量S的比较；'
               'PW与GW的差异属于整条P/G材料管线，不能唯一归给新增读出中的精确身份。\n\n'
               '选后CE改善不能作为独立证据；真实源内query与模型选择共享同一有限内容，'
               '18个内容、288次不同访问才是支持范围。三seed、角色、M8、模型数量不增加独立样本。'
               '不计算本轮确认性区间，不据源内分数自动开启实际H，也不声称外部或跨批次泛化。\n\n'
               '若未超过同材料LR或实践代价不合适，关闭这个固定候选；'
               '若只超过LR而未超过同容量S，保留容量解释；'
               '若整体有用途但未超过Group，精确身份归因仍有限。'
               '后续完整H或低维傅里叶方案均需独立合同，不因本轮结果自动扩频率、专家或正则库。\n')
    return result
