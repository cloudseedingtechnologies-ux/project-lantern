"""Separate after-freeze controls and an experimental input-only route. Never a retry."""
from pathlib import Path
import sys,json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from raw_trial import *
from second import reader
from parent.ref import full
from math import factorial
C=(294,5544,15750,0,-15750,-5544,-294)
B=(60,2160,13500,24000,13500,2160,60)
def rows(z=108,feasible=True):
    r=[]
    for j in range(7):
        f=((1<<z)-j)*(policy.A*C[j]+B[j])-policy.A*B[j]
        guard(abs(f)<1<<278,'fit')
        for i in range(278):
            mag=min(133,i)
            tile=(1<<mag) if mag<=7 else (mag-6)*128
            tile=tile|32768 if f<0 else tile
            word=tile if (abs(f)>>i)&1 else 0
            a=[1,1,1,1,9,3,3] if feasible else [1]+[0]*6
            b=[word,0,0,0,9,3,3] if feasible else [word]+[0]*6
            for col in (a,b):
                r.append((i-mag-144,j,col+[0]*57,1))
    return r
Q=factorial(13)<<(13*149)
def taylor(t):
    # 13 per slope. Build 13!/i! in reverse by tiny constant products.
    out=[Q]
    for j in range(1,7):
        x=j*t
        v=1;c=1
        for k in range(12,-1,-1):
            c*=k+1
            v=policy.lane(policy.lane(v*x)+(c<<((13-k)*149)))
        out.append(v)
    return out
def smallbank(bank,T):
    guard(0<abs(T)<=16,'tiny query')
    L=taylor(abs(T))
    q=0;r=0
    for i in range(6,-1,-1):
        d=(r<<288)+((L[1]>>(288*i))&((1<<288)-1))
        c,r=divmod(d,2*factorial(13))
        q=(q<<288)+c
    w,f,n=policy.proposal(bank,T,[u<<32 for u in L])
    l,h=policy.local(f,q,T,160,1936,2)
    return w,'YES' if l>=0 else 'NO' if h<0 and n else 'HOLD',n,l,h
def run():
    rom=engines()[-1]
    receipts=[]
    for z in (96,100,104,108,112):
        for feasible in (True,False):
            r=rows(z,feasible)
            bank,d,n=data(r,1)
            a=policy.decide(bank,1,rom)
            u=smallbank(bank,1)
            w,y,g,p,f=reader.check(1,r,a[0])
            w2,y2,p2=full.solve(r,1)
            # Integer polynomial sign from both ends of one direct Taylor enclosure.
            from score import bracket
            x0,x1=bracket(1)
            low,high=reader._range(tuple(2*v-m for v,m in zip(n[0],d)),(x0,x1,2048))
            guard(high<0 and w[0]==0 and w==w2 and y==y2==feasible,'exact nearest')
            guard(not g or y,'margin')
            guard((a[1]!='YES' or g) and (a[1]!='NO' or not y),'error')
            guard(u[0]==w and u[1]==('YES'if y else 'NO') and u[2],'post')
            receipts.append(dict(z=z,feasible=y,rows=len(r),input=sha(panel.canonical(1,r)),primary=a[1],proposed0=a[0][0],accurate=g,sign=a[2],nearest_flag=a[3],nearest0=w[0],full_bits=p2,euler_bits=p,secondary=u[1],secondary0=u[0][0],upper_sign_bits=(-high).bit_length()-6*2048))
    return receipts
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
