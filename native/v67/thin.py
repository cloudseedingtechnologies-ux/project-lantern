"""Secondary screen, same panel. Six depth-1 by depth-1 coefficients only."""
from replay67 import *
def thin():
    ledger=[];secs=[];sizes={0:0,2:6,3:24}
    for label,k,v,q in samples():
        hk,hv=[np.vstack((a[:4],a[516:])) for a in (k,v)]
        refs=ground(k,v,q)
        for method in [1,4,5]:
            start=time.perf_counter()
            buf=build(k[4:516],v[4:516],method)
            ms=(time.perf_counter()-start)*1000
            st=CrossStore(pread(buf)[0])
            B=sizes[st.width]
            check(B=={1:0,4:6,5:24}[method])
            secs.append(dict(label=label,bytes=B,ms=round(ms,3)))
            wt=list(weights(np.vstack((hk,st.k)),q))
            table=bounds(st,wt,len(hk),'thin')
            inspect_encoding(buf,v[4:516],wt,len(hk),'multi',table)
            for pct in (5,10,15):
                fn,touched,calls=pread(buf)
                t=Fraction(pct,100)
                ans,s,stage,adj=route67(CrossStore(fn),hv,wt,table,t)
                worst=exact_err(ans,refs,t)
                ledger.append(dict(label=label,bytes=B,pct=pct,blocks=len(touched),requests=len(calls),
                    stage=stage,adjustments=adj,max_rel=round(worst,11)))
        print(label,flush=True)
    save_csv('thin.csv',ledger);save_csv('thin_timing.csv',secs)
    for b in [0,6,24]:
        g=[r for r in ledger if r['bytes']==b]
        print(b,'bytes',sum(x['blocks'] for x in g),sum(x['requests'] for x in g),max(x['max_rel'] for x in g),
              'median ms',np.median([r['ms'] for r in secs if r['bytes']==b]))
if __name__=='__main__':thin()
