"""Construct synthetic subnormal cases near 10 percent without any reader input."""
from collections import Counter
from decimal import Decimal as D, localcontext
from math import comb


def difference(order, amplitude):
    rows = []
    for i in range(order+1):
        n = comb(order,i)*amplitude
        for start in range(0,n,128):
            rows.append((i,0,(-1)**(order-i)*min(n-start,128),0,0,0))
    return rows


def boundary(offset):
    # At q=(1,0), the first-coordinate numerator is 4*(exp(1/512)-1)^13.
    # Move only zero-valued keys to control D using positive differences of
    # orders 2 through 4, after reserving all required negative coefficients.
    with localcontext() as ctx:
        ctx.prec = 160
        E = {h:(D(h)/512).exp() for h in range(-128,129)}
        r = difference(13,4)
        n = D(4)*((E[1]-1)**13)*(1<<126)
        target = (D("1.1")+D(offset))*n
        D0 = sum(E[row[0]] for row in r)
        zeros = Counter()
        specs = ((2,16,4),(2,4,19),(2,1,19),(3,8,3),(3,4,10),(3,2,10),(3,1,10),
                 (4,4,4),(4,2,19),(4,1,19))
        moves = []
        for k,s,budget in specs:
            terms = [(60+j*s,(-1)**(k-j)*comb(k,j)) for j in range(k+1)]
            moves.append((terms,budget))
            for h,v in terms:
                zeros[h] += budget*max(0,-v)
        remain = 2048-len(r)-sum(zeros.values())
        left = target-D0-sum(E[h]*v for h,v in zeros.items())
        low = max(h for h in E if E[h]*remain <= left)
        count = int((left-remain*E[low])/(E[low+1]-E[low]))
        zeros[low] += remain-count
        zeros[low+1] += count
        for terms,budget in moves:
            left = target-D0-sum(E[h]*v for h,v in zeros.items())
            delta = sum(E[h]*v for h,v in terms)
            count = int(left/delta)
            if not 0<=count<=budget:
                raise ArithmeticError((terms,count,budget))
            for h,v in terms:
                zeros[h] += count*v
        if min(zeros.values())<0:
            raise ArithmeticError("negative multiplicity")
        for h,v in sorted(zeros.items()):
            r.extend([(h,0,0,0,0,0)]*v)
        if len(r)!=2048:
            raise ArithmeticError("wrong row count")
        eta = sum(E[row[0]] for row in r)/n-1
        return tuple(r),str(eta-D(".1"))
