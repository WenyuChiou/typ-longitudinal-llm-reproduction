"""Regenerate SQ2 figure previews from aggregate summaries only.
Python 3 with numpy, matplotlib and PyMuPDF. No participant records or LLM calls.
"""

from pathlib import Path
import sys, csv, json, hashlib
import numpy as np
import matplotlib as mpl

mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
import fitz

DIR = Path(__file__).resolve().parent
src = DIR / "data"
dest = DIR / "figures"
dest.mkdir(exist_ok=False)
for k, expected in json.loads((DIR / "verified.json").read_text(encoding="utf8")).items():
    if hashlib.sha256((src / k).read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected aggregate file: {k}")


def read(f):
    with (src / f).open(encoding="utf-8-sig") as fil:
        return list(csv.DictReader(fil))


D = json.loads((src / "Violin_Profiles.json").read_text(encoding="utf8"))
years, groups, grid = D["waves"], D["measures"], np.asarray(D["grid"])
dens = {(i["measure"], i["year"], i["model"], i["condition"]): i for i in D["profiles"]}
num = {(r["measure"], r["model"], r["metric"]): r for r in read("SQ2_Estimates.csv")}
assert len(dens) == 75 and len(num) == 30
font = next(
    (
        f
        for f in ("Arial", "Liberation Sans", "DejaVu Sans")
        if any(k.name == f for k in font_manager.fontManager.ttflist)
    ),
    "DejaVu Sans",
)
ink = "#20272C"
gridcol = "#DCE2E6"
refcol = "#647482"
bandcol = "#F1F4F6"
names = ["Human survey", "Qwen", "Gemma"]
full = ["Human survey", "Qwen 3.8", "Gemma 4"]
colors = ["#525C64", "#18699F", "#B74431"]
fills = ["#C9CFD5", "#B8DCED", "#F0C2B6"]
hfills = ["#C9CFD5", "#70B5DD", "#E78D77"]
mk = ["D", "o", "s"]
mpl.rcParams.update(
    {
        "font.family": font,
        "font.size": 15,
        "axes.edgecolor": "#51595F",
        "axes.linewidth": 0.8,
        "xtick.color": ink,
        "ytick.color": ink,
        "text.color": ink,
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
        "svg.hashsalt": "BRMSQ2",
        "path.simplify": False,
    }
)
mpl.rcParams["axes.unicode_minus"] = False


def new(height):
    global W, H, fig, texts, axes, marks, curves
    W, H = 688, height
    fig = plt.figure(figsize=(W / 72, H / 72), dpi=144)
    texts = []
    axes = []
    marks = []
    curves = []


def txt(x, y, s, sz=15, ha="left", bold=False, col=ink):
    t = fig.text(
        x / W,
        1 - y / H,
        s,
        fontsize=sz,
        color=col,
        fontweight="bold" if bold else "normal",
        ha=ha,
        va="center",
        linespacing=1.04,
    )
    texts.append(t)


def box(x, y, l, h, c, edge="none", lw=0):
    fig.add_artist(
        Rectangle(
            (x / W, 1 - (y + h) / H),
            l / W,
            h / H,
            transform=fig.transFigure,
            fc=c,
            ec=edge,
            lw=lw,
            zorder=-3,
        )
    )


def stripe(x, y, l, label):
    box(x, y, l, 25, bandcol)
    txt(x + l / 2, y + 12.5, label, 14.5 if "agreement" in label else 15.35, "center", True)


def mark(x, y, i, opened=False, ms=6.4):
    fig.add_artist(
        Line2D(
            [x / W],
            [1 - y / H],
            ls="none",
            marker=mk[i],
            ms=ms,
            mec=colors[i],
            mew=1.1 if opened else 0.7,
            mfc="white" if opened else colors[i],
            transform=fig.transFigure,
        )
    )


def legend(y):
    for x, i in [(451, 1), (568, 2)]:
        mark(x, y, i)
        txt(x + 12, y, full[i], 15.5)


def plot(x, y, w, h, lim, ylim, tks, ticklabs=None):
    ax = fig.add_axes((x / W, 1 - (y + h) / H, w / W, h / H))
    axes.append(ax)
    ax.set_ylim(ylim, 0)
    ax.set_xlim(lim)
    ax.set_yticks([])
    ax.set_xticks(tks, ticklabs if ticklabs else [str(s).replace("-", "−") for s in tks])
    ax.tick_params(axis="x", length=3.5, width=0.8, pad=5, labelsize=14.7)
    ax.spines[["left", "top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    return ax


def zline(ax):
    ax.axvline(0, color=refcol, ls=(0, (3, 2.6)), lw=1, zorder=-1)


def dot(ax, triple, y, m, sz=6, opened=False):
    est, lo, hi = triple
    assert (
        ax.get_xlim()[0] <= lo + 1e-10
        and lo <= est + 1.0e-10
        and est <= hi + 1.0e-10
        and hi < ax.get_xlim()[1]
    )
    wh = None
    if hi - lo > 1e-10:
        wh = ax.plot(
            [lo, hi], [y, y], color=colors[m], marker="|", ms=sz + 1.4, mew=1.12, lw=1.32, zorder=5
        )[0]
    pt = ax.plot(
        est,
        y,
        marker=mk[m],
        ms=sz,
        ls="none",
        mfc="white" if opened else colors[m],
        mec=colors[m],
        mew=1.04 if opened else 0.65,
        zorder=6,
    )[0]
    marks.append((pt, wh, triple, y, m))


def violinaxis(x, y, w, h):
    ax = plot(x, y, w, h, (-2.82, 2.82), h, [-2, -1, 0, 1, 2])
    for xx in [-2, 2]:
        ax.axvline(xx, lw=0.52, color=gridcol, zorder=-2)
    zline(ax)
    return ax


def violin(ax, g, y, year, m, cond, amp, sz):
    key = (g, year, names[m], cond)
    curves.append(key)
    r = dens[key]
    c = colors[m]
    col = hfills[m] if cond == "History" else fills[m]
    if r["curve"] is not None:
        prof = np.asarray(r["curve"])
        ix = np.flatnonzero(prof > 0)
        lo, hi = ix[0], ix[-1]
        xv = grid[lo : hi + 1]
        width = prof[lo : hi + 1] * amp
        if np.allclose(ax.get_xlim(), [-0.80, 0.80]):
            assert g == "16-item index" and xv.min() < 0 < xv.max()
            assert grid.min() <= xv.min() and grid.max() >= xv.max()
        else:
            assert xv.min() > ax.get_xlim()[0] and xv.max() < ax.get_xlim()[1]
        ax.plot(xv[[0, -1]], [y, y], lw=0.6, color=c, zorder=1)
        ax.fill_between(xv, y - width, y + width, facecolor=col, edgecolor=c, lw=0.77, zorder=3)
    else:
        assert r["sd"] < 1e-12
    dot(ax, [r[k] for k in ("estimate", "ci_low", "ci_high")], y, m, sz, cond == "Current")


def keylabels(x, y, h):
    for k, g in enumerate(groups):
        txt(x, y + h * (k + 0.5) / 5, g, 15.2, "right", not k)


def stats(g, m, k, co):
    r = num[g, names[m], k]
    return [
        float(r[j])
        for j in (
            ["improvement", "low", "high"] if co == "gain" else [co, co + "_low", co + "_high"]
        )
    ]


def save(name, ncurves, nmarks):
    assert len(curves) == ncurves and len(marks) == nmarks
    for pt, wh, v, y, m in marks:
        np.testing.assert_allclose([pt.get_xdata()[0], pt.get_ydata()[0]], [v[0], y], atol=1e-12)
        assert pt.get_marker() == mk[m]
        if wh:
            np.testing.assert_allclose(wh.get_xdata(), v[1:], atol=1.0e-12)
        else:
            assert v[2] - v[1] < 1.0e-10
    fig.canvas.draw()
    rr = fig.canvas.get_renderer()
    alltxt = texts + [t for ax in axes for t in ax.get_xticklabels() if t.get_visible()]
    for i, tx in enumerate(alltxt):
        bb = tx.get_window_extent(rr)
        assert bb.x0 > 0 and bb.y0 > 0 and bb.x1 < fig.bbox.x1 and bb.y1 < fig.bbox.y1, (
            tx.get_text(),
            bb,
        )
        for prev in alltxt[:i]:
            assert not bb.overlaps(prev.get_window_extent(rr)), (prev.get_text(), tx.get_text())
    for ext in ["pdf", "svg", "png"]:
        fig.savefig(dest / (name + "." + ext), dpi=600, facecolor="white")
    plt.close(fig)
    with fitz.open(dest / (name + ".pdf")) as pdf:
        p = pdf[0]
        fontsizes = [
            s["size"]
            for b in p.get_text("dict")["blocks"]
            if "lines" in b
            for ln in b["lines"]
            for s in ln["spans"]
        ]
        assert min(fontsizes) > 14 and len(pdf) == 1
        assert all(w[0] >= 0 and w[1] >= 0 and w[2] < W and w[3] < H for w in p.get_text("words"))
        assert not any(
            t in p.get_text() for t in ("12B", "27B", "Direction agreement", "Wave score −")
        )
        p.get_pixmap(matrix=fitz.Matrix(2, 2)).save(dest / (name + "_preview.png"))
        print(
            name,
            "curves incl constants",
            ncurves,
            "marks",
            nmarks,
            "minfont",
            round(min(fontsizes), 2),
        )


L = 184
R = 674
wid = 226


def focused_violin(x, y, w, h):
    cut = 0.80
    ax = plot(x, y, w, h, (-cut, cut), h, [-0.5, 0, 0.5])
    for xx in [-0.5, 0.5]:
        ax.axvline(xx, lw=0.62, color=gridcol, zorder=-2)
    zline(ax)
    return ax


def source_panel():
    txt(13, 19, "(A)  Deviations on the 16-item index by year", 18, bold=True)
    txt(13, 56.5, "Source", 15.4, bold=True)
    dx = (R - L - 40) / 3
    dy = 29
    top = 78
    for j, yr in enumerate(years):
        x = L + j * (dx + 20)
        stripe(x, 44, dx, str(yr))
        ax = focused_violin(x, top, dx, dy * 5)
        ax.axhspan(0, dy, color=bandcol, lw=0, zorder=-4)
        for k in [1, 3]:
            ax.axhline(k * dy, color=gridcol, lw=0.78, zorder=-2)
        violin(ax, groups[0], 0.5 * dy, yr, 0, "Observed", 11.75, 5.15)
        for m in [1, 2]:
            for i, co in enumerate(["Current", "History"]):
                violin(ax, groups[0], (1.5 + 2 * (m - 1) + i) * dy, yr, m, co, 11.75, 4.9)
    for k in [1, 3]:
        box(13, top + k * dy - 0.36, 157, 0.75, gridcol)
    mark(17, top + dy * 0.5, 0)
    txt(29, top + dy * 0.5, "Human Survey", 15.25, bold=True, col=colors[0])
    for m in [1, 2]:
        ym = top + 2 * m * dy
        txt(13, ym, names[m], 15.5, bold=True, col=colors[m])
        for j, co in enumerate(["Current", "History"]):
            yp = ym + (j - 0.5) * dy
            mark(95, yp, m, j == 0, 6)
            txt(105, yp, co, 15.2)
    txt((L + R) / 2, 260, "Deviation from personal mean", 15.4, "center")


def direct():
    new(669)
    source_panel()
    txt(13, 294, "(B)  Agreement across all three waves", 18, bold=True)
    # Shared key for both panels. Each model has an open and a filled symbol.
    key_y = H - 19
    for x, model in [(71, 1), (365, 2)]:
        txt(x, key_y, full[model], 15.3, bold=True)
        for dx, condition in [(100, "Current"), (192, "History")]:
            mark(x + dx, key_y, model, condition == "Current", 8.2)
            txt(x + dx + 12, key_y, condition, 15.3)
    y0 = 352
    dy = 46
    ht = dy * 5
    lft = 258
    sep = 30
    dw = (R - lft - sep) / 2
    txt(13, 325.5, "Symptom measure", 15.1, bold=True)
    txt(213.5, 325.5, "Condition", 15.1, "center", True)
    for i, g in enumerate(groups):
        yy = y0 + (i + 0.5) * dy
        if i == 0:
            box(10, y0, lft - 17, dy, bandcol)
        txt(13, yy, g, 15.15, "left", i == 0)
        for j, c in enumerate(["Current", "History"]):
            txt(213.5, yy + dy * (j - 0.5) * 0.44, c, 15, "center")
        if i > 0:
            box(12, yy - dy / 2 - 0.37, lft - 22, 0.74, gridcol)
    for j, key in enumerate(["mae", "agreement_pct"]):
        x = lft + j * (dw + sep)
        stripe(x, 313, dw, ["Mean absolute error", "Category agreement (%)"][j])
        lim, ticks, labels = [
            ((0.118, 0.467), [0.15, 0.25, 0.35, 0.45], ["0.15", "0.25", "0.35", "0.45"]),
            ((5, 63), [10, 20, 30, 40, 50, 60], None),
        ][j]
        ax = plot(x, y0, dw, ht, lim, 5, ticks, labels)
        ax.axhspan(0, 1, color=bandcol, lw=0, zorder=-4)
        for xx in ticks:
            ax.axvline(xx, color="#e5eaed", lw=0.59, zorder=-2)
        for k in range(1, 5):
            ax.axhline(k, color=gridcol, lw=0.74, zorder=-1)
        for k, g in enumerate(groups):
            for m in [1, 2]:
                xx = [stats(g, m, key, co) for co in ["Current", "History"]]
                yy = [k + 0.28, k + 0.72]
                ax.plot([p[0] for p in xx], yy, lw=1.02, color=colors[m], alpha=0.75, zorder=2)
                for ci, v0 in enumerate(xx):
                    dot(ax, v0, yy[ci], m, 5.9, opened=not ci)
        txt(x + dw / 2, 620, ["← Smaller error", "More matches →"][j], 15.2, "center")
    save("Figure_4", 15, 55)


def bygroup():
    new(830)
    for cx, st, mlist in [
        (113, "Human survey", [0]),
        (307, "Current", [1, 2]),
        (475, "History", [1, 2]),
    ]:
        for mi, m in enumerate(mlist):
            mark(cx + 18 * mi, 18, m, st == "Current", 6.1)
        txt(cx + 12 + 18 * (len(mlist) - 1), 18, st, 15.5)
    L = 180
    gap = 19
    dx = (674 - L - 2 * gap) / 3
    dy = 60
    for m in [1, 2]:
        ty = 50 + 387 * (m - 1)
        txt(13, ty, ("(A)  " if m == 1 else "(B)  ") + full[m], 18, bold=True)
        top = ty + 45
        keylabels(L - 14, top, dy * 5)
        for j, yr in enumerate(years):
            x = L + j * (dx + gap)
            stripe(x, ty + 9, dx, str(yr))
            ax = violinaxis(x, top, dx, dy * 5)
            ax.axhspan(0, dy, color=bandcol, lw=0, zorder=-4)
            for k, g in enumerate(groups):
                if k:
                    ax.axhline(k * dy, color=gridcol, lw=0.78, zorder=-2)
                for i, (idx, co) in enumerate([(0, "Observed"), (m, "Current"), (m, "History")]):
                    violin(ax, g, (k + 0.5) * dy + (i - 1) * 18.45, yr, idx, co, 7.65, 4.25)
    assert len(set(curves)) == 75
    txt((L + 674) / 2, 818, "Deviation from personal mean", 15.2, "center")
    save("SQ2_Distributions", 90, 90)


def effects(x, y, ww, hh, metric, lim, tks, lab):
    ax = plot(x, y, ww, hh, lim, 5, tks, lab)
    ax.axhspan(0, 1, color=bandcol, lw=0, zorder=-4)
    for tick in tks:
        if tick != 0:
            ax.axvline(tick, color="#E6EBEF", lw=0.52, zorder=-3)
    for j in range(1, 5):
        ax.axhline(j, color=gridcol, lw=0.72, zorder=-2)
    zline(ax)
    for j, g in enumerate(groups):
        for m in [1, 2]:
            dot(ax, stats(g, m, metric, "gain"), j + (0.30 if m == 1 else 0.70), m, 6.4)


def paired():
    new(541)
    txt(12, 18, "(A)  Reduction in mean absolute error", 18, bold=True)
    legend(18)
    txt(12, 285, "(B)  Change in category agreement", 18, bold=True)
    for yr, k, lim, tk, lab, un in [
        (
            49,
            "mae",
            (-0.008, 0.026),
            [-0.005, 0, 0.005, 0.01, 0.015, 0.02, 0.025],
            ["−0.005", "0", "0.005", "0.010", "0.015", "0.020", "0.025"],
            "Score units",
        ),
        (
            316,
            "agreement_pct",
            (-6.25, 2.25),
            [-6, -5, -4, -3, -2, -1, 0, 1, 2],
            None,
            "Percentage points",
        ),
    ]:
        keylabels(L - 14, yr, 165)
        effects(L, yr, R - L, 165, k, lim, tk, lab)
        txt((L + R) / 2, yr + 204, un, 15.2, "center")
    save("Paired_differences", 0, 20)


def nse():
    new(544)
    txt(12, 19, "(A)  Nash–Sutcliffe efficiency (NSE)", 18, bold=True)
    legend(19)
    y, ht = 80, 160
    keylabels(L - 14, y, ht)
    for x, co in [(L, "Current"), (448, "History")]:
        stripe(x, 44, wid, co)
        ax = plot(x, y, wid, ht, (-0.69, 0.065), 5, [-0.6, -0.4, -0.2, 0])
        ax.axhspan(0, 1, color=bandcol, lw=0, zorder=-4)
        for xx in [-0.6, -0.4, -0.2]:
            ax.axvline(xx, color="#EDF0F2", lw=0.52, zorder=-2)
        zline(ax)
        for k in range(1, 5):
            ax.axhline(k, color=gridcol, lw=0.76, zorder=-1)
        for k, g in enumerate(groups):
            for m in [1, 2]:
                dot(
                    ax,
                    stats(g, m, "nse", co),
                    k + (0.305 if m == 1 else 0.695),
                    m,
                    opened=co == "Current",
                )
    txt(12, 300, "(B)  Change in NSE", 18, bold=True)
    y = 326
    keylabels(L - 14, y, ht)
    effects(
        L,
        y,
        R - L,
        ht,
        "nse",
        (-0.064, 0.185),
        [-0.05, 0, 0.05, 0.1, 0.15],
        ["−0.05", "0", "0.05", "0.10", "0.15"],
    )
    txt((L + R) / 2, 523, "Change in NSE", 15.1, "center")
    save("SQ2_NSE", 0, 30)


if __name__ == "__main__":
    direct()
    if "--paper-only" not in sys.argv:
        paired()
        bygroup()
        nse()
