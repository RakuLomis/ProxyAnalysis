"""Metadata-only IT1-RR1 closeout report. Never import the experiment runner.

The supervisor owns the live activity clock, budget acceptance and final receipt.
This module only renders already sealed metadata. A report is not authorization
to change any budget or to resume the full experiment.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _frame(path: Path):
    import pandas as pd
    return pd.read_parquet(path) if path.exists() else pd.DataFrame()


def _atomic(path: Path, data: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def _cell(value):
    if value is None:
        return "未封存"
    if isinstance(value, float):
        if not math.isfinite(value):
            return "未封存"
        return f"{value:.10g}"
    if isinstance(value, (dict, list, tuple)):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value).replace("|", "\\|").replace("\n", " ")


def _table(rows):
    if hasattr(rows, "to_dict"):
        rows = rows.to_dict(orient="records")
    rows = list(rows or [])
    if not rows:
        return "尚无该项封存记录；缺失不视为通过，也不以零秒补齐。"
    columns = list(dict.fromkeys(key for row in rows for key in row))
    return "\n".join([
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join(["---"] * len(columns)) + " |",
    ] + ["| " + " | ".join(_cell(row.get(key)) for key in columns) + " |" for row in rows])


def _scalars(value):
    if not isinstance(value, dict):
        return []
    return [{"字段": key, "值": item} for key, item in value.items()
            if item is None or isinstance(item, (str, bool, int, float))]


def _subset(frame, columns):
    return frame[[key for key in columns if key in frame.columns]]


def _events(directory: Path):
    rows = []
    for path in sorted(directory.glob("*.json")) if directory.exists() else []:
        item = _json(path)
        rows.append(dict(file=path.name, passed=item.get("passed"),
                         state=item.get("state", item.get("status")),
                         seconds=item.get("seconds"),
                         reason=item.get("exception", item.get("reason"))))
    return rows


def _rows(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        for key in ("entries", "receipts", "rows", "scopes", "references"):
            if isinstance(value.get(key), list):
                return value[key]
        return []
    return []


def _summaries(sequences, scopes, arms):
    seq_rows, h_rows, cache_rows = [], [], []
    if not sequences.empty and all(key in sequences for key in ("kind", "version", "seconds")):
        for (kind, version), group in sequences.groupby(["kind", "version"], dropna=False):
            seq_rows.append(dict(kind=kind, version=version, sequences=len(group),
                                 seconds_mean=float(group.seconds.mean()),
                                 seconds_max=float(group.seconds.max()),
                                 seconds_sum=float(group.seconds.sum())))
    if not scopes.empty and all(key in scopes for key in ("kind", "h_seconds")):
        for kind, group in scopes.groupby("kind", dropna=False):
            h_rows.append(dict(kind=kind, scopes=len(group),
                               h_seconds_sum=float(group.h_seconds.sum()),
                               h_seconds_mean=float(group.h_seconds.mean()),
                               h_seconds_max=float(group.h_seconds.max()),
                               h_zero=int(group.h_seconds.eq(0).sum())))
    if not arms.empty and all(key in arms for key in ("version", "arm")):
        for (version, arm), group in arms.groupby(["version", "arm"], dropna=False):
            row = dict(version=version, arm=arm, builds=len(group))
            for key in ("teacher_cache_hit", "target_cache_hit", "fingerprint_verified"):
                if key in group:
                    row[key + "_true"] = int(group[key].eq(True).sum())
                    row[key + "_false"] = int(group[key].eq(False).sum())
                    row[key + "_missing"] = int(group[key].isna().sum())
            cache_rows.append(row)
    return seq_rows, h_rows, cache_rows


def _duration(value):
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        return "未封存"
    return f"{value:.6f}秒（{value / 60:.6f}分钟；{value / 3600:.6f}小时）"


def _find(value, keys):
    return next((value[key] for key in keys if key in value), None)


def report(root: Path, out: Path, doc: Path) -> Path:
    """Render only saved IT1-RR1 metadata, including a partial or failed run."""
    root, out, doc = Path(root), Path(out), Path(doc)
    contract = _json(out / "manifests/contract.json")
    reuse = _json(out / "manifests/reuse-16.json")
    preserved = _json(out / "manifests/preserved.json")
    qualification = _json(out / "manifests/qualification.json")
    tests = _json(out / "engineering/control-audit-tests.json")
    scopes = _frame(out / "timings/scope-summary.parquet")
    new_scopes = _frame(out / "timings/new-scope-summary.parquet")
    pairs = _frame(out / "timings/pairs.parquet")
    sequences = _frame(out / "timings/sequences.parquet")
    arms = _frame(out / "timings/arms.parquet")
    receipts = _json(out / "audits/sequence-receipts.json")
    receipt_rows = _rows(receipts)
    ledger = _json(out / "cost-ledger.json")
    budget = _json(out / "budget/estimate.json")
    finalization = _json(out / "finalization.json")
    stage_rows, failure_rows = _events(out / "stages"), _events(out / "failures")
    seq_summary, h_summary, cache_summary = _summaries(sequences, scopes, arms)
    status = qualification.get("state", qualification.get("status", "continuation_stopped_pending"))
    historical_audit = False
    new_audit = qualification.get("new_8_scope_access_audit_complete", False) is True
    new_activity = _find(ledger, ("rr1_activity_seconds", "continuation_seconds", "timing_seconds", "run_seconds", "elapsed_seconds"))
    activity = _find(ledger, ("activity_seconds", "cumulative_activity_seconds"))
    pilot = _find(ledger, ("pilot_seconds", "cumulative_pilot_seconds"))
    budget_rows = [
        {"预算量": "登记公式累计预计", "小时": budget.get("registered_total_hours"), "含义": "已发生累计活动＋剩余成本＋原预留"},
        {"预算量": "额外诊断包络累计预计", "小时": budget.get("envelope_total_hours"), "含义": "敏感性包络，可能与原预留重叠"},
        {"预算量": "恢复后登记剩余预计", "小时": budget.get("remaining_hours"), "含义": "不重复执行历史活动"},
        {"预算量": "恢复后包络剩余预计", "小时": budget.get("envelope_remaining_hours"), "含义": "包含额外诊断初始化敏感性"},
        {"预算量": "建议累计活动上限", "小时": budget.get("budget_requested_hours"), "含义": "尚未授权"},
        {"预算量": "对应建议预计门", "小时": budget.get("new_suggested_gate_hours"), "含义": "尚未授权，不能替代6.4小时原门"},
        {"预算量": "建议追加可用活动", "小时": budget.get("suggested_additional_hours"), "含义": "建议累计预算减已计费活动，而非从零再给一轮"},
    ]
    lines = [
        "# CMA1-IT1-RR1：安全停止、访问封存与有限续跑详细报告", "",
        "日期：2026年10月21日。范围仅为R0—R5工程修复及剩余8项目标初始化计时；不是完整业务实验。", "",
        "## 1 结论与执行边界", "",
        f"- 当前封存状态：`{status}`。",
        f"- 合并作用域{len(scopes)}/24；配对{len(pairs)}/48；有效完整序列{len(sequences)}/96；逐臂构造{len(arms)}/288。",
        f"- 本轮新增作用域{len(new_scopes)}/8；原16项按引用复用，没有重新测量。",
        f"- 新8项实际访问审计完整性：`{str(new_audit).lower()}`；历史16项完整访问审计：`false`，旧缺口没有修复。",
        "- 全部72个LR的材料与原风险资格继续来自RR1/C1；本轮没有重新训练LR、拟合Ridge、生成M8云或搜索delta。",
        "- 无论计时和工程验收是否通过，结束后停止；预算建议不是恢复完整轮的授权。", "",
        "资格标志：", "", _table(_scalars(qualification)), "",
        "完整实验预算概览：", "", _table(budget_rows), "",
        "## 2 历史断点、复用与不可修复的审计限制", "",
        "原CMA1、RR1、C1及IT1停止均保留。旧IT1保守计费915.395986566秒，超过其900秒上限15.395986566秒；"
        "本轮没有将旧停止改成通过，没有扣除旧中断间隔，也没有将旧记录重命名为新的预算额度。", "",
        "旧IT1保存65段三臂序列、195次构造，其中仅64段/192次属于完整16个作用域。"
        "第65段为`source/f0/trojan/G2/i0/vmess`的孤立old AB序列，原样保留，但不与本轮另一进程的新序列拼接。"
        "本轮只对该待办作用域及其余7项完整重测AB/BA，因此成功合并应为16＋8项、32＋16配对、64＋32序列、192＋96构造。", "",
        "旧IT2没有完整封存实际访问日志。旧16项的指纹、缓存与文件哈希可以支持数值计时复用，"
        "但不能据此补造零越权日志。本轮新日志只覆盖本轮实际完成的序列；API日志也不是操作系统级全访问证明。", "",
        "旧结果引用摘要：", "", _table(_scalars(reuse)), "",
        "旧结果逐项引用（含来源与审计级别）：", "", _table(_rows(reuse)), "",
        "旧代码、账本、停止、报告和计时表保全：", "", _table(_scalars(preserved)), "",
        "## 3 授权、冻结内容与数据权限", "",
        "用户授权本轮最多900秒活动并计入原累计，将累计先导上限调整为5700秒（95分钟）。"
        "完整轮累计28800秒（8小时）和预计门23040秒（6.4小时）不变；本轮不启动完整实验。", "",
        "父账本继承累计活动4651.995934466395秒、累计先导4651.995936966414秒。"
        "旧IT1的915.395986566秒已经包含在父累计中，不能再重复计入，也不能从本轮起重置累计时钟。", "",
        "任务仍为SS/VLESS/Trojan/VMess四TCP部署、30全局内容、四重复、480访问、六业务和五折内容隔离。"
        "特征为167维H96＋T11＋Q60；原CC1核/残差/必要可行域、M8云、12维delta、搜索、权重、槽位、尺度、正则和bias政策不变。"
        "原LR最大梯度≤1e-5及目标/梯度重放误差≤1e-10等门均未修改。", "",
        "只消费允许C范围的已封存云、教师及目标依赖；历史P-Group的paired post仅comparison-only，"
        "新版匿名路径仍只读C-group-post。禁止实际H-pre、目标U训练两侧数值、query/H数值与业务评分；"
        "本轮不启用历史合同中封存后query-pre离线诊断权限。", "",
        "合同：", "", _table(_scalars(contract)), "",
        "## 4 R0—R5修复与实际执行记录", "",
        "| 阶段 | 本轮工作 | 不执行 |", "| --- | --- | --- |",
        "| R0 | 校验16项引用、排除孤立序列、继承账本、固定8项清单 | 不重测旧16项、不重做72个LR风险 |",
        "| R1 | 独立协调器、合作停止、实时父时钟、预算准入与收尾预留 | 不依赖终端Ctrl+C常规停止 |",
        "| R2 | read-intent与实际访问分离，序列日志及持久回执提交 | 不以intent冒充已观察读取 |",
        "| R3 | 合成资源/假时钟故障验收 | 不重复科学/CUDA数学研究 |",
        "| R4 | 只补固定8项，AB/BA及三臂顺序不变 | 不生成云、不拟合模型、不改目标 |",
        "| R5 | 合并、预计、报告及最终账本，随后停止 | 不promotion、不H/query预测、不启动全轮 |", "",
        "工程/故障验收：", "", _table(_scalars(tests)), "",
        "工程测试逐项：", "", _table(_rows(tests)), "",
        "实际阶段：", "", _table(stage_rows), "",
        "异常或停止记录：", "", _table(failure_rows), "",
        "## 5 安全停止、持续记账与访问回执", "",
        "协调器拥有持续运行的单调时钟，覆盖导入、spawn、setup、数值、同步、哈希、日志、报告和封存；"
        "父子并发wall time不重复相加。每5秒及安全边界写账本，worker正常或异常退出都不等于协调器的封存工作结束。", "",
        "总活动900秒、累计先导5700秒及完整累计28800秒同时检查；至少预留120秒收尾。"
        "到活动780秒不再开启新数值序列；作用域准入还需容纳该类完整保守工作量和收尾。"
        "合作停止等待当前安全序列提交，30秒无响应才升级隔离；未提交in-flight序列保持pending。"
        "约890秒前结束可推迟报告工作，不能为了文档强行越界。", "",
        "每个序列先提交read-intent（只表示授权/计划），计时中保留原轻量实际访问收集，"
        "CUDA同步后提交实际事件增量、缓存、指纹与计时；协调器持久化journal并返回SHA回执后才允许下一序列。"
        "日志失败、IPC失败或回执校验失败停止，不把缺失写成零访问。所有审计fsync和汇总在原计时窗口外执行。", "",
        f"当前封存序列回执条数：{len(receipt_rows)}。新作用域获得访问资格仍以qualification与各回执共同通过为准，"
        "不能仅凭文件存在、worker退出码0或报告生成成功判定。", "",
        "序列级回执：", "", _table(receipt_rows), "",
        "## 6 计时边界、路径、缓存与兼容性", "",
        "旧align_seconds已包含旧初始化，所以预算只新增同边界new−old净差，不直接叠加新版完整耗时。"
        "同一作用域第一轮AB（old→new），第二轮BA（new→old）；版本内三臂固定P-Align→P-GroupAlign→G-Align，"
        "不挑最快轮次，不在两版间插入97候选搜索，不逐臂清空缓存。", "",
        "旧/新模块、teacher/target缓存及输出隔离；保持相同prepare后哈希状态。"
        "teacher应首次miss后两次hit，新版target为paired miss、anonymous miss、anonymous hit，consumer固定alignment。"
        "不清空OS缓存，不称真实磁盘cold；未改变原CUDA FP64路径与指纹规则。生产指纹仍在计时内，证书比较在窗口外。", "",
        "逐臂缓存及指纹：", "", _table(cache_summary), "",
        "完整序列分层耗时：", "", _table(seq_summary), "",
        "净增量分层：", "", _table(h_summary), "",
        "新增8项逐项结果（秒）：", "",
        _table(_subset(new_scopes, ["role_id", "kind", "role_target", "query_deployment", "old_AB", "new_AB", "delta_AB", "old_BA", "new_BA", "delta_BA", "h_seconds", "access_audit_complete", "measured_in_run"])), "",
        "完整24项合并表（秒）：", "",
        _table(_subset(scopes, ["role_id", "kind", "role_target", "query_deployment", "old_AB", "new_AB", "delta_AB", "old_BA", "new_BA", "delta_BA", "h_seconds", "access_audit_complete", "historical_access_audit_complete", "measured_in_run"])), "",
        "role_target是角色组织字段，query_deployment是源内伪目标实际部署，两者不能混称某协议测试成绩。"
        "本轮没有任何业务评分，不能由计时结果推导F1或业务收益。", "",
        "48个有效配对：", "",
        _table(_subset(pairs, ["role_id", "kind", "round", "order", "old_seconds", "new_seconds", "signed_delta", "measured_in_run"])), "",
        r"\[\Delta_{i,k}=t^{new}_{i,k}-t^{old}_{i,k},\qquad h_i=\max(0,\Delta_{i,AB},\Delta_{i,BA}).\]", "",
        "h是两次有符号净差的非负最大值，不是新版初始化总耗时，也不是置信上界。"
        "缺失作用域不填均值/零；旧16项的h不重新估计，也不外推给新8项。", "",
        "## 7 活动账本、收尾与预算验收", "",
        f"- 当前已封存本轮活动观测：{_duration(new_activity)}。",
        f"- 累计活动观测：{_duration(activity)}。",
        f"- 累计先导观测：{_duration(pilot)}。",
        "- 以上为报告读取账本时的观测点，可能早于最后原子提交；最终cost-ledger与finalization receipt为权威。",
        "- 不使用任意固定5秒冻结整个收尾；报告、同步、封存的实际成本仍由父协调器持续采样。"
        "若最后提交存在尚未采样区间，必须在finalization中明确边界，不能将报告快照冒充精确退出秒数。", "",
        "账本字段：", "", _table(_scalars(ledger)), "",
        "最终封存回执（若尚未生成，则本报告不声称最终预算已通过）：", "", _table(_scalars(finalization)), "",
        "本轮没有训练吞吐实验。文件哈希、I/O、CPU准备和CUDA聚合混合wall time，不通过额外并发或额外预热改变原匹配计时语义。", "",
        "## 8 完整实验预计与尚待批准的预算建议", "",
        "登记公式及既有计时行保持不变：", "",
        r"\[b_i=t^{old}_{i,OOF}+t^{old}_{i,align}+t^{C1}_{i,material},\qquad t_i=b_i+h_i.\]", "",
        r"\[D=108(1.5)\max_{source}t_i+48(1.5)\max_{outer}t_i.\]", "",
        r"\[\widehat T_{registered}=A_{end}+D+(1800+0.25D).\]", "",
        "108及48为剩余source/outer作用域，本轮没有执行它们。原1.5系数和1800＋0.25D预留不因超门而调整。"
        "剩余预计为D＋1800＋0.25D，不能再把历史/本轮活动重复执行或加一次。", "",
        r"\[E_{diag}=120\max_{source}h_i+60\max_{outer}h_i,\qquad \widehat T_{envelope}=\widehat T_{registered}+E_{diag}.\]", "",
        "额外包络可能与原预留重叠；它不是M64全流程实测。LR、未来难角色、I/O、预测、评分、报告等并未全部逐项测量，"
        "因此即使24项初始化输入补齐，all_runtime_components_measured仍为false。该预计是登记规划量，不保证实际墙钟。", "",
        "预算明细：", "", _table(_scalars(budget)), "",
        "分层外推：", "", _table(budget.get("details", [])), "",
        "现行门检查：", "", _table(_scalars(budget.get("gates", {}))), "",
        r"\[B_{request}=0.5\left\lceil2\frac{\widehat T_{envelope}(hours)}{0.8}\right\rceil\;hours,\quad G_{request}=0.8B_{request}.\]", "",
        "建议的追加可用活动为B_request减最终累计实耗，不是从零重置完整轮。"
        "新预算与预计门仅为申请建议，原8小时/6.4小时仍约束执行。无论预算建议落在哪一档，都不自动启动完整实验。", "",
        "预算原因：", "", _table([{"原因": value} for value in budget.get("reasons", [])]), "",
        "## 9 结项判定与下一决策点", "",
        "应独立区分：计时输入是否补齐、新8项访问回执是否完整、旧文件是否保全、本轮900秒与累计95分钟是否通过、"
        "原完整8小时/6.4小时门是否通过，以及用户是否批准完整恢复。前五者中的任一文件存在都不代替其余条件。", "",
        "若24项完成可将target_init_inputs_complete及registered_estimate_inputs_complete记为true，"
        "同时继续保持historical_16_scope_access_audit_complete=false、all_runtime_components_measured=false、full_restart_allowed=false。"
        "未齐则保留精确pending，不由报告自动补齐资格。", "",
        "本轮只提供有限工程/计时证据，没有新的F1、CE、Brier、混淆矩阵或分类贡献结论；"
        "不会重写旧结果，也不把历史数据的内部复核称为外部盲测。下一步需用户另行确认累计预算及完整恢复合同。", "",
        "## 10 产物索引", "",
        f"- 当前仓库：`{root}`。", f"- 本轮输出：`{out}`。", f"- 详细报告：`{doc / 'complete-report-20261021.md'}`。",
        "- 断点与保全：manifests/contract.json、reuse-16.json、preserved.json、qualification.json。",
        "- 控制与访问：engineering/control-audit-tests.json、audits/sequence-receipts.json及序列journal/intent。",
        "- 计时：timings/new-scope-summary.parquet、scope-summary.parquet、pairs.parquet、sequences.parquet、arms.parquet。",
        "- 预算与收尾：cost-ledger.json、budget/estimate.json、finalization.json、stages/、failures/。", "",
    ]
    path = doc / "complete-report-20261021.md"
    payload = "\n".join(lines)
    _atomic(path, payload)
    marker = dict(report_generation_passed=True, report=str(path), state=status,
                  report_sha256=hashlib.sha256(payload.encode("utf-8")).hexdigest(),
                  recorded_scopes=len(scopes), new_scopes=len(new_scopes),
                  recorded_pairs=len(pairs), recorded_sequences=len(sequences),
                  recorded_arm_builds=len(arms), receipt_count=len(receipt_rows),
                  historical_access_audit_complete=historical_audit,
                  new_8_scope_access_audit_complete=new_audit,
                  new_model_fits=0, new_query_or_H_results=False,
                  full_experiment_started=False, full_restart_allowed=False,
                  report_does_not_authorize_budget_change=True,
                  cost_snapshot_precedes_finalization=not bool(finalization),
                  metadata_only=True)
    _atomic(out / "report/complete.json", json.dumps(marker, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    return path
