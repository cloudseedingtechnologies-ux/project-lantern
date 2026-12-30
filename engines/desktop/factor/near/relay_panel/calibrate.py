"""Precommit design. Builds integer coefficients approximating prescribed scalar levels.
No candidate calls or imports. Replays in fresh directory only; see README.
"""
import bisect,decimal,json,math
from pathlib import Path
D=decimal.Decimal
decimal.getcontext().prec=155
F=(1,2,3,5,7,4,11,9,13,1,8,12,10,6,2,3,5,7,1,4,3,9,6,2,8,4,5,1,11,7,3,13,5,2,1,8,10,11,9,2,3,1,7)
P=[[1]]
for f in F:
    p=P[-1]
    P.append([a-b for a,b in zip([0]*f+p,p+[0]*f)])
def terms(q,bits):
    w=[(D(q)*k/512).exp() for k in range(256)]
    val=D(1<<126)/(8*sum(w)); tab=[]
    for j,f in enumerate(F,1):
        val*=w[f]-1
        if val>600 or val<D(2)**(-bits-18):continue
        a=[u*val for u in w[:257-len(P[j])]]
        for i,v in enumerate(a):
            for m in (1,2,3,5):
                if m*max(map(abs,P[j]))>1024:continue
                tab.append((v*m,j,i,-1,m))
                for k in range(i):
                    tab.append(((v-a[k])*m,j,i,k,m))
    return sorted(tab)
def fit(tab,amp,level,bits):
    c=[0]*256; err=level; moves=[]
    for _ in range(40):
        loc=bisect.bisect_left(tab,(abs(err),))
        pairs=sorted(tab[max(loc-350,0):loc+350],key=lambda r: abs(r[0]-abs(err)))
        for v,j,i,k,m in pairs:
            s=1 if err>0 else -1
            if abs(err-s*v)>=abs(err):break
            a=c.copy()
            for pos,sign in ((i,s),(k,-s)):
                if pos<0:continue
                for h,y in enumerate(P[j],pos):a[h]+=sign*m*y
            if max(map(abs,a))*amp>1024:continue
            moves.append((j,i,k,m*s)); c=a; err-=s*v
            break
        else:break
        if abs(err)<D(2)**(-bits-4):break
        if abs(err-s*v)>=abs(err) and len(moves)<_+1:break
    print('residual exponent',round(math.log2(abs(err)),3),'peak',max(map(abs,c))*amp,'steps',len(moves),flush=True)
    if abs(err)<D(2)**(-bits-4):return c
CASES=[(1,11,[1,2,3,4],141),(2,9,[1,3,4],92),(3,11,[1,3],68),(4,9,[1,2,2,1],46),
       (6,11,[1,1],32),(8,9,[1,1,1],21),(12,11,[1],14),(16,9,[1],7)]
def build():
    rays=[]
    for q,d,L,b in CASES:
        print('query',q,flush=True)
        t=terms(q,b)
        for depth in range(b,5,-4):
            z=[fit(t,max(L),D(10)/d+s*D(2)**-depth,depth)for s in (-1,1)]
            if all(z):
                rays.append([q,d,L,depth,z])
                print('ready',q,depth,flush=True)
                break
        else:print('failed',q,flush=True)
        del t
    return rays
if __name__=='__main__':
    rays=build()
    with Path(__file__).with_name('calibrated.json').open('x',encoding='ascii')as f:
        json.dump(rays,f,separators=(',',':'))
