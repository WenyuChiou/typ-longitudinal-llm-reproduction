"""Render SQ3 figures from group summaries. Requires matplotlib and numpy, no participant data."""
from pathlib import Path
import csv
import math
import hashlib
import io
import json
import numpy as np
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D

BASE = Path(__file__).resolve().parent
DATA, OUT = BASE/"data", BASE/"figures"
PINS = {'Code/SQ3/data/Table_S7_Sex_Contrasts.csv': '6b5d7c520725d1cd2315c2262c0f5112f0c0d6f20ebf918e00b2a4e4ab1576fb', 'Code/SQ3/data/SQ3_Changes.csv': '1a602f8696b0e606bec41124490565810f6de3c6ccf649052c9eb83f93bd1e06', 'Code/SQ3/data/SQ3_Items.csv': 'ed87670f1263d6a7d5e3ded19633392b06aeef525283cd2d6bad6b83a0cce126'}
INPUTS = {}
for filename in ("Table_S7_Sex_Contrasts.csv", "SQ3_Changes.csv", "SQ3_Items.csv"):
    raw = (DATA / filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[f"Code/SQ3/data/{filename}"]:
        raise ValueError(f"Unexpected data for {filename}. Use the matching companion files.")
    INPUTS[filename] = raw.decode("utf-8-sig")

import sys
if "--journal-style" in sys.argv:  # Optional technical-visual-explainer style, if installed.
    from paper_figure_kit import apply_domain_style
    apply_domain_style("social-psychometrics-apa","en")
# Keep the approved document's exact print width, font, ticks, and export settings.
mpl.rcParams.update({"savefig.bbox": None, "xtick.major.pad":3, "ytick.major.pad":3,
                      "xtick.direction":"out","ytick.direction":"out",
                      "xtick.major.size":3, "ytick.major.size":3, "axes.grid":False})
FONT = next(f for f in ("Arial","Liberation Sans","DejaVu Sans") if f in
            {r.name for r in font_manager.fontManager.ttflist})
INK, GRID, ZERO, BAND = "#20272C", "#DCE2E6", "#647482", "#F1F4F6"
DARK, BLUE, RED = "#525C64", "#18699F", "#B74431"
mpl.rcParams.update({"font.family":FONT, "font.size":10, "axes.edgecolor":"#51595F",
    "axes.linewidth":0.65, "text.color":INK, "xtick.color":INK, "ytick.color":INK,
    "pdf.fonttype":42, "svg.fonttype":"none","svg.hashsalt":"sq3-sex-contrasts",
    "savefig.facecolor":"white", "lines.solid_capstyle":"round"})
SOURCES=[("Human survey","observed"), ("Qwen","current"), ("Qwen","history"),
         ("Ministral","current"), ("Ministral","history")]
GROUPS = ["Somatization","Sleep difficulties","Depressive symptoms","Hostility"]
COLOURS = [DARK,BLUE,BLUE,RED,RED]
MARKS = ["D","o","o","s","s"]
YEARS = ["2005","2007","2009"]
PERIODS = ["2005–2007","2007–2009"]
WIDTH = 467.28
NAMES = {"centered":"Figure_6","original":"Figure_S4","change":"Figure_S5"}
AXIS = {"centered":"Difference in mean deviations (female − male)",
        "original":"Difference in mean scores (female − male)",
        "change":"Difference in mean changes (female − male)"}
SCALES = {"centered":(.12, .05),"original":(.305,.10),"change":(.18,.05)}
EST = {}
def read(name):
    return list(csv.DictReader(io.StringIO(INPUTS[name], newline="")))
def record(scale, g, wave, r, prefix=""):
    i = SOURCES.index((r["source"],r["condition"]))
    k = (scale,g,wave,i)
    if k in EST:
        raise ValueError(f"Duplicate row {k}")
    a,l,u = (float(r[prefix+j]) for j in ("estimate","ci_low","ci_high"))
    if not all(map(math.isfinite,(a,l,u))) or not l <= a <= u:
        raise ValueError(k)
    EST[k]=a,l,u
for rec in read("Table_S7_Sex_Contrasts.csv"):
    if rec["metric"] == "female_minus_male":
        record(rec["scale"],rec["construct"],rec["wave"],rec)
for rec in read("SQ3_Changes.csv"):
    record("change",rec["construct"],rec["first"]+"–"+rec["last"],rec,"female_minus_male_")
assert len(EST) == 200

def canvas(height):
    fig = plt.figure(figsize=(WIDTH/72,height/72))
    view=fig.add_axes([0,0,1,1],zorder=0)
    view.set(xlim=(0,WIDTH),ylim=(height,0))
    view.set_axis_off()
    def text(x,y,t,sz=10,bold=False,col=INK,ha="left",**kwargs):
        return view.text(x,y,t,fontsize=sz,color=col,va="center",ha=ha,
                         weight="bold" if bold else "normal",**kwargs)
    return fig,view,text

def dot(ax, x, y, i, size=4.85, **kwargs):
    return ax.plot(x,y,ls="none",marker=MARKS[i],markersize=size if i else size-.3,
              markerfacecolor="white" if i in (2,4) else COLOURS[i],
              markeredgecolor=COLOURS[i],markeredgewidth=.96 if i in (2,4) else .58,zorder=6,**kwargs)[0]


def key(v,txt,y):
    """One centered line shared by all panels. Versions identify the LLMs, shapes and fill identify the series."""
    left=(WIDTH-439)/2
    dot(v,left+2,y,0,5.5)
    txt(left+10,y,"Human survey",10.05,False,INK)
    for x,i,model in [(left+98,1,"Qwen 3.8"),(left+278,3,"Ministral 3")]:
        txt(x,y,model,10.05,True,INK)
        dot(v,x+65,y,i,5.3)
        txt(x+72,y,"Current",10.05)
        dot(v,x+117,y,i+1,5.3)
        txt(x+124,y,"History",10.05)
def finish(fig,name,count,seen):
    if len(seen)!=count or len(set(seen))!=count:
        raise AssertionError((name,len(seen)))
    fig.canvas.draw()
    for ext in ("pdf","svg","png"):
        meta={"Creator":"Matplotlib","Date":None} if ext=="svg" else (
            {"Creator":"Matplotlib","CreationDate":None} if ext=="pdf" else {})
        fig.savefig(OUT/(name+"."+ext),dpi=420,metadata=meta)
    plt.close(fig)
    print(name, len(seen), "estimates with 95% CIs",FONT)

def ticks(x, grid=2):
    if abs(x)<.0001:
        return "0"
    return f"{x:.{grid}f}".replace("-","−")

def item_pages():
    import textwrap
    itemdata = read("SQ3_Items.csv")
    assert len(itemdata)==240
    for r in itemdata:
        record("item",r["item"],r["wave"],r,"female_minus_male_")
    for j,group in enumerate(GROUPS):
        details=[r for r in itemdata if r["construct"]==group and r["source"]=="Human survey"
                 and r["wave"]=="2005"]
        rows=[dict(item=f"{len(details)}-item score",symptom=group,n_female=627,n_male=626)]+details
        top,dy=61,68
        H=top+dy*len(rows)+70
        fig,v,txt=canvas(H)
        txt(5,13,group,14.4,True)
        txt(WIDTH-5,13,"627 female and 626 male participants",10.4,False,DARK,ha="right")
        v.plot([5,WIDTH-5],[27,27],color=GRID,lw=.67)
        key(v,txt,H-11)
        left,spacing=135,11
        width=(WIDTH-left-11-2*spacing)/3
        txt(5,45,"Symptom",10.3,True)
        for k,year in enumerate(YEARS):
            x=left+k*(width+spacing)
            v.add_patch(Rectangle((x,36),width,18,lw=0,color=BAND))
            txt(x+width/2,45,year,10.4,True,ha="center")
        seen=[]
        for idx,info in enumerate(rows):
            uid=info["item"]
            t=top+dy*idx
            name=info["symptom"]
            lines=textwrap.wrap(name,width=22,break_long_words=False)
            different = int(info["n_female"])!=627 or int(info["n_male"])!=626
            t0=t+dy/2-(len(lines)+int(different))*6.55
            txt(5,t0,uid,10.35,True)
            for a,line in enumerate(lines):
                txt(5,t0+13*(a+1),line,9.9)
            if different:
                txt(5,t0+13*(len(lines)+1),f"{info['n_female']} female, {info['n_male']} male",9.25,col=DARK)
            if idx>0:
                v.plot([5,WIDTH-6],[t,t],lw=.8 if idx==1 else .55,color="#B6C2CC" if idx==1 else GRID)
            for k,year in enumerate(YEARS):
                x=left+k*(width+spacing)
                ax=fig.add_axes([x/WIDTH,(H-t-dy+1)/H,width/WIDTH,(dy-2)/H])
                ax.set(xlim=(-.211,.211),ylim=(4.73,-.73))
                ax.set_yticks([])
                ax.set_xticks([-.15,0,.15],["−0.15","0","0.15"],fontsize=9.4)
                last=idx==len(rows)-1
                ax.tick_params(axis="x",length=2.2 if last else 0,width=.65,pad=3,labelbottom=last)
                ax.spines[["top","left","right"]].set_visible(False)
                ax.spines["bottom"].set_visible(last)
                ax.axhspan(-.5,.5,color=BAND,lw=0)
                ax.axvline(0,ls=(0,(3,2.5)),lw=.72,color=ZERO,zorder=1)
                for u in (-.15,.15):
                    ax.axvline(u,color=GRID,lw=.46,zorder=0)
                for i in range(5):
                    spec=("centered",group,year,i) if idx==0 else ("item",uid,year,i)
                    a,lo,hi=EST[spec]
                    seen.append(spec)
                    assert -.211 < lo <= hi < .211
                    if hi-lo>1e-12:
                        ax.plot([lo,hi],[i,i],lw=.92,color=COLOURS[i],marker="|",ms=5,mew=.85,
                                markeredgecolor=COLOURS[i],zorder=4)
                    point=dot(ax,a,i,i,4.6)
                    assert abs(point.get_xdata()[0]-a)<1e-12
        txt((left+WIDTH-11)/2,H-38,AXIS["centered"],10.5,ha="center")
        finish(fig,"Figure_S"+str(j+6),len(rows)*15,seen)

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    item_pages()
