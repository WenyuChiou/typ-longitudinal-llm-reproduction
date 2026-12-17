"""Compare complete-subset results with the accepted supplement tables."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
from math import isfinite
from pathlib import Path


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def read_unique(path, columns):
    rows = read_rows(path)
    keys = [tuple(row[column] for column in columns) for row in rows]
    if len(keys) != len(set(keys)):
        raise ValueError(f"duplicate reference row in {path.name}, keyed by {', '.join(columns)}")
    return rows


def verify(estimates, reference):
    indexed = {}
    keys = ("group", "model", "condition", "metric", "period")
    for row in read_rows(estimates):
        if row["subset"] == "ALL":
            key = tuple(row[k] for k in keys)
            if key in indexed:
                raise ValueError(f"duplicate complete-subset row: {key}")
            indexed[key] = row

    counts = Counter()
    max_error = 0.0

    def check(table, group, model, condition, metric, period, source, cols, multiplier=1):
        nonlocal max_error
        period = period.replace("–", "-").replace("→", "-")
        key = group, model, condition, metric, period
        actual = indexed[key]
        for name, src in zip(("estimate", "lower", "upper"), cols, strict=True):
            expected = source[src]
            value = actual[name]
            if multiplier < 0 and name in {"lower", "upper"}:
                value = actual["upper" if name == "lower" else "lower"]
            if not expected or expected.lower() in {"na", "nan"}:
                if value:
                    raise ValueError(f"{table} {key}: expected undefined {name}")
                continue
            ref = float(expected)
            val = float(value) * multiplier
            error = abs(ref - val)
            if not isfinite(error) or error > 2e-10:
                raise ValueError(f"{table} {key} {name}: expected {ref}, got {val}")
            max_error = max(max_error, error)
        counts[table] += 1

    default_cols = ("mean", "ci_low", "ci_high")
    def triple(name):
        return name, name + "_ci_low", name + "_ci_high"

    group_scores = read_unique(reference / "Table_S4_group_scores.csv", ('group', 'source', 'endpoint', 'period'))
    for s in group_scores:
        name = "Human" if s["source"] == "Participant self-reports" else s["source"]
        cond = "Observed" if name == "Human" else "History"
        metric = "group_mean" if s["endpoint"] == "level" else "group_signed_change"
        check("S4", s["group"], name, cond, metric, s["period"], s, default_cols)
    for s in read_unique(reference / "Table_S5_individual_scores.csv", ('group', 'model', 'year')):
        check("S5", s["group"], s["model"], "History", "individual_score_mae", s["year"], s,
              ("mae", "ci_low", "ci_high"))
    for s in read_unique(reference / "Table_S6_individual_changes.csv", ('group', 'model', 'metric', 'period')):
        direction = s["metric"] == "direction_agreement_pct"
        metric = "fixed_band_agreement" if direction else "individual_change_mae"
        group, name, period = s["group"], s["model"], s["period"]
        check("S6", group, name, "History", metric, period, s, triple("estimate"))
        check("S6", group, "Human", "Reference", metric, period, s, triple("no_change"))
        check("S6", group, name, "History", metric + "_advantage", period, s,
              triple("model_minus_no_change"), 1 if direction else -1)
    endpoints = {"level": "group_absolute_error", "group_change": "group_change_error",
                 "person_change": "individual_change_mae", "direction": "fixed_band_agreement"}
    for s in read_unique(reference / "Table_S7_history_contrasts.csv", ('group', 'model', 'outcome', 'assessment_or_interval')):
        kind = s["outcome"]
        group, name, period = s["group"], s["model"], s["assessment_or_interval"]
        metric = endpoints[kind]
        for cond in ("Current", "History"):
            check("S7", group, name, cond, metric, period, s, triple(cond.lower()))
        check("S7", group, name, "History contrast", metric + "_gain", period, s, triple("effect"))
        if kind in {"level", "group_change"}:
            mean = "group_mean" if kind == "level" else "group_signed_change"
            bias = "signed_bias" if kind == "level" else "group_change_bias"
            check("S7", group, "Human", "Observed", mean, period, s, triple("human_mean"))
            for cond in ("Current", "History"):
                check("S7", group, name, cond, mean, period, s, triple(cond.lower() + "_mean"))
                check("S7", group, name, cond, bias, period, s, triple(cond.lower() + "_gap"))
    diagnostics = {
        "exact_sign_agreement_pct": "exact_sign_agreement",
        "change_correlation": "change_correlation",
        "model_mean_absolute_change": "mean_absolute_change",
        "model_zero_change_pct": "zero_change_prevalence",
        "repeat_score_sd": "repeat_score_sd",
        "repeat_change_sd": "repeat_change_sd",
    }
    for s in read_unique(reference / "Table_S8_full_aggregate_metrics.csv", ('group', 'model', 'metric')):
        # S8 uses a legacy grouping. Only the identical 16-item outcome is comparable here.
        if s["group"] != "16-item index":
            continue
        for prefix, metric in diagnostics.items():
            label = s["metric"]
            if label == prefix:
                period = "pooled"
            elif label in {prefix + "_2005_2007", prefix + "_2007_2009"}:
                period = label.removeprefix(prefix + "_").replace("_", "-")
            else:
                continue
            name = "Qwen 3.8 27B" if s["model"] == "Qwen 3.8" else s["model"]
            for cond in ("Current", "History"):
                check("S8", s["group"], name, cond, metric, period, s, triple(cond.lower()))
    required = {"S4": 75, "S5": 30, "S6": 120, "S7": 520, "S8": 48}
    if counts != required:
        raise ValueError(f"unexpected reference table coverage: {dict(counts)}")
    return {"triplets": dict(counts), "max_absolute_difference": max_error}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("estimates", type=Path)
    parser.add_argument("reference", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.estimates, args.reference), allow_nan=False))


if __name__ == "__main__":
    main()
