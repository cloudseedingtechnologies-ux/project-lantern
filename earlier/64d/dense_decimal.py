"""Independent 110-digit dense numerical check against integer enclosures.
This samples points to catch implementation errors. It isn't the interval proof.
"""
import sys
from pathlib import Path
from decimal import Decimal as D,localcontext
from fixtures import load
from intervals import bfcodes,decode,getw,ONE,exactpage,divide
from geometry import S

def run(src):
    hd=logits=coords=0
    with localcontext() as ctx:
        ctx.prec=110
        for ds in load(src):
            for _,k,v,q in ds:
                # Independent route from raw binary32 arrays. No BF16 decoder,
                # integer dot product or Taylor function in these point values.
                keys=[[D.from_float(float(x)) for x in row] for row in k]
                values=[[D.from_float(float(x)) for x in col] for col in v.T]
                K=[[decode(x) for x in row] for row in bfcodes(k)]
                V=[[decode(x) for x in row] for row in bfcodes(v)]
                for query in q:
                    y=[D.from_float(float(x)) for x in query]
                    scores=[sum(a*b for a,b in zip(row,y)) for row in keys]
                    peak=max(scores)
                    mass=[(x-peak).exp() for x in scores]
                    den=sum(mass)
                    point=[sum(a*b for a,b in zip(col,mass))/den for col in values]
                    lo,hi=getw(K,query)
                    hull=divide([exactpage(V,lo,hi)],sum(lo),sum(hi))
                    if any(not l<=w*ONE<=h for l,h,w in zip(lo,hi,mass)):raise ArithmeticError("weight")
                    if any(not l<=x*S<=h for (l,h),x in zip(hull,point)):raise ArithmeticError("coordinate")
                    hd+=1;logits+=len(mass);coords+=len(point)
    if hd!=44 or coords!=2816:raise ArithmeticError('coverage')
    print('PASS 110-digit point checks',hd,'heads',logits,'shifted exponentials',coords,'output coordinates')
if __name__=='__main__':run(Path(sys.argv[1]))
