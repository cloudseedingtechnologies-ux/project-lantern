"""A fixed 2,240-bit exponential grid for all ticks. Strict delivery requires
both a nearest-even proof and a true signed margin. No oracle, retry or labels.
The common v2.9 arithmetic is retained. Each arm below is standalone.
"""
import sys
from pathlib import Path
from math import factorial
from hashlib import sha256
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here/'v29'))
import policy as p
from post import midpoint as old

A=1<<149
P=2240
S=1<<P
M=56
R=35
E=1<<44
SHIELD=1<<351
def require(ok,why):
    if not ok:raise ArithmeticError(why)
def rom_compile():
    # Offline integer constants. 8 header bytes plus 56 two-byte lengths.
    entries=[]
    for i in range(M,0,-1):
        a=S//(factorial(i)<<(R*i))
        entries.append(a.to_bytes((a.bit_length()+7)//8,'big'))
    require(2*S<factorial(M+1)<<(R*(M+1)),'Taylor tail')
    require(3*(2*M+2)*(1<<R)<E and 6*3**5*E+5*3**4<1<<55,'tick width')
    z=b'L210'+bytes([M,R])+P.to_bytes(2,'big')+b''.join(len(b).to_bytes(2,'big')for b in entries)+b''.join(entries)
    require(len(z)==8096,'image')
    return z
def weights(T,rom):
    require(type(T)==int and abs(T)<=A and len(rom)==8096,'input')
    i=8+2*M
    for pos in range(8,8+2*M,2):
        end=i+int.from_bytes(rom[pos:pos+2],'big')
        c=int.from_bytes(rom[i:end],'big');i=end
        y=c if pos==8 else p.lane(c+(p.lane(y*abs(T))>>149))
    y=p.lane(S+(p.lane(y*abs(T))>>149))
    for _ in range(R):y=p.scaled(y,y,P//2)
    L=[S,y]
    for _ in range(5):L.append(p.scaled(L[-1],y,P//2))
    require(i==len(rom) and S<=y<3*S and L[-1]<729*S,'power bounds')
    return L
def joint(bank,T,L):
    b=bank if T>=0 else bank[::-1]
    d=[r[0]for r in b]
    den=p.lane(sum(p.lane(v*x) for v,x in zip(d,L)))
    require(den>=S,'mass')
    gram=[[0]*(j+1)for j in range(7)]
    norm=0;nz=[0]*7;words=[];near=True
    for r in range(1,65):
        n=[row[r]for row in b]
        num=p.lane(sum(p.lane(v*x)for v,x in zip(n,L)))
        k=p.round_index(num,den);z=p.unit(k)
        words.append(k if k>=0 else 32768-k)
        l=z+p.unit(k-1);h=z+p.unit(k+1)
        gap0=p.lane((num<<1)-p.lane(l*den))
        gap1=p.lane(p.lane(h*den)-(num<<1))
        require(min(gap0,gap1)>=0 and max(gap0,gap1)>=S,'rounding')
        m=l if gap0<=gap1 else h
        diff=0
        for j,x in enumerate(n):
            diff|=(x<<1)-m*d[j]
            nz[j]+=x*z
            for i in range(j+1):gram[j][i]+=x*n[i]
        near &= T==0 or min(gap0,gap1)>SHIELD or diff==0
        norm+=z*z
    u=[100*v-50*a*norm for v,a in zip(nz,d)]
    coeff=[0]*13
    for j in range(7):
        for i in range(j+1):
            g=-99*gram[j][i]+d[j]*u[i]+d[i]*u[j]
            coeff[j+i]+=g<<(i!=j)
    require(sum(map(abs,coeff))<1<<601,'height')
    return tuple(words),tuple(coeff),near
def wide(bank,T,rom):
    L=weights(T,rom)
    w,f,n=joint(bank,T,L)
    lo,hi=p.local(f,L[1],T,160,P,E)
    return w,'YES' if lo>=0 else 'NO' if hi<0 and n else 'HOLD',n,lo,hi
def extended(bank,T):
    require(0<abs(T)<=321,'domain')
    L=old.taylor(abs(T))
    q=r=0
    for i in range(6,-1,-1):
        digit=(r<<288)+((L[1]>>(288*i))&((1<<288)-1))
        z,r=divmod(digit,2*factorial(13))
        q=(q<<288)+z
    w,f,n=p.proposal(bank,T,[x<<32 for x in L])
    lo,hi=p.local(f,q,T,160,1936,2)
    return w,'YES' if lo>=0 else 'NO' if hi<0 and n else 'HOLD',n,lo,hi
arms=('parent','repair16','repair321','wide')
def candidate(name,bank,T,rom):
    require(name in arms and type(T)==int and abs(T)<=A,'arm or tick')
    if name=='wide':return wide(bank,T,rom)
    if name=='repair16' and 0<abs(T)<=16:return old.smallbank(bank,T)
    if name=='repair321' and 0<abs(T)<=321:return extended(bank,T)
    w,v,s,n,l,h,c=p.decide(bank,T,rom)
    return w,v,n,l,h
def strict(v,nearest):
    return v if nearest else 'HOLD'
