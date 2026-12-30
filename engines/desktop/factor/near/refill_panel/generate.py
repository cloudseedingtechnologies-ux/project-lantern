"""Input-only development transfer. Python standard library. No reader import or score.
Every run uses a supplied 32-byte seed and the adjacent precommitted data file.
"""
from pathlib import Path
from hashlib import sha256, shake_256
from math import comb
import json, struct

PIN = "7edcfc199618c8a748e36b49b10d25b938e381d08ffde9e811aaf46e8ba126ce"
ROW = struct.Struct("<5h")
I = ((1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1))
H2 = ((1,0,1,0),(1,0,-1,0),(0,1,0,1),(0,1,0,-1))
H3 = ((1,-1,-1,0),(1,1,0,1),(1,0,1,-1),(0,-1,1,1))
H4 = ((1,1,1,1),(1,-1,1,-1),(1,1,-1,-1),(1,-1,-1,1))

def need(x):
    if not x:
        raise ValueError("refill panel contract")

class Draw:
    """Counter stream for reproducibility. Independent domain per group."""
    def __init__(self, seed, i):
        state = b"Lantern-Refill-v1\0" + bytes([i]) + seed
        self.words = struct.iter_unpack("<I", shake_256(state).digest(65536))
    def pick(self, n):
        return next(self.words)[0] % n
    def sign(self):
        return (1,-1)[self.pick(2)]
    def shuffle(self, a):
        for i in range(len(a)-1, 0, -1):
            j = self.pick(i+1)
            a[i], a[j] = a[j], a[i]
        return a
    def orientation(self):
        return self.sign(), self.pick(2), self.shuffle(list(range(4))), [self.sign()for _ in range(4)]
    def calls(self):
        k = 2 + self.pick(15)
        return tuple(self.shuffle([1, -1, k, -k]))

def basis(steps):
    p = [1]
    for n in steps:
        p = [x-y for x,y in zip([0]*n+p, p+[0]*n)]
    return p

def series(f, n, terms):
    col = [0]*256
    for extra, k, s in terms:
        for i, x in enumerate(basis(f[:n] + extra), k):
            col[i] += s*x
    return col

def calibrated(c, rng, axis, H, direction, shift, perm, signs):
    counts, columns = c
    rows = []
    for i, (n, v) in enumerate(zip(counts, zip(*columns, strict=True), strict=True)):
        sums = [sum(u*a*b for u,a,b in zip(v, axis, row)) for row in H]
        terms = [divmod(t*sums[j], n)for t,j in zip(signs,perm)]
        key = direction*(i - 128 + shift)
        for u in range(n):
            rows.append((key, *(a + int(u<r) for a,r in terms)))
    return packed(rng.shuffle(rows))

def packed(rows):
    need(len(rows)==2048 and all(len(v)==5 and all(-128<=u<=128 for u in v)for v in rows))
    return b"".join(ROW.pack(*v) for v in rows)

def ordinary(rng, i):
    support = (1,3,18,31,32,33,128,257)[i]
    keys = [-128,128] + rng.shuffle(list(range(-127,128)))[:support-2] if support>=2 else [rng.pick(257)-128]
    rows = []
    if i in (0,6):
        # Every occupied key has a group mean on a rounding tie.
        for j in range(512):
            for u in range(4):
                rows.append((keys[j%support], 64+int(u==0), -65+int(u==0), -100-int(u==0), 120+int(u!=0)))
    elif i==1:
        # Extreme signed pairs whose exact means vanish at every key.
        for j in range(1024):
            t=[rng.pick(257)-128 for _ in range(4)]
            for s in (-1,1):
                rows.append((keys[j%3], *(s*v for v in t)))
    elif i==2:
        # A signed 17th difference. Half the row capacity suffices for these grouped sums.
        start = rng.pick(240)-128
        counts = [(comb(17,j)+127)//128 for j in range(18)]
        counts[0] += 2048-sum(counts)
        for j, n in enumerate(counts):
            a,r = divmod((-1)**j*comb(17,j), n)
            for u in range(n):
                t=a+int(u<r)
                rows.append((start+j,t,-t,0,0))
    else:
        for j in range(2048):
            key=keys[j%support]
            a=rng.pick(257)-128
            b=128*rng.sign()
            rows.append((key,a,b,-a if i==5 else rng.pick(257)-128,0 if i==4 else -b))
    need(len({r[0]for r in rows})==support)
    return packed(sorted(rows)), packed(rng.shuffle(rows))

def cases(seed_bytes):
    need(type(seed_bytes) is bytes and len(seed_bytes)==32)
    b = Path(__file__).with_name("data.json").read_bytes()
    need(sha256(b).hexdigest()==PIN)
    data = json.loads(b)
    f = data["F"]
    book = data["packet"]
    pick = Draw(seed_bytes, 201)
    protected = pick.shuffle(book["aligned"][:])
    broad = pick.shuffle([v for v in range(len(book["choices"])) if v not in protected[:8]])
    pool = data["contact"]["classes"]
    for item in pool:
        for bucket in item["fourth"]:
            pick.shuffle(bucket)
    i = 0
    for j in range(16):
        rng = Draw(seed_bytes, j)
        orient = rng.orientation()
        qs = rng.calls()
        axis = [rng.sign()for _ in range(4)]
        selected = protected[j] if j<8 else broad[j-8]
        a, b = book["choices"][selected]
        side = [series(f,n,[([],k,1)]) for n,k in (a,b)]
        cols = book["coordinates"] + side
        countpair = rng.shuffle(book["counts"][:])
        family = "aligned" if j<8 else "general4" if j<12 else "general3"
        for counts in countpair:
            raw = calibrated((counts,cols), rng, axis, H4 if j<12 else H3, *orient)
            yield f"refill{i:02d}", family, raw, qs
            i += 1
    for j in range(8):
        rng = Draw(seed_bytes,16+j)
        orient = rng.orientation()
        qs = rng.calls()
        axis = [rng.sign()for _ in range(4)]
        src = pool[j%2]
        third = series(f,*src["third"])
        signs = rng.shuffle([0,1])
        for matrix, family in [(H2,"rotated"),(I,"direct")]:
            for sign in signs:
                fourth=series(f,*src["fourth"][sign][j//2])
                cols=data["contact"]["coordinates"]+[third,fourth]
                raw = calibrated(([8]*256,cols),rng,axis,matrix,*orient)
                yield f"refill{i:02d}", family, raw, qs
                i += 1
    for j in range(8):
        rng=Draw(seed_bytes,24+j)
        qs=rng.calls() if j not in (2,7) else tuple(rng.shuffle([1,-1,16,-16]))
        for raw in ordinary(rng,j):
            yield f"refill{i:02d}", "ordinary", raw, qs
            i+=1
    need(i==80)
