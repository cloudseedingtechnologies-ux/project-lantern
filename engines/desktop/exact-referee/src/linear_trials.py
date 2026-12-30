"""Linear alternative, independent property checks, large synthetic GQA layout."""
import sys,os,struct,itertools,math,json
from pathlib import Path
from collections import Counter
from fractions import Fraction as F
from decimal import Decimal, localcontext
sys.path.insert(0,str(Path(__file__).resolve().parent))
from referee import group,decision,sha,store,need,bound,SCORE,project,decode
from synthetic import bf,one,fields,jsonbytes,array
from linear import exponential,vote
def limits():
    checked=0
    with localcontext() as ctx:
        ctx.prec=360
        for p in (64,128,320,768):
            for gap in (F(1,1<<266),F(1,1<<240),F(1,8),F(1,2),F(1),F(12),F(3,2),F(700),
                        F(708*256+190,256),F(708*256+191,256),F(712),F(1200),F(2600),F(3000),F(4096),F(65536),
                        *[F(i,128) for i in range(7,600,13)]):
                x=Decimal(gap.numerator)/Decimal(gap.denominator)
                need(F(x)==gap,'decimal input')
                y=(-x).exp()
                l,h=F(y.next_minus()),F(y.next_plus())
                g=int(gap*SCORE)
                a,b,r=exponential(g,p)
                u,v=bound(g,p)
                need(F(a,1<<(p+r))<=l<=h<=F(b,1<<(p+r)) and F(u,1<<p)<=l<=h<=F(v,1<<p),'exp envelope')
                checked+=1
    return checked
def family(t):
    # Integer scores in units 2^-12, exactly represented and all distinct.
    q=fields({0:-2**-12,1:-2**-4})
    k=b''.join(bf(i%256)+bf(i//256)+bytes(124) for i in range(t))
    v=[fields({c:64+((j+c)%5-2) for c in range(64)}) for j in range(5)]
    body=b''.join(v[i%5] for i in range(t))
    return struct.pack('<4s7I',b'RKV1',t,1,1,64,0,4,(t-4)//128)+q+k+body
def large():
    t=32768
    raw=family(t);src=project(raw,0)
    g=group(src)
    need(len(g)==t and all(n==1 and -s==(i<<254) for i,(s,n,y) in enumerate(g)),'score geometry')
    records=[]
    for answer,expected in [(64,'PASS'),(80,'FAIL'),(0,'FAIL')]:
        b=array({j:answer for j in range(64)})
        v=vote(g,b,'BF16')
        need(v['status']==expected,'32k output')
        need(decision(g,b,'BF16')['status']=='HOLD','small scorer limitation')
        records.append(dict(answer=answer,**v))
    # exact y_j is between 62 and 66 in each of the 64 coordinates.
    # z = 64 gives error <= 2/62. z = 80 gives >= 14/66. z = 0 gives 1.
    return dict(rkv1_sha256=sha(raw),frame_sha256=sha(src),distinct_scores=t,shape=[t,64],
                answers=records,baseline='component range and convexity')
def small(f):
    seen=[];names=[]
    for path in sorted(f.glob('*.rkv')):
        src=project(path.read_bytes(),0);g=group(src)
        out=path.with_suffix('.z64le').read_bytes()
        a=decision(g,out,'BF16')
        b=vote(g,out,'BF16')
        need(b['status']==a['status'] or b['status']=='HOLD','inconsistent decision')
        seen.append(dict(case=path.stem,factored=a['status'],linear=b))
        if b['status']=='HOLD':names.append(path.stem)
    need(len(seen)==21,'case count')
    return seen,names
def dense_controls():
    # 64 nonzero coordinates, 3 distinct logits at 0, -1, -2.
    # V_j coordinate values are signed, y is their convex combination.
    # Uniform per-row margins supply independent answers for the first batch.
    total=Counter()
    for scale in (2**-120,1,2**120):
        for mag in (64,80,-64):
            for sign in (1,-1):
                sgn=lambda j: sign*(1 if j%2 else -1)
                v={64*i+j:scale*sgn(j)*(64+(i+j)%5-2) for i in range(132) for j in range(64)}
                f=one({0:1},{64*i:-(i%3) for i in range(132)},v)
                g=group(f);z=array({j:scale*sgn(j)*mag for j in range(64)})
                want='PASS' if mag==64 else 'FAIL'
                need(vote(g,z,'BF16')['status']==decision(g,z,'BF16')['status']==want,'dense control')
                total[want]+=1
    return dict(total)
def main(test,out):
    out.mkdir(mode=0o700)
    a,b=small(test/'fixtures')
    r=dict(synthetic=a,linear_held=b,decimal_exp_checks=limits(),dense=dense_controls(),large=large())
    store(out/'summary.json',jsonbytes(r))
if __name__=='__main__':
    os.umask(0o077)
    main(*map(Path,sys.argv[1:]))
