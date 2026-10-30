"""PVD1 descriptive report from its own sealed derivative tables only.

This module cannot generate data, fit a model or read query/H packages.  All
scientific calculations here are scalar summaries of the completed PVD1 tables.
"""
from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path
import hashlib
import json
import math
import os

import numpy as np
import pandas as pd


MATERIALS = ("SRC-RP0", "SRC-RG0")
ID = ["source_task_id", "material", "seed", "class_id"]
NESTED = ["T_deployment", "T_content_given_deployment",
          "T_parent_given_deployment_content"]


def _fs(path):
    text = str(Path(path).absolute())
    if os.name == "nt" and not text.startswith("\\\\?\\"):
        text = "\\\\?\\UNC\\" + text[2:] if text.startswith("\\\\") else "\\\\?\\" + text
    return Path(text)


def _sha(path):
    digest = hashlib.sha256()
    with _fs(path).open("rb") as handle:
        for block in iter(lambda: handle.read(2 ** 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _require(value, message):
    if not bool(value):
        raise RuntimeError("PVD1 report: " + message)


def _clean(value):
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    if isinstance(value, (tuple, list, np.ndarray)):
        return [_clean(x) for x in value]
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, Path):
        return str(value)
    return value


def _new_bytes(path, content):
    """Existing equal output is reusable; unequal output is never overwritten."""
    path = _fs(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        _require(path.read_bytes() == content, "refuse overwriting unequal report output " + str(path))
        return
    with path.open("xb") as handle:
        handle.write(content)


def _json(path, value):
    _new_bytes(path, (json.dumps(_clean(value), ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8"))


def _frame(path, frame):
    buffer = BytesIO()
    frame.to_parquet(buffer, index=False)
    _new_bytes(path, buffer.getvalue())


def _csv(path, frame):
    _new_bytes(path, frame.to_csv(index=False, lineterminator="\n").encode("utf-8-sig"))


def _fmt(value):
    if value is None or (isinstance(value, (float, np.floating)) and not math.isfinite(float(value))):
        return "NA"
    if isinstance(value, (bool, np.bool_)):
        return "是" if value else "否"
    if isinstance(value, (float, np.floating)):
        return f"{float(value):.6e}" if 0 < abs(float(value)) < 1e-4 else f"{float(value):.6f}"
    return str(value).replace("|", "\\|").replace("\n", " ")


def _table(frame, columns=None, limit=None):
    if not isinstance(frame, pd.DataFrame):
        frame = pd.DataFrame(frame)
    if len(frame) == 0:
        return "该口径无记录。"
    columns = [c for c in (columns or frame.columns.tolist()) if c in frame]
    source = frame[columns]
    if limit is not None:
        source = source.head(limit)
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
    for row in source.itertuples(index=False, name=None):
        lines.append("| " + " | ".join(_fmt(x) for x in row) + " |")
    if len(source) < len(frame):
        lines.extend(["", f"正文按固定顺序展示{len(source)}/{len(frame)}行；完整表保留全部分项。"])
    return "\n".join(lines)


def _tasks(cfg):
    values = cfg.get("tasks", cfg.get("source_tasks"))
    _require(isinstance(values, (dict, list)), "task registry missing")
    if isinstance(values, dict):
        return list(values)
    return [str(x["id"]) if isinstance(x, dict) else str(x) for x in values]


def _read_task(root, out, task_id):
    directory = Path(out) / "tasks" / task_id
    receipt_path = directory / "complete.json"
    receipt = json.loads(_fs(receipt_path).read_text(encoding="utf-8-sig"))
    _require(receipt.get("passed") is True and isinstance(receipt.get("files"), dict), "unaccepted task receipt " + task_id)
    _require(receipt.get("source_task_id") == task_id, "task receipt identity mismatch " + task_id)
    tables = []
    for name in ("cells", "parents", "scores"):
        path = directory / (name + ".parquet")
        key = path.relative_to(root).as_posix()
        expected = receipt["files"].get(key)
        if expected is None:
            # Receipts may use absolute paths, but basename-only matching is
            # intentionally not permitted.
            for candidate, digest in receipt["files"].items():
                full = Path(candidate)
                if not full.is_absolute():
                    full = Path(root) / full
                if _fs(full).resolve() == _fs(path).resolve():
                    _require(expected is None, "ambiguous derivative authority")
                    expected = digest
        _require(isinstance(expected, str) and _sha(path) == expected, "unbound/changed derivative " + key)
        frame = pd.read_parquet(_fs(path))
        _require("source_task_id" in frame and set(frame.source_task_id) == {task_id},
                 "derivative task identity mismatch " + key)
        tables.append(frame)
    return tables


def _summary(frame, by):
    """Average U/seed strata inside task first, then give each task equal mass."""
    numeric = [x for x in ["T_T", "T_B", "T_W", "rho_B", "rho_W", *NESTED] if x in frame]
    first_keys = list(dict.fromkeys(["source_task_id", *by]))
    means = frame.groupby(first_keys, dropna=False, sort=True)[numeric].mean().reset_index()
    result = means.groupby(by, dropna=False, sort=True)[numeric].mean().reset_index()
    support = frame.groupby(by, dropna=False, sort=True).agg(cells=("T_T", "size"), tasks=("source_task_id", "nunique")).reset_index()
    sums = frame.groupby(by, dropna=False, sort=True)[["T_T", "T_B", "T_W"]].sum().reset_index()
    sums["rho_B_trace_weighted"] = np.where(sums.T_T > 1e-12, sums.T_B / sums.T_T, np.nan)
    sums["rho_W_trace_weighted"] = np.where(sums.T_T > 1e-12, sums.T_W / sums.T_T, np.nan)
    result = result.merge(support, on=by, validate="one_to_one").merge(sums[by + ["rho_B_trace_weighted", "rho_W_trace_weighted"]], on=by, validate="one_to_one")
    result = result.rename(columns={"rho_B": "rho_B_macro", "rho_W": "rho_W_macro"})
    return result


def _parent_distribution(parents):
    keys = ["source_task_id", "material", "parent_token", "content_id", "source_deployment", "class_id", "label_id"]
    per_parent = parents.groupby(keys, dropna=False, sort=True).agg(within_trace=("within_trace", "mean"),
                within_contribution=("within_contribution", "mean"), between_contribution=("between_contribution", "mean")).reset_index()
    records = []
    for (material, label), part in per_parent.groupby(["material", "label_id"], sort=True):
        values = part.within_trace.to_numpy(float)
        records.append(dict(material=material, label_id=label, task_parent_exposures=len(part),
                            median=float(np.median(values)), Q25=float(np.quantile(values, .25)), Q75=float(np.quantile(values, .75)),
                            Q90=float(np.quantile(values, .90)), maximum=float(np.max(values)), mean=float(np.mean(values))))
    return per_parent, pd.DataFrame(records)


def _source_deployments(parents):
    keys = ["source_task_id", "material", "seed", "class_id", "label_id", "source_deployment"]
    records = []
    for identity, part in parents.groupby(keys, sort=True, dropna=False):
        p = part.mass.to_numpy(float)
        p = p / p.sum()
        means = np.stack(part.mean_phi.map(lambda x: np.asarray(x, dtype=float)).tolist())
        mean = p @ means
        between = float(p @ np.square(means - mean).sum(1))
        within = float(p @ part.within_trace.to_numpy(float))
        total = between + within
        row = dict(zip(keys, identity))
        row.update(T_T=total, T_B=between, T_W=within, rho_B=between / total if total > 1e-12 else np.nan,
                   rho_W=within / total if total > 1e-12 else np.nan, parents=len(part))
        records.append(row)
    return pd.DataFrame(records)


def _support(parents):
    # A parent token is a registered key. Without an independent identity
    # certificate it is not relabelled as a count of unique physical visits.
    exposure = parents.drop_duplicates(["source_task_id", "material", "seed", "parent_token"])
    source = parents.drop_duplicates(["source_task_id", "parent_token", "content_id", "source_deployment"])
    identities = source.drop_duplicates(["parent_token", "content_id", "source_deployment"])
    records = [dict(scope="all", parent_seed_material_exposures=len(exposure), task_parent_exposures=len(source),
                    distinct_registered_parent_keys=source.parent_token.nunique(),
                    distinct_registered_parent_content_deployment_keys=len(identities),
                    distinct_contents=source.content_id.nunique(), source_deployments=source.source_deployment.nunique(),
                    tasks=source.source_task_id.nunique())]
    for deployment, part in source.groupby("source_deployment", sort=True):
        records.append(dict(scope=deployment, parent_seed_material_exposures=int((exposure.source_deployment == deployment).sum()),
                            task_parent_exposures=len(part), distinct_registered_parent_keys=part.parent_token.nunique(),
                            distinct_registered_parent_content_deployment_keys=len(part.drop_duplicates(["parent_token", "content_id", "source_deployment"])),
                            distinct_contents=part.content_id.nunique(), source_deployments=1, tasks=part.source_task_id.nunique()))
    overlap = source.groupby(["parent_token", "content_id", "source_deployment"], sort=True).agg(task_exposures=("source_task_id", "nunique")).reset_index()
    return pd.DataFrame(records), overlap


def _plots(doc, overall, business, distribution, score_summary, paired_summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figures = Path(doc) / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    produced = []

    def finish(fig, name):
        buffer = BytesIO()
        fig.savefig(buffer, format="png", dpi=180, bbox_inches="tight", metadata={"Software": "PVD1 frozen diagnostic"})
        plt.close(fig)
        path = figures / name
        _new_bytes(path, buffer.getvalue())
        produced.append(path)

    x = np.arange(len(overall))
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.5))
    for ax, columns, label in [(axes[0], ["T_B", "T_W"], "Trace (original units)"),
                                (axes[1], ["rho_B_macro", "rho_W_macro"], "Macro fraction")]:
        ax.bar(x, overall[columns[0]], label="Between parents", color="#2878a5")
        ax.bar(x, overall[columns[1]], bottom=overall[columns[0]], label="Within M8", color="#ee9955")
        ax.set_xticks(x, overall.material)
        ax.set_ylabel(label)
        ax.spines[["right", "top"]].set_visible(False)
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    finish(fig, "between-within-overview.png")

    labels = sorted(business.label_id.unique())
    short = {v: v.replace("developer.mozilla.org", "MDN").replace("youtube.com", "YouTube").replace("wikipedia.org", "Wikipedia").replace("::", " / ") for v in labels}
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    for j, material in enumerate(MATERIALS):
        part = business[business.material == material].set_index("label_id").reindex(labels)
        xx = np.arange(len(labels))
        axes[j].bar(xx, part.T_B, color="#2878a5", label="Between")
        axes[j].bar(xx, part.T_W, bottom=part.T_B, color="#ee9955", label="Within")
        axes[j].set_xticks(xx, [short[v] for v in labels], rotation=60, ha="right", fontsize=8)
        axes[j].set_title(material)
        axes[j].set_ylabel("Trace")
        axes[j].spines[["right", "top"]].set_visible(False)
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    finish(fig, "business-between-within.png")

    fig, ax = plt.subplots(figsize=(8, 3.6))
    for j, material in enumerate(MATERIALS):
        part = distribution[distribution.material == material].set_index("label_id").reindex(labels)
        xx = np.arange(len(labels)) + (j - .5) * .20
        ax.errorbar(xx, part["median"], yerr=[part["median"] - part.Q25, part.Q75 - part["median"]],
                    fmt="o", capsize=4, label=material)
        ax.plot(xx, part.Q90, "_", color=f"C{j}")
    ax.set_xticks(np.arange(len(labels)), [short[v] for v in labels], rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("Per-parent within-M8 trace")
    ax.set_title("Median / IQR; horizontal mark = Q90 (seed-averaged)")
    ax.legend(fontsize=8)
    ax.spines[["right", "top"]].set_visible(False)
    fig.tight_layout()
    finish(fig, "parent-within-distribution.png")

    fig, ax = plt.subplots(figsize=(8, 3.6))
    part = paired_summary.set_index("label_id").reindex(labels)
    xx = np.arange(len(labels))
    ax.bar(xx - .18, part.delta_T_B, width=.36, label="Between: P-G", color="#2878a5")
    ax.bar(xx + .18, part.delta_T_W, width=.36, label="Within: P-G", color="#ee9955")
    ax.axhline(0, color="black", linewidth=.7)
    ax.set_xticks(xx, [short[v] for v in labels], rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("Trace difference (P minus G)")
    ax.legend(fontsize=8)
    ax.spines[["right", "top"]].set_visible(False)
    fig.tight_layout()
    finish(fig, "paired-group-components.png")

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
    for ax, rule in zip(axes, ("J", "F")):
        part = score_summary[score_summary.rule == rule].set_index("material").reindex(MATERIALS)
        xx = np.arange(len(part))
        ax.bar(xx, part.T_B, label="Between", color="#2878a5")
        ax.bar(xx, part.T_W, bottom=part.T_B, label="Within", color="#ee9955")
        ax.set_xticks(xx, MATERIALS)
        ax.set_title(rule + " frozen spectral branch")
        ax.set_ylabel("Class-contrast score covariance trace")
        ax.spines[["right", "top"]].set_visible(False)
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    finish(fig, "frozen-spectral-score-decomposition.png")
    return produced


def generate(root, out, doc, cfg, completed_receipts, budget, gpu_summary):
    root, out, doc = Path(root), Path(out), Path(doc)
    ids = _tasks(cfg)
    _require(len(ids) == 120 and len(set(ids)) == 120, "full diagnostic requires all fixed 120 tasks")
    pieces = [_read_task(root, out, task_id) for task_id in ids]
    cells = pd.concat([x[0] for x in pieces], ignore_index=True)
    parents = pd.concat([x[1] for x in pieces], ignore_index=True)
    scores = pd.concat([x[2] for x in pieces], ignore_index=True)
    required = {
        "cells": (cells, {*ID, "label_id", "query_deployment", "T_T", "T_B", "T_W", "rho_B", "rho_W", *NESTED}),
        "parents": (parents, {*ID, "label_id", "parent_token", "content_id", "source_deployment", "mass",
                              "within_trace", "within_contribution", "between_contribution", "mean_phi"}),
        "scores": (scores, {*ID, "rule", "T_T", "T_B", "T_W", "rho_B", "rho_W", "old_covariance_error"})}
    for name, (frame, columns) in required.items():
        _require(columns <= set(frame.columns), name + " schema missing: " + ", ".join(sorted(columns - set(frame.columns))))
    _require(len(cells) == 1440 and len(parents) == 34560 and len(scores) == 2880, "full derivative row counts")
    _require(not cells.duplicated(ID).any() and not parents.duplicated(ID + ["parent_token"]).any()
             and not scores.duplicated(ID + ["rule"]).any(), "duplicate scientific units")
    _require(set(cells.material) == set(MATERIALS) and set(scores.rule) == {"J", "F"}, "fixed scientific matrix")
    _require(cells.groupby("source_task_id").size().eq(12).all()
             and parents.groupby(ID).size().eq(24).all(), "balanced U/seed/parent support")

    overall = _summary(cells, ["material"])
    business = _summary(cells, ["material", "label_id"])
    deployments = _summary(cells, ["material", "query_deployment"])
    seed = _summary(cells, ["material", "seed"])
    detailed = _summary(cells, ["material", "label_id", "query_deployment", "seed"])
    score_summary = _summary(scores, ["material", "rule"])
    per_parent, parent_distribution = _parent_distribution(parents)
    source_deployment = _source_deployments(parents)
    source_deployment_summary = _summary(source_deployment, ["material", "source_deployment"])
    support, overlap = _support(parents)

    compare_keys = ["source_task_id", "seed", "class_id", "label_id", "query_deployment"]
    p = cells[cells.material == MATERIALS[0]][compare_keys + ["T_T", "T_B", "T_W"]]
    g = cells[cells.material == MATERIALS[1]][compare_keys + ["T_T", "T_B", "T_W"]]
    paired = p.merge(g, on=compare_keys, suffixes=("_P", "_G"), validate="one_to_one")
    for name in ("T_T", "T_B", "T_W"):
        paired["delta_" + name] = paired[name + "_P"] - paired[name + "_G"]
    paired["difference_identity_error"] = abs(paired.delta_T_T - paired.delta_T_B - paired.delta_T_W)
    _require(paired.difference_identity_error.max() <= 1e-10, "P/G difference additivity")
    paired_summary = paired.groupby("label_id", sort=True)[["delta_T_T", "delta_T_B", "delta_T_W"]].mean().reset_index()

    tables = out / "tables"
    doc_tables = doc / "tables"
    for directory in (tables, doc_tables):
        _fs(directory).mkdir(parents=True, exist_ok=True)
    large = {"spectral-parent-view-decomposition": cells, "parent-detail": parents,
             "frozen-spectral-score-decomposition": scores, "parent-source-deployment-decomposition": source_deployment}
    small = {"overall": overall, "business": business, "query-deployment": deployments, "seed": seed,
             "dispersion-by-business-deployment-seed": detailed, "frozen-spectral-score-summary": score_summary,
             "parent-within-distribution": parent_distribution, "source-deployment-summary": source_deployment_summary,
             "paired-group-component-comparison": paired, "paired-group-business-summary": paired_summary,
             "support-and-overlap": support, "registered-parent-overlap": overlap}
    for name, frame in large.items():
        _frame(tables / (name + ".parquet"), frame)
    for name, frame in small.items():
        _csv(tables / (name + ".csv"), frame)
        _csv(doc_tables / (name + ".csv"), frame)
    for name, frame in large.items():
        # Long vector columns stay in Parquet; CSV main table is scalar-only.
        if name == "spectral-parent-view-decomposition":
            scalar = frame[[c for c in frame if not any(isinstance(v, (list, np.ndarray, tuple)) for v in frame[c].head(1))]]
            _csv(doc_tables / (name + ".csv"), scalar)
    _plots(doc, overall, business, parent_distribution, score_summary, paired_summary)

    numerical_columns = [c for c in cells if any(x in c for x in ("error", "residual"))]
    numerical = [{"check": c, "maximum": float(pd.to_numeric(cells[c], errors="coerce").max())} for c in numerical_columns
                 if pd.to_numeric(cells[c], errors="coerce").notna().any()]
    score_error = float(scores.old_covariance_error.max()) if "old_covariance_error" in scores else None
    activity = next((budget.get(k) for k in ("activity_seconds", "cumulative_activity_seconds", "cumulative_seconds", "elapsed_seconds")
                     if isinstance(budget, dict) and isinstance(budget.get(k), (float, int))), None)
    count_receipts = len(completed_receipts) if completed_receipts is not None else len(ids)
    report = []
    add = report.append
    add("# PVD1完整诊断报告：父访问之间与同父M8内部的谱散布\n")
    add("状态：完整120个源内作用域已完成冻结诊断。本报告只读取PVD1自行封存的派生表，不重新生成、训练或评价query／H。\n")
    add("## 1. 研究问题与主要发现\n")
    for row in overall.to_dict("records"):
        dominant = "同父八视图内部" if row["T_W"] > row["T_B"] else "不同父访问之间"
        add(f"- **{row['material']}**：总谱trace {_fmt(row['T_T'])}，父间 {_fmt(row['T_B'])}，父内 {_fmt(row['T_W'])}；"
            f"宏平均父内占比 {100 * row['rho_W_macro']:.2f}%，按总trace加权占比 {100 * row['rho_W_trace_weighted']:.2f}%。"
            f"在此固定经验分布的汇总中，较大部分来自{dominant}。")
    add("\n上述结果描述现有M8，不把任何组成称为无用噪声，也不预先主张压缩方差会提高业务识别。完整分项而非局部RMSE决定本轮诊断内容。\n")
    add("## 2. 实验设计与固定配置\n")
    add(_table([dict(item="源内任务／父角色", value="120／60"), dict(item="材料", value="SRC-RP0、SRC-RG0最终训练材料"),
                    dict(item="频率seed", value="2026102701、2026102702、2026102703"), dict(item="每单元", value="同任务、同材料、同seed、同U业务"),
                    dict(item="每业务支持", value="3内容×2源部署×4重复＝24父；每父8视图"), dict(item="主单元／父明细／谱分数单元", value="1440／34560／2880"),
                    dict(item="既有M8行暴露／view-seed计算行", value="92160／276480；均非新增观测"),
                    dict(item="算法与数值", value="冻结167维原坐标、cos32/sin32、64维phi、CUDA float64"),
                    dict(item="新训练／新生成／新业务评价", value="全部为0")]))
    add("\n每生成U行沿用1/1152质量，一个业务质量1/6；业务内归一后父质量1/24、视图条件质量1/8。"
        "C48不混入M8。使用分类器实际消费的最终共同平移材料；原x平移不改变父内x差，但会改变非线性谱空间，故没有用平移前缓存替代。\n")
    add("## 3. 具体执行步骤与验收\n")
    add("1. 从已完成STV1生产者建立输入清单，核验任务、缓存成员、SHA和训练fingerprint。\n"
        "2. 合成验收加权总体协方差、父／视图重排、复制质量、M=1、嵌套分解、线性投影及CPU/CUDA一致性。\n"
        "3. 原固定12任务先导完成工程与计时验收，不按父内／父间谁更大或P/G优劣放行。\n"
        "4. 核验兼容后复用先导、补足其余108任务；每任务逐视图冻结Phi前向，封存父明细与完整矩阵。\n"
        "5. 与既有training-feature-moments及training-score-moments重放，全部任务封存后统一描述汇总。\n"
        "6. 导出本报告与Python静态图，不打开source-query、实际H或目标U训练数值。\n")
    add("协方差全部采用原质量归一后的总体定义，未使用n−1修正。每个单元核验 `C_T=C_B+C_W`；"
        "单位Phi同时核验 `tr(C_T)=1−||mu||²`、`tr(C_W)=sum p_i(1−||mu_i||²)`。"
        "完整矩阵、trace与旧矩误差门为1e−10×max(1,参考绝对尺度)，Phi单位范数门1e−12。近零总trace的比例记NA。\n")
    add(_table(numerical))
    add(f"\n冻结谱分数旧矩最大差：{_fmt(score_error)}。全部{count_receipts}份任务完成记录构成报告范围；原实验停止记录及历史审计缺口保持不变。\n")
    add("## 4. 主结果：总量与占比\n")
    add(_table(overall))
    add("\n先在每任务内等权平均两个U业务和三seed，再对120任务等权。由于合同矩阵完整且平衡，这与1440单元按材料直接平均一致。"
        "宏平均占比先算每单元比例再平均；trace加权占比为sum(T_W)/sum(T_T)，两者不能互换。\n")
    add("![父间父内总览](figures/between-within-overview.png)\n")
    add("## 5. 业务、作用域与seed分项\n")
    add(_table(business, ["material", "label_id", "T_T", "T_B", "T_W", "rho_W_macro", "rho_W_trace_weighted", "tasks"]))
    add("\n![业务分项](figures/business-between-within.png)\n")
    add(_table(deployments, ["material", "query_deployment", "T_T", "T_B", "T_W", "rho_W_macro", "tasks"]))
    add("\n`query_deployment`仅标识映射的伪目标作用域；本轮没有读query作测试。父访问的实际原源部署在后表的`source_deployment`中。`role_target`仅组织父角色。\n")
    add(_table(seed, ["material", "seed", "T_T", "T_B", "T_W", "rho_W_macro"]))
    add("\n完整业务×作用域×seed分项见`tables/dispersion-by-business-deployment-seed.csv`，没有据结果筛选业务或频率。\n")
    add("## 6. P／G总散布差由什么构成\n")
    add(_table(paired_summary))
    add("\n差值方向为P−G；每单元均核验delta_T=delta_B+delta_W。负值只表示该组成较小，不表示它带来正向业务贡献。"
        "父键在同作用域内对齐；没有假定P/G同编号view共享相同随机残差。\n")
    add("![P与G的组成差](figures/paired-group-components.png)\n")
    add("## 7. 父内变化是否集中，父间结构在哪一层\n")
    add(_table(parent_distribution, ["material", "label_id", "median", "Q25", "Q75", "Q90", "maximum", "task_parent_exposures"]))
    add("\n父内分布先对同任务、同材料、同父的三seed trace求均值，再计算分位数；父在不同任务中的重复暴露仍保留并明确标注，不能视为独立抽样。\n")
    add("![父内散布分布](figures/parent-within-distribution.png)\n")
    nested_columns = ["material", "T_B", *[x for x in NESTED if x in overall]]
    add(_table(overall, nested_columns))
    add("\n父间继续按部署→部署内内容→部署内容内父访问的固定顺序分解。部署与内容是交叉结构，"
        "此处是登记顺序下的嵌套描述，不是唯一ANOVA主效应，不是因果协议方差。\n")
    add(_table(source_deployment_summary, ["material", "source_deployment", "T_T", "T_B", "T_W", "rho_W_macro", "tasks"]))
    add("\n因此，父间较大并不能单独定位为条件中心预测误差；其中还含内容、源部署与真实重复访问差异。\n")
    add("## 8. 既有J／F读出实际使用的谱方向\n")
    add(_table(score_summary, ["material", "rule", "T_T", "T_B", "T_W", "rho_W_macro", "rho_W_trace_weighted"]))
    add("\n![冻结谱读出分项](figures/frozen-spectral-score-decomposition.png)\n")
    add("对每个冻结V，以A=P6V计算AC_TAᵀ、AC_BAᵀ、AC_WAᵀ，并与旧Fourier_covariance重放。"
        "这里仅是谱分支六类对比分数的散布；完整logits另有线性项及交叉协方差，不能把该比例写成完整错误贡献率。"
        "J和F的分数绝对单位保留，不通过再次标准化使其看起来相同。\n")
    add("## 9. 样本支持、重叠及信息边界\n")
    add(_table(support))
    add("\n父身份统计明确称“不同登记父访问键”；没有独立身份认证时，不把匿名键数量直接升级为全局不同物理访问数。"
        "内容／父访问在任务间重叠，三频率seed和M8不增加独立内容。完整重叠次数见`registered-parent-overlap.csv`。"
        "本轮未采用旧18个query内容bootstrap，未新设显著性家族、业务CI或互信息估计。\n")
    add("有限八视图的父均值本身含采样波动；本分解是M8经验分布的精确代数分解，不是无限次采样生成器方差的无偏估计。"
        "没有以W/M等事后扣除把父间项称作纯中心结构，也没有把父内项定义为纯噪声。\n")
    add("## 10. CUDA、时间与实际成本\n")
    add(f"报告生成前累计活动：{_fmt(activity)}秒。包含先导及此前运行开销，尚不包含本次报告与最终收尾。"
        "最终包含报告和收尾的累计以`outputs/parent-view-spectral-dispersion-pvd1/run-01/completion.json`及`budget/ledger.json`为准。\n")
    add("```json\n" + json.dumps(_clean(budget), ensure_ascii=False, indent=2, default=str) + "\n```\n")
    add("CUDA与显存记录：\n\n```json\n" + json.dumps(_clean(gpu_summary), ensure_ascii=False, indent=2, default=str) + "\n```\n")
    add("本轮计算量小，认证、读取、写盘与逐任务封存可占主要时间；GPU利用率较低本身不改变数值验收结果。没有为占满显卡新增训练或复制样本。\n")
    add("## 11. 结果能支持什么，下一步怎样结束\n")
    add("本轮将较大谱散布定位到父间与父内的经验组成，并给出它们在固定谱判别方向上的量级。"
        "如果父内占主要部分，下一项有限干预可固定中心后受控改变随机残差；如果父间占主要部分，"
        "可优先检查内容／部署结构与条件位置。但任何新采样、压缩、删视图或分类训练都需要另行固定合同，不能自动开始。\n")
    add("旧STV1的生成→真实分类结果继续成立；本轮没有新F1，不以几何份额改写原分类结论。"
        "大散布不等于无用信息，父内占比较大不等于删视图有益，父间占比较大不等于中心已经预测错。\n")
    gaps = cfg.get("retained_historical_audit_gaps", cfg.get("legacy_gaps", cfg.get("historical_audit_gaps", cfg.get("inherited_audit_gaps"))))
    if gaps:
        add("继承的历史来源／审计限制：\n\n```json\n" + json.dumps(_clean(gaps), ensure_ascii=False, indent=2) + "\n```\n")
    path = doc / "complete-report.md"
    _new_bytes(path, ("\n\n".join(report) + "\n").encode("utf-8"))
    _json(tables / "report-summary.json", dict(passed=True, tasks=len(ids), cells=len(cells), parents=len(parents), scores=len(scores),
                overall=overall.replace({np.nan: None}).to_dict("records"), score_summary=score_summary.replace({np.nan: None}).to_dict("records"),
                maximum_score_replay_error=score_error, new_training=0, new_generation=0, query_reads=0, actual_H_reads=0))
    return path
