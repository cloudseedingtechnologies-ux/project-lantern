"""Independent verifier for arbitrary contiguous prefix blocks.

For weight a>0, old total m, mean u and value v, the unnormalized
centered scatter S becomes S + am/(a+m) * (v-u)(v-u)^T. Therefore
G_n/m_n = S_n <= S_b = G_b/m_b in PSD order for prefix n ending by b.
A verified cap C on lambda_max(G_b) gives K_n^2 >= ||U_n||^2 m_b/(m_n C).
The reader checks the full inequality at every n, including both boundaries.
"""
from pathlib import Path
from math import isqrt
from fractions import Fraction as F
from random import Random
import hashlib,json,sys
if len(sys.argv)!=4:raise SystemExit('usage: python3 -IBS prefix_reader.py INDEPENDENT PREFIX.json NEW.json')
reader,source,dest=map(Path,sys.argv[1:])
sys.path.insert(0,str(reader.resolve()))
from check_v24 import need,code,unique_object,sha
PIN='b2d7db4f8837698f5a35aed221cec5cbe03ef80d18ee296dd0654a77352f2e16'
SCALE=10**6

def rows():
    rng=Random(2412036)
    for i in range(65536):
        k=[rng.randrange(-60,61)]+[0]*63
        for j in rng.sample(range(1,64),4):k[j]=2*rng.randrange(2)-1
        v=[(-1 if j%2==0 else 1)*rng.randrange(17) for j in range(64)]
        if i%257==1:v=[-y for y in last]
        last=v
        yield k,v

def square(A):
    B=[[0]*64 for _ in range(64)]
    for i,row in enumerate(A):
        for j in range(i+1):B[i][j]=B[j][i]=sum(map(int.__mul__,row,A[j]))
    return B

def ceilroot(n):return 1+isqrt(n-1) if n else 0

def spectral(m,U,T):
    G=[[m*T[max(i,j)][min(i,j)]-x*y for j,y in enumerate(U)] for i,x in enumerate(U)]
    def norm(A):return max(sum(map(abs,row)) for row in A)
    B=square(G)
    return [sum(row[i] for i,row in enumerate(G)),norm(G),ceilroot(norm(B)),ceilroot(ceilroot(norm(square(B))))]

def bound(k):
    K=F(k,SCALE)
    J=F(37973,100000)**2-F(1,32)
    need(K>=4,'joint threshold')
    sq=J/(K*K-32*J)
    need(sq<F(191,2000)**2,'pre-rounding')
    r=F(isqrt((sq.numerator*10**28)//sq.denominator)+1,10**14)
    need(r*r>=sq,'upper root')
    s=F(609,2000)/(K-F(6,5))
    def pct(t):
        x=10**8*(F(257,256)*t+F(1,256)+F(1,2**30))
        return -(-x.numerator//x.denominator)
    need(pct(r)<=10**7,'exact tolerance')
    return dict(joint_pre_squared=str(sq),joint_percent_upper_1e6=pct(r),
                separate_percent_upper_1e6=pct(s),best_percent_upper_1e6=min(pct(r),pct(s)))

def run():
    wire=source.read_bytes()
    top=json.loads(wire,object_pairs_hook=unique_object)
    need(top['first']==1024 and top['last']==65536 and top['stream_sha256']==PIN,'stream scope')
    blocks=top['sealed_intervals']
    pos=1024
    for q in blocks:
        need(all(type(q[z]) is int for z in ('first','last','first_mass','last_mass','min_mass','witness','cap','K_floor_1e6','center_sq_at_witness')),'integer fields')
        need(pos==q['first']<=q['witness']<=q['last']<=65536,'contiguous partition')
        pos=q['last']+1
    need(pos==65537,'complete partition')
    U=[0]*64
    T=[[0]*(i+1) for i in range(64)]
    stream=hashlib.sha256()
    walk=hashlib.sha256()
    m=cursor=passed=0
    best=None
    min_center=None
    intervals=[]
    by_cap=[0]*4
    for n,(k,v) in enumerate(rows(),1):
        stream.update(bytes(x+64 for x in k+v))
        a=1<<(k[0]+60)
        m+=a
        for j,x in enumerate(v):
            t=x*a
            U[j]+=t
            row=T[j]
            for l in range(j+1):row[l]+=v[l]*t
        if n<1024:continue
        q=blocks[cursor]
        num=sum(x*x for x in U)
        need((num<<200)>=(16*m)**2,'center floor')
        if min_center is None or num*min_center[1]**2<min_center[0]*m*m:min_center=num,m,n
        if n==q['first']:
            need(m==q['first_mass'],'first mass')
            witness=None
        if witness is None or num*witness[1]<witness[0]*m:witness=num,m,n
        # Validate the per-prefix lower bound against the current claimed
        # endpoint cap. Only credit the block when that cap rechecks below.
        need(num*q['last_mass']*10**12>=q['K_floor_1e6']**2*m*q['cap'],'pointwise ratio')
        walk.update(f'{n},{m},{num},{cursor}\n'.encode('ascii'))
        if n!=q['last']:continue
        need(m==q['last_mass'] and witness==(q['center_sq_at_witness'],q['min_mass'],q['witness']),'minimum witness')
        caps=spectral(m,U,T)
        C=min(caps)
        need(C>0 and C==q['cap'] and code(caps)==code(q['caps']),'spectral cap')
        by_cap[caps.index(C)]+=1
        a,b,j=witness
        r=q['K_floor_1e6']
        need(r>=0 and r*r*b*C<=a*m*10**12<(r+1)**2*b*C,'greatest floor')
        if r>=4*SCALE:passed+=n+1-q['first']
        else:intervals.append([q['first'],n])
        if best is None or r<best[0]:best=r,cursor,j
        cursor+=1
    need(stream.hexdigest()==PIN and cursor==len(blocks),'stream and block closure')
    need(passed==top['certified_prefixes'] and best[0]==top['minimum_K_floor_1e6'],'summary')
    cert=bound(best[0]) if best[0]>=4000000 else None
    need(code(cert)==code(top.get('uniform')),'uniform bound')
    result=dict(input_sha256=sha(wire),stream_sha256=PIN,blocks_rechecked=cursor,all_prefixes_checked=65536-1024+1,
                prefix_trace_sha256=walk.hexdigest(),centroid_floor_checks=64513,minimum_center_prefix=min_center[2],
                verified_prefixes=passed,unsupported_blocks=intervals,minimum_K_floor_1e6=best[0],weakest_block_index=best[1],
                weakest_witness_prefix=best[2],winning_caps_by_index=by_cap,uniform=cert)
    with dest.open('x') as f:f.write(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(result)
if __name__=='__main__':run()
