"""MUR1 detailed report from passed, sealed aggregate statistics only.

No feature/model/query reader is exposed. The report reads only direct
CSV/JSON members of the supplied statistics receipt, never raw predictions,
held pre/post packages or tensors.
"""
from __future__ import annotations

import json
from pathlib import Path
import pandas as pd
import common as c


ARMS = ('P00', 'P10', 'P01', 'P11', 'G00', 'G11', 'PD11', 'PS11', 'S4')
DESCRIPTIONS = {
    'P00': '原均匀P，无KL；旧L-P-4精确参照',
    'P10': '已选P父效用权重，无KL',
    'P01': '均匀P，参考KL',
    'P11': '同P10父权重＋参考KL；预登记主候选',
    'G00': '原均匀G，无KL',
    'G11': 'G自有生成材料／同预算政策＋同一S参考KL',
    'PD11': '真实source-post参考难度权重＋KL',
    'PS11': 'P11父倍数的预登记非自内容循环置换＋KL',
    'S4': '同作用域、同资源、t=4纯post监督参照',
}
QUESTIONS = {
    'H1': 'P10−P00：无KL时，材料使用政策是否有增量',
    'H2': 'P01−P00：均匀材料时，参考KL是否有增量',
    'H3': '(P11−P10)−(P01−P00)：权重×KL交互',
    'H4': 'P11−P00：联合程序是否超过旧L-P-4',
    'H5': 'P11−S4：是否超过公平纯post参照',
    'H6': 'P11−G11：是否超过同机制Group控制',
    'H7': 'P11−PD11：是否超过普通post难度控制',
    'H8': 'P11−PS11：是否依赖条件分配，而非仅权重集合',
}


def _scalar(value):
    if isinstance(value, float):
        return f'{value:.8g}'
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(c.clean(value), ensure_ascii=False, sort_keys=True)
    return str(value)


def _escape(value):
    return _scalar(value).replace('|', '\\|').replace('\n', ' ')


def _number(value, factor=1., places=6):
    if value is None or pd.isna(value):
        return 'NA'
    return f'{float(value)*factor:.{places}f}'


def _table(rows, columns):
    if isinstance(rows, pd.DataFrame):
        rows = rows.to_dict('records')
    rows = list(rows)
    if not rows:
        return ['未提供该项封存派生表。', '']
    output = ['| ' + ' | '.join(title for key, title in columns) + ' |',
              '| ' + ' | '.join('---' for _ in columns) + ' |']
    for row in rows:
        output.append('| ' + ' | '.join(_escape(row.get(key, 'NA')) for key, title in columns) + ' |')
    return output + ['']


class _Derived:
    def __init__(self, receipt):
        self.receipt = receipt
        self.files = receipt.get('files', {})

    def csv(self, name):
        matches = [key for key in self.files
                   if key.endswith('/full/statistics/' + name + '.csv')]
        if not matches:
            return pd.DataFrame()
        c.require(len(matches) == 1, 'unique sealed report CSV ' + name)
        path = c.checked(c.ROOT / matches[0], self.files[matches[0]],
                         'sealed MUR1 derived report table; no held input')
        return pd.read_csv(path)


def _selection(selection):
    selected = selection.get('choices', selection) if isinstance(selection, dict) else {}
    rows = []
    for group, policies in sorted(selected.items()):
        if isinstance(policies, dict) and all(key in policies for key in ('P', 'G', 'D')):
            fold, target = group.split('/', 1)
            rows.append(dict(outer_fold=fold, actual_target=target,
                             P=policies['P'], G=policies['G'], D=policies['D']))
    return rows


def _metrics(rows):
    output = []
    for row in rows:
        value = dict(row)
        for key in ('F1_U', 'F1_C', 'F1_all', 'accuracy_U', 'accuracy_C'):
            value[key] = _number(row.get(key), 100, 5)
        for key in ('CE_U', 'CE_C', 'Brier_U', 'Brier_C'):
            value[key] = _number(row.get(key), 1, 6)
        output.append(value)
    return output


def _finding(row):
    if row['lower'] > 0:
        return '校正区间严格为正'
    if row['upper'] < 0:
        return '校正区间严格为负'
    return '校正区间跨零，增量不确定'


def build(summary, cfg, statistics_result, selection, timing, gpu):
    """Write the detailed Chinese report; return its absolute Path."""
    c.require(statistics_result.get('passed') is True, 'accepted statistics before results report')
    c.require(len(statistics_result.get('overall', [])) == 9
              and len(statistics_result.get('primary_comparisons', [])) == 8,
              'complete nine-arm/eight-contrast report inputs')
    derived = _Derived(statistics_result)
    deployment = derived.csv('deployment-metrics')
    business = derived.csv('business-metrics')
    masks = derived.csv('mask-metrics')
    costs = derived.csv('C-cost')
    flips = derived.csv('error-flip-summary')
    flip_deployment = derived.csv('error-flip-deployment')
    flip_business = derived.csv('error-flip-business')
    counts = derived.csv('global-event-counts')
    qualities = derived.csv('confidence-and-margins-summary')
    matrices = derived.csv('confusion-matrices')
    primary = statistics_result['primary_comparisons']
    prim_by = {row['name']: row for row in primary}
    rows = [
        '# MUR1：材料任务效用与参考KL完整实验报告', '',
        '本报告区分源内META政策开发与完整外层H评价。源内query用于有限选参，'
        '不是新的独立成功证据；正式八项家族仅属于完整H。', '',
        '## 1. 研究问题与固定平台', '',
        '在原L-P-4的六类风险、native生成位置及small生成质量固定时，检验父访问'
        '软权重、StrongPost参考KL及二者交互。CC1生成器、M8、167维表示和旧结果均保持。'
        '这轮不搜索风险背景、生成剂量、均值位置或更大分类器。', '',
        '最终推理仍为167维post到六类LR；政策、真实pre和S参考不进入测试接口。'
        '重加权改变已有训练材料的使用质量，KL约束吸收方式，二者都不创造新的测试观测。', '',
        '## 2. 数据与隔离', '',
        '| 项目 | META开发 | 外层H评价 |', '|---|---:|---:|',
        '| 任务／角色 | 120 | 60＝5折×4目标部署×3遮蔽组 |',
        '| 每scope真实source访问 | 144，两源部署 | 288，三源部署 |',
        '| 合法目标C访问 | 48 | 64 |',
        '| 每scope内容外post | 24：U8/C16 | 24：U8/C16 |',
        '| 全部不同评价内容／访问 | 18／288，作为政策开发 | 30／480 |',
        '| 逻辑候选／端点 | 1080 | 540 |',
        '| 逻辑预测 | 25920 | 12960 |', '',
        '六类为Bing搜索、MDN文档、GitHub仓库、Wikipedia文章、YouTube搜索、YouTube播放。'
        '分类单位是完整父访问；同内容所有部署、重复、两侧、flow与M8整体划分。'
        '外层每臂1440条角色事件包括U480/C960，它们对应480次不同访问，不能作为1440个独立样本。', '',
        '政策按(outer fold,实际排除目标部署)分为20组，各组仅用自己的六个META任务：'
        '三个mask×两个inner。同一组的P/G/D方向各自选择，应用于该外层组的三个遮蔽角色；'
        '不跨mask池化目标C，也不将全部120任务拟合成一个全局政策。', '',
        'META模型封存→META-post推理→META预测封存→META标签选择；随后全部政策和'
        'outer模型封存→全部H-post预测封存→H标签评分。实际H-pre、source-query-pre及'
        '实际目标U训练数值始终禁止。', '',
        '## 3. 完整风险、模型与参数', '',
        '| 类内质量 | source-post X | plain CORAL A | target-C T | native M8 N |',
        '|---|---:|---:|---:|---:|',
        '| C四类 | 1/4 | 9/40 | 1/2 | 1/40 |',
        '| U两类 | 1/2 | 9/20 | 0 | 1/20 |', '',
        '每类质量1/6、总质量1、全局生成质量1/30。source风险1488行，outer风险2944行，'
        '保留原X/A/N/T顺序及浮点质量；不重新除以行数、父数或M8。', '',
        '模型为167→6多项LR，存储1008个W/b参数。t=4，原W的L2系数0.0025，'
        'bias不惩罚。CUDA float64，零初始化，可逆预条件化，最多1024次LBFGS更新及'
        '32次Newton收尾，max_iter4000/max_eval20000。原坐标最大梯度≤1e−5，'
        '独立目标与梯度重放误差各<1e−10。', '',
        '### 3.1 有界父访问权重', '',
        'P/G分数为同一冻结S-4对本父M8的平均CE减去对同父真实source-post的CE；'
        'D控制仅用后一项真实post难度。该分数是参考生成困难差，不预先认定为真实效用。', '',
        r'在业务×源部署内，以原父质量计算$z_i$；$psi\in\{-1,0,1\}$，'
        r'$u_i=\tanh(\psi z_i)$，$w_i=1+0.5(u_i-\bar u)/(1+|\bar u|)$。', '',
        '最终倍数在[0.5,1.5]内，单元原生成质量严格守恒；同父八视图共享倍数。'
        'ψ=0精确复用原mass及旧模型。候选只在τ=0下以合法META完整六类等权CE选择，'
        '并列规则固定偏好0、−1、+1。P10与P11使用完全相同的已选倍数。', '',
        '### 3.2 同一纯post参考保护', '',
        r'$J=\sum_i\mu_i CE_i+\tau\sum_i\nu_i KL(p_S(\cdot|x_i)\|p_\theta(\cdot|x_i))'
        r'+0.0025\|W\|_F^2$，$\tau\in\{0,0.05\}$。', '',
        'protect仅包括真实X与T，排除CORAL和生成N；每业务保护质量1/6。U仅source，'
        'C的source:target质量为1:2。P/G使用同作用域同一个S-4、同一保护集。'
        '折叠软目标时数据质量为1+τ，不能再次归一化；原式重放保留教师熵常数。', '',
        '### 3.3 九臂矩阵', '',
    ]
    rows += _table([dict(arm=arm, definition=DESCRIPTIONS[arm]) for arm in ARMS],
                   [('arm', '规则'), ('definition', '含义')])
    rows += [
        'PS11只置换新增父倍数，固定业务×源部署单元、权重集合、质量及M8整体。'
        '采用预登记非自内容循环并对齐repetition；不声称整个管线完全没有配对。', '',
        '## 4. 实际执行与封存', '',
        '1. 从封存RFD1完成链认证180训练作用域及P00/G00/S4，继承原native缓存与数值源码。',
        '2. P0—P2先导完成24作用域、204逻辑端点与132个自有LR的工程／数值核验；保留旧停止。',
        '3. 仅补未完成META候选，认证复用兼容端点，封存后预测和评分META，冻结20组P/G/D政策。',
        '4. 按已选政策拟合全部60角色九臂，ψ=0退化与兼容工程点走精确别名。',
        '5. 全部outer模型及政策封存后，仅用真实H-post前向；全部预测封存后评分。',
        '6. 完整六类混淆矩阵、八项共享内容bootstrap及独立NumPy重放；最终报告与接口单独封存。', '',
        '### 实际计数与执行摘要', '',
    ]
    simple_summary = [dict(field=key, value=value) for key, value in summary.items()
                      if not isinstance(value, (dict, list, tuple))]
    rows += _table(simple_summary, [('field', '字段'), ('value', '值')])
    rows += ['## 5. META政策选择：仅开发诊断', '',
             '下表是合法训练范围内的选择结果，不是在H上选最优，也不是选后source确认性检验。', '']
    chosen = _selection(selection)
    rows += _table(chosen, [('outer_fold', '外折'), ('actual_target', '实际目标'),
                            ('P', 'P方向'), ('G', 'G方向'), ('D', '普通难度方向')])
    if chosen:
        frequency = [dict(family=family, psi=psi,
                          count=sum(int(row[family]) == psi for row in chosen))
                     for family in ('P', 'G', 'D') for psi in (-1, 0, 1)]
        rows += _table(frequency, [('family', '家族'), ('psi', 'ψ'), ('count', '20组中数量')])
    rows += [
        '## 6. 完整H九臂结果', '',
        'F1与准确率单位为%；CE使用自然对数，Brier为六类平方误差之和。'
        '主估计先在部署×mask内合并五折完整六类混淆矩阵，再对十二单元等权；'
        'C→U误报继续参与U precision，不能只保留U行或作二分类。', '',
    ]
    rows += _table(_metrics(statistics_result['overall']),
                   [('arm', '规则'), ('F1_U', 'U F1%'), ('F1_C', 'C F1%'),
                    ('F1_all', '六类F1%'), ('accuracy_U', 'U准确率%'), ('accuracy_C', 'C准确率%'),
                    ('CE_U', 'U CE'), ('CE_C', 'C CE'), ('Brier_U', 'U Brier'), ('Brier_C', 'C Brier')])
    rows += ['## 7. 八项正式比较与交互', '',
             '10000次业务分层共享全局内容簇bootstrap，seed2026103101，每业务五内容。'
             '八项Bonferroni家族单项覆盖率99.375%，双侧尾概率0.003125。'
             'H3直接在同一重采样中作差中差，不能拼接四个区间。单位：百分点。', '']
    comparisons = [dict(question=QUESTIONS.get(row['name'], row['name']),
                        estimate=_number(row['estimate'], 100), lower=_number(row['lower'], 100),
                        upper=_number(row['upper'], 100), finding=_finding(row)) for row in primary]
    rows += _table(comparisons, [('question', '问题'), ('estimate', '点差pp'),
                                ('lower', '下界pp'), ('upper', '上界pp'), ('finding', '判断')])
    rows += ['## 8. 分部署、业务与遮蔽组', '', '### 8.1 分部署', '']
    rows += _table(_metrics(deployment.to_dict('records')),
                   [('arm', '规则'), ('query_deployment', '实际H部署'), ('F1_U', 'U F1%'),
                    ('F1_C', 'C F1%'), ('CE_U', 'U CE'), ('CE_C', 'C CE'), ('Brier_U', 'U Brier')])
    rows += ['各规则最差部署：', '']
    worst = [dict(row, F1_U=_number(row['F1_U'], 100))
             for row in statistics_result.get('worst_deployment', [])]
    rows += _table(worst, [('arm', '规则'), ('query_deployment', '最差部署'), ('F1_U', 'U F1%')])
    rows += ['### 8.2 逐业务（由完整六类竞争得到）', '']
    br = business.to_dict('records')
    for row in br:
        for name in ('F1', 'accuracy'):
            row[name] = _number(row[name], 100)
    rows += _table(br, [('arm', '规则'), ('label_id', '业务'), ('scope', '所属'),
                        ('F1', 'F1%'), ('accuracy', '准确率%'), ('CE', 'CE'), ('Brier', 'Brier')])
    rows += ['### 8.3 遮蔽组', '']
    rows += _table(_metrics(masks.to_dict('records')),
                   [('arm', '规则'), ('group', '遮蔽组'), ('F1_U', 'U F1%'),
                    ('F1_C', 'C F1%'), ('CE_U', 'U CE'), ('Brier_U', 'U Brier')])
    rows += ['## 9. C业务实践代价', '',
             '主筛查相对P00：C总体F1损失不超过1pp，各部署不超过2pp；S4为附表。'
             '这是整体结果的实践筛查，不按H决定模型或自动回退，不要求每个内部折单独通过。', '']
    cost_rows = costs.to_dict('records')
    for row in cost_rows:
        row['delta_F1_C'] = _number(row['delta_F1_C'], 100)
        row['allowed_loss'] = _number(row['allowed_loss'], 100, 2)
    rows += _table(cost_rows, [('reference', '参照'), ('query_deployment', '范围'),
                              ('delta_F1_C', 'C差pp'), ('allowed_loss', '允许损失pp'),
                              ('passed', '通过'), ('primary_screen', '主筛查')])
    rows += [f"主C筛查全部通过：**{statistics_result.get('C_cost_pass')}**。", '',
             '## 10. 修复、新增错误与概率质量', '',
             '以下为角色事件总数，U480/C960；同一访问可能因mask重复出现，不能充当独立样本。'
             'F1同时取决于召回和其他类别的误报，故正确事件数与宏F1可能不同向。', '']
    rows += _table(counts, [('arm', '规则'), ('correct_U_total', 'U正确'),
                            ('errors_U_total', 'U错误'), ('correct_C_total', 'C正确'),
                            ('errors_C_total', 'C错误'), ('C_to_U_total', 'C→U'), ('U_to_C_total', 'U→C')])
    rows += ['### 10.1 主候选相对所有参照的错误翻转', '']
    flip_columns = [('reference', '参照'), ('is_U', 'U行'), ('repaired', '修复'),
                    ('new_error', '新增'), ('both_wrong', '均错'), ('changed', '类别改变'),
                    ('new_U_to_C', '新U→C'), ('new_C_to_U', '新C→U')]
    rows += _table(flips, flip_columns)
    rows += ['### 10.2 分部署与业务翻转', '']
    rows += _table(flip_deployment, [('reference', '参照'), ('query_deployment', '部署'),
                                    ('is_U', 'U行'), ('repaired', '修复'), ('new_error', '新增')])
    rows += _table(flip_business, [('reference', '参照'), ('label_id', '业务'),
                                  ('is_U', 'U行'), ('repaired', '修复'), ('new_error', '新增')])
    rows += ['### 10.3 置信与损失', '',
             '保护训练支持上的S输出不保证未见U更准确，也可能抑制L-P已经具有的修复。'
             '概率损害与决策修复须分别报告，不能仅凭修正更小或训练KL下降宣布迁移成功。', '']
    rows += _table(qualities, [('arm', '规则'), ('scope', '范围'), ('outcome', '正误'),
                               ('prediction_events', '事件数'), ('CE', 'CE'), ('Brier', 'Brier'),
                               ('confidence', '平均置信'), ('true_margin', '真类margin'),
                               ('confidence_ge_099', '置信≥.99'), ('CE_gt_5', 'CE>5')])
    rows += ['## 11. 混淆矩阵与独立重放', '',
             '完整部署×mask×规则六类矩阵已封存于confusion-matrices.csv/parquet。'
             '下列合计矩阵仅方便查看错误去向，**不是主F1估计器**。行是真类，列是预测类，'
             '类别0—5顺序同本报告六业务。', '']
    if not matrices.empty:
        for arm in ARMS:
            take = matrices[matrices.arm.eq(arm)]
            pooled = take.groupby(['truth', 'predicted'])['count'].sum().unstack(fill_value=0)
            rows += ['### ' + arm, '', '| 真类\\预测 | 0 | 1 | 2 | 3 | 4 | 5 |',
                     '|---|---:|---:|---:|---:|---:|---:|']
            for i in range(6):
                rows.append('| ' + str(i) + ' | ' + ' | '.join(str(int(pooled.loc[i, j])) for j in range(6)) + ' |')
            rows.append('')
    rows += ['独立重放摘要：', '']
    rows += _table([dict(field=k, value=v) for k, v in statistics_result.get('independent_replay', {}).items()],
                   [('field', '字段'), ('value', '值')])
    rows += ['## 12. 时间、预算与CUDA', '',
             '完整轮累计硬上限8小时，保守预计门6.4小时，继承本轮先导活动；'
             '等待用户确认的空闲不计入新的活动会话，旧停止与已发生成本保留。'
             '新拟合、认证复用、精确别名及重试不混计。', '']
    rows += _table([dict(field=k, value=v) for k, v in (gpu or {}).items()
                    if not isinstance(v, (list, tuple))], [('field', 'CUDA字段'), ('value', '值')])
    if isinstance(timing, dict):
        scope_timing, phases = timing.get('scopes', []), timing.get('phases', [])
    else:
        scope_timing, phases = list(timing or []), []
    rows += _table(scope_timing, [('scope_id', '作用域'), ('level', '层级'),
                                 ('prepare_seconds', '准备秒'), ('fit_wall_seconds', '拟合墙钟秒'),
                                 ('new_fits', '本次新拟合'), ('total_seconds', '本次合计秒')])
    rows += _table(phases, [('phase', '阶段'), ('seconds', '秒')])
    rows += ['## 13. 结论层级与下一步边界', '']
    for name in ('H4', 'H5', 'H1', 'H2', 'H3', 'H6', 'H7', 'H8'):
        row = prim_by[name]
        rows.append('- ' + QUESTIONS[name] + '：' + _finding(row) + '。')
    rows += ['',
        '联合程序是否有新增效力由H4/H5回答；材料使用、KL和精确身份的归因由各自对照回答。'
        '不要求八项全部正向才保留某项有限贡献，也不从九臂中按H重新挑选主方法。', '',
        '置信区间条件于已拟合模型，共享历史内容与多次研究的选择不确定性未被重新封存消除。'
        '本轮属于同批历史数据的内部评价，不是新外部盲测；当前结果不外推为未见部署、'
        '新协议或真实直连到代理的保证。', '',
        '## 14. 结果与复核文件', '',
        '- 统计封存：`' + statistics_result.get('statistics_complete', c.rel(c.OUT / 'full/statistics/complete.json')) + '`。',
        '- 所有整体、部署、业务、mask、翻转、概率、混淆矩阵和bootstrap数组均由该receipt直接哈希绑定。',
        '- 原CC1、RFD1及历史停止记录未覆盖；本轮只增加已登记材料使用与KL接口。', '',
    ]
    path = (c.DOC / 'full-experiment-report.md').resolve()
    c.atomic(path, ('\n'.join(rows) + '\n').encode('utf-8'))
    return path
