from collections import defaultdict
from math import log2

def inspect(seq,p):
    if not seq:return
    order=sum(seq)
    W=len(p)
    if max(map(abs,p))>3000:return
    l1=sum(map(abs,p))
    peak=max(map(abs,p))
    bits=sum(f[i] for i in seq)
    if order%2 and l1<=1800:
        case='mass', l1//200
        good[case].append((bits,seq,W,peak,l1))
    if W<=891 and peak<=120:
        case='tie', W%2,peak//10
        good[case].append((bits,seq,W,peak,l1))
    if W<=257 and peak<=800:
        case='thin', W%2, peak//100
        good[case].append((bits,seq,W,peak,l1))

def tree(seq,p):
    lo=seq[-1] if seq else 34
    for h in range(1,lo+1):
        pad=(0,)*h
        p=tuple(x-y for x,y in zip(pad+p,p+pad))
        if len(p)>891:return
        cur=seq+(h,)
        if len(cur)>=3:inspect(cur,p)
        if not seq and h>=11:tree(cur,p)
        if len(seq)==1 and h>=seq[0]*.45 and h<=seq[0]*.75: tree(cur,p)
        if len(seq)==2 and h>=seq[0]*.24 and h<=seq[0]*.50: tree(cur,p)
        if len(seq)==3 and h<=seq[0]*.25 and len(p)<=257:tree(cur,p)
        if len(seq)==4 and h<=seq[0]*.12 and len(p)<=257:tree(cur,p)

f=[sum(9-log2(h) for h in range(1,i+1)) for i in range(36)]
good=defaultdict(list)
tree((),(1,))
for key,vals in sorted(good.items()):print(key,max(vals))
