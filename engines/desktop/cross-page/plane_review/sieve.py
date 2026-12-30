"""Exact scalar-query zero flags for 2D integer keys. No producer or data imports."""


def _gcd(x, y):
    while y:
        x, y = y, x % y
    return x


DIRECTIONS = tuple((a,b) for a in range(17) for b in range(-16,17)
                   if (a or b > 0) and a+abs(b) <= 16 and _gcd(a, abs(b)) == 1)


def _group(rows):
    groups = {}
    count = 0
    for row in rows:
        count += 1
        if count > 2048 or len(row) != 6 or any(
                type(i) is not int or i < -128 or i > 128 for i in row):
            raise ValueError('invalid 2D row')
        x,y,p,q,r,s = row
        old = groups.get((x,y))
        if old is None:
            groups[x,y] = (p,q,r,s)
        else:
            a,b,c,d = old
            groups[x,y] = (a+p,b+q,c+r,d+s)
    if count != 2048:
        raise ValueError('expected exactly 2048 rows')
    # Count mass is needed for approximation, but never for exact zero.
    return tuple((x,y,*values) for (x,y),values in groups.items() if any(values))


def _first(groups):
    """Return the first nonzero vector form, coefficients in increasing x order."""
    for degree in range(17):
        binom = 1
        coeff = []
        nonzero = False
        for i in range(degree+1):
            p = q = r = s = 0
            for x,y,v,w,u,t in groups:
                z = x**i * y**(degree-i)
                p += v*z
                q += w*z
                r += u*z
                s += t*z
            nonzero = nonzero or bool(p or q or r or s)
            coeff.append((p*binom,q*binom,r*binom,s*binom))
            binom = binom*(degree-i)//(i+1)
        if nonzero:
            return coeff
    return None


def _vanishes(form, a, b):
    degree = len(form)-1
    p = q = r = s = 0
    for i,(u,v,w,z) in enumerate(form):
        monomial = a**i * b**(degree-i)
        p += monomial*u
        q += monomial*v
        r += monomial*w
        s += monomial*z
    return not (p or q or r or s)


def _project(groups, a, b):
    """Check the exact integer sum on every fiber of this direction."""
    sums = {}
    for x,y,v,w,u,t in groups:
        key = a*x+b*y
        p,q,r,s = sums.get(key, (0,0,0,0))
        sums[key] = (p+v,q+w,r+u,s+t)
    return all(not any(col) for col in sums.values())


def profile(rows):
    """Return (answers, nonzero keys, first degree or None, projections tested)."""
    groups = _group(rows)
    if not groups:
        return frozenset(DIRECTIONS), 0, None, 0
    form = _first(groups)
    if form is None:
        candidates = DIRECTIONS
        degree = None
    else:
        degree = len(form)-1
        if not degree:
            return frozenset(), len(groups), 0, 0
        candidates = tuple((a,b) for a,b in DIRECTIONS if _vanishes(form,a,b))
        if len(candidates) > degree:
            raise ArithmeticError('projective root bound violated')
    answers = frozenset((a,b) for a,b in candidates if _project(groups,a,b))
    return answers, len(groups), degree, len(candidates)


def zero_flags(rows):
    """Return exactly the primitive sign-normalized directions with zero output.

    Each row is (x,y,v0,v1,v2,v3). The returned set contains (a,b) with
    gcd(a,b)=1, 1 <= |a|+|b| <= 16 and a>0 or (a=0 and b>0).
    """
    return profile(rows)[0]
