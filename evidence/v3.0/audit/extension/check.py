"""Verify the 16 polynomial ladders with integer arithmetic. No producer import."""
from pathlib import Path
from math import factorial
import struct, json, hashlib

W=1<<320
STOP=W>>121
P=Path(__file__).resolve().parent
FAC=factorial(210)
COEF=[(FAC//factorial(i))<<(9*(210-i)) for i in range(211)]
def need(ok,reason):
    if not ok:raise ValueError(reason)
def mul(a,b):
    c=[0]*(len(a)+len(b)-1)
    for j,x in enumerate(a):
        for k,y in enumerate(b):
            c[j+k]+=x*y
    return c

def weights(q):
    # floor of W times the order-210 Taylor polynomial at -qs/512.
    need(2*W*(8**211)<factorial(211),'tail')
    out=[]
    for s in range(257):
        n=0
        for c in reversed(COEF):n=c-q*s*n
        r=(n*W)//(FAC<<(9*210))
        need(1<r<=W,'weight')
        out.append(r)
    return out

def polynomial(pair):
    g=[0]*47
    need(len(pair)==2,'pair')
    for sign,terms in zip((1,-1),pair):
        need(len(terms)==4,'term count')
        for t in terms:
            need(type(t)is int and 0<=t<=46,'exponent')
            g[t]+=sign
    return g

def ladder(q,w,pairs):
    # All polynomials extended through multiplication by the last seed.
    basis=[polynomial(p)for p in pairs]
    power=[1]
    prev_lo=prev_hi=W
    B=[[1]];bounds=[(W,W)];L=[0]
    reserve=[0]*257
    for _ in range(5):
        for g in basis:
            coeff=mul(power,g)
            need(len(coeff)<=231,'degree')
            z=sum(a*b for a,b in zip(coeff,w))
            delta=2*sum(abs(a)for a in coeff)
            lo,hi=z-delta,z+delta
            need(0<lo<=hi<prev_lo,'order and positivity')
            limit=(prev_hi+lo)//(2*lo)
            need(limit>=1,'digit')
            for i,c in enumerate(coeff):reserve[i]+=abs(c)*limit
            B.append(coeff);bounds.append((lo,hi));L.append(limit)
            if hi<STOP:return B,bounds,L,reserve
            prev_lo,prev_hi=lo,hi
        power=mul(power,basis[-1])
    raise ValueError('ladder too short')

def setup():
    data=json.loads((P/'ladder.json').read_bytes())
    need(set(data)=={str(q)for q in range(1,17)},'addresses')
    costs=[0]*257
    table={}
    for q in range(1,17):
        w=weights(q)
        B,bounds,L,res=ladder(q,w,data[str(q)])
        costs=[max(a,b)for a,b in zip(costs,res)]
        table[q]=w,B,bounds,L,res
    n=[(c+127)//128 for c in costs]
    free=2048-sum(n)
    need(free==785,'common reserve')
    need(free*128>=32*2048+1,'constant digit')
    need((1<<136)*STOP < 256*free*W,'accuracy')
    n[0]+=free
    for w,B,bounds,L,res in table.values():
        L[0]=128*free
        need(sum(n)==2048 and all(128*n[i]>=r+(L[0] if i==0 else 0)
             for i,r in enumerate(res)),'simultaneous capacity')
    return table,n

def physical(q,words,S=None):
    """Example synthesis with an interval check independent of digit choice."""
    if S is None:S=setup()
    table,n=S
    need(1<=abs(q)<=16 and len(words)==4,'request')
    w,B,bounds,L,_=table[abs(q)]
    d=sum(x*y for x,y in zip(w,n))
    lanes=[]
    for u in words:
        a=u&32767
        need(0<=u<=65535 and a<=0x3e80,'magnitude')
        t=(4*a if a<128 else (128+a%128)<<((a>>7)+1)) if a else 1
        if u>=32768:t=-t
        r=t*128*d
        v=[0]*257
        for c,(lo,hi),m in zip(B,bounds,L):
            z=(lo+hi)<<134
            digit=(2*r+z)//(2*z)
            need(abs(digit)<=m,'digit in example')
            r-=digit*z
            for k,x in enumerate(c):v[k]+=digit*x
        # Bound W * (2^135 N - 128 D t) directly with its integer coefficients.
        A=[(x<<135)-128*y*t for x,y in zip(v,n)]
        err=abs(sum(x*y for x,y in zip(w,A)))+2*sum(map(abs,A))
        need(2*err<128*(d-4096),'rounding-cell example')
        lanes.append(v)
    raw=bytearray()
    for s,count in enumerate(n):
        rem=[v[s]for v in lanes]
        for _ in range(count):
            vals=[min(128,max(-128,r))for r in rem]
            raw.extend(struct.pack('<5h',128-s if q>0 else s-128,*vals))
            rem=[r-x for r,x in zip(rem,vals)]
        need(not any(rem),'raw tick assembly')
    need(len(raw)==20480,'row count')
    return bytes(raw)

def main():
    S=setup()
    table,n=S
    count=32000**4-20**4
    need(2**59<count<2**60,'answer space')
    choices=[(0x3e80,0xbe80,1,0x8001),(0x8000,0x0080,0,0x8080),
             (0x8000,0,0x8000,0),(11,0x800a,0x800b,10)]
    out={}
    for q,(w,B,bounds,L,res) in table.items():
        hs={}
        for u in (q,-q):
            hs[u]=[hashlib.sha256(physical(u,words,S)).hexdigest() for words in choices]
        out[q]=dict(steps=len(B)-1,degree_cap=len(B[-1])-1,
                    last_upper_over_2p320=str(bounds[-1][1]),max_digit_after_first=max(L[1:]),
                    own_reserve=sum((r+127)//128 for r in res),raw_sha256=hs)
    result=dict(addresses=32,strict_yes_tuples_per_address_at_least=str(count),
                fixed_disjoint_bits_at_least=32*60,layout_bytes=240,
                row_counts_by_s=n,constant_rows=785,reserved_rows=1263,
                example_words=[['%04x'%w for w in x] for x in choices],
                examples=128,positive_queries=out)
    print(json.dumps(result,indent=2,sort_keys=True))

if __name__=='__main__':main()
