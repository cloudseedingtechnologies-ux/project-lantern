"""Tighter post-hoc radius and a limitation of all one-triplet Q160 gates."""
import sys,json
from pathlib import Path
from fractions import Fraction as F
from math import gcd
from decimal import Decimal,localcontext
sys.path.insert(0,str(Path(__file__).resolve().parent))
from extension import Composed
from anchors import rn,Q,A,R,up,need
from ref.judge import classify
from checks.reread import _exp_grid,verify
from experiment import gate,Groups
from boundary import witness
import panel
import hashlib
class Tight(Composed):
    def __init__(self):
        super().__init__(10)
        k=5
        s=1+F(1,2*Q)
        need(F(64,63)*s**k<F(33,32),'suffix')
        z=F(11,4)*(self.init+F(k,2))+F(33,32)*F(k,2)
        self.radius=up(z.numerator,z.denominator)
        need(self.radius==14,'radius')
        head=bytes([k,*self.widths])+self.radius.to_bytes(24,'big')
        self.rom=head.ljust(128,b'\0')+self.rom[128:]

def vals(p,q):
    w=[0]*63+[0x3f80]
    return [(0,0,panel.sign(w),p),(0,1,w,q)]
def run(p,q,t,trip):
    rows=vals(p,q)
    s=Groups()
    for x in rows:s.append(x)
    words,ms=gate(s.get(),t,trip)
    ok=min(ms)>=0
    verify(rows,t,trip,words,ok)
    j=classify(rows,t)
    need(j.feasible and words==j.nearest and words[-1]==1,'nearest')
    return dict(bracket=trip,pass10=ok,actual_ppq=j.evaluate(words)[1],smallest_margin=min(ms))
def grid():
    # Use decimals to suggest identities. Accept only exact integer interval proofs.
    S=11<<133
    with localcontext() as ctx:
        ctx.prec=75
        for q in range(25,600):
            for p in range(q+1,2*q):
                if gcd(p,q)!=1:continue
                d=(S-10)*q;n=(S+10)*p
                x=Decimal(n)/d
                y=x.ln()*A
                t=int(y)+1
                if t-y>Decimal(1)/1500:continue
                a,b=_exp_grid(t,320,96)
                u,v=divmod(n*Q,d)
                if not v or a!=u or b!=u+1:continue
                # At floor(y), y is measured in query units. Prove X strictly above n/d.
                low=high=term1=term2=1<<320
                for k in range(1,97):
                    term1=term1*t//(A*k);term2=up(term2*t,A*k)
                    low+=term1;high+=term2
                high+=1
                if d*low<=n<<320 or not (u<<160<low<=high<(u+1)<<160):continue
                need(u*q>p*Q and d*u<n*Q,'infeasible endpoint')
                proof=run(p,q,t,(u,u,u+1))
                need(not proof['pass10'],'one tick')
                return dict(n=p,d=q,T=t,lo320=low,hi320=high,gate=proof,proposals_before_proof='decimal, selection only')
    raise ArithmeticError('no straddler')
def main():
    w=witness();q=Tight()
    a=run(w['n'],w['d'],w['T'],q.bracket(w['T'])[0])
    need(a['pass10'] and w['triplet'][1]==a['bracket'][1] and a['actual_ppq']==w['error_ppq'],'repair')
    facts=[]
    for rho,base in ((18,F(99988,10**6)),(14,F(9999,100000))):
        u=24*F(rho,Q-rho)*F(11,10)*(1<<133)
        need(base+F(16,5)*u<F(1,10),'conditional completeness')
        facts.append(dict(radius=rho,eta=str(base),relative_variation=str(u)))
    for a0 in range(-48,49):
        for z in (0,1,1<<63,R-1):
            need(rn(a0*R+z,6*R)==rn(2*a0+int(z!=0),12),'rounding')
    print(json.dumps(dict(original=w,corrected=a,tight=q.info(),guarantees=facts,grid=grid()),indent=2,sort_keys=True))
if __name__=='__main__':main()
