"""Bounded search for a physical six-mark low branch of Peak354."""
import sys
from pathlib import Path
from itertools import product
sys.path.insert(0,str(Path(__file__).resolve().parent))
import render as f
from scan import poly,embed,multiply
from test_verify import WEIGHT

def search():
    # Evaluate exact Q250 sums of p shifted left/right by u.
    keys=range(-128,128)
    qs=[-8,-7,-6,-5,-4,-3,3,4,5,6,7,8]
    ws=[[WEIGHT[q*k]for k in keys]for q in qs]
    masses=[sum(v)*8 for v in ws]
    stats={'tested':0,'candidates':0}
    for n in range(19,32):
        p=poly(n)
        a=128-len(p)//2
        def weight(t):
            return [(sum(x*y for x,y in zip(v[a+t:],p))<<126)for v in ws]
        cent=weight(0)
        for u in range(1,min(a,(256-len(p))//2)+1):
            second=[x+y-2*z for x,y,z in zip(weight(-u),weight(u),cent,strict=True)]
            for h in range(1,1+1024//max(map(abs,p))):
                vals=[abs(t*h-x)for t,x in zip(second,cent,strict=True)]
                stats['tested']+=1
                if sum(1 for z,d in zip(vals,masses)if z<16*d and 4096*z>=d)<6:continue
                coeff=multiply(p,h,u)
                for m in range(1,1+1024//max(map(abs,coeff))):
                    if sum(1 for z,d in zip(vals,masses)if m*z<16*d and 4*m*z>=d)<6:continue
                    stats['candidates']+=1
                    data=case(n,h,u,m)
                    pkt=f.body(data,f.build(data)[0])
                    if not pkt[2]&16 and pkt[0]&63:
                        return dict(stats=stats,shape=[n,h,u,m],header=pkt[:7].hex())
    return dict(stats=stats,shape=None)


def case(n,h,u,m):
    ticks=[]
    for j,x in enumerate(embed(multiply(poly(n),h,u))):
        v,r=divmod(m*x,8)
        for i in range(8):ticks.append((j-128,*([v+int(i<r)]*4)))
    return f.forward.raw(ticks)


if __name__=='__main__':
    import json
    print(json.dumps(search(),sort_keys=True))
