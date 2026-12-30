"""Separate exploratory tier, using the original 864 fixtures. Standard library only."""
import sys,json,hashlib
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from functools import lru_cache
from math import comb,isqrt
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lantern as le, fixtures as fx, dense
from replay import bfhex,isbf
need=le.require
def rootup(k,p=3):
    for _ in range(p):
        j=isqrt(k);k=j+(j*j!=k)
    return k
class Covariance:
    def __init__(self):
        self.g=[[0]*(i+1) for i in range(64)]
        self.s=[0]*64
        self.n=0
    def append(self,v):
        self.n+=1
        for i,t in enumerate(v):
            self.s[i]+=t
            row=self.g[i]
            for j in range(i+1):row[j]+=t*v[j]
    def cap(self):
        # max eigenvalue of n sum(V V')-sum(V)sum(V)' in stored units.
        a=[[self.n*self.g[max(i,j)][min(i,j)]-self.s[i]*self.s[j] for j in range(64)] for i in range(64)]
        tr=sum(r[i] for i,r in enumerate(a))
        for _ in range(3):a=[[le.dot(x,y) for x in a] for y in a]
        return min(tr,rootup(max(sum(map(abs,row)) for row in a)))
@lru_cache(None)
def bands(T,g,m,l):
    # Grid for t=A/32 and delta=g*B/256 follows from the storage contract.
    low=top=None;qmax=0
    cm=le.poly_data[T,m][0];cl=le.poly_data[T,l][0]
    for i in range(-32*T,32*T+1):
        a=(768+g*g)*le.evalp(cm,i,32)
        b=3*g*le.evalp(cl,i,32)*32**(m-l)
        for j in range(-16,17):
            q=a+b*j
            if q<=0:return None
            qmax=max(qmax,q)
            w,v=le.exp_bound(F(8*i+g*j,256))
            if low is None or w<q*low:low=w/q
            if top is None or v>q*top:top=v/q
    return le.tile(low,top),qmax

def guarded(stats,mult,qmax,Lambda,n,trace=True):
    # Use directional scatter in place of total scatter.
    d,*v=stats;C=v.pop()
    sc=d*C-le.n2(v)
    need(sc>=0,'scatter')
    k=mult if trace else None
    if sc>0:
        ks=mult*F(Lambda*qmax*d,n*sc)
        k=min(k,ks) if trace else ks
    else:
        # Positive weights imply that the covariance vanishes.
        need(Lambda==0,'constant values')
        k=mult
    return le.decide(stats,k)

def run(dest):
    dest.mkdir(mode=0o700,exist_ok=False)
    cases=[(4,4),(5,5),(6,2),(6,3),(6,4),(6,5),(6,6)]
    report={};slots={};bits=Counter()
    def save(family,n,draw,T,g,oracle,stats):
        row={};counts=Counter(calls=1)
        for name,(ok,z) in stats.items():
            need(isbf(z),'cast')
            verdict=oracle.check(z)
            need(verdict!=0 and (not ok or verdict==1),'oracle disagreement')
            counts[name]+=int(ok)
            counts[name+'_accurate']+=int(verdict==1)
            row[name]=[int(ok),verdict,oracle.radius(z),''.join(map(bfhex,z))]
        for tag in ('overall',family,'T'+str(T),'n'+str(n),'g'+str(g)):
            report.setdefault(tag,Counter()).update(counts)
        rec.write(json.dumps([family,n,draw,T,g,row],sort_keys=True,separators=(',',':'))+'\n')
    rec=(dest/'explore.jsonl').open('x')
    for f,family in enumerate(fx.FAMILIES):
        rows=fx.rows(f);cov=Covariance()
        st=le.Sketch(6) # A superset for the ablation. Only sliced moments used by each rule.
        val=[v for a,b,v in rows];wires=[fx.wire(a,b) for a,b,v in rows]
        packs=list(map(le.pack,val))
        for n,(a,b,v) in enumerate(rows,1):
            st.append(a,b,v);cov.append(v)
            if n not in fx.STOPS:continue
            cap=cov.cap()
            for draw,T,g,u,r in fx.queries(f,n):
                if g==0:
                    A=[le.dot(a,u) for a,b,v in rows[:n]]
                    B=[le.dot(b,r) for a,b,v in rows[:n]]
                    proj={}
                    for j in range(2,7):
                        c,_,_=le.kernel(u,j,T)
                        select=[row for key,row in zip(le.indices(6),st.core) if sum(key)<=j]
                        raw=[le.dot(c,col) for col in zip(*select)]
                        proj[j]=(raw[0],le.dot(raw[1:],r))
                x=fx.request(u,r,g)
                ds=[le.dot(x,k) for k in wires[:n]]
                need(ds==[64*(8*t+g*b) for t,b in zip(A,B)],'wire')
                oracle=dense.prepare([w//64 for w in ds],val[:n])
                checks={}
                for m,l in cases:
                    name=str(m)+str(l)
                    band=bands(T,g,m,l)
                    terms=comb(3+m,m)+61*comb(3+l,l)
                    slots[name]=dict(trace=66*terms,both=66*terms+2080,spectral=65*terms+2080)
                    if band is None:continue
                    fac,qmax=band
                    enc=(768+g*g)*proj[m][0]+3*g*proj[l][1]*32**(m-l)
                    # Recompute directly in harness, never used for delivery.
                    c=le.poly_data[T,m][0];d=le.poly_data[T,l][0]
                    q=[(768+g*g)*le.evalp(c,t,32)+3*g*b*le.evalp(d,t,32)*32**(m-l) for t,b in zip(A,B)]
                    need(min(q)>0 and max(q)<=qmax and enc==le.dot(q,packs[:n]),'mixed contraction')
                    stat=le.unpack(enc)
                    t=le.decide(stat,fac)
                    s=guarded(stat,fac,qmax,cap,n,False)
                    both=guarded(stat,fac,qmax,cap,n)
                    need(both[0]==(t[0] or s[0]) and both[1]==s[1]==t[1],'monotone')
                    checks['t'+name]=t;checks['s'+name]=s;checks['b'+name]=both
                    bits['D']=max(bits['D'],stat[0].bit_length())
                    bits['N']=max(bits['N'],max(w.bit_length() for w in stat[1:-1]))
                    bits['C']=max(bits['C'],stat[-1].bit_length())
                    bits['scatter']=max(bits['scatter'],(stat[-1]*stat[0]-le.n2(stat[1:-1])).bit_length())
                save(family,n,draw,T,g,oracle,checks)
    rec.close()
    need(report['overall']['calls']==864,'expected queries')
    obj=dict(receipt_sha256=hashlib.sha256((dest/'explore.jsonl').read_bytes()).hexdigest(),
             slots=slots,counts=report,observed_max_bits=bits,unexpected_false_certificates=0,
             excluded_ranges=[[m,l,T,g] for m,l in cases for T in (1,2) for g in fx.GAINS if not bands(T,g,m,l)])
    (dest/'explore.json').write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')
    print('PASS',obj['receipt_sha256'])
if __name__=='__main__':run(Path(sys.argv[1]))
