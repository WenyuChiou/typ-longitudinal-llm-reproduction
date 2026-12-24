"""Render Figure S1 from the aggregate files."""

import csv
import json
import sys
from pathlib import Path

code = Path(__file__).resolve().parent
z = code / "figures"
z.mkdir(exist_ok=True)
import numpy as np, matplotlib as mpl

mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap, LogNorm

mpl.rcParams.update(
    {
        "font.family": "Arial",
        "font.size": 13,
        "axes.edgecolor": "#6D757D",
        "axes.linewidth": 0.8,
        "text.color": "#20272C",
        "xtick.color": "#20272C",
        "ytick.color": "#20272C",
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
        "savefig.facecolor": "white",
        "svg.hashsalt": "sq1current20261213",
    }
)
mpl.rcParams["axes.unicode_minus"] = False



years = ["2005","2007","2009"]
short = ["Human survey", "Qwen 3.8", "Ministral 3"]
primary = "white"
def page(W, H, top=0):
    fig = plt.figure(figsize=(W / 72, H / 72))

    def panel(x, y, l, h):
        return fig.add_axes([x / W, 1 - (y + h - top) / H, l / W, h / H])

    def txt(x, y, label, fs=13, ha="left", b=False, **kw):
        return fig.text(
            x / W,
            1 - (y - top) / H,
            label,
            ha=ha,
            va="center",
            weight="bold" if b else "normal",
            fontsize=fs,
            **kw,
        )

    def band(x, y, l, st):
        fig.add_artist(
            Rectangle(
                (x / W, 1 - (y + 23 - top) / H),
                l / W,
                23 / H,
                fc=primary,
                lw=0,
                transform=fig.transFigure,
            )
        )
        txt(x + l / 2, y + 11.5, st, 14, "center", True)

    return fig, panel, txt, band


def save(fig, name):
    for ext in ["pdf", "svg", "png"]:
        fig.savefig(z / (name + "." + ext), facecolor="white", dpi=600)
    plt.close(fig)


def figureS1():
    W, H = 564, 503
    fig, axat, txt, band = page(W, H)
    data = json.loads((code / "data" / "binned.json").read_text())
    edges = np.array(data["edges"])
    counts = {k: np.asarray(m) for k, m in data["hists"].items()}
    norm = LogNorm(1, max(v.max() for v in counts.values()))
    cmap = LinearSegmentedColormap.from_list(
        "density", ["#C0D7E1", "#86ADBF", "#5686A0", "#285B78", "#103750"]
    )
    span = (-2.61, 1.67)
    vert = (-1.56, 1.67)
    width = 151
    ht = width * (vert[1] - vert[0]) / (span[1] - span[0])
    for i, model in enumerate(("Qwen", "Ministral")):
        baseline = [17, 218][i]
        txt(307, baseline, "(" + ["a", "b"][i] + ") " + short[i + 1], 17.2, "center", b=True)
        for j, year in enumerate(years):
            x = 62 + 169.5 * j
            band(x, baseline + 21, width, str(year))
            a = axat(x, baseline + 51, width, ht)
            mat = counts[model + " " + str(year)]
            assert mat.sum() == 1253 * 3 and np.min(mat) >= 0
            r, c = np.nonzero(mat)
            assert (
                edges[r.min()] >= span[0]
                and edges[r.max() + 1] <= span[1]
                and edges[c.min()] >= vert[0]
                and edges[c.max() + 1] <= vert[1]
            )
            a.pcolormesh(
                edges,
                edges,
                np.ma.masked_equal(mat.T, 0),
                cmap=cmap,
                norm=norm,
                shading="flat",
                edgecolors="none",
                antialiased=False,
                zorder=1,
                rasterized=True,
            )
            a.axvline(0, zorder=0, color="#94A4AB", lw=0.75)
            a.axhline(0, zorder=0, color="#94A4AB", lw=0.75)
            a.plot(vert, vert, color="#AC3E25", lw=1.35, ls=(0, (3, 2.7)), zorder=3)
            a.set_xlim(*span)
            a.set_ylim(*vert)
            a.set_aspect("equal", adjustable="box")
            a.set_xticks([-2, -1, 0, 1], labels=["−2", "−1", "0", "1"])
            a.set_yticks([-1, 0, 1], labels=["−1", "0", "1"])
            a.tick_params(axis="x", labelbottom=i == 1, labelsize=13, length=3, pad=4)
            a.tick_params(axis="y", labelleft=j == 0, labelsize=13, length=3, pad=4)
            a.spines[["right", "top"]].set_visible(False)
    txt(15, 222, "Deviation from personal mean (LLM)", 14.5, "center", rotation=90)
    txt(307, 427, "Deviation from personal mean (Human survey)", 14.5, "center")
    txt(85.3, 464, "Pairs per cell", 13.2, b=True)
    a = axat(190.3, 458, 160, 11)
    cb = fig.colorbar(mpl.cm.ScalarMappable(norm=norm, cmap=cmap), cax=a, orientation="horizontal")
    tk = [1, 10, 100, int(norm.vmax)]
    cb.set_ticks(tk, labels=[str(i) for i in tk])
    cb.ax.minorticks_off()
    cb.ax.tick_params(length=3, labelsize=12, pad=3)
    cb.outline.set_visible(False)
    fig.add_artist(
        Line2D(
            [395.3 / W, 423.3 / W],
            [1 - 464 / H] * 2,
            transform=fig.transFigure,
            color="#AC3E25",
            lw=1.6,
            ls=(0, (3, 2.7)),
        )
    )
    txt(431.3, 464, "Equal deviations", 13.2)
    save(fig, "Figure_S1")



figureS1()
