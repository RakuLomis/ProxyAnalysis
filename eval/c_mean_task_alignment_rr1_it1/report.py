"""Metadata-only IT0--IT4 timing report; never import or execute the experiment."""
from common import *
import json
import math
from pathlib import Path


def _json(path):
    return read(path) if Path(path).exists() else {}


def _frame(path):
    return pd.read_parquet(path) if Path(path).exists() else pd.DataFrame()


def _table(frame):
    if frame is None or frame.empty:
        return '尚无该项封存记录；缺失不视为通过，不以零秒补齐。'

    def cell(value):
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return '—'
        if isinstance(value, float):
            return f'{value:.10g}'
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False, sort_keys=True)
        return str(value).replace('|', '\\|').replace('\n', ' ')

    return '\n'.join(['| '+' | '.join(map(str, frame.columns))+' |',
                      '| '+' | '.join(['---']*len(frame.columns))+' |']+[
        '| '+' | '.join(cell(value) for value in row)+' |'
        for row in frame.itertuples(index=False, name=None)])


def _scalars(value):
    if not isinstance(value, dict):
        return pd.DataFrame()
    return pd.DataFrame([dict(field=key, value=item) for key, item in value.items()
                         if isinstance(item, (str, int, float, bool)) or item is None])


def _subset(frame, columns):
    return frame[[key for key in columns if key in frame]].copy()


def _events(directory, error=False):
    rows = []
    if Path(directory).exists():
        for path in sorted(Path(directory).glob('*.json')):
            value = read(path)
            rows.append(dict(file=path.name, passed=value.get('passed'),
                state=value.get('state', value.get('status')),
                seconds=value.get('seconds'),
                reason=value.get('exception', value.get('reason')) if error else None))
    return pd.DataFrame(rows)


def _cache_summary(arms):
    rows = []
    if not arms.empty and all(key in arms for key in ['version', 'arm']):
        for (version, arm), frame in arms.groupby(['version', 'arm'], dropna=False):
            row = dict(version=version, arm=arm, builds=len(frame))
            for key in ['teacher_cache_hit', 'target_cache_hit', 'fingerprint_verified']:
                if key in frame:
                    row[key+'_true'] = int(frame[key].eq(True).sum())
                    row[key+'_false'] = int(frame[key].eq(False).sum())
                    row[key+'_missing'] = int(frame[key].isna().sum())
            if 'seconds' in frame:
                row['arm_seconds_sum'] = frame.seconds.sum()
                row['arm_seconds_mean'] = frame.seconds.mean()
            rows.append(row)
    return pd.DataFrame(rows)


def _timing_summary(sequences, scopes):
    rows = []
    if not sequences.empty and all(key in sequences for key in ['kind', 'version', 'seconds']):
        for (kind, version), frame in sequences.groupby(['kind', 'version'], dropna=False):
            rows.append(dict(kind=kind, version=version, sequences=len(frame),
                seconds_sum=frame.seconds.sum(), seconds_mean=frame.seconds.mean(),
                seconds_max=frame.seconds.max()))
    delta_rows = []
    if not scopes.empty and 'kind' in scopes and 'h_seconds' in scopes:
        for kind, frame in scopes.groupby('kind', dropna=False):
            delta_rows.append(dict(kind=kind, scopes=len(frame),
                h_seconds_sum=frame.h_seconds.sum(), h_seconds_mean=frame.h_seconds.mean(),
                h_seconds_max=frame.h_seconds.max(), h_equals_zero=int(frame.h_seconds.eq(0).sum())))
    return pd.DataFrame(rows), pd.DataFrame(delta_rows)


def _duration(value):
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        return '未封存'
    return f'{value:.6f}秒（{value/3600:.6f}小时）'


def report():
    """Render existing timing artifacts, including partial stop/failure evidence."""
    contract = _json(OUT/'manifests/contract.json')
    preserved = _json(OUT/'manifests/preserved.json')
    qualification = _json(OUT/'manifests/qualification.json')
    tests = _json(OUT/'engineering/interface-tests.json')
    arms = _frame(OUT/'timings/arms.parquet')
    sequences = _frame(OUT/'timings/sequences.parquet')
    pairs = _frame(OUT/'timings/pairs.parquet')
    scopes = _frame(OUT/'timings/scope-summary.parquet')
    budget = _json(OUT/'budget/estimate.json')
    ledger = _json(OUT/'cost-ledger.json')
    gpu = _json(OUT/'gpu-telemetry.json')
    state = qualification.get('state', qualification.get('status',
        'target_initialization_timing_stopped_pending'))
    seq_summary, delta_summary = _timing_summary(sequences, scopes)
    observations = dict(it1_activity_seconds=timing_elapsed(),
        cumulative_activity_seconds=elapsed(), cumulative_pilot_seconds=pilot_elapsed())
    registered = budget.get('registered_total_hours')
    envelope = budget.get('envelope_total_hours')
    remaining = budget.get('remaining_hours')
    request = budget.get('budget_requested_hours')
    suggested_gate = budget.get('new_suggested_gate_hours')
    additional = budget.get('suggested_additional_hours')

    lines = ['# CMA1-RR1-IT1：目标初始化匹配计时与完整实验预算报告', '',
        '日期：2026年10月21日。范围为IT0—IT4有限工程计时；不是完整实验、重新训练或新的业务结果。', '',
        '## 1 结论与当前状态', '',
        f'- 封存状态：`{state}`。',
        f'- 已记录作用域：{len(scopes)}/24；匹配轮次：{len(pairs)}/48；完整初始化序列：{len(sequences)}/96；逐臂构造：{len(arms)}/288。',
        '- 全部72个LR的材料与原风险资格来自已封存的RR1/C1，本轮只核对引用，不重新拟合或重复完整风险核验。',
        '- 本轮活动上限900秒并计入原累计；累计先导4800秒、完整轮28800秒及预计门23040秒均保持不变。',
        '- 无论计时结果如何，IT4后强制停止；本报告中的新预算建议不构成预算修改或完整轮恢复授权。', '',
        '资格与完整性标志：', '', _table(_scalars(qualification)), '',
        '| 预算量 | 小时 | 含义 |', '| --- | --- | --- |',
        f'| 原登记公式累计预计 | {registered if registered is not None else "未封存"} | 已发生累计活动＋剩余成本＋原预留 |',
        f'| 额外诊断包络累计预计 | {envelope if envelope is not None else "未封存"} | 额外保守敏感性，可能与预留重叠 |',
        f'| 恢复后剩余预计 | {remaining if remaining is not None else "未封存"} | 不重新执行历史活动 |',
        f'| 建议申请的累计活动预算 | {request if request is not None else "未封存"} | 尚未批准 |',
        f'| 对应建议预计门 | {suggested_gate if suggested_gate is not None else "未封存"} | 尚未批准，不能替代原6.4小时门 |',
        f'| 新预算下追加可用活动 | {additional if additional is not None else "未封存"} | 累计预算减最终累计实耗，不从零另给一轮 |', '',
        '## 2 历史链与本轮授权', '',
        '原CMA1的`P2_pilot_budget_stopped`、RR1的20分钟修复停止和C1的“材料资格完成、完整轮预算未批准”均保留。'
        '本轮不将历史停止倒写为通过，不覆盖旧报告、模型、delta、指纹或封存预算。', '',
        '继承C1最终退出账本：累计活动3736.5999479000166秒，累计先导3736.5999504000356秒。'
        '本轮最多增加900秒，因此即使用满预算仍应在80分钟累计先导内；未用余量不自动转成额外计时额度。', '',
        '合同：', '', _table(_scalars(contract)), '',
        '历史资产保全与复用：', '', _table(_scalars(preserved)), '',
        '本次只定点核对实际消费的教师、封存C-cloud、合法C目标依赖与既有资格；不重跑历史10,800文件全盘扫描。'
        '哈希读取C-paired文件字节与数值读取其pre字段是不同操作；旧比较路径的数值读取仍仅投影post字段。', '',
        '## 3 冻结的模型、目标、数据与验收门', '',
        '任务仍为SS、VLESS、Trojan、VMess四TCP部署，30全局内容、四重复、480访问、六业务与五折内容隔离。'
        '完整计划包含120源内作用域和60正式作用域；本轮只复用固定f0的12源内＋12正式先导作用域，不能误报完成全部180作用域。', '',
        '167维H96＋T11＋Q60、原CC1核/残差/必要可行域、M8云、12维delta、原搜索、内容与重复权重、分类槽位、尺度、L2及bias政策均未改变。'
        '原LR最大梯度≤1e-5、目标和梯度独立重放误差≤1e-10等数值门不变；本轮不通过重训或修改门限消除初始化差异。', '',
        '只允许原源库/目标C范围内的既有封存云、教师与C目标包。禁止实际H-pre、目标U训练两侧数值、PCAP/native扫描、全部query/H数值读取及业务评分。'
        '即便历史合同允许模型封存后的query-pre离线诊断，本次计时也没有启用该权限。', '',
        '## 4 IT0—IT4实际步骤', '',
        '| 阶段 | 预定工作 | 不执行 |', '| --- | --- | --- |',
        '| IT0 | 冻结旧停止/代码/资产/预算引用，登记24作用域及计时合同 | 不重新拟合或重做旧资格 |',
        '| IT1 | 合成spy检查顺序、缓存、隔离、累计guard与计时接口；单列必要CUDA预热 | 不重复旧科学数值研究 |',
        '| IT2 | 同一24作用域、两轮AB/BA的旧/新三臂完整初始化 | 不生成C云、不搜索delta、不解LR |',
        '| IT3 | 合并净增量、原公式预计与额外诊断包络，给出预算建议 | 不改变现行8小时/6.4小时政策 |',
        '| IT4 | 封存、详细报告与强制停止 | 不调用完整轮runner或任何query/H接口 |', '',
        '接口工程检查：', '', _table(_scalars(tests)), '',
        '实际阶段记录：', '', _table(_events(OUT/'stages')), '',
        '异常/停止记录：', '', _table(_events(OUT/'failures', error=True)), '',
        '## 5 计时边界与新旧取数路径', '',
        '旧`align_seconds`已经包含旧三臂response初始化，因此不能把新版完整初始化耗时直接叠加到旧align。'
        '本轮使用同一生产边界配对计时；旧路径只作comparison-only，不进入新版训练或目标缓存。', '',
        '| 臂 | 旧比较路径 | 新生产路径 |', '| --- | --- | --- |',
        '| P-Align | P云＋paired post | P云＋paired/alignment |',
        '| P-GroupAlign | P云＋历史paired post，仅比较 | P云＋anonymous/alignment，C-group-post |',
        '| G-Align | G云＋group post | G云＋anonymous/alignment缓存复用 |', '',
        '计时覆盖角色/权限检查、C-cloud seal核对、目标读取与聚合、CPU/GPU转移、冻结教师首次加载、目标构造、权重/常数、生产指纹及CUDA同步。'
        '旧/新模块对象、teacher和target缓存、OUT及账本隔离，不以修改旧模块全局变量实现“比较”。', '',
        '同一版本三臂顺序保持P-Align→P-GroupAlign→G-Align；teacher应首次miss后两次hit。'
        '新版target应paired miss、anonymous miss、第三臂anonymous hit，consumer为alignment。'
        '不逐臂清空缓存，也不把diagnostic缓存命中冒充alignment。', '',
        '封存云加载、合法C依赖预哈希及prepare后状态建立单列入本轮活动，不作为新增生产初始化增量。'
        '旧/新序列从同一prepare后哈希状态开始；未清空OS缓存，不宣称真实磁盘cold。'
        '初始化间不插入97候选搜索；这是生产初始化边界的有限重放，不是未来整个角色全流程的直接冷测量。', '',
        '## 6 完整性、缓存与计时结果', '',
        '固定第一轮AB（旧→新）、第二轮BA（新→旧）；两轮都保留，不挑最快一轮。'
        '24作用域×2配对＝48配对，合计96完整序列、288次response构造；这些都不是模型拟合。', '',
        '每臂缓存和指纹汇总：', '', _table(_cache_summary(arms)), '',
        '目标、raw_targets、weights、group_constant、教师、P/G云顺序与旧/新fingerprint均应对照既有证据。'
        '历史P-Group浮点归约差别沿用已封存兼容规则，不要求本来不同的旧/新路径逐位相同，也不放宽原门。', '',
        '完整序列分层耗时：', '', _table(seq_summary), '',
        '净增量分层汇总：', '', _table(delta_summary), '',
        '24作用域匹配表（秒）：', '',
        _table(_subset(scopes, ['role_id', 'kind', 'old_AB', 'new_AB', 'delta_AB',
            'old_BA', 'new_BA', 'delta_BA', 'h_seconds'])), '',
        '48个配对轮次的有符号差：', '',
        _table(_subset(pairs, ['role_id', 'kind', 'round', 'order', 'old_seconds',
            'new_seconds', 'signed_delta'])), '',
        '完整96序列与288逐臂证据分别保存在`timings/sequences.parquet`、`timings/arms.parquet`；'
        '它们含轮次、版本、顺序、缓存和指纹信息，不能将逐臂秒数与整序列秒数再相加。', '',
        '预算固定采用：', '',
        r'\[\Delta_{i,k}=t^{new}_{i,k}-t^{old}_{i,k},\qquad h_i=\max(0,\Delta_{i,AB},\Delta_{i,BA}).\]', '',
        '`h_i`是两次配对差的非负最大值，不是新版初始化总耗时。负差、轮次差异和取零依据均保留。'
        '它是有限实测预算代理，不是统计置信上界或严格性能保证。未完成的scope不以均值或0补齐，'
        '不能用缺失更快角色放行预算。', '',
        '## 7 活动账本与GPU观测', '',
        f'- 报告生成观察时IT1活动：{_duration(observations["it1_activity_seconds"])}。',
        f'- 同时累计活动：{_duration(observations["cumulative_activity_seconds"])}。',
        f'- 同时累计先导：{_duration(observations["cumulative_pilot_seconds"])}。',
        '- 最后元数据事务在冻结预算账本前明确计入5秒收尾预留；账本同时保留预留前实测活动。finalization侧车检查实际尾部是否落在预留内，不把预留冒充精确实测秒数。若超出则停止并更新失败账本，不保留成功资格。',
        '- 整序列wall time包含相同的逐臂计时包装、guard和计数记录；生产指纹本身仍在build计时内，只有与历史证书的比较放在计时之外。逐臂秒数和整序列秒数不重复相加。', '',
        '账本：', '', _table(_scalars(ledger)), '',
        'GPU遥测：', '', _table(_scalars(gpu)), '',
        '本次为哈希、文件读取、CPU准备与CUDA聚合混合计时，不是训练吞吐测试。GPU利用率不能据此解释模型质量，'
        '也不通过额外真实作用域预热或并发改变原初始化缓存语义。', '',
        '## 8 完整轮预计、原门与待批准预算', '',
        '复用C1的24行材料冷计时及原OOF/align计时，逐行加入本次净增量：', '',
        r'\[b_i=t^{old}_{i,OOF}+t^{old}_{i,align}+t^{C1}_{i,material},\quad t_i=b_i+h_i.\]', '',
        r'\[D=108(1.5)\max_{source}t_i+48(1.5)\max_{outer}t_i.\]', '',
        r'\[\widehat T_{registered}=A_{end}+D+(1800+0.25D).\]', '',
        '108和48分别是剩余source、outer作用域。它们未在本轮运行；1.5及预留系数沿用原合同，不因超门调整。'
        '累计完整预计包括所有历史与本轮活动，批准恢复后剩余预计不再重复执行历史活动。'
        '剩余活动不是保证墙钟；中断、机器争用与未来难角色会影响实际耗时。', '',
        '全模型封存后的M64诊断还会在180作用域构造response。主表仍保留原1800＋0.25D预留，'
        '该预留还包括LR、预测、评分、I/O和报告，不能声称已分别测量完成。额外敏感性包络为：', '',
        r'\[E_{diag}=120\max_{source}h_i+60\max_{outer}h_i,\qquad '
        r'\widehat T_{envelope}=\widehat T_{registered}+E_{diag}.\]', '',
        '包络可能与原预留重叠，不是新的数值验收门，也不是M64全流程实测成本。'
        '应同时报告登记公式和包络，不按哪个更容易通过来切换。即使目标初始化输入已补齐，'
        '`all_runtime_components_measured`仍应为false。', '',
        '预算明细：', '', _table(_scalars(budget)), '',
        '分层外推明细：', '', _table(pd.DataFrame(budget.get('details', []))), '',
        '现行门检查：', '', _table(_scalars(budget.get('gates', {}))), '',
        '待授权建议继续沿用原0.8预计/上限比例：', '',
        r'\[B_{request}=0.5\left\lceil2\frac{\widehat T_{envelope}(hours)}{0.8}\right\rceil\;hours,\qquad '
        r'G_{request}=0.8B_{request}.\]', '',
        '这是由已登记包络计算出的0.5小时向上取整规划档，不是“保证足够的实际时间”。'
        '申请的追加额度应为B_request减最终累计已用活动，而非从零再授予一轮B_request。'
        '原8小时上限/6.4小时门现阶段仍具有约束力，新建议只有在用户另行确认后才生效；'
        '本轮不会自动提高时间预算或启动剩余训练。', '']
    reasons = budget.get('reasons', [])
    if reasons:
        lines += ['预算/资格原因：', '', '\n'.join('- '+str(value) for value in reasons), '']
    lines += ['## 9 结项、边界与下一决策点', '',
        '本轮只回答修复后初始化的有限生产边界净开销和预算规划，不产生F1、CE、Brier、业务混淆矩阵或分类增益结论。'
        '初始化兼容通过不等于完整实验完成；新增部署/相同历史数据也不构成外部盲测。', '',
        '若24作用域齐全且证据一致，可标记目标初始化与登记预计输入完整；仍须区分“输入已齐”“原预算通过”“恢复获授权”。'
        '若预算或完整性失败，保存精确pending和原停止，不自动增加轮次、替换角色、拟合模型或读取query/H。', '',
        '下一步只能在用户明确批准完整恢复合同及新的累计预算/预计门后推进；届时仍须复用合法72端点，'
        '固定补全156作用域，全部540端点资格封存后再依原顺序诊断、封存预测及评分。'
        '这些未来工作均未在IT0—IT4中执行，也未因本报告获得授权。', '',
        '## 10 产物位置', '',
        f'- 本轮输出：`{OUT}`。', f'- 详细报告：`{DOC / "complete-report-20261021.md"}`。',
        f'- 原CMA1（只读）：`{LEGACY}`。', f'- RR1（只读）：`{RR1}`。',
        f'- C1（只读）：`{C1}`。',
        '- 主要审计文件：`manifests/contract.json`、`manifests/preserved.json`、`manifests/qualification.json`、'
        '`engineering/interface-tests.json`、`timings/arms.parquet`、`timings/sequences.parquet`、'
        '`timings/pairs.parquet`、`timings/scope-summary.parquet`、`budget/estimate.json`、`cost-ledger.json`。', '']
    path = DOC/'complete-report-20261021.md'
    textfile(path, '\n'.join(lines))
    write(OUT/'report/complete.json', dict(report_generation_passed=True, state=state,
        report=str(path), recorded_scopes=len(scopes), recorded_pairs=len(pairs),
        recorded_sequences=len(sequences), recorded_arm_builds=len(arms),
        report_observations=observations, metadata_only=True,
        new_model_fits=0, new_query_or_H_results=False,
        full_experiment_started=False, full_restart_allowed=False,
        report_does_not_authorize_budget_change=True,
        cost_snapshot_precedes_finalization=True))
    return path
