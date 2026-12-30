"""Mosaic 1.1. Generator only. All cases are deterministic for a 32-byte seed."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'base/original/gen.py'
PIN = 'cadb259cc0a5a8034d938f54b017b7b9b274b2a6df929afc7d6e6e94212d7769'
DOMAIN = b'Lantern/Mosaic/1.1/irregular/'
GRID = [(a,b) for a in range(-16,17) for b in range(-16,17)
        if 1 <= abs(a)+abs(b) <= 16]


def need(ok):
    if not ok:
        raise ValueError('irregular panel invariant')


def choices(r, fixed):
    need(len(set(fixed)) == len(fixed) <= 16)
    return r.mix(fixed + r.mix(q for q in GRID if q not in fixed)[:16-len(fixed)])


def narrow(r, j, parent):
    family = ('scattered','fanin','slanted','clustered','zero')[j//8]
    count = (2,3,5,6,9,11,14,16)[j%8]
    if family == 'zero':
        count = (2,4,6,8,10,12,14,16)[j%8]
    ys = r.mix(range(-128,129))
    strips, others = ys[:4], ys[4:]
    # The body is in canonical (long, short) coordinates until final rotation.
    moves = {}
    positions = r.mix(range(256))
    qs = choices(r,[(1,0),(-1,0),(0,1),(0,-1)])
    if family == 'scattered':
        for k,i in enumerate(positions[:count]):
            moves[i,strips[r.pick(4)]] = (r.pick(257)-128,others[k])
    if family == 'fanin':
        # Collide physical arrivals in bursts of up to five sites.
        width = 2+r.pick(4)
        for k,i in enumerate(positions[:count]):
            loc = k//width
            moves[i,strips[0]] = (positions[32+loc]-128,others[loc])
        qs = choices(r,[(0,t) for t in (-16,-7,-2,-1,1,2,7,16)])
    if family == 'slanted':
        # A whole line of queries preserves every moved score, including sign reversal.
        a,b = r.mix([(1,1),(1,-1),(2,1),(1,-2),(3,-1),(1,3)])[0]
        qs = choices(r,[(a*t,b*t) for t in (-4,-3,-2,-1,1,2,3,4)])
        assigned = set(strips)
        for i in r.mix(range(80,176))[:count]:
            y = strips[r.pick(4)]
            for h in r.mix(k for k in range(-48,49) if k):
                v,w = i-128+b*h,y-a*h
                if w not in assigned and max(abs(v),abs(w)) <= 128:
                    moves[i,y] = (v,w)
                    assigned.add(w)
                    break
    if family == 'clustered':
        # A short displaced band with heavy concentration along both axes.
        base = r.pick(224)
        ys2 = r.mix(y for y in range(-120,121,4)
                    if not set(range(y,y+4)).intersection(strips))
        for k,i in enumerate(r.mix(range(base,base+32))[:count]):
            moves[i,strips[k%2]] = (base-128+k//4,ys2[0]+k%4)
        qs = choices(r,[(a,b) for a in (-1,0,1) for b in (-1,0,1) if a or b])
    if family == 'zero':
        for k,p in enumerate(r.mix(range(128))[:count//2]):
            src = strips[r.pick(4)]
            for i in (2*p,2*p+1):
                moves[i,src] = (r.pick(257)-128,others[k])
        qs = choices(r,[(0,t) for t in (-14,-8,-3,-1,1,3,8,14)])
    need(len(moves)==count and len({i for i,y in moves})==count)
    need(all(p[1] not in strips for p in moves.values()))
    totals = []
    if family == 'zero':
        for _ in range(128):
            lane = [r.sign()*(1+r.pick(201)) for _ in range(4)]
            totals.extend([lane,[-v for v in lane]])
    else:
        for _ in range(256):
            totals.append([r.pick(449)-224 for _ in range(4)])
    sx,sy,flip = r.sign(),r.sign(),r.pick(2)
    def turn(x,y):
        return (sy*y,sx*x) if flip else (sx*x,sy*y)
    rows = []
    for y in strips:
        for i,t in enumerate(totals):
            p = moves.get((i,y),(i-128,y))
            parent['add'](rows,r,[turn(*p)],2,t)
    return family,r.mix(rows),[turn(*q) for q in qs]


def wide(parent, seed):
    # A clustered and a dispersed version of the Breakwater source geometry.
    for batch in range(3):
        child = sha256(DOMAIN+b'wide/'+seed+bytes([batch])).digest()
        count = Counter()
        for name,family,wire,qs in parent['cases'](child):
            if family not in ('shoal','shelf'):
                continue
            r = parent['Draw'](sha256(DOMAIN+b'offset/'+child).digest(),int(name[5:]))
            n = ((3,6,10,15),(2,7,11,16),(4,5,9,13))[batch][count[family]]
            count[family] += 1
            a,b = next(q for q in qs if abs(q[0])==abs(q[1])==1)
            rows = []
            for j in range(2048):
                v = int.from_bytes(wire[j*7:j*7+7],'little')
                rows.append(tuple(((v>>(9*k))&511)-128 for k in range(6)))
            sites = Counter(row[:2] for row in rows)
            need(len(sites)==1024 and set(sites.values())=={2} and parent['pack'](rows)==wire)
            ax = min((0,1),key=lambda i:len({p[i] for p in sites}))
            ys = r.mix(sorted({p[ax] for p in sites}))
            need(len(ys)==4)
            starts = {y:min(p[1-ax] for p in sites if p[ax]==y) for y in ys}
            low = 48+r.pick(128)
            positions = r.mix(range(low,low+32) if batch==1 else range(48,208))
            assigned = set(ys)
            edits = {}
            for k,i in enumerate(positions[:n]):
                y = ys[0 if batch==2 else k%4]
                p = (y,starts[y]+i)[::1-2*ax]
                need(p in sites)
                for h in r.mix(d for d in range(-40,41) if d):
                    z = (p[0]+b*h,p[1]-a*h)
                    if z[ax] not in assigned and max(map(abs,z))<=128:
                        assigned.add(z[ax])
                        edits[p] = z
                        break
            need(len(edits)==n and len(assigned)==4+n)
            post = [edits.get(row[:2],row[:2])+row[2:] for row in rows]
            need(sum(x!=y for x,y in zip(rows,post))==2*n)
            need(all(a*x[0]+b*x[1]==a*y[0]+b*y[1] and x[2:]==y[2:]
                     for x,y in zip(rows,post)))
            yield family,post,qs
        need(count==Counter(shoal=4,shelf=4))


def controls(r, j, parent):
    # More than twenty occupied coordinate values on either axis.
    # Four irregular grids, four unstructured sets, all at 1024 distinct sites.
    if j<4:
        xs,ys = (r.mix(range(-128,129))[:32] for _ in range(2))
        sites = [(x,y) for x in xs for y in ys]
    else:
        sites = []
        seen = set()
        while len(sites)<1024:
            p = (r.pick(257)-128,r.pick(257)-128)
            if p not in seen:
                sites.append(p)
                seen.add(p)
    rows = []
    for p in sites:
        parent['add'](rows,r,[p],2,[r.pick(449)-224 for _ in range(4)])
    return 'control',r.mix(rows),choices(r,[(16,0),(-16,0),(0,16),(0,-16)])


def cases(seedhex):
    seed = bytes.fromhex(seedhex) if isinstance(seedhex,str) else seedhex
    need(type(seed) is bytes and len(seed)==32 and sha256(SRC.read_bytes()).hexdigest()==PIN)
    parent = runpy.run_path(str(SRC))
    def stream(i):
        return parent['Draw'](sha256(DOMAIN+b'other/'+seed).digest(),i)
    def all_rows():
        for i in range(40):
            yield narrow(stream(i),i,parent)
        yield from wide(parent,seed)
        for j in range(8):
            yield controls(stream(64+j),j,parent)
    seen = set()
    for i,(family,rows,queries) in enumerate(all_rows()):
        need(len(rows)==2048 and all(len(row)==6 and max(map(abs,row))<=128 for row in rows))
        need(len(set(queries))==len(queries)==16 and all(q in GRID for q in queries))
        wire = parent['pack'](rows)
        digest = sha256(wire).digest()
        need(len(wire)==20480 and digest not in seen)
        seen.add(digest)
        yield 'ir%02d'%i,family,wire,queries
    need(len(seen)==72)


if __name__=='__main__':
    # Deterministic development control, never the scored draw.
    h = sha256()
    counts = Counter()
    for sid,f,wire,qs in cases('00'*32):
        counts[f] += 1
        h.update(wire)
        h.update(bytes(c+16 for q in qs for c in q))
    print(dict(counts),h.hexdigest())
