"""Continuum lift, with a signed coordinate simplex and a certified Jensen gap.
Run from a fresh folder with python3 -IBS lift.py NEW_DIRECTORY.
"""
import sys,json,hashlib
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from math import comb
from functools import lru_cache
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lantern as le, fixtures as fx, dense
from replay import bfhex,isbf
from explore import Covariance
from energy import GRID,check
need=le.require
UNIT=8*GRID

@lru_cache(None)
def atom(j):
    x=F(j,64)
    need(abs(x)<=1,'axis domain')
    low,up=le.exp_bound(x)
    n=(low-1-x)*GRID
    y=n//1
    need(0<=y and up-1-x<=(y+2)/GRID_F,'axis rounding')
    return y
GRID_F=F(GRID)

def axes(r,g):
    need(type(g)==int and 0<=g<=16 and len(r)==61 and max(map(abs,r))<=4,'gain or direction')
    return (tuple(g*w*(UNIT//256) for w in r)+tuple(atom(g*w) for w in r)+tuple(atom(-g*w) for w in r))

def nonzeros(b):
    # For a pure signed axis exactly at the allowed radius there is no Jensen gap.
    s=sum(map(abs,b))
    pure=s==0 or (s==4 and max(map(abs,b))==4)
    lift=[]
    for j,t in enumerate(b):
        if t:
            lift.append((j,t))
            lift.append((j+(61 if t>0 else 122),abs(t)*(2 if pure else 1)))
    return (0 if pure else s),lift

@lru_cache(None)
def constants(T,g,l):
    h=F(g,16)
    hi=le.exp_bound(h)[1]
    e=le.poly_data[T,6][1];f=le.poly_data[T,l][1]
    # Put uncertain p_l only on the difference from the tangent origin.
    return ((e+f*(hi-1))/(1-e)+F(2,GRID)*(1+f)/(1-e),
            (hi-1-h)/(8*(1-e)))

class Lift:
    def __init__(self,L):
        self.L=L; self.cov=Covariance()
        self.Z=[0 for p in le.indices(6)]
        self.H=[[0,0,0] for p in le.indices(12)]
        self.M=[[0]*183 for p in le.indices(L)]
    def append(self,a,b,v):
        need(self.cov.n<2**20 and len(a)==3 and len(b)==61 and max(map(abs,a))<=8 and sum(map(abs,b))<=4,'stream')
        self.cov.append(v)
        z=le.pack(v)-(le.n2(v)<< (65*le.LANE))
        k,sparse=nonzeros(b)
        for i,p in enumerate(le.indices(6)):
            self.Z[i]+=z*le.mon(a,p)
        for i,p in enumerate(le.indices(12)):
            mon=le.mon(a,p)
            if sum(p)>6:self.H[i][0]+=mon
            self.H[i][1]+=mon*k
            self.H[i][2]+=mon*k*k
        for row,p in zip(self.M,le.indices(self.L)):
            w=z*le.mon(a,p)
            for j,t in sparse:row[j]+=t*w
    def project(self,T,u,levels):
        need(T in (1,2) and len(u)==3 and sum(map(abs,u))<=4*T,'query')
        c=le.kernel(u,6,T)[0]
        C=le.dot(c,self.Z)
        drift={}
        for l in levels:
            need(2<=l<=self.L,'degree')
            d=le.kernel(u,l,T)[0]
            rows=[row for row,p in zip(self.M,le.indices(self.L)) if sum(p)<=l]
            drift[l]=[le.dot(col,d)*32**(6-l) for col in zip(*rows)]
        terms=le.indices(6)
        H={p:list(row) for p,row in zip(le.indices(12),self.H)}
        for p,w in zip(terms,self.Z):H[p][0]=(w+le.BASE//2)%le.BASE-le.BASE//2
        coeff=Counter()
        for i,p in zip(c,terms):
            for j,q in zip(c,terms):
                coeff[tuple(a+b for a,b in zip(p,q))]+=i*j
        Es=[sum(co*H[p][j] for p,co in coeff.items()) for j in range(3)]
        totals=[sum(co*H[p][j] for p,co in zip(terms,c)) for j in range(2)]
        return C,drift,Es,totals
    def answer(self,P,T,g,l,cap,r):
        C,drift,(E0,E1,E2),(P0,P1)=P
        encoded=UNIT*C+le.dot(drift[l],axes(r,g))
        d,*N=le.unpack(encoded)[:-1]
        n=self.cov.n
        gram=F(cap,n)+F(le.n2([s*d-n*t for s,t in zip(self.cov.s,N)]),n*d*d)
        a,b=constants(T,g,l)
        E=UNIT**2*(a*a*E0+2*a*b*E1+b*b*E2)
        lower=d-UNIT*(a*P0+b*P1)
        if lower<=0:return (False,tuple(le.cast(t,16*d) for t in N),0),encoded
        return check(d,N,gram*E/lower**2),encoded

def run(dest):
    dest.mkdir(mode=0o700,exist_ok=False)
    rec=(dest/'lift.jsonl').open('x')
    levels=range(2,7)
    report={};max_width=0;mix={}
    for f,family in enumerate(fx.FAMILIES):
        rows=fx.rows(f);st=Lift(6)
        val=[v for a,b,v in rows];wires=[fx.wire(a,b) for a,b,v in rows]
        packs=[le.pack(v)-(le.n2(v)<< (65*le.LANE)) for v in val]
        for n,(a,b,v) in enumerate(rows,1):
            st.append(a,b,v)
            if n not in fx.STOPS:continue
            cap=st.cov.cap()
            k=[sum(map(abs,b)) if sum(t!=0 for t in b)!=1 or max(map(abs,b))!=4 else 0 for a,b,v in rows[:n]]
            mix[family+str(n)]=dict(Counter(k))
            for draw,T,g,u,r in fx.queries(f,n):
                if g==0:
                    P=st.project(T,u,levels)
                    A=[le.dot(a,u) for a,b,v in rows[:n]]
                    B=[le.dot(b,r) for a,b,v in rows[:n]]
                    vals={j:[le.evalp(le.poly_data[T,j][0],t,32)*32**(6-j) for t in A] for j in levels}
                    need(P[2]==[sum(w*w*y**i for w,y in zip(vals[6],k)) for i in range(3)],'energy moments')
                    need(P[3]==[sum(w*y**i for w,y in zip(vals[6],k)) for i in range(2)],'first moments')
                x=fx.request(u,r,g)
                ds=[le.dot(x,key) for key in wires[:n]]
                need(ds==[64*(8*t+g*b) for t,b in zip(A,B)],'wire')
                oracle=dense.prepare([w//64 for w in ds],val[:n])
                J=[sum(abs(t)*atom((1 if t>0 else -1)*z*g) for t,z in zip(b,r) if t) for a,b,v in rows[:n]]
                slope=[x*g*(UNIT//256)+y*(1 if w else 2) for x,y,w in zip(B,J,k)]
                counts=Counter(calls=1);row={}
                for l in levels:
                    (ok,z,width),packed=st.answer(P,T,g,l,cap,r)
                    q=[UNIT*a+c*b for a,c,b in zip(vals[6],vals[l],slope)]
                    need(packed==le.dot(q,packs[:n]) and min(q)>0,'contraction')
                    max_width=max(max_width,width)
                    verdict=oracle.check(z)
                    need(isbf(z) and verdict!=0 and (not ok or verdict==1),'oracle disagreement')
                    name='j6'+str(l)
                    counts[name]+=int(ok)
                    counts[name+'_accurate']+=int(verdict==1)
                    row[name]=[int(ok),verdict,oracle.radius(z),''.join(map(bfhex,z))]
                for tag in ('overall',family,'T'+str(T),'n'+str(n),'g'+str(g),str(n)+'-g'+str(g)):
                    report.setdefault(tag,Counter()).update(counts)
                rec.write(json.dumps([family,n,draw,T,g,row],sort_keys=True,separators=(',',':'))+'\n')
    rec.close()
    need(report['overall']['calls']==864,'calls')
    obj=dict(receipt_sha256=hashlib.sha256((dest/'lift.jsonl').read_bytes()).hexdigest(),
        counts=report,observed_max_radical_input_bits=max_width,unexpected_false_certificates=0,groups=mix,
        slots={'j6'+str(l):65*(84+183*comb(3+l,l))+2080+455*3-84 for l in levels})
    (dest/'lift.json').write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')
    print('PASS',obj['receipt_sha256'])
if __name__=='__main__':run(Path(sys.argv[1]))
