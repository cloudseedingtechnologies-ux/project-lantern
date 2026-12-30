"""Exploratory pass. Extract a common contact polynomial before a degree-12 gcd.
The factor can be used only if division of the full margin is exact.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bounded import *
def contact(f,d,n,z,T,trip,b):
    if not any(z):return None
    # Try both radial contacts. Favor the lower coefficient height.
    i=max(range(len(z)),key=lambda k:abs(decode(z[k])))
    polys=[trim([a*x-10*decode(z[i])*y for x,y in zip(n[i],d)]) for a in (9,11)]
    polys.sort(key=lambda v:sum(map(abs,v)))
    for v in polys:
        v=primitive(v)
        if len(v)<2:continue
        # Select only contacts shared by the whole vector.
        a=min((9,11),key=lambda a:int(primitive([a*x-10*decode(z[i])*y for x,y in zip(n[i],d)])!=v))
        if any((h:=primitive([a*x-10*decode(zz)*y for x,y in zip(col,d)])) and h!=v for col,zz in zip(n,z)):continue
        g=b.div(f,v)
        if b.mul(g,v)!=f:raise ArithmeticError('factor')
        if sum(map(abs,g))>=1<<601:continue
        r=sign_test(b.factor(v),T,trip,184)[0]
        s=sign_test(g,T,trip,184)[0]
        if s==None:s=sign_test(b.factor(g),T,trip,184)[0]
        if r!=None and s!=None:return r*s
    return None
def try_split(d,n,T,trip):
    z,f,s,_,_=surface(d,n,T,trip)
    if s is not None:return None
    b=Budget();over=False
    try:
        s=contact(f,d,n,z,T,trip,b)
        direct=s is not None
        if not direct:s=sign_test(b.factor(f),T,trip,184)[0]
    except Over:over=True;direct=False
    return [int(direct),'?' if s is None else s,b.bits,b.steps,b.products,int(over)]
if __name__=='__main__':
    import csv
    from width import both
    front=Front()
    with open(sys.argv[1],'x') as out:
        wr=csv.writer(out,lineterminator='\n')
        wr.writerow('key contact sign peak steps products over'.split())
        for t,r,k in both():
            _,d,n=data(r,t)
            v=try_split(d,n,t,front.trip(t))
            if v:wr.writerow([k]+v)
