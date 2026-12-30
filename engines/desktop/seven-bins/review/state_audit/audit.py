"""Exact checks for the state arguments. All constructed rows are synthetic."""
from pathlib import Path
from hashlib import sha256
from itertools import product,combinations
from fractions import Fraction as Q
from math import isqrt,comb,factorial
from bisect import bisect_left
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from counts import finite,need,P,B

M=1<<144
U=1<<133
A=1<<149
H=[(-1)**j*comb(6,j) for j in range(7)]
Z=(0,)*64
WIDTHS=[4]*21+[5]*12

def bf(w):
    e,t=divmod(w,128)
    return t if not e else (128+t)<<(e-1)
GRID=[bf(w) for w in range(0x3f81)]
VALID=set(GRID)

def nearby(n):
    i=bisect_left(GRID,abs(n))
    return (1 if n>=0 else -1)*min(GRID[max(0,i-1):i+1],key=lambda v:abs(v-abs(n)))

def exponents(kind,s):
    # Prefix mass D-C = m M+s. A set bit supplies one row of the corresponding mass.
    need(0<=s<M,'mass residue')
    extras=[]
    if kind=='original':
        e=[0]+[8*i-1+((s>>(8*i-1))&1) for i in range(1,19)]+[144]*16
        extras=[j for j in range(144) if j%8!=7 and s>>j&1]
        constant=1+16*M+sum(1<<(8*i-1) for i in range(1,19))
    else:
        e=[0]
        start=0
        constant=1+M
        for w in WIDTHS:
            x=((s>>start)&((1<<w)-1))+1
            places=[start+i for i in range(w+1) if x>>i&1]
            e.append(places[0]);extras.extend(places[1:])
            constant+=1<<start
            start+=w
        e.append(144)
        need(start==144,'partition')
    need(sum(1<<v for v in e+extras)==constant+s,'mass recovery')
    return e,extras

def check_digits():
    cases=0
    for k in ('original','block'):
        choices=[set() for _ in range(35)]
        for s in list(range(256))+[0,M-1]+[(1<<i)-1 for i in range(1,145)]+[1<<i for i in range(144)]:
            vec,_=exponents(k,s)
            for row,v in zip(choices,vec):row.add(v)
        # Each local exponent choice tested independently, including shifted suffix digits.
        base=0
        if k=='block':
            for i,w in enumerate(WIDTHS,1):
                for j in range(1<<w):
                    vec,_=exponents(k,j<<base)
                    choices[i].add(vec[i])
                base+=w
        for i in (2,3):choices[i].update(range(10))
        for i,opts in enumerate(choices):
            for e in opts:
                need(0<=e<=min(8*i,144),'exponent')
                for a in range(32 if i==34 else 256):
                    v=a<<(8*i-e)
                    need(v in VALID and v<<e==a<<(8*i),'digit roundtrip')
                    cases+=1
    need({((1<<i)+(1<<j))%11 for i,j in product(range(10),repeat=2)}==set(range(11)),'residues')
    return cases

def physical(m,ys,plan,pad=0):
    e,extra=plan
    q,r=zip(*(divmod(y,B) for y in ys))
    need(max(map(abs,q))<=m and len(e)==35,'row domain')
    # Run-length representation of unit-count rows, one split for common padding.
    rows=[]
    x=0
    for z in sorted({m}|set(map(abs,q))):
        if z>x:
            w=tuple(0 if abs(a)<=x else (-U if a<0 else U) for a in q)
            rows.append((144,z-x,w))
            x=z
    if pad:
        _,c,w=rows.pop(0)
        n=pad+1
        k=n.bit_length()-1
        rows.extend([(144,c-1,w),(144-k,(2<<k)-n,w),(143-k,2*n-(2<<k),w)])
    for i,a in enumerate(e):
        w=tuple(((v>>(8*i))&255)<<(8*i-a) for v in r)
        rows.append((a,1,w))
    rows.extend((a,1,Z) for a in extra)
    count=d=0
    values=[0]*64
    for a,c,w in rows:
        need(c>=0 and 0<=a<=144 and all(abs(v) in VALID for v in w),'raw validity')
        count+=c
        d+=c<<a
        for j,v in enumerate(w):values[j]+=(c<<a)*v
    need(tuple(values)==tuple(ys) and count==m+35+len(extra)+pad,'raw recovery')
    need(d==m*M+sum(1<<a for a in e+extra),'raw mass')
    return count,d,values

def spread(k):
    return [k//7+int(i<k%7) for i in range(7)]

def mass(m,plans):
    return [x*M+sum(1<<a for a in e+q) for x,(e,q) in zip(m,plans)]

def suffix_exp(ds,counts,exact):
    vec=[]
    for i,(d,m) in enumerate(zip(ds,counts)):
        e=[min(8*j,144) for j in range(35)]
        if exact:
            for x,y in product(range(10),repeat=2):
                e[2],e[3]=x,y
                if (10*(d+m*M+sum(1<<a for a in e))+H[i])%11==0:break
            else:raise ArithmeticError('suffix residues')
        vec.append((e,[]))
    return vec

def verify_raw(cut,counts,plans,v):
    slack=cut-sum(counts)-245-sum(len(q) for e,q in plans)
    need(slack>=0,'allocation')
    rows=[physical(m,y,p,slack if j==0 else 0) for j,(m,y,p) in enumerate(zip(counts,v,plans))]
    need(sum(x[0] for x in rows)==cut,'common horizon')
    return rows

def ratio_check(T,start,tail,z):
    # Outward direct Taylor intervals for all true exp(jT/A), using 13! A^13.
    need(2*(6*T)**14<14*A,'tail')
    basis=[sum(factorial(13)//factorial(i)*(j*T)**i*A**(13-i) for i in range(14)) for j in range(7)]
    def eval_range(v):
        low=sum(a*b for a,b in zip(v,basis))
        return low+sum(min(x,0) for x in v[1:]),low+sum(max(x,0) for x in v[1:])
    d,e=eval_range([x[1]+y[1] for x,y in zip(start,tail)])
    lanes=[eval_range([x[2][j]+y[2][j] for x,y in zip(start,tail)]) for j in range(64)]
    need(d>0,'denominator')
    if z is None:
        need(any(a>0 or b<0 for a,b in lanes),'zero target')
        need(all(11*max(abs(a),abs(b))<10*d for a,b in lanes),'infeasibility')
    else:
        need(all(abs(v) in VALID for v in z),'output')
        err=sum(max(abs(a-y*v) for a in lane for y in (d,e))**2 for lane,v in zip(lanes,z))
        norm=sum(max(a,-b,0)**2 for a,b in lanes)
        need(norm>0 and 100*(err<<2118)<norm*((1<<1059)-10)**2,'strict delivery')
        return err*10000<norm

def scenario(kind,cut,K,L,task):
    # m and c differ deliberately in the extended cut.
    full,alt=spread(K),spread(16384 if task=='extreme' else K)
    lower,other=spread(L),spread(16384 if task=='extreme' else L)
    limit=470 if kind=='original' else 308
    # Saturate the extra rows or create large padding slack.
    cc=[]
    if kind=='original':
        for j in range(7):
            s=0
            for b in range(144):
                if b%8!=7 and limit:
                    s|=1<<b;limit-=1
            cc.append(s)
    else:
        # Force costs via block value 2^k−2, which leaves k−1 extra bits.
        for j in range(7):
            s=pos=0
            for w in WIDTHS:
                k=min(limit,w-1)
                s|=((1<<(k+1))-2)<<pos
                limit-=k;pos+=w
            cc.append(s)
    need(limit==0,'maximum extra rows')
    p=[exponents(kind,s) for s in cc]
    need(sum(len(q) for _,q in p)+245+K==cut,'exact prefix saturation')
    b=[exponents(kind,0) for _ in range(7)] if task=='extreme' else p
    small=task in ('near','cancellation')
    ds=mass(full,p)
    tailcounts=spread(L)
    t=suffix_exp(ds,tailcounts,small)
    dp=[x+y for x,y in zip(ds,mass(tailcounts,t))]
    d=sum(dp)
    u=[[0]*64 for _ in range(7)]
    v=[[0]*64 for _ in range(7)]
    suffix=[[0]*64 for _ in range(7)]
    if small:
        z=[1]+[0]*63
        for j in range(7):
            v[j][0]=-H[j]
            suffix[j][0]=(10*dp[j]+H[j])//11
        if task=='cancellation':
            w=min(lower[0],other[1])*B-P
            v[0][1]=w;v[1][1]=-w+3*P//5
    else:
        if task=='extreme':
            for j in range(7):
                for h in range(64):
                    if (j+h)%2:
                        u[j][h]=-lower[j]*B
                        v[j][h]=other[j]*B-P
                    else:
                        u[j][h]=lower[j]*B-P
                        v[j][h]=-other[j]*B
        else:u[0][0]=d if task=='forced' else 3*P//5+1
        delta=[sum(x[h]-y[h] for x,y in zip(u,v)) for h in range(64)]
        need(5*max(map(abs,delta))>3*P,'classification')
        rounded=[round(Q(x,d)) for x in delta]
        resid=[z*d-x for z,x in zip(rounded,delta)]
        need((not any(resid))==(task=='forced'),'zero offset')
        if not any(resid):resid[0]=1
        for j in range(7):
            suffix[j]=[-x+(resid[h] if j==0 else 0) for h,x in enumerate(v[j])]
        z=[nearby(q) for q in rounded]
    for vec,counts in [(u,lower),(v,other)]:
        need(all(-m*B<=x<=m*B-P for m,row in zip(counts,vec) for x in row),'prefix box')
    left=verify_raw(cut,full,p,u)
    right=verify_raw(cut,alt,b,v)
    tail=verify_raw(65536-cut,tailcounts,t,suffix)
    T=7 if small else 1
    tight=ratio_check(T,left,tail,z)
    ratio_check(T,right,tail,None)
    need(tight!=small,'one percent condition')
    return dict(case=task,tick=T,cut=cut,delivery='margin verified' if small else 'error below 1%',alternate='infeasible')
