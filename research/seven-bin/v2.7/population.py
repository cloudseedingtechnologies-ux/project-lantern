"""Generate old, directed and stress sets. Labels never reach the decision functions."""
import sys,hashlib,os
from pathlib import Path
from collections import Counter
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from prior import panel
from prior.ref import transfer
from checks import stress
A=1<<149
def offaxis():
    from decimal import Decimal,localcontext
    # Rational, quadratic and cubic roots. Decimal is used only for picking input ticks.
    with localcontext() as ctx:
        ctx.prec=96
        for label,pol,x in [
            ('r32',[-3,2],Decimal(3)/2),('r74',[-7,4],Decimal(7)/4),
            ('phi',[-1,-1,1],(1+Decimal(5).sqrt())/2),
            ('cu',[-2,0,0,1],Decimal(2)**(Decimal(1)/3))]:
            a=int(x.ln()*A);co=[1]
            for r in range(1,6//(len(pol)-1)+1):
                g=[0]*(len(pol)+len(co)-1)
                for i,u in enumerate(pol):
                    for j,v in enumerate(co):g[i+j]+=u*v
                co=g
                for tick in (a,a+1):
                    for d in (9,11):
                        for axis in ('pos','neg','perp'):
                            z=[0]*63+[10]
                            rows=[(0,0,z,1),(0,0,[0]*64,d-1)]
                            for b,c in enumerate(co):
                                for k in range(abs(c).bit_length()):
                                    if not (abs(c)>>k)&1:continue
                                    v=[0]*64
                                    v[62 if axis=='perp' else 63]=1+(32768 if (c<0)^(axis=='neg') else 0)
                                    rows.extend([(-144+k,b,z,1),(-144+k,b,v,1),(-144+k,b,[0]*64,d-2)])
                            neg=(tick==a)
                            if neg:rows=[(j,6-b,v,n) for j,b,v,n in rows]
                            yield 'off_'+label,f'{label}-{r}-{int(neg)}-{d}-{axis}',(-tick if neg else tick),rows
def edge():
    v=[0]*63+[0x3f80]
    for p,q,t in [(33,31,44616017624380943706644622625123768908233975),
                  (154,87,407510960938781792102614973228054261146878280)]:
        for s in (0,-1,1):
            yield 'directed',f'{p}/{q}:{s}',t+s,[(0,0,panel.sign(v),p),(0,1,v,q)]
def generate():
    seen=set();labels=set()
    def accept(group,f,name,t,rows):
        key=hashlib.sha256(panel.canonical(t,rows)).hexdigest()
        if key in seen or (f,name) in labels:raise ArithmeticError((f,name,'duplicate'))
        if not abs(t)<=A or not 0<sum(y[3] for y in rows)<=65536:raise ArithmeticError('input')
        seen.add(key);labels.add((f,name))
        return group,f,name,t,rows,key
    for cohort,fn in [('directed',edge),('development',panel.build),('legacy',panel.legacy),
        ('transfer',transfer.cases),('stress',stress.cases),('offgrid',offaxis)]:
        for r in fn():
            yield accept(cohort,*r)
if __name__=='__main__':
    import json
    from collections import defaultdict
    counts=Counter();H=hashlib.sha256()
    for group,f,n,t,r,k in generate():
        counts[group]+=1;H.update(bytes.fromhex(k))
    print(json.dumps(dict(counts=counts,sha256=H.hexdigest()),indent=2,sort_keys=True))
