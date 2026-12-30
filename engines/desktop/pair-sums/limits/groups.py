"""Twelve untouched repeated-pattern fixtures. All dimensions and seeds fixed ex ante."""
import random,math
def fresh():
    for directions in (1,2,3,4):
        for width in (1,3,6):
            seed=923910+10*directions+width
            r=random.Random(seed);ids=r.sample(range(64),directions*width);rs=[]
            for k in range(directions):
                v=[0]*64
                for j in ids[k*width:(k+1)*width]:v[j]=r.choice((-1,1))*r.randint(1,16)
                for i in range(8):
                    rs.append(((i-3,k-2,0),(0,)*61,tuple(a*(-1)**(7-i) for a in v),math.comb(7,i)))
            qs=[(('factor',seed,len(rs),j,1,0),(a,b,0),(0,)*61)
                for j,(a,b) in enumerate([(1,0),(-2,1),(3,-1)])]
            yield directions,width,rs,qs
