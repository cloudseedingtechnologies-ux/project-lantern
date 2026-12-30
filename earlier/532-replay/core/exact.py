"""Exact finite fallback for a small unresolved set. Uses arbitrary precision.
Counts state transitions, not CPU time. No partial pass is ever returned."""
from gram import prepare,expand

def exact(rows,cap=16):
    if type(cap) is not int or cap<0:raise ValueError('invalid cap')
    rows=list(rows)
    p=prepare(rows)
    n=len(p)-1
    if n>cap:return dict(verdict='HOLD',reason='cap')
    if p[0][1]<sum(abs(h) for x,h in p[1:]):return dict(verdict='HOLD',reason='negative allowance')
    c,g=expand(p)
    a=[g[0].get(i,0) for i in range(1,n+1)]
    J=[[g[i].get(j,0) for j in range(1,n+1)] for i in range(1,n+1)]
    # Sign bit 0 means lower. Cache field and higher-index interactions.
    field=[a[j]-sum(J[j][j+1:]) for j in range(n)]
    lower=[-sum(J[j][:j])+(2*J[j][j-1] if j else 0) for j in range(n)]
    value=c-sum(a)+sum(sum(J[j][:j]) for j in range(n))
    best=value
    arg=updates=0
    for t in range(1,1<<n):
        j=(t&-t).bit_length()-1
        mask=t^(t>>1)
        d=2 if (mask>>j)&1 else -2
        value+=d*(field[j]+lower[j])
        if value>best:best,arg=value,mask
        row=J[j]
        for i in range(j):
            field[i]+=d*row[i]
        updates+=j
    if updates!=(1<<n)-n-1:raise ArithmeticError('unexpected number of updates')
    # Check the maximizing endpoint assignment in the original coordinates.
    X=[0]*len(p[0][0]);H=i=0
    for l,u,x,h in rows:
        m=l
        if u!=l:
            if arg>>i&1:m=u
            i+=1
        H+=m*h
        for j,v in enumerate(x):X[j]+=m*v
    if H<0 or 4*(sum(v*v for v in X)-H*H)!=best:raise ArithmeticError('bad endpoint witness')
    return dict(verdict='PASS' if best<=0 else 'HOLD',peak=best,endpoint=arg,states=1<<n,updates=updates)
