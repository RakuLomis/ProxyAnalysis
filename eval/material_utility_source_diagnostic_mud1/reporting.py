"""Detailed MUD1 report from its own sealed derived tables only.

No historical H branch, model, feature matrix, query package, policy selection,
or bootstrap is opened or executed. Development summaries are descriptive.
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd
import common as c
import artifacts


def _fmt(value, digits=8):
    if value is None or (isinstance(value, (float, np.floating)) and not np.isfinite(value)):
        return 'NA'
    if isinstance(value, (bool, np.bool_)):
        return '是' if value else '否'
    if isinstance(value, (int, np.integer)):
        return str(value)
    if isinstance(value, (float, np.floating)):
        return f'{float(value):.{digits}f}'
    return str(value).replace('|', '\\|').replace('\n', ' ')


def _table(rows, fields, labels=None, digits=8):
    if isinstance(rows, pd.DataFrame):
        rows = rows.to_dict('records')
    rows = list(rows)
    labels = labels or fields
    if not rows:
        return '无对应行。\n'
    lines = ['| ' + ' | '.join(labels) + ' |', '| ' + ' | '.join('---' for _ in fields) + ' |']
    lines.extend('| ' + ' | '.join(_fmt(row.get(k), digits) for k in fields) + ' |' for row in rows)
    return '\n'.join(lines) + '\n'


def _link(descriptor):
    return '[' + Path(descriptor['path']).name + '](' + (c.ROOT / descriptor['path']).as_posix() + ')'


def _load(index, key):
    c.guard()
    c.require(key in index['tables'], 'report consumes an existing own diagnostic table: ' + key)
    return artifacts.load_frame(index['tables'][key])


def _equal_groups(frame, label):
    c.require(not frame.empty and set(frame.family) == {'P', 'G', 'D'}, label + ' families')
    c.require(frame.groupby('family').size().eq(20).all(), label + ' 20 equal policy groups per family')
    c.require(not frame.duplicated(['policy_group', 'family']).any(), label + ' unique group/family')


def _metrics(group_loss, group_f1):
    keys = ['comparison_view', 'policy_group', 'family', 'candidate_psi']
    f = group_f1[keys + [k for k in group_f1 if k not in keys and k not in group_loss]]
    joined = group_loss.merge(f, on=keys, validate='one_to_one', how='inner')
    c.require(len(joined) == len(group_loss), 'loss and full-six-class F1 groups align')
    result = []
    for (view, family, psi), part in joined.groupby(['comparison_view', 'family', 'candidate_psi'], sort=True):
        if view != 'candidate':
            continue
        c.require(len(part) == 20, 'each fixed candidate direction has 20 equal policy groups')
        row = dict(comparison_view=view, family=family, candidate_psi=int(psi), groups=20)
        for field in ('CE_before', 'CE_after', 'delta_CE', 'Brier_before', 'Brier_after', 'delta_Brier',
                      'F1_U_before', 'F1_U_after', 'delta_F1_U', 'F1_C_before', 'F1_C_after', 'delta_F1_C'):
            row[field] = float(part[field].mean())
        row.update(repaired=int(part.repaired.sum()), new_error=int(part.new_error.sum()),
                   WW_changed=int(part.WW_changed.sum()), role_query_events=int(part.rows.sum()))
        result.append(row)
    selected = joined[joined.comparison_view.eq('selected')].copy()
    _equal_groups(selected, 'selected metrics')
    selected_results = []
    for family, part in selected.groupby('family', sort=True):
        row = dict(family=family, groups=20)
        for field in ('CE_before', 'CE_after', 'delta_CE', 'Brier_before', 'Brier_after', 'delta_Brier',
                      'F1_U_before', 'F1_U_after', 'delta_F1_U', 'F1_C_before', 'F1_C_after', 'delta_F1_C'):
            row[field] = float(part[field].mean())
        row.update(repaired=int(part.repaired.sum()), new_error=int(part.new_error.sum()),
                   correct_before=int(part.correct_before.sum()), correct_after=int(part.correct_after.sum()),
                   WW_changed=int(part.WW_changed.sum()), role_query_events=int(part.rows.sum()),
                   selected_minus_one=int(part.candidate_psi.eq(-1).sum()),
                   selected_zero=int(part.candidate_psi.eq(0).sum()), selected_plus_one=int(part.candidate_psi.eq(1).sum()))
        selected_results.append(row)
    return pd.DataFrame(selected_results), pd.DataFrame(result), selected


def _state_summary(state):
    chosen = state[state.comparison_view.eq('selected') & state.aggregation.eq('policy_group')
                   & state.subset.eq('all')].copy()
    c.require(chosen.groupby(['family', 'loss', 'decision_state']).size().eq(20).all(),
              'selected four-grid retains all20 groups, including empty states')
    rows = []
    for (family, loss, decision_state), part in chosen.groupby(['family', 'loss', 'decision_state'], sort=True):
        mass = float(part.original_mass.mean())
        contribution = float(part.weighted_contribution.mean())
        rows.append(dict(family=family, loss=loss, decision_state=decision_state,
            role_query_events=int(part['count'].sum()), original_mass=mass,
            conditional_loss_change=contribution/mass if mass > 0 else None,
            weighted_contribution=contribution, gross_gain=float(part.gross_gain.mean()),
            gross_harm=float(part.gross_harm.mean()), absolute_change=float(part.absolute_change.mean()),
            exact_zero_changes=int(part.exact_zero_changes.sum()),
            tolerance_near_zero_changes=int(part.tolerance_near_zero_changes.sum())))
    value = pd.DataFrame(rows)
    for (family, loss), part in value.groupby(['family', 'loss'], sort=False):
        for field in ('gross_gain', 'gross_harm', 'absolute_change'):
            total = float(part[field].sum())
            value.loc[part.index, field + '_share'] = part[field]/total if total > 0 else np.nan
    return value


def _conditional_summary(conditional):
    part = conditional[conditional.comparison_view.eq('selected') & conditional.aggregation.eq('policy_group')]
    rows = []
    for (family, loss, subset), sub in part.groupby(['family', 'loss', 'subset'], sort=True):
        c.require(len(sub) == 20, 'C/U original-risk decomposition 20 equal groups')
        rows.append(dict(family=family, loss=loss, subset=subset,
            conditional_loss_before=float(sub.loss_before.mean()), conditional_loss_after=float(sub.loss_after.mean()),
            conditional_loss_change=float(sub.loss_change.mean()),
            original_mass=float(sub.original_mass.mean()),
            weighted_contribution=float(sub.weighted_contribution.mean()), role_query_events=int(sub.rows.sum())))
    return pd.DataFrame(rows)


def _business(transitions, labels):
    frame = transitions[transitions.comparison_view.eq('selected')]
    rows = []
    for (family, truth), part in frame.groupby(['family', 'true_class'], sort=True):
        counts = part.groupby('decision_state')['count'].sum().to_dict()
        rows.append(dict(family=family, label=labels[int(truth)], true_class=int(truth),
            role_query_events=int(part['count'].sum()), CC=int(counts.get('CC', 0)), RC=int(counts.get('RC', 0)),
            NE=int(counts.get('NE', 0)), WW=int(counts.get('WW', 0)),
            WW_changed=int(part.loc[part.decision_state.eq('WW') & part.prediction_before.ne(part.prediction_after), 'count'].sum())))
    return rows


def _ranking_rows(ranking):
    rows = []
    for family, value in sorted(ranking.get('families', {}).items()):
        details = value.get('group_rows', [])
        rows.append(dict(family=family,
            potential_positive=value.get('potential_F1_U_gain_positive_groups', sum(float(r.get('potential_F1_U_gain', 0)) > 1e-12 for r in details)),
            all_equal=value.get('all_three_candidate_F1_U_equal_groups'),
            CE_selected_F1_positive=value.get('CE_selected_F1_U_change_positive_groups'),
            CE_selected_F1_zero=value.get('CE_selected_F1_U_change_zero_groups'),
            CE_selected_F1_negative=value.get('CE_selected_F1_U_change_negative_groups'),
            CE_selected_not_best=value.get('CE_selected_not_in_F1_best_set_groups'),
            mean_potential_gain=float(np.mean([r['potential_F1_U_gain'] for r in details])) if details else None,
            mean_CE_selected_F1_change=float(np.mean([r['CE_selected_F1_U_change'] for r in details])) if details else None))
    return rows


def build(index, cfg, selection, ranking, timing, qualification):
    """Write own summary and detailed Chinese report; return their paths.

    Inputs ``selection`` and ``ranking`` are the caller-authenticated frozen
    source-only JSON projections. Only MUD1 descriptors in ``index`` are read.
    All descriptive loss/F1 averages below weight the20 policy groups equally.
    """
    c.require(index['input_projection']['rows'] == 25920 and index['candidates']['rows'] == 17280
              and index['selected']['rows'] == 8640, 'full diagnostic denominator before final report')
    group_loss = _load(index, 'loss-group_loss')
    state = _load(index, 'loss-state_contributions')
    conditional = _load(index, 'loss-conditional_loss')
    group_f1 = _load(index, 'competition-group_F1')
    cu = _load(index, 'competition-CU_competition')
    margins = _load(index, 'competition-margin_summary')
    transitions = _load(index, 'competition-transition_counts')
    selected_metrics, candidate_metrics, selected_groups = _metrics(group_loss, group_f1)
    states = _state_summary(state)
    subsets = _conditional_summary(conditional)
    selected_cu = cu[cu.comparison_view.eq('selected')].copy()
    _equal_groups(selected_cu, 'selected C/U competition')
    cu_rows = []
    for family, part in selected_cu.groupby('family', sort=True):
        row = dict(family=family, groups=20, role_query_events=int(part.rows.sum()))
        for field in ('C_to_U_before', 'C_to_U_after', 'U_to_C_before', 'U_to_C_after',
                      'U_internal_wrong_before', 'U_internal_wrong_after',
                      'C_internal_wrong_before', 'C_internal_wrong_after',
                      'U_correct_before', 'U_correct_after', 'C_correct_before', 'C_correct_after'):
            row[field] = int(part[field].sum())
        cu_rows.append(row)
    margin_rows = []
    for (family, is_u, state_name), part in margins[margins.comparison_view.eq('selected')].groupby(
            ['family', 'is_U', 'decision_state'], sort=True):
        total = int(part['count'].sum())
        row = dict(family=family, subset='U' if is_u else 'C', decision_state=state_name, role_query_events=total)
        for field in ('dynamic_margin_before', 'dynamic_margin_after', 'delta_dynamic_margin',
                      'fixed_margin_before', 'fixed_margin_after', 'delta_fixed_margin'):
            row[field] = float((part[field].fillna(0.) * part['count']).sum()/total) if total else None
        if 'competitor_changed' in part:
            row['competitor_changed'] = int(part.competitor_changed.sum())
        margin_rows.append(row)
    mapping = []
    task_frame = pd.DataFrame(cfg['source_tasks'])
    for excluded, part in task_frame.groupby('excluded_deployment', sort=True):
        mapping.append(dict(role_target=excluded, query_deployment=', '.join(sorted(part.query_deployment.unique())),
                            source_tasks=len(part), policy_groups=part.outer.nunique()))
    labels = cfg['labels']
    business_rows = _business(transitions, labels)
    rank_rows = _ranking_rows(ranking)
    detail = selected_groups.merge(selected_cu.drop(columns=[x for x in ('rows', 'distinct_visits', 'distinct_contents')
                                                               if x in selected_cu]),
        on=['comparison_view', 'policy_group', 'family', 'candidate_psi'], validate='one_to_one', suffixes=('', '_CU'))
    # D4's60-row policy mechanism table retains the original policy and the
    # already registered ranking description. No candidate is reselected.
    prior = {(row['policy_group'], family): row
             for family, item in ranking.get('families', {}).items()
             for row in item.get('group_rows', [])}
    mechanism = detail.copy()
    selected_state = state[state.comparison_view.eq('selected') & state.aggregation.eq('policy_group')
                           & state.subset.eq('all')]
    for row_index, row in mechanism.iterrows():
        c.require(int(row.candidate_psi) == int(selection['choices'][row.policy_group][row.family]),
                  'D4 uses unchanged frozen choice')
        state_part = selected_state[selected_state.policy_group.eq(row.policy_group)
                                    & selected_state.family.eq(row.family)]
        for _, contribution in state_part.iterrows():
            prefix = contribution['loss'] + '_' + contribution['decision_state'] + '_'
            for field in ('weighted_contribution', 'gross_gain', 'gross_harm', 'absolute_change'):
                mechanism.loc[row_index, prefix + field] = float(contribution[field])
            mechanism.loc[row_index, prefix + 'count'] = int(contribution['count'])
        old = prior.get((row.policy_group, row.family))
        c.require(old is not None, 'existing source-ranking group/family description')
        c.require(int(old['selected_psi']) == int(row.candidate_psi), 'prior ranking describes the same selected policy')
        for field in ('CE_selected_F1_U_change', 'CE_uniform_to_selected_reduction_nats',
                      'potential_F1_U_gain', 'CE_selected_to_best_F1_U_gap', 'CE_selected_is_F1_best',
                      'all_candidate_F1_U_equal'):
            mechanism.loc[row_index, 'prior_' + field] = old.get(field)
        for field in ('F1_best_direction_set', 'candidate_development_CE_nats',
                      'candidate_development_F1_U', 'candidate_development_F1_C'):
            mechanism.loc[row_index, 'prior_' + field + '_json'] = json.dumps(c.clean(old.get(field)),
                ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    mechanism = mechanism.sort_values(['policy_group', 'family']).reset_index(drop=True)
    c.require(len(mechanism) == 60, 'complete60 group/family D4 mechanism rows')
    mechanism_descriptor = artifacts.save_frame(c.OUT/'diagnostic'/'selection-mechanism-summary.parquet',
                                                 mechanism, csv=True)
    summary = dict(passed=True, experiment='MUD1', source_only=True,
        input_rows=25920, source_tasks=120, policy_groups=20, families=3,
        nonzero_endpoint_comparisons=720, candidate_comparison_rows=17280,
        selected_scope_family_units=360, selected_comparison_rows=8640,
        selected_uniform_scope_family_units=30, selected_uniform_zero_rows=720,
        unique_META_contents=18, unique_META_visits=288,
        aggregate_rule='20_policy_groups_equal; pool_two_inner_full6_CM_per_mask_then_equal_three_masks',
        selected_metrics=selected_metrics.to_dict('records'), candidate_metrics=candidate_metrics.to_dict('records'),
        decision_state_contributions=states.to_dict('records'), conditional_C_U_loss=subsets.to_dict('records'),
        C_U_competition=cu_rows, business_decision_states=business_rows,
        margin_by_state=margin_rows, source_role_query_mapping=mapping,
        selection_mechanism_table=mechanism_descriptor,
        frozen_prior_ranking_summary=rank_rows, timing=c.clean(timing), qualification=c.clean(qualification),
        META_is_development_only=True, causal_training_parent_utility_estimated=False,
        F1_state_additivity_claimed=False, new_training=0, new_generation=0, new_inference=0,
        H_reads=0, bootstrap=0, policy_reselection=False, old_results_modified=False)
    # The writer only creates new own-namespace report artifacts.
    summary_path = c.OUT / 'summary.json'
    report_path = c.DOC / 'complete-diagnostic-report.md'
    c.immutable(summary_path, summary)
    s = []
    s.append('# MUD1：源内材料效用的决策位置分解——完整诊断报告\n')
    s.append('日期：2026-10-31。本文仅报告冻结META预测上的解释性诊断；没有新增训练、生成、模型推理、政策选择或H评价。\n')
    s.append('## 1. 研究问题与本轮完成内容\n')
    s.append('本轮检验MUR1材料权重政策带来的开发CE变化，落在保持正确、修复错误、新增错误、保持错误中的哪些位置，以及它怎样改变完整六类C/U竞争。比较对象是整体父访问权重政策的有限改变；本轮不估计某一条生成训练父访问的因果效用。\n')
    s.append(_table(selected_metrics, ['family', 'CE_before', 'CE_after', 'delta_CE', 'Brier_before', 'Brier_after',
        'delta_Brier', 'F1_U_before', 'F1_U_after', 'delta_F1_U', 'repaired', 'new_error', 'WW_changed'],
        ['家族', '均匀CE', '选后CE', 'ΔCE', '均匀Brier', '选后Brier', 'ΔBrier', '均匀F1_U', '选后F1_U', 'ΔF1_U', '修复', '新增错误', 'WW换类']))
    s.append('表中损失和F1为20个政策组等权描述；计数是重复角色查询事件，不是新增独立访问。Δ损失为候选减均匀，负值改善；F1使用0—1单位，乘100后为百分点变化。\n')
    s.append('## 2. 固定背景、材料与对照\n')
    s.append('上游MUR1固定167维访问表示、CC1原生成器、原P/G材料、small槽位、t=4与原正则。MUD1消费其已封存评分，三家族为P真实对应效用、G组级对应效用、D普通真实post难度。每家族方向ψ∈{−1,0,+1}均已充分拟合。均匀方向ψ=0是同scope、同家族的原参考。\n')
    s.append('P/G效用分数是冻结S参照对生成材料与同父真实源post的分类损失差；D使用普通真实源post困难度。它们是参考相关的困难分数，尚不能直接称为最优化意义上的材料效用。原政策只在合法源内选择，实际目标U训练两侧始终禁用。\n')
    s.append('## 3. 数据、数量与依赖边界\n')
    s.append(_table([dict(item='原META评分', count='120×3×3×24＝25920'),
        dict(item='非零对uniform端点', count='120×3×2＝720'),
        dict(item='非零比较行', count=17280), dict(item='组×家族选择单元', count=60),
        dict(item='完整选后scope×家族端点', count=360), dict(item='完整选后变化行', count=8640),
        dict(item='选0端点／精确零变化行', count='30／720'),
        dict(item='META不同内容／不同访问', count='18／288')], ['item', 'count'], ['对象', '数量']))
    s.append('每个政策组由三mask×两个inner组成：六个作用域、12个query内容、48次不同访问。相同query会在mask、家族、候选中反复出现。17280候选变化行与8640选后行重叠，不能相加成独立样本；不同状态的独立内容覆盖也可能重叠。\n')
    s.append('先导使用f0全部24任务，5184输入行、3456候选比较、1728选后变化；通过工程验收后仅补其余96任务，核验复用已封存先导。\n')
    s.append('## 4. 角色组织与真实query部署\n')
    s.append(_table(mapping, ['role_target', 'query_deployment', 'source_tasks', 'policy_groups'],
                    ['实际排除目标／角色组织', 'query真实伪目标部署', '任务数', '政策组数']))
    s.append('role_target／excluded_deployment是组织合法政策学习的实际排除目标，不是本轮query的真实部署。报告保留两者，不能把例如SS角色组的开发分数直接称作SS测试成绩。\n')
    s.append('## 5. 认证、权限与实施步骤\n')
    s.append('D0从已固定SHA的MUR1完成根选择source分支，仅登记META评分表、政策和既有源内排名诊断；祖先JSON中的H路径字符串不授予读取能力。评分文件先做字节SHA认证，再投影登记45列并按作用域过滤；投影与原48列内容签名分别记账。没有加载原query包、模型、核、NATIVE或PCAP。\n')
    s.append('D1按scope×family×visit严格连接候选与ψ=0；D2生成四格proper-loss贡献；D3重建完整六类竞争与margin；D4仅解释既有选中与未选中方向；D5在独立进程核验新派生表、计数、损失加回和封存。数据、标签、质量与原结果未回写。\n')
    s.append('工程验收检查来源、权限、唯一配对、六类各4访问、分组闭合、算术与恢复能力，不设置业务增益放行门。CE=−logp_y；Brier为六类平方误差之和，不除以6。原评分重放绝对误差门为1e−10，损失加回门为1e−12+1e−10×max(|R候选|,|R均匀|)。\n')
    s.append('## 6. 四格定义与原质量\n')
    s.append('CC为正确→正确；RC为错误→正确；NE为正确→错误；WW为错误→错误。WW是否更换错误类别另记。允许修复但CE上升、新增错误但CE下降，二者均完整保留。\n')
    s.append('scope每行原质量1/24；政策组三mask×两inner合并后每行1/144。状态贡献是原质量乘损失差之和，空状态贡献为0、条件均值为NA。总体汇总再对20政策组等权。\n')
    s.append(_table(states[states.loss.eq('CE')], ['family', 'decision_state', 'role_query_events', 'original_mass',
        'conditional_loss_change', 'weighted_contribution', 'gross_gain', 'gross_harm', 'absolute_change'],
        ['家族', '状态', '事件数', '原质量', '状态内ΔCE均值', '加权ΔCE贡献', 'gross改善', 'gross损害', '绝对变化']))
    s.append('加回恒等式：四格贡献之和=选后风险−均匀风险。gross改善=max(−Δ损失,0)的原质量和，gross损害=max(Δ损失,0)的原质量和；净变化=损害−改善。没有使用“状态贡献／净ΔCE”百分比，避免相互抵消时比例失真。\n')
    s.append('## 7. Brier四格与正负抵消\n')
    s.append(_table(states[states.loss.eq('Brier')], ['family', 'decision_state', 'role_query_events', 'original_mass',
        'conditional_loss_change', 'weighted_contribution', 'gross_gain', 'gross_harm', 'absolute_change'],
        ['家族', '状态', '事件数', '原质量', '状态内ΔBrier均值', '加权贡献', 'gross改善', 'gross损害', '绝对变化']))
    s.append('保持正确上的概率改善可以具有proper-loss意义；保持错误上的CE下降也可以提高真实类概率。它们均不自动等于修复分类错误，反之也不能被统称无用。\n')
    s.append('## 8. C/U的条件损失与完整风险\n')
    s.append(_table(subsets, ['family', 'loss', 'subset', 'role_query_events', 'original_mass', 'conditional_loss_before',
        'conditional_loss_after', 'conditional_loss_change', 'weighted_contribution'],
        ['家族', '损失', '子集', '事件数', '原质量', '均匀条件风险', '选后条件风险', '条件变化', '完整风险贡献']))
    s.append('U有2类、每scope8行；C有4类、每scope16行。因此完整六类ΔCE=ΔCE_U/3+2ΔCE_C/3，Brier同样。不能用C/U各1/2平均，也不能将两个重新归一化的条件均值直接相加。\n')
    s.append('## 9. 完整六类竞争、修复与新增\n')
    s.append(_table(cu_rows, ['family', 'U_correct_before', 'U_correct_after', 'C_correct_before', 'C_correct_after',
        'C_to_U_before', 'C_to_U_after', 'U_to_C_before', 'U_to_C_after',
        'U_internal_wrong_before', 'U_internal_wrong_after'],
        ['家族', '原U正确', '新U正确', '原C正确', '新C正确', '原C→U误报', '新C→U误报', '原U→C', '新U→C', '原U内错误', '新U内错误']))
    s.append('以上为完整角色事件数。C→U误报消失可提高U precision，即使新的C预测仍然错误。准确率变化满足(修复数−新增错误数)/原行数；F1没有这样的状态可加性。\n')
    s.append(_table(business_rows, ['family', 'label', 'role_query_events', 'CC', 'RC', 'NE', 'WW', 'WW_changed'],
                    ['家族', '真实业务', '角色事件', 'CC', '修复', '新增', 'WW', 'WW换类']))
    s.append('## 10. F1口径与组间明细\n')
    s.append('每mask先合并两个inner的完整6×6混淆矩阵，再计算完整六类precision/recall中的U两类与C四类宏F1，最后三mask等权。没有删去C行计算简化U分类，也没有把四格ΔF1相加或分摊贡献比例。下表F1差是每政策组既定有限候选的描述，不是独立检验。\n')
    detail = detail.sort_values(['policy_group', 'family'])
    s.append(_table(detail, ['policy_group', 'family', 'query_deployment', 'candidate_psi', 'delta_CE', 'delta_Brier',
        'delta_F1_U', 'delta_F1_C', 'repaired', 'new_error', 'WW_changed', 'delta_C_to_U', 'delta_U_to_C'],
        ['政策组', '家族', 'query部署', '原选ψ', 'ΔCE', 'ΔBrier', 'ΔF1_U', 'ΔF1_C', '修复', '新增', 'WW换类', 'ΔC→U', 'ΔU→C']))
    s.append('## 11. 动态与固定竞争类margin\n')
    s.append('动态真类margin采用每个端点各自最大的错误竞争类。固定竞争类margin则先从均匀端点选择最强非真类j0，在前后两个端点都对同一个j0比较。两者分开保存，避免竞争类切换被误解释成同一边界的纯位移。并列沿原argmax第一索引规则，不按margin>0替代预测重放。\n')
    s.append(_table(margin_rows, ['family', 'subset', 'decision_state', 'role_query_events', 'dynamic_margin_before',
        'dynamic_margin_after', 'delta_dynamic_margin', 'fixed_margin_before', 'fixed_margin_after', 'delta_fixed_margin'],
        ['家族', '子集', '状态', '事件', '原动态margin', '新动态margin', '动态变化', '原固定margin', '新固定margin', '固定变化']))
    s.append('均值按该状态实际事件数加权；空状态为NA。这里没有新增高低置信阈值、margin区间搜索或选择最有利的竞争类。\n')
    s.append('## 12. 所有非零方向与选0政策\n')
    s.append(_table(candidate_metrics, ['family', 'candidate_psi', 'CE_before', 'CE_after', 'delta_CE', 'delta_Brier',
        'delta_F1_U', 'delta_F1_C', 'repaired', 'new_error', 'WW_changed'],
        ['家族', '候选ψ', '均匀CE', '候选CE', 'ΔCE', 'ΔBrier', 'ΔF1_U', 'ΔF1_C', '修复', '新增', 'WW换类']))
    s.append(_table(selected_metrics, ['family', 'selected_minus_one', 'selected_zero', 'selected_plus_one'],
                    ['家族', '选−1组', '选0组', '选+1组']))
    s.append('G有3组、D有2组选0；它们对应30个scope×family、720行精确零变化，完整保留在8640选后分母中。非零选后7920行与720自比较组成完整政策视图。选0不要求新训练，也不被静默删除。\n')
    s.append('## 13. 既有排名诊断的复用\n')
    s.append(_table(rank_rows, ['family', 'potential_positive', 'all_equal', 'CE_selected_F1_positive', 'CE_selected_F1_zero',
        'CE_selected_F1_negative', 'CE_selected_not_best', 'mean_potential_gain', 'mean_CE_selected_F1_change'],
        ['家族', '库内F1潜在正组', '三候选F1全同组', 'CE选后F1正组', '零组', '负组', 'CE选择非F1最优组', '开发oracle潜在均值', 'CE选后F1变化均值']))
    s.append('此表直接复用已封存源内排名诊断，不新运行oracle搜索。开发oracle是在同一开发集上描述有限候选库可达到的最好分数，不是可部署政策、独立成功证据或H重新选择。\n')
    s.append('D4完整60行机制连接表：[' + Path(mechanism_descriptor['csv_path']).name + ']('
        + (c.ROOT/mechanism_descriptor['csv_path']).as_posix()
        + ')；包含原选ψ、CE/Brier、四格加权贡献、修复／新增、C/U竞争、F1和原排名字段。\n')
    s.append('## 14. 工程、计时与预算\n')
    s.append('本轮采用Pytorch312现有NumPy/pandas/Arrow执行CPU冻结表运算，无新增依赖。没有训练或分类推理，故不再重复CUDA、LR、Hessian或隐式梯度验收。授权独立累计1小时，包含实现、先导、全量与收尾；先导局部10分钟计入总额，累计预留最后2分钟收尾。\n')
    s.append('实际计时（秒）及资格凭据：\n\n```json\n' + json.dumps(c.clean(dict(timing=timing, qualification=qualification)),
        ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n```\n')
    s.append('## 15. 结果的解释层级\n')
    s.append('本轮能够定位同一开发候选的CE/Brier变化发生在何种决策状态、C/U竞争和margin位置；能够验证修复与新增的抵消，以及保留全部选0政策后的实际分母。所有结果仍条件于既有有限候选与固定充分训练模型。\n')
    s.append('不能由本诊断推断某条训练父访问的因果贡献、最优父权重政策、未见部署收益、外部验证、鲁棒性或新的H分类增量。两个非零方向和选择组都共享有限内容，不产生额外独立重复。没有bootstrap、显著性检验、等效性检验或H重选。\n')
    s.append('若损失改善主要来自原本正确访问的概率变化，应如实保留其概率用途，同时收紧分类修复解释；若既有候选确有修复而被CE排序错过，只能提出另行登记的同库选择敏感性。若作用取决于具体竞争类，标量困难差尚不足以直接代表任务效用。本轮不自动授权新训练、KL网格或扩大权重幅度。\n')
    s.append('## 16. 可复核产物\n')
    s.append('以下均为本次MUD1自有命名空间的已认证派生表；原始MUR1参数、H预测和报告未被本报告打开。\n')
    for key, desc in sorted(index['tables'].items()):
        s.append('- `' + key + '`：' + _link(desc) + '，' + str(desc['rows']) + '行。\n')
    s.append('\n机器可读汇总：[' + summary_path.name + '](' + summary_path.as_posix() + ')。完整输入authority、访问日志、预算、代码快照和独立核验由本次运行完成凭据绑定。\n')
    c.atomic(report_path, ('\n'.join(s)).encode('utf-8'))
    return dict(report_path=report_path, summary_path=summary_path, summary=summary,
                additional_paths=[c.ROOT/mechanism_descriptor['path'], c.ROOT/mechanism_descriptor['csv_path']],
                consumed_own_tables=7, H_reads=0, new_training=0, new_inference=0)
