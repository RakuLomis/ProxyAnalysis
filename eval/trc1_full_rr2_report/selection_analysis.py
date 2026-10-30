"""Read-only TRC1 Full-RR2 selection/held-C closeout; never loads tensors."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import statistics

# Import order deliberately follows the authenticated runtime workaround.
import pandas as pd


COORDINATES = [
    "log(N_unique+0.5)", "asinh(D_unique)",
    "log(E_up-R_unique_up+0.5)", "log(E_down-R_unique_down+0.5)",
    "log(U_up-E_up+0.5)", "log(U_down-E_down+0.5)",
    "D_packet", "log(packet_run_pair_surplus+0.5)",
    "log(P_up-max(E_up,R_packet_up)+0.5)",
    "log(P_down-max(E_down,R_packet_down)+0.5)",
    "log(W_up-max(U_up,P_up)+0.5)",
    "log(W_down-max(U_down,P_down)+0.5)",
]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def stats(values):
    values = list(values)
    return dict(n=len(values), mean=statistics.mean(values),
                median=statistics.median(values), minimum=min(values), maximum=max(values))


def compact(rows):
    out = {}
    for key, group in rows.items():
        ids = Counter(x["candidate_id"] for x in group)
        signs = Counter(x["sign"] for x in group)
        out[key] = dict(n=len(group), zero_count=ids[0], zero_rate=ids[0]/len(group),
            candidate_ids=dict(sorted(ids.items())), signs=dict(signs),
            coordinates=dict(Counter(x["coordinate"] for x in group)),
            relative_M_improvement=stats(x["M_relative_improvement"] for x in group),
            relative_Q_improvement=stats(x["Q_relative_improvement"] for x in group),
            M_improved=sum(x["M_change"] < -1e-12 for x in group),
            Q_improved=sum(x["Q_change"] < -1e-12 for x in group),
            M_worsened=sum(x["M_change"] > 1e-12 for x in group),
            Q_worsened=sum(x["Q_change"] > 1e-12 for x in group))
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, default=Path("outputs/task-risk-consistency-control-20261023/full-rr2-01"))
    parser.add_argument("--output", type=Path, default=Path("outputs/task-risk-consistency-control-20261023/full-rr2-report-selection-01/selection.json"))
    args = parser.parse_args()
    run = args.run
    receipts = {}
    receipt_files = sorted((run/"P3/folds").rglob("receipt.json"))
    for path in receipt_files:
        d = load(path)
        assert d["passed"] and d["H_reads"] == d["query_reads"] == d["target_U_training_numeric_reads"] == 0
        receipts[(d["role_id"], d["K"], d["fold"])] = d
    assert len(receipts) == 576
    rows = []
    grouped = defaultdict(list)
    agreements = defaultdict(list)
    mappings = set()
    numerical_replay_count = 0
    physical_fold_receipt_count = 0
    for d in receipts.values():
        numerical_replay_count += sum(bool(x.get("reused")) for x in d["main_records"])
        physical_fold_receipt_count += len(d["main_records"])-sum(bool(x.get("reused")) for x in d["main_records"])
    paths = sorted((run/"P3/selection").rglob("choices.json"))
    assert len(paths) == 72
    for path in paths:
        d = load(path)
        assert d["passed"] and not d["query_used_for_selection"] and not d["H_used_for_selection"]
        rid, kind, target = d["role_id"], d["kind"], d["role_target"]
        mappings.add((kind, target, d["query_deployment"]))
        for K in ("P", "G"):
            folds = [receipts[(rid, K, f)] for f in range(4)]
            total = sum(x["held_contents"] for x in folds)
            raw = {metric: [sum(x["held_contents"]*x["scores"][j][metric] for x in folds)/total
                            for j in range(25)] for metric in ("M_raw", "Q_raw")}
            for selector in ("M", "R"):
                arm = selector+"-"+K
                choice = d["choices"][arm]
                j = choice["candidate_id"]
                metric = "M_raw" if selector == "M" else "Q_raw"
                assert max(abs(a-b) for a,b in zip(raw[metric],choice["raw_values"])) < 1e-12
                nz = [(i,x) for i,x in enumerate(choice["delta"]) if x]
                assert len(nz) <= 1
                coord = COORDINATES[nz[0][0]] if nz else "zero"
                row = dict(kind=kind,role_id=rid,role_target=target,query_deployment=d["query_deployment"],
                    arm=arm,candidate_id=j,coordinate=coord,
                    sign=("positive" if nz[0][1] > 0 else "negative") if nz else "zero",
                    held_contents=total, Q_zero=raw["Q_raw"][0], Q_selected=raw["Q_raw"][j],
                    M_zero=raw["M_raw"][0], M_selected=raw["M_raw"][j])
                for k in ("M", "Q"):
                    row[k+"_change"] = row[k+"_selected"]-row[k+"_zero"]
                    row[k+"_relative_improvement"] = 1-row[k+"_selected"]/max(row[k+"_zero"],1e-12)
                rows.append(row)
                grouped[kind+"/"+arm].append(row)
                grouped[kind+"/"+target+"/"+arm].append(row)
            agree = d["choices"]["M-"+K]["candidate_id"] == d["choices"]["R-"+K]["candidate_id"]
            agreements[kind+"/"+K].append(agree)
            agreements[kind+"/"+target+"/"+K].append(agree)
    fits = load(run/"closeout/fit-records.json")["records"]
    assert len(fits) == 13014 and all(x["state"] == "accepted" for x in fits)
    final_fits = sum(x.get("fold") is None for x in fits)
    assert final_fits == 308 and len(fits)-final_fits == physical_fold_receipt_count == 12706
    assert numerical_replay_count == 1694
    aliases = sorted((run/"P3/final").rglob("*old-zero-alias.json"))
    assert len(aliases) == 112
    registry = load(run/"manifests/endpoint-registry.json")
    calibration_tasks = pd.read_parquet(run/"calibration/task-metrics.parquet")
    assert calibration_tasks.training_calibration_diagnostic.all() and not calibration_tasks.independent_evaluation.any()
    output = dict(schema="trc1-full-rr2-readonly-selection-report-v1",
        inputs=dict(run=str(run),choices=len(paths),receipts=len(receipt_files)),
        scope=dict(new_training=False, model_or_kernel_tensor_loads=0, actual_H_pre_reads=0,
                   target_U_training_numeric_reads=0, descriptions_only=True),
        definitions=dict(weight="held-content-count weighted four-fold mean before normalization",
            M="fixed-zero-student projected source-score recovery MSE; G excludes within-post anonymous constant",
            Q="fully fitted candidate student real held-C six-class CE",
            regularization="raw(candidate)/max(raw(zero),1e-12) + sum(delta^2)/12; tie1e-4, then smallest norm/id",
            differences="selected minus zero; negative is better",relative_improvement="1-selected/zero; positive is better"),
        summary=compact(grouped),
        M_R_same_candidate={k:dict(n=len(v),same=sum(v),rate=sum(v)/len(v)) for k,v in agreements.items()},
        role_target_query_deployment=[dict(kind=k,role_target=t,query_deployment=q) for k,t,q in sorted(mappings)],
        fit_accounting=dict(total_new_fits=len(fits),P3_fold_new_fits=len(fits)-final_fits,
            final_new_fits=final_fits,historical_candidate_replays=numerical_replay_count,
            final_old_zero_aliases=len(aliases),logical_models=registry["new_logical_models"],
            registry_physical_new_fits=registry["physical_new_fits"]),
        calibration_overall=pd.read_parquet(run/"calibration/overall.parquet").to_dict("records"),
        source_query_overall=pd.read_parquet(run/"source/scores/overall.parquet").to_dict("records"),
        interpretation_limits=["Held-C raw selection improvements are in-selection objectives, not independent benefits.",
            "Final calibration C scores reuse training C; they are not outer H C or source-query C scores.",
            "Source role_target is organizational only: report actual query_deployment separately.",
            "A held-C improvement without H improvement is descriptive selection-to-evaluation transfer evidence, not a causal source diagnosis.",
            "Choices are finite 25-point perturbations of frozen CC1, not retrained channel/generator models."],
        rows=rows)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(output,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    print(json.dumps(dict(output=str(args.output),sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
                         fit_accounting=output["fit_accounting"],agreement=output["M_R_same_candidate"]),ensure_ascii=False))


if __name__ == "__main__":
    main()
