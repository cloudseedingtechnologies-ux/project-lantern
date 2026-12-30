"""Retrospective variant, kept out of the registered comparison. No data or labels."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reader211 import p,lane,require,GATE,run as main
B=1950
MASK=(1<<B)-1
S=608
K=52
g=5616
class Meter:
    def __init__(self):
        self.adds=self.prods=self.bits=0
    def L(self,x):
        self.bits=max(self.bits,x.bit_length())
        return lane(x)
    def add(self,x,y):
        self.adds+=1
        return self.L(x+y)
    def mul(self,x,y):
        self.prods+=1
        return self.L(x*y)
    def dot(self,x,y):
        s=self.mul(x[0],y[0])
        for j in range(1,len(x)):s=self.add(s,self.mul(x[j],y[j]))
        return s
def table(M):
    c=[];f=1
    for j in range(K,0,-1):
        f=M.mul(f,j)
        c.append(M.L(f<<(g-2*B)))
    return c
def weight(j,t,coeff,M):
    if not j:return (0,0,coeff[-1])
    a=M.mul(t,j)
    x,y,z=0,0,1<<(g-2*B)
    for i,c in enumerate(coeff):
        # Empty limbs are proved by the minimum trailing zero count.
        h=M.mul(a,z)
        if i>=12:
            m=M.mul(a,y)
            if i>=25:
                l=M.mul(a,x)
                m=M.add(m,l>>B)
                x=((l&MASK)|((m&((1<<149)-1))<<B))>>149
            else:x=((m&((1<<149)-1))<<(B-149))
            h=M.add(h,m>>B)
            y=((m&MASK)>>149)|((h&((1<<149)-1))<<(B-149))
        else:y=(h&((1<<149)-1))<<(B-149)
        z=M.add(c,h>>149)
    return (x,y,z)
def unpack(V,M):
    q=M.add(V,1<<(S-1))
    return M.add(q&((1<<S)-1),-(1<<(S-1))),q>>S
def deep(d,n,t):
    require(0<t<=1<<38,'domain')
    M=Meter();A=M.add;P=M.mul
    coeff=table(M)
    W=[weight(j,t,coeff,M) for j in range(7)]
    # Upper 2222 bits, next 1260 bits. Lower 2360 are used only for the margin.
    H=[(z<<280)|(y>>1670) for x,y,z in W]
    L=[(y>>410)&((1<<1260)-1) for x,y,z in W]
    den=M.dot(d,H)
    require(den>=1<<2221 and L[0]==0,'mass')
    near=True;words=[];flips=0
    gram=[0]*7;nz=[0]*4;norm=0
    for a in n:
        num=M.dot(a,H)
        k=p.round_index(num,den);z=p.unit(k)
        ll=A(z,p.unit(k-1));hh=A(z,p.unit(k+1))
        l=A(num<<1,-P(ll,den));h=A(P(hh,den),-(num<<1))
        require(min(l,h)>=0 and max(l,h)>=den,'round')
        if min(l,h)<=GATE:
            b=ll if l<=h else hh
            C=[A(v<<1,-P(b,u))for v,u in zip(a,d)]
            if any(C):
                u=A((l if l<=h else -h)<<1260,M.dot(C[1:],L[1:]))
                if abs(u)<=GATE:near=False
                elif (u<0)==(l<=h):
                    k=A(k,-1 if l<=h else 1);flips+=1
            else:require(k%2==0,'tie')
        require(abs(k)<=0x3f80,'rank')
        words.append(k if k>=0 else 32768-k);z=p.unit(k)
        R=[A(a[j],a[j+1]<<S)for j in (0,2,4)]+[a[6]]
        norm=A(norm,P(z,z))
        for j in range(4):
            nz[j]=A(nz[j],P(R[j],z))
            for i in range(j+1):
                gram[i+j]=A(gram[i+j],P(R[i],R[j])<<(i!=j))
    # Recombine the three fields of each square with its neighbors.
    f=[]
    for j in range(6):
        x,r=unpack(gram[j],M);y,v=unpack(r,M)
        f.extend([x,y]);gram[j+1]=A(gram[j+1],v)
    f.append(gram[6])
    lin=[]
    for j in range(3):lin.extend(unpack(nz[j],M))
    lin.append(nz[-1])
    u=[A(P(200,a),-P(P(100,norm),b))for a,b in zip(lin,d)]
    f=[P(-99,a)for a in f]
    for i in range(7):
        for j in range(7):f[i+j]=A(f[i+j],P(d[i],u[j]))
    # Absolute height established from the input contract. The check is diagnostic.
    require(sum(map(abs,f))<1<<601,'height')
    accu=[0,0,0]
    for j in range(13):
        w=W[j]if j<7 else weight(j,t,coeff,M)
        for r in range(3):accu[r]=A(accu[r],P(f[j],w[r]))
    for r in (0,1):
        accu[r+1]=A(accu[r+1],accu[r]>>B)
        accu[r]&=MASK
    a,b,c=accu
    pos=c>0 or (c==0 and (b>0 or a>=(1<<602)))
    neg=c<-1 or (c==-1 and (b<MASK or a<(1<<B)-(1<<602)))
    sign=1 if pos or not any(f)else -1 if neg else 0
    result='HOLD' if not near or not sign else 'YES' if sign>0 else 'NO'
    return tuple(words),result,int(near),M,flips,f,accu
def choose(bank,t,rom):
    if not 0<abs(t)<=1<<38:
        w,v,n,*_=main(bank,t,rom)
        return w,v[-1],n,None,None,None,None
    rows=bank if t>0 else bank[::-1]
    return deep([a[0]for a in rows],list(zip(*(a[1:]for a in rows))),abs(t))
