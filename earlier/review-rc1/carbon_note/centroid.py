"""Exact finite tests of the joint-centroid statements. Run with python3 -IBS centroid.py."""
from fractions import Fraction as F
from itertools import combinations_with_replacement, product
from math import floor


def require(ok, details):
    if not ok:
        raise ValueError(details)


def support(weights, t, b, a):
    """Exact support by sorted prefix sums, also covering a=b and t=a."""
    w = sorted(weights, reverse=True)
    m = len(w)
    require(m > 0 and w[-1] >= 0 and b <= t <= a, 'domain')
    return m*t*w[-1] + sum((w[j-1]-w[j])*min(j*a, m*t-(m-j)*b)
                           for j in range(1,m))


def three(w, r, d, p):
    t = min(d,r)
    return (support(w, t, -r, r), support(w, d, d-p, d+p),
            support(w, t, max(-r,t-p), min(r,t+p)))


def box(pairs, r, d, p):
    """Exact independent intervals by a single sort and a scan of all pivots."""
    t, m = min(r,d), len(pairs)
    a, b = min(r,t+p), max(-r,t-p)
    def h(i,x):
        return pairs[i][int(x>=0)]*x
    base = sum(h(i,b) for i in range(m))
    if a == b:
        return base
    k = floor(F(m*(t-b),a-b))
    if k == m:
        return sum(h(i,a) for i in range(m))
    v = m*t-k*a-(m-k-1)*b
    g = [h(i,a)-h(i,b) for i in range(m)]
    order = sorted(range(m),key=g.__getitem__,reverse=True)
    selected = set(order[:k])
    top = sum(g[i] for i in selected)
    return base+top+max(h(i,v)-h(i,b)+(g[order[k]]-g[i] if i in selected else 0)
                        for i in range(m))


def main():
    q = F(1,4)
    require(three([2,1],1,q,1)==(F(3,2),F(7,4),F(3,2)), 'strictness witness')
    require(three([2,1],1,1,1)==(3,4,3), 'saturation')
    require(three([2,1,1,0],1,q,1)==(3,3,F(11,4)), 'four-row example')
    ternary = max(sum(w*y for w,y in zip([2,1,1,0],x))
                  for x in product([-1,0,1],repeat=4)
                  if abs(sum(x))<=1 and all(abs(4*y-sum(x))<=4 for y in x))
    require(ternary==2, 'ternary example')
    require(box([(0,1)]*2,1,0,1)==1 and three([1,1],1,0,1)[2]==0, 'all-upper')
    print('two-row supports (Phi1, Phi2, joint) = (3/2, 7/4, 3/2)')
    print('four-row joint = 11/4, ternary maximum = 2, [0,1]^2 worst = 1')
    cases = strict = 0
    for m in range(2,9):
        for d,p in product([q,2*q,3*q],[2*q,3*q,1,5*q,6*q]):
            if not 1-d < p < 1+d:
                continue
            c = m*p/(1-d+p)
            for w in combinations_with_replacement([3,2,1,0],m):
                one,two,joint = three(w,1,d,p)
                drops = [j for j in range(1,m) if w[j-1]>w[j]]
                require(joint<=min(one,two), (w,d,p))
                require((joint<one)==any(j>c for j in drops), (w,d,p,'one'))
                require((joint<two)==any(j<c for j in drops), (w,d,p,'two'))
                cases += 1
                strict += int(joint<min(one,two))
    print(f'prefix criterion verified in {cases} cases, {strict} strict against both')
    checked = 0
    for m in range(1,5):
        for pairs in combinations_with_replacement([(0,0),(0,1),(1,1),(0,2),(1,3)],m):
            for d,p in [(0,1),(q,1),(q,2),(2*q,0),(1,1),(2,1),(2*q,3*q)]:
                value = box(pairs,1,d,p)
                brute = max(three(w,1,d,p)[2] for w in product(*pairs))
                require(value==brute, (pairs,d,p,value,brute))
                checked += 1
    print(f'{checked} independent interval boxes matched exhaustive weight corners')


if __name__=='__main__':
    main()
