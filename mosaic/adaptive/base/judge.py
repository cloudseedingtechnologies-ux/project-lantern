"""Two independent offline numerical checks. Regular integers only. Not a serving fallback."""
import sys
from pathlib import Path
from functools import lru_cache
sys.path.insert(0,str(Path(__file__).resolve().parent))
import referee as R
def need(x):
    if not x:raise ArithmeticError("reference disagreement")
def parse(raw):
    need(len(raw)==20480 and not any(raw[14336:]))
    result=[]
    for u in range(2048):
        t=int.from_bytes(raw[7*u:7*u+7],'little')
        row=[]
        for k in range(6):
            t,b=divmod(t,512);need(b<=256)
            row.append(b-128)
        need(t==0)
        result.append(tuple(row))
    need(result==R.unpack(raw))
    return result
@lru_cache(maxsize=1)
def weights():
    # Directed enclosure for exp(1/512) via positive series at 1800 fractional bits.
    # Tail after term 220 is < 2*(1/512)^221 < 1 scaled unit.
    S=1<<1800;u=v=S
    for i in range(220,0,-1):
        d=i*512;u=S+u//d;v=S+(v+d-1)//d
    v+=1
    B={0:(S,S)}
    for i in range(1,2049):
        l,h=B[i-1]
        l,h=l*u//S,(h*v+S-1)//S
        B[i]=l,h
        B[-i]=S*S//h,(S*S+l-1)//l
    return {i:((h+l)//2,(h-l+1)//2) for i,(l,h) in B.items()}
def value(w):
    sign=-1 if w>=32768 else 1
    e,f=divmod(w%32768,128)
    need(e<255)
    return sign*((128+f)<<(e-1) if e else f)
def physical(raw,a,b):
    B=weights();d=e=0
    vec=[0]*4;rad=[0]*4
    for x,y,*vs in raw:
        k,r=B[a*x+b*y];d+=k;e+=r
        for j,v in enumerate(vs):
            vec[j]+=k*v
            rad[j]+=r*abs(v)
    need(d>e)
    return d,e,[(v<<126,r<<126) for v,r in zip(vec,rad)]
def prove_nearest(raw,a,b,box,words):
    d,e,P=box
    ties=zeros=0
    for j,(w,(v,r)) in enumerate(zip(words,P,strict=True)):
        u=abs(v);l=u-r;h=u+r
        t=w%32768
        need(t<=0x3f80)
        low=value(t-1)+value(t) if t else -1
        high=value(t)+value(t+1)
        if l>0 and bool(w>>15)==(v<0) and 2*l>low*(d+e) and 2*h<high*(d-e):continue
        # Degenerate face: a constant integer ratio on every projected class.
        total=sum(row[2+j] for row in raw)
        groups={}
        for row in raw:
            q=row[0]*a+row[1]*b
            groups[q]=groups.get(q,0)+2048*row[2+j]-total
        need(not any(groups.values()))
        t2=abs(total)<<116
        need(bool(w>>15)==(total<0) and low<=t2<=high)
        if t2 in (low,high):need(w%2==0);ties+=1
        zeros+=int(total==0)
    return ties,zeros
def decide(box,W):
    d,e,P=box
    lo=hi=0
    for w,(v,r) in zip(W,P,strict=True):
        z=value(w)
        N=abs(v-z*d);R0=r+abs(z)*e
        hi+=100*(N+R0)**2-max(abs(v)-r,0)**2
        lo+=100*max(N-R0,0)**2-(abs(v)+r)**2
    if hi<=0:return 'YES'
    if lo>0:return 'IMPOSSIBLE'
    return '?'
def evaluate(raw,a,b,res):
    g=R.grouped(raw,a,b);box=physical(raw,a,b)
    for p in (1280,2048,3072):
        d,N=R.boxes(g,p);W=R.nearest(d,N,g)
        if W is None:continue
        q=R.certify(d,N,W)
        if q is not None:break
    else:raise ArithmeticError('unknown')
    t,z=prove_nearest(raw,a,b,box,W)
    y='YES' if q[0]=='POSSIBLE' else 'IMPOSSIBLE'
    need(decide(box,W)==y or (z==4 and y=='YES' and not any(W)))
    for A in res:
        if A['y']=='HOLD':need(not A['words']);continue
        need(y==A['y'])
        if y=='YES':
            B=tuple(int(k,16) for k in A['words'].split())
            need(len(B)==4 and (B==W or A['risk']!=0))
            need(R.certify(d,N,B)[0]=='POSSIBLE')
            need(decide(box,B)=='YES' or (z==4 and all(value(w)==0 for w in B)))
        else: need(not A['words'])
    return dict(truth=y,nearest=R.textwords(W),ties=t,zero_lanes=z,bits=p,
        all_zero_magnitude=int(not any(w%32768 for w in W)),
        margin_lo=q[1],margin_hi=q[2])

