"""A smaller family. No powers above three. The only exact side list is at most two high-multiplicity atoms."""
from pathlib import Path
import sys,collections,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import study as st
from gate import *
class Compact(Summary):
    def __init__(self,u,degree=3):
        super().__init__(u,degree)
        self.bank=self.bank[:max(2,degree)+1]
        self.hot=[]
    def append(self,A,b,v,mult=1):
        if mult==1:return super().append(A,b,v,mult)
        need(len(self.hot)<2 and type(mult)==int and mult==256 and self.n+mult<=2**20 and len(A)==3 and len(b)==61 and len(v)==64 and all(type(x)==int for x in (*A,*b,*v)) and max(map(abs,A))<=8 and sum(map(abs,b))<=4 and max(map(abs,v))<=16,'hot')
        self.n+=mult
        self.hot.append((mult*expunit(8*dot(A,self.u)),b,v))
    def hot_terms(self,g,r):
        total=cost=0
        for a,b,v in self.hot:
            z=g*dot(b,r)
            total+=a*expunit(z)*pack([1,*v])
            cost+=a*(2+ceil(6*Q,AMIN))
        return unpack(total),cost
    def vote(self,X,hot,d,g,k):
        co,c0,c2=approx(d,g,k)
        m=self.m
        rho=c0*c0*m+(2*c0*c2+256*c2*c2)*X[2][0]
        ((Dh,*Nh),extra)=hot
        D,*N=[dot(co,col)+t for col,t in zip(zip(*X[:d+1]),[Dh,*Nh],strict=True)]
        Z=[cast(v,16*D) for v in N]
        b=norm([m*(K*t-1600*D*z) for t,z in zip(N,Z)])
        h=norm([K*t-1600*m*z for t,z in zip(self.U,Z)])+up((160*m)**2*norm2(Z))
        margin=math.isqrt((160*m*D)**2*norm2(Z))-b
        debit=up(m*rho*(h*h+K*K*self.cap))
        charge=extra*m*(128*K+up(1760**2*norm2(Z)))
        slack=margin-debit-charge
        need(len(X)>=d+1 and rho>=0 and D>0,'contract')
        return dict(k=k,degree=d,z=encode(Z),slack=slack,accept=slack>=0 and D>extra and (D-extra)**2>m*rho,cap=self.cap,c0=c0,c2=c2,hot=len(self.hot),rho=rho,m=m,D=D)
def go(parent,path):
    st.setup(parent);path.mkdir(exist_ok=False)
    with (path/'cubic.jsonl').open('x') as out:
        for key,rows,qs in st.groups():
            counts=collections.Counter()
            for draw,T,g,u,r in qs:
                if g==0:
                    bank=Compact(u)
                    for row in rows:bank.append(*row)
                    bank.seal()
                    X=bank.project(r)
                hot=bank.hot_terms(g,r);chain=[]
                for d in (1,2,3):
                    vals=[bank.vote(X,hot,d,g,k) for k in ((0,) if d==1 and g==16 else (0,2,8,32,128,512))]
                    chain.append(max(vals,key=lambda t:t['slack']))
                best=next((w for w in chain if w['accept']),chain[-1])
                counts[best['degree'] if best['accept'] else 0]+=1
                out.write(json.dumps(dict(key=[*key,draw,T,g],direction=u,per_degree=[int(v['accept']) for v in chain],counts=[len(b) for b in bank.bank],**best),separators=(',',':'))+'\n')
            out.flush()
            print(key,counts,flush=True)
if __name__=='__main__':go(*map(Path,sys.argv[1:]))
