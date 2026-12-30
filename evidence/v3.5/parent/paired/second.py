"""Check complete nearest-word records independently via positive Horner and a completed square."""
from functools import cache
import struct
B=960
U=1<<B
@cache
def weight(i):
    if not 0<=i<=4096: raise ValueError('exponential range')
    # r_j = 1 + x/(j+1) r_{j+1}. For x<=8, r_256 is between 1 and 2.
    lo,hi=U,2*U
    for j in range(256,0,-1):
        d=j*512
        lo=U+i*lo//d
        hi=U+(i*hi+d-1)//d
    return lo,hi
def groups(raw):
    if len(raw)!=20480:raise ValueError('length')
    bucket=[[0]*5 for _ in range(257)]
    for row in struct.iter_unpack('<5h',raw):
        if min(row)<-128 or max(row)>128:raise ValueError('tick')
        t=bucket[128+row[0]]
        t[0]+=1
        for j in range(1,5):t[j]+=row[j]
    return [(k-128,c,[v<<126 for v in a])for k,(c,*a) in enumerate(bucket)if c]
def units(u):
    if not 0<=u<=0x3f81:raise ValueError('adjacent')
    exp,frac=divmod(u,128)
    return frac if not exp else (128+frac)*2**(exp-1)
def square(l,u):
    if l>u:raise ValueError('order')
    return (0 if l<=0<=u else min(l*l,u*u),max(l*l,u*u))
def check(rows,q,decision):
    # Check a supplied candidate by proving *both* cell faces. No producer rounding routine.
    if type(q)!=int or not 0<abs(q)<=16:raise ValueError('range')
    verdict,words=decision
    if verdict=='HOLD':return 'HOLD'
    if len(words)!=4 or verdict not in ('YES','IMPOSSIBLE'):raise ValueError('shape')
    low=[0]*4;high=[0]*4;d=e=0
    for k,c,t in rows:
        a,b=weight(128*abs(q)+q*k)
        d+=a*c;e+=b*c
        for j,v in enumerate(t):
            if v>=0:low[j]+=a*v;high[j]+=b*v
            else:low[j]+=b*v;high[j]+=a*v
    if not e>=d>0:raise ValueError('mass')
    sl=sh=0
    for j,(l,u,z) in enumerate(zip(low,high,words)):
        if type(z)!=int or not (0<=z<=65535 and z&32767<=0x3f80):raise ValueError('word')
        i=z&32767
        sign=-1 if z>=32768 else 1
        if sign<0:l,u=-u,-l
        if l<0 or (l==0 and (u!=0 or sign<0)):raise ValueError('signed zero')
        m=units(i)
        # Equality on a midpoint is certified by a per-key linear identity.
        def tie(edge):
            return i%2==0 and all(2*sign*t[j]==c*edge for _,c,t in rows)
        if i:
            edge=m+units(i-1)
            if 2*l<=e*edge and not tie(edge):raise ValueError('lower face')
        edge=m+units(i+1)
        if 2*u>=d*edge and not tie(edge):raise ValueError('upper face')
        a,b=square(99*l-100*m*e,99*u-100*m*d)
        sl+=(10*m*d)**2-b
        sh+=(10*m*e)**2-a
    if verdict=='YES' and sl>=0:return 'YES'
    if verdict=='IMPOSSIBLE' and sh<0:return 'IMPOSSIBLE'
    raise ValueError('decision unresolved or wrong')
