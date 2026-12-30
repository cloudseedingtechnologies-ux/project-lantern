"""Optional diagnostic, no storage device, no production speed claim."""
from experiment import *
import statistics as st,platform
modes={'carbon':0,'same_hook':2,'ratio_only':0,'scout_carbon':4,'scout_slack':6,'block_only':7,'scout_block':8}
order=list(modes)
rows=list(csv.DictReader((dest/'archive.csv').open()))
expected={(r['sample'],float(r['tau']),r['policy']):int(r['bytes']) for r in rows}
times=[]
os.chdir('vendor')
rng=np.random.default_rng(140052)
for label,k,x,q in samples():
    k,x,q=map(np.ascontiguousarray,(k,x,q))
    pk=lib.seal(len(k),ptr(k),ptr(x));ck(pk,label)
    try:
        for tau in [.05,.1,.15]:
            for rep in range(-2,13):
                for mode in rng.permutation(order):
                    t=lib.timed(pk,len(q),ptr(q),tau,.78 if mode in ('carbon','same_hook') else 1/(1+tau),modes[mode],expected[label,tau,'carbon' if mode=='same_hook' else mode])
                    ck(t>0,(mode,t))
                    if rep>=0:times.append(dict(sample=label,tau=tau,rep=rep,mode=mode,ns=t))
    finally:lib.release(pk)
os.chdir('..')
put('timing.csv',times)
for mode in order:
    keys=sorted(set((r['sample'],r['tau']) for r in times))
    med=[st.median(r['ns'] for r in times if r['mode']==mode and (r['sample'],r['tau'])==key) for key in keys]
    print(mode,'sum of 54 medians in microseconds',sum(med)/1000)
