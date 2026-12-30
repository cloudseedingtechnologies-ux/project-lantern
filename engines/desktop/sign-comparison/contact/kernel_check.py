"""Additional integral sign test. Replay all 120 rotated requests plus the edge grid.
Also check exact row normalization, floors and exact rational guard implications.
"""
from pathlib import Path
import sys,json,lzma,math,random
from fractions import Fraction as Q
from collections import Counter
HERE=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(HERE),str(BASE/'post'),str(BASE/'scripts')]
import controls,integrated,pressure,integral_reader as ir,algebra
from audit import need,digest,js,unpack,paired
need(Path(controls.__file__).resolve()==HERE/'controls.py','control module')
def gcds(h):
    # Evaluate every polynomial row at grid points, invert with finite differences.
    L=h*13
    nodes=list(range(-6,7))*h
    m=[[math.prod(x-y for i,y in enumerate(nodes) if i!=j) for x in range(L)] for j in range(13)]
    polys=[controls.interpolate(row) for row in m]
    G=[]
    for i in range(L):
        a=[sum((1+z)**j*(1-z)**(12-j)*v[i] for j,v in enumerate(polys)) for z in range(13)]
        G.append(controls.interpolate(a))
    return [math.gcd(*col) for col in zip(*G)]
def strict(cells,T,h):
    k=(T&-T).bit_length()-1
    alpha=T>>k
    c=[u*g*(alpha if r%2 else 1) for r,(u,g) in enumerate(zip(cells,integrated.GCD))]
    j=next((i for i,v in enumerate(c) if v),None)
    res=integrated.first_term(cells,T,h)
    if j is None:
        need(res[1]=='zero','zero')
        return res
    z=Q(T,1<<150)
    U=Q(1,1)
    while U/2>=z:U/=2
    L=h*13
    left=(L+j+1)*abs(c[j])
    bound=sum((2*(j+1)*abs(c[i])*U**(i-j) for i in range(j+1,13)),Q(0))
    exact=left>bound
    need(res[2:]==(j,left,math.floor(bound)),'exact dyadic floor')
    need(res[0]==((1 if c[j]>0 else -1) if exact else None),'vote')
    if exact:
        v=[abs(a)*z**r/math.comb(L+r,r) for r,a in enumerate(c)]
        need(v[j]>2*sum(v[j+1:]),'integral order condition')
    return res

def cases():
    rng=random.Random(6637105)
    summary=Counter()
    for h in (3,4):
        need(gcds(h)==list(integrated.GCD),'row normalization')
        for i in range(13):
            for j in range(16):
                t=([1,(1<<85)-1,1<<85,1<<17,65537]+[rng.randrange(1,1<<85) for _ in range(11)])[j]
                c=[0]*i+[rng.choice((-1,1))*rng.randrange(1,1<<30)]+[rng.randrange(-(1<<400),1<<400) for _ in range(12-i)]
                summary[strict(c,t,h)[1]]+=1
        # Saturated, inconclusive and exactly equal comparisons. These are synthetic
        # coefficient arrays, outside the physical stream and without accuracy claims.
        need(integrated.first_term([1<<2558]+[1]*12,1,h)[1]=='width','width')
        need(integrated.first_term([0]*13,1,h)[1]=='zero','all zero')
        d=13*h+1
        for tweak in (-1,0,1):
            c=[1,-((d<<147)+tweak)]+[0]*11
            s,reason,_,left,charge=strict(c,1,h)
            need((s==1)==(tweak<0),'strict parity at floor')
            summary['edge_'+reason]+=1
    return summary

def main():
    fixture=json.loads((HERE/'pressure.json').read_bytes())
    d,p=pressure.source()
    data=[];totals=Counter()
    def inspect(t,rows,code,expected,key,family,identity):
        need(digest(js([t,sorted(rows)]))==key,'physical id')
        d,n,idx=unpack(t,rows,code)
        b=tuple((x,*col) for x,col in zip(d,zip(*n)))
        if t<0:b=b[::-1]
        rec=ir.decide(b,t,pressure.image,pressure.maps)
        need(''.join('%04x'%w for w in rec[0])==code and rec[1] in (expected,'HOLD'),'word/grade')
        if identity:need(digest(js(rec[6]))==identity,'polynomial key')
        ratio=None
        if rec[-1]:
            h,old,new=rec[-1]
            if old[1]=='mixed':
                need(strict(old[3],abs(t),h)==new,'independent comparison')
                if new[-1]:ratio=(new[-2]*1000000)//new[-1]
        totals[family+' '+rec[1]+' '+rec[8]]+=1
        data.append([key,family,rec[1],rec[8],ratio,digest(js(rec))])
    for row in fixture['records']:
        t,rows,code=pressure.generate(d,p,row['m'],row['mixed'])
        inspect(t,rows,code,'NO',row['key'],'mixed' if row['mixed'] else 'plain',row['margin'])
    for family in ('edges','reflections'):
        for key,_,t,rows,code,expected in paired(BASE,family):
            inspect(t,rows,code,expected,key,family,None)
    result=dict(controls=cases(),totals=totals,records=data,gcds=list(integrated.GCD),source=digest((HERE/'integrated.py').read_bytes()))
    print(json.dumps(result,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
