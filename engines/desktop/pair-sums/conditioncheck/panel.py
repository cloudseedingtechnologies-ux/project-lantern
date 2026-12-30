"""Further synthetic tests for an already fixed, separate auxiliary representation."""
import math,random
def panel():
    for groups in (1,2,4,8):
        for width in (1,4,8,16,24,32,48,56,64):
            seed=9047000+groups*100+width
            r=random.Random(seed)
            axis=r.randrange(3)
            rows=[]
            for q in range(groups):
                v=[0]*64
                for j in r.sample(range(64),width):
                    v[j]=r.choice((-1,1))*r.randint(1,16)
                for t in range(8):
                    a=(t-3,q-4,1)
                    a=a[axis:]+a[:axis]
                    rows.append((a,(0,)*61,tuple((-1)**(7-t)*z for z in v),math.comb(7,t)))
            asks=[]
            for i,u in enumerate([(1,0,0),(-2,1,0),(2,1,1),(0,0,0)]):
                asks.append((('conditional',seed,len(rows),i,1,0),u[axis:]+u[:axis],(0,)*61))
            order=list(rows);r.shuffle(order)
            yield seed,groups,width,rows,order,asks
