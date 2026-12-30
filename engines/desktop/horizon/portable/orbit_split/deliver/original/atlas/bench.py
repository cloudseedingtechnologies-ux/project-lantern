"""Finite-alphabet comparator for 2048 planar rows and 544 signed queries.

make() returns the fixed ROM. build(rows,buf) returns a tree and deterministic
setup accounting. read(tree,buf,q,cap=24576) consults one 512-byte record.
Only public arithmetic is loaded. No reader modules or global path edits.
"""
import ast
import builtins
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from math import factorial,gcd
from pathlib import Path
from types import ModuleType, SimpleNamespace

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
OLD = HOME / "input" / "old"
S = 1<<344
MASS_ERR = 1625*2048+1
VALUE_ERR = 1625*262144+1
PREFIX = 129*44
PLAN_OFFSET = PREFIX + 2*33*33
ALL = tuple((a,b) for a in range(-16,17) for b in range(-16,17)
            if 0 < abs(a)+abs(b) <= 16)
QUERY_INDEX = {q:i for i,q in enumerate(ALL)}
ROM_SIZE = 69649
TREE_SIZE = 31*512
BAND = 64
PINS = {
    "input/old/meter.py":"4551aaff3d4667e1cd2ee20c8a8ff7d193887dca8c29e80fce2e0ab286a54c8a",
    "input/old/numeric.py":"5d5cd5fa8597b8fc3f1cd49deca266f45fd78f445eef6be33dd7522fa8c464e4",
    "study/fast.py":"c3d5b98233fcf72d6ce73edfadbafe4b8fb36b36889ecd7d0d0c1ded58289083",
}


def _need(ok,message):
    if not ok:
        raise ValueError(message)


def _load():
    # No import-path changes. Supply the one packed.need helper expected by
    # the pinned meter in a private module namespace. All min/max calls here
    # have two operands, so the arity-three correction is inapplicable.
    for rel,h in PINS.items():
        _need(sha256((HOME/rel).read_bytes()).hexdigest()==h,"arithmetic source pin")
    meter = ModuleType("_atlas_pinned_meter")
    meter.__file__ = str(OLD/"meter.py")
    def private_import(name,*args,**kwargs):
        if name=="packed":
            return SimpleNamespace(need=_need)
        return builtins.__import__(name,*args,**kwargs)
    meter.__builtins__ = dict(vars(builtins),__import__=private_import)
    exec(compile(Path(meter.__file__).read_bytes(),meter.__file__,"exec"),meter.__dict__)
    def instrument(path):
        tree=ast.parse(path.read_text())
        for j,node in enumerate(tree.body):
            if isinstance(node,ast.FunctionDef):
                tree.body[j]=meter.Instrument().visit(node)
        return compile(ast.fix_missing_locations(tree),str(path),"exec")
    return meter,instrument(HOME/"study"/"fast.py"),instrument(HERE/"kernel.py")


_METER,_FAST,_KERNEL = _load()


def _ray(a,b):
    g = gcd(a,b)
    if a<0 or (not a and b<0):
        g = -g
    return a//g,b//g


_RAYS = tuple(sorted({_ray(*q) for q in ALL}))
_PLAN = tuple((a,tuple((b,i,_RAYS.index(_ray(a,b))) for i,(x,b) in enumerate(ALL) if x==a))
              for a in range(-16,17))


def _floor(t):
    # Exact degree-160 rational sum with positive tail below 2^-440.
    if t == 0:
        return S
    n = d = 1
    for j in range(160,0,-1):
        d *= 512*j
        n = d+abs(t)*n
    lo = (n<<440)//d
    hi = lo+2
    if t < 0:
        lo,hi = (1<<880)//hi, -((-(1<<880))//lo)
    _need(lo>>96 == hi>>96,"Q344 floor")
    return lo>>96


@lru_cache(maxsize=1)
def make():
    _need(2*4**161 << 440 < factorial(161),"exponential tail")
    common = [_floor(64*i) for i in range(-32,33)] + [_floor(i) for i in range(64)]
    data = bytearray(b"".join(x.to_bytes(44,"little") for x in common))
    for x in range(-16,17):
        for y in range(-16,17):
            i=QUERY_INDEX.get((x,y))
            if i is None:
                data.extend(b"\0\0")
            else:
                data.extend(bytes([1+i//18, i%18]))
    # Two public bytes per offline entry: the signed second coordinate
    # with bias 16, and the unoriented primitive-ray index for zero checks.
    for _,bs in _PLAN:
        for b,_,ray in bs:
            data.extend(bytes([b+16,ray]))
    return bytes(data).ljust(ROM_SIZE,b"\0")


def _query(q):
    _need(type(q) is tuple and len(q)==2 and all(type(x) is int for x in q)
          and q in QUERY_INDEX,"invalid query")
    return q


def _rows(rows):
    _need(type(rows) in (tuple,list) and len(rows)==2048,"2048 rows required")
    bands = [[] for _ in range(257)]
    for row in rows:
        _need(type(row) is tuple and len(row)==6 and all(
            type(x) is int and -128<=x<=128 for x in row),"row domain")
        bands[row[1]+128].append(row)
    return bands


def _witness(rows,query):
    # Returns a bit for each coordinate whose grouped sums vanish identically.
    grouped = {}
    for x,y,u,v,w,z in rows:
        key=(x,y) if query is None else query[0]*x + query[1]*y
        c=grouped.get(key)
        if c is None:
            grouped[key]=[u,v,w,z]
        else:
            c[0]+=u
            c[1]+=v
            c[2]+=w
            c[3]+=z
    mask = 0
    for j in range(4):
        if not any(c[j] for c in grouped.values()):
            mask |= 1<<j
    return mask


def _address(i):
    return 512*(i//18)+28*(i%18)


def _record(mass,vals,mask):
    # 5-byte unsigned mass, four signed 5-byte numerators, common numerator
    # shift, then a denominator shift nibble and four witness bits.
    shift = mass.bit_length()-40
    _need(310<=shift<=321,"mass exponent")
    drop = max(0,max(map(abs,vals)).bit_length()-39)
    _need(drop <= 329,"numerator exponent")
    out = bytearray((mass>>shift).to_bytes(5,"little"))
    for v in vals:
        out.extend((v>>drop).to_bytes(5,"little",signed=True))
    out.extend(drop.to_bytes(2,"little"))
    out.append(((shift-310)<<4)|mask)
    return out


def _centers(H,L,rows,a,bs):
    # A band keeps at most 64*5 one-word entries live. 32*5 accumulating
    # double-word products are the largest set of current second-pass sums.
    wx = []
    for x in range(-128,129):
        t=a*x
        wx.append(((H[(t>>6)+32]*L[t&63])>>344)+29)
    accum = [[0,0,0,0,0] for _ in bs]
    for start in range(0,257,BAND):
        stop = min(start+BAND,257)
        groups = []
        for k in range(start,stop):
            d = n0 = n1 = n2 = n3 = 0
            for x,_,u,v,w,z in rows[k]:
                c=wx[x+128]
                d+=c
                n0+=u*c
                n1+=v*c
                n2+=w*c
                n3+=z*c
            groups.append((k-128,d,n0,n1,n2,n3))
        for (b,_,_),g in zip(bs,accum):
            d,n0,n1,n2,n3=g
            for y,h,u,v,w,z in groups:
                t=b*y
                c=((H[(t>>6)+32]*L[t&63])>>344)+29
                d+=h*c
                n0+=u*c
                n1+=v*c
                n2+=w*c
                n3+=z*c
            g[:]=d,n0,n1,n2,n3
    return accum

def _estimate(probes,eligible):
    # Deterministic numerical setup estimate, separate from the hard query
    # tariff. Upper-charge double-precision products and accumulator adds,
    # including zero terms. See NOTE.md for the counted schedule.
    n = len(ALL)
    x = len(_PLAN)*257
    y = n*257
    centers = x+y
    first = 2048*len(_PLAN)
    dot = 5*y
    U = Counter()
    # One split weight: t, two addresses, two ROM reads, one Q344 product.
    U.update(Mult=2*centers,Add=2*centers,RShift=2*centers,BitAnd=centers,
             rom=2*centers,wide=2*centers)
    # Include bucket and feature-coordinate offsets, and read the
    # two-byte setup schedule once per entry.
    U.update(Mult=4*first,Add=6*first+2048,Sub=x+n,rom=n)
    U.update(Mult=dot,Add=dot,wide=2*dot)
    # Reduce Q688 to Q344, test four magnitudes, and form packed fields.
    U.update(RShift=10*n,wide=5*n,abs=8*n,Compare=4*n,bit_length=2*n,
             Sub=3*n,max=4*n,LShift=5*n,BitAnd=4*n,Add=n+eligible)
    # Global and exceptional exact group checks: one direct upper allowance
    # per row for four sums and four zero comparisons. Charge two products
    # and an addition per row to form each extra projected code.
    rows = 2048*(1+probes)
    U.update(Add=4*rows+2048*probes,Compare=4*rows,Mult=4096*probes,
             LShift=4*(1+probes))
    U.update(Add=4*(1+probes))
    units = {k:U[k] for k in _METER.PRICE}
    return dict(credits=sum(units[k]*c for k,c in _METER.PRICE.items()),
                units=units,query_entries=n,x_weights=x,y_weights=y,
                first_pass_rows=first,second_pass_products=dot,
                projected_witness_queries=eligible,projected_witness_passes=probes,
                witness_rows=rows,rom_bytes=2*44*centers+2*n,
                logical_raw_passes=1+len(_PLAN)+1+probes,
                logical_raw_bytes=14336*(1+len(_PLAN)+1+probes))


def build(rows,buf):
    """Return the 31-slot store and a reproducible arithmetic setup estimate."""
    _need(type(buf) is bytes and buf==make(),"canonical ROM required")
    by_y = _rows(rows)
    both = [int.from_bytes(buf[i:i+44],"little") for i in range(0,PREFIX,44)]
    H,L = both[:65],both[65:]
    tree = bytearray(TREE_SIZE)
    base = _witness(rows,None)
    witnesses = {}
    eligible = 0
    cursor=0
    for a in range(-16,17):
        end=cursor+2*(16-abs(a))+1-int(a==0)
        bs=[(buf[PLAN_OFFSET+2*i]-16,i,buf[PLAN_OFFSET+2*i+1])
            for i in range(cursor,end)]
        cursor=end
        accum = _centers(H,L,by_y,a,bs)
        for (b,i,r),fields in zip(bs,accum):
            d,*n = (x>>344 for x in fields)
            mask = base
            if any(abs(x)<=VALUE_ERR and not (base & (1<<j)) for j,x in enumerate(n)):
                eligible += 1
                if r not in witnesses:
                    witnesses[r]=_witness(rows,(a,b))
                mask=witnesses[r]
            at=_address(i)
            tree[at:at+28]=_record(d,n,mask)
        del accum
    return bytes(tree),_estimate(len(witnesses),eligible)


def _decode(slot,j):
    at = j*28
    mass = int.from_bytes(slot[at:at+5],"little")
    fields = tuple(int.from_bytes(slot[k:k+5],"little",signed=True)
                   for k in range(at+5,at+25,5))
    drop = int.from_bytes(slot[at+25:at+27],"little")
    meta = slot[at+27]
    _need(drop<=329 and (meta>>4)<=11 and mass>=1<<39,"field bounds")
    return mass,fields,drop,meta>>4,meta&15


def read(tree,buf,q,cap=24576):
    """Read one record and charge the directed box, gate and any exclusion."""
    x,y=_query(q)
    _need(type(cap) is int and 0<=cap<=24576,"budget")
    _need(len(tree)==TREE_SIZE and len(buf)==ROM_SIZE,"wire lengths")
    meter=_METER.Meter(cap,buf)
    f=meter.fn
    exec(_FAST,f.__dict__)
    exec(_KERNEL,f.__dict__)
    visits=[]
    trace=[]
    attempted=traffic=0
    negative=None
    def done(outcome,reason,words=()):
        return dict(status="YES" if words else "HOLD",outcome=outcome,words=words,
                    reason=reason,visits=visits,opens=[],attempts=attempted,
                    credits=meter.cost,units=meter.t,trace=trace,rom_bytes=traffic,
                    denied=meter.denied,negative=negative)
    try:
        meter.tick("rom")
        traffic=2
        offset=PREFIX+2*((x+16)*33+y+16)
        slot,j=buf[offset:offset+2]
        _need(1<=slot<=31 and j<18,"query address")
        visits.append(slot)
        data=tree[(slot-1)*512:slot*512]
        decoded=_decode(data,j)
        box=f.unpack_box(*decoded)
        attempted=1
        words,ok=f.rectangle_wide(box)
        trace.append(dict(action="atlas",scale=S,box=box,words=words,ok=ok,cost=meter.cost))
        if ok:
            return done("YES","atlas",words)
        impossible=f.exclude_relative(box,words,decoded[-1])
        negative=dict(rule="relative_denominator_or_subnormal",nonzero=decoded[-1]!=15,
                      impossible=impossible,cost=meter.cost)
        trace[-1]["negative"]=negative
        return done("IMPOSSIBLE" if impossible else "HOLD","impossible" if impossible else "box")
    except _METER.Halt:
        return done("HOLD","budget")
