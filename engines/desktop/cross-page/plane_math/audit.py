"""Independent numerical and tariff checks for full-budget planar events.

verify(event, policy, degree, q, tree, buf) raises ValueError on disagreement.
Query centers and direction certificates are separately audited upstream.
"""
from bisect import bisect_right
from collections import Counter
from functools import lru_cache
from itertools import product
from math import comb, factorial, gcd, prod
from struct import unpack, pack

Q = 1 << 224
SHIFT = 1 << 126
UNIT = 1 << 133
POLICIES = ("Raw", "Group", "Pair", "Sieve", "Rays")
DEGREES = (10,14,16)
LEVELS = (0,1,2,4,8,16,32,64,128,256,512,1024,4096,16384,65536,262144)
TARIFF = dict(Add=1,Sub=1,USub=1,Mult=2,FloorDiv=8,RShift=1,LShift=1,BitAnd=1,
              abs=1,min=1,max=1,bit_length=1,Compare=1,isqrt=64,rom=4,wide=2)
QUERIES = tuple((a,b) for a in range(-16,17) for b in range(-16,17)
                if 0 < abs(a)+abs(b) <= 16)


def _need(ok, msg):
    if not ok:
        raise ValueError(msg)


def _ray(a,b):
    f = 1 if a > 0 or (a==0 and b > 0) else -1
    g = gcd(abs(a),abs(b))
    return (f*a//g, f*b//g)


DIRECTIONS = tuple(sorted({_ray(a,b) for a,b in QUERIES}))
DINDEX = {q:DIRECTIONS.index(_ray(*q)) for q in QUERIES}


def _unit(word):
    f = unpack(">f",pack(">I",word << 16))[0]
    n,d = f.as_integer_ratio()
    return n*UNIT//d


GRID = tuple(_unit(w) for w in range(0x3F81))


def feature(x,i,d):
    if d != 16:
        return x**i
    high = x+(i-1)//2
    return prod(range(high-i+1,high+1))//factorial(i)


@lru_cache(maxsize=3)
def peak(d):
    return tuple(max(abs(feature(x,i,d)) for x in range(-128,129)) for i in range(d+1))


@lru_cache(maxsize=3)
def layout(d):
    m = peak(d)
    return tuple(tuple(((limit*m[i]*m[j]).bit_length()+8)//8
                 for j in range(d+1) for i in range(d+1-j))
                 for limit in (2048,262144,262144,262144,262144))


def size(policy,d):
    return 48 + {"Sieve":20,"Rays":320}.get(policy,0) + sum(map(sum,layout(d)))


def _charge(C):
    return sum(TARIFF[k]*v for k,v in C.items())


def _uint(buf,at,width):
    return int.from_bytes(buf[at:at+width],"little")


def _tested_until_nonzero(values):
    return next((j for j,x in enumerate(values,1) if x),len(values))


def _prices(policy,q,tree,buf):
    # Count from metadata, with comparisons short-circuiting in field order.
    C = Counter()
    packed = _uint(tree,0,48)
    _need(packed >> 380 == 0, "tally pad")
    units = [tuple((packed>>(19*j))&524287 for j in range(start,start+5))
             for start in (0,5,10,15)]
    paired = policy in ("Pair","Sieve","Rays")
    for row in units:
        _need(row[0]+2*sum(row[1:]) <= 262144, "tally range")
        _need(paired or not any(row[1:]), "unpaired transport")
    traffic = 0
    if policy in ("Sieve","Rays"):
        C.update(rom=1)
        traffic += 1
        i = DINDEX[q]
        _need(buf[(q[0]+16)*33+q[1]+16] == i, "direction ROM")
        if policy == "Sieve":
            C.update(RShift=1,BitAnd=2,LShift=1)
            if (_uint(tree,48,20) >> i)&1:
                return None,C,traffic
        else:
            fields = _uint(tree,48+2*i,2)
            caps = [LEVELS[(fields>>(4*j))&15] for j in range(4)]
            C.update(rom=4,Compare=_tested_until_nonzero(caps))
            traffic += 12
            if not any(caps):
                return None,C,traffic

    e = _uint(buf,1089,29)
    C.update(rom=1,Mult=5)
    traffic += 29
    delta = [0]*4
    if paired:
        a,b = q
        gaps = (abs(a),abs(b),abs(a+b),abs(a-b))
        delta = [_uint(buf,1089+29*(x+1),29) for x in gaps]
        C.update(abs=4,Add=21,Sub=1,Mult=16,rom=4)
        traffic += 116
    rates = (e,*delta)
    costs = [sum(x*y for x,y in zip(row,rates)) for row in units]
    if policy == "Rays":
        costs = [min(x,e*y) for x,y in zip(costs,caps)]
        C.update(min=4,Mult=4)
    C.update(Compare=_tested_until_nonzero(costs))
    return ((2048*e,*costs) if any(costs) else None),C,traffic


def _projection_counts(d,active):
    n = d+1
    t = n*(n+1)//2
    # Two triangular changes of basis, each with C(d+3,3) products.
    transforms = 2*comb(d+3,3) if d==16 else 0
    C = Counter(Mult=2*d + 2*t + transforms + active*t,
                Add=transforms + active*t + 5, Sub=5,
                Compare=n*n + 5, rom=t*(1+int(d==16)))
    return C,t*(30+8*int(d==16))


def _proposal(lo,hi,den,C):
    # Binary search a complete grid of finite unit-range BF16 values.
    m = (lo+hi)*SHIFT
    x = min(abs(m), den*UNIT)
    C.update(Add=1,Mult=2,abs=1,min=1,Compare=1)
    if x == 0:
        return 0
    i = bisect_right(GRID,x//den)-1
    if i == len(GRID)-1:
        side = -1  # clipped to exactly one
    else:
        side = 2*x-(GRID[i]+GRID[i+1])*den
    w = i + int(side > 0 or (side==0 and i%2))
    neg = m < 0 and w != 0
    C.update(bit_length=2,Sub=4,max=2,LShift=2,FloorDiv=1,
             Mult=3,Add=2+int(neg),Compare=3+int(side<=0)+int(m<0),
             BitAnd=int(side==0))
    return w + (32768 if neg else 0)


def _corner(d, nums, units):
    # Original gate, without completing squares or bounding coordinates.
    return 100*sum((n*SHIFT-d*z)**2 for n,z in zip(nums,units)) <= sum(
        (n*SHIFT)**2 for n in nums)


def gate(box):
    """Return (four words, rectangle verdict, tariff histogram) from endpoints."""
    _need(len(box)==5 and all(len(x)==2 and all(type(v) is int for v in x)
                             and x[0] <= x[1] for x in box), "rectangle shape")
    dl,dh = box[0]
    _need(dl > 0, "denominator bound")
    C = Counter(Compare=2,Add=1)
    words = []
    coords = []
    for lo,hi in box[1:]:
        w = _proposal(lo,hi,dl+dh,C)
        words.append(w)
        C.update(Compare=1+int(lo==0))
        if lo or hi:
            # Lift and form the two scaled numerator endpoints.
            normal = int((w&32767) >= 128)
            C.update(Mult=5,BitAnd=1+normal,Compare=3,Add=normal,
                     RShift=normal,LShift=normal,Sub=normal,USub=int(w>=32768))
            coords.append((lo,hi,_unit(w)))
    if not coords:
        return tuple(words),True,C
    z = tuple(map(_unit,words))
    for d in (dl,dh):
        ok = all(_corner(d,ns,z) for ns in product(*box[1:]))
        C.update(Mult=4*len(coords),Sub=2*len(coords),max=len(coords),
                 Add=2*len(coords),Compare=1)
        # Independently recover the bit-length surcharges from the squared
        # gap and threshold magnitudes. Only counters depend on this form.
        sums = [0,0]
        for lo,hi,u in coords:
            dist = max(abs(100*d*u-99*n*SHIFT) for n in (lo,hi))
            for k,base in enumerate((dist,abs(10*d*u))):
                term = base**2
                C["wide"] += int(2*base.bit_length() > 511)
                C["wide"] += int(max(term,sums[k]).bit_length() > 511)
                sums[k] += term
        C["wide"] += int(max(sums).bit_length() > 511)
        _need(ok == (sums[0] <= sums[1]), "gate equivalence")
        if not ok:
            return tuple(words),False,C
    return tuple(words),True,C

def ceiling(policy,d):
    """Conservative full-path bound, allowing mutually exclusive branches."""
    C = Counter(rom=1,Mult=5,Compare=4)
    traffic = 29
    if policy in ("Pair","Sieve","Rays"):
        C.update(abs=4,Add=21,Sub=1,Mult=16,rom=4)
        traffic += 116
    if policy == "Sieve":
        C.update(rom=1,RShift=1,BitAnd=2,LShift=1)
        traffic += 1
    if policy == "Rays":
        C.update(rom=5,Mult=4,min=4,Compare=4)
        traffic += 13
    proj,traffic2 = _projection_counts(d,5)
    C.update(proj)
    C.update(Compare=2,Add=1)
    for _ in range(4):
        C.update(Add=1,Mult=2,abs=1,min=1,Compare=1)
        C.update(bit_length=2,Sub=4,max=2,LShift=2,FloorDiv=1,Mult=3,
                 Add=3,Compare=5,BitAnd=1)
        C.update(Compare=5,Mult=5,BitAnd=2,Add=1,RShift=1,LShift=1,Sub=1,USub=1)
    C.update(Mult=32,Sub=16,max=8,Add=16,Compare=2,wide=34)
    return dict(credits=_charge(C),rom_bytes=traffic+traffic2,
                packet_bytes=size(policy,d),slots=(size(policy,d)+511)//512,
                units={k:C[k] for k in TARIFF})


def verify(event, policy, degree, q, tree, buf):
    """Audit one unrestricted (24,576-credit) event with a prevalidated ROM.

    Deliberately does not establish the root metadata or the projection
    centers. Check these independently before relying on a reported verdict.
    """
    _need(policy in POLICIES and degree in DEGREES, "method")
    _need(type(q) is tuple and q in DINDEX and all(type(x) is int for x in q), "query")
    _need(len(tree)==15872 and len(buf)==69649, "physical lengths")
    _need(event["attempts"]==1 and len(event["trace"])==1, "attempt count")
    item = event["trace"][0]
    box = item["box"]
    radii,C,traffic = _prices(policy,q,tree,buf)
    if radii is None:
        which,scale,visits = "zero",1,1
        _need(tuple(map(tuple,box)) == ((32,131072),)+((0,0),)*4, "zero enclosure")
    else:
        which,scale = "polynomial",Q
        visits = (size(policy,degree)+511)//512
        active = sum(x != 0 for x in radii)
        pc,byte_count = _projection_counts(degree,active)
        C.update(pc)
        traffic += byte_count
        _need(len(box)==5 and all(hi-lo==2*r and (r or lo==0)
                                  for (lo,hi),r in zip(box,radii)), "price action")
    _need(item["action"]==which and item["scale"]==scale, "scale or action")
    words,ok,G = gate(box)
    C.update(G)
    budget = ceiling(policy,degree)
    _need(_charge(C) <= budget["credits"] <= 24576, "budget bound")
    _need(all(C[k] <= budget["units"][k] for k in TARIFF), "operation bound")
    _need(tuple(item["words"]) == words and item["ok"] is ok, "proposal or gate")
    _need(tuple(event["words"]) == (words if ok else ()), "delivery")
    _need(event["status"] == ("YES" if ok else "HOLD"), "status")
    _need(event["reason"] == (which if ok else "box"), "stop reason")
    _need(event["visits"] == list(range(1,visits+1)) and not event["opens"], "data reads")
    _need(event["denied"] is None and event["rom_bytes"]==traffic, "ROM or halt")
    _need(item["cost"] == event["credits"] == _charge(C), "tariff")
    _need(event["units"] == {k:C[k] for k in TARIFF}, "category mismatch")
    return True
