"""Make de-identified summaries for the personal-mean comparisons.
Use with the matching score panel and study modules provided under Code.
"""
import sys,csv,io,json
from pathlib import Path
import numpy as np
import reproduce as core,bin_deviations,later_waves,audit_above_mean
def csvout(f,rows):
    assert rows
    with Path(f).open('w',encoding='utf8',newline='')as h:
        w=csv.DictWriter(h,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def incsv(p):
    with open(p,encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def trio(values):
    return [float(values[0]),*list(np.quantile(values[1:],[.025,.975]))]
def summaries(p,out):
    core.validate(p)
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    years=[2005,2007,2009]
    hl='Human survey'
    g=[p['sex']==lab for lab in ['Female','Male']]
    wf,wm=[core.weights(p['strata'][k],stream)for k,stream in zip(g,np.random.SeedSequence(core.SEED).spawn(2))]
    w=core.weights(p['strata'])
    ds,sp,sg,rz,rt,mins,add=[],[],[],[],[],[],[]
    for name,ipos in core.ITEMS.items():
        h,models=core.scores(p,ipos)
        hh=core.center(h)[:,None,:]
        sources=[(hl,'observed',h[:,None,:])]+[(k,cond,models[k][cond])for k in core.MODELS for cond in core.CONDITIONS]
        for k,cond,raw in sources:
            dev=core.center(raw)
            cc=cond.capitalize()
            if name=='16-item index':
                mins.append(dict(source=k,condition=cond,minimum_count=int((raw==0).sum()),total_observations=raw.size,percent_at_minimum=round(100*np.mean(raw==0),1)))
            for j,y in enumerate(years):
                v=dev[...,j];sd=v.std(ddof=1);eq=(v==0).mean()*100
                a,b,c,d,f=np.quantile(v,[.05,.25,.5,.75,.95])
                ds.append(dict(measure=name,model=k,condition=cc,year=y,n_participants=len(h),runs=v.shape[1],p05=a,q25=b,median=c,q75=d,p95=f,sd=sd,zero_pct=eq))
                if cc!='History':
                    val,lo,hi=trio(w@v.mean(axis=1))
                    sp.append(dict(measure=name,source=k,year=y,n=len(h),runs=v.shape[1],estimate=val,ci_low=lo,ci_high=hi,sd=sd,zero_pct=eq))
            if k!=hl:
                for i in range(3):
                    for j,y in enumerate(years):
                        if cond=='current':
                            cur=(dev[:,i,j],hh[:,0,j])
                            rt.append(dict(measure=name,model=k,condition=cc,run=i+1,year=y,n_participants=len(h),mae=np.mean(np.abs(cur[0]-cur[1])),agreement_pct=100*np.mean(np.sign(cur[0])==np.sign(cur[1]))))
                    sel=dev[:,i,1:];truth=hh[:,0,1:]
                    add.append(dict(measure=name,model=k,condition=cc,run=i+1,waves='2007 and 2009',pairs=sel.size,mae=float(np.abs(sel-truth).mean()),agreement_pct=float((np.sign(sel)==np.sign(truth)).mean()*100)))
        for metric in ['original','centered','change']:
            periods=['2005-2007','2007-2009']if metric=='change'else years
            for k,cond,raw in sources:
                x={'original':raw,'centered':core.center(raw),'change':np.diff(raw,axis=-1)}[metric].mean(axis=1)
                f=wf@x[g[0]];b=wm@x[g[1]];diff=f-b
                if k==hl:truth=diff
                for j,period in enumerate(periods):
                    rec=dict(outcome=name,metric=metric,period=period,source=k,condition=cond)
                    for a,v in [('female',f),('male',b),('contrast',diff),('error',diff-truth)]:
                        rec[a+'_estimate'],rec[a+'_lo'],rec[a+'_hi']=trio(v[:,j])if a!='error'or k!=hl else ('','','')
                    sg.append(rec)
                if k!=hl:
                    for i in range(3):
                        dr={'original':raw,'centered':core.center(raw),'change':np.diff(raw,axis=-1)}[metric][:,i,:]
                        fa=dr[g[0]].mean(axis=0);ma=dr[g[1]].mean(axis=0)
                        for j,period in enumerate(periods):
                            rz.append(dict(outcome=name,metric=metric,period=period,source=k,condition=cond,run=i+1,female=fa[j],male=ma[j],contrast=fa[j]-ma[j],error=fa[j]-ma[j]-truth[0,j]))
    assert (len(ds),len(sp),len(sg),len(rz),len(rt),len(add))==(75,45,200,480,90,60)
    for n,rows in [('Distributions',ds),('Table_S8_Current_Distributions',sp),('Observed_simulated',sg),('SQ3_By_run',rz),('Current_by_wave_and_run',rt),('Minimum_scores',mins),('Table_S6a_Later_Waves',later_waves.estimates(p)),('Table_S6b_Later_Waves_by_Run',add)]:
        csvout(out/(n+'.csv'),rows)
    (out/'binned.json').write_text(json.dumps(bin_deviations.make_cells(p)),encoding='utf-8')
if __name__=='__main__':
    with np.load(sys.argv[1],allow_pickle=False)as p:summaries(p,Path(sys.argv[2]))
