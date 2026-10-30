"""Read-only descriptive analysis of sealed Full-RR2 score artifacts.

No runtime, Torch, model checkpoint, raw PCAP, H-pre or U-training values are
loaded. The confirmatory intervals are copied, never recomputed or selected.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

import numpy as np
import pandas as pd


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def records(frame: pd.DataFrame) -> list[dict]:
    return json.loads(frame.to_json(orient="records", double_precision=15))


def flips_summary(data: pd.DataFrame, keys: list[str]) -> list[dict]:
    rows = []
    for key, frame in data.groupby(keys, sort=True, dropna=False):
        key = key if isinstance(key, tuple) else (key,)
        row = dict(zip(keys, key))
        row.update(rows=len(frame), repaired=int(frame.repaired.sum()),
                   added_error=int(frame.added_error.sum()),
                   changed=int(frame.changed.sum()), unchanged=int((~frame.changed).sum()))
        row["net_repaired"] = row["repaired"] - row["added_error"]
        for col in ["CE_delta", "Brier_delta", "confidence_delta",
                    "U_probability_mass_delta", "C_probability_mass_delta"]:
            row["mean_" + col] = float(frame[col].mean())
        rows.append(row)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="outputs/task-risk-consistency-control-20261023/full-rr2-01")
    parser.add_argument("--out", default="outputs/task-risk-consistency-control-20261023/full-rr2-report-analysis-01")
    args = parser.parse_args()
    run, out = Path(args.run), Path(args.out)
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"Refusing to overwrite analysis artifacts: {out}")
    out.mkdir(parents=True, exist_ok=True)
    inputs = {}

    def read(scope: str, name: str):
        path = run / scope / "scores" / name
        seal = json.loads((run / scope / "scores/complete.json").read_text(encoding="utf-8"))
        expected = seal["files"][path.as_posix()]
        actual = sha(path)
        if actual != expected:
            raise ValueError(f"Sealed score digest mismatch: {path}")
        inputs[path.as_posix()] = actual
        if path.suffix == ".parquet":
            return pd.read_parquet(path)
        return json.loads(path.read_text(encoding="utf-8"))

    result = {
        "schema": "TRC1-Full-RR2-readonly-results-analysis-v1",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "run": run.as_posix(), "training_performed": False,
        "new_bootstrap_performed": False,
        "interpretation": {
            "formal_metrics": "Original six-class confusion per deployment x mask, then U/C class macro F1; deployment and mask equally weighted.",
            "pooled_confusions": "Raw prediction-row counts, summed across 3 mask contexts; each outer real visit occurs 3 times per arm. Not a new set of independent visits, and pooled F1 is not the formal equal-cell F1_U.",
            "source": "12 source pseudo-target tasks, 6 distinct query contents, 96 distinct visits; descriptive only. role_target is not query_deployment.",
            "outer": "60 formal roles, 30 distinct contents, 480 distinct visits, each tested in 3 masks and 10 arms. 14,400 prediction rows are not independent samples.",
            "overall_visits_column": "The original overall/deployments visits and error-count columns are means of cell-level counts, not total independent sample counts.",
            "intervals": "Copied from sealed primary.json: conditional on fixed models, no model-retraining uncertainty or external blind validation."
        }, "scopes": {},
    }
    for scope in ["outer", "source"]:
        frames = {name: read(scope, name + ".parquet") for name in
                  ["overall", "deployments", "classes", "scored-visits", "confusion-cells", "error-flips", "worst-deployment"]}
        overall, dep, classes, visits, cells, flips = (frames[x] for x in
                  ["overall", "deployments", "classes", "scored-visits", "confusion-cells", "error-flips"])
        d = {name: records(frames[name]) for name in ["overall", "deployments", "worst-deployment"]}
        d["counts"] = dict(prediction_rows=len(visits), distinct_visits=visits.visit_id.nunique(),
                           distinct_contents=visits.content_id.nunique(), roles=visits.role_id.nunique(),
                           arms=sorted(visits.arm.unique().tolist()))
        d["class_id_to_business"] = records(classes[["class_id", "business"]].drop_duplicates().sort_values("class_id"))
        d["classes_complete"] = records(classes)
        metrics = ["F1", "recall", "precision", "CE", "Brier", "accuracy"]
        d["business_mean_all_contexts"] = records(classes.groupby(["arm", "business"], sort=True)[metrics].mean().reset_index())
        d["business_mean_C_U"] = records(classes.groupby(["arm", "business", "scope"], sort=True)[metrics].mean().reset_index())
        depcol = "target" if scope == "outer" else "query_deployment"
        d["business_by_deployment_C_U"] = records(classes.groupby([depcol, "arm", "business", "scope"], sort=True)[metrics].mean().reset_index())
        d["confusions_pooled_prediction_counts"] = []
        d["major_misclassification_destinations"] = []
        labels = dict(classes[["class_id", "business"]].drop_duplicates().itertuples(index=False, name=None))
        for arm, a in cells.groupby("arm", sort=True):
            matrix = a.groupby(["truth", "prediction"])["count"].sum().unstack(fill_value=0).reindex(index=range(6), columns=range(6), fill_value=0).to_numpy(dtype=int)
            assert matrix.sum() == len(visits[visits.arm == arm])
            d["confusions_pooled_prediction_counts"].append(dict(arm=arm, matrix=matrix.tolist(),
                prediction_rows=int(matrix.sum()), row_normalized=(matrix / matrix.sum(axis=1, keepdims=True)).tolist()))
            for truth in range(6):
                destinations = sorted(((int(matrix[truth, j]), j) for j in range(6) if j != truth), reverse=True)
                d["major_misclassification_destinations"].append(dict(arm=arm, truth=truth, business=labels[truth],
                    support=int(matrix[truth].sum()), errors=int(matrix[truth].sum() - matrix[truth, truth]),
                    destinations=[dict(prediction=j, business=labels[j], count=n) for n, j in destinations if n]))
        keys = ["candidate", "reference"]
        d["error_flips_overall"] = flips_summary(flips, keys)
        d["error_flips_C_U"] = flips_summary(flips, keys + ["is_U"])
        d["error_flips_deployment_C_U"] = flips_summary(flips, keys + [depcol, "is_U"])
        d["error_flips_business_C_U"] = flips_summary(flips, keys + ["label_id", "is_U"])
        d["error_flips_complete_strata"] = flips_summary(flips, keys + [depcol, "label_id", "is_U"])
        d["differences_descriptive"] = []
        indexed = overall.set_index("arm")
        pairs = [("R-P", b) for b in ["Z-P", "M-P", "R-G", "L-P", "S", "Raw"]]
        pairs += [("L-P", "Z-P"), ("R-G", "M-G"), ("M-P", "Z-P")]
        for left, right in pairs:
            if left not in indexed.index or right not in indexed.index:
                continue
            row = dict(candidate=left, reference=right, descriptive_only=True)
            for col in ["F1_all", "F1_U", "F1_C", "CE", "Brier", "CE_U", "Brier_U", "CE_C", "Brier_C", "accuracy"]:
                row[col + "_delta"] = float(indexed.loc[left, col] - indexed.loc[right, col])
            d["differences_descriptive"].append(row)
        if scope == "outer":
            d["primary_original"] = read(scope, "primary.json")
            d["C_cost_original"] = read(scope, "C-cost.json")
            d["explanatory_original"] = read(scope, "explanatory.json")
            d["alias_L_P_Z_P"] = []
            for left, right in [("L-P", "Z-P"), ("L-G", "Z-G")]:
                merged = visits[visits.arm == left].merge(visits[visits.arm == right], on=["role_id", "visit_id"], suffixes=("_l", "_r"), validate="one_to_one")
                delta = np.array([merged[f"p{j}_l"] - merged[f"p{j}_r"] for j in range(6)])
                d["alias_L_P_Z_P"].append(dict(left=left, right=right, matched_rows=len(merged),
                    changed_predictions=int((merged.prediction_l != merged.prediction_r).sum()),
                    probabilities_bitwise_equal=bool((delta == 0).all()), max_probability_abs_difference=float(np.max(np.abs(delta)))))
        result["scopes"][scope] = d
    result["input_sha256"] = inputs
    result["script_sha256"] = sha(Path(__file__))
    result["complete_tables"] = ["overall", "deployments", "classes_complete", "business_mean_all_contexts", "business_mean_C_U", "business_by_deployment_C_U", "confusions_pooled_prediction_counts", "major_misclassification_destinations", "error_flips_overall", "error_flips_C_U", "error_flips_deployment_C_U", "error_flips_business_C_U", "error_flips_complete_strata", "differences_descriptive"]
    target = out / "results.json"
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False,
                                default=lambda value: value.item() if isinstance(value, np.generic) else str(value)), encoding="utf-8")
    print(json.dumps({"result": target.as_posix(), "sha256": sha(target), "inputs_verified": len(inputs), "scopes": {k: v["counts"] for k, v in result["scopes"].items()}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
