"""Synthetic development search. Single-thread integer arithmetic only."""
from bisect import bisect_left
from lens_ref import _increment
from math import log2
from random import Random

S=1<<480
A=_increment()
W=[S]
for _ in range(255):
    W.append((W[-1]*A)>>480)
D=8*sum(W)
TARGET=(D*10)//(11*(1<<126))
def factors(limit):
    poly=[1]
    for _ in range(50):
        ps=[]
        for j in range(1,limit+1):
            p=[x-y for x,y in zip([0]*j+poly,poly+[0]*j)]
            ps.append((sum(map(abs,p)),max(map(abs,p)),j,p))
        _,_,j,poly=min(ps)
        yield j

def basis(facs):
    v=W; poly=[1]
    allp=[(poly,v)]
    for f in facs:
        v=[x-y for x,y in zip(v[f:],v)]
        poly=[x-y for x,y in zip([0]*f+poly,poly+[0]*f)]
        if len(v)<=2: break
        allp.append((poly,v))
    return allp

def correction(values,delta):
    sign=1 if delta>=0 else -1
    d=abs(delta)
    mult=(d//(values[-1]-values[0]))+1
    p=0; q=1
    best=(d,0,0)
    for i,x in enumerate(values):
        t=bisect_left(values,x+d//mult)
        if t==len(values):
            best=min(best,(abs(d-mult*(values[-1]-x)),i,len(values)-1)); break
        best=min(best,(abs(d-mult*(values[t]-x)),i,t))
        if t>i: best=min(best,(abs(d-mult*(values[t-1]-x)),i,t-1))
    return best[1],best[2],sign*mult

def generate(ps,start,index,end):
    p,v=ps[start]
    base=(TARGET+v[index]//2)//v[index]
    delta=TARGET-base*v[index]
    co=[0]*256
    for i,x in enumerate(p):co[i+index]=x*base
    hist=[]
    for j in range(start,end+1):
        p,v=ps[j]
        b,a,m=correction(v,delta)
        prev=co.copy()
        for i,x in enumerate(p):
            co[i+a]+=x*m
            co[i+b]-=x*m
        delta-=m*(v[a]-v[b])
        hist.append((a,b,m))
    return delta,co,hist,prev

if __name__=='__main__':
 for limit in [11,12,13,14]:
    fs=list(factors(limit)); ps=basis(fs)
    end=next(i for i,(_,v) in enumerate(ps) if v[0].bit_length()<204)
    print(limit,end,ps[end][1][0].bit_length())
    mm=99999
    for start in range(15,20):
      for index in range(0,len(ps[start][1]),3):
        delta,co,hist,prev=generate(ps,start,index,end)
        m=max(map(abs,co))
        if m<mm:
            mm=m
            print(start,index,m,max(map(abs,prev)),delta.bit_length()-365,hist[-1])
