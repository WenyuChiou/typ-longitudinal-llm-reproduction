"""Run the two-model sensitivity analysis on authorized local arrays or a synthetic example."""

from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from hashlib import file_digest
import json
from pathlib import Path
import platform

import numpy as np

from analysis import analyze

ARRAY_KEYS = {"human", "generated", "weights", "band"}
ROW_FIELDS = (
    "group", "subset", "model", "condition", "metric", "period", "estimate",
    "lower", "upper", "n_bootstrap_defined", "n_people",
)


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def validate(human, generated, weights, band):
    if human.ndim != 3 or human.shape[1:] != (3, 16) or human.shape[0] < 2:
        raise ValueError("human must have shape (people >= 2, 3, 16)")
    people = human.shape[0]
    if (
        generated.ndim != 6 or generated.shape[:2] != (2, 2)
        or generated.shape[2] < 3 or generated.shape[3:] != (people, 3, 16)
    ):
        raise ValueError("generated must have shape (2, 2, repetitions >= 3, people, 3, 16)")
    if weights.ndim != 2 or weights.shape[1] != people or weights.shape[0] < 2:
        raise ValueError("weights must have shape (draws >= 2, people)")
    finite = human[np.isfinite(human)]
    if np.isinf(human).any() or np.any((finite < 0) | (finite > 4) | (finite % 1 != 0)):
        raise ValueError("human scores must be integers from 0 to 4 or NaN")
    if not np.isfinite(generated).all() or np.any(
        (generated < 0) | (generated > 4) | (generated % 1 != 0)
    ):
        raise ValueError("generated scores must be integers from 0 to 4")
    if np.any(np.isfinite(human).all(axis=1).sum(axis=1) < 13):
        raise ValueError("each participant must have at least 13 items common to all waves")
    if not np.array_equal(generated[:, 0, :, :, 0], generated[:, 1, :, :, 0]):
        raise ValueError("the two conditions must share the same first-wave answers")
    if not np.isfinite(weights).all() or np.any((weights < 0) | (weights % 1 != 0)):
        raise ValueError("weights must contain finite nonnegative integer resample counts")
    if not np.all(weights.sum(axis=1) == people):
        raise ValueError("each bootstrap resample must retain the cohort size")
    if not np.isfinite(band) or not 0 < band <= 4:
        raise ValueError("band must be a finite positive score distance up to 4")


def load_arrays(path: Path):
    with np.load(path, allow_pickle=False) as data:
        if set(data.files) != ARRAY_KEYS or len(data.files) != len(ARRAY_KEYS):
            raise ValueError("expected only human, generated, weights, and band arrays")
        arrays = [data[key] for key in ("human", "generated", "weights", "band")]
        for key, array in zip(("human", "generated", "weights", "band"), arrays, strict=True):
            if array.dtype.kind not in {"i", "u", "f"}:
                raise ValueError(f"{key} must contain real integers or floats")
        human, generated, weights, band = arrays
        if band.ndim != 0:
            raise ValueError("band must be a scalar")
        return human.astype(float), generated.astype(float), weights.astype(float), float(band)


def demo():
    rng = np.random.default_rng(1948)
    people = 32
    human = rng.integers(0, 5, (people, 3, 16)).astype(float)
    human[0, 0, 15] = np.nan
    generated = rng.integers(0, 5, (2, 2, 3, people, 3, 16)).astype(float)
    generated[:, 1, :, :, 0] = generated[:, 0, :, :, 0]
    weights = rng.multinomial(people, np.full(people, 1 / people), size=200)
    return human, generated, weights, 0.25


def write_table(path, fields, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def contrast_class(lower, upper, tolerance=1e-12):
    if lower is None or upper is None or not np.isfinite((lower, upper)).all():
        return "undefined"
    if lower > tolerance:
        return "above zero"
    if upper < -tolerance:
        return "below zero"
    return "includes zero"


def repetition_summary(rows, repeats):
    """Summarize the range over leave-one-repetition-out analyses of each contrast."""
    keys = ("group", "model", "condition", "metric", "period")
    indexed = defaultdict(dict)
    for row in rows:
        if row["metric"].endswith(("_gain", "_advantage")):
            indexed[tuple(row[k] for k in keys)][row["subset"]] = row
    for key, runs in sorted(indexed.items()):
        full_row = runs["ALL"]
        omitted = [
            r for subset, r in runs.items()
            if subset != "ALL" and len(subset.split("+")) == repeats - 1
        ]
        if len(omitted) != repeats:
            raise ValueError(f"inconsistent subset coverage: {key}")
        classes = [contrast_class(r["lower"], r["upper"]) for r in omitted]
        primary = contrast_class(full_row["lower"], full_row["upper"])
        points = [r["estimate"] for r in omitted if r["estimate"] is not None]
        yield {
            **dict(zip(keys, key, strict=True)),
            "full_estimate": full_row["estimate"],
            "full_ci_class": primary,
            "minimum_leave_one_out_estimate": min(points) if points else None,
            "maximum_leave_one_out_estimate": max(points) if points else None,
            "leave_one_out_interval_classes": " | ".join(
                f"{r['subset']}: {c}" for r, c in zip(omitted, classes, strict=True)
            ),
            "interval_class_changes": sum(c != primary for c in classes),
        }


def run(human, generated, weights, band, output, metadata):
    validate(human, generated, weights, band)
    rows = analyze(human, generated, weights, band)
    summary = list(repetition_summary(rows, generated.shape[2]))
    if not rows or not summary:
        raise ValueError("analysis returned empty results")
    output.mkdir(parents=True, exist_ok=False)
    write_table(output / "sensitivity_estimates.csv", ROW_FIELDS, rows)
    write_table(output / "repetition_summary.csv", tuple(summary[0]), summary)
    report = {
        **metadata, "people": len(human), "models": generated.shape[0], "waves": [2005, 2007, 2009],
        "repetitions": generated.shape[2], "bootstrap_draws": len(weights), "fixed_band": band,
        "new_model_requests": 0, "estimates": len(rows), "sensitivity_contrasts": len(summary),
        "python": platform.python_version(), "numpy": np.__version__,
    }
    for name in ("sensitivity_estimates.csv", "repetition_summary.csv"):
        report.setdefault("files", {})[name] = digest(output / name)
    with (output / "run_metadata.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--input", type=Path, help="authorized local NPZ file")
    mode.add_argument("--demo", action="store_true", help="use deterministic synthetic input")
    parser.add_argument("--output", required=True, type=Path, help="new output directory")
    args = parser.parse_args()
    metadata = {"input_type": "synthetic"} if args.demo else {
        "input_type": "local_arrays", "input_sha256": digest(args.input)
    }
    arrays = demo() if args.demo else load_arrays(args.input)
    print(json.dumps(run(*arrays, args.output, metadata), allow_nan=False))


if __name__ == "__main__":
    main()
