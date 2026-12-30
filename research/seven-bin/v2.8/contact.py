"""Separate higher-order challenge after the fixed two-tier replay.
Coefficients are in minimum BF16 units. Only the shift rule sees the bank.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from replay import *
import final_arm,gram
from math import comb
from collections import Counter
def samples():
    # Let u=x-1, g=2(1+x)^3. H=u^2+g^2+W, F=H-2u^2, G=2ug.
    # H^2-F^2-G^2 = 4u^2 W. Use W=u^6, -u^6, 0, and (3-x)u^5.
    for tail in ('positive','negative','zero','mixed'):
        r=[]
        for j in range(7):
            a=(1,-2,1,0,0,0,0)[j]
            w=(-1)**j*comb(6,j)
            def c(i):return comb(3,i) if 0<=i<=3 else 0
            if tail=='negative':w=-w
            if tail=='zero':w=0
            if tail=='mixed':w=-(w)+(-1)**(5-j)*2*comb(5,j) if j<=5 else -1
            H=a+4*comb(6,j)+w
            F=H-2*a;G=4*(c(j-1)-c(j))
            D=99*H;x=100*H+10*F;y=10*G
            need(D>0 and abs(x)<=2*D and abs(y)<=D,'counts')
            # Signed unit second entries and first entries 0,1,2.
            def one(q):return abs(q)+(32768 if q<0 else 0)
            groups=Counter()
            for k in range(D):
                u=(k<x)+(k+D<x);v=sgn(y) if k<abs(y) else 0
                groups[u,v]+=1
            for (u,v),n in groups.items():r.append((0,j,[0]*62+[one(u),one(v)],n))
        yield tail,1,r
def sgn(x):return (x>0)-(x<0)
def shift(f):
    # Pascal additions, in place. The integer sign test is a bitwise OR.
    v=list(f)
    for i in range(11,-1,-1):
        for j in range(i,12):v[j]+=v[j+1]
    neg=0
    for x in v:neg |= x
    return v,neg>=0
def test():
    table=Simplex(); atlas=Atlas();out=[]
    for tag,t,r in samples():
        bank,d,n=data(r,t)
        L=table.columns(t)[0]
        w,g,bands=gram.project(bank,t,L)
        s,good=shift(bands)
        v,ok,route,ms,peak=final_arm.evaluate(bank,t,L)
        x,truth,p=full.solve(r,t)
        a,ap,*_=atlas.evaluate(bank,t)
        need(x==v==w==a==tuple([0]*62+[1,0]) and truth==(tag!='negative'),'expected')
        need(not (good or ok or ap) or truth,'false acceptance')
        # 99 P = 100(H^2-F^2-G^2)*99^2 when D=99H, Z=e1
        u=39600<<288
        target=[0]*13
        if tag=='positive':target[8]=u
        if tag=='negative':target[8]=-u
        if tag=='mixed':target[7:9]=[2*u,-u]
        need(target==s,'margin polynomial')
        out.append(dict(name=tag,key=ident(t,r),total=sum(x[3]for x in r),feasible=truth,oracle_bits=p,
                        atlas=ap,tiered=ok,shift=good,nonzero=[[i,x] for i,x in enumerate(s)if x]))
    return out
if __name__=='__main__':print(json.dumps(test(),indent=2,sort_keys=True))
