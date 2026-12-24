
"""Redraw Figures 3 to 6 from the supplied aggregate CSV files."""
from pathlib import Path
import csv
import hashlib
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.font_manager import fontManager, FontProperties
from matplotlib.textpath import TextPath, TextToPath
font = 'Arial' if any(f.name == 'Arial' for f in fontManager.ttflist) else 'DejaVu Sans'
mpl.rcParams.update({
    'font.family':font, 'pdf.fonttype':42, 'ps.fonttype':42, 'svg.fonttype':'none',
    'text.usetex':False, 'axes.unicode_minus':False, 'savefig.bbox':None,
    'savefig.pad_inches':0, 'svg.hashsalt':'sq1sq3-v19', 'savefig.facecolor':'white',
    'figure.facecolor':'white', 'text.color':'#1C292F', 'lines.solid_capstyle':'butt',
    'pdf.use14corefonts':False
})
root=Path(__file__).resolve().parent
out=root/'figures'
out.mkdir(exist_ok=True)
def read(name,pin):
    p=root/'data'/name
    if hashlib.sha256(p.read_bytes()).hexdigest()!=pin:
        raise ValueError('Unexpected input '+name)
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
stats=read('Distributions.csv','2cc6bd669053a0c64abf2607d50287812b963d869b6c1c923124e6eb09d4bc14')
scores=read('Agreement.csv','012450443e70f71402d5aeadc79bbd284af03f530959c5254759bfa2f9111e9d')
byyear={(s['measure'],s['model'],s['condition'],int(s['year'])):s for s in stats}
effects={(s['measure'],s['model'],s['metric']):s for s in scores}
assert len(stats)==len(byyear)==75 and len(effects)==len(scores)==20
assert all(int(s['n_participants'])==1253 and int(s['runs'])==(1 if s['model']=='Human survey' else 3) for s in stats)
names=['16-item index','Somatization','Sleep difficulties','Depressive symptoms','Hostility']
sources=['Human survey','Qwen','Ministral']
years=[2005,2007,2009]
labs=['Human survey','Qwen 3.8','Ministral 3']
edge=['#404040','#116B9E','#B7462E']
fill=['white', '#D5D5D5', '#D5D5D5']
dark=['#181818','#004F80','#922B19']
ink='#181818'
thin='#D3D3D3'
shape=['D','o','s']
def mark(x,y,k,size=6,z=7):
    a.plot([x],[y],marker=shape[k],ms=size,ls='none',mew=1.45,
           markerfacecolor=edge[k],markeredgecolor=edge[k],zorder=z)
def fmt(x):
    return f'{x:g}'.replace('-',chr(8722))
def create(w,h):
    global fig,a,ht,W
    W,ht=w,h
    fig=plt.figure(figsize=(W/72,ht/72),dpi=144,layout=None)
    a=fig.add_axes([0,0,1,1])
    a.set(xlim=(0,W),ylim=(ht,0))
    a.set_axis_off()
def tx(x,y,s,size=13,align='center',strong=False,c=ink,style='normal'):
    a.text(x,y,s,fontsize=size,ha=align,va='center',color=c,
           weight='bold' if strong else 'normal',zorder=9,fontstyle=style)
def ln(x1,y1,x2,y2,c=thin,lw=.8,z=1,ls='-'):
    a.plot([x1,x2],[y1,y2],linewidth=lw,color=c,zorder=z,ls=ls,clip_on=False)
def rect(x,y,w,h,fc,ec='none',lw=0,z=3):
    a.add_patch(Rectangle((x,y),w,h,lw=lw,facecolor=fc,edgecolor=ec,zorder=z))
def panel(x,y,letter,descriptor,size=15):
    tx(x,y,'('+letter.lower()+') '+descriptor,size,strong=True)
def scale(l,r,lo,hi):
    return lambda v:l+(r-l)*(v-lo)/(hi-lo)
def axis(l,r,y,f,ticks,format_tick=fmt,sz=12.3):
    ln(l,y,r,y,'#777777',.90)
    for x in ticks:
        ln(f(x),y,f(x),y+4,'#777777',.85)
        tx(f(x),y+14.2,format_tick(x),sz)
def end(nm):
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    checks=[]
    for t in a.texts:
        bb=t.get_window_extent(renderer).transformed(fig.dpi_scale_trans.inverted())
        bb=[v*72 for v in bb.extents]
        if min(bb)<-.05 or bb[2]>W+.05 or bb[3]>ht+.05:
            raise ValueError(('outside',t.get_text(),bb))
        for old,lab in checks:
            if all(min(old[i+2],bb[i+2])-max(old[i],bb[i])>.6 for i in range(2)):
                raise ValueError(('overlap',t.get_text(),lab))
        checks.append((bb,t.get_text()))
    fig.savefig(out/(nm+'.pdf'),metadata={'Creator':'Matplotlib','Title':nm.replace('_',' '),'CreationDate':None})
    fig.savefig(out/(nm+'.png'),dpi=400)
    fig.savefig(out/(nm+'.svg'),metadata={'Date':None})
    print(nm,len(checks),'labels',W,ht)
    plt.close(fig)




conditions=['Current','History']
tint=['#CCCFD1','#5DAAD0','#E28A6A']
fg='#1C2428'
short=['16-item index','Somatization','Sleep\ndifficulties','Depressive\nsymptoms','Hostility']
l,r=52,676
xs=[l+(r-l)*(i+.5)/5 for i in range(5)]
def labels(bottom):
    for i,(xx,s) in enumerate(zip(xs,short)):
        for t,line in enumerate(s.split('\n')):
            tx(xx,bottom+20+16.8*t,line,14.4,'center',i==0)
def yaxis(f,series,zero=False):
    y1,y2=f(series[0]),f(series[-1])
    ln(l,y2,l,y1,'#7D888E',.88)
    for tick in series:
        yy=f(tick)
        ln(l-3,yy,l,yy,'#7D888E',.88)
        tx(l-9.3,yy,fmt(tick),13.45,'right')
        if zero:
            if tick==0:ln(l,yy,r,yy,'#A4B0B5',.88,0,(0,(3.4,3.5)))
        elif tick!=series[0] and tick!=series[-1]:
            ln(l,yy,r,yy,'#DCE2E4',.65,0,(0,(1.6,3.7)))
    ln(l,y1,r,y1,'#89949A',.87,3)
def squarekey(x,y,k,c=1,w=10.7):
    rect(x-w/2,y-w/2,w,w,tint[k] if c else 'white',edge[k],1.12,5)
def sample(x,y,k,compare):
    if k==0 or not compare:squarekey(x,y,k,1)
    else:rect(x-5.2,y-5.2,10.4,10.4,edge[k],edge[k],.68,5)
def condition_key(x,y,c):
    for k in (1,2):squarekey(x+(k-1.5)*11.5,y,k,c,8.4)
def bardesc(compare):
    x,y=63,47
    rect(x,y,115,83 if compare else 46,'white','#B8C0C3',.72,4)
    for i,label in enumerate(labs[1:]+(conditions if compare else [])):
        yy=y+12+(19.1*i)+2.35*(i>1) if compare else y+13.3+i*19.5
        if i<2:sample(x+16.5,yy,i+1,compare)
        else:condition_key(x+16.5,yy,3-i)
        tx(x+32,yy,label,13.6,'left',style='normal' if i<2 else 'italic')
def boxdesc(y,compare):
    for i,(x,label)in enumerate(zip(([141,283,393,514,614] if compare else [278,425,553]),labs+(conditions if compare else []))):
        if i<=2:sample(x,y,i,compare)
        else:condition_key(x-3,y,4-i)
        tx(x+12,y,label,13.6,'left',style='normal' if i<=2 else 'italic')
def vert_box(row,x,f,k,c,w):
    p0,q1,med,q3,p1=[float(row[p])for p in ['p05','q25','median','q75','p95']]
    assert -1<=p0<=q1<=med<=q3<=p1<=1
    if p1>p0:
        ln(x,f(p0),x,f(p1),edge[k],1.08,2)
        for p in [p0,p1]:
            ln(x-w*.30,f(p),x+w*.30,f(p),edge[k],1.12,3)
    if q3>q1:rect(x-w/2,f(q3),w,f(q1)-f(q3),tint[k] if k==0 or not c else 'white',edge[k],1.14,4)
    ln(x-w/2-.5,f(med),x+w/2+.5,f(med),dark[k],1.98,5)
def boxes(compare):
    create(685,547 if compare else 800)
    seen=set()
    spec=([(0,1,-41),(1,0,-18),(1,1,-.5),(2,0,22.5),(2,1,40)] if compare else [(0,1,-27),(1,0,0),(2,0,27)])
    for j,yr in enumerate(years[1:] if compare else years):
        y=17+253*j
        tx(29,y,'('+chr(97+j)+') '+str(yr),15.8,'left',True)
        if not j:boxdesc(y,compare)
        bottom=y+222
        f=scale(bottom,y+31,-1,1)
        yaxis(f,[-1,0,1],True)
        for i,m in enumerate(names):
            for k,c,dx in spec:
                key=(m,sources[k],conditions[c] if k else 'Observed',yr)
                vert_box(byyear[key],xs[i]+dx,f,k,c,11.8 if compare else 16.0)
                seen.add(key)
        if j==(1 if compare else 2):labels(bottom)
    assert len(seen)==(50 if compare else 45)
    a.text(10,270 if compare else 396.5,'Deviation from each person’s three-wave mean',fontsize=14.5,rotation=90,ha='center',va='center',color=ink)
    end('Figure_5' if compare else 'Figure_3')
def bars(compare):
    later=read('../../../Tables/Table_S6a_Later_Waves.csv','48ac7bd0590f859b670adfb39ecb6c20d0275bea03b6eb85dcfe23437aed5058')
    create(685,660)
    seen=set()
    spec=([(1,0,-32.8),(1,1,-13.5),(2,0,13.5),(2,1,32.8)] if compare else [(1,0,-15),(2,0,15)])
    bar_width=13.8 if compare else 19
    for j,(metric,title,hi,ticks)in enumerate([('mae','(a) MAE',.50,[0,.1,.2,.3,.4,.5]),('agreement_pct','(b) Agreement (%)',60,[0,15,30,45,60])]):
        head=15+318*j
        tx(29,head,title,15.8,'left',True)
        bottom=head+273
        f=scale(bottom,head+27,0,hi)
        yaxis(f,ticks)
        for i,m in enumerate(names):
            for k,c,dx in spec:
                x=xs[i]+dx
                rec=next(z for z in later if z['measure']==m and z['model']==sources[k] and z['waves']=='2007 and 2009')
                lo,v,up=[float(rec[metric+'_'+conditions[c].lower()+p]) for p in ('_low','','_high')]
                assert 0<lo<=v<=up<hi
                if j==0 and x-bar_width/2<=178:assert f(up)>=143
                rect(x-bar_width/2,f(v),bar_width,bottom-f(v),tint[k] if not c else 'white',edge[k],1.15,3)
                ln(x,f(up),x,f(lo),fg,1.10,5)
                for t in [lo,up]:ln(x-3.7,f(t),x+3.7,f(t),fg,1.10,5)
                seen.add((m,k,c,metric))
        if not j:bardesc(compare)
        else:labels(bottom)
    assert len(seen)==(40 if compare else 20)
    end('Figure_6' if compare else 'Figure_4')

def fig4():
    create(685,505)
    bw=30.0
    count=0
    for j,(metric,title,hi,ticks)in enumerate([('mae','(a) MAE',.50,[0,.1,.2,.3,.4,.5]),('agreement_pct','(b) Agreement (%)',60,[0,15,30,45,60])]):
        head=14+239*j
        tx(29,head,title,15.8,'left',True)
        bottom=head+201
        f=scale(bottom,head+24,0,hi)
        yaxis(f,ticks)
        for i,m in enumerate(names):
            for k,dx in [(1,-19),(2,19)]:
                x=xs[i]+dx
                rec=effects[m,sources[k],metric]
                lo,v,up=[float(rec['Current'+p]) for p in ('_low','','_high')]
                assert 0<lo<=v<=up<hi
                if j==0 and x-bw/2<=178:assert f(up)>=100
                rect(x-bw/2,f(v),bw,bottom-f(v),tint[k],edge[k],1.3,3)
                ln(x,f(up),x,f(lo),fg,1.12,5)
                for u in [lo,up]:ln(x-4.8,f(u),x+4.8,f(u),fg,1.12,5)
                count+=1
        if not j:
            rect(63,43,105,44,'white','#B8C0C3',.72,4)
            for k in [1,2]:
                yy=55.8+(k-1)*18.4
                rect(73.5,yy-5.15,10.3,10.3,tint[k],edge[k],1.3,5)
                tx(94,yy,labs[k],13.6,'left')
        else:labels(bottom)
    assert count==20
    end('Figure_4')

