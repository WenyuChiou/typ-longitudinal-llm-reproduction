"""Export primary longitudinal survey comparisons from authorized local arrays."""

from __future__ import annotations

import argparse
import csv
from hashlib import file_digest
import json
from pathlib import Path
import platform

import numpy as np

from primary_analysis import analyze, validate


FIELDS = (
    "group",
    "question",
    "model",
    "condition",
    "metric",
    "period",
    "estimate",
    "lower",
    "upper",
    "n_bootstrap_defined",
    "n_people",
)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def load(path):
    with np.load(path, allow_pickle=False) as data:
        allowed = {"human", "generated", "weights", "band"}
        if not {"human", "generated", "band"}.issubset(data.files) or not set(data.files) <= allowed:
            raise ValueError("input must contain human, generated, band, and optional weights")
        for key in data.files:
            if data[key].dtype.kind not in {"i", "u", "f"}:
                raise ValueError(f"{key} must contain real numeric values")
        human = data["human"].astype(float)
        generated = data["generated"].astype(float)
        weights = data["weights"].astype(float) if "weights" in data.files else None
        band_array = data["band"]
        if band_array.ndim:
            raise ValueError("band must be scalar")
        band = float(band_array)
    validate(human, generated, weights, band)
    return human, generated, weights, band


def demo():
    people = 12
    base = np.arange(people * 3 * 16).reshape(people, 3, 16) % 5
    human = base.astype(float)
    generated = np.empty((2, 2, 3, people, 3, 16), dtype=float)
    for model in range(2):
        for condition in range(2):
            for repeat in range(3):
                generated[model, condition, repeat] = np.clip(
                    human + model - condition + (repeat - 1), 0, 4
                )
    generated[:, 1, :, :, 0] = generated[:, 0, :, :, 0]
    rng = np.random.default_rng(20261011)
    weights = rng.multinomial(people, np.full(people, 1 / people), size=100)
    return human, generated, weights, 0.25


def write_csv(path, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def run(arrays, output, metadata):
    human, generated, weights, band = arrays
    primary, contrasts = analyze(human, generated, weights, band)
    output.mkdir(parents=True, exist_ok=False)
    write_csv(output / "primary_estimates.csv", primary)
    write_csv(output / "history_contrasts.csv", contrasts)
    record = {
        **metadata,
        "people": len(human),
        "repetitions": generated.shape[2],
        "bootstrap_draws": 0 if weights is None else len(weights),
        "fixed_band": band,
        "primary_rows": len(primary),
        "history_contrast_rows": len(contrasts),
        "new_model_requests": 0,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "reproduction_boundary": (
            "Outputs reproduce the documented primary estimators from supplied scored arrays. "
            "They do not reconstruct prompts, model responses, bootstrap strata, or the legacy S8 table."
        ),
    }
    record["files"] = {
        name: digest(output / name)
        for name in ("primary_estimates.csv", "history_contrasts.csv")
    }
    with (output / "run_metadata.json").open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2, allow_nan=False)
        stream.write("\n")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="authorized local NPZ archive")
    source.add_argument("--demo", action="store_true", help="run synthetic data")
    parser.add_argument("--output", required=True, type=Path, help="new output directory")
    args = parser.parse_args()
    if args.demo:
        arrays = demo()
        metadata = {"input_type": "synthetic"}
    else:
        arrays = load(args.input)
        metadata = {"input_type": "local_arrays", "input_sha256": digest(args.input)}
    print(json.dumps(run(arrays, args.output, metadata), allow_nan=False))


if __name__ == "__main__":
    main()
