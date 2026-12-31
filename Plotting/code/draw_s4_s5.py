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
OUT.mkdir(exist_ok=True)
raw=(DATA/'Table_S7_Sex_Contrasts.csv').read_bytes()
if hashlib.sha256(raw).hexdigest()!='6b5d7c520725d1cd2315c2262c0f5112f0c0d6f20ebf918e00b2a4e4ab1576fb':
    raise ValueError('Check the local input for Table S7.')
INPUTS={'Table_S7_Sex_Contrasts.csv':raw.decode('utf-8-sig'), 'SQ3_Changes.csv':(DATA/'SQ3_Changes.csv').read_text(encoding='utf-8-sig')}
# Keep the approved document's exact print width, font, ticks, and export settings.
mpl.rcParams.update({"savefig.bbox": None, "xtick.major.pad":3, "ytick.major.pad":3,
                      "xtick.direction":"out","ytick.direction":"out",
                      "xtick.major.size":3, "ytick.major.size":3, "axes.grid":False})
FONT = next(f for f in ("Arial","Liberation Sans","DejaVu Sans") if f in
            {r.name for r in font_manager.fontManager.ttflist})
INK, GRID, ZERO, BAND = "#20272C", "#DCE2E6", "#647482", "#F1F4F6"
DARK, BLUE, RED = "#525C64", "#18699F", "#B74431"
mpl.rcParams.update({"font.family":FONT, "font.size":11,"axes.unicode_minus":False, "axes.edgecolor":"#51595F",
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
NAMES = {"original":"Figure_S4","change":"Figure_S5"}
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
for rec in read('SQ3_Changes.csv'):
    record("change",rec["construct"],rec["first"]+"\u2013"+rec["last"],rec,"female_minus_male_")
assert len(EST)==200

def canvas(height):
    fig = plt.figure(figsize=(WIDTH/72,height/72))
    view=fig.add_axes([0,0,1,1],zorder=0)
    view.set(xlim=(0,WIDTH),ylim=(height,0))
    view.set_axis_off()
    def text(x,y,t,sz=11,bold=False,col=INK,ha="left",**kwargs):
        return view.text(x,y,t,fontsize=sz,color=col,va="center",ha=ha,
                         weight="bold" if bold else "normal",**kwargs)
    return fig,view,text

def dot(ax, x, y, i, size=4.85, **kwargs):
    return ax.plot(x,y,ls="none",marker=MARKS[i],markersize=size if i else size-.3,
              markerfacecolor="white" if i in (2,4) else COLOURS[i],
              markeredgecolor=COLOURS[i],markeredgewidth=.96 if i in (2,4) else .58,zorder=6,**kwargs)[0]



def key(v,txt,y,mid):
    # The plot and legend share one center. The condition key is explained in the figure note.
    left=mid-122.8
    dot(v,left+2,y,0,5.5)
    txt(left+10,y,"Human survey",11)
    for x,i,model in [(left+96,1,"Qwen 3.8"),(left+181,3,"Ministral 3")]:
        dot(v,x+2,y,i,5.5)
        dot(v,x+11,y,i+1,5.5)
        txt(x+19,y,model,11)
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

def vertical(scale):
    H=405
    fig,v,txt=canvas(H)
    key(v,txt,H-11,255)
    txt(10,184,AXIS[scale],11,ha="center",rotation=90)
    years = PERIODS if scale=="change" else YEARS
    n=len(years)
    lim,step=SCALES[scale]
    limits=(-lim,lim) if scale!="original" else (-.092,.318)
    vals = [-2*step,-step,0,step,2*step] if scale!="original" else [0,.1,.2,.3]
    if scale=="change":
        vals=[-.15,-.10,-.05,0,.05,.10,.15]
    seen=[]
    for j,g in enumerate(GROUPS):
        x=52+211*(j%2)
        y=11+187*(j//2)
        w,ht=195,141
        txt(x+w/2,y,"("+chr(97+j)+") "+g,11.65,True,ha="center")
        ax=fig.add_axes([x/WIDTH,(H-y-ht-13)/H,w/WIDTH,ht/H])
        ax.set(xlim=(-.5,n-.5),ylim=limits)
        ax.set_xticks(range(n),years,fontsize=11)
        ax.set_yticks(vals,[ticks(a) for a in vals],fontsize=11)
        ax.tick_params(axis="x",length=0,pad=5)
        ax.tick_params(axis="y",length=2,pad=3,width=.5)
        ax.spines[["top","right"]].set_visible(False)
        if j%2:
            ax.tick_params(left=False,labelleft=False)
            ax.spines["left"].set_visible(False)
        for ytick in vals:
            if ytick:
                ax.axhline(ytick,color=GRID,lw=.48,zorder=0)
        ax.axhline(0,ls=(0,(3,2.5)),lw=.82,color=ZERO,zorder=1)
        for i in range(n-1):
            ax.axvline(.5+i,color=GRID,lw=.55,zorder=0)
        for k,year in enumerate(years):
            for i,ofs in enumerate((-.333,-.144,-.005,.185,.324)):
                xid=k+ofs
                spec=(scale,g,year,i)
                seen.append(spec)
                a,lo,hi=EST[spec]
                assert limits[0] < lo <= hi < limits[1]
                col=COLOURS[i]
                if hi-lo>1.e-12:
                    ax.plot([xid,xid],[lo,hi],lw=.90,color=col,marker="_",ms=4.9,mew=.82,markeredgecolor=col,zorder=4)
                point=dot(ax,xid,a,i,size=4.9)
                assert abs(point.get_ydata()[0]-a)<1e-12
    finish(fig,NAMES[scale],4*n*5,seen)


if __name__=='__main__':
    vertical('original')
    from supplement_changes import draw_s5
    draw_s5()
