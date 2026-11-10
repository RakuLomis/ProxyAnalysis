"""Metadata-only capability inventory for the frozen PCST1 T replay."""
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
import math
import re


BASE = "outputs/paired-conditional-spectral-transport-pcst1/run-01"
FULL = BASE + "/full/f1-01"
PILOT = BASE + "/pilot/p2-03"
P0 = BASE + "/preparation/p0-01"
FULL_SHA = "09924d42fcacf7868ef4697170118264cf73954444a78c7d363f14ec135ab626"
PILOT_SHA = "2d79aab252b3baced12794dd8d65e3a27a52e045228d8d9bdcfc3e5d1ff2bda4"
REVIEW_SHA = "3be14fa60fe2f3371d06f973c7085bfd0af8441950db8287cfb540e29f5726f8"
UPSTREAM_ARMS = {"K00P", "PCST-P", "PCST-Perm"}
GENERATORS = ("P", "Perm")
ATOMIC = tuple(f"{stat}_{side}" for stat in ("W", "P", "U", "E", "R_unique", "R_packet")
               for side in ("up", "down"))
PAIRED_COLUMNS = ["content_token", "local_visit", *["pre_" + x for x in ATOMIC],
                  *["post_" + x for x in ATOMIC]]
PROTOCOLS = {"shadowsocks", "vless", "trojan", "vmess"}


def _hex(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


class Archive:
    """Allow only authenticated JSON and opaque hashes, without numerical readers."""

    def __init__(self, io, workspace):
        self.io = io
        self.root = Path(workspace).absolute()
        self.digests = {}
        self.metadata = {}

    def require(self, ok, message):
        self.io.require(ok, "RCA1 inventory: " + message)

    def descriptor(self, name, digest):
        p = PurePosixPath(name)
        self.require(not p.is_absolute() and p.as_posix() == name and not ({"..", "."} & set(p.parts))
                     and "\\" not in name and ":" not in name and _hex(digest), "canonical scoped descriptor")
        self.require(name not in self.digests or self.digests[name] == digest, "conflicting artifact SHA")
        self.digests[name] = digest
        return dict(path=name, sha256=digest)

    def member(self, receipt, name):
        return self.descriptor(name, receipt["files"][name])

    def json(self, descriptor, purpose):
        name = descriptor["path"]
        self.require(name.endswith(".json"), "JSON-only metadata decode")
        self.descriptor(name, descriptor["sha256"])
        if name not in self.metadata:
            self.metadata[name] = self.io.auth_json(self.root / name, descriptor["sha256"], purpose)
        return self.metadata[name]

    def file(self, desc, purpose):
        name = desc["path"]
        self.descriptor(name, desc["sha256"])
        self.io.checked(self.root / name, desc["sha256"], purpose)


def _generator(archive, index, item, role, phase, source, expected_contents=None):
    key = item["cache_key"]
    archive.require(_hex(key) and item["reused"] is False and item["fits"] == 2
                    and set(item["records"]) == set(GENERATORS) and key not in index, "unique first-fit generator pair")
    contents = None
    for arm in GENERATORS:
        entry = item["records"][arm]
        home = f"{source}/generators/{key}/{arm}"
        archive.require(entry["complete"]["path"] == home + "/complete.json"
                        and entry["model"]["path"] == home + "/model.pt", "exact generator source namespace")
        receipt = archive.json(entry["complete"], "RCA1 generator accepted state receipt")
        archive.require(receipt["passed"] and receipt["arm"] == arm and receipt["generator_key"] == key
                        and archive.member(receipt, home + "/model.pt") == entry["model"],
                        "same paired generator model member")
        audit = archive.json(archive.member(receipt, home + "/audit.json"), "RCA1 generator audit metadata")
        desc = audit["scope"]
        accepted = audit["audit"]
        train = desc["contents"]
        archive.require(audit["passed"] and audit["arm"] == arm and audit["descriptor"] == entry["model"]
                        and accepted == entry["audit"] and accepted["arm"] == arm and accepted["steps"] == 400
                        and accepted["seed"] == 20261106 and accepted["visits"] == 36 and accepted["contents"] == 9
                        and desc["target"] == role["target"] and desc["phase"] == phase
                        and len(set(train)) == 9 and train == sorted(train)
                        and set(train) <= set(role["C_contents"])
                        and (contents is None or contents == train)
                        and (expected_contents is None or expected_contents == train),
                        "original equal-resource C9 generator provenance")
        archive.file(entry["model"], "RCA1 generator model SHA only, no tensor decode")
        contents = train
    index[key] = dict(records=item["records"], target=role["target"], phase=phase, contents=contents, source=source)


def _paired_package(archive, ptv, role, desc, expected_rows):
    recipe = ptv["package_recipes"][role["id"]]["C-paired"]
    part, = recipe["parts"]
    item = part["descriptor"]
    fixed = ptv["inherited_metadata"]["cfg"]["fixed"]
    pre_source = archive.descriptor(desc["path"], desc["sha256"])
    archive.require(pre_source == dict(path=item["path"], sha256=item["sha256"])
                    and pre_source["path"].endswith("/C-paired.parquet")
                    and fixed[item["path"]] == item["sha256"]
                    and fixed[item["metadata_path"]] == item["metadata_sha256"]
                    and item["kind"] == "C-paired" and item["columns"] == PAIRED_COLUMNS
                    and recipe["consumer_role_id"] == role["id"] and recipe["expected_visits"] == 48
                    and part["filter_before_numeric_materialization"] is True
                    and part["producer_target_proof"] == role["target"]
                    and set(part["contents"]) == set(role["C_contents"])
                    and 0 < expected_rows <= item["expected_rows"], "C9/held C3 share the original target package")
    sidecar = archive.json(archive.descriptor(item["metadata_path"], item["metadata_sha256"]),
                           "RCA1 target-paired package metadata only")
    archive.require(sidecar["sha256"] == item["sha256"] and sidecar["kind"] == "C-paired"
                    and sidecar["role_id"] == item["role_id"] == part["producer_role_id"]
                    and sidecar["rows"] == item["expected_rows"] and sidecar["columns"] == PAIRED_COLUMNS
                    and (archive.root / item["path"]).is_file(), "narrow paired package sidecar and existence")
    return pre_source


def _scope(archive, ptv, roles, upstream, member):
    p = PurePosixPath(member["path"])
    key, home = p.parent.name, p.parent.as_posix()
    archive.require(home == f"{FULL}/upstream/scopes/{key}" and p.name == "complete.json"
                    and re.fullmatch(r"[0-9a-f]{24}", key) and
                    archive.member(upstream, member["path"]) == member, "registered upstream split receipt path")
    receipt = archive.json(member, "RCA1 original complete split")
    split = receipt["split"]
    role = roles[receipt["role_id"]]
    identity = upstream["scientific_identity"]
    archive.require(receipt["passed"] and receipt["scientific_identity"] == identity and receipt["scored_rows"] == 18
                    and receipt["exact_forecast_identity_after_score"] and set(split) == {"scheme", "slot", "train", "held"}
                    and split["scheme"] in ("LOBO", "MIX") and split["slot"] in range(4)
                    and len(split["train"]) == len(set(split["train"])) == 9
                    and len(split["held"]) == len(set(split["held"])) == 3
                    and set(split["train"]).isdisjoint(split["held"])
                    and set(split["train"]) | set(split["held"]) == set(role["C_contents"]),
                    "exact role-disjoint C9 and held C3 split")
    forecast_desc = archive.member(receipt, home + "/forecast-identities.json")
    barrier_desc = archive.member(receipt, home + "/predictions-complete.json")
    score_desc = archive.member(receipt, home + "/scores.json")
    forecast = archive.json(forecast_desc, "RCA1 prior forecast commitment")
    barrier = archive.json(barrier_desc, "RCA1 prior forecast-before-truth seal")
    scores = archive.json(score_desc, "RCA1 previously scored split, aggregate only")
    archive.require(all(x["passed"] and x["role_id"] == role["id"] and x["split"] == split
                        and x["scientific_identity"] == identity for x in (forecast, barrier, scores))
                    and scores["forecast"] == barrier_desc
                    and archive.member(barrier, forecast_desc["path"]) == forecast_desc
                    and forecast["forecast_before_truth"] is True and barrier["truth_decoded"] is False
                    and forecast["forecast_payload_retained"] is False and forecast["draws"] == barrier["draws"] == 64
                    and forecast["independent_evaluation_seed"] == 20261107
                    and forecast["seed_key"] == f"{role['id']}|{split['slot']}"
                    and forecast["purpose_policy"] == "PCST1-full-M64-{scheme}-{path}"
                    and _hex(forecast["train_scales_sha256"]) and _hex(forecast["K00_pool_sha256"])
                    and forecast["generator_cache_key"] == scores["generator"]["cache_key"]
                    and _hex(forecast["generator_cache_key"]), "prior forecast, source scales, seed and generator commitment")
    methods = forecast["forecasts"]["T"]
    n = forecast["held_pre_source"]["rows"]
    held_pre = _paired_package(archive, ptv, role, forecast["held_pre_source"], n)
    held_pre["rows"] = n
    members = forecast["members"]["T"]
    archive.require(set(methods) == UPSTREAM_ARMS and len(members) == len(set(members)) == 12,
                    "complete T-only forecast and 12 parents")
    shapes = {"Z167": [12, 64, 167], "latent": [64, n, 12], "hard_atoms": [64, n, 12]}
    for method in methods.values():
        archive.require(set(method) == set(shapes)
                        and all(method[name]["shape"] == shape and _hex(method[name]["sha256"])
                                for name, shape in shapes.items()), "each T forecast array was fingerprinted")
    rows = [r for r in scores["rows"] if r["path"] == "T"]
    archive.require(len(scores["rows"]) == 18 and len(rows) == 9
                    and {(r["arm"], r["content"]) for r in rows} ==
                        {(arm, content) for arm in UPSTREAM_ARMS for content in split["held"]}
                    and all(r["role_id"] == role["id"] and r["target"] == role["target"]
                            and r["scheme"] == split["scheme"] and r["slot"] == split["slot"]
                            and r["visits"] == r["target_truth_visits"] == 4 and r["paired_connections"]
                            and all(math.isfinite(r["metrics"][field])
                                    for field in ("physical_crps_raw", "physical_crps_std")) for r in rows),
                    "exact T score rows for three methods and three held contents")
    result = dict(scope_id=key, role=role, split=split, forecast=forecast_desc, forecast_complete=barrier_desc,
                  score=score_desc, complete=member, generator_cache_key=forecast["generator_cache_key"],
                  forecasts_T=methods, held_pre_source=held_pre, rows_T=rows, members_T=members,
                  train_scales_sha256=forecast["train_scales_sha256"], K00_pool_sha256=forecast["K00_pool_sha256"],
                  seed_key=forecast["seed_key"])
    return result, scores["generator"]


def _pilot(archive, scopes):
    by_split = {(r["role"]["id"], r["split"]["scheme"], r["split"]["slot"]): r for r in scopes}
    high = sorted(((r["metrics"]["physical_crps_std"], s["scope_id"], r["content"], s)
                   for s in scopes if s["split"]["scheme"] == "MIX"
                   for r in s["rows_T"] if r["arm"] == "PCST-P"),
                  key=lambda row: (-row[0], row[1], row[2]))[:3]
    archive.require(len({r[1] for r in high}) == 3 and len({r[2] for r in high}) == 1
                    and "www.bing.com/search?" in high[0][2]
                    and all(r[3]["role"]["target"] == "shadowsocks" for r in high), "registered three SS Bing extremes")
    roster = []
    for _, _, content, mix in high:
        lobo, = [s for (rid, phase, _), s in by_split.items()
                 if rid == mix["role"]["id"] and phase == "LOBO" and content in s["split"]["held"]]
        roster.extend((dict(scope_id=mix["scope_id"], reason="SS/Bing extreme MIX"),
                       dict(scope_id=lobo["scope_id"], reason="same role and held content LOBO")))
    for protocol in sorted(PROTOCOLS - {"shadowsocks"}):
        for phase in ("LOBO", "MIX"):
            _, scope = min((k, s) for k, s in by_split.items()
                           if s["role"]["target"] == protocol and k[1] == phase)
            roster.append(dict(scope_id=scope["scope_id"], reason=f"first {protocol} {phase} registered split"))
    archive.require(len({r["scope_id"] for r in roster}) == 12, "deterministic twelve-scope pilot")
    return roster


def build(io, workspace=None):
    """Authenticate PCST1 data lineage and choose the registered 12-scope pilot."""
    archive = Archive(io, io.ROOT if workspace is None else workspace)
    full_desc = archive.descriptor(FULL + "/complete.json", FULL_SHA)
    full = archive.json(full_desc, "RCA1 pinned positive PCST1 full receipt")
    archive.require(full["passed"] and full["completed"] and full["experiment"] == "PCST1"
                    and full["upstream_splits"] == 288 and full["roles"] == 360
                    and full["actual_H_reads"] == full["query_pre_reads"] == full["target_U_training_numeric_reads"] == 0,
                    "positive closed source-only experiment")
    finish = archive.json(archive.member(full, FULL + "/finish-01/start.json"), "RCA1 executed runtime metadata")
    models = archive.json(archive.member(full, FULL + "/models-complete.json"), "RCA1 PCST1 models capability")
    contract_desc = archive.member(models, FULL + "/contract.json")
    contract = archive.json(contract_desc, "RCA1 original PCST1 full contract")
    review_desc = archive.descriptor(PILOT + "/independent-review-complete.json", REVIEW_SHA)
    pilot_desc = archive.descriptor(PILOT + "/complete.json", PILOT_SHA)
    archive.require(finish["contract"] == contract_desc and contract["pilot_independent_review"] == review_desc
                    and contract["pilot_complete"] == pilot_desc, "pinned full, pilot and reviewed pilot chain")
    review = archive.json(review_desc, "RCA1 reviewed PCST1 pilot seal")
    pilot = archive.json(pilot_desc, "RCA1 PCST1 pilot seal")
    archive.require(pilot["passed"] and pilot["completed"] and pilot["roles"] == 36 and review["passed"]
                    and archive.member(review, pilot_desc["path"]) == pilot_desc, "positive pilot and review")
    pilot_data = archive.json(archive.member(pilot, PILOT + "/pilot-summary.json"), "RCA1 original 8 C9 probes")
    p0 = archive.json(archive.member(pilot, P0 + "/complete.json"), "RCA1 original PCST1 P0 certification")
    origin = archive.json(archive.member(p0, P0 + "/inventory.json"), "RCA1 producer material metadata")
    registered = archive.json(archive.member(p0, P0 + "/scope-registry.json"), "RCA1 36-role upstream roster")
    certificate, legacy = origin["materials"], origin["legacy"]
    ptv_seal = archive.json(archive.descriptor(certificate["ptv_p0_path"], certificate["ptv_p0_sha256"]),
                            "RCA1 original PTV1 capability receipt")
    ptv_desc = archive.member(ptv_seal, certificate["ptv_inventory_path"])
    archive.require(ptv_desc["sha256"] == certificate["ptv_inventory_sha256"]
                    and origin["metadata_only"] and certificate["numerical_payload_decodes"] == 0,
                    "matching PTV1 P0 inventory ancestry")
    ptv = archive.json(ptv_desc, "RCA1 original PTV1 inventory")
    roles = {r["id"]: r for r in registered["pilot_roles"]}
    archive.require(len(roles) == 36 and roles == {r["id"]: r for r in ptv["pilot_roles"]}
                    and set(roles) == set(contract["pilot_role_ids"]) == set(certificate["pilot_role_ids"])
                    and all(r["kind"] == r["level"] == "source" and r["target"] in PROTOCOLS
                            and set(r["C_contents"]).isdisjoint(r["U_contents"] + r["validation_contents"])
                            for r in roles.values()), "same 36 original closed source roles")
    source_desc = archive.member(full, FULL + "/finish-01/source-complete.json")
    source = archive.json(source_desc, "RCA1 executed PCST1 source snapshot")
    archive.require(finish["source"] == source_desc and source["passed"], "verified executed source lineage")
    for path, digest in source["files"].items():
        desc = archive.descriptor(path, digest)
        archive.require(path == f"{FULL}/finish-01/source-snapshot/{PurePosixPath(path).name}",
                        "exact immutable source-snapshot location")
        archive.file(desc, "RCA1 executed source hash")
        live = "eval/paired_conditional_spectral_transport_pcst1/" + PurePosixPath(path).name
        archive.file(archive.descriptor(live, digest), "RCA1 unchanged executable upstream source")
    for desc in legacy["support"].values():
        archive.file(desc, "RCA1 sealed legacy math source")
    archive.file(archive.descriptor(certificate["ptv_reader_path"], certificate["ptv_reader_sha256"]),
                 "RCA1 original narrow training reader")
    for name, desc in ptv["inherited_metadata"]["cfg"]["legacy_code"].items():
        archive.file(desc, "RCA1 legacy generator component source " + name)
    access_desc = archive.member(full, FULL + "/finish-01/access-audit.json")
    access = archive.json(access_desc, "RCA1 original held-post access certification")
    archive.require(access["passed"] and access["event_counts"]["PCST1_held_C_post_after_forecast"] == 288
                    and access["actual_H_reads"] == access["query_pre_reads"] == access["target_U_training_numeric_reads"] == 0,
                    "original held-post access order and prohibitions")
    panel_desc = archive.member(full, FULL + "/upstream/complete.json")
    panel = archive.json(panel_desc, "RCA1 frozen PCST1 upper panel receipt")
    summary_desc = archive.member(panel, FULL + "/upstream/summary.json")
    summary = archive.json(summary_desc, "RCA1 original upper panel summary")
    archive.require(panel["passed"] and summary["passed"] and panel["splits"] == summary["splits"] == 288
                    and panel["roles"] == summary["roles"] == 36 and summary["finite_draws"] == 64
                    and summary["paired_path"] == "T" and not summary["retained_forecast_payload"]
                    and summary["no_query_or_H_read"] and panel["scientific_identity"] == summary["scientific_identity"]
                    and len(summary["per_split"]) == 288, "exact source-only diagnostic panel")
    index, scopes = {}, []
    archive.require(len(pilot_data["probes"]) == 8, "all eight prior engineering generator scopes")
    for probe in pilot_data["probes"]:
        archive.require(probe["passed"] and not probe["held_post_read"] and not probe["scoring"]
                        and probe["scheme"] in ("LOBO", "MIX"), "prior probe was closed")
        _generator(archive, index, probe["generator"], roles[probe["role_id"]], probe["scheme"], PILOT)
    grouped = defaultdict(list)
    for member in summary["per_split"]:
        scope, gen = _scope(archive, ptv, roles, panel, member)
        scopes.append(scope)
        grouped[scope["role"]["id"], scope["split"]["scheme"]].append(scope["split"])
        if gen["reused"]:
            archive.require(gen["fits"] == 0 and set(gen) == {"cache_key", "fits", "reused"}, "reuse has no new fit")
        else:
            _generator(archive, index, gen, scope["role"], scope["split"]["scheme"], FULL, scope["split"]["train"])
    for scope in scopes:
        resolved = index[scope["generator_cache_key"]]
        archive.require((resolved["target"], resolved["phase"], resolved["contents"]) ==
                        (scope["role"]["target"], scope["split"]["scheme"], scope["split"]["train"]),
                        "exact C9 resolution for this scope")
    usage = Counter(s["generator_cache_key"] for s in scopes)
    archive.require(len(index) == len(usage) == 96 and all(n == 3 for n in usage.values())
                    and len({s["scope_id"] for s in scopes}) == 288 and len(grouped) == 72,
                    "288 unique splits and 96 shared C9 generator pairs")
    for (role_id, _), splits in grouped.items():
        archive.require({s["slot"] for s in splits} == set(range(4)) and len(splits) == 4
                        and Counter(x for s in splits for x in s["held"]) == Counter(roles[role_id]["C_contents"]),
                        "LOBO and MIX each visit every held content once")
    roster = _pilot(archive, scopes)
    ancestry = dict(full=full_desc, pilot=pilot_desc, reviewed_pilot=review_desc, source=source_desc, upstream=panel_desc,
                    upstream_summary=summary_desc, original_access=access_desc, ptv=ptv_desc,
                    original_runtime=finish["runtime"], source_files=source["files"],
                    scientific_identity=panel["scientific_identity"])
    return dict(passed=True, contract=dict(replay_only=True, path="T", views=64, role_count=36, scope_count=288,
                                          generator_pairs=96, no_numeric_decodes=True),
                ptv_inventory=ptv, material_cert=certificate, legacy_cert=legacy, upstream_contract=contract,
                scopes=scopes, pilot_scope_ids=[r["scope_id"] for r in roster], pilot_roster=roster,
                generator_index={key: value["records"] for key, value in index.items()}, ancestry=ancestry)
