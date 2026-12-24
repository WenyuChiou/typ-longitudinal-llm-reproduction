"""Drawing routines for the main and supplementary figures, in printer points."""

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
import csv

mpl.rcParams.update(
    {
        "font.family": "Arial",
        "font.size": 13,
        "axes.unicode_minus": False,
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
        "text.color": "#192B34",
        "axes.labelcolor": "#192B34",
        "axes.edgecolor": "#93A5AE",
        "xtick.color": "#192B34",
        "ytick.color": "#192B34",
        "savefig.facecolor": "white",
    }
)
YEARS = ["2005", "2007", "2009"]
MEASURES = [
    "16-item index",
    "Somatization",
    "Sleep difficulties",
    "Depressive symptoms",
    "Hostility",
]
MODELS = ["Qwen", "Ministral"]
FULL = ["Qwen 3.8", "Ministral 3"]
COLORS = ["#195F88", "#A54529", "#30383C"]
MARKS = ["o", "s", "D"]
LEFTS = [147, 257, 367]
WIDTH = 94


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def ci(row):
    return tuple(float(row[key]) for key in ("estimate", "ci_low", "ci_high"))


def legend(fig, y):
    keys = [
        Line2D([], [], color=COLORS[i], marker=MARKS[i], ls="none", ms=7.5, label=FULL[i])
        for i in range(2)
    ]
    fig.legend(
        handles=keys,
        loc="center",
        bbox_to_anchor=(303.3 / 468, 1 - y / (fig.get_figheight() * 72)),
        ncol=2,
        frameon=False,
        fontsize=14,
        handlelength=0.9,
        handletextpad=0.45,
        columnspacing=2.1,
        borderpad=0,
    )


def title_strip(fig, put, x, y, width, label):
    h = fig.get_figheight() * 72
    fig.add_artist(
        Rectangle(
            (x / 468, 1 - (y + 22) / h),
            width / 468,
            22 / h,
            transform=fig.transFigure,
            facecolor="white",
            lw=0,
        )
    )
    put(x + width / 2, y + 11, label, 14, ha="center", weight="bold")


def points(ax, lim, ticks, labels, digits=1, zero=False, emphasize=True):
    ax.set_xlim(lim)
    ax.set_ylim(4.5, -0.5)
    ax.set_xticks(ticks, [format(x, f".{digits}f").replace("-", "−") if x else "0" for x in ticks])
    ax.set_yticks(range(5), labels if labels else [""] * 5)
    ax.tick_params(axis="x", length=3, pad=4, labelsize=13)
    ax.tick_params(axis="y", length=0, pad=8, labelsize=13)
    ax.spines[["top", "left", "right"]].set_visible(False)
    if labels and emphasize:
        ax.get_yticklabels()[0].set_weight("bold")
    if emphasize:
        ax.axhspan(-0.5, 0.5, fc="white", lw=0, zorder=-3)
    for k in range(1, 5):
        ax.axhline(k - 0.5, color="#DFE6E9", lw=0.65, zorder=-2)
    if zero:
        ax.axvline(0, color="#6A7D87", lw=1, ls=(0, (3, 2.5)), zorder=0)
    else:
        ax.grid(axis="x", color="#DDE5E8", lw=0.6, zorder=-1)
    return ax


def dot(ax, triple, y, index, hollow=False, size=6.1):
    value, lo, hi = triple
    assert ax.get_xlim()[0] <= lo <= value <= hi <= ax.get_xlim()[1], triple
    color = COLORS[index]
    ax.plot([lo, hi], [y, y], color=color, lw=1.5, zorder=2)
    ax.plot(
        [lo, hi],
        [y, y],
        color=color,
        marker="|",
        ms=max(size * 0.98, 6.3),
        mew=1.0,
        ls="none",
        zorder=2,
    )
    ax.plot(
        value,
        y,
        marker=MARKS[index],
        mfc="white" if hollow else color,
        mec=color,
        ms=size,
        mew=1.05,
        zorder=3,
    )


def write(fig, root, name):
    for ext in ["pdf", "png", "svg"]:
        fig.savefig(root / f"Figure_{name}.{ext}", dpi=600, facecolor="white")
    plt.close(fig)


def canvas(width, height):
    fig = plt.figure(figsize=(width / 72, height / 72))

    def axes(x, y, dx, dy):
        return fig.add_axes([x / width, 1 - (y + dy) / height, dx / width, dy / height])

    def put(x, y, txt, size=14, ha="left", va="center", **kwargs):
        return fig.text(x / width, 1 - y / height, txt, fontsize=size, ha=ha, va=va, **kwargs)

    return fig, axes, put


def tag(put, y, letter, title):
    put(304, y, "(" + letter.lower() + ") " + title, 16.5, ha="center", weight="bold")
from pathlib import Path
tables = Path(__file__).resolve().parent / "data"
out = tables.parent / "figures"
out.mkdir(exist_ok=True)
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
                dot(ax, value, k + (-0.19 if i == 0 else 0.19), i, hollow=c == "history", size=5.8)
t(304, 492, "LLM difference − human survey difference", 14, ha="center")
write(fig, out, "S3")
