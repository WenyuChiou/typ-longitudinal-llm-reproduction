"""Recalculate statistical tables and plot inputs from aligned local ratings."""

import json

import numpy as np

import bin_deviations
import export_by_wave
import paper_tables
import reproduce as core
import run_details
import sq3_details
import summarize_violins as violins
import within_person_sd


def save_json(path, data):
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, allow_nan=False)


def ranges(measure, source, wave, values):
    x = values.ravel()
    low, high = x < -1 - 1e-12, x > 1 + 1e-12
    minus, plus = np.abs(x + 1) <= 1e-12, np.abs(x - 1) <= 1e-12
    return dict(
        measure=measure,
        source=source,
        wave=wave,
        observations=len(x),
        minimum=x.min(),
        maximum=x.max(),
        lt_minus1=low.sum(),
        exact_minus1=minus.sum(),
        exact_plus1=plus.sum(),
        gt_plus1=high.sum(),
        abs_gt_1=(low | high).sum(),
        abs_gt_1_5=(np.abs(x) > 1.5 + 1e-12).sum(),
        abs_eq_1=(minus | plus).sum(),
        abs_ge_1=(low | minus | plus | high).sum(),
        at_zero=(x == 0).sum(),
    )


def plot_data(panel, out):
    """These are group summaries. Do not save individual profiles or scores."""
    save_json(out / "binned.json", bin_deviations.make_cells(panel))
    save_json(out / "current_violins.json", violins.build(panel))
    w = core.weights(panel["strata"])
    female = panel["sex"] == "Female"
    limits, profiles, distributions, groups, runs = [], [], [], [], []
    labels = {"Human survey": "Human survey", "Qwen": "Qwen 3.8", "Gemma": "Gemma 4"}
    for measure, items in core.ITEMS.items():
        h, sim = core.scores(panel, items)
        series = [("Human survey", "observed", h[:, None, :])]
        series += [(m, c, sim[m][c]) for m in core.MODELS for c in core.CONDITIONS]
        for model, cond, raw in series:
            dev = core.center(raw)
            if cond != "history":
                limits.append(ranges(measure, labels[model], "all", dev))
            stats = w @ dev.mean(axis=1)
            for j, year in enumerate(core.YEARS):
                x = dev[:, :, j]
                if cond != "history":
                    limits.append(ranges(measure, labels[model], year, x))
                profile = dict(
                    measure=measure,
                    model=model,
                    condition=cond.title(),
                    year=year,
                    **violins.profile(x),
                    **core.summary(stats[:, j]),
                    zero_pct=float(100 * (x == 0).mean()),
                    outside=int((np.abs(x) > 1.5 + 1e-12).sum()),
                )
                profiles.append(profile)
                distributions.append(
                    {k: v for k, v in profile.items() if k not in ("curve", "bandwidth", "outside")}
                )
        for scale in ("original", "centered"):
            for model, cond, raw in series:
                x = core.center(raw) if scale == "centered" else raw
                f, m = x[female].mean(axis=0), x[~female].mean(axis=0)
                if model == "Human survey":
                    reference = (f - m)[0]
                for j, year in enumerate(core.YEARS):
                    key = dict(
                        construct=measure, scale=scale, wave=year, source=model, condition=cond
                    )
                    groups.append(
                        dict(
                            **key,
                            female_mean=f[:, j].mean(),
                            male_mean=m[:, j].mean(),
                            female_minus_male=(f[:, j] - m[:, j]).mean(),
                        )
                    )
                    if model != "Human survey":
                        for r in range(3):
                            d = f[r, j] - m[r, j]
                            runs.append(
                                dict(
                                    **key,
                                    run=r + 1,
                                    female_mean=f[r, j],
                                    male_mean=m[r, j],
                                    female_minus_male=d,
                                    human_difference=reference[j],
                                    error=d - reference[j],
                                )
                            )
    save_json(
        out / "Violin_Profiles.json",
        dict(
            waves=core.YEARS,
            measures=list(core.ITEMS),
            profiles=profiles,
            grid=np.round(violins.GRID, 6).tolist(),
        ),
    )
    paper_tables.write(out / "SQ1_Ranges.csv", limits)
    paper_tables.write(out / "SQ2_Distributions.csv", distributions)
    paper_tables.write(out / "SQ3_Group_means.csv", groups)
    paper_tables.write(out / "SQ3_By_run.csv", runs)


def calculate(panel, output):
    """Run the same analysis for demonstration and authorized empirical data."""
    tables = output / "Tables"
    core.save(core.calculate(panel), tables)
    for filename, rows in run_details.tables_by_run(panel).items():
        paper_tables.write(tables / filename, rows)
    paper_tables.write(tables / "Table_S8a_Within_Person_SD.csv", within_person_sd.summarize(panel))
    export_by_wave.export(panel, tables, create=False)
    paper_tables.build(tables, output)
    s12 = paper_tables.read(output / "Paper" / "Table_S12.csv")
    paper_tables.write(tables / "Table_S12_Above_Personal_Mean.csv", s12)
    plot_data(panel, output / "Paper")
    sq3_details.build(panel, output / "Paper")
