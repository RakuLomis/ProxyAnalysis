"""DI1 descriptive closeout from newly sealed tables, never model execution.

Public API: ``generate(tables, counts, estimate) -> dict``.  Table values can be
DataFrames or paths strictly inside DI1 OUT.  The caller owns phase barriers,
sealing and accounting.  No old runtime, model loader, raw package, optimizer,
bootstrap or H inference is used by this module.
"""
from pathlib import Path
import hashlib
import json
import math
import os
import numpy as np
import pandas as pd
import common as c


VERSION = 'DI1-descriptive-transfer-closeout-v1'
REPORT_NAME = 'DI1-complete-report-20261021.md'
LABELS = ['Bing搜索', 'MDN文档', 'GitHub仓库', 'Wikipedia文章',
          'YouTube搜索', 'YouTube视频']


def _frame(tables, *names):
    for name in names:
        value = tables.get(name)
        if value is None:
            continue
        if isinstance(value, pd.DataFrame):
            return value.copy()
        path = Path(value).resolve()
        c.require(path.is_relative_to(c.OUT.resolve()), 'DI1 report table outside new OUT')
        c.require(path.suffix.lower() in {'.parquet', '.csv'}, 'DI1 report table format')
        return pd.read_parquet(path) if path.suffix.lower() == '.parquet' else pd.read_csv(path)
    return pd.DataFrame()


def _kind(frame):
    frame = frame.copy()
    if not frame.empty and 'kind' not in frame and 'role_id' in frame:
        frame['kind'] = np.where(frame.role_id.astype(str).str.startswith('source/'),
                                 'source', 'outer')
    return frame


def _number(value):
    if value is None:
        return '—'
    if isinstance(value, (bool, np.bool_)):
        return '是' if value else '否'
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        if not math.isfinite(float(value)):
            return '—'
        if value == 0:
            return '0'
        return f'{value:.3e}' if abs(value) < 1e-5 else f'{value:.6f}'
    return str(value).replace('|', '\\|').replace('\n', ' ')


def _table(frame, columns=None, limit=None):
    if frame.empty:
        return '本轮没有提供该表，不能据此补填数字或宣布该项完成。'
    columns = [x for x in (columns or list(frame.columns)) if x in frame]
    if not columns:
        return '表存在，但本报告所需字段未提供；请查阅原始诊断表。'
    selected = frame[columns]
    if limit:
        selected = selected.head(limit)
    result = ['| ' + ' | '.join(columns) + ' |',
              '| ' + ' | '.join('---' for _ in columns) + ' |']
    result += ['| ' + ' | '.join(_number(x) for x in row) + ' |'
               for row in selected.itertuples(index=False, name=None)]
    if limit and len(frame) > limit:
        result.append(f'\n这里只展示前{limit}行，完整{len(frame)}行以封存表为准。')
    return '\n'.join(result)


def _balanced(frame, groups, metrics):
    """Visit mean within each task, then equal task mean; never draw weighting."""
    if frame.empty:
        return pd.DataFrame()
    groups = [x for x in groups if x in frame]
    metrics = [x for x in metrics if x in frame]
    if not groups or not metrics:
        return pd.DataFrame()
    if 'role_id' in frame and 'role_id' not in groups:
        per = frame.groupby(['role_id'] + groups, dropna=False)[metrics].mean().reset_index()
        result = per.groupby(groups, dropna=False)[metrics].mean().reset_index()
        count = per.groupby(groups, dropna=False).role_id.nunique().rename('tasks').reset_index()
        return count.merge(result, on=groups, validate='one_to_one')
    return frame.groupby(groups, dropna=False)[metrics].mean().reset_index()


def _max(frame, column):
    return float(frame[column].abs().max()) if not frame.empty and column in frame else None


def _atomic_markdown(path, text):
    path = Path(path).resolve()
    c.require(path.is_relative_to(c.DOC.resolve()), 'DI1 report write outside new DOC')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f'.{os.getpid()}.tmp')
    with temporary.open('wb') as stream:
        stream.write(text.encode('utf-8')); stream.flush(); os.fsync(stream.fileno())
    os.replace(temporary, path)


def _flips(frame):
    if frame.empty:
        return pd.DataFrame()
    data = frame.copy()
    if 'mass' not in data:
        data['mass'] = 1.
    for col in ['repaired', 'added_error', 'changed']:
        if col in data:
            data[col + '_mass'] = data[col].astype(float) * data.mass
    groups = [x for x in ['candidate', 'reference', 'is_U'] if x in data]
    values = [x for x in ['repaired_mass', 'added_error_mass', 'changed_mass'] if x in data]
    return data.groupby(groups, dropna=False)[values].sum().reset_index()


def _risk_tables(tables):
    risks = _kind(_frame(tables, 'risk_risks', 'risks', 'weighted_risk'))
    slots = _kind(_frame(tables, 'risk_slots', 'slots', 'slot_gradients'))
    masses = _kind(_frame(tables, 'risk_class_mass', 'class_mass', 'training_mass'))
    relations = _kind(_frame(tables, 'risk_gradient_relation', 'gradient_relation'))
    material = _kind(_frame(tables, 'risk_materials', 'materials'))
    return risks, slots, masses, relations, material


def generate(tables, counts, estimate):
    """Write a detailed Chinese report from completed/partial DI1 tables only.

    Expected table keys: cross_metrics, cross_flips, d2_scored, risk_materials,
    risk_risks, risk_slots, risk_class_mass, risk_gradient_relation, scales.
    Optional keys: cross_classes, identity. Missing data are explicit, not zero.
    Counts should disclose completion, source/risk role counts, unique units,
    activity and pilot seconds. No success criterion is inferred from F1.
    """
    c.guard()
    counts, estimate = dict(counts), dict(estimate)
    cross = _frame(tables, 'cross_metrics', 'd1_metrics', 'metrics')
    flips = _frame(tables, 'cross_flips', 'd1_flips', 'flips')
    classes = _frame(tables, 'cross_classes', 'd1_classes')
    d2 = _frame(tables, 'd2_scored', 'space_scored', 'decomposition')
    scales = _kind(_frame(tables, 'scales', 'fold_full_scales', 'scale_records'))
    identity = _frame(tables, 'identity', 'teacher_readout_identity')
    business_risk = _frame(tables, 'risk_business_risk')
    concentration = _frame(tables, 'risk_row_influence')
    risks, slots, masses, relations, material = _risk_tables(tables)
    completed = bool(counts.get('completed', counts.get('complete', False)))
    scope_statement = ('调用方记录为完整诊断完成；仍以最终完成清单、访问审计及账本为准。'
                       if completed else '完整性状态见下表；未完成部分不填造结果，也不当成普通回退。')
    text = ['# DI1：CMA1教师目标、生成材料与真实迁移失配诊断完整报告',
            '', '日期：2026-10-21。版本：' + VERSION + '。', '',
            '## 1 研究目的与本轮定位', '',
            '本轮不是新分类方法实验，而是对已冻结CMA1的有界诊断：区分生成材料移动、'
            '冻结教师分数恢复、新旧分类边界、训练风险质量与fold/full尺度之间的关系。'
            '没有训练新模型、修改delta、搜索权重、更新参数或新增H评价。', '',
            scope_statement, '',
            '原L-P特指CC1的CC-P-V概率生成参照，不是H96或PQ2确定性P-small。'
            '历史完整H中P-Align相对S有正式正向证据，但相对L-P仅约+0.2304pp、'
            '99%区间跨零；DI1不得以新的描述性分项重判原五项正式结论。', '',
            '### 1.1 诊断完成范围与独立单位', '',
            _table(pd.DataFrame([dict(field=k, value=v) for k, v in counts.items()])), '',
            '固定120源内任务，每任务24次query、64个生成view；补齐一个缺失单元时应有'
            '184,320条新冻结预测。任务重复使用288次不同query访问、18个内容，'
            '不能将任务、view或预测行当成新增独立内容。D3另覆盖原登记源内／正式训练作用域。', '',
            '所有新均值先在每任务内部按访问计算，再对任务等权；D1生成域每draw质量为1/64，'
            '先形成完整六类混淆矩阵，再取U/C宏F1。本轮不计算新置信区间、不做新bootstrap。', '',
            '### 1.2 源内query实际部署映射', '',
            '| role_target：组织角色 | query_deployment：真实query部署 |',
            '| --- | --- |', '| SS | VLESS |', '| VLESS | Trojan |',
            '| Trojan | VMess |', '| VMess | SS |', '',
            '源内部署分项应使用query_deployment，不能将SS组织角色的分数写成SS测试成绩。', '',
            '## 2 权限、冻结对象与预算', '',
            '只读原模型、合同、已封存预测和合法source/C训练材料。源内query-pre只在原全模型封存后'
            '按固定key重放冻结云供离线诊断；query标签只来自既有评分元数据，并在新预测封存后关联。'
            '实际H只可引用旧结果，不重读H包或新预测；实际H-pre、目标U训练两侧、native PCAP均禁止。', '',
            'CUDA数值重放使用float64。没有fit、optimizer.step、LBFGS、Newton、新Hessian求解、'
            '教师替换或生成器更新。原数据、损失、正则、数值验收与科学结果保持不变。'
            '旧停止、IT1旧16项访问日志缺口和未提交观察保持历史状态；新API日志不是OS级全访问证明。', '',
            'DI1为独立诊断活动：先导上限600秒、完整活动上限3600秒，先导后按实际成本作保守预计。'
            '报告与封存计入本轮活动；不重置或改写原CMA1累计账本。', '',
            _table(pd.DataFrame([dict(field=k, value=v) for k, v in estimate.items()])), '',
            '上表及counts中的活动时间是调用报告时的观察快照，不包含随后尚未发生的写盘尾差；'
            '最终活动以独立最终账本／完成回执为准。生成本报告不冻结活动时钟。', '',
            '## 3 固定模型与材料：先区分不同风险问题', '',
            '| 对象 | 源内计算行／质量 | 正式角色计算行／质量 |',
            '| --- | --- | --- |',
            '| 校正教师CC1 S | 144真实＋144 CORAL＋48 C；真实1/3、CORAL1/3、C1/3 | 原冻结S教师 |',
            '| 真实R读出 | 144真实＋48 C；真实2/3、C1/3 | 原强post参照 |',
            '| P／P-Align读出 | 144×8生成＋48 C＝1200行；生成2/3、C1/3 | '
            '288真实＋288 CORAL＋288×8生成＋64 C＝2944行；生成仅1/30 |', '',
            '正式small增广保留真实主路、90%的CORAL辅助槽及真实C；源内材料实验则用生成物承受全部'
            '源质量。二者生成质量相差20倍，但并非只改一个权重的受控实验；不能直接比较绝对F1。', '',
            '校正教师与源内R/P读出可以使用相同mu/scale和t却具有不同权重与风险。'
            '坐标相同不意味着分类边界或训练目标相同。', '',
            _table(identity, limit=16), '',
            '## 4 D1：冻结材料×冻结读出的六格交叉表', '',
            '已有五格为P→P、P→R、P-Align→P、P-Align→P-Align、P-Align→R；'
            '唯一新增前向为旧P分类器→P-Align生成域。新预测先封存，再关联已有标签。'
            '训练材料、classifier权重、随机云、种子、donor、64view索引全部不变。', '']
    cross_summary = _balanced(cross, ['material', 'domain'],
        ['F1_U', 'F1_C', 'F1_all', 'CE_U', 'Brier_U', 'CE_C', 'Brier_C',
         'accuracy_U', 'accuracy_C', 'accuracy'])
    text += [_table(cross_summary), '', '### 4.1 实际query部署分项', '',
             _table(_balanced(cross, ['query_deployment', 'material', 'domain'],
                 ['F1_U', 'F1_C', 'CE_U', 'Brier_U'])), '',
             '### 4.2 冻结交叉预测的错误修复与新增', '',
             _table(_flips(flips)), '',
             '生成域翻转按共同visit/view对齐并以1/64计质量；R域每次访问质量为1。'
             '这里的总量是重复任务暴露，不是独立访问数。旧P在新材料上退化本身不能证明语义损坏：'
             '旧P也可能本来不适应真实R。应共同查看六格，而不是选择某一个交叉单元。', '']
    if not classes.empty:
        by_class = _balanced(classes, ['material', 'domain', 'truth', 'scope'], ['F1'])
        if 'truth' in by_class:
            by_class['business'] = by_class.truth.map(dict(enumerate(LABELS)))
        text += ['### 4.3 逐类描述性分项', '',
                 _table(by_class, ['material', 'domain', 'business', 'scope', 'F1', 'tasks']), '']
    text += ['## 5 D2：完整空间、教师行空间与新旧分类边界', '',
             '共同坐标为原167维标准化空间；三个冻结模型必须逐值共享mu/scale。'
             '教师类别共同分量先去除，对其既有权重作SVD；保留奇异值>'
             '1e-10×最大奇异值的方向。阈值预先固定，不按query选择，实际秩直接记录。'
             '这是冻结线性映射的代数分解，不是测试PCA、互信息估计或表示学习。', '',
             '原始块MSE采用各块自身维数作分母；全空间能量采用167作分母；类别对比分数能量采用5作分母。'
             'H96/T11/Q60原始单位不同，不能跨块直接比较MSE大小。交叉项已含因子2。'
             '恒等式采用1e-9×(1+被比较量尺度)的算术重放要求，不是新业务门。', '']
    ds = d2[d2.projection_model.eq('S')] if not d2.empty and 'projection_model' in d2 else pd.DataFrame()
    d2_checks = []
    if not ds.empty:
        if 'teacher_rowspace_rank' in ds:
            d2_checks.append(dict(check='observed_teacher_ranks',
                value=','.join(str(int(x)) for x in sorted(ds.teacher_rowspace_rank.unique()))))
        if 'teacher_null_response_max' in ds:
            d2_checks.append(dict(check='global_max_teacher_null_response',
                value=float(ds.teacher_null_response_max.abs().max())))
    text += ['### 5.1 完整特征误差：不以教师MSE代替恢复', '',
             _table(_balanced(ds, ['domain', 'is_U'],
                 ['raw_mean_MSE', 'std_mean_MSE', 'raw_expected_MSE', 'std_expected_MSE',
                  'H96_raw_mean_MSE', 'T11_raw_mean_MSE', 'Q60_raw_mean_MSE',
                  'H96_std_mean_MSE', 'T11_std_mean_MSE', 'Q60_std_mean_MSE'])), '',
             '### 5.2 教师可见／不可见子空间', '',
             _table(pd.DataFrame(d2_checks)), '',
             _table(_balanced(ds, ['domain', 'is_U'],
                 ['teacher_rowspace_rank', 'teacher_visible_mean_energy',
                  'teacher_invisible_mean_energy', 'teacher_visible_expected_energy',
                  'teacher_invisible_expected_energy', 'teacher_null_response_max'])), '',
             '“不可见”仅指当前冻结S的线性类别对比权重，不表示没有业务信息或所有模型不可读。'
             '解码器限制实际可达变化，也不能把其余维度说成完全自由。', '',
             '### 5.3 同一误差在S、原P与新P-Align中的投影', '',
             _table(_balanced(d2, ['projection_model', 'domain', 'is_U'],
                 ['response_mean_MSE', 'response_expected_MSE', 'response_draw_variance',
                  'visible_response_mean_energy', 'invisible_response_mean_energy',
                  'visible_invisible_response_mean_cross'])), '',
             '对每个投影，均值误差＋draw方差重放为期望误差；教师可见响应＋不可见响应及其交叉项重放总响应。'
             '新旧读出在教师不可见方向的响应允许非零，不能由教师恢复目标自动控制。', '',
             '### 5.4 教师H/T/Q自能量与交叉项', '',
             _table(_balanced(ds, ['domain', 'is_U'],
                 ['response_mean_MSE', 'H96_response_mean_energy', 'T11_response_mean_energy',
                  'Q60_response_mean_energy', 'H96__T11_response_mean_cross',
                  'H96__Q60_response_mean_cross', 'T11__Q60_response_mean_cross'])), '',
             '自项下降和交叉抵消都能降低总投影误差。交叉项的算术贡献不能写成某个协议机制造成损害的因果比例。', '',
             '### 5.5 连续真类margin、CE和分类', '',
             _table(_balanced(d2, ['projection_model', 'domain', 'is_U'],
                 ['expected_CE', 'mean_CE', 'real_CE', 'expected_accuracy', 'mean_accuracy',
                  'expected_true_margin', 'mean_true_margin', 'real_true_margin', 'B_paired', 'J'])), '',
             '真类margin＝真类logit−最大其他类logit。均值logits只作诊断，不是原生成域评价的概率集成。'
             'MSE下降但margin仍显著为负，属于未回到正确边界，而非分类收益；即使冻结S变好，'
             '新分类器使用的是另一套已重新拟合的权重。', '',
             '## 6 D3：原权重下的风险与解析梯度重放', '',
             'D3仅重建原有两种训练材料，固定旧P/L-P与新P-Align参数，形成材料×参数2×2。'
             '逐字节核对训练矩阵、标签、质量、mu/scale/t指纹；源内旧P原指纹不含t的历史约定单列保留。'
             '计算CE解析梯度和原L2梯度，不执行更新、不拟合、不求解Hessian。', '',
             '目标仍为加权CE＋0.0005(1+t)||W||²，bias不惩罚；梯度正则项为0.001(1+t)W。'
             '总质量为1、每类1/6；不得再除以行数。原对角驻点门1e-5和目标／梯度独立重放1e-10保持不变。', '']
    checks = []
    if not material.empty:
        checks += [dict(check='materials', value=len(material)),
                   dict(check='exact_fingerprint_all', value=bool(material.exact_fingerprint.all())
                        if 'exact_fingerprint' in material else None),
                   dict(check='class_mass_max_error', value=_max(material, 'class_mass_max_error'))]
    if not risks.empty:
        own = risks[risks.own_material.eq(True)] if 'own_material' in risks else pd.DataFrame()
        checks += [dict(check='risk_cells', value=len(risks)),
                   dict(check='own_max_gradient', value=_max(own, 'max_gradient'))]
        for col in ['objective_replay_error', 'gradient_replay_error',
                    'numpy_objective_replay_error', 'numpy_gradient_replay_error']:
            checks.append(dict(check=col, value=_max(risks, col)))
    text += ['### 6.1 身份和原数值验收重放', '', _table(pd.DataFrame(checks)), '',
             '### 6.2 材料×参数风险矩阵', '',
             _table(_balanced(risks, ['kind', 'material', 'head'],
                 ['objective', 'CE', 'L2', 'max_gradient', 'gradient_norm',
                  'objective_minus_head_original'])), '',
             '异材料处梯度大并不表示原模型未收敛；只有原材料／原参数对角需要重放既有驻点验收。'
             '四个单元均为原目标上的只读评价，不能把新材料处的梯度直接当成一次实际更新。', '',
             '### 6.3 槽位质量及C/U覆盖', '']
    mass_summary = pd.DataFrame()
    if not masses.empty:
        groups = ['role_id', 'kind', 'material', 'slot', 'is_U']
        per = masses.groupby(groups, dropna=False)[['mass', 'rows']].sum().reset_index()
        mass_summary = _balanced(per, ['kind', 'material', 'slot', 'is_U'], ['mass', 'rows'])
    text += [_table(mass_summary), '',
             '### 6.4 各槽位加权风险与梯度范数', '',
             _table(_balanced(slots[slots.subset.eq('all')] if not slots.empty and 'subset' in slots else slots,
                 ['kind', 'material', 'head', 'slot'],
                 ['mass', 'weighted_CE', 'CE_per_unit_mass', 'gradient_norm', 'max_gradient',
                  'H96_gradient_norm', 'T11_gradient_norm', 'Q60_gradient_norm', 'bias_gradient_norm'])), '',
             '范数不能直接相加当成总梯度；相反方向分量可能抵消。单位质量CE与实际加权CE必须分开，'
             '防止把小质量等同于小影响，或仅看单条极值忽略覆盖范围。', '',
             '### 6.5 生成材料梯度变化与实际参数位移', '',
             _table(_balanced(relations, ['kind', 'evaluated_head', 'subset'],
                 ['generated_gradient_delta_norm', 'generated_gradient_delta_max',
                  'parameter_displacement_norm', 'dot_gradient_change_parameter_displacement',
                  'cosine_negative_gradient_change_vs_displacement',
                  'whole_vs_generated_gradient_delta_error', 'new_risk_gradient_dot_displacement'])), '',
             '非生成槽在同一参数处逐值不变，因此整体材料梯度差应与生成槽梯度差重放一致。'
             '位移比较只移除softmax共同bias自由度，不改变原W的L2。余弦和有限参数差均为描述性量，'
             '不是影响函数、精确训练贡献或因果归因。', '',
             '### 6.6 生成槽六业务风险及极端行集中度', '',
             _table(_balanced(business_risk[business_risk.slot.eq('generated')]
                 if not business_risk.empty else business_risk,
                 ['kind','material','head','business','is_U'],
                 ['mass','weighted_CE','CE_per_unit_mass','gradient_norm',
                  'H96_gradient_norm','T11_gradient_norm','Q60_gradient_norm'])), '',
             _table(_balanced(concentration[(concentration.slot.eq('generated')) &
                 concentration.subset.eq('all') & concentration.ranked_by.eq('gradient_L1') &
                 concentration.requested_row_fraction.eq(.01)] if not concentration.empty else concentration,
                 ['kind','material','head'],
                 ['actual_row_fraction','top_parents','parents','mass_share',
                  'weighted_CE_share','gradient_L1_share','gradient_L2_share'])), '',
             '集中度表仅展示按行CE梯度L1排序的前1%；完整产物还保存按质量与CE排序的1%/5%/10%描述。'
             '原风险仍保留全部行，没有按此筛样。行梯度范数之和不是合成梯度范数，也不是因果贡献。', '',
             '## 7 D4：fold→full尺度应用差别', '',
             '只读取原四折子核与full-C核既有zscale。固定原delta，比较实际位移zscale⊙delta；'
             '不重拟合中心、不改delta单位、不生成多个尺度候选供query挑选。', '']
    scale_summary = pd.DataFrame()
    if not scales.empty:
        keys = ['kind', 'latent_coordinate']
        group = scales.groupby(keys, dropna=False)
        scale_summary = group.agg(
            ratio_min=('full_over_fold', 'min'), ratio_median=('full_over_fold', 'median'),
            ratio_max=('full_over_fold', 'max'),
            mean_abs_shift_difference=('full_minus_fold_shift', lambda x: float(x.abs().mean())),
            max_abs_shift_difference=('full_minus_fold_shift', lambda x: float(x.abs().max()))).reset_index()
    text += [_table(scale_summary), '',
             '| 使用位置 | pool／尺度 | 目标与解释 |', '| --- | --- | --- |',
             '| C-M8校正训练 | 四折内容外子核、各折zscale | 合法C教师分数反馈；教师本身见过C |',
             '| C-M64检查 | 同四折子核、各折zscale | 独立随机云的MC检查，不是新数据泛化 |',
             '| 最终训练及query重放 | full-C核及full zscale | 检查冻结应用；不可由query重选尺度 |', '',
             '尺度差异只能说明同一编码delta应用幅度不同。若full-C query教师投影本身已经改善，'
             '就不能将fold/full差异作为全部真实分类退化的充分解释。', '',
             '## 8 结果综合：三层证据而非单一成败', '',
             '1. **已确认设计事实**：教师、源内读出与正式small读出的风险组成不同；'
             '教师投影最多约束167维中的少量线性类别方向；源内与正式生成质量不同。', '',
             '2. **由本轮诊断检验的失配**：冻结目标恢复、材料移动、同一固定读出的行为和重新拟合后'
             '真实query边界必须分别报告。六格、子空间和风险表用于定位，不要求它们全部同向。', '',
             '3. **仍待验证的机制**：有限12维偏置、解码/聚合、C到U支持、均值与高阶结构、风险适配'
             '之间不能凭一张相关表唯一归因。诊断不提供可逆性、协议精确开销或互信息结论。', '']
    # A small, data-driven numerical closeout, without a new decision threshold.
    if not cross_summary.empty:
        lookup = cross_summary.set_index(['material', 'domain'])
        focus = []
        for candidate, reference, question in [
            (('P', 'P-Align'), ('P', 'P'), '同一旧读出：只改变生成材料'),
            (('P-Align', 'P-Align'), ('P', 'P-Align'), '同一新材料：只改变读出'),
            (('P-Align', 'R'), ('P', 'R'), '同一真实query：原/新读出')]:
            if candidate in lookup.index and reference in lookup.index:
                row = dict(question=question, candidate='->'.join(candidate), reference='->'.join(reference))
                for metric in ['F1_U', 'F1_C', 'CE_U', 'Brier_U']:
                    if metric in lookup:
                        row['delta_' + metric] = float(lookup.loc[candidate, metric] - lookup.loc[reference, metric])
                focus.append(row)
        text += ['### 8.1 三个互相区分的描述性变化', '', _table(pd.DataFrame(focus)), '',
                 '本表没有置信区间、显著性判定或新的科学放行门；不能据点估计挑选下轮参数。', '']
    text += ['## 9 下一步决定表：不自动启动训练', '',
             '| 本轮观察 | 合理决定 | 不能据此执行 |', '| --- | --- | --- |',
             '| 教师投影下降但真实任务边界未改善 | 收束当前教师均值代理，不继续只降同一MSE | 自动扩delta、加GAN |',
             '| 固定读出材料行为改善，但重拟合真实边界退化 | 若继续，另立训练风险/教师一致性受控合同 | 将相关性写成唯一根因 |',
             '| small槽影响弱而源内重替换损害明显 | 承认强主路缓冲与材料失配并存 | 默认放大beta |',
             '| 少数极端行或业务贡献较大 | 单列覆盖与风险，稳健目标另行登记 | 事后删样本改分数 |',
             '| fold/full差异有限且full教师恢复改善 | 降低尺度转移作为主解释的优先级 | 用测试query选择新尺度 |',
             '| 身份、指纹、质量或原风险重放不一致 | 停止并修复工程核验 | 在旧产物上静默纠错 |', '',
             'DI1的终点是完成有边界定位，不是必须找到一个保证超过L-P的新方案。'
             '若现有表仍不能区分剩余机制，可以关闭当前均值校正候选、保留原L-P；'
             '任何新训练、候选或外层H评价均需单独方案和用户确认。', '',
             '## 10 来源与不变边界', '',
             '- 方案：`plan/CMA1-DI1-task-feedback-transfer-diagnostic-plan-20261021.md`。',
             '- 新诊断输出：`outputs/c-mean-task-alignment-transfer-diagnostic-20261021/run-01/`。',
             '- 原科学结果：`outputs/c-mean-task-alignment-20261020/full-rr2-r1-01/`。',
             '- 原报告：`docs/c-mean-task-alignment/CMA1-full-experiment-report-20261021.md`。',
             '- 原模型、预测、评分、五项主比较与CR1关闭证据保持只读；未新增H预测。',
             '- 新审计只覆盖本轮实际提交的观察，不补造旧16项或中断尝试的历史记录。',
             '- 所有结果共享同批历史内容，不能称为新的外部盲测。', '']
    path = c.DOC / REPORT_NAME
    payload = '\n'.join(text)
    _atomic_markdown(path, payload)
    digest = hashlib.sha256(payload.encode('utf-8')).hexdigest()
    summary = dict(version=VERSION, report=c.rel(path), report_sha256=digest,
        diagnostic_complete=completed, counts=counts, estimate=estimate,
        table_rows={name: len(value) if isinstance(value, pd.DataFrame) else None
                    for name, value in tables.items()},
        new_fit=False, new_parameter_update=False, new_H_evaluation=False,
        original_results_mutated=False, historical_access_audit_complete=False,
        descriptive_only=True, new_confidence_intervals=False)
    summary_path = c.OUT/'report/summary.json'
    c.write(summary_path, summary)
    return dict(report=c.rel(path), report_sha256=digest, summary=c.rel(summary_path))
