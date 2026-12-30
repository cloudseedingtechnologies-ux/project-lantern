"""Unbudgeted fixture witness, independent of all reader code. Integer intervals only."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from math import factorial
from pathlib import Path
import bisect,json,runpy,struct
BASE=Path(__file__).resolve().parent
def need(ok,reason):
    if not ok:raise ArithmeticError(reason)
def digest(b):return sha256(b).hexdigest()
N=192
D=(512**N)*factorial(N)
B=448
Q=1<<B
@lru_cache(None)
def expbounds(t):
    need(abs(t)<=4096,'exponent')
    a=1;d=1
    for j in range(N,0,-1):
        d*=512*j
        a=a*t+d
    r=(2*abs(t)**(N+1)+512*(N+1)-1)//(512*(N+1))
    need(a>r and d==D,'weight')
    return a-r,a+r
def group(raw):
    g={}
    for k,*v in struct.iter_unpack('<5h',raw):
        need(max(map(abs,[k,*v]))<=128,'domain')
        a=g.setdefault(k,[0]*5)
        a[0]+=1
        for j,x in enumerate(v,1):a[j]+=x
    return g
def enclosure(g,q):
    lo=[0]*5;hi=[0]*5
    for k,row in g.items():
        l,h=expbounds(k*q)
        for j,v in enumerate(row):
            lo[j]+=min(l*v,h*v)
            hi[j]+=max(l*v,h*v)
    need(lo[0]>0,'denominator')
    first=next(iter(g.values()))
    for j in range(1,5):
        if all(a[j]*first[0]==first[j]*a[0]for a in g.values()):
            exact,rem=divmod(first[j]<<(126+B),first[0])
            need(rem==0,'dyadic')
            yield exact,exact
        else:
            l=min((lo[j]<<(126+B))//d for d in (lo[0],hi[0]))
            u=max(-((-hi[j]<<(126+B))//d)for d in (lo[0],hi[0]))
            need(l<=u and u-l<=2,'precision')
            yield l,u
TICKS=tuple(range(-16,0))+tuple(range(1,17))
def decode(w):
    a=w&32767
    if a<128:u=a
    else:u=(128+(a&127))<<((a>>7)-1)
    return -u if w&32768 else u
MAGS=[decode(w)*Q for w in range(0x3f81)]
def nearest(x):
    # Binary search the complete nonnegative BF16 domain through 1.
    sign=32768 if x<0 else 0
    m=abs(x)
    i=bisect.bisect_left(MAGS,m)
    need(i<len(MAGS),'range')
    if i==0:return sign,False
    e=2*m-MAGS[i-1]-MAGS[i]
    return sign+(i-int(e<0 or (e==0 and bool(i&1)))),e==0
def margin(Y,z):
    l=h=0
    for (a,b),w in zip(Y,z,strict=True):
        x=Q*decode(w)
        l+=min(200*x*a,200*x*b)-100*x*x-99*max(a*a,b*b)
        h+=max(200*x*a,200*x*b)-100*x*x-99*(0 if a<=0<=b else min(a*a,b*b))
    need(l<=h and (l>=0 or h<0),'decision')
    return l,h
PIN='e72c9a6aa46198d71179235b7c66e0c59d5da8c1f721ef3b720f4135fdbdeffe'
def sign(x):return (x>0)-(x<0)
@lru_cache(None)
def weight(t,r):
    a,b=expbounds(t)
    l,h=(((x<<250)+r*(D//2))//D for x in (a,b))
    need(l==h,'Q250 floor')
    return l
def numerator(g,q,i):
    mx=max(k*q for k in g)
    return [sum(row[1+i]*weight(q*k-t,r)for k,row in g.items())for t,r in ((0,0),(0,1),(mx,0))]
def row_magnitudes(raw):
    return b''.join(struct.pack('<5h',k,*map(abs,v))for k,*v in struct.iter_unpack('<5h',raw))
def deflate(g,i):
    c=[g[k][1+i]for k in range(min(g),max(g)+1)]
    if not any(c):return [-1,0,0]
    d=0
    while not sum(c):
        for k in range(1,len(c)):c[k]+=c[k-1]
        c=[-z for z in c[:-1]]
        d+=1
    # Returns 0 for a mixed-sign residual, never a claimed proof in that case.
    s=1 if min(c)>=0 else -1 if max(c)<=0 else 0
    return [d,s,max(abs(x).bit_length()for x in c)]
def verify(raw,j,side):
    need(len(raw)==20480,'size')
    g=group(raw)
    i,h,o,l=[(x-j)%4 for x in range(4)]
    need(len(g)==(32 if j==4 else 255),'occupancy')
    need(all(t[1+i]==-t[1+h]and t[1+l]==0 and
             4*t[1+o]==511*t[0]*(1-2*(j%2))for t in g.values()),'key sums')
    need(sum(t[1+i]for t in g.values())==0,'midpoint offset')
    need(any(t[1+i]for t in g.values())==bool(side),'true zero')
    d,s,bits=deflate(g,i)
    rows={}
    for q in TICKS:
        y=list(enclosure(g,q))
        z=[];ties=[]
        for k,(a,b) in enumerate(y):
            w,tie=nearest(a)
            need(w==nearest(b)[0],'RNE')
            z.append(w)
            if tie and a==b:ties.append(k)
        need(ties==[o] and z[l]==0,'exact controls')
        need(margin(y,z)[0]>=0,'10 percent')
        a,b=y[i]
        need((side and (a>0 or b<0))or(not side and a==b==0),'signal sign')
        if s:need(sign(a)==s*sign(q)**d,'symbolic sign')
        if j==0 and side:need(sign(a)==-side*sign(q)and d==37,'closed form')
        num=numerator(g,q,i)
        if not side:need(not any(num),'zero sum')
        if side and abs(q) in ((1,),(1,2),(1,),(1,),(1,))[j]:
            need({z[i],z[h]}=={0,32768}and 2*max(abs(a),abs(b))<Q,'strict underflow')
            if j in (0,1,2):need(num[0]==0,'Q250 zero')
            if j==2:need(not any(num),'three conventions')
            if j==3:need(sign(num[0])==-sign(a) and abs(num[0])==154,'opposite sign')
            if j==4:need(sign(num[0])==sign(a),'sparse sign')
        rows[q]=dict(nearest=z,Y_signal=[a,b],sign=sign(a),Q250=num)
    return dict(lanes=[i,h,o,l],factor=[d,s,bits],targets=rows)
def run():
    gen=BASE/'generate.py'
    need(digest(gen.read_bytes())==PIN,'generator')
    out=[];counts=Counter()
    for idx,(name,raw) in enumerate(runpy.run_path(str(gen))['cases']()):
        j,pos=divmod(idx,3)
        need(name==f'zero{idx:02d}','identity')
        x=verify(raw,j,(1,-1,0)[pos])
        x.update(name=name,raw=digest(raw),magnitudes=digest(row_magnitudes(raw)))
        if pos:
            need(first==row_magnitudes(raw),'physical matched magnitudes')
            for q,t in x['targets'].items():
                ref=out[-pos]['targets'][q]
                if pos==1:
                    need(t['Q250']==[-z for z in ref['Q250']]and t['sign']==-ref['sign'],'reflection')
        else:first=row_magnitudes(raw)
        for q,t in x['targets'].items():
            i,h,o,l=x['lanes']
            counts['vectors']+=1
            counts['signed_negative_zeros']+=t['nearest'].count(32768)
            if t['sign'] and not (t['nearest'][i]&32767):
                counts['tiny_vectors']+=1
                counts['direct_zero']+=not t['Q250'][0]
                counts['all_three_zero']+=not any(t['Q250'])
                counts['direct_opposite']+=t['sign']*t['Q250'][0]<0
        out.append(x)
    need(len(out)==len({x['raw']for x in out})==15,'unique streams')
    return dict(status='PASS',source=PIN,counts=counts,signal_fraction_bits=B,
                conventions=['direct floor','direct RNE','subtract max then floor'],rows=out)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
