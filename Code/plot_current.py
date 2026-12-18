"""Render manuscript Figure 3 and supplementary Figure S1 from the aggregate files."""

import csv
import json
import sys
from pathlib import Path

code = Path(__file__).resolve().parent
t = code.parent / "Tables"
if len(sys.argv) != 2:
    raise SystemExit("Usage: python plot_current.py NEW_OUTPUT_DIRECTORY")
z = Path(sys.argv[1])
z.mkdir(parents=True, exist_ok=False)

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


def readrows(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


ranges = readrows(code / "SQ1_Ranges.csv")
ranges = {(r["measure"], r["source"], r["wave"]): r for r in ranges}
V = json.loads((code / "current_violins.json").read_text())
grid = np.array(V["grid"])
lookup = {(r["measure"], r["source"], r["year"]): r for r in V["records"]}
groups = V["groups"]
years = V["years"]
short = ["Human survey", "Qwen 3.8", "Gemma 4"]
styles = [("#525C64", "#C9CFD5", "D"), ("#18699F", "#B8DCED", "o"), ("#B74431", "#F0C2B6", "s")]
primary = "#F2F5F7"
line = "#DCE2E6"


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


def ticks(a, nums, labels=None):
    a.set_yticks([])
    a.set_xticks(nums, labels or [str(i).replace("-", "−") for i in nums])
    a.tick_params(axis="x", pad=4, length=3, labelsize=12.4)
    a.spines[["left", "top", "right"]].set_visible(False)
    a.set_axisbelow(True)


def plotCI(a, pos, lo, hi, idx, y, ms):
    assert a.get_xlim()[0] <= lo <= pos + 1e-10 and pos - 1e-10 <= hi <= a.get_xlim()[1]
    col, fill, mk = styles[idx]
    a.plot([lo, hi], [y, y], c=col, lw=1.3, zorder=5)
    if hi - lo > 1e-11:
        a.plot([lo, hi], [y, y], marker="|", ls="none", ms=ms + 1.7, color=col, mew=1, zorder=5)
    a.plot(pos, y, marker=mk, ms=ms, ls="none", mew=0.55, color=col, zorder=6)


def save(fig, name):
    for ext in ["pdf", "svg", "png"]:
        fig.savefig(z / (name + "." + ext), facecolor="white", dpi=600)
    plt.close(fig)


def figure3():
    W, H = 564, 654
    fig, axat, txt, band = page(W, H, top=30)
    handles = [
        Line2D([], [], ls="none", marker=mk, ms=7.7, label=("Human Survey" if nm == "Human survey" else nm), color=c)
        for nm, (c, f, mk) in zip(short, styles)
    ]
    fig.legend(
        handles=handles,
        loc="center",
        bbox_to_anchor=(0.5, 14 / H),
        ncol=3,
        frameon=False,
        handlelength=1,
        handletextpad=0.3,
        columnspacing=1.7,
        fontsize=14.1,
    )
    txt(5, 46, "(A)  Deviations from personal means under Current", 17.4, b=True)
    left = 156
    gap = 16
    dx = 122
    y = 96
    dy = 50
    span = 2.82
    uses = 0
    for j, yr in enumerate(years):
        x = left + j * (dx + gap)
        band(x, 66, dx, str(yr))
        a = axat(x, y, dx, dy * 5)
        a.set_ylim(5 * dy, 0)
        a.set_xlim(-span, span)
        ticks(a, [-2, -1, 0, 1, 2])
        a.axhspan(0, dy, color=primary, lw=0, zorder=-4)
        a.axvline(0, ls=(0, (3, 3)), color="#7A858E", lw=0.9, zorder=-1)
        for b in [-2, 2]:
            a.axvline(b, lw=0.5, color="#E2E7EB", zorder=-2)
        for g, group in enumerate(groups):
            if j == 0:
                txt(left - 11, y + dy * (g + 0.5), group, 13.7, "right", g == 0)
            if g:
                a.axhline(g * dy, color=line, lw=0.65, zorder=-1)
            for m, nm in enumerate(short):
                r = lookup[group, V["labels"][m], yr]
                checks = ranges[group, nm, str(yr)]
                lo, hi = float(checks["minimum"]), float(checks["maximum"])
                assert -span < lo <= hi < span
                c, fill, mk = styles[m]
                sy = dy * (g + 0.5) + (m - 1) * dy * 0.295
                if r["curve"] is not None:
                    curve = np.array(r["curve"])
                    nz = np.flatnonzero(curve > 0)
                    assert lo - 1e-9 <= grid[nz[0]] <= grid[nz[-1]] <= hi + 1e-9
                    xx = np.r_[lo, grid[nz[0] : nz[-1] + 1], hi]
                    dd = np.r_[0, curve[nz[0] : nz[-1] + 1], 0] * dy * 0.123
                    a.plot([lo, hi], [sy, sy], lw=0.58, color=c, zorder=1)
                    a.fill_between(
                        xx, sy - dd, sy + dd, facecolor=fill, edgecolor=c, lw=0.66, zorder=2
                    )
                else:
                    assert lo == hi
                plotCI(a, r["estimate"], r["ci_low"], r["ci_high"], m, sy, 3.45)
                uses += 1
    assert uses == 45
    txt(355, 384, "Deviation from personal mean", 14.5, "center")
    txt(5, 416, "(B)  Agreement with the human survey across all three waves", 17.4, b=True)
    ag = readrows(t / "Table_S4_Current_Agreement.csv")
    ma = readrows(t / "Table_S6_Continuous_Estimates.csv")
    for k, (label, x) in enumerate(
        [("Mean absolute error", left), ("Category agreement (%)", 367)]
    ):
        width = 187
        band(x, 437, width, label)
        a = axat(x, 466, width, 136)
        a.set_ylim(4.5, -0.5)
        if k:
            a.set_xlim(0, 63)
            ticks(a, [0, 20, 40, 60])
        else:
            a.set_xlim(0, 0.51)
            ticks(a, [0, 0.1, 0.2, 0.3, 0.4, 0.5], ["0", "0.1", "0.2", "0.3", "0.4", "0.5"])
        a.grid(axis="x", color="#DFE5E9", lw=0.55)
        a.axhspan(-0.5, 0.5, color=primary, lw=0, zorder=-4)
        for j, group in enumerate(groups):
            if not k:
                txt(left - 11, 466 + 136 / 5 * (j + 0.5), group, 13.7, "right", not j)
            if j:
                a.axhline(j - 0.5, color=line, lw=0.65, zorder=-1)
            for m, model in enumerate(["Qwen", "Gemma"], 1):
                hit = [
                    r
                    for r in (ag if k else ma)
                    if r["construct"] == group
                    and r["model"] == model
                    and r["condition"].lower() == "current"
                    and (
                        r["wave"] == "all"
                        if k
                        else (r["metric"] == "mae" and r["group"] == "Overall")
                    )
                ]
                assert len(hit) == 1
                v, lo, hi = [
                    float(hit[0][l])
                    for l in ("agreement_pct" if k else "estimate", "ci_low", "ci_high")
                ]
                sy = j + (-0.2 if m == 1 else 0.2)
                a.barh(sy, v, color=styles[m][1], height=0.28, zorder=2)
                plotCI(a, v, lo, hi, m, sy, 4.6)
    txt(249.5, 639, "← Smaller error", 13.5, "center")
    txt(460.5, 639, "More matches →", 13.5, "center")
    save(fig, "Figure_3")


def figureS1():
    W, H = 564, 503
    fig, axat, txt, band = page(W, H)
    data = json.loads((code / "binned.json").read_text())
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
    for i, model in enumerate(("Qwen", "Gemma")):
        baseline = [17, 218][i]
        txt(62, baseline, "(" + ["A", "B"][i] + ")  " + short[i + 1], 17.2, b=True)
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
    txt(60.5, 464, "Pairs per cell", 13.2, b=True)
    a = axat(165.5, 458, 160, 11)
    cb = fig.colorbar(mpl.cm.ScalarMappable(norm=norm, cmap=cmap), cax=a, orientation="horizontal")
    tk = [1, 10, 100, int(norm.vmax)]
    cb.set_ticks(tk, labels=[str(i) for i in tk])
    cb.ax.minorticks_off()
    cb.ax.tick_params(length=3, labelsize=12, pad=3)
    cb.outline.set_visible(False)
    fig.add_artist(
        Line2D(
            [370.5 / W, 398.5 / W],
            [1 - 464 / H] * 2,
            transform=fig.transFigure,
            color="#AC3E25",
            lw=1.6,
            ls=(0, (3, 2.7)),
        )
    )
    txt(406.5, 464, "Equal deviations", 13.2)
    save(fig, "Figure_S1")


figure3()
figureS1()
