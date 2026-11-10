"""Read sealed PCST1 engineering results and verify their nested lineage without tensor decode."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re

from . import common as c


REFS = {"S-167": "S", "K00-167": "K00P"}
ARMS = {f"{name}-{dim}" for name in ("S", "K00", "PCST-P", "PCST-Perm") for dim in (167, 215)}
ATOMS = tuple(f"{k}_{d}" for k in ("W", "P", "U", "E", "R_unique", "R_packet") for d in ("up", "down"))
POST = ("session_id", "protocol", "content_id", "label_id", "repetition", *(f"post_{k}" for k in ATOMS))
PRE = ("content_token", "local_visit", *(f"pre_{k}" for k in ATOMS))


class Reader:
    def __init__(self):
        self.files = {}
        self.receipts = set()

    def check(self, name, expected):
        path = c.ROOT / c.canonical(name)
        c.require(self.files.get(name, expected) == expected, "one digest per independent member")
        if name not in self.files:
            c.checked(path, expected, "PCST1 independent opaque SHA")
            self.files[name] = expected
        return path

    def member(self, receipt, path):
        name = c.rel(path)
        return self.check(name, receipt["files"][name])

    def receipt(self, desc):
        name = desc["path"]
        data = c.read(self.check(name, desc["sha256"]))
        c.require(data["passed"] is True and isinstance(data["files"], dict), "positive nested receipt")
        for key, digest in data["files"].items():
            self.check(key, digest)
        self.receipts.add(name)
        return data


def _endpoint(reader, role_id, arm, record, role_receipt):
    audit = record["audit"]
    dim = int(arm.rsplit("-", 1)[1])
    c.require(record["arm"] == arm and record["reused"] is (arm in REFS)
              and audit["accepted"] and audit["dimensions"] == dim
              and audit["row_count"] == (336 if arm.startswith("S-") else 1488)
              and audit["lambda_x"] == audit["lambda_local"] == .0025 and not audit["bias_regularized"]
              and math.isfinite(audit["objective"]) and 0 <= audit["max_gradient"] <= 1e-5
              and 0 <= audit["objective_replay_error"] < 1e-10
              and 0 <= audit["gradient_replay_error"] < 1e-10, "fixed accepted six-class numerical risk")
    if arm in REFS:
        ref = record["source"]
        seal = reader.receipt(ref["complete"])
        c.require(seal["arm"] == REFS[arm] and seal["role_id"] == role_id
                  and all(seal["files"].get(ref[k]["path"]) == ref[k]["sha256"] for k in ("metadata", "model")),
                  "exact old endpoint directly binds model and metadata")
        meta = c.read(reader.member(seal, c.ROOT / ref["metadata"]["path"]))
        c.require(meta["risk_fingerprint"] == ref["risk_fingerprint"] and meta["sha256"] == ref["model"]["sha256"]
                  and abs(meta["risk_audit"]["objective"] - audit["objective"]) < 1e-10, "old objective replay")
    else:
        c.require(role_receipt["files"].get(record["complete"]["path"]) == record["complete"]["sha256"],
                  "new endpoint receipt belongs to completed role")
        seal = reader.receipt(record["complete"])
        model = record["model"]
        c.require(seal["arm"] == arm and seal["role_id"] == role_id
                  and seal["files"].get(model["path"]) == model["sha256"], "direct new endpoint binding")
        meta = c.read(reader.member(seal, (c.ROOT / model["path"]).with_suffix(".json")))
        c.require(meta["passed"] and meta["accepted"] and meta["audit"] == audit and meta["model"] == model
                  and meta["optimization"]["accepted"] and re.fullmatch(r"[0-9a-f]{64}", meta["risk_fingerprint"]),
                  "new endpoint immutable numerical qualification")


def _generators(reader, rows):
    registered, by_key = {}, {}
    for record, role, phase, count in rows:
        item = record["generator"]
        key, spec = item["cache_key"], (role["target"], phase, count)
        if item["reused"]:
            c.require(item["fits"] == 0 and registered.get(key) == spec, "reuse resolves to certified C first fit")
            c.require(set(by_key[key]) <= set(role["C_contents"]), "reused scope contents are still permitted")
            continue
        c.require(item["fits"] == 2 and key not in registered and set(item["records"]) == {"P", "Perm"},
                  "two first-fit generators per exact C scope")
        registered[key] = spec
        for arm, entry in item["records"].items():
            seal = reader.receipt(entry["complete"])
            model = entry["model"]
            c.require(seal["arm"] == arm and seal["generator_key"] == key
                      and seal["files"].get(model["path"]) == model["sha256"], "direct generator model binding")
            meta = c.read(reader.member(seal, (c.ROOT / model["path"]).with_name("audit.json")))
            scope, audit = meta["scope"], meta["audit"]
            contents = tuple(sorted(scope["contents"]))
            c.require(by_key.get(key, contents) == contents, "paired and permuted generators share exact scope")
            by_key[key] = contents
            c.require(meta["passed"] and meta["descriptor"] == model and audit == entry["audit"]
                      and (scope["target"], scope["phase"], len(scope["contents"])) == spec
                      and len(set(scope["contents"])) == count
                      and set(scope["contents"]) <= set(role["C_contents"])
                      and audit["arm"] == arm and audit["steps"] == 400 and audit["seed"] == 20261106
                      and audit["visits"] == 4*count and audit["contents"] == count
                      and 0 <= audit["marginal_permutation_max_abs"] <= 1e-12
                      and 0 <= audit["parent_permutation_max_abs"] <= 1e-12, "generator policy and audit")
    return Counter(phase for _, phase, _ in registered.values()), by_key


def _access(log, roles, counts, probes, generator_contents):
    c.require(log and [v["sequence"] for v in log] == list(range(1, len(log)+1))
              and len({(v["session_id"], v["process_id"]) for v in log}) == 1, "single ordered audit session")
    history = sum(v["is_historical_direction"] for v in roles.values())
    expected = {"PCST1_post_bag_projection": len(roles)*2, "PCST1_C_pre_projection": len(probes),
                "legacy_C12_pool_decode": len(roles), "legacy_training_model_decode": len(roles)*2,
                "RFD1_training_tensor": history, "RFD1_native_M8": history,
                "PTV1_training_component_projection": counts["inherited_training_reader"]["training_arrow_reads"]}
    observed = Counter(v["operation"] for v in log)
    c.require(all(observed[k] == v for k, v in expected.items()), "exact legal numerical event counts")
    denied = ("H_reads", "query_pre_reads", "source_query_numeric_reads", "query_label_reads",
              "source_query_post_reads", "source_query_label_reads", "source_query_reads",
              "target_U_training_numeric_reads")
    for bucket in (counts, counts["inherited_training_reader"], *log):
        c.require(all(bucket.get(k, 0) == 0 for k in denied), "no prohibited numeric read")
    c.require(counts["post_bags_replayed"] == len(roles)*192 and counts["max_Z167_error"] == 0
              and counts["post_training_arrow_reads"] == len(roles)*2
              and counts["target_pre_only_arrow_reads"] == len(probes), "training-only replay counts")
    started, ended, seen_post, seen_held_pre = [], [], set(), []
    pending_probe_train = None
    for row in log:
        op = row["operation"]
        c.require(not (row.get("numeric") or row.get("numerical")) or op in expected,
                  "no unregistered numerical read operation")
        if op == "progress":
            if row.get("stage") == "P2-role-start":
                started.append(row["role_id"])
            elif row.get("stage") == "P2-role-complete":
                ended.append(row["role_id"])
        if op not in expected:
            continue
        path = c.canonical(row["path"]).lower()
        c.require(not any(x in path for x in ("/source-query", "/query-pre", "/query-post",
                                              "/h-pre", "/h-post", "/h-label", "/target-u")),
                  "no forbidden numerical path")
        if op == "PCST1_post_bag_projection":
            role, pkg = roles[row["role_id"]], row["package"]
            src = pkg == "source-post"
            c.require(pkg in ("source-post", "C-post") and (role["id"], pkg) not in seen_post
                      and tuple(row["columns"]) == POST and row["output_is_aggregate_only"]
                      and row["filtered_before_numeric"] and row["max_Z167_error"] == 0.
                      and row["visits"] == (144 if src else 48)
                      and set(row["contents"]) == set(role["train_contents"] if src else role["C_contents"])
                      and set(row["protocols"]) == (set(role["sources"]) if src else {role["target"]}),
                      "post-only projection has exact authorized membership")
            seen_post.add((role["id"], pkg))
        elif op == "PCST1_C_pre_projection":
            probe = probes[len(seen_held_pre)]
            c.require(tuple(row["columns"]) == PRE and row["filtered_before_numeric"]
                      and row["content_count"] == 3 and row["visits"] == 12
                      and row["role_id"] == probe["role_id"]
                      and pending_probe_train == (row["role_id"], generator_contents[probe["generator"]["cache_key"]]),
                      "M64 timing uses held-C pre after its registered C9 train projection")
            seen_held_pre.append(row["role_id"])
            pending_probe_train = None
        elif op == "PTV1_training_component_projection":
            role, pkg = roles[row["consumer_role_id"]], row["package"]
            src = pkg.startswith("source-")
            c.require(row["filtered_before_numeric_materialization"] and not row["source_bags_cross_side_joined"]
                      and pkg in ("source-post", "source-pre", "source-pre-flow", "C-post", "C-paired")
                      and set(row["filter_contents"]) <= set(role["train_contents"] if src else role["C_contents"])
                      and set(row["filter_protocols"] or []) <= (set(role["sources"]) if src else {role["target"]}),
                      "inherited projected contents and deployment remain in training scope")
            if len(ended) == len(roles):
                c.require(pkg in ("source-pre-flow", "C-paired"), "no held-post query during timing probes")
                if pkg == "C-paired":
                    c.require(pending_probe_train is None, "one C9 projection before each held-pre projection")
                    pending_probe_train = (role["id"], tuple(sorted(row["filter_contents"])))
            else:
                c.require(set(row["filter_contents"]) == set(role["train_contents"] if src else role["C_contents"]),
                          "full-C stage uses exactly its registered training contents")
    c.require(started == ended == list(roles), "registered role order and successful endpoints")
    c.require(seen_held_pre == [v["role_id"] for v in probes] and pending_probe_train is None,
              "all and only the registered timing probes complete")
    return dict(event_count=len(log), numeric_counts=expected)


def _time(seconds):
    minutes = round(seconds/60)
    return f"{minutes//60} 小时 {minutes%60:02d} 分钟" if minutes >= 60 else f"{minutes} 分钟"


def _report(attempt, result, gpu, forecast, stats, active, stops):
    upstream_units = dict(forecast["upstream_units"])
    for name in upstream_units:
        if name != "PCST_probe_fits":
            upstream_units[name] += result["M64_budget_probes"]
    corrected = {}
    for quantile in ("median", "p90", "maximum"):
        corrected[quantile] = sum(
            n * forecast[stats_key][name][quantile]
            for units, stats_key in ((forecast["role_units"], "role_stage_statistics"),
                                     (upstream_units, "upstream_stage_statistics"))
            for name, n in units.items()
        )
    overhead = max(1200., .2*corrected["p90"])
    conservative, stress = (active + corrected[k] + overhead for k in ("p90", "maximum"))
    hard = math.ceil(max((conservative+300)/.8, stress+300)/3600)
    lines = [
        "# PCST1 P0—P2 工程与预算验收", "",
        f"固定先导 {attempt.name} 独立核验通过，累计记账 {_time(active)}。先导上限为 1 小时，包含 5 分钟收尾。", "",
        "## 数据和端点", "",
        "- 固定 36 角色包括 12 个历史方向和 24 个轮换方向。216 个新 CUDA64 凸头和 72 个精确回放参照合计 288 个逻辑端点。",
        "- 72 个 post-only 训练投影覆盖 6912 个角色内父访问，逐父回放 Z167 最大绝对误差为 0。谱块独立标准化并执行 CORAL。",
        f"- 认证的首次生成器拟合作用域为 {stats['generator_scopes']}。每作用域 P 和 Perm 各固定 400 步。复用追溯到首次拟合。",
        "- 四个固定角色各跑一次 LOBO 与 MIX，共八个 M64 T/S 计时划分。计时路径仅取得留出 C-pre。完整 C 拟合是另一个作用域，可合法使用这些访问的 C-post。",
        f"- 独立复核读取 {stats['receipts']} 份收据，核对 {stats['members']} 份成员哈希和 {stats['access']['event_count']} 条顺序事件。"
        "模型与生成器仅作文件哈希核对。query-post、query-pre、query 标签、实际 H 与目标 U 训练数值的读取计数均为零。", "",
        "## CUDA 与分阶段计时", "",
        f"运行环境为 Python {result['runtime']['python']}、Torch {result['runtime']['torch']}、CUDA {result['runtime']['cuda']}，GPU 为 {result['runtime']['gpu']}。",
        f"四工作槽执行凸头。设备采样 {gpu['sample_count']} 次，平均利用率 {gpu['mean_utilization_percent']}%，最高 {gpu['max_utilization_percent']}%。"
        f"Torch 峰值分配 {gpu['peak_allocated_bytes']/2**20:.1f} MiB，峰值保留 {gpu['peak_reserved_bytes']/2**20:.1f} MiB。设备采样可包含其他工作。", "",
        "| 阶段 | 观测数 | 中位秒 | P90 秒 | 最慢秒 | 剩余外推单元 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for group, units in (("role_stage_statistics", "role_units"), ("upstream_stage_statistics", "upstream_units")):
        for name, value in forecast[group].items():
            n = upstream_units[name] if units == "upstream_units" else forecast[units][name]
            lines.append(f"| {name} | {value['count']} | {value['median']:.3f} | {value['p90']:.3f} | {value['maximum']:.3f} | {n} |")
    lines += [
        "", "## 完整轮预算建议", "",
        f"- 剩余 {forecast['remaining_roles']} 个分类角色。上游需为 288 个划分重做 K00 拟合、读取与 M64 生成。先导八个划分只封存 PCST 生成器，因此兼容时有 {upstream_units['PCST_probe_fits']} 个新增 PCST 成对拟合作用域。",
        f"- 原封存预算表少计了上述非 PCST 环节各八个单元，已在本报告独立更正。主要计算按中位数估计还需 {_time(corrected['median'])}。",
        f"- 保守累计预计 {_time(conservative)}，逐阶段最慢情景 {_time(stress)}。含 {_time(overhead)} 的评分和收尾预计。",
        f"- 建议累计硬上限 {hard} 小时，保守预计门 {0.8*hard:.1f} 小时，均含先导活动。正式查询谱、评分与独立重放还需在完整轮实现和计时。",
        "", "## 保留的停止记录", "",
    ]
    lines += [f"- {name}，阶段 {info['stage']}。{info['error']}" for name, info in stops]
    lines += ["", "完整轮待确认，当前没有完整源内业务成绩。", ""]
    return "\n".join(lines), dict(hard_hours=hard, forecast_gate_hours=.8*hard,
                                   corrected_stage_units=upstream_units, remaining_stage_seconds=corrected,
                                   scoring_and_closeout_allowance_s=overhead,
                                   conservative_total_s=conservative, stress_total_s=stress)


def run(name, complete_sha):
    c.require(re.fullmatch(r"p2-\d\d", name), "fixed pilot attempt name")
    attempt = c.OUT / "pilot" / name
    clock = c.Clock(attempt)
    clock.closing = True
    reader = Reader()
    original = dict(path=c.rel(attempt / "complete.json"), sha256=complete_sha)
    root = reader.receipt(original)
    c.require(root["completed"] and root["experiment"] == "PCST1" and root["phase"] == "P2"
              and root["roles"] == 36 and root["full_authorized"] is False, "positive closed fixed36 pilot")
    p0 = c.OUT / "preparation/p0-01"
    p0_name = c.rel(p0 / "complete.json")
    p0_seal = reader.receipt(dict(path=p0_name, sha256=root["files"][p0_name]))
    contract = c.read(reader.member(p0_seal, p0 / "contract.json"))
    scope = c.read(reader.member(p0_seal, p0 / "scope-registry.json"))
    indexed = {r["id"]: r for r in scope["pilot_roles"]}
    roles = {key: indexed[key] for key in contract["role_ids"]}
    c.require(len(roles) == 36 and len(scope["complete_matrix"]) == 360
              and all(v is False for v in contract["prohibited"].values()), "fixed roles and closed permissions")
    result, forecast, gpu = [c.read(reader.member(root, attempt / filename))
                             for filename in ("pilot-summary.json", "budget-forecast.json", "gpu.json")]
    c.require(result["passed"] and result["roles"] == 36 and result["logical_endpoints"] == 288
              and result["new_endpoints"] == 216 and result["exact_reference_endpoints"] == 72
              and result["M64_budget_probes"] == 8, "complete logical and physical endpoints")
    src = c.rel(attempt / "source-complete.json")
    reader.receipt(dict(path=src, sha256=root["files"][src]))
    c.require(c.read(reader.member(root, attempt / "synthetic-complete.json"))["passed"], "sealed synthetic pass")
    gen, completed = [], []
    for desc in result["role_receipts"]:
        c.require(root["files"].get(desc["path"]) == desc["sha256"], "direct completed role")
        seal = reader.receipt(desc)
        role = roles[seal["role_id"]]
        completed.append(role["id"])
        row = c.read(reader.member(seal, (c.ROOT / desc["path"]).with_name("summary.json")))
        c.require(row["passed"] and row["role_id"] == role["id"] and row["K00_original_risk_exact"]
                  and row["historical"] is role["is_historical_direction"] and row["new_endpoints"] == 6
                  and row["refs"] == 2 and set(row["endpoints"]) == ARMS, "complete role matrix and K00 proof")
        for arm, record in row["endpoints"].items():
            _endpoint(reader, role["id"], arm, record, seal)
        gen.append((row, role, "full-C", 12))
    c.require(completed == list(roles), "one receipt per fixed ordered role")
    probes = result["probes"]
    c.require(len(probes) == 8 and {(v["role_id"], v["scheme"]) for v in probes}
              == {(r, s) for r in contract["probe_role_ids"] for s in ("LOBO", "MIX")}, "fixed M64 timing scopes")
    for v in probes:
        c.require(v["passed"] and not v["held_post_read"] and not v["scoring"]
                  and v["train_contents"] == 9 and v["held_contents"] == 3, "timing without truth score")
        gen.append((v, roles[v["role_id"]], v["scheme"], 9))
    generator_scopes, generator_contents = _generators(reader, gen)
    log = reader.member(root, attempt / "access-log.snapshot.jsonl")
    access = _access([json.loads(line) for line in c.fs(log).read_text(encoding="utf8").splitlines()],
                     roles, result["numeric_read_access"], probes, generator_contents)
    old_stops = sorted(c.fs(attempt.parent).glob("p2-*/stop.json"))
    stops = [(v.parent.name, c.read(v)) for v in old_stops]
    c.require(all(v["stopped"] and not v["passed"] for _, v in stops), "frozen prior stop metadata")
    facts = dict(receipts=len(reader.receipts), members=len(reader.files), access=access,
                 generator_scopes=dict(generator_scopes))
    content, budget = _report(attempt, result, gpu, forecast, facts, clock.activity(), stops)
    report = c.DOC / f"PCST1-P0-P2-independent-review-{name}-20261106.md"
    c.require(not c.fs(report).exists(), "independent reviewed report immutable")
    c.atomic(report, content.encode("utf8"))
    result_path = attempt / "independent-review.json"
    c.immutable(result_path, dict(passed=True, pilot_complete=original, numerical_payload_decodes=0,
                                  tensor_validation="opaque SHA256 only", report=c.descriptor(report),
                                  budget=budget, findings=facts))
    done = attempt / "independent-review-complete.json"
    c.seal(done, [attempt / "complete.json", result_path, report, Path(__file__), *old_stops],
           experiment="PCST1", stage="P2-independent-review", full_authorized=False, activity_seconds=clock.activity())
    c.verify_receipt(done)
    c.progress("PCST1-independent-review-complete", report=c.descriptor(report), complete=c.descriptor(done),
               budget=budget, **facts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attempt", required=True)
    parser.add_argument("--complete-sha", required=True)
    options = parser.parse_args()
    run(options.attempt, options.complete_sha)


if __name__ == "__main__":
    main()
