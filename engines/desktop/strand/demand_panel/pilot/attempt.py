"""Synthetic scalar demand panel v1. One 32-byte draw is supplied by the operator."""
import hashlib
import struct
from math import comb

SIGNED = tuple(range(-16, 0)) + tuple(range(1, 17))
# q, difference order, amplitude, nearest word, boundary denominator,
# numerator origin, final switch order, copies of stride 64, switch origin.
CONTACTS = (
    (1,13,4,1,11, -16,7,6,  24),
    (1,13,4,1, 9, -24,7,6,-120),
    (2,14,1,5,11, -90,7,8,  48),
    (2,14,1,4, 9,-128,7,2,  56),
    (3,15,1,5,11,-128,7,4,  56),
    (3,15,1,4, 9,-128,6,2,  24),
    (4,16,1,5,11, -64,7,2,  24),
    (4,16,1,4, 9, -90,7,4,   0),
    (5,17,1,3,11,  -8,6,2,   0),
    (5,17,1,3, 9,  24,6,8, -34),
)
WAVES = ((35,8), (36,10), (39,11), (41,12), (37,13), (37,14), (35,15), (40,12))
SUPPORTS = (1,2,4,8,15,22,23,24,30,31,32,33,64,128,256,257)

def require(b, label):
    if not b:
        raise ValueError(label)

class Draw:
    """Modulo indexing. This deterministic design is not a random population model."""
    def __init__(self, seed):
        self.seed = b'lantern.demand.a/' + seed
        self.block = 0
        self.words = []
    def pick(self, n):
        if not self.words:
            self.words = list(struct.unpack('<512I', hashlib.shake_256(
                self.seed + struct.pack('<I', self.block)).digest(2048)))
            self.block += 1
        return self.words.pop() % n
    def sign(self):
        return 1-2*self.pick(2)
    def perm(self, items):
        a = list(items)
        for j in range(len(a)-1, 0, -1):
            k = self.pick(j+1)
            a[k], a[j] = a[j], a[k]
        return a

def orientation(rng):
    return rng.sign(), tuple((i, rng.sign()) for i in rng.perm(range(4)))

def physical(group, frame, rng):
    # Fixed group totals, integer splitting and round-robin offsets. Every row
    # remains within tick limits. Shuffling affects order, never group totals.
    mirror, lanes = frame
    out = []
    for k, n, vals in group:
        require(-128 <= k <= 128 and n > 0 and len(vals)==4, 'bad group')
        chunks = []
        for index, sign in lanes:
            s = sign * vals[index]
            require(abs(s) <= n*128, 'unrealizable group')
            u, v = divmod(s, n)
            shift = rng.pick(n)
            chunks.append([u+int((i+shift)%n < v) for i in range(n)])
        out.extend(struct.pack('<5h', mirror*k, *x) for x in zip(*chunks))
    require(len(out)==2048, 'row count')
    return b''.join(rng.perm(out))

def weights(q):
    # Only for choosing integer fixture counts. Independent verification uses
    # direct outward exponential bounds and knows nothing about this recurrence.
    unit = 1<<416
    a = unit
    for j in range(96, 0, -1):
        a = unit + q*a//(512*j)
    w = [unit]
    for _ in range(256):
        w.append(w[-1]*a//unit)
    return w

def switches(depth, copies, origin):
    for j in range(depth):
        for gap in (1,2,4,8,16,32)+(64,)*copies:
            lo, hi = [], []
            for i in range(j+1):
                count = comb(j, i)
                s = (i-j)%2
                lo.extend([origin+i+s*gap]*count)
                hi.extend([origin+i+(1-s)*gap]*count)
            yield lo, hi

def bracket(spec, active):
    q,r,a,m,b,start,depth,copies,origin = spec
    w = weights(q)
    def mass(keys):
        return sum(w[k+128] for k in keys)
    p = {start+i:a*(-1)**((r-i)%2)*comb(r,i) for i in range(r+1)}
    base = [k for k,s in p.items() for _ in range((abs(s)+127)//128)]
    target = ((sum(w[k+128]*s for k,s in p.items())<<126)*b)//(10*m)
    choices = sorted(((mass(hi)-mass(lo), lo, hi) for lo,hi in
                      switches(depth,copies,origin)), key=lambda t:-t[0])
    n = 2048-len(base)-sum(len(lo) for _,lo,_ in choices)
    unspent = target-mass(base)-sum(mass(lo) for _,lo,_ in choices)
    require(n>0 and w[0]*n<=unspent<w[-1]*n,'coarse bracket')
    j = max(i for i in range(257) if w[i]*n<=unspent)
    rise = w[j+1]-w[j]
    high, left = divmod(unspent-w[j]*n, rise)
    base.extend([j-128]*(n-high)+[j-127]*high)
    for delta,lo,hi in choices[:-1]:
        if left>delta:
            base.extend(hi)
            left -= delta
        else:
            base.extend(lo)
    delta,lo,hi = choices[-1]
    require(0<left<delta, 'final bracket')
    for variant in (lo,hi):
        bins = {}
        for k in base+variant:
            bins[k] = bins.get(k,0)+1
        yield [(k, bins[k], [p.get(k,0)]*active+[0]*(4-active)) for k in sorted(bins)]

def polynomial(r,t):
    p = [1]
    for j in range(r):
        d = 1+j%t
        p = [b-a for a,b in zip(p+[0]*d,[0]*d+p)]
    return p

def waves(index, rng):
    p = polynomial(*WAVES[index])
    first = -128+rng.pick(258-len(p))
    if index<4:
        counts = []
        for x in p:
            n = max(1, (abs(x)+126)//127)
            counts.append(n+(2*x-n)%4)
    else:
        p = [0]*(first+128)+p+[0]*(129-first-len(p))
        first = -128
        counts = [4*max(1,(abs(x)+511)//512) for x in p]
    extra = 2048-sum(counts)
    require(extra>=0 and extra%4==0,'wave budget')
    for _ in range(extra//4):
        counts[rng.pick(len(counts))]+=4
    for sign in (1,-1):
        group = []
        for i,(n,t) in enumerate(zip(counts,p)):
            v = t*sign
            if index<4:
                sums = [(257*n+2*v)//4,(259*n-2*v)//4,v,-127*n]
            elif index<6:
                sums = [257*n//4,259*n//4,v,-v]
            else:
                sums = [v,-v,0,v] if sign>0 else [0,0,0,0]
            group.append((first+i,n,sums))
        yield group

def ladder(index, rng):
    m = SUPPORTS[index]
    keys = sorted(rng.perm(range(-128,129))[:m])
    count = [1]*m
    for j in range(2048-m):
        count[0 if j%7<index%4 else rng.pick(m)] += 1
    group=[]
    for k,n in zip(keys,count):
        totals = [n*rng.sign()*128, rng.sign()*rng.pick(n*128+1),
                  n*(rng.pick(7)-3), rng.sign()*rng.pick(2)]
        group.append((k,n,totals))
    return group

def contrast(j, rng):
    r = 13+j%5
    step = 1+j//2
    k = -128+rng.pick(257-r*step)
    p = {k+step*i: (-1)**((r-i)%2)*comb(r,i) for i in range(r+1)}
    n = {k:(abs(x)+127)//128 for k,x in p.items()}
    size = (21,41,62,114,193,257)[j]
    empty = rng.perm(k for k in range(-128,129) if k not in n)
    n.update((k,1)for k in empty[:size-len(n)])
    keys = sorted(n)
    for _ in range(2048-sum(n.values())):
        n[keys[rng.pick(size)]] += 1
    return [(k,n[k],[p.get(k,0),-p.get(k,0),0,(j%2)*p.get(k,0)]) for k in keys]

def focus(rng, address, position):
    a = rng.perm(q for q in SIGNED if q!=address)
    a.insert(position-1, address)
    return a

def draws(seed):
    rng = Draw(seed)
    for j,spec in enumerate(CONTACTS):
        frame = orientation(rng)
        order = focus(rng, frame[0]*spec[0], (1,2,4,8,16,32)[j%6])
        for g in bracket(spec,1+j%4):
            yield 'mass', physical(g,frame,rng), list(order)
    for j in range(len(WAVES)):
        frame = orientation(rng)
        order = focus(rng, frame[0], (1,32,2,16)[j%4])
        family = 'midpoint' if j<4 else 'ties' if j<6 else 'vanishing'
        for g in waves(j,rng):
            yield family, physical(g,frame,rng), list(order)
    for j in range(len(SUPPORTS)):
        yield 'ladder',physical(ladder(j,rng),orientation(rng),rng),rng.perm(SIGNED)
    for j in range(6):
        frame = orientation(rng)
        group = contrast(j,rng)
        order = [q for m in range(1,17) for q in rng.perm((m,-m))]
        yield 'contrast', physical(group,frame,rng), order
        reflected = -frame[0],frame[1]
        yield 'contrast', physical(group,reflected,rng), [-q for q in reversed(order)]

def cases(seed_bytes):
    if type(seed_bytes) is not bytes or len(seed_bytes)!=32:
        raise ValueError('exactly 32 seed bytes required')
    for j,(family,raw,qs) in enumerate(draws(seed_bytes)):
        require(tuple(sorted(qs))==SIGNED, 'signed permutation')
        yield ('demand%02d'%j, family, raw, qs)
