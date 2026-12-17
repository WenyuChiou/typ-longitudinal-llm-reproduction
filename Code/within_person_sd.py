"""Recalculate the descriptive summary in Table S8a from aligned item arrays."""

import argparse
import csv
from pathlib import Path

import numpy as np

import reproduce as core


def summarize(panel):
    core.validate(panel)
    if np.any(np.isfinite(panel["human"]).all(axis=1).sum(axis=-1) < 13):
        raise ValueError("Each participant needs at least 13 common items.")
    rows = []
    for measure, items in core.ITEMS.items():
        observed, models = core.scores(panel, items)
        for source in ["Human survey", *core.MODELS]:
            if source == "Human survey":
                groups = [("Observed", observed[:, None, :])]
            else:
                groups = [(c.title(), models[source][c]) for c in ("current", "history")]
            for condition, x in groups:
                # Axes are participant, run, and wave. Average SDs, not variances.
                by_person = x.std(axis=2, ddof=1)
                for i, avg in enumerate(by_person.mean(axis=0)):
                    rows.append(
                        dict(
                            measure=measure,
                            source=source,
                            condition=condition,
                            run=i + 1 if source != "Human survey" else "observed",
                            n_participants=len(x),
                            mean_person_sd=float(avg),
                        )
                    )
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--input", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.demo:
        print("Synthetic example only. No empirical estimates.")
        panel = core.synthetic_panel()
    else:
        with np.load(args.input, allow_pickle=False) as data:
            panel = dict(data)
    rows = summarize(panel)
    with args.out.open("x", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    print(args.out.name, len(rows))
