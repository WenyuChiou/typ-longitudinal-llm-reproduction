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
MODELS = ["Qwen", "Gemma"]
FULL = ["Qwen 3.8", "Gemma 4"]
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
        bbox_to_anchor=(0.5, 1 - y / (fig.get_figheight() * 72)),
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
            facecolor="#F0F3F4",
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
        ax.axhspan(-0.5, 0.5, fc="#F3F6F7", lw=0, zorder=-3)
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
    put(3, y, "(" + letter + ")", 18, weight="bold")
    put(39, y, title, 16.5, weight="bold")
