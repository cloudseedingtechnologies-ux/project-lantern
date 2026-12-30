"""A second, continuum-valid certificate. No squared-value tensor channel.
Each reported degree pair is evaluated using a view of shared superset arrays.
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
need=le.require
GRID=1<<20

@lru_cache(None)
def envelope(T,g,l):
    h=F(g,16)
    e=le.poly_data[T,6][1];f=le.poly_data[T,l][1]
    lo=(1-f*h)/(1+e)
    hi=(le.exp_bound(h)[1]-h+f*h)/(1-e)
    center=(lo+hi)/2
    alpha=(GRID*center+F(1,2))//1
    a=F(alpha,GRID)
    gamma=max(hi-a,a-lo)
    return alpha,gamma

def check(d,N,R2):
    # R2 is the squared Euclidean error radius on 16*y. Use the exact delivered cast.
    need(d>0 and R2>=0 and len(N)==64,'domain')
    z=tuple(le.cast(t,16*d) for t in N)
    W=100*(16*d)**2*le.n2(z)
    X=sum((99*t*le.S-1600*d*j)**2 for t,j in zip(N,z))
    Y=(99*d*le.S)**2*R2.numerator
    b=R2.denominator
    H=b*(W-X)-Y
    width=max(b*W,b*X+Y,1).bit_length()
    need(max(H*H,4*b*X*Y)<1<<(2*width),'width')
    return H>=0 and H*H>=4*b*X*Y,z,width

class Bank:
    # A single deployed setting uses only the selected l. The sweep shares the superset.
    def __init__(self):
        self.cov=Covariance()
        self.H=[0]*len(le.indices(12))
        self.B=[[0]*62 for p in le.indices(6)]
    def append(self,a,b,v):
        need(self.cov.n<2**20 and len(a)==3 and len(b)==61 and max(map(abs,a))<=8 and sum(map(abs,b))<=4,'stream')
        self.cov.append(v)
        z=le.pack(v)% (le.BASE**65)
        if z>=le.BASE**65//2:z-=le.BASE**65
        nz=[(j,t) for j,t in enumerate(b) if t]
        for i,p in enumerate(le.indices(12)):
            if sum(p)>6:self.H[i]+=le.mon(a,p)
        for block,p in zip(self.B,le.indices(6)):
            w=z*le.mon(a,p)
            block[0]+=w
            for j,t in nz:block[1+j]+=t*w
    def project(self,T,u,r,levels):
        need(T in (1,2) and len(u)==3 and sum(map(abs,u))<=4*T and len(r)==61 and max(map(abs,r))<=4,'query')
        c=le.kernel(u,6,T)[0]
        C=le.dot(c,[row[0] for row in self.B])
        drift={}
        for l in levels:
            d=le.kernel(u,l,T)[0]
            rows=[row for row,p in zip(self.B,le.indices(6)) if sum(p)<=l]
            drift[l]=le.dot(r,[le.dot(col,d) for col in list(zip(*rows))[1:]])*32**(6-l)
        terms=le.indices(6)
        def unpack0(x):return (x+le.BASE//2)%le.BASE-le.BASE//2
        H={p:unpack0(row[0]) for p,row in zip(terms,self.B)}
        H.update({p:w for p,w in zip(le.indices(12),self.H) if sum(p)>6})
        energy=sum(i*j*H[tuple(a+b for a,b in zip(p,q))]
                   for i,p in zip(c,terms) for j,q in zip(c,terms))
        return C,drift,energy,unpack0(C)
    def answer(self,P,T,g,l,cap):
        need(type(g)==int and 0<=g<=16,'gain')
        C,drift,energy,total=P
        alpha,gamma=envelope(T,g,l)
        packed=alpha*C+(GRID//256)*g*drift[l]
        d,*N=le.unpack(packed)[:-1]
        n=self.cov.n
        # cap >= || n sum VV' - sum(V)sum(V)' ||op
        gram=F(cap,n)+F(le.n2([s*d-n*t for s,t in zip(self.cov.s,N)]),n*d*d)
        err=GRID*gamma
        lower=d-err*total
        need(lower>0 and total>0 and total**2<=n*energy,'lower bound')
        R2=gram*err**2*energy/lower**2
        return check(d,N,R2),packed

def run(dest):
    dest.mkdir(mode=0o700,exist_ok=False)
    rec=(dest/'energy.jsonl').open('x')
    levels=range(2,7)
    report={};max_width=0
    for f,family in enumerate(fx.FAMILIES):
        rows=fx.rows(f);st=Bank()
        val=[v for a,b,v in rows];wires=[fx.wire(a,b) for a,b,v in rows]
        packs=[le.pack(v)-(le.n2(v)<< (65*le.LANE)) for v in val]
        for n,(a,b,v) in enumerate(rows,1):
            st.append(a,b,v)
            if n not in fx.STOPS:continue
            cap=st.cov.cap()
            for draw,T,g,u,r in fx.queries(f,n):
                if g==0:
                    P=st.project(T,u,r,levels)
                    A=[le.dot(a,u) for a,b,v in rows[:n]]
                    B=[le.dot(b,r) for a,b,v in rows[:n]]
                    vals={j:[le.evalp(le.poly_data[T,j][0],t,32)*32**(6-j) for t in A] for j in levels}
                    need(P[2:]==(le.n2(vals[6]),sum(vals[6])),'scalar twelfth moment')
                x=fx.request(u,r,g)
                ds=[le.dot(x,k) for k in wires[:n]]
                need(ds==[64*(8*t+g*b) for t,b in zip(A,B)],'wire')
                oracle=dense.prepare([w//64 for w in ds],val[:n])
                counts=Counter(calls=1);row={}
                for l in levels:
                    (ok,z,width),packed=st.answer(P,T,g,l,cap)
                    alpha,_=envelope(T,g,l)
                    q=[alpha*a+(GRID//256)*g*c*b for a,c,b in zip(vals[6],vals[l],B)]
                    need(packed==le.dot(q,packs[:n]),'contraction')
                    max_width=max(max_width,width)
                    verdict=oracle.check(z)
                    need(isbf(z) and verdict!=0 and (not ok or verdict==1),'oracle disagreement')
                    name='e6'+str(l)
                    counts[name]+=int(ok)
                    counts[name+'_accurate']+=int(verdict==1)
                    row[name]=[int(ok),verdict,oracle.radius(z),''.join(map(bfhex,z))]
                for tag in ('overall',family,'T'+str(T),'n'+str(n),'g'+str(g)):
                    report.setdefault(tag,Counter()).update(counts)
                rec.write(json.dumps([family,n,draw,T,g,row],sort_keys=True,separators=(',',':'))+'\n')
    rec.close()
    need(report['overall']['calls']==864,'calls')
    obj=dict(receipt_sha256=hashlib.sha256((dest/'energy.jsonl').read_bytes()).hexdigest(),
        counts=report,observed_max_radical_input_bits=max_width,unexpected_false_certificates=0,
        slots={'e6'+str(l):65*(84+61*comb(3+l,l))+2080+455-84 for l in levels})
    (dest/'energy.json').write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')
    print('PASS',obj['receipt_sha256'])
if __name__=='__main__':run(Path(sys.argv[1]))
