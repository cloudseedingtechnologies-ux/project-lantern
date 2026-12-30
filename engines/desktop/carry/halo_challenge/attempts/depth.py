from math import log2
from collections import defaultdict
def mul(p,h):
    pad=(0,)*h
    return tuple(u-v for u,v in zip(pad+p,p+pad))
def step(p,j):
    for i in range(1,j+1): p=mul(p,i)
    return p
def lift(p,d=15):
    # Project p = (z-1) r and perform final difference in y.
    c,s={},0
    for i,w in enumerate(p):
        s-=w
        if s:
            u=i-len(p)//2
            x,y=divmod(u+d//2,d)
            y-=d//2
            c[x,y+1]=c.get((x,y+1),0)+s
            c[x,y]=c.get((x,y),0)-s
    return [v for v in c.values() if v]
def measure(q):
    return sum((abs(u)+127)//128 for u in q)
f=[sum(9-log2(h) for h in range(1,i+1)) for i in range(50)]
bests=defaultdict(list)
for a in range(34,44):
    pa=step((1,),a)
    pb=pa
    for b in range(1,round(.73*a)+1):
        pb=mul(pb,b)
        if b<round(.52*a):continue
        pc=pb
        for c in range(1,round(.45*a)+1):
            pc=mul(pc,c)
            if c<round(.20*a):continue
            pd=pc
            for d in range(4):
                if d:pd=mul(pd,d)
                spec=(a,b,c,d)
                ex=sum(f[x] for x in spec)
                if ex<415 or sum(spec)%2!=1:continue
                if len(pd)>1440 or measure(pd)>1820:continue
                vals=lift(pd)
                rows=measure(vals)
                if rows>1830:continue
                data=(round(ex,2),spec,rows,len(pd),max(map(abs,vals)),sum(map(abs,vals)))
                bests[rows//100].append(data)
for j,variants in sorted(bests.items()):
    for row in sorted(variants,reverse=True)[:4]:print(row)
