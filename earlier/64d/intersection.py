"""Exact postcheck for a concentric box intersected with an L2 ball.

The certificate accepts rational data, including exactly decoded finite BF16
outputs. A Python float passed in is interpreted as that exact binary number.
This reference does not construct the enclosure or measure storage traffic.
"""
from fractions import Fraction as F
from itertools import product


def dot(a, b):
    return sum((x*y for x, y in zip(a, b)), F(0))


def params(center, caps, radius, tol):
    c, r = tuple(map(F, center)), tuple(map(F, caps))
    R, t = F(radius), F(tol)
    if not c or len(c) != len(r) or min(r) < 0 or R < 0 or not 0 <= t < 1:
        raise ValueError("Invalid dimension, radius or tolerance")
    return c, r, min(R*R, dot(r, r)), t*t


def candidate(center, caps, radius, tol):
    """A real-valued decision witness. The slack is only a sign test."""
    c, r, r2, t2 = params(center, caps, radius, tol)
    k = [max(-h, min(h, t2*x)) for x, h in zip(c, r)]
    excess = sum((t2*x - u)**2 for x, u in zip(c, k))
    slack = (1-t2)*(r2 - t2*dot(c, c)) - excess
    return [x-u for x, u in zip(c, k)], slack


def support_parts(coeff, caps, budget):
    """Support h_K(coeff) as linear + sqrt(radicand), budget=R^2."""
    nonzero = [(abs(x), h) for x, h in zip(coeff, caps) if x]
    nonzero.sort(key=lambda xh: xh[1]/xh[0])
    sq = dot(coeff, coeff)
    linear = F(0)
    for a, h in nonzero:
        if budget*a*a <= h*h*sq:
            break
        linear += a*h
        budget -= h*h
        sq -= a*a
    return linear, budget*sq


def violation(center, caps, radius, tol, output, *, quick=False):
    """Return A,B for max squared violation A + 2 sqrt(B).
    With quick=True return the cheaper box-support upper bound instead.
    """
    c, r, r2, t2 = params(center, caps, radius, tol)
    z = tuple(map(F, output))
    if len(z) != len(c):
        raise ValueError("Output width")
    k = [x-v for x, v in zip(c, z)]
    u = [b-t2*x for b, x in zip(k, c)]
    base = dot(k,k) - t2*dot(c,c) + (1-t2)*r2
    if quick:
        return base + 2*dot(map(abs,u), r), F(0)
    a,b = support_parts(u, r, r2)
    return base + 2*a, b


def accepts(parts):
    a,b = parts
    return a <= 0 and a*a >= 4*b


def require(ok):
    if not ok:
        raise ArithmeticError("Self-test failed")


def tests():
    t = F(1,10)
    c = [1]*64
    caps = [F(1,4096)]*62 + [F(3,4)]*2
    z = [1]*62 + [F(253,256)]*2
    for R, quick_ok in [(F(3201,4000),True), (F(801,1000),False)]:
        nominal, decision = candidate(c,caps,R,t)
        require(decision < 0 and accepts(violation(c,caps,R,t,nominal)))
        require(candidate(c,caps,2,t)[1] > 0)  # Box alone
        require(candidate(c,[R]*64,R,t)[1] > 0)  # Ball alone
        quick = violation(c,caps,R,t,z,quick=True)
        full = violation(c,caps,R,t,z)
        require(accepts(quick)==quick_ok and accepts(full))
        require(not accepts(violation(c,caps,R,t,[1-t*t]*64)))
        require(not accepts(violation(c,caps,R,t,c)))
        print("64D R =",R,"quick =",quick[0],"exact A, B =",*full)
    count=0
    # A direct endpoint oracle on every 2D box when the ball is redundant.
    for c in product((-3,0,4),repeat=2):
        for caps in product((0,F(1,4),1),repeat=2):
            for t in (F(0), F(1,10), F(1,2)):
                for z in product((-3,0,4),repeat=2):
                    scores=[]
                    for signs in product((-1,1),repeat=2):
                        y=[x+h*s for x,h,s in zip(c,caps,signs)]
                        scores.append(sum((x-v)**2-t*t*x*x for x,v in zip(y,z)))
                    a,b = violation(c,caps,2,t,z)
                    require(max(scores) >= a and (max(scores)-a)**2 == 4*b)
                    count+=1
    print("Exact all-corner comparisons", count)
    # General 1D interval intersection oracle at radii above and below cap.
    count=0
    for x,h,R,t in product(range(-4,5),range(4),range(4),[F(0),F(1,10),F(1,2),F(3,4)]):
        endpoints=(x-min(h,R),x+min(h,R))
        expected=max(y-t*abs(y) for y in endpoints)<=min(y+t*abs(y) for y in endpoints)
        z,S=candidate([x],[h],R,t)
        require(expected==(S<=0)==accepts(violation([x],[h],R,t,z)))
        count+=1
    print("Scalar intersection comparisons", count)
    require(accepts((F(-2),F(1))) and not accepts((F(2),F(1))))
    require(support_parts([F(3),F(4)], [F(3), F(4)], F(1)) == (0,25))
    require(support_parts([F(3),F(4)], [F(1), F(4)], F(5)) == (3,64))
    require(support_parts([F(3),F(0)], [F(1), F(4)], F(5)) == (3,0))
    print("PASS")


if __name__=="__main__":
    tests()
