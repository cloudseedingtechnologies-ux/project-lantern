"""Offline selecting a compact reserve on the fixed first tick."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lift
import generate as G
A=(1,2,3,4,5,6,7,8,9,10,11,13,14,16,17,19,23)


def poly(steps,origin):
    p=[1]
    for t in steps:
        p=lift.shifts(p,t)
    return [0]*origin+p+[0]*(257-len(p)-origin)


def solve():
    q=1
    w=G.weights(q)
    source=lift.points(q)
    v=G.mass(poly(A,0),w)
    layers,moves=lift.plan(q,source,v,1650)
    rows=[poly(A,0)]+[poly(s,a) for s,a in moves]
    low=[1]*257
    for row in rows:
        low=[x+max(-y,0)for x,y in zip(low,row)]
    signal=G.convolve(*G.SIGNAL[0])

    n=2048-36-sum(low)
    A0=G.mass(low,w)
    center=A0+n*w[128]+36*w[128]
    possible=[]
    for k in range(258-len(signal)):
        local=[max(1,(abs(x)+31)//32)-1 for x in signal]
        n=2048-36-sum(low)-sum(local)
        A0=G.mass(low,w)+G.mass(local,w[k:k+len(signal)])
        center=A0+n*w[128]+36*w[128]
        amount=G.mass(signal,w[k:k+len(signal)])<<126
        wanted=9*amount//10-v//2048
        if A0+n*w[0]+36*w[160]<wanted<A0+n*w[-1]+36*w[96]:
            possible.append((abs(wanted-center),k))
    assert possible
    offset=min(possible)[1]
    return dict(offset=offset,all=len(possible),choices=moves,degree=len(A),extra=layers[-1].bit_length(),n=n)


if __name__=='__main__':
    print(json.dumps(solve(),sort_keys=True,separators=(',',':')))
