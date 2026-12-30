"""Post-transfer, exploratory error refinement on the *unchanged* J vectors.
Recheck radii by intervals, and BF16 casting against immediate grid neighbors."""
import json,sys,hashlib
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from math import comb
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lantern as le, fixtures as fx, dense, challenge
import lift as j
from replay import bfhex,isbf
from energy import check
need=le.require
def verify(d,N,z,R2,oracle):
    # The dense oracle stores enclosures of 2^133*(true numerator) and 16*D.
    right=((oracle._d-oracle._a)*le.S*d)**2
    left=sum((abs(16*d*t-le.S*w*oracle._d)+16*d*u+le.S*abs(w)*oracle._a)**2
             for w,t,u in zip(N,oracle._n,oracle._e))
    need(left*R2.denominator<=right*R2.numerator,'false radius')
    # Nearest representable magnitude on each side (smaller spacing below a power of two).
    need(isbf(z),'format')
    for w,v in zip(N,z):
        a=abs(v);gap=1<<max(0,a.bit_length()-8)
        prev=gap//2 if gap>1 and a==128*gap else gap
        err=le.S*abs(w)-a*16*d
        need(w*v>=0 and -8*d*prev<=err<=8*d*gap,'BF16 nearest')
        if err in (-8*d*prev,8*d*gap):need((a//gap)%2==0,'BF16 tie')

class Charges:
    def __init__(self):
        self.H=[[0]*122 for p in le.indices(12)]
    def append(self,a,b,copies):
        k,lift=j.nonzeros(b)
        if not k:return
        nz=[(i-61,t*copies) for i,t in lift if i>=61]
        for p,row in zip(le.indices(12),self.H):
            w=le.mon(a,p)
            for i,t in nz:row[i]+=w*t
    def contract(self,T,u):
        m=le.indices(6)
        c=le.kernel(u,6,T)[0]
        sq=Counter()
        for t,p in zip(c,m):
            for v,w in zip(c,m):
                sq[tuple(a+b for a,b in zip(p,w))]+=t*v
        lin=dict(zip(m,c))
        results=[]
        for coeff in (lin,sq):
            weights=[coeff.get(p,0) for p in le.indices(12)]
            results.append([le.dot(weights,col) for col in zip(*self.H)])
        return results
def solve(st,P,R,T,g,r,l,cap,oracle):
    C,drift,(E0,E1,E2),(P0,P1)=P
    s=j.axes(r,g)
    d,*N=le.unpack(j.UNIT*C+le.dot(drift[l],s))[:-1]
    n=st.cov.n
    G=F(cap,n)+F(le.n2([v*d-n*w for v,w in zip(st.cov.s,N)]),n*d*d)
    a,b=j.constants(T,g,l)
    r0,r1=R
    need(min(r0+r1)>=0 and sum(r0)==P1 and sum(r1)==E1,'per-axis scalar check')
    # A(d)/(2 L6), with 2/GRID outward correction, also capped by the common bound.
    L=1-le.poly_data[T,6][1]
    t=[min(4*b,F(w+2,2*j.GRID)/L) for w in s[61:]]
    i0=j.UNIT*(a*P0+b*P1)
    i1=j.UNIT*(a*P0+le.dot(t,r0)/4)
    v0=j.UNIT**2*(a*a*E0+2*a*b*E1+b*b*E2)
    v1=j.UNIT**2*(a*a*E0+le.dot([x*(2*a+x) for x in t],r1)/4)
    need(i1<=i0 and min(v0,v1)>=0 and i0<d,'lower bound')
    R2=G*min(v0,v1)/(d-i1)**2
    ok,z,width=check(d,N,R2)
    verify(d,N,z,R2,oracle)
    verdict=oracle.check(z)
    need(verdict!=0 and (not ok or verdict==1),'wrong acceptance')
    return [int(ok),verdict,oracle.radius(z),''.join(map(bfhex,z))],width
def run(dest):
    dest.mkdir(mode=0o700,exist_ok=False)
    lines=(dest/'directional.jsonl').open('x')
    levels=(3,4,6)
    report={};max_width=0
    for route in ('initial','plain','two_cell'):
        for f,family in enumerate(fx.FAMILIES):
            init=route=='initial'
            rows=fx.rows(f) if init else challenge.data(f)
            st=j.Lift(6);q=Charges();ks=[];vs=[]
            for n,(a,b,v) in enumerate(rows,1):
                rep=256 if route=='two_cell' and n<=2 else 1
                q.append(a,b,rep)
                for _ in range(rep):
                    st.append(a,b,v)
                    ks.append(fx.wire(a,b));vs.append(v)
                if n not in (fx.STOPS if init else (128,512)):continue
                cap=st.cov.cap()
                for draw,T,g,u,r in fx.queries(f if init else f+9,n):
                    if not g:P=st.project(T,u,levels);R=q.contract(T,u)
                    query=fx.request(u,r,g)
                    oracle=dense.prepare([le.dot(query,k)//64 for k in ks],vs)
                    counts=Counter(calls=1);row={}
                    for l in levels:
                        entry,width=solve(st,P,R,T,g,r,l,cap,oracle)
                        max_width=max(max_width,width)
                        name='d6'+str(l)
                        counts[name]+=entry[0];counts[name+'_accurate']+=int(entry[1]==1)
                        row[name]=entry
                    for tag in (route,route+'_'+family,route+'_g'+str(g),route+'_n'+str(n)):
                        report.setdefault(tag,Counter()).update(counts)
                    lines.write(json.dumps([route,family,n,draw,T,g,row],sort_keys=True,separators=(',',':'))+'\n')
    lines.close()
    need([report[k]['calls'] for k in ('initial','plain','two_cell')]==[864,432,432],'calls')
    obj=dict(receipt_sha256=hashlib.sha256((dest/'directional.jsonl').read_bytes()).hexdigest(),
        counts=report,observed_max_radical_input_bits=max_width,unexpected_false_certificates=0,
        containment_checks=1728*3,neighbor_checks=1728*3*64,
        slots={'d6'+str(l):65*(84+183*comb(3+l,l))+2080+455*3-84+455*122 for l in levels})
    (dest/'directional.json').write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')
    print('PASS',obj['receipt_sha256'])
if __name__=='__main__':run(Path(sys.argv[1]))
