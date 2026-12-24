"""Recompute seven aggregate tables from aligned item arrays or a synthetic panel."""

import argparse
import csv
from pathlib import Path

import numpy as np


MODELS = ("Qwen", "Ministral")
CONDITIONS = ("current", "history")
YEARS = (2005, 2007, 2009)
ITEMS = {
    "16-item index": tuple(range(1, 17)),
    "Somatization": (1, 2, 6, 8, 9, 10),
    "Sleep difficulties": (7, 12, 13),
    "Depressive symptoms": (3, 4, 5, 16),
    "Hostility": (11, 14, 15),
}
SEED, DRAWS = 20261011, 2000
CLASSES = {-1: "below", 0: "equal", 1: "above"}
OUTPUTS = {
    "current": "Table_S4_Current_Agreement.csv",
    "joint": "Table_S4a_Current_Joint_Categories.csv",
    "direction": "Table_S5_Direction_Estimates.csv",
    "continuous": "Table_S6_Continuous_Estimates.csv",
    "sex": "Table_S7_Sex_Contrasts.csv",
    "reference": "Matching_reference.csv",
    "runs": "Centered_results_by_run.csv",
}


def synthetic_panel():
    """Invent item-level data to exercise the analysis, including a missing item."""
    rng = np.random.default_rng(8472)
    n = 72
    panel = {
        "strata": np.repeat([0, 1, 2], n // 3),
        "sex": np.tile(["Female", "Male"], n // 2),
        "human": rng.integers(0, 5, (n, 3, 16)).astype(float),
    }
    panel["human"][0, 1, 0] = np.nan
    for model in MODELS:
        current = rng.integers(0, 5, (n, 3, 3, 16))
        history = rng.integers(0, 5, current.shape)
        history[:, :, 0] = current[:, :, 0]
        panel[model.lower() + "_current"] = current
        panel[model.lower() + "_history"] = history
    return panel


def validate(panel):
    human, sex, strata = panel["human"], panel["sex"], panel["strata"]
    n = len(human)
    if human.shape != (n, 3, 16) or sex.shape != (n,) or strata.shape != (n,):
        raise ValueError("Invalid human, sex or strata dimensions. See README.")
    if set(sex) != {"Female", "Male"} or strata.dtype.kind not in "iu":
        raise ValueError("Supply both sex groups and integer stratum labels.")
    for key in ["human"] + [m.lower() + "_" + c for m in MODELS for c in CONDITIONS]:
        x = panel[key]
        if key != "human" and x.shape != (n, 3, 3, 16):
            raise ValueError(f"Invalid dimensions for {key}.")
        if x.dtype.kind not in "iuf" or np.isinf(x).any():
            raise ValueError(f"Invalid data type or infinite ratings in {key}.")
        if key != "human" and np.isnan(x).any():
            raise ValueError(f"Missing model ratings in {key}.")
        if np.any((x < 0) | (x > 4) | ((x != np.rint(x)) & np.isfinite(x))):
            raise ValueError(f"Expected integer ratings from 0 through 4 in {key}.")
    common_count = np.isfinite(human).all(axis=1).sum(axis=1)
    if np.any(common_count < 13):
        raise ValueError("Each participant needs at least 13 valid items in common across waves.")
    for model in MODELS:
        anchor = [panel[model.lower() + "_" + c][:, :, 0] for c in CONDITIONS]
        if not np.array_equal(*anchor):
            raise ValueError(f"Current and History must share the first wave for {model}.")


def scores(panel, items):
    """Use the same person's complete-across-wave items for every source and run."""
    selected = np.asarray(items) - 1
    values = panel["human"][..., selected].astype(float)
    valid = np.isfinite(values).all(axis=1)
    count = valid.sum(axis=1)
    if np.any(count == 0):
        raise ValueError("Each person needs a complete item in every construct.")
    human = np.where(valid[:, None], values, 0.0).sum(axis=-1) / count[:, None]
    simulated = {}
    for model in MODELS:
        simulated[model] = {}
        for cond in CONDITIONS:
            raw = panel[model.lower() + "_" + cond][..., selected].astype(float)
            kept = np.where(valid[:, None, None], raw, 0.0)
            simulated[model][cond] = kept.sum(axis=-1) / count[:, None, None]
    return human, simulated


def weights(strata, stream=None):
    """Row 0 gives sample means. Each subsequent row resamples whole people."""
    n = len(strata)
    pools = [np.flatnonzero(strata == label) for label in np.unique(strata)]
    w = np.empty((DRAWS + 1, n))
    w[0] = 1 / n
    if stream is None:
        rng = np.random.default_rng(SEED)
        for draw in range(1, DRAWS + 1):
            sample = np.concatenate([rng.choice(p, len(p), replace=True) for p in pools])
            w[draw] = np.bincount(sample, minlength=n) / n
    else:
        # Table S7 uses independent, sex-specific multinomial count streams.
        rng = np.random.default_rng(stream)
        for pool in pools:
            size = len(pool)
            w[1:, pool] = rng.multinomial(size, np.full(size, 1 / size), DRAWS) / n
    np.testing.assert_allclose(w.sum(axis=1), 1, atol=1e-13, rtol=0)
    return w


def center(x, snap=True):
    deviation = x - x.mean(axis=-1, keepdims=True)
    if snap:
        deviation[np.abs(deviation) <= 1e-12] = 0.0
    return deviation


def summary(values, column="estimate"):
    low, high = np.quantile(values[1:], [0.025, 0.975])
    return {column: values[0], "ci_low": low, "ci_high": high}


def add(table, keys, metric, values):
    table.append({**keys, "metric": metric, **summary(values)})


def by_wave(samples):
    yield "all", samples.mean(axis=1)
    for j, year in enumerate(YEARS):
        yield year, samples[:, j]


def sex_contrasts(tables, construct, human, simulated, contrast):
    rows = tables["sex"]
    for scale in ("centered", "original"):
        transform = center if scale == "centered" else lambda x: x
        human_gap = contrast(transform(human))
        for j, year in enumerate(YEARS):
            keys = dict(
                construct=construct,
                scale=scale,
                wave=year,
                source="Human survey",
                condition="observed",
            )
            add(rows, keys, "female_minus_male", human_gap[:, j])
        for model, conditions in simulated.items():
            for cond, raw in conditions.items():
                gap = contrast(transform(raw).mean(axis=1))
                for j, year in enumerate(YEARS):
                    keys = dict(
                        construct=construct, scale=scale, wave=year, source=model, condition=cond
                    )
                    add(rows, keys, "female_minus_male", gap[:, j])
                    add(rows, keys, "model_minus_human_contrast", (gap - human_gap)[:, j])


def overall_tables(tables, construct, model, cond, w, human, simulated):
    h, z = center(human), center(simulated)
    hs, zs = np.sign(h), np.sign(z)
    hit = hs[:, None, :] == zs
    keys = dict(construct=construct, model=model, condition=cond)
    agreement = 100 * (w @ hit.mean(axis=(1, 2)))
    expected = np.zeros(len(w))
    for label in CLASSES:
        # Preserve wave-specific class frequencies under independent matching.
        human_share = w @ (hs == label)
        model_share = w @ (zs == label).mean(axis=1)
        expected += 100 * (human_share * model_share).mean(axis=1)
    add(tables["reference"], keys, "agreement_pct", agreement)
    add(tables["reference"], keys, "unmatched_expected_pct", expected)
    add(tables["reference"], keys, "matched_minus_expected_pp", agreement - expected)

    for r in range(z.shape[1]):
        error = z[:, r, :] - h
        tables["runs"].append(
            dict(
                **keys,
                run=r + 1,
                agreement_pct=100 * hit[:, r, :].mean(),
                mae=np.abs(error).mean(),
                nse=1 - (error**2).sum() / (h**2).sum(),
            )
        )
    if cond == "current":
        for year, values in by_wave((100 * w) @ hit.mean(axis=1)):
            tables["current"].append(
                dict(
                    construct=construct,
                    model=model,
                    wave=year,
                    condition="Current",
                    n_participants=len(h),
                    n_runs=z.shape[1],
                    **summary(values, "agreement_pct"),
                )
            )
        for i, human_label in enumerate(("Below", "At", "Above"), -1):
            for j, model_label in enumerate(("Below", "At", "Above"), -1):
                count = np.count_nonzero((hs[:, None, :] == i) & (zs == j))
                tables["joint"].append(
                    dict(
                        construct=construct,
                        model=model,
                        human_survey=human_label,
                        llm=model_label,
                        paired_ratings=count,
                        denominator=hit.size,
                        percent=100 * count / hit.size,
                    )
                )


def group_tables(tables, construct, group, mask, w, human, simulated):
    direction, continuous = tables["direction"], tables["continuous"]
    n = int(mask.sum())
    base = dict(group=group, construct=construct, n_people=n)
    hs = np.sign(center(human[mask]))
    h = center(human[mask], snap=False)
    variation = w @ (h**2).mean(axis=1)
    if np.any(variation <= 0):
        raise ValueError("NSE requires nonzero human variation in every resample.")
    for label, text in CLASSES.items():
        keys = dict(**base, model="Human survey", condition="observed", wave="all")
        add(direction, keys, f"share_{text}_pct", w @ (100 * (hs == label).mean(axis=1)))

    for model, conditions in simulated.items():
        agreement, nse, mae = {}, {}, {}
        common = dict(construct=construct, group=group, n=n, model=model)
        for cond, raw in conditions.items():
            z = raw[mask]
            zs = np.sign(center(z))
            ys = hs[:, None, :]
            hit = ys == zs
            keys = dict(**base, model=model, condition=cond)
            agreement[cond] = (w @ hit.mean(axis=1)) * 100
            for year, values in by_wave(agreement[cond]):
                add(direction, dict(**keys, wave=year), "agreement_pct", values)
            pooled = dict(**keys, wave="all")
            events = {
                "opposite_pct": (zs * ys == -1),
                "zero_when_human_nonzero_pct": (zs == 0) & (ys != 0),
                **{f"share_{text}_pct": zs == label for label, text in CLASSES.items()},
            }
            for name, event in events.items():
                add(direction, pooled, name, (100 * w) @ event.mean(axis=(1, 2)))

            error = center(z, snap=False) - h[:, None, :]
            nse[cond] = 1 - (w @ (error**2).mean(axis=(1, 2))) / variation
            mae[cond] = w @ np.abs(error).mean(axis=(1, 2))
            ckeys = dict(**common, condition=cond)
            add(continuous, ckeys, "nse", nse[cond])
            add(continuous, ckeys, "mae", mae[cond])
            annual = w @ np.abs(error).mean(axis=1)
            for j, year in enumerate(YEARS):
                add(continuous, ckeys, f"mae_{year}", annual[:, j])

        for year, values in by_wave(agreement["history"] - agreement["current"]):
            keys = dict(**base, model=model, condition="history_minus_current", wave=year)
            add(direction, keys, "agreement_gain_pp", values)
        ckeys = dict(**common, condition="history_minus_current")
        add(continuous, ckeys, "nse_gain", nse["history"] - nse["current"])
        add(continuous, ckeys, "mae_difference", mae["history"] - mae["current"])


def calculate(panel):
    validate(panel)
    strata, sex = panel["strata"], panel["sex"]
    masks = {
        "Overall": np.ones(len(sex), dtype=bool),
        "Male": sex == "Male",
        "Female": sex == "Female",
    }
    w = {group: weights(strata[mask]) for group, mask in masks.items()}
    streams = np.random.SeedSequence(SEED).spawn(2)
    female = weights(strata[masks["Female"]], streams[0])
    male = weights(strata[masks["Male"]], streams[1])

    def contrast(a):
        return (female @ a[masks["Female"]]) - (male @ a[masks["Male"]])

    tables = {key: [] for key in OUTPUTS}
    for construct, items in ITEMS.items():
        human, simulated = scores(panel, items)
        for group, mask in masks.items():
            group_tables(tables, construct, group, mask, w[group], human, simulated)
        sex_contrasts(tables, construct, human, simulated, contrast)
        for model, conditions in simulated.items():
            for cond, raw in conditions.items():
                overall_tables(tables, construct, model, cond, w["Overall"], human, raw)
    return tables


def save(tables, destination):
    destination.mkdir(parents=True, exist_ok=False)
    for key, filename in OUTPUTS.items():
        rows = tables[key]
        with (destination / filename).open("w", newline="", encoding="utf-8") as target:
            writer = csv.DictWriter(target, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"{filename} ({len(rows)} rows)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true", help="Use only synthetic data.")
    mode.add_argument("--input", type=Path, help="Path to a local NumPy .npz panel.")
    parser.add_argument("--out", type=Path, required=True, help="New output directory.")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Select a new output directory to preserve existing files.")
    if args.demo:
        print("Synthetic demonstration only. These estimates have no empirical meaning.")
        panel = synthetic_panel()
    else:
        with np.load(args.input, allow_pickle=False) as source:
            panel = dict(source)
    save(calculate(panel), args.out)


if __name__ == "__main__":
    main()
