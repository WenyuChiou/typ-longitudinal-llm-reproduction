"""Tables S6a. Run with the same authorized panel and reproduce.py as Tables S5 and S6."""
import numpy as np
import reproduce as core
def estimates(panel):
    core.validate(panel)
    w = core.weights(panel['strata'])
    rows=[]
    for measure,items in core.ITEMS.items():
        human, models = core.scores(panel,items)
        target=core.center(human)[:,None,:]
        for model,both in models.items():
            assert np.array_equal(both['current'][:,:,0], both['history'][:,:,0])
            err,hit={},{}
            for c,values in both.items():
                dev=core.center(values)
                err[c]=w@np.abs(dev-target).mean(axis=1)
                hit[c]=100*(w@(np.sign(dev)==np.sign(target)).mean(axis=1))
            for label,t in [('2007',[1]),('2009',[2]),('2007 and 2009',[1,2]),('All three waves',[0,1,2])]:
                row=dict(measure=measure,model=model,waves=label,participants=len(human),pairs_per_run=len(t)*len(human))
                for kind,arr in [('mae',err),('agreement_pct',hit)]:
                    current,history=(arr[c][:,t].mean(axis=1)for c in ('current','history'))
                    row[kind+'_current']=current[0]
                    row[kind+'_history']=history[0]
                    for tag,est in [('current',current),('history',history)]:
                        row[kind+'_'+tag+'_low'],row[kind+'_'+tag+'_high']=np.quantile(est[1:],[.025,.975])
                    d,key=(current-history,'mae_reduction')if kind=='mae'else(history-current,'agreement_gain_pp')
                    row[key]=d[0]
                    row[key+'_low'],row[key+'_high']=np.quantile(d[1:],[.025,.975])
                rows.append(row)
    return rows

if __name__=='__main__':
    import sys,csv
    with np.load(sys.argv[1],allow_pickle=False) as p:
        rows=estimates(p)
    with open(sys.argv[2],'x',encoding='utf-8',newline='')as f:
        wr=csv.DictWriter(f,fieldnames=rows[0].keys())
        wr.writeheader()
        wr.writerows(rows)
