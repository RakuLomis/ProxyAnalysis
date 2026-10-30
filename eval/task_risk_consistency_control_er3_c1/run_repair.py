"""Finite R0--R5 metadata verification; never imports experiment runtime."""
import time
from pathlib import Path
import ast
import hashlib
import importlib.abc
import importlib.metadata
import json
import os
import sys
import traceback
from collections import Counter

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
CODE = Path(__file__).resolve().parent
OUT = ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-03-c1"
ER2 = ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-02"
LEGACY = ROOT / "outputs/c-mean-task-alignment-20261020/run-01"
CR1 = ROOT / "outputs/c-mean-task-alignment-20261020/closeout-cr1-01"
SCI = ROOT / "outputs/c-mean-task-alignment-20261020/full-rr2-r1-01"
OLD = ROOT / "outputs/context-conditional-channel-20261019/run-01"
PLAN = ROOT / "plan/TRC1-ER3-full-C-metadata-authority-repair-plan-20261022.md"
DOC = ROOT / "docs/task-risk-consistency-control/TRC1-ER3-C1-full-C-metadata-repair-report-20261022.md"
BOOT = float(os.environ["TRC1_ER3_BOOT"])
PRIOR, PREP, PHASE = 740, 20, "R0_reuse_verification"
READS, BLOCKS = [], []
VERSIONS = dict(numpy="2.0.1", pandas="2.2.3", pyarrow="24.0.0", torch="2.5.1", psutil="5.9.0")


def local():
    return PREP + time.perf_counter() - BOOT


def guard():
    if PHASE == "R5":
        if local() >= 72:
            raise RuntimeError("ER3 finite closeout budget exhausted")
    elif local() >= 52 or (OUT / "supervision/stop-request.json").exists():
        raise RuntimeError("ER3 finite metadata work budget exhausted")


def require(value, message):
    if not value:
        raise RuntimeError("ER3: " + message)


def rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write(path, value):
    guard()
    path = Path(path)
    require(path.resolve().is_relative_to(OUT) or path == DOC, "write outside new run/report")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, sort_keys=True, allow_nan=False)
        handle.write("\n"); handle.flush(); os.fsync(handle.fileno())
    os.replace(temporary, path)


def event(stage, **fields):
    row = dict(fields, stage=stage, phase=PHASE, local_seconds=local(), cumulative_seconds=PRIOR+local())
    with (OUT / "read-boundaries.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        handle.flush(); os.fsync(handle.fileno())


def fetch(path, expected, provenance):
    guard(); path = Path(path)
    require(isinstance(expected, str) and len(expected) == 64, "missing prior expected SHA")
    event("authenticated_read_started", path=rel(path), expected_sha256=expected, source=provenance)
    raw = path.read_bytes()
    require(sha(raw) == expected, "authenticated file SHA mismatch: " + rel(path))
    value = json.loads(raw.decode("utf-8-sig"), parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
    row = dict(path=rel(path), sha256=expected, provenance=provenance, phase=PHASE)
    READS.append(row)
    event("authenticated_read_completed", **row)
    return value, raw


class DenyNative(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[0] in {"torch", "numpy", "pandas", "pyarrow", "scipy", "psutil"}:
            BLOCKS.append(dict(kind="native_import", module=fullname))
            raise RuntimeError("Native numerical import forbidden: " + fullname)
        return None


def audit_open(name, args):
    if name != "open" or not args or not isinstance(args[0], (str, bytes, os.PathLike)):
        return
    path = Path(os.fsdecode(args[0]))
    if (path.suffix.lower() in {".pt", ".pth", ".parquet", ".pcap", ".pcapng", ".cap"}
            or path.name == "pool.json" or "Datasets" in path.parts):
        BLOCKS.append(dict(kind="forbidden_open", path=str(path)))
        raise RuntimeError("Payload/sidecar access forbidden: " + str(path))
    if path.name.startswith(("H-", "target-U", "U-training", "source-query-")):
        BLOCKS.append(dict(kind="forbidden_scope", path=str(path)))
        raise RuntimeError("H/U/query access forbidden")


def packages():
    rows = {}
    for name, expected in VERSIONS.items():
        version = importlib.metadata.version(name)
        require(version == expected, "dependency version changed: " + name)
        dist = importlib.metadata.distribution(name)
        files = {}
        for entry in dist.files or []:
            if entry.name in {"METADATA", "WHEEL", "INSTALLER"} and ".dist-info" in entry.as_posix():
                p = Path(dist.locate_file(entry)); files[str(p)] = sha(p.read_bytes())
        rows[name] = dict(version=version, metadata_sha256=files)
    return rows


def phase(name):
    global PHASE
    PHASE = name; guard(); event("phase_started")
    print(json.dumps(dict(phase=name, local_seconds=local(), fits=0, tensor_loads=0)), flush=True)


def table(headers, rows):
    def cell(v):
        return str(v).replace("|", "\\|").replace("\n", " ")
    return "\n".join(["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
        + ["| " + " | ".join(cell(v) for v in row) + " |" for row in rows])


def report(result, error):
    coverage, tests, replay = [result.get(k, {}) for k in ("coverage", "tests", "replay")]
    text = ["# TRC1 full-C核元数据认证接口有限修复续跑报告", "",
        "日期：2026-10-22。执行范围为R1—R5元数据修复续跑及继承核验；未恢复P0—P2或完整实验。", "",
        "## 1 结项状态", "",
        ("子进程元数据检查全部通过；最终资格及精确累计预算以独立监督器verification和budget-accounting为准。"
         if not error else "本次有限修复停止，未获得接口恢复资格。"), "",
        table(["项目", "结果"], [["固定full-C元数据数", coverage.get("count", "未完成")],
            ["R4逐项一致", replay.get("passed", False)],
            ["合成marker测试数", tests.get("synthetic_marker_case_count", "未执行")],
            ["隔离能力逻辑测试数", tests.get("capability_case_count", "未执行")],
            ["实际核张量加载", 0], ["训练／生成／query或H评价", 0],
            ["现场白名单补录", 0], ["full-C pool.json打开／散列", "0 / 0"]]), "",
        "## 2 原因与修订", "",
        "ER2已通过runtime及首份META，但full-C读取接口强制要求未登记的pool.json；原核生产代码只将*.pt纳入complete.files。"
        "新接口认证complete.json，取task_id、kind、input_sha256、scope及精确pool.pt预期SHA，不以当前旁车补授权。", "",
        "inventory仅改变来源字段，full-C旁车字段为null，不把完成标记SHA冒充sidecar SHA。六个科学／数值模块保持逐字节相同；"
        "inventory数值检查、LOCO条件及720核循环在限定来源字段归一化后AST一致。", "",
        "保留167维、六类、t=4、small质量、M8、原LR目标／正则、NR2及所有原数值门。有限验证没有调用训练操作。"
        "ER3的initialize未运行；生产runtime和核反序列化仍待独立P0恢复验收。", "",
        "## 3 认证来源与范围", "",
        "认证根是已接受的ER2本地修复快照，seal固定SHA写入本次登记。先认证ER2 access-events和合同，再沿原CMA1合同→资产索引、已封存历史supplement-02，"
        "以及CR1封存→preservation→SCI final_report追溯预期SHA。这不是外部不可变公证，不升级历史证据等级或填补旧审计缺口。", "",
        table(["marker预期SHA来源", "数量"], sorted(coverage.get("origin_counts", {}).items())), "",
        "144项为12源内加60正式作用域乘P/G。R1用独立字段核对形成答案表；R4才调用新标准库解析核心，并重新认证相同marker字节。"
        "marker与pool.pt预期SHA均与原合并索引交叉核对，没有读取pool.pt字节。", "",
        "## 4 执行步骤与检查", "",
        table(["阶段", "内容"], [["继承核验", "固定旧停止、740秒账本及原局部已计48秒，不重置120秒"],
            ["R1", "独立认证144份完成标记和精确payload条目"],
            ["R2", "封存六模块一致性及inventory来源字段受限差异"],
            ["R3", "合成正负测试和原能力守卫AST隔离回放"],
            ["R4", "重放144份实际认证JSON，对照独立R1答案"],
            ["R5", "版本／代码／旧停止复核、报告、日志及封存"]]), "",
        table(["合成marker案例", "预期", "通过"], [[r["name"], r["expected"], r["passed"]]
            for r in tests.get("synthetic_marker_cases", [])]), "",
        table(["隔离能力案例", "预期", "通过"], [[r["name"], r["expected"], r["passed"]]
            for r in tests.get("capability_cases", [])]), "",
        "能力测试只编译固定AST节点和前置守卫，不执行common顶层，不是生产runtime实测。源码SHA和提取节点清单保存在测试产物中。", "",
        "## 5 权限与完整性", "",
        "执行进程只使用标准库，并禁止导入Torch、NumPy、pandas、Arrow等计算库。文件审计拒绝核张量、Parquet、PCAP、Datasets和pool.json打开，"
        "另有H/U/query名称拒绝。API及审计hook记录不是操作系统级完整沙箱证明。", "",
        "依赖版本及安装元数据前后复核；没有安装、升级、环境激活或PATH修改。旧停止前后SHA相同，旧代码和审计缺口保留。"
        "保全检查只读取旧JSON／代码／日志，不读取旧Parquet或核张量。", "",
        "## 6 预算与恢复边界", "",
        table(["预算字段", "值"], [["原累计秒", PRIOR], ["前置10秒及最终读回10秒保守预留合计", PREP],
            ["本次续跑剩余局部上限秒", 72], ["含保守预留的计算停止点秒", 52],
            ["原局部已计秒",48],["原局部总上限秒",120],
            ["收尾预留秒", 20], ["报告时累计快照秒", round(PRIOR+local(), 6)],
            ["原累计上限秒", 1800], ["完整实验已授权", False]]), "",
        "前置核对10秒及最终读回10秒为保守预留，不是重构的精确活动时间。监督器将其与启动后的实测时间相加，计入剩余72秒、原局部120秒及累计1800秒，"
        "不双计父子进程。最终向上取整和尾部预留见supervision/budget-accounting.json；原账本不改写。", "",
        "元数据接口资格不等于P0的720核及LOCO检查通过，更不等于P1的256次LR或P2预算验收通过。"
        "目前没有LR计时，不能给出完整轮可靠预计。下一步须另行确认P0—P2恢复合同、实际剩余预算和复用边界；本次不自动续跑。", "",
        "## 7 产物", "",
        "运行目录：outputs/task-risk-consistency-control-20261022/engineering-repair-03-c1/。", "",
        "recovery-contract.json、R0-preservation.json、full-C-metadata-coverage.json、R1-independent-reference.json、R3-tests.json、"
        "R4-replay.json、R5-integrity.json、read-boundaries.jsonl、completion.json、seal.json及supervision中的原始退出与独立账本。", ""]
    if error:
        text += ["## 停止原因", "", "~~~text", error["traceback"], "~~~", ""]
    DOC.parent.mkdir(parents=True, exist_ok=True)
    with DOC.open("x", encoding="utf-8") as handle:
        handle.write("\n".join(text)); handle.flush(); os.fsync(handle.fileno())


def main():
    result, error, preserved, code_hashes, before_packages = {}, None, {}, {}, {}
    reg = json.loads((OUT / "supervision/registration.json").read_text(encoding="utf-8"))
    require(reg["prior_charge_seconds"] == PRIOR and reg["preparation_allowance_seconds"]+reg["readback_allowance_seconds"] == PREP,
            "supervised budget registration mismatch")
    sys.meta_path.insert(0, DenyNative())
    sys.addaudithook(audit_open)
    try:
        phase("R0_reuse_verification")
        write(OUT / "recovery-contract.json", dict(reg, authorized_stages="R1-R5 plus inherited R0 preservation recheck only",
            metadata_only=True, old_stops_not_reclassified=True, historical_audit_gaps_preserved=True,
            plan_sha256=sha(PLAN.read_bytes())))
        before_packages = packages()
        er2seal, _ = fetch(ER2 / "seal.json", reg["ER2_seal_sha256"], "accepted-ER2-repair-snapshot-root")
        er2audit, _ = fetch(ER2 / "audits/access-events.json",
            er2seal["files"][rel(ER2 / "audits/access-events.json")], "ER2-seal")
        er2contract, _ = fetch(ER2 / "manifests/contract.json",
            er2seal["files"][rel(ER2 / "manifests/contract.json")], "ER2-seal")
        previous_ER3 = ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-03"
        previous_supervisor, _ = fetch(previous_ER3/"supervision/seal.json",
            reg["ER3_supervisor_seal_sha256"],"accepted-ER3-stop-supervisor-seal")
        previous_registration, _ = fetch(previous_ER3/"supervision/registration.json",
            previous_supervisor["files"][rel(previous_ER3/"supervision/registration.json")],
            "authenticated-ER3-supervisor-seal")
        unchanged_names = ["common.py","inventory.py","metadata_authority.py","repair_tests.py",
            "fold_materials.py","frozen.py","student.py","objectives.py","engineering.py","cuda_probe.py"]
        for name in unchanged_names:
            previous_source = ROOT/"eval/task_risk_consistency_control_er3"/name
            expected_source = previous_registration["code_hashes"][rel(previous_source)]
            require(sha(previous_source.read_bytes()) == expected_source
                and sha((CODE/name).read_bytes()) == expected_source,
                "C1 changed frozen ER3 interface/science/test source: "+name)
        write(OUT/"inherited-ER3-code-verification.json",dict(passed=True,
            unchanged_files=unchanged_names,source_authority="authenticated-ER3-supervisor-registration"))
        oldcode, _ = fetch(ER2 / "P0/code-seal.json",
            er2seal["files"][rel(ER2 / "P0/code-seal.json")], "ER2-seal")
        for name, digest in oldcode["files"].items():
            require(sha((ROOT/name).read_bytes()) == digest, "ER2 source changed: " + name)
        for p in [ER2 / "stops/ER2-stop.json", ER2 / "completion.json",
                  previous_ER3/"stopping-record.json", previous_ER3/"completion.json",
                  previous_ER3/"external-closeout-01/budget-accounting.json",
                  ROOT / "outputs/task-risk-consistency-control-20261022/engineering-repair-01/supervision/stopping-record.json",
                  ROOT / "outputs/task-risk-consistency-control-20261022/run-01/external-closeout-01/observations.json"]:
            preserved[rel(p)] = sha(p.read_bytes())
        for name, expected in reg["code_hashes"].items():
            require(sha((ROOT/name).read_bytes()) == expected, "new source changed before verification")
            code_hashes[name] = expected
        requested = er2contract["source_tasks"] + er2contract["roles"]
        require(len(requested) == 72 and len({r["id"] for r in requested}) == 72, "scope count differs")
        write(OUT / "R0-preservation.json", dict(passed=True, old_control_files=preserved,
            snapshots_are_preservation_not_new_asset_authorities=True, packages=before_packages,
            code_hashes=code_hashes, scopes=72, old_Parquet_or_tensor_files_read=False))
        phase("R1")
        parent, _ = fetch(LEGACY / "manifests/contract.json",
            er2contract["parent_contract_sha256"], "ER2-contract-inherited-original-CMA1-contract")
        index, _ = fetch(LEGACY / "manifests/frozen-asset-index.json",
            parent["asset_index_sha256"], "original-CMA1-contract")
        crseal, _ = fetch(CR1 / "seal.json",
            er2audit["files"][rel(CR1 / "seal.json")], "ER2-consumed-CR1-seal")
        preservation, _ = fetch(CR1 / "preservation-verification.json",
            crseal["files"][rel(CR1 / "preservation-verification.json")], "CR1-seal")
        sci, _ = fetch(SCI / "audits/access-events/final_report.json",
            preservation["files"][rel(SCI / "audits/access-events/final_report.json")], "CR1-preservation")
        supplement_path=LEGACY/"manifests/engineering-assets-supplement-02.json"
        supplement_name=rel(supplement_path)
        supplement_expected=er2audit["files"][supplement_name]
        require(supplement_expected==preservation["files"][supplement_name]
            =="888cddb2470d14dcecd4c60fb11072f357ef60b95ee45a6fd2590389c1bce231",
            "Historical supplement does not have matching prior authorities")
        supplement,_=fetch(supplement_path,supplement_expected,
            "existing-ER2-and-CR1-sealed-historical-supplement")
        require(supplement["parent_contract_sha256"]==er2contract["parent_contract_sha256"]
            and supplement["P0_contract_unchanged"] is True
            and supplement["model_loss_permissions_thresholds_changed"] is False,
            "Historical supplement contract or permission flags differ")
        write(OUT/"historical-supplement-authority.json",dict(passed=True,path=supplement_name,
            expected_sha256=supplement_expected,authenticated_by=["ER2-sealed-access-index","CR1-sealed-preservation"],
            parent_contract_sha256=supplement["parent_contract_sha256"],
            new_whitelist=False,current_payload_or_sidecar_hashing=False))
        registry, origins = {}, {}
        for source_name, mapping in [("original-CMA1-asset-index", index["files"]),
                                     ("CR1-sealed-SCI-access-index", sci["unique_read_files"]),
                                     ("already-sealed-historical-supplement-02",supplement["files"])]:
            for name, digest in mapping.items():
                if not isinstance(digest, str) or len(digest) != 64:
                    continue
                if name in registry:
                    require(registry[name] == digest, "existing asset registries conflict: " + name)
                else:
                    registry[name] = digest; origins[name] = source_name
        refs, origins_count = [], Counter()
        for role in requested:
            for K in ("P", "G"):
                guard()
                folder = OLD / "kernels" / role["id"] / K
                marker_path, payload_path = folder / "complete.json", folder / "pool.pt"
                marker_name, payload_name = rel(marker_path), rel(payload_path)
                require(marker_name in registry and payload_name in registry, "full-C prior authority missing")
                value, _ = fetch(marker_path, registry[marker_name], origins[marker_name])
                expected_contents = sorted(sha(("pq-content:"+str(v)).encode()) for v in role["C_contents"])
                # Independent field reference: never call the new parser here.
                require(value.get("passed") is True and value.get("task_id") == role["id"]
                        and value.get("kind") == K, "R1 independent marker identity")
                require(isinstance(value.get("scope"), dict) and value["scope"].get("contents") == expected_contents,
                        "R1 independent marker scope")
                inp = value.get("input_sha256")
                require(isinstance(inp, str) and len(inp) == 64 and all(c in "0123456789abcdef" for c in inp),
                        "R1 independent input SHA")
                require(isinstance(value.get("files"), dict) and value["files"].get(payload_name) == registry[payload_name],
                        "R1 independent payload authority mismatch")
                refs.append(dict(role_id=role["id"], K=K, marker_path=marker_name,
                    marker_sha256=registry[marker_name], payload_path=payload_name,
                    payload_sha256=registry[payload_name], expected_contents=expected_contents,
                    input_sha256=inp, scope=value["scope"],
                    marker_origin=origins[marker_name], payload_origin=origins[payload_name]))
                origins_count[origins[marker_name]] += 1
        require(len(refs) == 144, "R1 fixed full-C count")
        result["coverage"] = dict(passed=True, count=144, origin_counts=dict(origins_count),
            sidecar_reads=0, payload_bytes_read=0, new_whitelist_entries=0,
            registry_is_existing_authenticated_records_not_current_directory_hashes=True)
        write(OUT / "R1-independent-reference.json", dict(rows=refs, new_parser_used=False))
        write(OUT / "full-C-metadata-coverage.json", result["coverage"])
        phase("R2")
        for path in CODE.glob("*.py"):
            ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        phase("R3")
        from repair_tests import run as run_tests
        tests = run_tests(ROOT, CODE, guard)
        result["tests"] = tests
        require(tests["passed"], "synthetic/source tests not qualified")
        write(OUT / "R3-tests.json", tests)
        write(OUT / "R2-code-diff-audit.json", {k: tests[k] for k in [
            "frozen_sources", "inventory_AST_equal_after_explicit_source_field_normalization",
            "inventory_allowed_source_fields", "pool_prefix_AST_unchanged", "fold_branch_AST_unchanged",
            "fold_sidecar_call_AST_unchanged", "payload_and_LOCO_suffix_AST_unchanged", "source_SHA256"]})
        phase("R4")
        from metadata_authority import resolve_full_metadata
        replay = []
        for ref in refs:
            guard()
            _, raw = fetch(ROOT/ref["marker_path"], ref["marker_sha256"], "R1-fixed-authority-replay")
            meta, authority = resolve_full_metadata(raw, ref["marker_sha256"],
                role_id=ref["role_id"], K=ref["K"], expected_contents=ref["expected_contents"],
                marker_path=ref["marker_path"], payload_path=ref["payload_path"],
                registered_payload_sha256=ref["payload_sha256"],
                authority_chain=[dict(path=ref["marker_path"], sha256=ref["marker_sha256"], source=ref["marker_origin"])])
            require(meta == dict(task_id=ref["role_id"], kind=ref["K"], input_sha256=ref["input_sha256"],
                                scope=ref["scope"], sha256=ref["payload_sha256"]),
                    "R4 new parser differs from independent reference")
            require(authority["sidecar"] is None and authority["sidecar_sha256"] is None, "R4 sidecar dependency")
            replay.append(dict(role_id=ref["role_id"], K=ref["K"], passed=True, authority=authority))
        result["replay"] = dict(passed=True, count=len(replay), rows=replay,
            compared_to_independent_reference=True, production_runtime_executed=False,
            payload_reads=0, full_C_sidecar_reads=0, full_C_sidecar_hashes=0)
        write(OUT / "R4-replay.json", result["replay"])
    except BaseException as exc:
        error = dict(type=type(exc).__name__, message=str(exc), traceback=traceback.format_exc())
        print(error["traceback"], flush=True)
    finally:
        error = closeout(result, error, preserved, code_hashes, before_packages)
    return 0 if error is None else 2


def closeout(result, error, preserved, code_hashes, before_packages):
    phase("R5")
    try:
        old_matches = {p: sha((ROOT/p).read_bytes()) == digest for p, digest in preserved.items()}
        code_matches = {p: sha((ROOT/p).read_bytes()) == digest for p, digest in code_hashes.items()}
        after_packages = packages()
        require(all(old_matches.values()) and all(code_matches.values()), "old stop/new code changed")
        require(before_packages == after_packages, "package metadata changed")
        require(not BLOCKS, "forbidden operation was attempted")
        require(not any(n in sys.modules for n in ["torch", "numpy", "pandas", "pyarrow", "common"]),
                "native/runtime module imported")
        write(OUT / "R5-integrity.json", dict(passed=True, old_stop_checks=old_matches,
            code_checks=code_matches, dependency_before=before_packages, dependency_after=after_packages,
            dependency_versions_and_metadata_unchanged=True, blocked_attempts=BLOCKS,
            native_runtime_modules_loaded=False, tensor_loads=0, model_fits=0,
            original_P0_P2_calls=0, full_C_pool_json_opens=0, full_C_pool_json_hashes=0,
            historical_audit_gaps_preserved=True))
    except BaseException as exc:
        close_error = dict(type=type(exc).__name__, message=str(exc), traceback=traceback.format_exc())
        if error is None:
            error = close_error
        else:
            error["closeout_error"] = close_error
    write(OUT / "access-events.json", dict(events=READS, blocked_attempts=BLOCKS,
        real_tensor_loads=0, payload_file_reads=0, full_C_pool_json_reads=0, full_C_pool_json_hashes=0,
        new_whitelist_entries=0, actual_H_pre_reads=0, target_U_training_numeric_reads=0, query_reads=0,
        audit_is_not_OS_access_proof=True))
    if error:
        write(OUT / "stopping-record.json", dict(error=error, old_stops_preserved=True, automatic_retry=False))
    report(result, error)
    files = [p for p in OUT.iterdir() if p.is_file() and p.name not in {"seal.json", "completion.json"}]
    files.append(DOC)
    write(OUT / "seal.json", dict(files={rel(p): sha(p.read_bytes()) for p in files},
        code_hashes=code_hashes, metadata_only=True, historical_audit_gaps_preserved=True))
    write(OUT / "completion.json", dict(passed=error is None, metadata_interface_qualified=error is None,
        state="metadata_repair_complete_pending_independent_readback" if error is None else "stop_metadata_repair",
        stages="R1-R5 plus inherited-preservation recheck", error=error, marker_count=result.get("coverage", {}).get("count", 0),
        replay_count=result.get("replay", {}).get("count", 0), new_fits=0, tensor_loads=0,
        P0_P2_started=False, full_experiment_started=False, local_seconds=local(),
        cumulative_snapshot_seconds=PRIOR+local(), report=rel(DOC),
        supervisor_final_budget_is_authoritative=True))
    return error


if __name__ == "__main__":
    sys.exit(main())
