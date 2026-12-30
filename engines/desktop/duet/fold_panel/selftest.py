"""Reproducible zero-seed tests and independent all-padding reserve checks."""
from pathlib import Path
from math import factorial
import hashlib,json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import generate as G
from verify import aggregate,canon,challenge,need


def failed(fn):
    try:
        fn()
    except ValueError:
        return 1
    raise ValueError('unexpected acceptance')


def prove(q):
    scale=1<<640
    w=G.weights(q)
    need(all(a<b for a,b in zip(w,w[1:])),'power monotonicity')
    # For |x|<=4, the omitted synthesis tail is below one 640-bit unit.
    need(2*4**193*scale<factorial(193),'tail budget')
    # The recurrence rounds down at every stage. Propagate absolute error
    # symbolically. The geometric tail after degree 20 costs at most two terms.
    e=sum(4**i*(factorial(21)//factorial(i))for i in range(21))+2*4**21
    need(e<64*factorial(21),'rounding propagation')
    degree=6 if q in (2,12,13)else 7
    delta,moves,guard=G.deeper()if q==1 else G.denominations(q,degree)
    def price(p):
        need(len(p)==257 and not sum(p),'mass')
        return sum(abs(x)for x in p)//2
    gap=G.mass(delta,w)
    span=gap-2*guard
    need(span>0,'starting gap')
    for value,row in moves:
        need(value==G.mass(row,w) and 0<value<=span,'gap in exchange ladder')
        span+=value
    need(span>=max(b-a for a,b in zip(w,w[1:])),'final span')
    # Include all 36 random placements at either endpoint of the allowed range.
    seq=G.convolve(*G.SIGNAL[q-1])
    start=152 if q==1 else (257-len(seq))//2-(21 if q>=12 else 0)
    p=[0]*start+seq+[0]*(257-start-len(seq))
    reserve=[max(1,(abs(x)+31)//32)for x in p]
    original=sum(reserve)
    for r in [delta]+[a for _,a in moves]:
        reserve=[a+max(0,-v)for a,v in zip(reserve,r,strict=True)]
    n=2048-sum(reserve)-36
    cost=price(delta)+sum(price(d)for _,d in moves)
    need(n>0 and original+36+n+cost==2048,'rows')
    value=G.mass(p,w)<<126
    wanted=value*(9 if q%2 else 11)//10-guard
    slack=wanted-G.mass(reserve,w)
    need(w[0]*n+36*w[160]<slack<w[-1]*n+36*w[96],'all padding')
    # N = 2^126 times the unscaled weighted cyclic polynomial. Each physical
    # denominator, signal and D-N/10 threshold has error below 2H including
    # one integer rounding at the synthetic target. A weighted numerator ray
    # is always proportional to an integer vector with magnitudes at most 4.
    H=128*(2048+(sum(map(abs,p))<<126)+1)
    a,b=(128,110) if q==1 else (90,48)
    need(value>H and (guard-2*H)<<a>value+H and (gap+2*H)<<b<value-H,'uniform margin')
    d=next(d for d in range(257) if sum(x*k**d for k,x in enumerate(delta,-128)))
    need(d==(17 if q==1 else degree),'moments')
    return [q,d,original,price(delta),len(moves),cost,n]


def main():
    tests=[prove(q)for q in range(1,14)]
    zero=bytes(32)
    compact,data=challenge(zero)
    need((canon(compact)+'\n').encode()==(HERE/'pilot/zero.json').read_bytes(),'pilot receipt')
    need(len(data['rows'])==64,'profiles')
    first=list(G.cases(zero))
    need(first==list(G.cases(zero)),'repeat')
    x=first[0][2]
    bad=sum(failed(lambda y=y:list(G.cases(y)))for y in [bytes(31),bytes(33),None,'x',bytearray(32)])
    bad+=sum(failed(lambda y=y:aggregate(y))for y in [x[:-1],x+b'\0',b'\x81\x00'+x[2:],b'\x7f\xff'+x[2:]])
    return dict(status='PASS',negative_controls=bad,construction_rows=tests,labels=compact['targets_sha256'],
                generator_sha256=hashlib.sha256((HERE/'generate.py').read_bytes()).hexdigest())


if __name__=='__main__':
    print(canon(main()))
