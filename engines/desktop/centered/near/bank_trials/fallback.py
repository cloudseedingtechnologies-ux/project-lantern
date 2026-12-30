"""Test horizon fall-through on mathematical coefficients, without asserting physical realizability."""
from pathlib import Path
import sys,json
from fractions import Fraction
from math import factorial,comb,gcd,lcm
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from physical import need,read,route,order,sha,js
from early import prefix
from spot import series,interval
def five():
    # Fifth-order poles with 13 nodes. Invert each cofactor to order 4.
    parts=[]
    for i in range(13):
        r=[Fraction(1)]+[Fraction(0)]*4
        for j in range(13):
            if i!=j:
                q=[Fraction((-1)**h*comb(4+h,h),(i-j)**(5+h))for h in range(5)]
                r=[sum(q[l]*r[h-l]for l in range(h+1))for h in range(5)]
        parts.append([x/factorial(h)for h,x in enumerate(r[::-1])])
    for h in range(65):
        v=sum(x*factorial(k)*comb(h,k)*j**(h-k)for j,row in enumerate(parts)for k,x in enumerate(row)if k<=h)
        need(v==int(h==64),'order 64')
    f=[sum(v*(1<<(90*(4-k)))for k,v in enumerate(row))for row in parts]
    scale=lcm(*(x.denominator for x in f))
    raw=[int(x*scale)for x in f]
    d=gcd(*raw)
    return [x//d for x in raw]
def audit():
    root=HERE.parent
    r,_,_,_,_=read(root/'desktop/base',root/'centered_proof/result_v2/intervals.json')
    t=1<<59
    hard=five()
    need(sum(map(abs,hard))<1<<601,'range')
    out=[]
    def test(name,f,t,near,target,degree,comparisons):
        a,k=route(t)
        m=order(a)[1]
        frozen=r.certificate(f,a,k)
        need(frozen==series(f,t),'full sign')
        p,n,c=prefix(f,a,k,m,near,(40,56))
        l,h=interval(f,t)
        sign=1 if l>0 else -1 if h<0 else 0 if l==h==0 else None
        need(sign==target==frozen[-1]==p[-1] and n==degree and c==comparisons,'proof')
        if n==m:need(p==frozen,'continuation')
        out.append(dict(name=name,phi_bits=sum(map(abs,f)).bit_length(),T=t,near=near,sign=sign,
             comparisons=c,degree=n,full=m,coefficients=sha(js(f)),clipped=abs(p[2])==1<<2250))
    test('strict positive after two inconclusive checks',hard,t,True,1,168,3)
    test('strict negative after two inconclusive checks',[-x for x in hard],t,True,-1,168,3)
    test('identity',[0]*13,t,True,0,168,3)
    test('positive independent of nearest',[1]+[0]*12,t,False,1,40,1)
    test('negative without nearest',[-1]+[0]*12,t,False,-1,168,3)
    test('negative with nearest',[-1]+[0]*12,t,True,-1,40,1)
    test('order equals first check',[1]+[0]*12,((1<<41)-1)//6,True,1,40,1)
    return dict(status='PASS',tests=out,scope='Arithmetic only. These coefficients do not assert any legal attention input or direct dispatch.')
if __name__=='__main__':print(json.dumps(audit(),indent=2,sort_keys=True))
