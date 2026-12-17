"""Derive Table S12 from the public Current cross-tabulation, without microdata."""

import csv
from pathlib import Path


def summarize(source, dest, participants=1253):
    with source.open(encoding="utf-8-sig", newline="") as f:
        groups = {}
        for row in csv.DictReader(f):
            group = groups.setdefault((row["construct"], row["model"]), {})
            key = row["human_survey"], row["llm"]
            if key in group:
                raise ValueError(f"Duplicate cell {key}")
            group[key] = int(row["paired_ratings"])
    levels = ("Above", "At", "Below")
    rows = []
    for (construct, model), d in groups.items():
        if set(d) != {(a, b) for a in levels for b in levels} or min(d.values()) < 0:
            raise ValueError("Expected a complete, nonnegative three by three table")
        n = sum(d.values())
        if n != participants * 3 * 3:
            raise ValueError("Unexpected denominator for the specified sample size")
        h = sum(d["Above", b] for b in levels)
        m = sum(d[a, "Above"] for a in levels)
        both = d["Above", "Above"]
        rows.append(
            [
                construct,
                model,
                n,
                h,
                m,
                both,
                h - both,
                m - both,
                f"{100 * h / n:.4f}",
                f"{100 * m / n:.4f}",
                f"{100 * both / h:.4f}" if h else "",
            ]
        )
    with dest.open("x", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "measure",
                "model",
                "pairs",
                "human_above",
                "llm_above",
                "both_above",
                "human_only",
                "llm_only",
                "human_above_pct",
                "llm_above_pct",
                "both_as_pct_of_human_above",
            ]
        )
        w.writerows(rows)


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path, help="New output file")
    p.add_argument(
        "--source",
        type=Path,
        default=Path(__file__).resolve().parents[1]
        / "Tables"
        / "Table_S4a_Current_Joint_Categories.csv",
    )
    args = p.parse_args()
    summarize(args.source, args.out)
