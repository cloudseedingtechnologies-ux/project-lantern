"""Independent reciprocal-exponential enclosure and physical cross-check of 32 slots."""
from pathlib import Path
import json,runpy,hashlib,math
R=Path(__file__).resolve().parents[1]
E=R/'audit/extension'
S=runpy.run_path(str(R/'lantern/second.py'))
O=runpy.run_path(str(R/'oracle/oracle.py'))
T=runpy.run_path(str(E/'check.py'))
def need(v,why):
    if not v:raise ValueError(why)
def go():
    data=json.loads((E/'ladder.json').read_bytes())
    receipt=json.loads((E/'certificate.json').read_bytes())
    a=T['setup']()
    n=receipt['row_counts_by_s']
    free=receipt['constant_rows']
    need(sum(n)==2048 and free>=513 and n[0]>=free,'free')
    scale=1<<640
    summary={}
    for q in range(1,17):
        wt=[]
        for s in range(257):
            l,u=S['weight'](q*s)
            p=scale*S['U']
            wt.append((p//u,-(-p//l)))
        cur=scale
        cap=[0]*257
        pairs=data[str(q)]
        k=0
        pol={0:1}
        while cur>=scale>>121:
            need(k<128,'missing')
            left,right=pairs[k%len(pairs)]
            val={}
            for t in left+right:
                need(0<=t<=46,'exponent')
                for j,b in pol.items():
                    val[j+t]=val.get(j+t,0)+b
            # Subtract twice the negative part from the unsigned sum.
            for t in right:
                for j,b in pol.items():val[j+t]-=2*b
            lo=sum(min(wt[i][0]*v,wt[i][1]*v)for i,v in val.items())
            hi=sum(max(wt[i][0]*v,wt[i][1]*v)for i,v in val.items())
            need(0<lo<=hi<cur,'ladder')
            # Smallest budget B with (2B + 1) lo > prior upper.
            limit=(cur+lo)//(2*lo)
            need((2*limit+1)*lo>cur,'nearest')
            for j,b in val.items():cap[j]+=abs(b)*limit
            cur=hi;k+=1
            if k%len(pairs)==0:pol=val
        need(all(c<=128*(r-(free if i==0 else 0))for i,(c,r)in enumerate(zip(cap,n))),'budget')
        need((cur<<136)<256*free*scale,'precision')
        need(k==receipt['positive_queries'][str(q)]['steps'],'steps')
        summary[str(q)]=dict(steps=k,bits_strict=640-cur.bit_length(),degree=max(i for i,c in enumerate(cap) if c))
    total=0
    for q in range(-16,17):
        if not q:continue
        hashes=receipt['positive_queries'][str(abs(q))]['raw_sha256'][str(q)]
        for i,ws in enumerate(receipt['example_words']):
            words=tuple(int(w,16)for w in ws)
            raw=T['physical'](q,words,a)
            need(hashlib.sha256(raw).hexdigest()==hashes[i],'example')
            d=O['decide'](raw,q)
            need(d['words'].split()==ws and d['verdict']==('YES' if i!=2 else 'IMPOSSIBLE'),'primary')
            need(S['check'](S['groups'](raw),q,(d['verdict'],words))==d['verdict'],'secondary')
            total+=1
    need(total==128,'count')
    return dict(reciprocal_bounds=summary,physical_examples_checked_by_both=total)
if __name__=='__main__':print(json.dumps(go(),indent=2,sort_keys=True))
