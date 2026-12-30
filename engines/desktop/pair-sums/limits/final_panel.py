"""Final challenge, no route or cardinality tuning after inspection."""
from math import comb
import random
def panel():
    for num in (1,2,4,8):
        for width in (2,5,10):
            seed=56000+num*100+width
            rng=random.Random(seed)
            rows=[]
            for k in range(num):
                v=[0]*64
                for i in rng.sample(range(64),width):v[i]=rng.choice((-1,1))*rng.randint(1,16)
                for j in range(8):
                    rows.append(((j-4,k-4,0),(0,)*61,tuple(c*(-1)**(7-j) for c in v),comb(7,j)))
            qs=[(('final',seed,len(rows),ix,1,0),(a,b,0),(0,)*61)
                for ix,(a,b) in enumerate(((1,-1),(2,0),(-3,1)))]
            yield num,width,rows,qs
