"""Additional outward inclusion test. No assumption of correct rounding in the producer."""
import csv,json,runpy,sys,collections
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
import engine as E
s=runpy.run_path(str(R/'ref/second.py'))
stats=collections.Counter()
for panel,name,uid,raw,order in E.inputs():
    gs=s['groups'](raw)
    pp=[(m,E.pack(raw,m)) for m in E.methods]
    for q in order:
        a=b=0;lo=[0]*4;hi=[0]*4
        for k,c,t in gs:
            l,h=s['weight'](128*abs(q)+q*k)
            a+=l*c;b+=h*c
            for i,v in enumerate(t):
                lo[i]+=min(l*v,h*v);hi[i]+=max(l*v,h*v)
        E.need(0<a<=b,'mass')
        for m,p in pp:
            x,f,mask=E.box(p,m,q)
            stats[m+' F'+str(f)]+=1
            for i,z in enumerate(x):
                E.need(((lo[i]<<f)>=max(a*(z-2),b*(z-2))) and
                       ((hi[i]<<f)<=min(a*(z+2),b*(z+2))),(name,q,m,i,z))
                E.need(bool(mask>>i&1)==all(t[i]==0 for _,_,t in gs),'mask')
                stats['coordinate_bounds']+=1
            stats['vectors']+=1
E.need(stats['vectors']==6144,'coverage')
print(json.dumps(stats,sort_keys=True,indent=2))
