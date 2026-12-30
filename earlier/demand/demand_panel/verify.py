"""Offline independently rounded checks of the demand panel. Host big integers."""
import argparse
from bisect import bisect_left
from collections import Counter
from functools import lru_cache
import hashlib
import json
from math import factorial
from pathlib import Path
import struct
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from generate import cases

TICKS = set(range(-16,0)) | set(range(1,17))
U = 1<<512
POS = (1,2,4,8,16,32)
AXES = (1,2,4,8,15,22,23,24,30,31,32,33,64,128,256,257)

def check(b, note):
    if not b:
        raise ValueError(note)

def digest(a):
    return hashlib.sha256(a).hexdigest()

def group(raw):
    check(type(raw)is bytes and len(raw)==20480,'wire')
    g = {}
    for k,*values in struct.iter_unpack('<5h',raw):
        check(max(map(abs,[k]+values))<=128,'range')
        x = g.setdefault(k,[0]*5)
        x[0] += 1
        for t,v in enumerate(values,1):
            x[t] += v
    return g

# e^(z/512) for z in [0,4096]. Exact Taylor numerators for k=0..256
# with denominator 256! 512^256. Twice the first omitted term <2^-768.
COEFFICIENTS = tuple(factorial(256)//factorial(k)<<(9*(256-k)) for k in range(257))
check(2*8**257*(1<<768) < factorial(257), 'taylor tail')
@lru_cache(maxsize=None)
def weight(z):
    check(0<=z<=4096,'exponent')
    a = 0
    for c in reversed(COEFFICIENTS):
        a = a*z + c
    lo = (a<<768)//COEFFICIENTS[0]
    return lo, lo+2

def enclose(g,q):
    check(type(q)is int and q in TICKS,'q')
    total = [0]*5
    lower = [0]*5
    upper = [0]*5
    for k,s in g.items():
        lo,hi = weight(128*abs(q) + q*k)
        for i,v in enumerate(s):
            total[i]+=v
            lower[i]+=v*(lo if v>=0 else hi)
            upper[i]+=v*(hi if v>=0 else lo)
    check(upper[0]>=lower[0]>0,'denominator')
    out=[]
    for i in range(1,5):
        if all(v[i]*2048==total[i]*v[0] for v in g.values()):
            a=b=total[i]*(U<<115)
        else:
            a=(lower[i]*(U<<126))//(lower[0] if lower[i]<0 else upper[0])
            b=-((-upper[i]*(U<<126))//(upper[0] if upper[i]<0 else lower[0]))
            check(a>0 or b<0,'signal sign')
        check(a<=b,'interval')
        out.append((a,b))
    return tuple(out)

# BF16 is represented in units of 2^-133, then scaled by U.
LATTICE = tuple(U*w if w<128 else (U*(128+(w&127)))<<((w>>7)-1)
                for w in range(0x3f81))

def closest(x):
    u=abs(x)
    i=bisect_left(LATTICE,u)
    check(i<len(LATTICE),'physical norm range')
    exact=False
    if i:
        d=2*u-LATTICE[i]-LATTICE[i-1]
        exact=d==0
        if d<0 or (d==0 and i%2):
            i-=1
    return i+(32768 if x<0 else 0),exact

def sq(lo,hi):
    return 0 if lo<=0<=hi else min(lo**2,hi**2), max(lo**2,hi**2)

def resolve(bounds):
    low=high=ties=0
    words=[]
    for a,b in bounds:
        w,tie=closest(a)
        check((w,tie)==closest(b),'rounding')
        if tie:
            check(a==b,'unresolved tie')
            ties+=1
        words.append(w)
        value=LATTICE[w&32767]*(-1 if w>>15 else 1)
        l,h=sq(a,b)
        d,e=sq(a-value,b-value)
        low+=l-100*e
        high+=h-100*d
    check(low>=0 or high<0,'decision')
    return dict(words=words, ties=ties, exact_zero=all(a==b==0 for a,b in bounds),
                decision='YES' if low>=0 else 'IMPOSSIBLE')

def near(coords,m,b,side):
    active=[]
    for lo,hi in coords:
        if lo==hi==0:
            continue
        v=[side*(abs(z)*b-10*m*U) for z in (lo,hi)]
        check(min(v)>0 and max(v)*10**11<U,'opposing threshold')
        active.append((min(v),max(v)))
    return active

def joint(A,B,d):
    # Matched signed numerator coefficients and all count moments 0..d-1.
    dif={}
    for k in set(A)|set(B):
        x=A.get(k,[0]*5)
        y=B.get(k,[0]*5)
        check(x[1:]==y[1:],'shared numerator')
        dif[k]=x[0]-y[0]
    for j in range(d+1):
        m=sum(t*k**j for k,t in dif.items())
        check((m==0)==(j<d),'count moments')

def audit(data):
    check(len(data)==64 and len({r[2]for r in data})==64,'different streams')
    counters={}
    rows=[]
    for j,(name,family,raw,qs)in enumerate(data):
        check(name=='demand%02d'%j and len(qs)==32 and set(qs)==TICKS,'identity')
        g=group(raw)
        expected=('mass' if j<20 else 'midpoint' if j<28 else 'ties' if j<32
                  else 'vanishing' if j<36 else 'ladder' if j<52 else 'contrast')
        check(family==expected,'family')
        checks=counters.setdefault(family,Counter())
        row=dict(name=name,family=family,raw=digest(raw),keys=len(g),order=qs,targets={})
        first={}
        for q in qs:
            b=enclose(g,q)
            a=resolve(b)
            checks[a['decision']]+=1
            checks['ties']+=a['ties']
            checks['exact_zeros']+=int(a['exact_zero'])
            checks['negative_zeros']+=sum(x==32768 for x in a['words'])
            row['targets'][str(q)]=a
            first[q]=b
        if j<20:
            u=j//2
            q=qs[POS[u%6]-1]
            check(abs(q)==1+u//2,'challenge spot')
            m=(1,1,5,4,5,4,5,4,3,3)[u]
            d=6 if u in (5,8,9)else 7
            b=9 if u%2 else 11
            side=-1 if j%2 else 1
            a=near(first[q],m,b,side)
            check(len(a)==1+u%4 and len(set(a))==1,'one ray')
            check((row['targets'][str(q)]['decision']=='YES')==((j+u)%2==0),'pair outcome')
            row['contact']=dict(q=q,m=m,b=b,depth=d,side=side,
                 absolute_distance_scaled=a[0],denominator=b*U)
            if j%2:
                check(qs==rows[-1]['order'],'paired order')
                joint(last,g,d)
        elif j<36:
            q=qs[(1,32,2,16)[((j-20)//2)%4]-1]
            z=row['targets'][str(q)]
            check(abs(q)==1,'small tick')
            tiny=sum(0<min(abs(a),abs(b)) and max(abs(a),abs(b))<U>>105 for a,b in first[q])
            if j<28:
                check(tiny==1 and z['ties']==0,'tiny lane')
            elif j<32:
                check(tiny==2 and z['ties']==2,'ties')
            elif j%2:
                check(z['exact_zero'] and z['decision']=='YES','exact zero')
            else:
                check(tiny==3 and z['decision']=='IMPOSSIBLE','nonzero exclusion')
            if j%2:
                check(qs==rows[-1]['order'] and
                      {k:v[0] for k,v in g.items()}=={k:v[0]for k,v in last.items()},'matched counts')
                before=rows[-1]['targets'][str(q)]['words']
                numeric=sum((a&32767)!=(b&32767)for a,b in zip(z['words'],before))
                check(numeric==(2 if j<28 else 0),'opposite perturbations')
            row['contact']=dict(q=q,tiny=tiny)
        elif j<52:
            check(len(g)==AXES[j-36],'support')
        elif j%2:
            check({-k:v for k,v in g.items()}==last,'reflection')
            check([-q for q in qs[::-1]]==rows[-1]['order'],'opposite ordering')
            for q in qs:
                check(row['targets'][str(q)]==rows[-1]['targets'][str(-q)],'reflection outputs')
        rows.append(row)
        last=g
    return dict(status='PASS',family=counters,rows=rows)

def controls(data):
    count=0
    def bad(fn,*args):
        nonlocal count
        try:
            fn(*args)
        except ValueError:
            count+=1
        else:
            raise AssertionError('negative control passed')
    bad(list,cases(b''))
    bad(group,data[0][2][:-1])
    bad(group,struct.pack('<h',129)+data[0][2][2:])
    bad(enclose,{},True)
    bad(enclose,{},0)
    bad(audit,data[:-1]+data[:1])
    bad(joint,group(data[0][2]),group(data[0][2]),7)
    A,B=map(group,(data[0][2],data[1][2]))
    B[next(iter(B))][4]+=1
    bad(joint,A,B,7)
    bad(resolve,[(U//2-1,U//2+1)]*4)
    check(closest(0)==(0,False) and closest(-1)==(32768,False),'signed zero')
    check(closest(U//2)==(0,True) and closest(-3*U//2)==(32770,True),'tie parity')
    return count

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--seed',default='00'*32,help='32 bytes as hex. Default pilot is all zeros.')
    opt=cli.parse_args()
    seed=bytes.fromhex(opt.seed)
    a=list(cases(seed))
    check(a==list(cases(seed)),'deterministic')
    info=audit(a)
    info.update(negative_checks=controls(a),seed=seed.hex())
    print(json.dumps(info,sort_keys=True,separators=(',',':')))
if __name__=='__main__':
    main()
