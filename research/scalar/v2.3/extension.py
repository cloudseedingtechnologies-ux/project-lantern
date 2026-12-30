"""Post hoc analytic certificate for the difference family and sparse accounting."""
from fractions import Fraction as F
from collections import Counter, defaultdict
from math import comb
from pathlib import Path
import csv,json,struct,sys
ROOT=Path(__file__).resolve().parent
def check(b):
    if not b:raise ValueError("extension check")
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
def run():
    # t = |(r-1)/(r+1)| >= 1/1025 from exp(|q|/512) >= 1+1/512.
    k=1025**11
    d=F(55,2**128);eta=(k+1)*d/(1-d)
    b=(2*eta+(1+eta)/256+F(128*k,2**133))/(1-eta)
    check(eta<1 and b<F(1,200))
    raw=(ROOT/'results/fresh.raw').read_bytes()
    built=[x for x in read(ROOT/'results/trees.csv') if x['panel']=='fresh']
    led=read(ROOT/'results/ledger.csv')
    orders=Counter();missing=0
    for i,a in enumerate(built):
        if a['family']!='difference':continue
        groups=defaultdict(list)
        for h,*v in struct.iter_unpack('<5h',raw[20480*i:20480*(i+1)]):groups[h].append(tuple(v))
        p=len(groups)-1;lo=min(groups);v=groups[max(groups)][0]
        check(1<=p<=11 and any(v))
        for j in range(p+1):
            check(len(groups[lo+j])==comb(p,j)*(1<<(11-p)) and
                  set(groups[lo+j])=={tuple(x*(-1)**(p-j)for x in v)})
        members=[x for x in led if x['panel']=='fresh' and x['name']==a['name'] and x['method']=='P']
        check(len(members)==4)
        for x in members:
            check(1<=abs(int(x['q']))<=16 and x['stage']=='detail' and x['yes']=='1')
            orders[p]+=1
            missing+=x['condition']=='outside_or_unknown'
    check(sum(orders.values())==32 and missing==4)
    s=read(ROOT/'sparse.csv')
    idx={(x['panel'],x['raw'],x['name'],x['q'],x['method']):x for x in led}
    out={}
    check(len(s)==len(set((x['panel'],x['name'],x['q']) for x in s))==1152)
    for panel in ('primary','stress','confirm','fresh','all'):
        a=[x for x in s if x['panel']==panel or panel=='all']
        g=[idx[x['panel'],x['raw'],x['name'],x['q'],'G']for x in a]
        t={'kept_G':sum(x['words']==y['words'] and bool(y['words']) for x,y in zip(a,g)),
            'max_upper':max(float(x['upper']) for x in a),'actions':dict(Counter(x['action'] for x in a)),
            'yes':sum(bool(x['words']) for x in a)}
        check(t['kept_G']==sum(bool(x['words']) for x in g))
        for field in ('credits','gates','visits','div','changed','P_delta'):
            u=[int(x[field]) for x in a];t[field]=[sum(u),max(u)]
        out[panel]=t
    print(json.dumps(dict(orders=dict(orders),outside_initial_condition=missing,bound=str(b),sparse=out),sort_keys=True,indent=2))
if __name__=='__main__':run()
