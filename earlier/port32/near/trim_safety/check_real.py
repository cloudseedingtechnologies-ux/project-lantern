"""Independent scaled Taylor enclosures and exact terminal checks over test streams.

Input to this offline proof is raw 2,048-row physical data, never a producer label.
The 2^620 Taylor scale and verification-only square widths are offline resources.
"""
import json, struct, sys, math
from collections import Counter
from functools import cache
from pathlib import Path
from hashlib import sha256
from fractions import Fraction
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trim_ref as r
import fixtures, witness, low_marks
from fixtures import build, ROM, QUERIES, raw
import lens_edge
from test_port import nearest_pair
from fixture import old_witness

def hold(t,m):
    if not t: raise ArithmeticError(m)

def sha(data):
    return sha256(data).hexdigest()

B=620
S=1<<B
N=184
# exp(4)<64. Remainder of the Taylor approximation is below 1 scale unit.
hold(64*4**(N+1)*S < math.factorial(N+1),'Taylor bound')

@cache
def exponential(t):
    # Signed Horner evaluation with outward rounding separately at every step.
    hold(abs(t)<=2048,'series argument')
    a=b=S
    for i in range(N,0,-1):
        x,y=sorted([a*t,b*t])
        a=S+x//(512*i)
        b=S-((-y)//(512*i))
    hold(0<a<=b,'Taylor interval')
    return a-1,b+1

def target(data,q):
    # Direct signed dot products over the physical rows.
    lows=[0]*5
    highs=[0]*5
    for k,*v in struct.iter_unpack("<5h",data):
        a,b=exponential(q*k)
        lows[0]+=a
        highs[0]+=b
        for j,x in enumerate(v,1):
            lows[j]+=(a if x>=0 else b)*x
            highs[j]+=(b if x>=0 else a)*x
    L,H=lows[0],highs[0]
    hold(0<L<=H,'mass interval')
    return [(Fraction(a<<126,H if a>=0 else L),Fraction(b<<126,L if b>=0 else H))
            for a,b in zip(lows[1:],highs[1:],strict=True)]

def bf(u):
    hold(0<=u<65536 and (u&32767)<0x7f80,'finite words')
    e,f=divmod(u&32767,128)
    x=f if not e else (128+f)<<(e-1)
    return x if u<32768 else -x

def square(a,b):
    hold(a<=b,'ordered')
    return (0 if a<=0<=b else min(a*a,b*b),max(a*a,b*b))

def margin(corners,words):
    lo=hi=0
    for (a,b),u in zip(corners,words,strict=True):
        v=bf(u)
        l,h=square(a,b)
        e,g=square(a-v,b-v)
        lo+=l-100*g
        hi+=h-100*e
    return lo,hi

def nearest(target,words):
    # A proposal must be physically nearest for this offline exclusion check,
    # though the production distance criterion does not require it.
    for (lo,hi),u in zip(target,words,strict=True):
        v=bf(u)
        if u>=32768:lo,hi,v=-hi,-lo,-v
        p=u&32767
        near=bf(p-1) if p else -1
        far=bf(p+1)
        hold(2*lo>v+near and 2*hi<v+far,'unique nearest')

def examine(data):
    old,p=build(data)
    orig=r._port.layout(data,old,ROM)
    boxes=r.layout(data,p,ROM)
    hold(list(boxes)==list(orig)==list(QUERIES),'addresses')
    hold(r.original(p)==old,'exact inverse')
    c=Counter();details={}
    for q,options in boxes.items():
        hold(orig[q]==options[0],'first box')
        truth=target(data,q)
        votes=[]
        for centers,f,rad,mask in options:
            for j,(lo,hi) in enumerate(truth):
                # For exact masked zero lanes the signs by key are already
                # checked by r.layout. The independent loose box must straddle 0.
                x=centers[j]
                if mask>>j&1:
                    hold(lo<=0<=hi and x==0,'zero lane')
                    truth[j]=(Fraction(0),Fraction(0))
                else:
                    hold(x-rad<=lo*(1<<f)<=hi*(1<<f)<=x+rad,'containment')
                c['coordinate_checks']+=1
            votes.append(r.vote(centers,f,rad,mask))
            c['boxes']+=1
        chosen=next((v for v in votes if v[1]!='HOLD'),votes[-1])
        words,answer=chosen
        lo,hi=margin(truth,words)
        if answer=='YES':hold(lo>=0,'YES')
        if answer=='IMPOSSIBLE':
            nearest(truth,words)
            hold(hi<0,'NO')
        if votes[0][1]!='HOLD':hold(votes[0]==chosen,'preservation')
        c['prior_'+votes[0][1]]+=1
        c['final_'+answer]+=1
        c['retried']+=int(votes[0][1]=='HOLD' and len(votes)>1)
        if votes[0][1]=='HOLD':
            details[str(q)]=dict(final=answer,words_or_nearest=list(words),margin_256=[
                lo*(1<<256)//1,-(-hi*(1<<256)//1)])
    return dict(raw_sha256=sha(data),port_sha256=sha(old),trim_sha256=sha(p),
                marked=p[0],W=p[1],d=p[2]>>4,counts=c,prior_holds=details)

def streams():
    for i,p in enumerate(witness.pair()):yield 'collision'+str(i),p
    for j in (1,2,3,4):yield 'six_mark'+str(j),low_marks.data(copies=j)
    for i in (30,35):yield 'polynomial'+str(i),raw(fixtures.polynomial_rows(i))
    for i in (0,1):
        yield 'old'+str(i),raw(old_witness(i))
        yield 'lens'+str(i),raw(lens_edge.witness(i))
        yield 'nearest'+str(i),raw(nearest_pair.stream(i))
    yield 'zero',bytes(20480)
    yield 'constant',raw([(-128,128,-128,128,0)]*2048)
    yield 'random',raw(fixtures.random_rows())

def main():
    out={};aggregate=Counter()
    for name,data in streams():
        out[name]=examine(data)
        aggregate.update(out[name]['counts'])
    hold(len(set(v['raw_sha256'] for v in out.values()))==len(out),'duplicates')
    for j,d in enumerate(witness.main()):
        hold(out['collision'+str(j)]['prior_holds']['1']['margin_256']==d['margin_256'],'same narrow interval')
    return dict(verified=True,query_count=len(out)*len(QUERIES),streams=out,counts=aggregate,
                Taylor_degree=N,Taylor_scale_bits=B)

if __name__=="__main__":
    print(json.dumps(main(),sort_keys=True,indent=2))
