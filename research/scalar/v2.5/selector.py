"""CPU equivalence probe, restricted to finite nonnegative binary32 inputs. No device code."""
from pathlib import Path
import struct,itertools,json,random,math,sys,hashlib
def require(ok):
    if not ok:raise ValueError('selector check')
def f(x):
    return struct.unpack('>f',struct.pack('>f',x))[0]
def reverse5(x):
    return int(format(x%32,'05b')[::-1],2)
def direct(cost,rem,budget):
    # Dynamic merging of the lower half and upper half suffices to compute lane zero.
    picked=[];active=[False]*len(cost)
    while rem>budget and len(picked)<len(cost):
        w=[(-1.,-1)]*128
        for j,x in enumerate(cost):
            if not active[j] and x>w[j%128][0]:w[j%128]=(x,j)
        tops=[]
        for i in range(4):
            v=w[32*i:32*(i+1)]
            for l in (16,8,4,2,1):
                v=[a if a[0]>=b[0] else b for a,b in zip(v[:l],v[l:])]
            tops+=v
        x,i=max(tops,key=lambda t:t[0])
        if x<=0:break
        active[i]=True;picked.append(i);rem=f(rem-x)
    return picked,struct.pack('>f',rem).hex()
def network(cost,rem,budget):
    n=len(cost);m=1<<(n-1).bit_length()
    order=[(-x,(i%128)//32,reverse5(i),i//128,i) for i,x in enumerate(cost)]
    order+=[(1,0,0,0,-1)]*(m-n)
    k=2
    while k<=m:
        j=k>>1
        while j:
            for a in range(m):
                b=a^j
                if a<b and ((order[a]>order[b]) if (a&k)==0 else (order[a]<order[b])):
                    order[a],order[b]=order[b],order[a]
            j>>=1
        k*=2
    picked=[]
    for neg,_,_,_,i in order:
        if rem<=budget or neg>=0:break
        rem=f(rem+neg);picked.append(i)
    return picked,struct.pack('>f',rem).hex()
def trials():
    seq=hashlib.sha256();tested=0;wins=0
    def run(cost,rem,b):
        nonlocal tested,wins
        require(0<len(cost)<=1040 and all(x>=0 and math.isfinite(x) and x==f(x) for x in [*cost,rem,b]))
        a=direct(cost,rem,b);other=network(cost,rem,b);require(a==other)
        tested+=1;wins+=len(a[0])
        seq.update((json.dumps([cost,rem,b,a],separators=(',',':'))+'\n').encode())
        return a
    for c in itertools.product((0.,.5,1.),repeat=6):
        for b in (0.,1.,2.,5.,sum(c)):
            run(c,sum(c),b)
    rng=random.Random(7201201)
    for n in [1,31,32,33,64,127,128,129,255,511,1023,1040]:
        for j in range(12):
            c=[f(rng.choice([0,1,1,3,2**-26,2**-60]) if j%2 else math.ldexp(rng.randrange(256),rng.randrange(-35,18))) for _ in range(n)]
            rem=f(sum(c)+.5)
            run(c,rem,f(rem*[0,.5,.95,1][j%4]))
    c=[0.]*17;c[1]=c[16]=1.
    tie=run(c,2.,1.)[0];require(tie==[16])
    c=[2.**-26]*8;b=1.-2.**-24
    seqp=run(c,1.,b)[0];alt=next(i for i in range(1,9) if f(1.-sum(c[:i]))<=b)
    require(len(seqp)==8 and alt==3)
    return dict(tests=tested,picks=wins,agreed=tested,sha=seq.hexdigest(),equal_max_picked=tie,fp32_picks=len(seqp),reassociated_picks=alt)
def estimate(where):
    rows=list(map(json.loads,next(where.glob('perhead*T131076.jsonl')).read_text().splitlines()))
    result=[]
    for l in sorted({r['layer'] for r in rows}):
        z=[r for r in rows if r['layer']==l and r['gpu_tier']!=0]
        require(all(r['gpu_total_cold_pages']==1023 for r in z))
        k=[int(r['gpu_active_page_mask_hex'],16).bit_count() for r in z]
        result.append(dict(layer=l,heads=len(k),picks=sum(k),scan_slots_lower=1023*sum(k),bitonic_comparators=28160*len(k),less_than_28=sum(i<28 for i in k)))
    return result
if __name__=='__main__':
    head=estimate(Path(sys.argv[1]));print(json.dumps(dict(synthetic=trials(),mask_based_model=head,
        counts={k:sum(r[k] for r in head) for k in head[0] if k!='layer'}),sort_keys=True,indent=2))

