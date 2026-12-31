from graphdata import *
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Patch,Rectangle
from matplotlib.lines import Line2D
from matplotlib import colors
from PIL import Image
from pathlib import Path
import math
mpl.rcParams.update({'font.family':'Arial','font.size':10.8,'pdf.fonttype':42,'svg.fonttype':'none','axes.linewidth':.62,'xtick.labelsize':10,'ytick.labelsize':10,'axes.labelsize':11.2,'axes.edgecolor':'#8395A4','text.color':'#182836','axes.labelcolor':'#182836','xtick.color':'#182836','ytick.color':'#182836','legend.frameon':False,'axes.unicode_minus':True})
ink='#1D3040';grey='#606C76';pale='#DBE1E4';fem='#84358D';male='#B85A12'
cc=['#096D9F','#C1492B'];fill=['#6BB0D3','#E38B6C']
nam=['16-item index','Somatization','Sleep\ndifficulties','Depressive\nsymptoms','Hostility']
def legm():return [Patch(facecolor=c,edgecolor=c,label=n)for c,n in zip(cc,('Qwen 3.8','Ministral 3'))]
def legc():return [Patch(facecolor=c,edgecolor=ink,label=n,linewidth=1.2)for c,n in [(ink,'Current'),('white','History')]]
def setup(n,h,left,bottom,top,hs):
 f,a=plt.subplots(n,1,figsize=(8.65,h),dpi=150)
 f.subplots_adjust(left=left,right=.99,top=top,bottom=bottom,hspace=hs)
 return f,a
def axis(a,ymax,ticks,ylabel='',use0=True):
 a.set_xlim(-.50,4.5);a.set_ylim(-ymax if use0 else 0,ymax)
 a.set_yticks(ticks)
 a.spines[['top','right']].set_visible(False)
 a.tick_params(length=2.6,width=.58,color='#8093A4')
 a.set_axisbelow(True);a.grid(axis='y',linestyle=(0,(2,2.5)),lw=.56,color='#C6D3DC')
 a.set_xticks([])
 if ylabel:a.set_ylabel(ylabel,labelpad=6)
 if use0:a.axhline(0,zorder=1,color='#72828D',lw=.8,ls=(0,(3,2)))
def title(a,p,s=''):
 a.text(-.059 if s.isdigit() else -.098,1.057 if s.isdigit() else 1.035,'('+p+')'+('   '+s if s else ''),ha='left',va='bottom',weight='bold',fontsize=12.2,transform=a.transAxes)
def groups(a,years0=None,offset=None,bot=True):
 for j in range(4):a.axvline(j+.5,color='#D3DDE2',zorder=0,lw=.65)
 if years0:
  a.set_xticks([x+z for x in range(5)for z in offset],years0*5)
  a.tick_params(axis='x',labelsize=9.0,pad=3.2,length=2.4)
 if bot:
  for j,s in enumerate(nam):a.annotate(s,(j,0),xycoords=('data','axes fraction'),xytext=(0,-20.5 if years0 else -7.8),textcoords='offset points',va='top',ha='center',fontsize=10.55,linespacing=1.07,weight='bold'if j==0 else 'normal')
def commit(fig,n,leg):
 legend=fig.legend(handles=leg,loc='lower center',ncol=len(leg),bbox_to_anchor=(.516,.013),handlelength=(1.65 if n>6 else 1.03),handletextpad=.54,columnspacing=1.62,fontsize=10.55)
 for t in legend.texts:
  if t.get_text()in cond:t.set_fontstyle('italic')
 fig.canvas.draw()
 for text in [*fig.texts,*(o for a in fig.axes for o in [*a.texts,*a.get_xticklabels(),*a.get_yticklabels(),a.yaxis.label])]:
  if not text.get_text():continue
  b=text.get_window_extent();assert b.x0>=-1.5 and b.x1<=fig.bbox.x1+1 and b.y0>=-1 and b.y1<=fig.bbox.y1+1,(n,text.get_text(),b)
 assert legend.get_window_extent().y1 < min(t.get_window_extent().y0 for t in fig.axes[-1].texts)
 for fmt in ('png','pdf'):fig.savefig(T/f'Figure_{n}.{fmt}',dpi=330,facecolor='white')
 plt.close(fig)
def mkbox(a,x,vals,w,clr,bg):
 l,q,m,r,h=vals
 a.vlines(x,l,h,color=clr,lw=.9,zorder=2)
 a.hlines([l,h],x-w*.29,x+w*.29,color=clr,lw=.85,zorder=2)
 a.add_patch(Rectangle((x-w/2,q),w,r-q,edgecolor=clr,facecolor=bg,linewidth=1.02,zorder=3))
 a.hlines(m,x-w*.5,x+w*.5,lw=1.62,color=clr,zorder=4)
def distribution(n):
 yy=years if n==3 else years[1:]
 f,ax=setup(len(yy),6.65 if n==3 else 5.55,.108,.147 if n==3 else .175,.940 if n==3 else .923,.40 if n==3 else .34)
 for idx,(a,y) in enumerate(zip(ax,yy)):
  title(a,'abc'[idx],y);axis(a,1.0,[-1,-.5,0,.5,1])
  for j,l in enumerate(labels):
   v=box(l,'Human survey','Observed',y)
   if n==3:mkbox(a,j-.249,v,.190,grey,pale)
   else:
    a.add_patch(Rectangle((j-.428,v[1]),.856,v[3]-v[1],fc='#E2E7EA',ec='none',zorder=.86))
    a.hlines(v[2],j-.426,j+.426,color=grey,lw=1.47,zorder=1.6)
   for mi,m in enumerate(models):
    if n==3:mkbox(a,j+mi*.249,box(l,m,'Current',y),.19,cc[mi],fill[mi])
    else:
     for pi,pr in enumerate(cond):mkbox(a,j+(mi-.5)*.443+(pi-.5)*.17,box(l,m,pr,y),.139,cc[mi],fill[mi] if pi==0 else 'white')
  if idx==len(ax)-1:groups(a)
  else:groups(a,bot=False)
 f.text(.012,.55,'Deviation from personal mean',rotation=90,fontsize=11.8,va='center')
 commit(f,n,[Patch(facecolor=pale,edgecolor=grey if n==3 else 'none',label='Human survey'),*legm(),*(legc() if n==5 else [])])
def perf(n):
 yy=years if n==4 else years[1:]
 ofs=[-.295,0,.295] if n==4 else [-.223,.223]
 f,axes=setup(2,5.92,.105,.208,.947,.32)
 for k,a in enumerate(axes):
  axis(a,(.55 if k==0 else 60),[0,.1,.2,.3,.4,.5]if k==0 else [0,15,30,45,60],['MAE (score units)','Category agreement (%)'][k],False)
  title(a,'ab'[k]);groups(a,yy,ofs,k==1)
  for j,l in enumerate(labels):
   for y,off in zip(yy,ofs):
    for i,m in enumerate(models):
     for u,c in enumerate(cond[:1] if n==4 else cond):
      x=j+off+((i-.5)*.115 if n==4 else (i-.5)*.197+(u-.5)*.086)
      est,lo,hi=get(n,l,m,c,y,k)
      assert hi<=a.get_ylim()[1]
      wid=.100 if n==4 else .074
      a.bar(x,est,width=wid,color='white' if u else fill[i],edgecolor=cc[i],linewidth=.9,zorder=2)
      a.errorbar(x,est,yerr=[[est-lo],[hi-est]],fmt='none',capsize=1.65 if n==6 else 2.35,ecolor=ink,elinewidth=.82,capthick=.8,zorder=4)
 commit(f,n,legm()+(legc() if n==6 else []))
def lin(c,marker,style,face,label):
 return Line2D([],[],color=c,marker=marker,ls=style,mfc=face,mec=c,lw=1.28,ms=5,label=label)
def contrast(n):
 f,axes=setup(2,5.76,.114,.209,.931,.35)
 for k,a in enumerate(axes):
  bysex=n==7 and k==0
  axis(a,.162 if bysex else .125,[-.1,0,.1]if bysex else [-.1,-.05,0,.05,.1],'Mean deviation' if bysex else 'Female − male')
  title(a,'ab'[k],(['Human survey by sex','Difference between sexes']if n==7 else ['Qwen 3.8','Ministral 3'])[k])
  groups(a,years,[-.292,0,.292],k==1)
  for j,l in enumerate(labels):
   xx=np.array([j-.292,j,j+.292])
   if n==7:
    for g in range(2 if bysex else 1):
     vals=np.array([triple(un(ss,measure=l,sex=['female','male'][g],year=y)) if bysex else sex(l,'Human survey','observed',y) for y in years])
     ctr,low,high=vals.T
     co=[fem,male][g]if bysex else ink
     a.errorbar(xx+((g-.5)*.083 if bysex else 0),ctr,yerr=[ctr-low,high-ctr],color=co,lw=1.16,elinewidth=.92,marker=('os'[g]if bysex else 'D'),ms=5.35,mec='white',mew=.65,ls='none' if bysex else '-',capsize=2.25,zorder=2)
   else:
    for md,p,col,st,mark,face,size in [('Human survey','observed',ink,'-','D',ink,5.1),(models[k],'history',cc[k],'--','o','white',6.5),(models[k],'current',cc[k],'-','o',cc[k],4.0)]:
     v=[sex(l,md,p,y)[0] for y in years]
     a.plot(xx,v,lw=1.24,ls=st,color=col)
     a.plot(xx,v,marker=mark,ms=size,ls='none',mfc=face,mec=col if face=='white' else 'white',mew=1.18 if face=='white' else .61,zorder=4)
 if n==7:leg=[lin(fem,'o','none',fem,'Female'),lin(male,'s','none',male,'Male'),lin(ink,'D','-',ink,'Female − male')]
 else:leg=[lin(ink,'D','-',ink,'Human survey'),lin(ink,'o','-',ink,'Current'),lin(ink,'o','--','white','History')]
 commit(f,n,leg)
if __name__=='__main__':
 for n in (4,6,3,5,7,8):
  (perf if n in (4,6)else distribution if n in (3,5)else contrast)(n);print('built',n)
