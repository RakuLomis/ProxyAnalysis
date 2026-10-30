"""C1 metadata-only closeout. Never load traffic, models or numerical packages."""
from common import *
import json
import math
import pandas as pd


def _table(frame):
    if frame is None or len(frame) == 0:
        return '尚无该项封存记录；缺失不视为通过。'

    def cell(value):
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return '—'
        if isinstance(value, float):
            return f'{value:.9g}'
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False, sort_keys=True)
        return str(value).replace('|', '\\|').replace('\n', ' ')

    return '\n'.join(['| '+' | '.join(map(str, frame.columns))+' |',
                      '| '+' | '.join(['---']*len(frame.columns))+' |']+[
        '| '+' | '.join(cell(value) for value in row)+' |'
        for row in frame.itertuples(index=False, name=None)])


def _json(path):
    return read(path) if Path(path).exists() else None


def _frame(path):
    return pd.read_parquet(path) if Path(path).exists() else None


def _scalars(value):
    if not isinstance(value, dict):
        return pd.DataFrame()
    return pd.DataFrame([dict(field=key, value=item) for key, item in value.items()
                         if isinstance(item, (str, int, float, bool)) or item is None])


def _subset(frame, columns):
    return frame[[key for key in columns if key in frame]].copy() if frame is not None else None


def _certificate(value):
    """Read JSON evidence only; no recursive model/traffic reads or hashing."""
    if not isinstance(value, str) or not value:
        return {}
    path = Path(value)
    if not path.is_absolute():
        path = ROOT/path
    path = path.resolve()
    roots = [OUT.resolve(), PREVIOUS.resolve(), LEGACY.resolve()]
    if path.suffix.lower() != '.json' or not any(path.is_relative_to(root) for root in roots):
        return {}
    return _json(path) or {}


def _audit_rows(endpoint):
    rows = []
    if endpoint is None:
        return pd.DataFrame()
    for item in endpoint.to_dict(orient='records'):
        evidence = {}
        for name in ('certificate', 'certificate_source', 'source_certificate'):
            evidence.update(_certificate(item.get(name)))
        audit = evidence.get('original_risk_audit', {})
        if isinstance(item.get('original_risk_audit'), dict):
            audit.update(item['original_risk_audit'])
        row = {key: item.get(key) for key in ('role_id', 'kind', 'arm', 'status',
                                             'material_verified', 'measured_in_run')}
        for key in ('max_gradient', 'objective_replay_error', 'gradient_replay_error'):
            value = item.get(key, item.get('risk_'+key, audit.get(key)))
            row[key] = value
        row['risk_evidence_present'] = all(row[key] is not None for key in (
            'max_gradient', 'objective_replay_error', 'gradient_replay_error'))
        rows.append(row)
    return pd.DataFrame(rows)


def _audit_summary(audit):
    if audit.empty:
        return pd.DataFrame()
    rows = []
    for arm, group in audit.groupby('arm', dropna=False):
        row = dict(arm=arm, endpoints=len(group),
                   risk_evidence_present=int(group.risk_evidence_present.sum()))
        for key in ('max_gradient', 'objective_replay_error', 'gradient_replay_error'):
            numeric = pd.to_numeric(group[key], errors='coerce')
            row[key+'_maximum'] = numeric.max() if numeric.notna().any() else None
        rows.append(row)
    return pd.DataFrame(rows)


def _events(directory, error=False):
    rows = []
    if Path(directory).exists():
        for path in sorted(Path(directory).glob('*.json')):
            value = read(path)
            row = dict(file=path.name)
            if error:
                row.update(type=value.get('type'),
                           reason=value.get('exception', value.get('reason')),
                           seconds=value.get('seconds'))
            else:
                row.update(passed=value.get('passed'), seconds=value.get('seconds'),
                           state=value.get('state', value.get('status')))
            rows.append(row)
    return pd.DataFrame(rows)


def _timing_summary(cold):
    rows = []
    if cold is not None and 'kind' in cold and 'material_seconds' in cold:
        by = ['kind']+(['measured_in_run'] if 'measured_in_run' in cold else [])
        for identity, frame in cold.groupby(by, dropna=False):
            identity = identity if isinstance(identity, tuple) else (identity,)
            row = dict(zip(by, identity))
            costs = pd.to_numeric(frame.material_seconds, errors='coerce')
            row.update(scopes=len(frame), total_seconds=costs.sum(),
                       mean_seconds=costs.mean(), maximum_seconds=costs.max())
            rows.append(row)
    return pd.DataFrame(rows)


def report():
    """Render already recorded C0--C4 evidence, including partial-stop evidence."""
    qualification = _json(OUT/'manifests/recovery-qualification.json') or {}
    budget = _json(OUT/'budget/recovery-estimate.json')
    ledger = _json(OUT/'cost-ledger.json')
    parent_stops = _json(OUT/'manifests/parent-stops-preserved.json')
    refs = _json(OUT/'manifests/qualified-references.json')
    pending = _json(OUT/'manifests/pending-scopes.json')
    inherited = _json(OUT/'manifests/inherited-budget.json')
    resume = _json(OUT/'manifests/resume-contract.json')
    tests = _json(OUT/'engineering/resume-interface-tests.json')
    diff = _json(OUT/'engineering/version-diff.json')
    endpoint = _frame(OUT/'compatibility/endpoint-decisions.parquet')
    cold = _frame(OUT/'timings/cold-path.parquet')
    complete = _json(OUT/'compatibility/complete.json')
    state = qualification.get('state', qualification.get('status',
            (budget or {}).get('state', 'continuation_stopped_pending')))
    audit = _audit_rows(endpoint)
    count = len(endpoint) if endpoint is not None else 0
    verified = (int(endpoint.material_verified.fillna(False).eq(True).sum())
                if endpoint is not None and 'material_verified' in endpoint else None)

    lines = ['# CMA1-RR1-C1：有限材料续跑与原风险核验完整报告', '',
        '日期：2026年10月21日。本报告只整理C0—C4元数据证据；不是新的分类训练、完整业务评价或恢复授权。', '',
        '## 1 结论摘要', '',
        f'- 当前记录状态：`{state}`。',
        f'- 逐臂决定记录：{count}/72；显式材料通过记录：{verified if verified is not None else "未提供"}/72。',
        '- 预定范围为复用已有16作用域/48个LR核验，仅补剩余8作用域/24个LR的材料与原风险核验。',
        '- 本次禁止重新训练LR、重新拟合真实Ridge、重新搜索delta和重新构建目标；新拟合数须以封存证据核对，不把旧模型引用计为新训练。',
        '- 完整轮8小时活动上限与6.4小时预计门保持原样；无论材料资格结果如何，本轮结项后均停止，不自动重启完整实验。', '',
        '恢复资格记录：', '', _table(_scalars(qualification)), '',
        '## 2 历史链与本次授权', '',
        '原CMA1在P2预计预算门停止；RR1在R3累计修复20分钟上限停止。两次停止均保留，不将新预算授权倒写成旧运行原本通过。', '',
        '本次独立新增C1最多1200秒活动，计入原累计；累计先导上限由3600秒明确改为4800秒。'
        '原RR1的1200秒历史子上限不改，全轮上限28800秒及预计门23040秒不变。', '',
        '本次恢复合同：', '', _table(_scalars(resume)), '',
        '继承账本：', '', _table(_scalars(inherited)), '',
        '旧停止保全核验：', '', _table(_scalars(parent_stops)), '',
        '## 3 冻结的实验设计、模型与权限', '',
        '原任务包含SS、VLESS、Trojan、VMess四TCP部署、30个全局内容、每内容4次重复、480访问和23,566对共同有效排他TCP连接；'
        '仍是六个domain×activity业务、五折全局内容隔离、60正式角色与120源内任务。本先导仅固定f0的12源内作用域和12正式作用域，'
        '每作用域三个校正臂，共72个LR端点，不能误写成完成60角色或完整H。', '',
        '| 臂 | 生成关系 | C目标 | 本次处理 |',
        '| --- | --- | --- | --- |',
        '| P-Align | 原P核 | paired，C-paired的post字段 | 引用已核验目标/delta，材料和风险兼容核验 |',
        '| P-GroupAlign | 原P核 | anonymous，独立C-group-post袋 | 不回退到C-paired取数，不换成G核 |',
        '| G-Align | 原G核 | anonymous，独立C-group-post袋 | 同一原风险门核验 |', '',
        '167维表示仍为H96＋T11＋Q60。保留12维delta及[-0.25,0.25]范围、M8、原seed、残差/必要可行域、97候选与48次坐标决策、'
        '内容和四重复等权，以及原分类槽位/质量、尺度与t、0.0005(1+t)||W||²和bias不惩罚。'
        '本次不重新优化以上对象。', '',
        'CUDA float64风险重放继续要求原坐标最大梯度≤1e-5、独立目标和梯度重放误差≤1e-10；'
        '材料必须逐值保持完整x/y/mass/mu/scale/t及行顺序，不能以预测相同或误差很小替代bit-exact。', '',
        '本次只允许原源库与目标C训练加工包。实际H-pre、目标U训练两侧数值、PCAP/native扫描，以及全部query/H数值包均不开放；'
        '封存后的query-pre离线诊断权限也没有在此次有限续跑中启用。元数据审计不是操作系统级隔离证明。', '',
        '## 4 C0—C4实施步骤与工程验收', '',
        '| 阶段 | 固定工作 | 明确不做 |',
        '| --- | --- | --- |',
        '| C0 | 哈希核对历史封存与实际消费依赖，确认48已通过/24待办 | 不重做全部10,800资产扫描或目标搜索 |',
        '| C1 | 合成续跑/跳过/预算/封存接口测试 | 不重复已通过的CUDA数学和目标测试 |',
        '| C2 | 按固定顺序重放剩余8作用域材料及原3臂LR风险，保留原4冻结参照口径 | 不拟合新参数或自动回退隐藏不一致 |',
        '| C3 | 合并48继承＋24新增资格，保留16旧＋8新冷计时来源 | 不把旧证书改名为新计算，不创建全轮模型封存 |',
        '| C4 | 预计/预算与详细报告，封存停止 | 不启动剩余156作用域或query/H评价 |', '',
        '新接口测试：', '', _table(_scalars(tests)), '',
        '版本差异：', '', _table(_scalars(diff)), '',
        '阶段实际记录：', '', _table(_events(OUT/'stages')), '',
        '异常/停止记录：', '', _table(_events(OUT/'failures', error=True)), '',
        '继承资格引用摘要：', '', _table(_scalars(refs)), '',
        '固定待办清单摘要：', '', _table(_scalars(pending)), '',
        '## 5 逐臂材料、来源与原风险结果', '',
        '本次的“新增24”是24份材料与原风险核验证据，不是24个新训练模型。'
        '已通过48份引用仍属于RR1原测量；C1新证书不能改变旧模型文件、delta或风险定义。', '']

    if endpoint is not None:
        group_keys = [key for key in ['kind', 'arm', 'status'] if key in endpoint]
        if group_keys:
            lines += [_table(endpoint.groupby(group_keys, dropna=False).size().reset_index(name='endpoints')), '']
        lines += ['逐臂独立风险极值：', '', _table(_audit_summary(audit)), '',
                  '风险证据缺失时显示缺失，不据旧complete推定验收通过。', '',
                  '完整逐端点索引：', '',
                  _table(_subset(endpoint, ['role_id', 'kind', 'arm', 'status', 'material_verified',
                      'certificate_source', 'measured_in_run', 'physical_LR_fits', 'certificate'])), '']
    else:
        lines += ['端点表尚未产生，不能宣称72端点材料资格完成。', '']
    lines += ['完整资格封存：', '', _table(_scalars(complete)), '',
        '## 6 冷路径计时、来源与计算量', '',
        '“冷路径”指该作用域没有命中新版派生材料缓存；不声称清空操作系统磁盘缓存。'
        'VLESS/G1原中断作用域必须从完整材料起点冷重做，不能以临时云/部分文件冒充已完成。'
        '原采样器独立零偏置重放及donor来源审计保留；不通过删去较重核验制造吞吐收益。', '',
        _table(_timing_summary(cold)), '',
        '24作用域逐行记录（保留实际测量run）：', '',
        _table(_subset(cold, ['role_id', 'kind', 'measured_in_run', 'material_seconds',
             'extra_overhead_seconds', 'fresh_independent_cloud_seconds', 'batched_aggregate_seconds',
             'bit_exact', 'passed', 'physical_LR_fits', 'timing_kind'])), '',
        '既有16行与新增8行保持各自时间戳/来源，不将合并行当作C1重新测量。源内12作用域与正式12作用域分层外推，'
        '不能把轻的源内计时替代正式作用域。旧C-OOF与align冷成本来自原运行，读缓存的秒数不替代尚未运行角色的冷成本。', '',
        '## 7 实际活动、全轮预计与预算结项', '',
        f'- 报告观察时C1活动：{continuation_elapsed():.6f}秒。',
        f'- 报告观察时累计活动：{elapsed():.6f}秒；累计先导：{pilot_elapsed():.6f}秒。',
        '- 上述为报告生成时快照；最终进程退出账本还包括报告/封存尾部开销，以cost-ledger为准。', '',
        '账本摘要：', '', _table(_scalars(ledger)), '',
        '完整预计沿用下式（不因超门调整系数或删去控制）：', '',
        r'\[t_i=t_{i,OOF}^{old}+t_{i,align}^{old}+t_{i,material}^{new}+h_i,\qquad h_i\ge0.\]', '',
        r'\[D=108(1.5)\max_{source}t_i+48(1.5)\max_{outer}t_i,\]', '',
        r'\[\widehat T=T_{activity}+D+(1800+0.25D).\]', '',
        '新增目标provider/response生产初始化的净开销h尚未逐角色独立测量；本次不重复24套初始化。'
        '不含h的数值是登记公式的基础下界，不是实际运行时间的严格下界；不能把unknown报告为已测0。'
        'R2的97点兼容核验是一次性修复成本，已计入历史活动，不再乘156。', '']
    if budget:
        lines += [_table(_scalars(budget)), '', '分层外推：', '',
                  _table(pd.DataFrame(budget.get('details', []))), '',
                  '预算门：', '', _table(_scalars(budget.get('gates'))), '']
        reasons = budget.get('reasons', [])
        if reasons:
            lines += ['未放行原因：', '', '\n'.join('- '+str(value) for value in reasons), '']
    else:
        lines += ['预算结项文件尚未封存，当前不具备完整成本结论或全轮恢复资格。', '']
    lines += ['材料资格、预计完整性和执行授权是三个不同状态。'
        '72份材料全部通过也不意味着完整成本已测全，更不意味着23040秒预计门通过。'
        '预计仍超门、目标开销未知或端点未齐时均保持不可恢复；本次没有全轮启动授权。', '',
        '## 8 结论边界与下一决策点', '',
        '本轮回答的是：原匿名目标取数修复后的固定先导材料，是否与原模型训练风险精确兼容；以及既定预计政策是否允许继续。'
        '它不回答校正是否提升业务、不产生新的F1/CE/Brier、不证明协议机制的因果归因，也不把历史H变成外部盲测。', '',
        '若端点全部合格但预算未通过，应保留“材料核验完成，完整轮预算未获资格”的分开结论；'
        '若发生完整性/数值失败，保存精确pending和停止原因，不临时拟合、放宽门或自动重启。'
        '若以后希望继续，需先明确处理生产初始化未知成本与完整预算决定，另行获得用户授权。', '',
        f'- 本次运行：`{OUT}`。', f'- RR1父运行（只读）：`{PREVIOUS}`。',
        f'- CMA1原运行（只读）：`{LEGACY}`。',
        '- 全轮其余156作用域、全模型seal、源内query和实际H预测/评分均未在此有限续跑中执行。', '']
    path = DOC/'complete-report-20261021.md'
    require(path.resolve().is_relative_to(DOC.resolve()), 'C1 report outside independent DOC')
    textfile(path, '\n'.join(lines))
    write(OUT/'report/complete.json', dict(report_generation_passed=True, state=state,
          report=str(path), endpoint_records=count, explicitly_material_verified=verified,
          report_observation_activity_seconds=elapsed(),
          report_observation_continuation_seconds=continuation_elapsed(),
          full_business_evaluation_complete=False, full_experiment_started=False,
          new_query_or_H_results=False, old_stop_overwritten=False,
          metadata_only=True, report_does_not_authorize_resume=True))
    return path
