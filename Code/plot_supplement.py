from pathlib import Path
import sys
from axes_style import (
    YEARS,
    MEASURES,
    MODELS,
    LEFTS,
    WIDTH,
    canvas,
    ci,
    dot,
    legend,
    points,
    table,
    tag,
    title_strip,
    write,
)

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=False)
tables = Path(__file__).resolve().parents[1] / "Tables"
years, groups = YEARS, MEASURES
vals = {
    (r["construct"], r["model"], r["wave"]): tuple(
        float(r[k]) for k in ("agreement_pct", "ci_low", "ci_high")
    )
    for r in table(tables / "Table_S4_Current_Agreement.csv")
}
mae = {
    (r["construct"], r["model"], r["metric"]): ci(r)
    for r in table(tables / "Table_S6_Continuous_Estimates.csv")
    if r["group"] == "Overall" and r["condition"] == "current"
}
lookup = {
    (r["scale"], r["source"], r["condition"], r["metric"], r["construct"], r["wave"]): ci(r)
    for r in table(tables / "Table_S7_Sex_Contrasts.csv")
}
fig, axat, t = canvas(468, 530)
legend(fig, 516)
for panel, (letter, title) in enumerate(
    [("A", "Category agreement (%)"), ("B", "Mean absolute error (score units)")]
):
    yy = panel * 249 - 32
    tag(t, 48 + yy, letter, title)
    for j, year in enumerate(years):
        title_strip(fig, t, LEFTS[j], 68 + yy, WIDTH, year)
        ax = axat(LEFTS[j], 96 + yy, WIDTH, 159)
        points(
            ax,
            (-5, 65) if panel == 0 else (0.053, 0.547),
            [0, 30, 60] if panel == 0 else [0.1, 0.3, 0.5],
            groups if j == 0 else None,
            digits=panel,
        )
        for k, g in enumerate(groups):
            for i, m in enumerate(MODELS):
                value = vals[g, m, year] if panel == 0 else mae[g, m, "mae_" + year]
                dot(ax, value, k + (-0.18 if i == 0 else 0.18), i, size=4.35)
write(fig, out, "S2")

# Positive or negative errors are relative to the signed human survey difference.
fig, axes, t = canvas(468, 540)
legend(fig, 526)
for p, c in enumerate(["current", "history"]):
    y = p * 239 - 32
    tag(t, 48 + y, "AB"[p], c.capitalize())
    for j, yr in enumerate(YEARS):
        title_strip(fig, t, LEFTS[j], 68 + y, WIDTH, yr)
        ax = points(
            axes(LEFTS[j], 96 + y, WIDTH, 149),
            (-0.135, 0.135),
            [-0.1, 0, 0.1],
            MEASURES if not j else None,
            zero=True,
        )
        for k, measure in enumerate(MEASURES):
            for i, m in enumerate(MODELS):
                value = lookup["centered", m, c, "model_minus_human_contrast", measure, yr]
                dot(ax, value, k + (-0.19 if i == 0 else 0.19), i, hollow=c == "current", size=5.8)
t(234, 492, "LLM difference − human survey difference", 14, ha="center")
write(fig, out, "S3")
