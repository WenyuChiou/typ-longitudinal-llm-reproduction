"""Export Table S8 and the unrounded results underlying Table S11."""

import argparse
import csv
from pathlib import Path
import numpy as np
from reproduce import ITEMS, YEARS, MODELS, validate, scores, center
from summarize_violins import build


def export(panel, destination, *, create=True):
    validate(panel)
    if create:
        destination.mkdir(exist_ok=False, parents=True)
    records = build(panel, reference="personal")["records"]
    fields = [
        "measure",
        "source",
        "year",
        "n",
        "runs",
        "estimate",
        "ci_low",
        "ci_high",
        "sd",
        "zero_pct",
    ]
    with (destination / "Table_S8_Current_Distributions.csv").open(
        "x", encoding="utf-8-sig", newline=""
    ) as f:
        writer = csv.DictWriter(f, fields, extrasaction="ignore")
        writer.writeheader()
        for record in records:
            source = record["source"].replace(" 27B", "").replace(" 12B", "")
            writer.writerow(dict(record, source=source))

    with (destination / "Current_by_wave_and_run.csv").open(
        "x", encoding="utf-8-sig", newline=""
    ) as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "measure",
                "condition",
                "model",
                "run",
                "year",
                "n_participants",
                "human_sd",
                "llm_sd",
                "human_at_mean_pct",
                "llm_at_mean_pct",
                "mae",
                "agreement_pct",
                "expected_agreement_pct",
                "above_expected_pp",
            ]
        )
        for group, items in ITEMS.items():
            observed, responses = scores(panel, items)
            human = center(observed)
            for model in MODELS:
                simulated = center(responses[model]["current"])
                for j, year in enumerate(YEARS):
                    x = human[:, j]
                    for r in range(simulated.shape[1]):
                        y = simulated[:, r, j]
                        p = float((np.sign(y) == np.sign(x)).mean() * 100)
                        expected = float(
                            sum(
                                (np.sign(y) == k).mean() * (np.sign(x) == k).mean()
                                for k in (-1, 0, 1)
                            )
                            * 100
                        )
                        writer.writerow(
                            [
                                group,
                                "Current",
                                model,
                                r + 1,
                                year,
                                len(x),
                                x.std(ddof=1),
                                y.std(ddof=1),
                                (x == 0).mean() * 100,
                                (y == 0).mean() * 100,
                                abs(y - x).mean(),
                                p,
                                expected,
                                p - expected,
                            ]
                        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path, help="Authorized, aligned ratings in NPZ format")
    parser.add_argument("output", type=Path, help="New output directory")
    args = parser.parse_args()
    with np.load(args.panel, allow_pickle=False) as inputs:
        export(dict(inputs), args.output)
