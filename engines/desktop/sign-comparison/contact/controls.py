"""Different construction of the sign map, guard and data-tamper controls.
No reliance on the generated families or the packaged labels.
"""
import json,hashlib,sys,math,random,itertools
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
from functools import lru_cache
sys.path.insert(0,str(Path(__file__).resolve().parent))
import algebra as a,audit,rational as u,reduced
from algebra import need
def evalp(c,x):
    w=0
    for y in reversed(c):w=w*x+y
    return w
def interpolate(vals):
    # Integer-valued samples on 0,1,...; forward differences and binomial powers.
    coef=[F(0)]*len(vals);den=1;basis=[1];k=0
    while vals:
        for i,c in enumerate(basis):coef[i]+=F(c*vals[0],den)
        vals=[y-x for x,y in zip(vals,vals[1:])]
        basis=[x-k*y for x,y in zip([0]+basis,basis+[0])]
        k+=1;den*=k
    need(all(x.denominator==1 for x in coef),'non-integral interpolation')
    return tuple(map(int,coef))

@lru_cache(None)
def reference(n,h):
    nodes=list(range(-n//2,n//2+1))
    piv=[1]
    for j in nodes*h:
        piv=[x-j*y for x,y in zip([0]+piv,piv+[0])]
    quot=[]
    for j in nodes:
        q=[]
        for v in piv[:0:-1]:q.append((j*q[-1] if q else 0)+v)
        need(piv[0]+j*q[-1]==0,'root')
        quot.append(q[::-1])
    M=[]
    for col in zip(*quot):
        vals=[sum(b*(1+i)**j*(1-i)**(n-j) for j,b in enumerate(col)) for i in range(n+1)]
        M.append(interpolate(vals))
    g=tuple(math.gcd(*row) for row in zip(*M))
    normalized=tuple(tuple(v//d for v in row) for row,d in zip(zip(*M),g))
    need(normalized==a.matrix(n,h),'independent table')
    return normalized

def independent(f,T,h):
    # Literal binomial expansion of F(s)/(t-s) coefficients, no Horner recurrence.
    k=(T&-T).bit_length()-1
    z=T>>k;t=F(z,1<<(149-k))
    n=len(f)-1
    L=(n+1)*h
    M=reference(n,h)
    w=[sum(c*(j-n//2)**i for j,c in enumerate(f)) for i in range(L)]
    facts=[math.factorial(i) for i in range(L)]
    q=[sum((F(facts[i],facts[r])*w[r]/t**(i+1-r)) for r in range(i+1)) for i in range(L)]
    v=[sum(u*w for u,w in zip(row,q)) for row in M]
    scaled=[b*z**(L-r%2) for r,b in enumerate(v)]
    need(all(x.denominator==1 for x in scaled),'map scaling')
    return v,tuple(map(int,scaled))

def arbitrary():
    r=random.Random(346712)
    out=Counter()
    for n,h in itertools.product((6,12),(1,2,3,4)):
        for i in range(6):
            f=[r.randrange(-2000,2000) for _ in range(n+1)]
            T=r.randrange(1,1<<16)<<(128 if i<5 else 117)
            truth,scaled=independent(f,T,h)
            s,why,bits,c=a.lift(f,T,h)
            z,tag,peak,x=reduced.reduced(f,T,h)
            need(s==z==a.unanimous(truth) and c==scaled,'direct rows')
            factor=next(F(j,k) for j,k in zip(x,truth) if k)
            need(factor>0 and all(j==factor*k for j,k in zip(x,truth)),'common scale')
            out[why]+=1
    return out

def ratios():
    tests=[]
    for T in [1,3,17,(1<<85)-1,1<<85,(1<<85)+1,1<<120,1<<146,(1<<149)//3,
              (1<<149)-1,1<<149]:
        # Enclose exp(t) on [0,1] using a rational sum and a geometric majorant.
        k=224
        scale=math.factorial(k)<< (149*k)
        s=sum(T**j*((math.factorial(k)//math.factorial(j))<<(149*(k-j))) for j in range(k+1))
        e=2*T**(k+1)//((k+1)<<149)+1
        low,high=u.box(T)
        need(low*(s+scale)<u.S*(s-scale) and u.S*(s+e-scale)<high*(s+e+scale),'tanh bound')
        tests.append([T,high-low])
    return tests

def width():
    out={}
    for h in (3,4):
        M=reference(12,h);L=13*h
        E=[1]
        for i in range(1,L):E.append(6**i+i*E[-1])
        H=max(E[-1],max(sum(abs(x)*w for x,w in zip(row,E)) for row in M))
        b=(((1<<601)-1)*H).bit_length()
        k=(2558-b)//L
        f=[-(1<<600)]+[0]*11+[(1<<600)-1]
        def check(k):
            T=((1<<k)-1)<<(149-k)
            return a.lift(f,T,h)[:3]
        lo,hi=check(k),check(k+1)
        need(k==(45 if h==3 else 33) and lo[0]==1 and hi[1]=='width','boundary')
        active=sum(len(v[(L-1-i)%2::2]) for i,v in enumerate(M))
        out[h]=dict(k=k,constant_bits=b,lower=lo,upper=hi,active=active,
            products=12+6*(L-1)+(L-1)+2*active,adds=12+6*L+active)
    return out

def open_cases():
    result=[]
    for p,exp in [(264,'lift3'),(350,'lift4'),(438,'mixed')]:
        # Strict dyadic neighbors of exp(1/64), controlled via exact fractions.
        q=sum(F(1,math.factorial(j)*64**j) for j in range(70))
        hi=q+F(2,math.factorial(70)*64**70)
        low=(q.numerator<<p)//q.denominator
        need(low<(1<<p)*q<(1<<p)*hi<low+1,'neighbors')
        for e in (0,1):
            f=[-low-e,1<<p]+[0]*11
            s,w,b=a.prove(f,1<<143)
            need(w==exp and s==(None if exp=='mixed' else 1-2*e),'strict sign guard')
            need(u.interval(f,1<<143)==1-2*e,'separate rational reader')
            result.append([p,e,s,w,b])
    return result

def mutations():
    # Check a known-good physical key before modifying exactly one field.
    table=audit.tables()
    rows=[[0,0,[1]*64,1]]
    code='0001'*64
    k=audit.digest(audit.js([1,rows]))
    row=audit.record(k,1,rows,code,table)
    need(row[3]=='YES' and row[4],'positive control')
    defs=[('coordinate',k,1,rows,'0002'+code[4:]),('key','0'*64,1,rows,code),
          ('signed_zero',k,1,rows,'8000'+code[4:]),('truncated',k,1,rows,code[:-4]),
          ('tick',k,-1,rows,code)]
    r=[]
    for label,*args in defs:
        try:audit.record(*args,table)
        except ValueError as e:r.append([label,str(e)])
        else:raise AssertionError(label)
    changed=bytearray(a.encode())
    changed[3]^=1
    need(audit.digest(changed)!=audit.PACK and a.unpack(changed,3)!=table[3],'tamper')
    return dict(rejected=r,changed_table='detected',reference='PASS')

if __name__=='__main__':
    x=dict(constructed=arbitrary(),ratio_widths=ratios(),open_cases=open_cases(),
           width_and_costs=width(),mutations=mutations())
    print(json.dumps(x,indent=2,sort_keys=True))
