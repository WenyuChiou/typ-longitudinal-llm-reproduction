"""Reproduce electronic Tables S11b, S12a, and S13. No individual records are written."""

import argparse
import csv
from pathlib import Path

import numpy as np

import reproduce as core


def measure_row(human, simulated):
    """Compute paired metrics over people and waves in the supplied array."""
    error = simulated - human
    scale = np.sum(human**2)
    return dict(
        n_participants=human.shape[0],
        pairs=human.size,
        mae=float(np.abs(error).mean()),
        agreement_pct=float(np.mean(np.sign(simulated) == np.sign(human)) * 100),
        nse=(1 - float(np.sum(error**2) / scale)) if scale else None,
    )


def tables_by_run(panel):
    core.validate(panel)
    if np.any(np.isfinite(panel["human"]).all(axis=1).sum(axis=-1) < 13):
        raise ValueError("The study requires at least 13 common items per person.")
    history, above, groups = [], [], []
    for measure, items in core.ITEMS.items():
        observed, models = core.scores(panel, items)
        h = core.center(observed)
        for llm in core.MODELS:
            keys = dict(measure=measure, model=llm)
            current = core.center(models[llm]["current"])
            extended = core.center(models[llm]["history"])
            for j, year in enumerate(core.YEARS):
                for r in range(3):
                    vals = measure_row(h[:, j], extended[:, r, j])
                    history.append(
                        dict(
                            **keys,
                            condition="History",
                            run=r + 1,
                            year=year,
                            n_participants=vals["n_participants"],
                            mae=vals["mae"],
                            agreement_pct=vals["agreement_pct"],
                        )
                    )
            for r in range(3):
                x, y = h > 0, current[:, r, :] > 0
                nx, ny, both = int(x.sum()), int(y.sum()), int((x & y).sum())
                above.append(
                    dict(
                        **keys,
                        condition="Current",
                        run=r + 1,
                        pairs=h.size,
                        human_above=nx,
                        llm_above=ny,
                        both_above=both,
                        human_only=nx - both,
                        llm_only=ny - both,
                        both_as_pct_of_human_above=100 * both / nx if nx else None,
                    )
                )
            for cond, s in [("Current", current), ("History", extended)]:
                for group in ("Female", "Male"):
                    mask = panel["sex"] == group
                    for j, year in enumerate((*core.YEARS, "all")):
                        for r in range(3):
                            target, predicted = h[mask], s[mask, r, :]
                            if year != "all":
                                target, predicted = target[:, j], predicted[:, j]
                            vals = measure_row(target, predicted)
                            # The study defines NSE only over the full three waves.
                            if year != "all":
                                vals["nse"] = None
                            groups.append(
                                dict(
                                    **keys,
                                    condition=cond,
                                    group=group,
                                    year=year,
                                    run=r + 1,
                                    **vals,
                                )
                            )
    return {
        "Table_S11b_History_by_wave_and_run.csv": history,
        "Table_S12a_Above_by_run.csv": above,
        "Table_S13_Within_groups_by_run.csv": groups,
    }


def write_tables(panel, out):
    tables = tables_by_run(panel)
    out.mkdir(exist_ok=False, parents=True)
    for filename, rows in tables.items():
        with (out / filename).open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(filename, len(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--input", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.demo:
        print("Synthetic example only. Do not interpret as empirical results.")
        panel = core.synthetic_panel()
    else:
        with np.load(args.input, allow_pickle=False) as data:
            panel = dict(data)
    write_tables(panel, args.out)
