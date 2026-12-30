"""Check legacy low-plan calls and additional full-size 129-factor stress controls."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mirror import r,check,digest,spec,controls,plan
from narrow import probe
def sweep():
    for name,rows,qs in controls.cases():
        n=len(set(v[:2]for v in rows))
        if 810<=n<=1024:yield name,rows,qs
    # 1024 distinct scores, all 129 factor slots. The extra 1024 tokens
    # are either distributed evenly or concentrated at the positive endpoint.
    ticks=list(dict.fromkeys([*range(-2048,2049,64),*range(64),*((i*253)%4097-2048 for i in range(4097))]))[:1024]
    check(len(set(ticks))==1024,'ticks')
    for flag in (0,1):
        rows=[]
        for i,s in enumerate(ticks):
            x=min(128,max(-128,(s+7)//15));y=s-15*x
            a=-128 if i==0 else 128;b=128 if i==0 else -128
            rows.extend([(x,y,a,b,-a,128 if i&1 else -128)]*(1+1024*(s==2048)if flag else 2))
        yield 'edge_'+str(flag),rows,[(15,1),(-15,-1)]
def run():
    found=[]
    for name,rows,qs in sweep():
        raw=spec.old.pack(rows)
        obj=r.make(raw,len(qs))
        check(obj.route=='Beam','plan')
        for a,b in qs:
            p=len(set(a*t[0]+b*t[1]for t in rows))
            if plan(obj.state.n,p,1+sum(bool(t)for t in obj.state.counts))[0]!=(105,):continue
            z=r.response(obj,a,b);v=probe(obj,a,b,252)
            check(z['plan']==(105,) and v['decision']==z['decision'],'decision')
            check(v['words']==z['words'] and v['risk']==z['uncertain'],('word',name,a,b,v,z))
            if name.startswith('edge_'):check(v['loads']==143,'full ROM')
            found.append(dict(name=name,q=(a,b),wire=digest(raw),prior=z['credits'],alternative=v))
    check(len(found)==22,'coverage')
    return dict(rows=found,old=sum(i['prior']for i in found),new=sum(i['alternative']['credits']for i in found))
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
