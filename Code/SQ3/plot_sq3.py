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
PINS = json.loads((BASE.parent / "aggregate_sha256.json").read_text(encoding="utf-8"))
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
         ("Gemma","current"), ("Gemma","history")]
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
              markerfacecolor="white" if i in (1,3) else COLOURS[i],
              markeredgecolor=COLOURS[i],markeredgewidth=.96 if i in (1,3) else .58,zorder=6,**kwargs)[0]


def key(v,txt,y):
    """One centered line shared by all panels. Versions identify the LLMs, shapes and fill identify the series."""
    left=(WIDTH-423)/2
    dot(v,left+2,y,0,5.5)
    txt(left+10,y,"Human Survey",10.05,False,INK)
    for x,i,model in [(left+98,1,"Qwen 3.8"),(left+278,3,"Gemma 4")]:
        txt(x,y,model,10.05,True,INK)
        dot(v,x+56,y,i,5.3)
        txt(x+63,y,"Current",10.05)
        dot(v,x+108,y,i+1,5.3)
        txt(x+115,y,"History",10.05)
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
    key(v,txt,H-11)
    txt(10,184,AXIS[scale],10.8,ha="center",rotation=90)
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
        txt(x,y,"("+chr(65+j)+")  "+g,11.65,True)
        ax=fig.add_axes([x/WIDTH,(H-y-ht-13)/H,w/WIDTH,ht/H])
        ax.set(xlim=(-.5,n-.5),ylim=limits)
        ax.set_xticks(range(n),years,fontsize=10.1)
        ax.set_yticks(vals,[ticks(a) for a in vals],fontsize=9.55)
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


def index_figure():
    H=394
    fig,v,txt=canvas(H)
    seen=[]
    L,R,gap=122,WIDTH-9.5,15.5
    wide=(R-L-2*gap)/3
    dy=18.5
    for first,scale,title,limits,vals in [
        (True,"original","Original symptom scores",(-.028,.228),[0,.1,.2]),
        (False,"centered","Deviations from personal means",(-.078,.078),[-.05,0,.05])]:
        top=0 if first else 188
        txt(6.5,top+10.7,"(A)  "+title if first else "(B)  "+title,11.65,True)
        txt(6.5,top+32,"Source",10.2,True)
        txt(65,top+32,"Condition",10.2,True)
        y=top+45.4
        for k in (1,3):
            v.plot([6.5,L-9],[y+k*dy]*2,color=GRID,lw=.65)
        txt(6.5,y+.5*dy,"Human Survey",10.1,True,DARK)
        for ix,model in enumerate(("Qwen","Gemma")):
            txt(6.5,y+(2+2*ix)*dy,model,10.1,True,COLOURS[1+2*ix])
            for cc,condition in enumerate(("Current","History")):
                txt(65,y+(1.5+2*ix+cc)*dy,condition,10.0)
        for k,year in enumerate(YEARS):
            x=L+k*(wide+gap)
            v.add_patch(Rectangle((x,top+23.3),wide,17.4,lw=0,color=BAND))
            txt(x+wide/2,top+32,year,10.3,True,ha="center")
            ax=fig.add_axes([x/WIDTH,(H-y-dy*5)/H,wide/WIDTH,5*dy/H])
            ax.set(xlim=limits,ylim=(4.5,-.5))
            ax.set_yticks([])
            ax.set_xticks(vals,[ticks(t) for t in vals],fontsize=9.65)
            ax.tick_params(axis='x',pad=3.2,length=2.8,width=.60)
            ax.spines[['left','top','right']].set_visible(False)
            ax.axhspan(-.5,.5,color=BAND,lw=0,zorder=-4)
            for yy in (.5,2.5):
                ax.axhline(yy,color=GRID,lw=.58,zorder=-2)
            ax.axvline(0,color=ZERO,ls=(0,(3,2.6)),lw=.76,zorder=0)
            for i in range(5):
                spec=(scale,"16-item index",year,i)
                seen.append(spec)
                a,lo,hi=EST[spec]
                assert limits[0]<=lo<=a<=hi<limits[1]
                if i in (2,4):
                    ax.plot([EST[(*spec[:-1],i-1)][0],a],[i-1,i],color=COLOURS[i],lw=.78,alpha=.65,zorder=2)
                if hi-lo>1e-12:
                    ci=ax.plot([lo,hi],[i,i],color=COLOURS[i],marker="|",ms=5.3,
                               markeredgecolor=COLOURS[i],mew=.89,lw=.95,zorder=4)[0]
                    np.testing.assert_allclose(ci.get_xdata(),[lo,hi],rtol=0,atol=1e-12)
                pt=dot(ax,a,i,i,4.85)
                assert pt.get_marker()==MARKS[i] and pt.get_xdata()[0]==a
        txt((L+R)/2,top+163.8,AXIS[scale],10.7,ha="center")
    key(v,txt,H-11)
    finish(fig,"Figure_5",30,seen)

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

if __name__=="__main__":
    OUT.mkdir(exist_ok=False)
    for mode in ("centered","original","change"):
        vertical(mode)
    index_figure()
    item_pages()
