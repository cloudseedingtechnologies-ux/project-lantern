"""Post-score rational contact. Uses one continued fraction only on a hold.
The inferred rational is only a factor proposal. Exact division and signs decide.
"""
import sys,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bounded import *
def guess(u,v):
    # Last convergent within the denominator cap. Works for signed u by floor.
    a,b,c,d=0,1,1,0;steps=0
    while v:
        q,r=divmod(u,v);steps+=1
        need(steps<=32,'division count')
        if b+q*d>65536:break
        a,b,c,d=c,d,a+q*c,b+q*d
        u,v=v,r
    return c,d,steps
def proposed(d,n,z,c):
    i=max(range(len(z)),key=lambda i:abs(decode(z[i])))
    w=tuple(c**k<<(184*(6-k)) for k in range(7))
    a,b,steps=guess(sum(x*y for x,y in zip(n[i],w)),sum(x*y for x,y in zip(d,w)))
    return primitive([b*x-a*y for x,y in zip(n[i],d)]),steps,b
def exact_div(f,v,b):
    if len(v)<2 or len(v)>len(f):return None
    x=list(f);q=[0]*(len(f)-len(v)+1)
    for k in range(len(q)-1,-1,-1):
        b.step()
        m,r=divmod(x[k+len(v)-1],v[-1])
        if r:return None
        q[k]=m
        for j,a in enumerate(v):x[k+j]=b.diff(x[k+j],b.product(a,m))
    if any(x) or sum(map(abs,q))>=1<<601:return None
    need(b.mul(q,v)==f,'contact check')
    return trim(q)
def attempt(d,n,T,trip):
    z,f,s,_,_=surface(d,n,T,trip)
    if s!=None:return None
    v,k,den=proposed(d,n,z,trip[1])
    b=Budget();over=False;hit=False
    try:
        g=exact_div(f,v,b)
        if g:
            def decide(x):
                value=sign_test(x,T,trip,184)[0]
                return sign_test(b.factor(x),T,trip,184)[0] if value is None else value
            i,j=decide(v),decide(g)
            if i!=None and j!=None:s=i*j;hit=True
        if s==None:s=sign_test(b.factor(f),T,trip,184)[0]
    except Over:over=True
    return [k,den,int(hit),'?' if s==None else s,b.bits,b.steps,b.products,int(over)]
if __name__=='__main__':
    from rotation import generate
    from width import both
    from prior import panel
    from limit import witness,rows
    def seq():
        for t,r,k in both():yield 'main',t,r,k
        for *_,r,t in generate():yield 'rotated',t,r,hashlib.sha256(panel.canonical(t,r)).hexdigest()
        for x in witness()['witnesses']:yield 'limits',A,rows(x['K']),x['key']
    front=Front()
    with open(sys.argv[1],'x') as out:
        wr=csv.writer(out,lineterminator='\n')
        wr.writerow('study key divmods denominator hit sign peak steps products over'.split())
        for study,t,r,k in seq():
            _,d,n=data(r,t)
            v=attempt(d,n,t,front.trip(t))
            if v:wr.writerow([study,k]+v)
