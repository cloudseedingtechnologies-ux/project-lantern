"""Follow-up design after freezing the split algorithm. Pythagorean contacts
with two active coordinates. No prior straddle choices, known decision formula.
"""
from decimal import Decimal,localcontext
import json,csv,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from split import try_split
from bounded import *
from finish import finish
from ref import full
from checks import projective
from prior import panel
def generate():
    with localcontext() as ctx:
        ctx.prec=100
        for pol in [(-2,0,1),(-4,1,1),(-3,-1,0,1)]:
            # Pick ticks only. Sides independently tested in the evaluator.
            x=Decimal(15)/10
            for _ in range(20):x-=sum(c*x**j for j,c in enumerate(pol))/sum(c*j*x**(j-1) for j,c in enumerate(pol) if j)
            t=int(x.ln()*A);co=[1]
            for m in range(1,6//(len(pol)-1)+1):
                g=[0]*(len(co)+len(pol)-1)
                for i,v in enumerate(co):
                    for j,k in enumerate(pol):g[i+j]+=v*k
                co=g
                for u,v,r in [(3,4,5),(5,12,13),(7,24,25),(8,15,17)]:
                    for sign in (-1,1):
                        a,b=sign*u,v
                        for kind,(c,d) in [('out',(a,b)),('in',(-a,-b)),('tan',(-b,a))]:
                            for i in (0,1):
                                for j in (-144,-47):
                                    rows=[]
                                    def word2(h,k):return [0]*62+[(abs(z)+(32768 if z<0 else 0)) for z in (h,k)]
                                    def add(power,degree,sgn):
                                        h,k=100*r+10*a,10*b
                                        n=max((h+254)//255,(k+254)//255)
                                        for l in range(n):
                                            rows.append((power,degree,word2(min(h,255),min(k,255)),1))
                                            h,k=max(0,h-255),max(0,k-255)
                                        rows.extend([(power,degree,word2(c*sgn,d*sgn),1),(power,degree,[0]*64,99*r-n-1)])
                                    add(0,0,0)
                                    for e,q in enumerate(co):
                                        for h in range(abs(q).bit_length()):
                                            if abs(q)>>h&1:add(j+h,e,sg(q))
                                    T=(t+i)*(-1 if j==-47 else 1)
                                    if T<0:rows=[(power,6-e,w,l) for power,e,w,l in rows]
                                    yield pol,m,a,b,r,kind,i,j,rows,T
def run(path):
    front=Front()
    with open(path,'x') as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow('key poly order a b r direction side level tick feasible guard fixed split over contact projective adaptive bits referee_bits peak words'.split())
        for pol,m,a,b,r,kind,i,j,rows,T in generate():
            bank,D,N=data(rows,T);trip=front.trip(T)
            first=surface(D,N,T,trip)
            w,_,s,_,_=first
            safe=guard(D,N,trip[1],w)
            other=try_split(D,N,T,trip)
            x,verdict,info=finish(D,N,T,trip,first)
            pv,pok,_=projective.audit(bank,T,trip)
            nearest,feasible,bits=full.solve(rows,T)
            need(nearest==w==x==tuple([0]*62+[1,0]) and verdict==feasible,'nearest')
            need(not safe or feasible,'guard')
            need(not pok or (pv==nearest and feasible),'projective')
            # Independently certify the side by positive derivative on [1,e].
            l,_,h=refine(T,384)
            def test(x):return sum(k*x**z << (384*(len(pol)-1-z)) for z,k in enumerate(pol))
            need(sg(test(l))==sg(test(h))==2*i-1,'side')
            truth=kind!='tan' and (2*i-1)**m*(1 if kind=='in' else -1)>0
            need(truth==feasible,'formula')
            if other:
                direct,s2,peak,_,_,over=other
                need(s is None,'pair')
            else:direct,s2,peak,over=0,s,0,0
            need(s2=='?' or (s2>=0)==feasible,'split')
            key=hashlib.sha256(panel.canonical(T,rows)).hexdigest()
            wr.writerow([key,str(pol),m,a,b,r,kind,i,j,T,int(feasible),int(safe),'?' if s==None else s,s2,over,direct,int(pok),int(verdict),info[0],bits,peak,''.join('%04x'%z for z in x)])
if __name__=='__main__':run(sys.argv[1])
