"""Preselected width sweep. No query labels. All gains are zero."""
import random,math
def make():
    s=1803401
    for k in (7,8,9):
        for width in (1,2,4,8):
            r=random.Random(s)
            loc=r.sample(range(64),width)
            vals=[0]*64
            for j in loc:vals[j]=r.choice((-1,1))*r.randint(1,16)
            rs=[((i-k//2,0,0),(0,)*61,tuple(x*(-1)**(k-i) for x in vals),math.comb(k,i)) for i in range(k+1)]
            q=[(('width',s,len(rs),j,1,0),(v,0,0),(0,)*61) for j,v in enumerate((1,-2,3))]
            yield k,width,rs,q
            s+=1
