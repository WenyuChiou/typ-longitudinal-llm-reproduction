"""Figures 7, 8 and S5. Use the supplied data/Observed_simulated.csv.
Figure 8 compares female-minus-male means directly. The change panel uses the same participants.
The two models in this analysis are Qwen 3.8 and Ministral 3.
"""
from pathlib import Path
import hashlib
import csv
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import fontManager
root=Path(__file__).resolve().parent
out=root/'figures'
out.mkdir(exist_ok=True)
data=root/'data'/'Observed_simulated.csv'
assert hashlib.sha256(data.read_bytes()).hexdigest()=='31b34770dd96349ae01f99d52bd0c275facbc2c6ab581b21530bc827f39312c8'
with data.open(encoding='utf-8-sig',newline='')as f: rows=list(csv.DictReader(f))
D={(r['outcome'],r['metric'],r['period'],r['source'],r['condition']):r for r in rows}
assert len(rows)==len(D)==200
font='Arial' if any(f.name=='Arial' for f in fontManager.ttflist)else 'DejaVu Sans'
mpl.rcParams.update({'font.family':font,'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none',
    'text.usetex':False,'axes.unicode_minus':False,'savefig.bbox':None,'savefig.pad_inches':0,
    'svg.hashsalt':'brm-sq3-27a','savefig.facecolor':'white','figure.facecolor':'white',
    'lines.solid_capstyle':'butt','pdf.use14corefonts':False})
names=['16-item index','Somatization','Sleep difficulties','Depressive symptoms','Hostility']
short=['16-item\nindex','Somatization','Sleep\ndifficulties','Depressive\nsymptoms','Hostility']
years=['2005','2007','2009']
periods=['2005-2007','2007-2009']
metrics=['original','centered','change']
models=['Qwen','Ministral']
display=['Qwen 3.8','Ministral 3']
human='Human survey'
color={'F':'#762A83','M':'#C56A00','S':'#3A3A3A','Q':'#116B9E','G':'#B7462E'}
ink='#181818'
wire='#7D888E'
light='#D5DBDD'
zero='#829197'
grid='#DCE2E4'
dash=(0,(3.6,3.3))
dot=(0,(1.6,3.6))
def lookup(g,m,t,series):
    grp={'F':'female','M':'male'}.get(series,'contrast')
    if series in ('F','M','S'): s,c=human,'observed'
    else: s,c=models[int(series[0]=='G')],('current'if series[1]=='c'else'history')
    tag=(g,m,t,s,c)
    row=D[tag]
    result=tuple(float(row[grp+'_'+k]) for k in ['estimate','lo','hi'])
    assert result[1]<=result[0]<=result[2]
    seen.append((tag,grp,result))
    return result
def page(w,h):
    global fig,ax,W,H,seen
    W,H=w,h
    fig=plt.figure(figsize=(W/72,H/72),dpi=144)
    ax=fig.add_axes([0,0,1,1])
    ax.set(xlim=(0,W),ylim=(H,0))
    ax.set_axis_off()
    seen=[]
def text(x,y,s,sz=13.6,ha='center',bold=False,clr=ink,italic=False):
    return ax.text(x,y,s,fontsize=sz,ha=ha,va='center',color=clr,
             weight='bold' if bold else 'normal',zorder=8,fontstyle='italic' if italic else 'normal',linespacing=1.16)
def line(x,y,u,v,c=light,w=.8,z=1,style='-'):
    return ax.plot([x,u],[y,v],color=c,linewidth=w,ls=style,zorder=z,clip_on=False)[0]
def num(x):return f'{x:g}'.replace('-',chr(8722))
def dotmark(x,y,s,diam=6.6,open_=False):
    c=color[s]
    mk={'F':'o','M':'s','S':'D','Q':'o','G':'s'}[s]
    ax.plot([x],[y],marker=mk,markersize=diam*(.84 if mk=='D' else .94 if mk=='s' else 1),
            markeredgecolor=c,markerfacecolor='white'if open_ else c,markeredgewidth=1.42 if open_ else .94,zorder=6,ls='none')
def point(x,y,s,f,est,horizontal=False,sz=6.4,ct=2.7,weight=1.18,stroke=None):
    v,lo,hi=est
    c=stroke or color[s[0]]
    a,b,d=map(f,(v,lo,hi))
    if horizontal:
        line(b,y,d,y,c,weight,4)
        if ct:
            for q in [b,d]:line(q,y-ct,q,y+ct,c,weight*.92,4)
        dotmark(a,y,s[0],sz,s.endswith('h'))
    else:
        line(x,b,x,d,c,weight,4)
        if ct:
            for q in [b,d]:line(x-ct,q,x+ct,q,c,weight*.92,4)
        dotmark(x,a,s[0],sz,s.endswith('h'))
def vaxis(L,R,T,B,lo,hi,ticks,sz=13.15,div=True):
    def f(n):
        assert lo-1e-8<=n<=hi+1e-8,(n,lo,hi)
        return B-(B-T)*(n-lo)/(hi-lo)
    line(L,T,L,B,wire,.9)
    line(L,B,R,B,wire,.85)
    for t in ticks:
        y=f(t)
        text(L-8,y,num(t),sz,'right')
        line(L-3.1,y,L,y,wire,.86)
        if t==0 and lo<0:line(L,y,R,y,'#889199',1.02,0,(0,(3.2,3.6)))
        elif lo<t<hi:line(L,y,R,y,'#E2E5E6',.64,0,dot)
    if div:
        for j in range(1,5):line(L+j*(R-L)/5,T,L+j*(R-L)/5,B,light,.78,0)
    return f
def head(L,R,y,sz=15.15):
    for j,s in enumerate(short):text(L+(j+.5)*(R-L)/5,y,s,sz,bold=j==0)
def export(nm,expected):
    assert len(seen)==expected,(nm,len(seen),expected)
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    assert len(set((a,b) for a,b,_ in seen))==len(seen)
    boxes=[]
    for t in ax.texts:
        box=t.get_window_extent(renderer).transformed(fig.dpi_scale_trans.inverted())
        b=[v*72 for v in box.extents]
        if min(b)<-.05 or b[2]>W+.05 or b[3]>H+.05:raise ValueError(('outside',t.get_text(),b))
        for old,lab in boxes:
            if all(min(old[i+2],b[i+2])-max(old[i],b[i])>.5 for i in [0,1]):
                raise ValueError(('overlap',t.get_text(),lab,b,old))
        boxes.append((b,t.get_text()))
    fig.savefig(out/(nm+'.pdf'),metadata={'Creator':'Matplotlib','Title':nm.replace('_',' '),'CreationDate':None})
    fig.savefig(out/(nm+'.svg'),metadata={'Date':None})
    fig.savefig(out/(nm+'.png'),dpi=400)
    print(nm,len(boxes),'labels',len(seen),'points',len(set((a,b) for a,b,_ in seen)),'unique estimates',W,H)
    plt.close(fig)
def timefmt(t):
    return '’'+t[2:4]+'–’'+t[-2:] if '-' in t else '’'+t[-2:]

W0,L,R=624,54,619
STEP=(R-L)/5
fs=15.4
def xloc(j,z,two=False):
    return L+(j+.5)*STEP+([-26.6,26.6][z] if two else [-35,0,35][z])
def dates(bottom,two=False):
    for j in range(5):
        for z,yr in enumerate(periods if two else years):
            x=xloc(j,z,two)
            line(x,bottom,x,bottom+3.5,wire,.84)
            text(x,bottom+19,timefmt(yr),14.76 if two else 15.45)
def draw_header_key(x,y,sex=False):
    assert y-8>=0 and y+10<48 and x>390
    for code,lab in zip(('F','M') if sex else ('Q','G'),('Female','Male') if sex else display):
        dotmark(x,y,code,8.6)
        text(x+11,y,lab,16,ha='left')
        x+=111 if sex else 116
def noteheading(t,y):
    text(10,y,t,17.8,ha='left',bold=True)
def human_figure():
    page(W0,593)
    noteheading('(a) Mean deviation by sex',20)
    draw_header_key(427,20,sex=True)
    noteheading('(b) Difference in mean deviations',280)
    for j in range(2):
        f=(vaxis(L,R,59,232,-.17,.17,[-.1,0,.1],fs)if j==0 else
           vaxis(L,R,320,493,-.125,.125,[-.1,-.05,0,.05,.1],fs))
        for i,o in enumerate(names):
            for z,yr in enumerate(years):
                x=xloc(i,z)
                if j==0:
                    for s,dx in [('F',-5.9),('M',5.9)]:point(x+dx,0,s,f,lookup(o,'centered',yr,s),sz=7.65,ct=2.65,weight=1.32)
                else:
                    point(x,0,'S',f,lookup(o,'centered',yr,'S'),sz=8.35,ct=3.7,weight=1.4)
    dates(493)
    head(L,R,559,15.65)
    export('Figure_7',45)
def model_key(y):
    for x,c,lab in [(222,'S','Human survey'),(381,'Q',display[0]),(494,'G',display[1])]:
        dotmark(x,y,c,8.7)
        text(x+11,y,lab,15.9,'left')
def comparison(changes=False):
    page(W0,675)
    noteheading('Difference in mean changes' if changes else 'Difference in mean deviations',18)
    mode='change' if changes else 'centered'
    times=periods if changes else years
    cache={}
    for i,o in enumerate(names):
        for z,yr in enumerate(times):
            cache[i,z]=lookup(o,mode,yr,'S')
    for j,cond in enumerate(('c','h')):
        top=57+270*j
        T=top+35
        B=T+210
        text(10,top,'('+chr(j+97)+')',17.65,ha='left',bold=True)
        text(42,top,'Current'if not j else 'History',17.65,ha='left',bold=True,italic=True)
        if not j:model_key(top)
        f=(vaxis(L,R,T,B,-.175,.175,[-.1,0,.1],fs) if changes else
           vaxis(L,R,T,B,-.125,.125,[-.1,-.05,0,.05,.1],fs))
        step=13.0 if changes else 9.0
        for i,o in enumerate(names):
            for z,yr in enumerate(times):
                x=xloc(i,z,changes)
                point(x-step,0,'S',f,cache[i,z],sz=6.95,ct=2.85,weight=1.18,stroke='#737A80')
                for k,dx in [('Q',0),('G',step)]:
                    a=lookup(o,mode,yr,k+cond)
                    point(x+dx,0,k,f,a,sz=6.1,ct=2.7,weight=1.14)
    dates(B,changes)
    head(L,R,B+67,15.65)
    export('Figure_S5' if changes else 'Figure_8',50 if changes else 75)
if __name__=='__main__':
    human_figure()
    comparison()

