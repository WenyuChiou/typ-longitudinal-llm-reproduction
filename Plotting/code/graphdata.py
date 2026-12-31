"""Read the published aggregates locally. No participant data or network required."""
from pathlib import Path
import csv
from functools import lru_cache
BASE = Path(__file__).resolve().parent
T = BASE/'figures'
T.mkdir(exist_ok=True)
@lru_cache(None)
def read_csv(p):
 with p.open(encoding='utf-8-sig', newline='')as f:
  return list(csv.DictReader(f))
def csvname(s):
 return read_csv(BASE/'data'/s)
def rows(prefix):
 target, = (BASE.parents[1]/'Tables').glob('Table_'+prefix+'*.csv')
 return read_csv(target)
def qdict(rows,col):
 return list(dict.fromkeys(r[col] for r in rows))

import statistics as stats
models=['Qwen','Ministral']
labels=['16-item index','Somatization','Sleep difficulties','Depressive symptoms','Hostility']
years=['2005','2007','2009']
cond=['Current','History']
def un(rows,**k):
 r=[x for x in rows if all(x[a]==v for a,v in k.items())];assert len(r)==1, (k,len(r));return r[0]
def triple(v,id='estimate',low='ci_low',high='ci_high'):
 y,l,h=[float(v[t]) for t in (id,low,high)]
 assert l<=y<=h
 return y,l,h
def get(f,label,model,c,y,k):
 if f==4:
  if k==0:return triple(un(rows('S6_'),group='Overall',model=model,condition='current',metric='mae_'+y,construct=label))
  return triple(un(rows('S4_'),model=model,condition='Current',wave=y,construct=label),'agreement_pct')
 r=un(rows('S6a_'),measure=label,model=model,waves=y)
 q=('mae_' if k==0 else 'agreement_pct_')+c.lower()
 return triple(r,q,q+'_low',q+'_high')
def sex(label,model,c,y,scale='centered',metric='female_minus_male'):
 return triple(un(rows('S7_'),construct=label,source=model,condition=c,metric=metric,scale=scale,wave=y))
def box(l,m,c,y):
 r=un(ds,measure=l,model=m,condition=c,year=y)
 vals=[float(r[k]) for k in ['p05','q25','median','q75','p95']]
 assert vals==sorted(vals)
 return vals
ds=csvname('Distributions.csv')
ss=csvname('Survey_by_sex.csv')
def check():
 assert qdict(ds,'model')==['Human survey',*models]
 figcounts=[0]*6
 for l in labels:
  for y in years:
   for m,c in [('Human survey','Observed'),*[(m,c)for m in models for c in cond]]:
    vv=box(l,m,c,y)
    if c!='History':figcounts[0]+=1
    if y!='2005':
     rr=un(rows('S8b_'),measure=l,source=m,condition=c,year=y)
     assert max(abs(vv[i]-float(rr[k]))for i,k in enumerate(['p05','q25','median','q75','p95']))<1e-10
     figcounts[2]+=1
   a=[triple(un(ss,measure=l,sex=sex0,year=y))[0]for sex0 in ('female','male')]
   diff=sex(l,'Human survey','observed',y)[0];assert abs(a[0]-a[1]-diff)<1e-8;figcounts[4]+=3
   for m in models:
    for k in range(2):
     cur=get(4,l,m,'Current',y,k)
     if y!='2005':assert max(abs(b-d)for b,d in zip(get(6,l,m,'Current',y,k),cur))<1e-7
     figcounts[1]+=1
    figcounts[5]+=1
    for c in cond:
     se=sex(l,m,c.lower(),y)[0]-diff
     assert abs(se-sex(l,m,c.lower(),y,metric='model_minus_human_contrast')[0])<1e-7
     figcounts[5]+=1
     if y!='2005':
      for k in range(2):
       h=get(6,l,m,c,y,k)
       if c=='History':
        rep=stats.mean(float(r['agreement_pct' if k else 'mae'])for r in rows('S11b_') if r['model']==m and r['year']==y and r['measure']==l)
        assert abs(h[0]-rep)<1e-7
       figcounts[3]+=1
 for l in labels:
  for m,c in [('Human survey','observed'),*[(m,c.lower())for m in models for c in cond]]:
   r=[sex(l,m,c,y,scale='original')[0] for y in years]
   assert all(abs(v-stats.mean(r)-sex(l,m,c,y)[0])<1e-7 for v,y in zip(r,years))
  for m in models:
   for c in cond:
    for k in range(2):
     assert abs(stats.mean([get(6,l,m,c,y,k)[0]for y in years[1:]])-get(6,l,m,c,'2007 and 2009',k)[0])<1e-7
 print('checked',figcounts)
 return figcounts
if __name__=='__main__':check()
