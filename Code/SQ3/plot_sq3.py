"""Regenerate SQ3 figure previews from aggregate summaries only.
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
for k, expected in json.loads((DIR / "verified.json").read_text(encoding="utf8"))["data"].items():
    if hashlib.sha256((src / k).read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected aggregate file: {k}")


def read(f):
    with (src / f).open(encoding="utf-8-sig") as fil:
        return list(csv.DictReader(fil))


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
        "svg.hashsalt": "BRMSQ3",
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
        fig.savefig(dest / (name + "." + ext), dpi=450, facecolor="white")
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
        print(name, "density curves", ncurves, "marks", nmarks, "minfont", round(min(fontsizes), 2))


db = {
    (a["construct"], a["scale"], int(a["wave"]), a["source"], a["condition"]): tuple(
        float(a[k]) for k in ("estimate", "ci_low", "ci_high")
    )
    for a in read("Table_S7_Sex_Contrasts.csv")
    if a["metric"] == "female_minus_male"
}
assert len(db) == 150
years = [2005, 2007, 2009]


def fmt(t):
    return "0" if t == 0 else f"{t:.2f}".replace("-", "−")


def panel(top, tag, title, measure, scale, lim, ticks, unit):
    L, R, sep = 181, 674, 23
    dx = (R - L - 2 * sep) / 3
    dy = 28
    txt(13, top + 18, "(" + tag + ")  " + title, 17.8, bold=True)
    if tag == "A":
        legend(top + 18)
    else:
        for x, c in [(461, "Current"), (579, "History")]:
            mark(x, top + 18, 1, c == "Current", 6.1)
            mark(x + 14, top + 18, 2, c == "Current", 6.1)
            txt(x + 26, top + 18, c, 15.3)
    txt(13, top + 54.5, "Source", 15.35, bold=True)
    y0 = top + 74
    for k in (1, 3):
        box(13, y0 + k * dy - 0.36, 154, 0.77, gridcol)
    mark(17, y0 + dy * 0.5, 0)
    txt(29, y0 + dy * 0.5, "Human survey", 15.3, bold=True, col=colors[0])
    for m in [1, 2]:
        ym = y0 + 2 * m * dy
        txt(13, ym, names[m], 15.3, bold=True, col=colors[m])
        for j, c in enumerate(["Current", "History"]):
            yp = ym + (j - 0.5) * dy
            mark(95, yp, m, j == 0, 6)
            txt(106, yp, c, 15.2)
    for j, yr in enumerate(years):
        x = L + j * (dx + sep)
        stripe(x, top + 42, dx, str(yr))
        ax = plot(x, y0, dx, dy * 5, lim, dy * 5, ticks, [fmt(a) for a in ticks])
        ax.axhspan(0, dy, color=bandcol, lw=0, zorder=-4)
        for k in [1, 3]:
            ax.axhline(k * dy, color=gridcol, lw=0.78, zorder=-2)
        zline(ax)

        def get(m, cond):
            return db[measure, scale, yr, names[m], cond]

        ref = get(0, "observed")
        dot(ax, ref, 0.5 * dy, 0, 6.8)
        for m in [1, 2]:
            vals = get(m, "current"), get(m, "history")
            yy = [(2 * m + i - 0.5) * dy for i in [0, 1]]
            ax.plot([u[0] for u in vals], yy, color=colors[m], lw=1, alpha=0.65, zorder=3)
            for j, co in enumerate(["current", "history"]):
                dot(ax, vals[j], yy[j], m, 6.2, j == 0)
    txt((L + R) / 2, top + 254, unit, 15.5, "center")


def compose():
    index = "16-item index"
    new(558)
    panel(
        0,
        "A",
        "Original symptom scores",
        index,
        "original",
        (-0.028, 0.228),
        [0, 0.1, 0.2],
        "Sex difference in mean scores",
    )
    panel(
        285,
        "B",
        "Deviations from personal means",
        index,
        "centered",
        (-0.078, 0.078),
        [-0.05, 0, 0.05],
        "Sex difference in mean deviations",
    )
    save("Figure_5", 0, 30)
    if "--paper-only" in sys.argv:
        return
    for f, measures in [
        ("Somatization_and_sleep", ["Somatization", "Sleep difficulties"]),
        ("Depression_and_hostility", ["Depressive symptoms", "Hostility"]),
    ]:
        new(558)
        for offset, measure in enumerate(measures):
            panel(
                285 * offset,
                "AB"[offset],
                measure,
                measure,
                "centered",
                (-0.143, 0.143),
                [-0.1, 0, 0.1],
                "Sex difference in mean deviations",
            )
        save(f, 0, 30)


if __name__ == "__main__":
    compose()
