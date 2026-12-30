"""Single-draw designed tests, full radius sweep. Inputs sorted by radius, family."""
import random
from math import comb
def challenge(seed):
    rng=random.Random(int(seed,16))
    for R in range(64,129):
        for fam in ('edges','needle','central','skew'):
            lo=rng.randint(-128,128-2*R);hi=lo+2*R;mid=lo+R
            rows=[]
            axis=rng.randrange(4);d=rng.choice((-1,1));sg=rng.choice((-1,1))
            def append(k,x):
                vec=[0]*4;vec[axis]=sg*x
                rows.append((k*d,*vec))
            def pair(k,n):
                for i in range(n):
                    append(k,65);append(k+1,-63)
            def tiny(k):
                for j in range(7):append(k+j,comb(6,j)*(-1)**j)
            n=rng.randint(192,432)
            if fam=='edges':
                pair(lo,n);pair(hi-1,n)
            elif fam=='needle':
                pair(lo,n);tiny(hi-6)
            elif fam=='central':
                pair(mid-1,n);tiny(hi-6);tiny(lo)
            elif fam=='skew':
                pair(hi-1,n);tiny(lo)
            while len(rows)<2048:append(mid,0)
            rng.shuffle(rows)
            yield ('draw',fam+'_'+str(R),fam,6+(R%2),rows,(16*d,-16*d,15*d,-15*d))
