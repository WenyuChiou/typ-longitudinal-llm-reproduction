"""Create unrounded versions of the paper tables from the published summaries."""

import csv
from math import isclose
from statistics import mean

import audit_above_mean
from reproduce import ITEMS, MODELS, YEARS, OUTPUTS


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def index(rows, *columns):
    rows = list(rows)
    by_key = {tuple(r[k] for k in columns): r for r in rows}
    if len(by_key) != len(rows):
        raise ValueError(f"Duplicate rows for {columns}")
    return by_key


def interval(row):
    return tuple(float(row[k]) for k in ("estimate", "ci_low", "ci_high"))


def improvement(metric, triplet):
    """Report a reduction in MAE and an increase in agreement or NSE as positive."""
    estimate, low, high = triplet
    if metric == "mae":
        return -estimate, -high, -low
    return estimate, low, high


def condition_results(tables):
    """Use paired intervals from the difference rows, never subtract CI endpoints."""
    pooled = index(
        (
            r
            for kind in ("direction", "continuous")
            for r in tables[kind]
            if r["group"] == "Overall" and r.get("wave", "all") == "all"
        ),
        "construct",
        "model",
        "condition",
        "metric",
    )
    runs = index(tables["runs"], "construct", "model", "condition", "run")
    estimates, by_run = [], []
    differences = {"mae": "mae_difference", "agreement_pct": "agreement_gain_pp", "nse": "nse_gain"}
    for measure in ITEMS:
        for model in MODELS:
            for metric, change in differences.items():
                keys = dict(measure=measure, model=model, metric=metric)
                a = interval(pooled[measure, model, "current", metric])
                b = interval(pooled[measure, model, "history", metric])
                delta = interval(pooled[measure, model, "history_minus_current", change])
                effect, lo, hi = improvement(metric, delta)
                gains = []
                for r in range(1, 4):
                    x, y = (
                        float(runs[measure, model, cond, str(r)][metric])
                        for cond in ("current", "history")
                    )
                    gain = x - y if metric == "mae" else y - x
                    gains.append(gain)
                    by_run.append(
                        dict(
                            **keys,
                            run=r,
                            Current=x,
                            History=y,
                            History_minus_Current=y - x,
                            improvement=gain,
                        )
                    )
                if not (
                    isclose(b[0] - a[0], delta[0], abs_tol=1e-10, rel_tol=0)
                    and isclose(mean(gains), effect, abs_tol=1e-10, rel_tol=0)
                ):
                    raise ValueError(f"Inconsistent paired result for {keys}")
                if lo == hi == 0:
                    favored = "identical"
                elif lo > 0:
                    favored = "History"
                elif hi < 0:
                    favored = "Current"
                else:
                    favored = "uncertain"
                estimates.append(
                    dict(
                        **keys,
                        Current=a[0],
                        Current_low=a[1],
                        Current_high=a[2],
                        History=b[0],
                        History_low=b[1],
                        History_high=b[2],
                        improvement=effect,
                        low=lo,
                        high=hi,
                        favored_by_pointwise_CI=favored,
                        History_minus_Current=delta[0],
                        HC_low=delta[1],
                        HC_high=delta[2],
                        improved_runs=sum(x > 0 for x in gains),
                        worse_runs=sum(x < 0 for x in gains),
                    )
                )
    return estimates, by_run


def build(source, output):
    """Generate table values as CSV files. Retain precision until typesetting."""
    tables = {key: read(source / filename) for key, filename in OUTPUTS.items()}
    out = output / "Paper"
    out.mkdir()
    estimates, by_run = condition_results(tables)
    write(out / "SQ2_Estimates.csv", estimates)
    write(out / "SQ2_By_Run.csv", by_run)
    # Table_2.csv combines the two later waves for Tables S6a and S6c. SQ2_Estimates.csv covers all three waves.
    later = read(source / "Table_S6a_Later_Waves.csv")
    write(
        out / "Table_2.csv",
        [r for r in later if (r["measure"], r["waves"]) == ("16-item index", "2007 and 2009")],
    )
    write(
        out / "Table_3.csv",
        [
            r
            for r in tables["sex"]
            if r["construct"] == "16-item index"
            and r["scale"] == "centered"
            and r["metric"] == "model_minus_human_contrast"
        ],
    )
    reference = index(tables["reference"], "construct", "model", "condition", "metric")
    s9 = []
    for r in tables["continuous"]:
        if (r["group"], r["condition"], r["metric"]) != ("Overall", "current", "mae"):
            continue
        base = dict(measure=r["construct"], model=r["model"])
        for name in ("mae", "agreement_pct", "unmatched_expected_pct", "matched_minus_expected_pp"):
            row = r if name == "mae" else reference[r["construct"], r["model"], "current", name]
            s9.append(
                dict(**base, metric=name, **{k: row[k] for k in ("estimate", "ci_low", "ci_high")})
            )
    write(out / "Table_S9.csv", s9)
    combined = index(tables["runs"], "construct", "model", "run", "condition")
    s10 = []
    for measure in ITEMS:
        for model in MODELS:
            for run in ("1", "2", "3"):
                row = dict(measure=measure, model=model, run=run)
                for condition in ("current", "history"):
                    values = combined[measure, model, run, condition]
                    for metric in ("mae", "agreement_pct", "nse"):
                        row[condition + "_" + metric] = values[metric]
                s10.append(row)
    write(out / "Table_S10.csv", s10)
    for name, path in (
        ("S11a", "Current_by_wave_and_run.csv"),
        ("S11b", "Table_S11b_History_by_wave_and_run.csv"),
    ):
        annual = index(read(source / path), "measure", "model", "run", "year")
        rows = []
        for r in s10:
            keys = r["measure"], r["model"], r["run"]
            row = dict(zip(("measure", "model", "run"), keys))
            for year in YEARS:
                for metric in ("mae", "agreement_pct"):
                    row[f"{metric}_{year}"] = annual[*keys, str(year)][metric]
            rows.append(row)
        write(out / f"Table_{name}.csv", rows)
    audit_above_mean.summarize(
        source / OUTPUTS["joint"],
        out / "Table_S12.csv",
        int(tables["current"][0]["n_participants"]),
    )
