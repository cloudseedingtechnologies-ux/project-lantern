"""Rank each row's pair terms by how many signs it may share.
An exact integer upper bound on four times the squared deficit.
Independent algorithm from local elimination, same box representation."""
from gram import prepare,expand

def ranked(c,g,flip):
    n=len(g)-1
    pos=range(1,n+1)
    linear=[g[0].get(i,0)*flip[i] for i in pos]
    prefix=[]
    for i in pos:
        r=[0]
        for a in sorted((g[i].get(j,0)*flip[i]*flip[j] for j in pos if j!=i),reverse=True):r.append(r[-1]+a)
        prefix.append(r)
    adj=c-sum(r[-1] for r in prefix)//2
    # h is a linear term. Each row earns its best same-sign neighbors.
    # The -sum term in adj is over unordered pairs.
    best=c+sum(r[-1] for r in prefix)//2+abs(sum(linear))
    for k in range(1,n):
        base=adj
        gain=[]
        for h,r in zip(linear,prefix):
            minus=-h+r[n-k-1]
            plus=h+r[k-1]
            base+=minus
            gain.append(plus-minus)
        best=max(best,base+sum(sorted(gain,reverse=True)[:k]))
    return best

def count(pages):
    p=prepare(pages)
    if p[0][1]<sum(abs(h) for x,h in p[1:]):return None
    c,g=expand(p)
    plain=ranked(c,g,[1]*len(g))
    oriented=ranked(c,g,[1]+[1 if g[0].get(i,0)>=0 else -1 for i in range(1,len(g))])
    return min(plain,oriented)
