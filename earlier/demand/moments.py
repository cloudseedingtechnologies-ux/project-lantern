"""Offline denominator ablation on physical scalar inputs.
The deciding function receives only a dyadic numerator enclosure and a prefix
of d+1 Chebyshev count moments. Full counts enter only the separate referee.
"""
from pathlib import Path
import os,sys,math,struct,csv,json,hashlib
from functools import lru_cache
from collections import Counter,defaultdict
from bisect import bisect_right
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D/'demand6'),str(D/'demand6'/'oracle')]
import physical as p
from inputs import read,sha,need,dump
Q=1<<1152
K=2048
ORDERS=(0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,18,20,22,24,26,28,30,32,34,36,37,38,39,40,42,44,45,48,52,56,60,64,72,80,88,96)
MAX=max(ORDERS)
DEG=200
BASIS=[p.units(x)for x in range(0x3f81)]
def ceildiv(n,d):return -((-n)//d)
@lru_cache(None)
def coeff(q):
    # Collect monomials of the rational degree-200 positive Taylor series
    # in the first-kind Chebyshev basis. Integer scale = 8^DEG DEG!
    a=abs(q)
    f=math.factorial(DEG)<<(3*DEG)
    c=[0]*(DEG+1)
    g=f
    for j in range(DEG+1):
        if j:g=g*a//(8*j)
        for v in range(j+1):c[abs(j-2*v)]+=g*math.comb(j,v)
    # First omitted Taylor term, doubled. |q|/4 <= 4.
    tail=ceildiv(2*a**(DEG+1)*Q,4**(DEG+1)*math.factorial(DEG+1))
    rem=sum(c)
    out=[]
    for i,w in enumerate(c[:MAX+1]):
        rem-=w
        out.append((w if q>0 or i%2==0 else -w,f<<(7*i),K*(tail+ceildiv(rem*Q,f))))
    return out
@lru_cache(None)
def base(k):
    a=[1,k]
    while len(a)<=MAX:
        a.append((k<<1)*a[-1]-(a[-2]<<14))
    return a
def moment(counts):
    out=[0]*(MAX+1)
    for k,n in counts:
        for j,v in enumerate(base(k)):out[j]+=v*n
    return out
def denominator(m,q):
    x=0
    for j,((w,b,err),v)in enumerate(zip(coeff(q),m)):
        x+=((v*w)<<1152)//b
        if j in ORDERS:
            # The common range bound only assumes legal ticks and a positive count sum.
            yield j,max(K*(Q//64),x-err),min(64*K*Q,x+j+1+err)
@lru_cache(None)
def mass_reference(t):
    # Independent mass check only. Positive Taylor series at |t|/512
    # with exact rational degree 320, 256 extra bits and directed inversion.
    U=Q<<256
    if t<0:
        a,b=mass_reference(-t)
        return U*U//b,ceildiv(U*U,a)
    if t==0:return U,U
    need(0<t<=2048,'range')
    n=d=1
    for i in range(320,0,-1):
        d*=512*i
        n=d+t*n
    need(2*U*4**321 < math.factorial(321),'tail width')
    return (U*n)//d,ceildiv(U*n,d)+1
def numerator(sums,q):
    lo=[0]*4;hi=[0]*4
    for k,r in sums:
        a,b=p.exponential(q*k)
        for j,v in enumerate(r):
            if v>0:lo[j]+=a*v;hi[j]+=b*v
            elif v<0:lo[j]+=b*v;hi[j]+=a*v
    return [(a<<126,b<<126)for a,b in zip(lo,hi)]
def word(t,s):
    # Closest positive word including ties to even, saturating at 1. t/s >= 0.
    if t==0:return 0
    i=bisect_right(BASIS,t//s)-1
    if i+1<len(BASIS):
        c=(t<<1)-s*(BASIS[i]+BASIS[i+1])
        if c>0 or(c==0 and i%2):return i+1
    return i
def proof(num,dl,dh):
    need(0<dl<=dh,'denominator')
    ylow=yhigh=eh0=eh1=el=0
    stable=True
    proposal=[]
    for lo,hi in num:
        need(lo<=hi,'ordered numerator')
        if lo<=0<=hi and (lo or hi):return 'HOLD',[],False
        a,b=(lo,hi) if lo>=0 else (-hi,-lo)
        ylow+=a*a;yhigh+=b*b
        i=word(a+b,dl+dh)
        z=BASIS[i]
        stable=stable and word(a,dh)==i==word(b,dl)
        proposal.append(i|(32768 if hi<0 else 0))
        # For this vector, squared loss is convex in D. Use both endpoints
        # of the same D interval, then bound each signed component at its extremes.
        eh0+=max(abs(a-z*dl),abs(b-z*dl))**2
        eh1+=max(abs(a-z*dh),abs(b-z*dh))**2
        # Lower loss for any BF16 component. Find adjacent possible grid intervals.
        last=bisect_right(BASIS,b//dl)-1
        x=max(0,a-BASIS[last]*dh)
        if last+1<len(BASIS):x=min(x,BASIS[last+1]*dl-b)
        el+=x*x
    if 100*max(eh0,eh1)<=ylow:return 'YES',proposal,stable
    if 100*el>yhigh:return 'IMPOSSIBLE',[],stable
    return 'HOLD',[],stable
def one(raw,queries):
    data,constants=p.group(raw)
    m=moment((k,v[0])for k,v in data.items())
    sums=[(k,v[1:])for k,v in data.items()if any(v[1:])]
    for q in queries:
        num=numerator(sums,q)
        groups=[(v[0],mass_reference(k*q))for k,v in data.items()]
        dl0=sum(n*y[0]for n,y in groups);dh0=sum(n*y[1]for n,y in groups)
        target=p.intervals(data,constants,q)
        best,ties=p.nearest(target);truth,_=p.decision(target,best)
        trace=[]
        for j,dl,dh in denominator(m,q):
            need(dl<<256<=dl0<=dh0<=dh<<256,'containment')
            state,words,stab=proof(num,dl,dh)
            need(state in ('HOLD',truth),'wrong proof')
            if state=='YES':
                need(p.decision(target,words)[0]=='YES'and (not stab or words==best),'wrong delivery')
                code='Y'if stab else('w' if words==best else 'x')
            elif state=='IMPOSSIBLE':code='N'
            else:code='?'
            trace.append(code)
        yield q,truth,ties,''.join(trace)
def save(path,rows):
    with path.open('x',newline='')as f:
        z=csv.DictWriter(f,list(rows[0]),lineterminator='\n');z.writeheader();z.writerows(rows)
def inputs(root,selector):
    if selector in ('main','all'):
        for src in ('new','old'):
            for s,b in read(root/'records'/src):yield src,s['name'],b,s['queries']
    if selector in ('post','all'):
        pkg=root/'records'/'contacts'
        for k in json.loads((pkg/'contacts.json').read_bytes()):
            for i,r in enumerate(k['rows']):
                name=k['name']+'_'+str(i)
                b=(pkg/(name+'.bin')).read_bytes()
                need(sha(b)==r['raw'],'contact pin')
                yield 'post',name,b,[r['q']]
def main(root,out,selector='main'):
    os.umask(0o077)
    out.mkdir()
    cases=[];profile=defaultdict(Counter)
    for src,name,b,queries in inputs(root,selector):
        h=sha(b)
        for q,truth,ties,t in one(b,queries):
            for j,c in zip(ORDERS,t,strict=True):
                v=profile[src,j];v['calls']+=1;v[c]+=1
                if c=='?':v['missed_'+truth]+=1
            cases.append(dict(batch=src,name=name,raw=h,q=q,truth=truth,ties=ties,trace=t))
    stats=[]
    for (s,j),v in sorted(profile.items()):
        # Uniform signed storage is easier to compare. Endpoints +2048*128^i are legal.
        size=sum(13+7*i for i in range(1,j+1))
        stats.append(dict(batch=s,degree=j,streams_calls=v['calls'],signed_bytes_no_degree0=(size+7)//8,
          YES=v['Y']+v['w']+v['x'],signed_nearest_proved=v['Y'],nearest_observed_only=v['w'],other_valid=v['x'],
          impossible=v['N'],hold=v['?'],held_valid=v['missed_YES'],held_impossible=v['missed_IMPOSSIBLE']))
    save(out/'moments.csv',stats)
    save(out/'paths.csv',cases)
    dump(out/'evidence.json',dict(orders=ORDERS,degree=DEG,Q=Q,model='offline numerator enclosures and count prefix',rows=len(cases),
       histogram_bytes=386,files={f.name:sha(f.read_bytes())for f in sorted(out.glob('*.csv'))}))
    print('denominator-only ablation',len(cases),sha((out/'evidence.json').read_bytes()))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
