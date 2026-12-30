"""Exhaust all unordered pairs in two seven-bin binary prefix families.
Use algebraic realizability and independently enclose each query using exp(jT/A).
"""
import sys
from pathlib import Path
from math import comb
from itertools import combinations
from collections import Counter
import json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from state_test import need,M,B,PLACES,H,RESERVE,exp_interval


def contact(code):
    # Coefficients at increasing degrees, code bit 6 multiplies (X-1)^0.
    return tuple(sum(comb(k,j)*(-1)**(k-j)*((code>>(6-k))&1) for k in range(j,7))
                 for j in range(7))


def test(which):
    sign = 1 if which=='mass' else -1
    def half(d,v,prefix):
        for m,t,q in zip(PLACES,d,v):
            need((m+67)*M<=t<(m+134)*M,'unreachable mass')
            if prefix:need(0<=q<(1<<156),'small prefix')
            else:need(-m*B<=q<(m+1)*B,'unreachable suffix')
        return (d,v)
    families=[]
    for code in range(128):
        p=contact(code)
        d=tuple((m+97)*M + (x if which=='mass' else 0) for m,x in zip(PLACES,p))
        v=tuple(128+(0 if which=='mass' else x) for x in p)
        top=[(m+134)*M-1 for m in PLACES]
        cd=tuple(z-((t+z-r)%11) for z,t,r in zip(top,d,H))
        cv=tuple(sign*((10*(t+z)+r)//11)-x for x,t,z,r in zip(v,d,cd,H))
        families.append((half(d,v,True),half(cd,cv,False)))
    need(len(set(row[0] for row in families))==128,'prefix collision')
    exp=[[exp_interval(j*t) for j in range(7)] for t in range(8)]
    def bounds(t,coeffs):
        pos,neg=0,0
        for c,(l,h) in zip(coeffs,exp[t]):
            pos+=c*(l if c>=0 else h)
            neg+=c*(h if c>=0 else l)
        return pos,neg
    def check(t,left,tail,preferred):
        (d,v),(cd,cv)=left,tail
        a,b=bounds(t,[u+w for u,w in zip(d,cd)])
        n,m=bounds(t,[sign*(u+w) for u,w in zip(v,cv)])
        need(0<n<=m<a<=b,'unit range')
        if preferred:
            need((10*(b-n)<<1059)<n*((1<<1059)-10),'preferred margin')
        else:need(11*m<10*a,'failed to exclude feasible')
    orders=Counter()
    ties=0
    for i,k in combinations(range(128),2):
        left,tail=families[i]
        right=families[k][0]
        degree=7-(i^k).bit_length()
        t=1+(i+k)%7
        check(t,left,tail,True)
        check(t,right,tail,False)
        orders[degree]+=1
        d,v=right
        cd,cv=tail
        residual=11*sign*(sum(v)+sum(cv))-10*(sum(d)+sum(cd))
        need((residual==0)==(degree>0) and residual<=0,'zero tick degeneracy')
        ties+=residual==0
    need(sum(orders.values())==8128 and ties==4032,'coverage')
    return dict(pairs=sum(orders.values()),degrees=dict(orders),zero_tick_ties=ties)


if __name__=='__main__':
    print(json.dumps({k:test(k) for k in ['mass','numerator']},sort_keys=True,indent=2))
