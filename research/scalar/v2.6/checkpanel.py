"""Prospective scalar 26 distribution shift. Standalone, CPython 3.12."""
from fractions import Fraction
from random import Random

FAMILIES=('product','bridge','threeway','walk','paired')
STREAMS=64

def tilt(t):
    # Rational pattern generation, never a numerical reference.
    a=Fraction(t,512)
    y=1
    for n in range(52,0,-1):
        y=1+a*y/n
    return y

def panel(seed):
    if not isinstance(seed,str) or len(seed)!=64 or any(c not in '0123456789abcdefABCDEF' for c in seed):
        raise ValueError('hex seed')
    r=Random(int(seed,16))
    rand=r.randint
    for i in range(STREAMS):
        a=1+i%16;sg=1 if (i//16)%2==0 else -1
        for family in FAMILIES:
            cols={}
            axes=[0,1,2,3];r.shuffle(axes)
            signs=[r.choice((1,-1)) for _ in axes]
            rank=2 if i<32 else 4
            def add(k,j,x):
                if abs(k)>128:raise ValueError('key')
                cols.setdefault(k,[0]*4)[axes[j]]+=x*signs[j]
            def spread(c,step):
                z=dict(c)
                for k,x in c.items():z[k+step]=z.get(k+step,0)-x
                return z
            if family=='product':
                for j in range(rank):
                    d=rand(4,8)
                    c={0:rand(1,24)}
                    for step in r.sample(range(2,25),d):c=spread(c,step)
                    shift=rand(-128,128-max(c))
                    for k,x in c.items():add(k+shift,j,x)
            elif family=='bridge':
                for j in range(rank):
                    delta=rand(1,20)
                    t=tilt(a*delta).limit_denominator(rand(700,3000))
                    z={0:t.numerator,delta:-t.denominator}
                    for step in (rand(24,39),rand(134,189)):z=spread(z,step)
                    shift=rand(-128,128-max(z))
                    for k,x in z.items():add(k+shift,j,x)
            elif family=='threeway':
                for j in range(rank):
                    u=rand(31,96);v=rand(34,91)
                    t=((1+tilt(-a*u))/tilt(a*v)).limit_denominator(rand(4000,11000))
                    k=rand(-128+u,128-v)
                    add(k-u,j,t.denominator);add(k,j,t.denominator);add(k+v,j,-t.numerator)
            elif family=='walk':
                for j in range(rank):
                    n=rand(4,12);ks=r.sample(range(-128,129),2*n)
                    for k,h in zip(ks[:n],ks[n:]):
                        w=rand(50,1500)
                        add(k,j,w);add(h,j,-w)
            elif family=='paired':
                for j in range(rank):
                    n=rand(3,10);ks=r.sample(range(-128,129),3*n)
                    for s in range(n):
                        x,y,z=sorted(ks[3*s:3*s+3])
                        w=r.choice((-3,-1,1,3))
                        add(x,j,(z-y)*w);add(y,j,(x-z)*w);add(z,j,(y-x)*w)
            rows=[]
            for k,v in sorted(cols.items()):
                while any(v):
                    w=[max(-128,min(u,128)) for u in v]
                    rows.append((k*sg,*w))
                    v=[u-b for u,b in zip(v,w)]
            if not 0<len(rows)<=2048:raise ValueError('rows')
            # Padding adds only to the denominator. Half the stream indices use edge-heavy keys.
            if (i//4)%2:pads=[rand(-128,-106),rand(106,128)]
            else:pads=r.sample(range(-128,129),rand(4,13))
            while len(rows)<2048:rows.append((r.choice(pads),0,0,0,0))
            r.shuffle(rows)
            if i%2:rows.sort(key=lambda row:row[0]//32)
            qs=[sg*(-1)**j*(1+(a-1+4*j)%16) for j in range(4)]
            yield family,i,6+((i//2+i//32)%2),rows,qs
