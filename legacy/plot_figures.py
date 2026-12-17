"""Render quantitative manuscript figures from the supplementary tables.

Figure 2 additionally requires the fixed-index numeric score arrays from
an authorized local analysis. The plot input is not distributed.
"""
import argparse
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib import font_manager
from matplotlib.legend_handler import HandlerTuple
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np

GROUPS = ("16-item index", "Somatization", "Sleep difficulties", "Depressive symptoms", "Hostility")
YEARS = ("2005", "2007", "2009")
PERIODS = ("2005–2007", "2007–2009")
MODELS = ("Qwen 3.8 27B", "Gemma 4 12B")
OBS = ("Participant self-reports", *MODELS)
STYLES = (
    ("#535B63", "#CCD0D4", "D"),
    ("#1769A3", "#B9DBEC", "o"),
    ("#B64330", "#F1C4B7", "s"),
)
INK = "#22262B"
LINE = "#DCE2E6"
PRIMARY = "#F2F5F7"
GRID = np.linspace(0, 4, 241)
LEFT = 0.162
SCORE_COLUMNS = ((LEFT, 0.253), (0.438, 0.253), (0.714, 0.253))
CHANGE_COLUMNS = ((LEFT, 0.385), (0.582, 0.385))
SUPPLEMENT_MODELS = ("Qwen 3.8", "Gemma 4 12B")
SUPPLEMENT_STYLE = {
    "Human survey": ("#555D63","D"),
    "Qwen 3.8": ("#1769A3","o"),
    "Gemma 4 12B": ("#B64330","s"),
}


def table(rows, keys):
    indexed = {tuple(row[key] for key in keys): row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError(f"Duplicate estimates for {keys}")
    return indexed


def triple(row, point, low="ci_low", high="ci_high"):
    return tuple(float(row[key]) for key in (point, low, high))


def intervals(row, key):
    return triple(row, key, key + "_ci_low", key + "_ci_high")


def legends(fig, labels, styles, *, top, anchor=0.16):
    handles = [Line2D([], [], color=color, linestyle="", marker=marker, markersize=5.2,
                      markeredgewidth=1.1, label=name)
               for name, (color, _, marker) in zip(labels, styles, strict=True)]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(anchor, top), frameon=False,
               ncol=len(handles), columnspacing=1.75, handletextpad=0.42, fontsize=9.3,
               handlelength=1.0, borderaxespad=0)


def clean(ax, *, yaxis=False, xaxis=True):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines["bottom"].set_visible(xaxis)
    ax.spines["left"].set_visible(yaxis)
    ax.tick_params(axis="x", length=2.6, width=0.65, pad=3, bottom=xaxis, labelbottom=xaxis)
    ax.tick_params(axis="y", length=2.6, width=0.65, pad=3, left=yaxis, labelleft=yaxis)
    ax.set_axisbelow(True)


def horizontal(ax, value, y, style, *, size=3.3):
    point, low, high = value
    left, right = ax.get_xlim()
    # Several exact-zero effects have intervals at floating point distance from zero.
    if not left <= low <= point + 1e-13 or not point - 1e-13 <= high <= right:
        raise ValueError(f"Estimate out of range: {value} in {(left, right)}")
    color, _, marker = style
    ax.errorbar(point, y, xerr=[[max(0, point - low)], [max(0, high - point)]],
                fmt=marker, markersize=size, markeredgewidth=0.8, mfc=color, color=color,
                elinewidth=1.0, capsize=2.0, capthick=0.85, linestyle="", zorder=4)
    ax.figure.interval_count += 1


def draw_changes(rows):
    fig = plt.figure(figsize=(8.2, 6.1))
    fig.interval_count = 0
    legends(fig, ("Human baseline", *MODELS), STYLES, top=0.98)
    x_positions = (0.162, 0.357, 0.577, 0.772)
    width = 0.183
    axes_specs = (
        ("(a) Individual change MAE", "individual_change_mae", 0.525, 0.926,
         ("Model MAE", "MAE difference"), ((0, 0.82), (-0.025, 0.26)),
         ((0, 0.4, 0.8), (0, 0.10, 0.20))),
        ("(b) Direction agreement", "direction_agreement_pct", 0.065, 0.466,
         ("Agreement (%)", "Difference (pp)"), ((0, 76), (-30, 20)),
         ((0, 25, 50, 75), (-25, 0, 15))),
    )
    for title, metric, bottom, top, labels, limits, ticks in axes_specs:
        height = 0.281
        fig.text(0.162, top, title, weight="bold", size=10.8)
        for j, group in enumerate(GROUPS):
            label = group.replace("Depressive ", "Depressive\n")
            fig.text(0.149, bottom + height * (4.55 - j) / 5.1, label, ha="right", va="center", linespacing=1.42,
                     weight="bold" if j == 0 else "regular", size=9.2)
        for i, period in enumerate(PERIODS):
            left = x_positions[2 * i]
            block_width = x_positions[2 * i + 1] + width - left
            fig.add_artist(Rectangle((left, top - 0.077), block_width, 0.039,
                                     transform=fig.transFigure, facecolor=PRIMARY, edgecolor="none"))
            fig.text(left + block_width / 2, top - 0.057, period, ha="center", va="center",
                     weight="bold", size=9.4)
            for side in (0, 1):
                x = x_positions[2 * i + side]
                ax = fig.add_axes((x, bottom, width, height))
                ax.set(xlim=limits[side], xticks=ticks[side], ylim=(-0.55, 4.55), yticks=[])
                clean(ax)
                ax.set_title(labels[side], size=8.9, pad=4)
                ax.axhspan(3.50, 4.55, color=PRIMARY, zorder=0)
                for sep in (0.5, 1.5, 2.5, 3.5):
                    ax.axhline(sep, linewidth=0.46, color=LINE, zorder=1)
                if side == 1:
                    ax.axvline(0, color="#959BA2", linestyle=(0, (3, 2)), linewidth=0.8)
                for k, group in enumerate(GROUPS):
                    y = 4 - k
                    if side == 0 and metric == "direction_agreement_pct":
                        baseline = intervals(rows[group, period, MODELS[0], metric], "no_change")
                        other = intervals(rows[group, period, MODELS[1], metric], "no_change")
                        np.testing.assert_allclose(baseline, other, rtol=0, atol=1e-12)
                        horizontal(ax, baseline, y + 0.26, STYLES[0], size=3.8)
                        offsets = (0, -0.26)
                    else:
                        offsets = (0.15, -0.15)
                    key = "estimate" if side == 0 else "model_minus_no_change"
                    for model, style, delta in zip(MODELS, STYLES[1:], offsets, strict=True):
                        horizontal(ax, intervals(rows[group, period, model, metric], key), y + delta, style, size=3.8)
    return fig


def draw_group_scores(base, rows, densities, grid):
    plt = base["plt"]
    styles = base["STYLES"]
    fig = plt.figure(figsize=(8.2, 7.2))
    fig.interval_count = 0
    base["legends"](fig, ("Human survey", *base["MODELS"]), styles, top=0.979, anchor=LEFT)
    panels = (
        (
            "(a) Score distributions and mean values", 0.930, 0.880, 0.787, 0.075,
            0.065, SCORE_COLUMNS, base["YEARS"], "level", "Score (0–3 shown)", 0.435,
        ),
        (
            "(b) Change in mean values", 0.412, 0.367, 0.285, 0.054,
            0.053, CHANGE_COLUMNS, base["PERIODS"], "change", "Later wave minus earlier wave", 0.021,
        ),
    )
    for title, title_y, header_y, first_y, stride, height, columns, labels, endpoint, xlabel, xlabel_y in panels:
        change_panel = endpoint == "change"
        panel_height = height - 0.010 if change_panel else height
        fig.text(LEFT, title_y, title, size=10.8, weight="bold")
        for (x, width), label in zip(columns, labels, strict=True):
            fig.add_artist(base["Rectangle"]((x, header_y - 0.0165), width, 0.033,
                                             transform=fig.transFigure, facecolor=base["PRIMARY"],
                                             edgecolor="none"))
            fig.text(x + width / 2, header_y, label, va="center", ha="center", size=9.5, weight="bold")
        for j, group in enumerate(base["GROUPS"]):
            bottom = first_y - j * stride
            if change_panel:
                bottom += 0.005
                if j < len(base["GROUPS"]) - 1:
                    separator_y = bottom - 0.0055
                    fig.add_artist(base["Line2D"]((0.034, 0.967), (separator_y, separator_y),
                                                  transform=fig.transFigure, color="#D1D7DB",
                                                  linewidth=0.44, zorder=-1))
            group_label = group.replace("Depressive ", "Depressive\n")
            fig.text(0.149, bottom + panel_height / 2, group_label, ha="right", va="center", size=9.15,
                     linespacing=1.42, weight="bold" if j == 0 else "regular")
            for (x, width), label in zip(columns, labels, strict=True):
                ax = fig.add_axes((x, bottom, width, panel_height))
                ax.set(ylim=(-0.45, 2.45), yticks=[])
                base["clean"](ax, xaxis=j == len(base["GROUPS"]) - 1)
                if change_panel:
                    ax.set_facecolor("none")
                elif j == 0:
                    ax.set_facecolor(base["PRIMARY"])
                if endpoint == "level":
                    ax.set(xlim=(-0.065, 3.0), xticks=(0, 1, 2, 3))
                    ax.grid(axis="x", color=base["LINE"], linewidth=0.52)
                else:
                    ax.set(xlim=(-0.27, 0.27), xticks=(-0.2, -0.1, 0, 0.1, 0.2))
                    ax.axvline(0, color="#838D96", linewidth=0.72, linestyle=(0, (3, 2)), zorder=2)
                for k, (source, style) in enumerate(zip(base["OBS"], styles, strict=True)):
                    y = 2 - k
                    estimate = base["triple"](rows[group, source, endpoint, label], "mean")
                    if endpoint == "level":
                        shown = grid <= 3
                        density = base["np"].asarray(densities[group, source, label]["density"])
                        band = 0.40 * density[shown]
                        ax.fill_between(grid[shown], y - band, y + band, where=(band > 0),
                                        interpolate=True, facecolor=style[1],
                                        edgecolor=style[0], linewidth=0.63)
                    else:
                        ax.barh(y, estimate[0], height=0.55, color=style[1], zorder=1)
                    base["horizontal"](ax, estimate, y, style)
        fig.text((LEFT + 0.967) / 2, xlabel_y, xlabel, ha="center", size=9.0)
    return fig


def draw_individual_scores(rows):
    groups = ("16-item index", "Somatization", "Sleep difficulties", "Depressive symptoms", "Hostility")
    years = ("2005", "2007", "2009")
    model_styles = (("Qwen 3.8 27B", "#1769A3", "o", -0.17),
                    ("Gemma 4 12B", "#B64330", "s", 0.17))
    models = [row[0] for row in model_styles]
    ink, axis_color, line, primary = "#22262B", "#444A50", "#DEE4E8", "#F0F4F6"
    end = 0.70

    indexed = {(row["year"],row["group"],row["model"]):row for row in rows}
    assert len(rows) == len(indexed) == 3*5*2
    assert set(indexed) == {(y,g,m) for y in years for g in groups for m in models}
    assert all(r["condition"]=="History" and r["people"]=="1253" and r["repetitions"]=="3"
               and r["bootstrap_draws"]=="2000" for r in rows)

    plt.rcParams.update({"font.size":10.6,"pdf.fonttype":42,"text.color":ink,
                         "axes.labelcolor":ink,"xtick.color":ink,"ytick.color":ink,
                         "figure.facecolor":"white","savefig.facecolor":"white"})
    fig = plt.figure(figsize=(8.2,3.48))
    left, width, gap = 0.226, 0.235, 0.025
    plot_right = left+width*3+gap*2
    plot_center = (left+plot_right)/2

    legend_items = [Line2D([], [], marker=marker, linestyle="none", color=color,
                           markersize=6, markeredgewidth=0, label=model)
                    for model,color,marker,_ in model_styles]
    fig.legend(handles=legend_items,ncol=2,loc="upper center",bbox_to_anchor=(plot_center,0.972),
               columnspacing=1.8,frameon=False,handletextpad=0.40,handlelength=1.1,
               borderaxespad=0,fontsize=11)

    positions = np.arange(len(groups), dtype=float)
    width_ticks = (0, 0.2, 0.4, 0.6, 0.70)
    checked = []
    axes = []
    for j, year in enumerate(years):
        x = left+j*(width+gap)
        ax = fig.add_axes((x,0.185,width,0.588),sharex=axes[0] if axes else None,
                          sharey=axes[0] if axes else None)
        axes.append(ax)
        fig.add_artist(Rectangle((x,0.796),width,0.075,transform=fig.transFigure,
                                 facecolor=primary,edgecolor="none"))
        fig.text(x+width/2,0.834,year,ha="center",va="center",fontsize=12.5,fontweight="bold")
        ax.set(xlim=(0,end),ylim=(4.53,-0.53),xticks=width_ticks,yticks=positions)
        ax.set_xticks(width_ticks,["0","0.2","0.4","0.6","0.7"])
        ax.tick_params(axis="x",labelsize=10.1,length=3.1,pad=3.5,width=0.75)
        ax.tick_params(axis="y",left=False,labelleft=False)
        for spine in ("top","right","left"):
            ax.spines[spine].set_visible(False)
        ax.spines["bottom"].set_color(axis_color)
        ax.spines["bottom"].set_linewidth(0.85)
        ax.axhspan(-0.53,0.50,facecolor=primary,zorder=0.1)
        ax.set_axisbelow(True)
        ax.grid(axis="x",color=line,linewidth=0.65)
        for border in (0.5,1.5,2.5,3.5):
            ax.axhline(border,color=line,linewidth=0.60,zorder=1)
        if j==0:
            for k, group in enumerate(groups):
                ax.text(-0.048,k,group,transform=ax.get_yaxis_transform(),ha="right",va="center",
                        fontsize=10.4,fontweight="bold" if k==0 else "normal",clip_on=False)
        for model,color,marker,offset in model_styles:
            triples=np.array([[float(indexed[year,g,model][key])
                               for key in ("mae","ci_low","ci_high")] for g in groups])
            point, low, high=triples.T
            assert np.isfinite(triples).all()
            assert ((0<=low)&(low<=point)&(point<=high)&(high<=end)).all()
            y=positions+offset
            plotted=ax.errorbar(point,y,xerr=(point-low,high-point),color=color,
                               marker=marker,markersize=5.7,markeredgewidth=0.0,linestyle="none",
                               elinewidth=1.45,capsize=2.5,capthick=1.10,zorder=3)
            marks, _, (bars,) = plotted.lines
            np.testing.assert_array_equal(marks.get_xdata(),point)
            np.testing.assert_array_equal(marks.get_ydata(),y)
            segments=bars.get_segments()
            assert len(segments)==len(groups)
            np.testing.assert_allclose(segments,np.stack((np.column_stack((low,y)),np.column_stack((high,y))),axis=1),
                                       rtol=0,atol=1e-15)
            checked.extend({"year":year,"group":g,"model":model,"estimate":float(p),
                            "ci_low":float(lower),"ci_high":float(upper)}
                           for g,p,lower,upper in zip(groups,point,low,high,strict=True))
    fig.text(plot_center,0.050,"Mean absolute error",ha="center",va="center",fontsize=11)
    assert len(checked)==30 and all(ax.get_xlim()==(0,0.70) for ax in axes)
    return fig


def history_panel_legends(fig, number):
    common = dict(loc="center", frameon=False, fontsize=9.45, handletextpad=.43,
                  borderaxespad=0, borderpad=0, columnspacing=1.22, handlelength=1.6)
    shades = [
        Rectangle((0, 0), 1, 1, facecolor=fill, edgecolor=edge, linewidth=.6)
        for fill, edge in (("#F7E8E6", "#BA8883"), ("#E4F1E9", "#759988"))
    ]
    shade_labels = (["Worse with History", "Better with History"] if number == 7
                    else ["Larger error with History", "Smaller error with History"])
    fig.legend(handles=shades, labels=shade_labels, bbox_to_anchor=(.566, .477),
               ncol=2, **common)
    if number in (5, 6):
        gray = "#525B63"
        conditions = [
            tuple(Line2D([], [], marker=shape, markeredgecolor=gray,
                         markerfacecolor=face, linestyle="", markersize=4.6)
                  for shape in ("o", "s"))
            for face in ("white", gray)
        ]
        reference = Line2D([], [], color="#78828B", linestyle=(0, (3, 2)), linewidth=.9)
        fig.legend(handles=[*conditions, reference],
                   labels=["Current", "History",
                           "Human survey" if number == 5 else "Human survey change"],
                   handler_map={tuple: HandlerTuple(ndivide=None, pad=.3)},
                   bbox_to_anchor=(.566, .017), ncol=3, **common)


def compact_history_layout(fig, first_title):
    # Trim canvas space around the first title while preserving the physical panel sizes.
    title_shift = .050
    bottom_padding = .009
    height_factor = 1 - title_shift - .017 + bottom_padding

    def compact_y(y):
        return (y + bottom_padding) / height_factor

    width, height = fig.get_size_inches()
    axes = [(ax, ax.get_position().bounds) for ax in fig.axes]
    anchors = [(legend, legend.get_bbox_to_anchor().transformed(fig.transFigure.inverted()))
               for legend in fig.legends]
    fig.set_size_inches(width, height * height_factor, forward=False)
    for ax, (x, y, w, h) in axes:
        ax.set_position((x, compact_y(y), w, h / height_factor))
    for label in fig.texts:
        x, y = label.get_position()
        if label is first_title:
            y -= title_shift
        label.set_position((x, compact_y(y)))
    for strip in fig.artists:
        strip.set_y(compact_y(strip.get_y()))
        strip.set_height(strip.get_height() / height_factor)
    for legend, anchor in anchors:
        legend.set_bbox_to_anchor((anchor.x0, compact_y(anchor.y0)), transform=fig.transFigure)


def draw_history(b, number, records):
    plt, Rectangle, Line2D = b["plt"], b["Rectangle"], b["Line2D"]
    fig = plt.figure(figsize=(8.2, 5.45))
    fig.interval_count = 0
    models, styles = b["MODELS"], b["STYLES"][1:]
    history_panel_legends(fig, number)
    specs = {
        5: (("level", "effect", "(a) Change in group mean error", ("2007", "2009")),
            ("level", "gap", "(b) Group mean gaps", b["YEARS"])),
        6: (("group_change", "effect", "(a) Error reduction in mean change", b["PERIODS"]),
            ("group_change", "gap", "(b) Gaps in mean change", b["PERIODS"])),
        7: (("person_change", "effect", "(a) Change in within-person MAE", b["PERIODS"]),
            ("direction", "effect", "(b) Change in direction agreement", b["PERIODS"])),
    }[number]
    for panel, (kind, display, title, dates) in enumerate(specs):
        chosen = [r for r in records if r["kind"] == kind and r["time"] in dates]
        top = (0.920, 0.457)[panel]
        bottom = (0.574, 0.108)[panel]
        height = 0.234
        title_y = top + (.023 if panel == 0 else -.019)
        heading = fig.text(0.162, title_y, title, size=10.3, weight="bold")
        if panel == 0:
            first_title = heading
        for j, group in enumerate(b["GROUPS"]):
            fig.text(0.148, bottom + height * (4.55 - j) / 5.1, group.replace("Depressive ", "Depressive\n"),
                     va="center", ha="right", size=9.25, linespacing=1.35,
                     weight="bold" if j == 0 else "regular")
        gap = 0.028
        width = (0.808 - gap * (len(dates)-1)) / len(dates)
        if display == "effect":
            span = max(abs(v) for row in chosen for v in row["effect"])
            step = next(step for step in ((1, 2, 5, 10, 20, 40) if kind == "direction" else
                                          (.005, .01, .02, .03, .05, .1, .2)) if 2 * step >= span)
            ticks = [-2*step,-step,0,step,2*step]
            limits = (-step*2.14, step*2.14)
        else:
            gap_values = [r[c + "_gap"][0] for r in chosen for c in ("current","history")]
            step = 0.2 if kind == "level" else 0.1
            low = math.floor(min(0, *gap_values)/step)
            high = math.ceil(max(0, *gap_values)/step)
            ticks = [round(i * step, 3) for i in range(low, high+1)]
            limits = ((low-0.11)*step,(high+0.11)*step)
        for k, date in enumerate(dates):
            x = 0.162 + k * (width + gap)
            fig.add_artist(Rectangle((x, top-0.090),width,0.037,transform=fig.transFigure,
                                     facecolor=b["PRIMARY"],edgecolor="none"))
            date_label = "2005 (shared)" if number == 5 and date == "2005" else date
            fig.text(x+width/2,top-0.072,date_label,ha="center",va="center",size=9.25,weight="bold")
            ax = fig.add_axes((x,bottom,width,height))
            ax.set(xlim=limits, xticks=ticks, ylim=(-0.55,4.55),yticks=[])
            ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda val,_: f"{val:.3g}".replace("-", "−")))
            b["clean"](ax)
            ax.tick_params(axis="x",labelsize=9.25)
            if display == "effect":
                ax.axvspan(limits[0], 0, color="#F7E8E6", zorder=0)
                ax.axvspan(0, limits[1], color="#E4F1E9", zorder=0)
            else:
                ax.axhspan(3.50,4.55,color=b["PRIMARY"],zorder=0)
            ax.axvline(0, color="#78828B", linestyle=(0, (3,2)), linewidth=.75, zorder=1)
            for y in (0.5,1.5,2.5,3.5):
                ax.axhline(y, color="white" if display=="effect" else b["LINE"], linewidth=.65)
            for row in (r for r in chosen if r["time"] == date):
                i = models.index(row["model"])
                y = 4 - b["GROUPS"].index(row["group"]) + (0.17 if i==0 else -0.17)
                color, _, marker = styles[i]
                if display == "effect":
                    b["horizontal"](ax,row["effect"],y,styles[i],size=3.74)
                else:
                    c, hst = row["current_gap"][0], row["history_gap"][0]
                    ax.plot([c, hst], [y, y], color=color, lw=.9)
                    ax.plot(c,y,marker=marker,color=color,
                            mfc="white" if c != hst else color,markersize=3.7)
                    if c != hst:
                        ax.plot(hst,y,marker=marker,color=color,markersize=3.7)
        label = ("History minus Current (pp)" if kind=="direction" else
                 "Current error minus History error" if display=="effect" else
                 "Model minus Human survey")
        fig.text(0.568, bottom-0.067, label, ha="center", size=9.25)
    compact_history_layout(fig, first_title)
    fig.canvas.draw()
    title_box = first_title.get_window_extent(fig.canvas.get_renderer())
    center_y = fig.transFigure.inverted().transform((0, (title_box.y0 + title_box.y1) / 2))[1]
    handles = [Line2D([], [], marker=marker, color=color, markersize=5.2, linestyle="")
               for color, _, marker in styles]
    fig.legend(handles=handles, labels=models, loc="center right",
               bbox_to_anchor=(.97, center_y), ncol=2, frameon=False,
               fontsize=9.45, handletextpad=.43, borderaxespad=0,
               borderpad=0, columnspacing=1.25, handlelength=1.5)
    return fig


def point(ax,x,row,condition,model):
    p,lo,hi=(float(row[condition+tail]) for tail in ("","_ci_low","_ci_high"))
    color,shape=SUPPLEMENT_STYLE[model]
    hollow = condition=="current"
    ax.errorbar(x,p, yerr=[[max(0,p-lo)],[max(0,hi-p)]], fmt=shape, markersize=5.1,
                mfc="white" if hollow else color, mec=color, color=color,linewidth=1.1,
                capsize=2.4,linestyle="",zorder=4)


def draw_series(table, specs):
    fig,axes=plt.subplots(1,len(specs),figsize=(8.0,3.1),squeeze=False)
    fig.subplots_adjust(left=.09,right=.974,bottom=.19,top=.73,wspace=.37)
    lines = [Line2D([],[],marker=SUPPLEMENT_STYLE[m][1],color=SUPPLEMENT_STYLE[m][0],linestyle="",label=m) for m in SUPPLEMENT_MODELS]
    if any(spec[4] for spec in specs):
        lines.insert(0,Line2D([],[],marker="D",color=SUPPLEMENT_STYLE["Human survey"][0],linestyle="",label="Human survey"))
    lines.extend([Line2D([],[],marker="o",mfc="white",mec="#434B52",linestyle="",label="Current"),
                  Line2D([],[],marker="o",color="#434B52",linestyle="",label="History")])
    fig.legend(handles=lines,loc="upper center",bbox_to_anchor=(.5,.99),ncol=len(lines),
               frameon=False,columnspacing=1.35)
    for ax,(title,metric,times,ylabel,show_human) in zip(axes[0],specs,strict=True):
        ax.set_title(title,loc="left",weight="bold",pad=11)
        ax.set(xticks=range(len(times)),xticklabels=times,ylabel=ylabel,xlim=(-.40,len(times)-.60))
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",color="#E2E6E9",lw=.6)
        ax.set_axisbelow(True)
        for i,time in enumerate(times):
            suffix=time.replace("–","_")
            if show_human:
                point(ax,i-.23,table[SUPPLEMENT_MODELS[0],f"human_mean_absolute_change_{suffix}"],"history","Human survey")
            for j,(m,c) in enumerate((m,c) for m in SUPPLEMENT_MODELS for c in ("current","history")):
                offset=(-.17,-.07,.08,.18)[j] if not show_human else (-.10,.01,.12,.23)[j]
                point(ax,i+offset,table[m,f"{metric}_{suffix}"],c,m)
        if not len(times):
            raise ValueError("Missing time window")
        ax.set_ylim(bottom=0)
    return fig


def baseline_effects(table):
    fig,axes=plt.subplots(1,2,figsize=(8,2.9))
    fig.subplots_adjust(left=.22,right=.96,bottom=.21,top=.80,wspace=.46)
    for ax,metric,title,unit,sign in zip(
            axes,("mae_improvement_over_no_change","direction_improvement_over_no_change_pp"),
            ("(a) Change MAE","(b) Direction agreement"),("Model minus baseline","Model minus baseline (pp)"),(-1,1),strict=True):
        ax.set_title(title,loc="left",weight="bold",pad=9)
        ax.axvline(0,color="#8D959C",lw=.8,ls="--")
        for j,m in enumerate(SUPPLEMENT_MODELS):
            r=table[m,metric]
            for k,cond in enumerate(("current","history")):
                vals=tuple(sign*float(r[cond+t]) for t in ("","_ci_low","_ci_high"))
                p=vals[0]
                lo,hi=sorted(vals[1:])
                color,marker=SUPPLEMENT_STYLE[m]
                ax.errorbar(p,1-j+(.11 if k==0 else -.11),xerr=[[p-lo],[hi-p]],fmt=marker,
                            color=color,mfc="white" if k==0 else color,elinewidth=1,
                            capsize=2.5,markersize=5.6)
        ax.set(ylim=(-.35,1.35),yticks=(0,1),yticklabels=SUPPLEMENT_MODELS[::-1],xlabel=unit)
        ax.spines[["right","top","left"]].set_visible(False)
        ax.tick_params(axis="y",length=0)
    fig.legend(handles=[Line2D([],[],marker="o",mfc="white",mec="#555D63",linestyle="",label="Current"),
                        Line2D([],[],marker="o",color="#555D63",linestyle="",label="History")],
               loc="upper left",bbox_to_anchor=(.22,.994),ncol=2,frameon=False)
    return fig


def density(values, sd):
    if np.ptp(values) < 1e-12:
        return np.zeros_like(GRID)
    standardized = (GRID[:, None] - values[None, :]) / max(sd * 0.25, 0.0125)
    curve = np.exp(-0.5 * standardized**2).mean(axis=1)
    curve[(GRID < min(values)) | (GRID > max(values))] = 0
    return curve / np.max(curve)


def read_table(path, expected_count):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != expected_count:
        raise ValueError(f"Expected {expected_count} aggregate rows in {path.name}, found {len(rows)}")
    return rows


def render_history_rows(rows):
    indexed = table(rows, ("group", "model", "outcome", "assessment_or_interval"))
    windows = {"level": YEARS, "group_change": PERIODS, "person_change": PERIODS, "direction": PERIODS}
    expected = {(group, model, metric, period)
                for group in GROUPS for model in MODELS
                for metric, periods in windows.items() for period in periods}
    if set(indexed) != expected:
        raise ValueError("Table S7 must cover each symptom group, model, outcome, and period")
    records = []
    for row in rows:
        record = {
            "group": row["group"], "model": row["model"],
            "kind": row["outcome"], "time": row["assessment_or_interval"],
        }
        for key in ("effect", "current_gap", "history_gap"):
            if row[key] != "":
                record[key] = intervals(row, key)
        records.append(record)
    return records


def level_densities(arrays, summary):
    from run import load_arrays, validate

    human, generated, weights, band = load_arrays(arrays)
    validate(human, generated, weights, band)
    return score_densities(human, generated, summary)


def score_densities(human, generated, summary):
    from analysis import GROUPS as item_groups, _group_scores

    common = np.isfinite(human).all(axis=1)
    curves = {}
    for group, items in item_groups.items():
        _, observed, model_scores, _, _ = _group_scores(human, generated, common, np.array(items)-1)
        samples = (observed, *[model_scores[:, i, 1].mean(axis=1) for i in range(2)])
        for src, values in zip(OBS, samples, strict=True):
            for i, year in enumerate(YEARS):
                scores = values[:, i]
                sd = np.std(scores, ddof=1)
                reported = summary[(group, src, "level", year)]
                np.testing.assert_allclose(
                    (scores.mean(), sd), (float(reported["mean"]), float(reported["sd"])),
                    rtol=0, atol=1e-11,
                    err_msg=f"Array score summary disagrees with Table S4 for {group}, {src}, {year}",
                )
                curves[group, src, year] = {"density": density(scores, sd)}
    return curves


def save(fig, output, name):
    fig.savefig(output / f"{name}.pdf", metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(output / f"{name}.png", dpi=600)
    plt.close(fig)


def style(font, size):
    plt.rcParams.update({
        "font.family": font, "font.size": size, "pdf.fonttype": 42,
        "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": "#42464A",
        "axes.linewidth": 0.62, "xtick.color": INK, "ytick.color": INK,
        "figure.facecolor": "white",
    })


def group_score_style(font):
    plt.rcdefaults()
    plt.rcParams.update({
        "font.family": font, "font.size": 8.7, "pdf.fonttype": 42,
        "text.color": INK, "axes.edgecolor": "#42464A",
        "axes.linewidth": 0.62, "figure.facecolor": "white",
    })



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tables", type=Path, help="directory containing the accepted Tables S4–S8 CSV files")
    parser.add_argument("output", type=Path, help="new directory for PNG and PDF artwork")
    parser.add_argument("--arrays", type=Path, help="optional matching local score arrays for Figure 2")
    parser.add_argument("--font", default=None, help="installed font family, preferably Arial")
    args = parser.parse_args()
    verified_font = args.font
    if verified_font is None:
        try:
            font_manager.findfont("Arial", fallback_to_default=False)
            verified_font = "Arial"
        except ValueError:
            verified_font = "DejaVu Sans"
    scores = read_table(args.tables / "Table_S5_individual_scores.csv", 30)
    changes = table(read_table(args.tables / "Table_S6_individual_changes.csv", 40),
                    ("group", "period", "model", "metric"))
    history = render_history_rows(read_table(args.tables / "Table_S7_history_contrasts.csv", 90))
    s8_rows = read_table(args.tables / "Table_S8_full_aggregate_metrics.csv", 590)
    diagnostics = table([r for r in s8_rows if r["group"] == "16-item index"], ("model","metric"))
    bundle = {
        "plt": plt, "np": np, "Rectangle": Rectangle, "Line2D": Line2D, "STYLES": STYLES,
        "MODELS": MODELS, "YEARS": YEARS, "PERIODS": PERIODS, "OBS": OBS, "GROUPS": GROUPS,
        "PRIMARY": PRIMARY, "LINE": LINE, "legends": legends, "clean": clean,
        "horizontal": horizontal, "triple": triple,
    }
    args.output.mkdir(parents=True)
    if args.arrays:
        levels = table(read_table(args.tables / "Table_S4_group_scores.csv", 75),
                       ("group","source","endpoint","period"))
        densities = level_densities(args.arrays, levels)
        group_score_style(verified_font)
        save(draw_group_scores(bundle, levels, densities, GRID), args.output, "Figure_2")
    else:
        print("Figure 2 requires --arrays for its score distributions.")
    style(verified_font, 8.5)
    save(draw_individual_scores(scores), args.output, "Figure_3")
    style(verified_font, 8.5)
    save(draw_changes(changes), args.output, "Figure_4")
    plt.rcdefaults()
    plt.rcParams.update({'font.family': verified_font, 'font.size': 8.5, 'pdf.fonttype': 42})
    for i in (5, 6, 7):
        save(draw_history(bundle, i, history), args.output, f"Figure_{i}")

    plt.rcParams.update({
        "font.family": verified_font, "font.size": 9.5, "pdf.fonttype": 42,
        "axes.edgecolor": "#39434A", "axes.linewidth": .72,
        "figure.facecolor": "white",
    })
    specs = (
        (("Within-person change amplitude", "model_mean_absolute_change", PERIODS, "Mean absolute change", True),),
        (("(a) Fixed stability band", "direction_agreement_pct", PERIODS, "Agreement (%)", False),
         ("(b) Exact sign", "exact_sign_agreement_pct", PERIODS, "Agreement (%)", False)),
        None,
        (("(a) Group mean error", "annual_group_error", YEARS, "Absolute error", False),
         ("(b) Individual score MAE", "annual_absolute_error", YEARS, "Mean absolute error", False)),
    )
    for i, spec in enumerate(specs, 1):
        chart = baseline_effects(diagnostics) if spec is None else draw_series(diagnostics, spec)
        if spec is None:
            for axis in chart.axes:
                axis.set_yticks((0, 1), MODELS[::-1])
            chart.subplots_adjust(left=.24, wspace=.49)
        else:
            for legend in chart.legends:
                for label in legend.get_texts():
                    if label.get_text() == SUPPLEMENT_MODELS[0]:
                        label.set_text(MODELS[0])
        save(chart, args.output, f"Figure_S{i}")
    print(f"Exported with {verified_font}: {', '.join(p.stem for p in sorted(args.output.glob('*.pdf')))}")


if __name__ == "__main__":
    main()
