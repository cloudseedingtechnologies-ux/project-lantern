"""Exact fixed-query and all-query prefix state counts, standard library only."""
from math import comb, gcd


def quartet(c):
    """Number of signed four-vectors requiring exactly c physical rows."""
    return (256*c+1)**4 - ((256*c-255)**4 if c else 0)


# (1-z)^4 times the row-cost generating series for one projected tick.
P = tuple(sum((-1)**i*comb(4,i)*quartet(r-i) for i in range(min(4,r)+1))
          for r in range(5))


def states(n, h=1024):
    """Coefficient of z^h in P^n/(1-z)^(4n+1) by logarithmic derivative."""
    c = [1]
    for i in range(1,h+1):
        s = 0
        for j in range(1,min(5,i)+1):
            pj = P[j] if j < 5 else 0
            s += (((n+1)*j-i)*pj + (n*(5-j)+1+i-j)*P[j-1])*c[i-j]
        q, rem = divmod(s,i)
        if rem:
            raise ArithmeticError('nonintegral state count')
        c.append(q)
    return c[h]


def independent(n, h=1024):
    """Alternative coefficient extraction via P^n first and binomial convolution."""
    poly = [1]
    for i in range(1,h+1):
        s = sum(((n+1)*j-i)*P[j]*poly[i-j] for j in range(1,min(i,4)+1))
        x, rem = divmod(s,i)
        if rem:
            raise ArithmeticError('nonintegral polynomial coefficient')
        poly.append(x)
    total = 0
    choose = 1
    for i in range(h+1):
        total += poly[h-i]*choose
        choose = choose*(4*n+i+1)//(i+1)
    return total


def small(n, h):
    """Plain shell-count convolution independent of the rational rewrite."""
    counts = [1]+[0]*h
    for _ in range(n):
        counts = [sum(counts[i-j]*quartet(j) for j in range(i+1)) for i in range(h+1)]
    return sum(counts)


def table():
    # Up to signs and swapping axes there are 41 distinct projection sizes.
    for n in range(1,7):
        for h in range(10):
            if not small(n,h) == states(n,h) == independent(n,h):
                raise ArithmeticError('small coefficient mismatch')
    windows = [(x,y) for x in range(1,17) for y in range(x+1)
               if x+y <= 16 and gcd(x,y)==1]
    out = []
    for a,b in windows+[(0,0)]:
        if a:
            n = 257*(a+b)-a*b
            if n != len({a*x+b*y for x in range(-128,129) for y in range(-128,129)}):
                raise ArithmeticError('projection alphabet')
        else:
            n = 257**2
        z = states(n)
        if z != independent(n):
            raise ArithmeticError('large coefficient mismatch')
        bits = (z-1).bit_length()
        out.append(dict(keys=n, primitive=[a,b] if a else None, bits=bits,
                        bytes=(bits+7)//8, slots512=(bits+4095)//4096))
    return sorted(out,key=lambda t:t['keys'])


if __name__ == '__main__':
    import json
    print(json.dumps(dict(polynomial=P, state_bounds=table()), sort_keys=True, indent=2))
