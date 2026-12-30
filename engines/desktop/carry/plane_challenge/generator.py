"""Blind two-key-axis panel. No reader, reference inputs or entropy source."""
from collections import Counter
from hashlib import shake_256
from math import comb, factorial
from struct import unpack

FAMILIES = (
    "ordinary_dense", "ordinary_sparse",
    "near_axis", "near_both", "transport_near", "transport_far",
    "project_local", "project_far", "project_tick", "project_leak",
    "page_zero", "page_local", "page_split", "page_shuffle",
    "diff_boundary", "diff_extreme",
)
BLOCKS = range(8)
OBLIQUE = ((5,8), (7,9), (4,11), (5,11))
LARGE = ((-12,4), (-13,3), (-10,6), (-9,7))


def _name(b, f):
    return f"p{b:02d}_{f}"


def _turn(b, z):
    x,y = z
    u,v = ((x,y), (y,x), (x,-y), (-y,x))[b % 4]
    return (u,v) if b < 4 else (-u,-v)


def _directions(b):
    j = b % 4
    return tuple(_turn(b,q) for q in ((1,0), (1,1), OBLIQUE[j], LARGE[j]))


def _queries(b):
    q = _directions(b)
    j = b % 4
    return q[j:] + q[:j]


PROJECTION_ZEROS = frozenset((_name(b,f), _directions(b)[i])
                             for b in BLOCKS for f,i in (("project_local",1),("project_far",2)))
ZERO_REQUESTS = PROJECTION_ZEROS | frozenset((_name(b,"page_zero"),q)
                                             for b in BLOCKS for q in _directions(b))
BELOW_FLOOR = frozenset((_name(b,"diff_extreme"),q)
                        for b in BLOCKS for q in _directions(b)[:2])


class _Rng:
    def __init__(self, seed, b, tag):
        self.tag = (b"Lantern/plane/1\0" + len(seed).to_bytes(8,"big") + seed
                    + bytes([b]) + tag.encode("ascii") + b"\0")
        self.words = []
        self.i = 0

    def draw(self, n):
        if not 1 <= n <= 2**32:
            raise ValueError("range")
        limit = 2**32 - (2**32 % n)
        while True:
            if not self.words:
                chunk = shake_256(self.tag + self.i.to_bytes(8,"big")).digest(4096)
                self.words = list(unpack("<1024I",chunk))
                self.i += 1
            x = self.words.pop()
            if x < limit:
                return x % n

    def shuffle(self, items):
        for i in range(len(items)-1,0,-1):
            j = self.draw(i+1)
            items[i],items[j] = items[j],items[i]

    def sample(self, n, m):
        pool = {}
        for last in range(n-1,n-m-1,-1):
            j = self.draw(last+1)
            yield pool.get(j,j)
            pool[j] = pool.get(last,last)

    def vector(self, bound):
        return tuple(self.draw(2*bound+1)-bound for _ in range(4))

    def oriented(self, bound):
        return (1+self.draw(bound),) + self.vector(bound)[1:]


def _neg(v):
    return tuple(-x for x in v)


def _point(i):
    return (i//257-128, i%257-128)


def _bump(row, axis, inc):
    r = list(row)
    r[axis+2] += inc
    return tuple(r)


def _ordinary(seed,b):
    rng = _Rng(seed,b,"ordinary")
    keys = [_point(i) for i in rng.sample(257**2,2048)]
    vals = [rng.vector(128) for _ in keys]
    # An odd global sum makes the first-coordinate polynomial nonzero.
    v = vals[-1]
    odd = sum(w[0] for w in vals[:-1]) % 2
    vals[-1] = (2*rng.draw(128+odd)-127-odd,) + v[1:]
    n = (9,23,37,61)[b % 4]
    indices = [i % n for i in range(2048)]
    rng.shuffle(indices)
    yield "ordinary_dense", [k+v for k,v in zip(keys,vals)]
    yield "ordinary_sparse", [keys[i]+v for i,v in zip(indices,vals)]


def _quartets(seed,b):
    # Use two distinct displacement vectors with oblique dot product 1.
    rng = _Rng(seed,b,"quartets")
    A,B = OBLIQUE[b % 4]
    u = pow(A,-1,B)
    v = (1-A*u)//B
    gx,gy = u+B,v-A
    streams = [[] for _ in range(4)]
    for _ in range(512):
        t = 2 + rng.draw(10)
        hx,hy = u+t*B,v-t*A
        x = -128 + rng.draw(257-gx-hx)
        y = -128-gy-hy + rng.draw(256+gy+hy)
        w = rng.oriented(128)
        for rows,(dx,dy) in zip(streams,((1,0),(1,1),(u,v),(hx,hy))):
            rows.extend(((x,y,*w),(x+dx,y+dy,*_neg(w)),
                         (x+gx,y+gy,*_neg(w)),(x+dx+gx,y+dy+gy,*w)))
    for f,rows in zip(FAMILIES[2:6],streams):
        _Rng(seed,b,"quartet-order").shuffle(rows)
        yield f,rows


def _projection(seed,b):
    A,B = OBLIQUE[b % 4]
    for local in (True,False):
        tag = "project_local" if local else "project_far"
        rng = _Rng(seed,b,tag)
        rows = []
        for _ in range(1024):
            step = 1 + rng.draw(4 if local else 12)
            dx,dy = (step,-step) if local else (B*step,-A*step)
            x = -128 + rng.draw(256-dx)
            y = -128-dy + rng.draw(257+dy)
            w = rng.oriented(127)
            rows.extend(((x,y,*w),(x+dx,y+dy,*_neg(w))))
        versions = [(tag,rows)]
        if not local:
            tick,leak = rows.copy(),rows.copy()
            tick[1] = _bump(tick[1],1+b%3,1 if b<4 else -1)
            leak[1] = (leak[1][0]+1,*leak[1][1:])
            versions.extend((("project_tick",tick),("project_leak",leak)))
        for f,items in versions:
            _Rng(seed,b,tag+"-order").shuffle(items)
            yield f,items


def _pages(seed,b):
    rng = _Rng(seed,b,"pages")
    dense = [_point(i) for i in rng.sample(257**2,512)]
    peaks = [_point(i) for i in rng.sample(257**2,16)]
    points = [(0,0),(1,1)] + dense + peaks*16
    points += [(rng.draw(11)-5,rng.draw(11)-5) for _ in range(1024-len(points))]
    first,second = [],[]
    for k in points:
        v = rng.oriented(127)
        first.append(k+v)
        second.append(k+_neg(v))
    signal = second.copy()
    signal[0] = _bump(signal[0],b%4,-1)
    signal[1] = _bump(signal[1],b%4,1)
    order = list(range(1024))
    rng.shuffle(order)

    def place(mates,delta):
        rows = []
        for page in range(16):
            p,r = 64*page,64*(page^delta)
            rows.extend(first[i] for i in order[p:p+64])
            rows.extend(mates[i] for i in order[r:r+64])
        return rows
    local = place(signal,0)
    split = 1 << (b%4)
    yield "page_zero",place(second,split)
    yield "page_local",local
    yield "page_split",place(signal,split)
    scattered = local.copy()
    rng.shuffle(scattered)
    yield "page_shuffle",scattered


def _grid(r,s,A):
    # Directions (1,0) and (1,1). Distinct coefficient sites form a parallelogram.
    data = {}
    for i in range(r+1):
        for j in range(s+1):
            u,v = i-r//2,j-s//2
            data[u+v,v] = A*(-1)**(r+s-i-j)*comb(r,i)*comb(s,j)
    return data


def _differences(seed,b):
    rng = _Rng(seed,b,"differences")
    specs = [(7,5,1) if b%2==0 else (7,6,4), (8,7,4)]
    maps = [_grid(*spec) for spec in specs]
    support = sorted(set(maps[0])|set(maps[1]))
    count = {k:2*((max(abs(d.get(k,0)) for d in maps)+255)//256) for k in support}
    free = [(x,y) for x in range(-15,16) for y in range(-15,16) if (x,y) not in count]
    rng.shuffle(free)
    for k in free[:(2048-sum(count.values()))//2]:
        count[k] = 2
    signs = tuple(1-2*rng.draw(2) for _ in range(4))
    for f,d in zip(FAMILIES[-2:],maps):
        fill = _Rng(seed,b,f+"-fill")
        rows = []
        for k,n in count.items():
            c = d.get(k,0)
            used = 2*((abs(c)+255)//256)
            if c:
                q,rem = divmod(c,used)
                for i in range(used):
                    rows.append(k+tuple(t*(q+(i<rem)) for t in signs))
            for _ in range((n-used)//2):
                v = fill.vector(128)
                rows.extend((k+v,k+_neg(v)))
        _Rng(seed,b,"difference-order").shuffle(rows)
        yield f,rows


def generate(seed_bytes):
    """Yield (name, family, 2048 immutable six-int rows, four signed pair queries)."""
    if type(seed_bytes) is not bytes or not seed_bytes:
        raise ValueError("provide a nonempty byte seed")
    for b in BLOCKS:
        for make in (_ordinary,_quartets,_projection,_pages,_differences):
            for f,rows in make(seed_bytes,b):
                out = tuple(_turn(b,r[:2])+r[2:] for r in rows)
                yield _name(b,f), f, out, _queries(b)


def _need(cond, why):
    if not cond:
        raise AssertionError(why)


def _group(rows,q):
    sums = {}
    for x,y,*v in rows:
        k = (x,y) if q is None else q[0]*x+q[1]*y
        s = sums.setdefault(k,[0]*4)
        for i,t in enumerate(v):
            s[i] += t
    return {k:tuple(v) for k,v in sums.items() if any(v)}


def _project(rows,q):
    return [(x*q[0]+y*q[1],*v) for x,y,*v in rows]


def _test_block(b,streams):
    j = b % 4
    q0,q1,q2,q3 = _directions(b)
    _need(tuple(streams)==FAMILIES,"order")
    dense,sparse = [streams[f] for f in FAMILIES[:2]]
    _need(len({r[:2] for r in dense})==2048 and
          len({r[:2] for r in sparse})==(9,23,37,61)[j],"occupancy")
    _need(all(x[2:]==y[2:] for x,y in zip(dense,sparse)) and
          sum(r[2] for r in dense)%2==1,"ordinary values")
    for i,q in ((2,q0),(4,q2)):
        a,h = [streams[f] for f in FAMILIES[i:i+2]]
        _need(_project(a,q)==_project(h,q) and a!=h,"matched projected rows")
    local,far,tick,leak = [streams[f] for f in FAMILIES[6:10]]
    _need(_group(local,None) and _group(far,None),"genuine projection zero")
    for rows in (tick,leak):
        _need(sum(x!=y for x,y in zip(rows,far))==1,"single-row change")
    s = _group(tick,q2)
    _need(len(s)==1 and sum(map(abs,next(iter(s.values()))))==1,"one tick")
    u = _group(leak,q2)
    _need(len(u)==2 and all(sum(col)==0 for col in zip(*u.values())),"key leak")
    zero,local,split,shuf = [streams[f] for f in FAMILIES[10:14]]
    _need(not _group(zero,None) and Counter(local)==Counter(split)==Counter(shuf),
          "page multiset")
    _need(sum(x!=y for x,y in zip(zero,split))==2,"page edits")
    _need(len(_group(local,None))==2,"residual sites")
    for t in range(2048):
        other = t if t%128<64 else t^(128<<j)
        _need(local[t]==split[other] and local[t][:2]==local[t^64][:2],"page pairing")
    boundary,extreme = [streams[f] for f in FAMILIES[-2:]]
    _need(all(x[:2]==y[:2] and max(map(abs,x[:2]))<=15
              for x,y in zip(boundary,extreme)),"difference positions")
    directions = ((1,0),(1,1),OBLIQUE[j],LARGE[j])
    for rows,(r,s,A) in ((boundary,(7,5,1) if j%2==0 else (7,6,4)),(extreme,(8,7,4))):
        _need(len(_group(rows,None))==(r+1)*(s+1),"mixed-grid support")
        for q,(a,beta) in zip((q0,q1,q2,q3),directions):
            grouped = _group(rows,q)
            for t in range(r+s+1):
                expected = 0 if t<r+s else abs(A*factorial(t)*a**r*(a+beta)**s)
                for i in range(4):
                    val = sum(v[i]*h**t for h,v in grouped.items())
                    _need(abs(val)==expected,"mixed integer moment")


def selftest():
    seed = b"PUBLIC-PLANE-STRUCTURE-ONLY-0001"
    all_names,zeros,all_requests = set(),set(),set()
    tally = Counter()
    for idx,(x,y) in enumerate(zip(generate(seed),generate(seed),strict=True)):
        _need(x==y,"replay")
        b,i = divmod(idx,16)
        if i==0:
            streams = {}
        name,f,rows,qs = x
        _need(name==_name(b,f) and name not in all_names,"identity")
        all_names.add(name)
        _need(type(rows) is tuple and len(rows)==2048 and
              all(type(r) is tuple and len(r)==6 and
                  all(type(t) is int and abs(t)<=128 for t in r) for r in rows),"domain")
        _need(type(qs) is tuple and len(qs)==len(set(qs))==4 and
              all(type(q) is tuple and len(q)==2 and all(type(t) is int for t in q)
                  and 1<=sum(map(abs,q))<=16 for q in qs),"queries")
        for q in qs:
            if not _group(rows,q):
                zeros.add((name,q))
            tally[q] += 1
            all_requests.add((name,q))
        streams[f] = rows
        if i==15:
            _test_block(b,streams)
    _need(len(all_names)==128 and len(all_requests)==512,"size")
    _need(all(tally[q]==tally[_neg(q)] for q in tally),"query signs")
    _need(zeros==ZERO_REQUESTS and len(zeros)==48 and len(PROJECTION_ZEROS)==16,
          "zero labels")
    _need(len(BELOW_FLOOR)==16 and BELOW_FLOOR <= all_requests-zeros,"floor labels")
    print("PASS  128 streams  512 queries  48 zeros  16 projection-only  16 floor controls")


if __name__=="__main__":
    selftest()
