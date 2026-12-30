"""Resolve the single different delivery with a separate directed Decimal evaluation."""
from pathlib import Path
import csv,json,hashlib,struct,sys
from decimal import Decimal as D,localcontext
from math import isqrt
from bisect import bisect_left
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
from checkpanel import panel
def need(ok):
    if not ok:raise ValueError('changed-word check')
def lift(word):
    v=word&32767
    need(v<=0x3f80)
    return (-1 if word&32768 else 1)*(v if v<128 else (128+v%128)<<(v//128-1))
def main():
    a=list(csv.DictReader((B/'balanced/ledger.csv').open()))
    pairs=[(u,v) for u,v in zip(a[2::8],a[6::8],strict=True)if u['words']!=v['words']]
    need(len(pairs)==1);u,v=pairs[0]
    need((u['method'],v['method'])==('fixed','joint'))
    idx=int(u['stream']);q=int(u['q'])
    fam,no,m,rows,queries=next(t for j,t in enumerate(panel(json.loads((B/'balance_seed.json').read_text())['seed'])) if j==idx)
    raw=hashlib.sha256(b''.join(struct.pack('<5h',*x) for x in rows)).hexdigest()
    need(raw==u['raw']==v['raw'] and q==queries[int(u['query_number'])%4])
    # Correctly rounded exp at 176 decimal significant figures for |x|<=4.
    # Round to the 10^160 grid. One unit outward on either side more than covers both errors.
    d=0;n=[0]*4;ec=[0]*4
    with localcontext() as c:
        c.prec=176
        w={k:int((D(k*q)/512).exp().scaleb(160).to_integral_value())for k in {r[0]for r in rows}}
    for k,*vs in rows:
        d+=w[k]
        for j,t in enumerate(vs):n[j]+=w[k]*t;ec[j]+=abs(t)
    dl=d-len(rows);dh=d+len(rows);need(dl>0)
    lattice=[lift(i) for i in range(0x3f81)]
    nearest=[]
    for t,s in zip(n,ec):
        if t==0 and s==0:nearest.append(0);continue
        lo=(abs(t)-s)<<126;hi=(abs(t)+s)<<126
        i=bisect_left(lattice,max(0,(abs(t)<<126)//d))
        i=min(range(max(0,i-1),min(i+2,len(lattice))),key=lambda j:abs(lattice[j]*d-(abs(t)<<126)))
        need(i>0 and 2*lo>(lattice[i-1]+lattice[i])*dh and (i==len(lattice)-1 or 2*hi<(lattice[i+1]+lattice[i])*dl))
        nearest.append(i+(32768 if t<0 else 0))
    def bounds(z):
        a=b=r=s=0
        for j,k in enumerate(z):
            x=lift(k)
            err=abs((n[j]<<126)-d*x);e=(ec[j]<<126)+len(rows)*abs(x)
            a+=max(err-e,0)**2;b+=(err+e)**2
            r+=(max(0,abs(n[j])-ec[j])<<126)**2;s+=((abs(n[j])+ec[j])<<126)**2
        need(100*b<=r)
        return [isqrt((a*10**30)//s),isqrt((b*10**30)//r)+1]
    return dict(panel='balanced',stream=idx,query=int(u['query_number']),q=q,family=fam,raw=raw,degree=v['degrees'],
      fixed=u['words'],joint=v['words'],nearest=' '.join('%04x'%i for i in nearest),
      fractions_in_1e_minus15={x['method']:bounds([int(w,16)for w in x['words'].split()])for x in (u,v)})
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))

