"""TRC1 ER4-C1 engineering-repair closeout; scientific definitions unchanged."""
from pathlib import Path
import hashlib
import math
import os
import time
import numpy as np
import pandas as pd
import common as c


def _format(value):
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


def _table(frame, columns=None):
    if frame.empty:
        return '本次未提供该项完整产物，不能据此填零或宣布通过。'
    columns = [key for key in (columns or list(frame)) if key in frame]
    lines = ['| ' + ' | '.join(columns) + ' |', '| ' + ' | '.join('---' for _ in columns) + ' |']
    lines += ['| ' + ' | '.join(_format(value) for value in row) + ' |'
              for row in frame[columns].itertuples(index=False, name=None)]
    return '\n'.join(lines)


def _items(value):
    return pd.DataFrame([dict(field=key, value=item) for key, item in value.items()])


def _write_markdown(path, value):
    path = Path(path).resolve()
    c.require(path.is_relative_to(c.DOC.resolve()), 'TRC1 report outside new DOC')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f'.{os.getpid()}.tmp')
    with temporary.open('wb') as stream:
        stream.write(value.encode('utf-8')); stream.flush(); os.fsync(stream.fileno())
    os.replace(temporary, path)


def _score_rows(receipts):
    rows = []
    for receipt in receipts:
        base = {key: receipt[key] for key in ['role_id', 'kind', 'role_target', 'deployment', 'fold', 'K']
                if key in receipt}
        for score in receipt.get('scores', []):
            rows.append(dict(base, **score, Q_raw_zero_repeat=receipt.get('Q_raw_zero_repeat')))
    return pd.DataFrame(rows)


def _four_fold(rows):
    """Display registered normalization only; never choose a delta in pilot."""
    if rows.empty:
        return pd.DataFrame()
    metrics = [key for key in ['M_raw', 'M_raw_repeat_teacher',
        'anonymous_within_post_constant', 'anonymous_within_post_constant_repeat_teacher',
        'Q_raw', 'Q_raw_zero_repeat', 'accuracy_C', 'Brier_C', 'true_margin_C'] if key in rows]
    groups = ['role_id', 'kind', 'K', 'candidate_id']
    summary = rows.groupby(groups, dropna=False)[metrics].mean().reset_index()
    coverage = rows.groupby(groups, dropna=False).fold.nunique().rename('folds').reset_index()
    summary = summary.merge(coverage, on=groups, validate='one_to_one')
    result = []
    for (role, kind, K), frame in summary.groupby(['role_id', 'kind', 'K'], sort=True):
        if not frame.folds.eq(4).all() or 0 not in set(frame.candidate_id):
            continue
        zero = frame.loc[frame.candidate_id.eq(0)].iloc[0]
        m0, q0 = max(float(zero.M_raw), 1e-12), max(float(zero.Q_raw), 1e-12)
        m0r = max(float(zero.M_raw_repeat_teacher), 1e-12) if 'M_raw_repeat_teacher' in frame else None
        q0r = max(float(zero.Q_raw_zero_repeat), 1e-12) if 'Q_raw_zero_repeat' in frame else None
        for source in frame.to_dict('records'):
            penalty = 0. if source['candidate_id'] == 0 else .125 ** 2 / 12.
            row = dict(source, M0_denominator=m0, Q0_denominator=q0, penalty=penalty,
                M_score=float(source['M_raw']) / m0 + penalty,
                Q_score=float(source['Q_raw']) / q0 + penalty,
                M0_floor_active=bool(float(zero.M_raw) < 1e-12),
                Q0_floor_active=bool(float(zero.Q_raw) < 1e-12), selected=False)
            if m0r is not None:
                row['M_score_repeat_teacher'] = float(source['M_raw_repeat_teacher']) / m0r + penalty
                row['M_score_repeat_difference'] = abs(row['M_score_repeat_teacher'] - row['M_score'])
            if q0r is not None:
                numerator = float(source['Q_raw_zero_repeat']) if source['candidate_id'] == 0 else float(source['Q_raw'])
                row['Q_score_repeat_zero'] = numerator / q0r + penalty
                row['Q_score_repeat_difference'] = abs(row['Q_score_repeat_zero'] - row['Q_score'])
            result.append(row)
    return pd.DataFrame(result)


def generate(receipts, counts, estimate, engineeringchecks):
    """Write the P0--P2 pilot report and return new report/summary references.

    receipts: run_fold() return values; counts/estimate/checks are supplied by
    the authoritative coordinator. No payload or model is read here.
    """
    c.guard()
    if isinstance(receipts, dict):
        receipts = list(receipts.values())
    receipts = list(receipts)
    counts, estimate, engineeringchecks = dict(counts), dict(estimate), dict(engineeringchecks)
    rows = _score_rows(receipts)
    normalized = _four_fold(rows)
    costs = []
    for receipt in receipts:
        t = receipt.get('timings', {})
        costs.append(dict(role_id=receipt.get('role_id'), kind=receipt.get('kind'),
            fold=receipt.get('fold'), K=receipt.get('K'),
            prepare_seconds=t.get('prepare_seconds'), source_cloud_seconds=t.get('source_cloud_seconds'),
            source_feature_seconds=t.get('source_feature_seconds'),
            main_fit_seconds=sum(t.get('fit_seconds', [])),
            repeat_fit_seconds=t.get('zero_repeat_fit_seconds'),
            seal_seconds=sum(t.get('seal_seconds', [])),
            held_read_seconds=t.get('held_read_seconds'), held_feature_seconds=t.get('held_feature_seconds'),
            scoring_seconds=t.get('scoring_seconds'), total_seconds=t.get('total_seconds')))
    cost = pd.DataFrame(costs)
    cost_summary = pd.DataFrame()
    if not cost.empty:
        keys = [key for key in cost if key.endswith('_seconds')]
        cost_summary = cost.groupby('kind')[keys].agg(['mean', 'max'])
        cost_summary.columns = ['__'.join(key) for key in cost_summary.columns]
        cost_summary = cost_summary.reset_index()
    scalar_checks = {key: value for key, value in engineeringchecks.items()
                     if not isinstance(value, (list, dict, pd.DataFrame))}
    max_m = float(normalized.M_score_repeat_difference.max()) if 'M_score_repeat_difference' in normalized else None
    max_q = float(normalized.Q_score_repeat_difference.max()) if 'Q_score_repeat_difference' in normalized else None
    repeat_check = dict(four_fold_groups=int(normalized[['role_id', 'K']].drop_duplicates().shape[0])
                        if not normalized.empty else 0,
        maximum_M_normalized_repeat_difference=max_m,
        maximum_Q_normalized_repeat_difference=max_q,
        normalized_repeat_gate=1e-5,
        independent_refit_logits_are_descriptive=True,
        fitted_parameter_bit_equivalence_required=False)
    completed = engineeringchecks.get('passed') is True
    status = ('P0—P2工程检查已完成；最终收尾资格以completion.json为准，完整实验尚未启动。' if completed else
              '先导停止或未完成；已合格端点保留，不能将缺项填零或改判通过。')
    budget_kinds = pd.DataFrame(estimate.get('per_kind', []))
    text = ['# TRC1-ER4-C1：工程执行修订 P0—P2 先导详细报告', '',
        '日期：2026-10-22。范围只到可信来源登记、固定工程先导与预算核验；'
        '本报告不包含源内query或实际H的业务分类结论。', '',
        '**当前状态：' + status + '**', '',
        '本次是独立ER4-C1命名空间中的工程修订；原run与原停止记录均未覆盖。'
        '本版先完成旧ER4独立封存核验与输入/端点兼容检查，复用44份receipt和176个工程解，仅补80次LR及P2；原P0的720项检查通过来源和输入哈希复核后继承，不重新加载全部核。'
        '沿用ER1的监督及收尾接口。模型、损失、数据权限、正则、'
        '候选和数值验收门保持原合同。报告生成后仍需完成封存、最终账本和completion；'
        '本报告中的检查状态不能替代最终completion.json的严格passed状态。', '',
        _table(_items(dict(prior_activity_seconds=getattr(c,'PRIOR_SECONDS',1783.),
            new_parent_activity_seconds=time.perf_counter()-c.BOOT,
            cumulative_activity_seconds=c.elapsed(),pilot_cap_seconds=3000.,
            import_startup_activity_included=True,supervisor_epoch_not_overwritten=True,
            closeout_stage=engineeringchecks.get('closeout_stage'),
            primary_state=engineeringchecks.get('primary_state')))), '',
        _table(_items(engineeringchecks.get('stopping_error', {})))
            if engineeringchecks.get('stopping_error') else '', '',
        _table(pd.DataFrame(engineeringchecks.get('closeout_errors', [])),
               ['stage','type','message','activity_seconds']), '',
        '## 1 研究问题与已执行范围', '',
        'TRC1拟检验：在相同基础P/G核及最终small训练风险下，用合法C真实内容外CE选择有限漂移候选，'
        '是否比匹配零点学生的分数均值目标更有业务用途。DI1揭示目标恢复与真实迁移失配，'
        '但没有证明改用CE一定有效。本次只核验实现、数值稳定性与成本，不选择获胜候选。', '',
        _table(_items(counts)), '',
        '固定工程集合为f0的四源内作用域＋四正式作用域：按SS／VLESS／Trojan／VMess分别配'
        'G0／G1／G2／G0。每作用域P/G两核、四内容折、三个固定候选，另独立重拟合每个零点一次。'
        '完整先导对应64个fold×K单元、192个主学生＋64个独立零点复算＝256次物理LR拟合。', '',
        '三个工程候选为δ＝0、−0.125e₀、+0.125e₀，仅是原25候选库中的固定子集。'
        '没有跑完25候选、没有挑δ、没有依据某部署反馈决定扩充范围。', '',
        '## 2 来源、权限及阶段屏障', '',
        '沿用167维Z167-POS、四TCP部署、原内容折和P/G核。旧CMA1、DI1、CR1产物只读，'
        '历史停止、访问日志与SHA来源缺口保留，不用新P0回填当时不存在的记录。', '',
        '每内折的held C内容从所有源部署和目标C训练中全局排除；先按元数据成员及Arrow过滤，'
        '再加载数值。mu/scale、CORAL及学生仅由剩余真实source/C训练数据构建。'
        '源内也使用small四槽，不再调用旧生成质量2/3的source分支。', '',
        '每个fold/K另存scope.json、smallstats.json、slot-zero-row-metadata.parquet、'
        'slot-smallstats.json、各候选materials清单及总material-manifest.json。行清单保留行键、'
        '父访问、内容、输入视图、标签、sample_mass和来源；候选保存训练/行指纹与provenance。'
        'source-cloud-audits.json按父访问顺序保留固定key/purpose、每访问zero_replay、sampler audit和zscale；'
        '不落盘潜在云或25份候选矩阵。材料准备和封存成本进入实际计时。', '',
        '| 范围 | 训练源访问 | 训练C访问 | M8生成行 | 四槽计算行 | held C访问 |',
        '| --- | --- | --- | --- | --- | --- |',
        '| 源内fold | 120 | 36 | 960 | 1236 | 12 |',
        '| 正式fold | 240 | 48 | 1920 | 2448 | 16 |', '',
        '每个fold/K先充分拟合、验收并封存三个主候选与独立零点复算，随后才释放held C-post/labels。'
        'held C-pre的原M8云只用于Mean对照，不进入该折学生训练。P均值目标来自C-paired的同次桥；'
        'G均值目标来自独立C-group-post匿名袋，不经C-post身份桥构造。', '',
        '本次没有读取源内query、实际H-post/H标签、实际H-pre、目标U训练两侧或native PCAP。'
        'held C全部属于合法C校正反馈，不能称为最终方法的独立业务测试。', '',
        '## 3 模型、候选和风险定义', '',
        '本版累计包含旧176次和新80次物理工程拟合，不能将256次都称为本轮新训练。所有学生为CUDA float64的167维六类LR，固定t＝4：加权CE＋0.0025||W||²，bias不惩罚。'
        '真实源／CORAL／生成／真实C质量为1/3、0.3、1/30、1/3；每类质量1/6，总质量1，'
        '不再除以行数或view数以外的额外分母。', '',
        '数值后端保持原1024次LBFGS＋最多32次Newton，max_iter＝4000、max_eval＝20000；'
        '原坐标最大梯度≤1e-5，独立目标及梯度重放≤1e-10。没有新网络或优化器政策。', '',
        'Mean使用同fold、同K、δ＝0学生作为冻结教师，五维固定Helmert类别对比坐标。'
        'M-P为同次生成均值分数与真实post分数的MSE；M-G为匿名同内容均值目标MSE。'
        '**G袋内不可约常数只单列，不加入M-G选择分数，也不加入M-G零点分母。**'
        '这是新合同，不冒充旧完整4×4平方损失在归一化后仍等价。', '',
        'Risk对每候选重新充分拟合small学生，再评价其真实held C的CE。该目标只需要业务标签，'
        '没有新的逐访问pre/post目标桥；R-P/R-G的身份差异来自基础核管线。'
        '四臂是紧凑对照矩阵，不能把P/G在两种目标中的变化解释成完全对称的factorial身份效应。', '',
        '四fold原始反馈先等权汇总，然后各自除以δ＝0原始反馈（下限1e-12），再加||δ||²/12，ρ＝1。'
        'MSE和CE采用新的无量纲定义；不是沿用旧目标单位。全25库全部非零候选惩罚相同，'
        '为0.0013020833；因此只检验零点和单坐标±0.125的有限库，不声称完整12维联合优化。', '',
        '训练源M8云key冻结为`TRC1-fold-v1|{role_id}|fold={fold}`，purpose为`classification-train`；'
        '所有候选共享同一潜在云、donor、噪声、父访问顺序和zscale，不重抽直到有利。', '',
        '## 4 工程与数值验收', '', _table(_items(scalar_checks)), '',
        _table(_items(repeat_check)), '',
        '同一冻结参数的批量／逐行前向核对门为1e-10。独立重新拟合的零点不要求参数或logits逐位相同；'
        '其logit差仅描述。正式重复稳定性门是四fold汇总、按各自零点归一化后，选择分数波动≤1e-5。'
        'Mean用原零点与独立复算零点分别作为教师，所有三候选都重算M原始项；Risk记录独立零点Q，'
        '检验替代零点归一化带来的分数变化。', '',
        '### 4.1 原始M/Q反馈与匿名常数：只作工程观察', '',
        _table(normalized, ['role_id', 'K', 'candidate_id', 'folds', 'M_raw', 'M_raw_repeat_teacher',
            'anonymous_within_post_constant', 'anonymous_within_post_constant_repeat_teacher',
            'Q_raw', 'Q_raw_zero_repeat', 'accuracy_C', 'true_margin_C']), '',
        '### 4.2 归一化与零点复算敏感性：不选候选', '',
        _table(normalized, ['role_id', 'K', 'candidate_id', 'M0_denominator', 'Q0_denominator',
            'M0_floor_active', 'Q0_floor_active', 'penalty', 'M_score', 'Q_score',
            'M_score_repeat_difference', 'Q_score_repeat_difference']), '',
        '这里的CE、accuracy及margin都是合法held C的校正反馈，不是source-query/H成绩。'
        '未要求候选M/Q必须下降，也未要求四臂必须显著超过旧L-P；本轮不计算新统计区间。', '',
        '## 5 实际成本与完整实验预计', '',
        _table(cost_summary), '',
        _table(budget_kinds, ['kind', 'scopes', 'observed_fits', 'fit_mean_seconds', 'fit_p50_seconds',
            'fit_p95_seconds', 'fit_max_seconds', 'protected_fit_seconds', 'fold_students_max', 'final_students_max',
            'material_pipeline_p95_seconds', 'conservative_seconds']), '',
        _table(_items({key: value for key, value in estimate.items() if key != 'per_kind'})), '',
        '成本包括来源核验、训练云、摘要生成、充分LR、独立复算、模型封存、held读取、冻结评分和报告。'
        '父进程活动时钟为累计依据，不把CPU/CUDA或并行worker墙钟重复相加。'
        '累计为原封存活动＋本次监督器起点后的父进程活动（包含解释器启动和导入），不从零清账。'
        '本报告所显示活动是调用时快照，随后报告/封存尾差以最终账本为准。'
        'audit、监控停止、partial counts/receipts、stop、report、ledger和seal各自独立保护；'
        '收尾异常单列，绝不替换原执行错误。监督器日志属于父监控，不由worker复制或重写成完成审计。', '',
        '### 5.1 CUDA利用率与并发解释', '',
        '本轮充分学生仍调用原标量NR2求解器；正式预算按其实测完整成本估计，'
        '没有声称已经实现32模型并发LR，也不将旧神经网络batch吞吐套用到本轮凸学生。'
        'P2可在最后一个已授权held-C矩阵上，用冻结模型进行32／16／8静态forward并发与可选CUDA Graph探针。'
        '该探针不读取held标签、不拟合或更新参数，不能代表LR线搜索／Newton的训练加速。', '',
        _table(_items(engineeringchecks.get('cuda_probe', {}))
               if isinstance(engineeringchecks.get('cuda_probe'), dict) else pd.DataFrame()), '',
        _table(_items(engineeringchecks.get('monitor', {}))
               if isinstance(engineeringchecks.get('monitor'), dict) else pd.DataFrame()), '',
        '### 5.2 完整方法的成本基数', '',
        '| 项目 | 登记上限或条件 |', '| --- | --- |',
        '| 未来完整范围 | 12个源内描述任务＋全60正式角色＝72作用域 |',
        '| 主候选库 | 25＝零点＋12坐标各±0.125 |',
        '| fold学生 | 72×2核×4fold×25＝14,400（已包含Mean零点教师） |',
        '| 四臂最终学生 | 最多288 |',
        '| 新Z-P/Z-G基线 | 最多32：24源内＋8正式；其余112须核验后别名 |',
        '| 方法本体拟合上限 | 14,720，不包含额外工程复算 |',
        '| 本轮工程 | 192主学生＋64独立复算；192仅在恢复合同核验后可复用 |', '',
        '不能把256个工程解全当成完整库端点，也不能重复收费其中将来真正兼容复用的主学生。'
        '若全部192主学生兼容，方法后续至多14,528新拟合；加本轮64额外复算，'
        '从头累计最多14,784，其他工程检查另行计数。预算还必须覆盖生成/读取/封存/预测/评分，'
        '不能仅用每LR合成吞吐乘次数。', '',
        '## 6 后续状态与明确停止边界', '',
        '本轮P0—P2不产生完整业务结论，不自动启动P3/P4。完整轮数值预算仍须依据先导预计明确确认；'
        '不能将用户同意研究方向解释为未给上限的无限续跑。若预计超门、权限冲突、验收失败或来源'
        '不一致，保留原停止和已合格端点，不改门、不加时、不自动重跑。', '',
        '后续若获授权，按原计划完成全部72作用域／60正式角色，全部模型封存→源内描述性预测封存及评分'
        '→H-post全预测封存→H标签统一评分，不先看f0再决定其他折。', '',
        '六项拟议主比较为R-P相对旧L-P、匹配Z-P、S、Raw、M-P、R-G；共享30内容簇10,000次bootstrap，'
        '每项99.1666667%区间，仅在未来完整评价中计算。C总体1pp／各部署2pp实践代价、'
        'CE/Brier、全六类F1和最差部署均保留。此处没有计算这些业务终点。', '',
        '## 7 结论边界', '',
        '本次能够成立的最强结论只是：来源、全局内容隔离、small风险实现、充分学生拟合、'
        '先封存后held评分、反馈数值稳定性及计算预算是否满足预先登记的工程要求。'
        '它不能证明CE目标比Mean有效，不能证明精确身份有新增业务贡献，更不能推断未校准U或实际H提高。', '',
        '旧CMA1的科学结论、旧H结果及审计缺口均保持不变。即使本轮先导通过，'
        '后续仍是同批历史数据内部验证，不成为外部盲测或新的独立数据集。', '',
        '来源：`plan/TRC1-task-objective-training-risk-consistency-controlled-plan-20261022.md`；'
        'ER4-C1代码：`eval/task_risk_consistency_control_er4_c1/`；'
        '输出：`outputs/task-risk-consistency-control-20261022/engineering-repair-04-c1/`；'
        '旧输出：`outputs/task-risk-consistency-control-20261022/run-01/`只读保留。', '']
    target = c.DOC/'TRC1-ER4-C1-engineering-budget-report-20261022.md'
    payload = '\n'.join(text)
    _write_markdown(target, payload)
    digest = hashlib.sha256(payload.encode('utf-8')).hexdigest()
    summary = dict(version='TRC1-ER4-C1-P0-P2-report-v1', report=c.rel(target), report_sha256=digest,
        pilot_completed=completed, status=status,
        final_completion_is_authoritative=True,automatic_restart=False,
        original_run_untouched=True,scientific_contract_changed=False,
        counts=counts, estimate=estimate, engineering_checks=engineeringchecks,
        repeat_summary=repeat_check, full_experiment_started=False, selected_delta=None,
        query_or_H_scored=False, historical_access_audit_complete=False,
        old_results_mutated=False, finite_pilot_only=True)
    summary_path = c.OUT/'report/ER4-P0-P2-summary.json'
    c.write(summary_path, summary)
    return dict(report=c.rel(target), report_sha256=digest, summary=c.rel(summary_path))
