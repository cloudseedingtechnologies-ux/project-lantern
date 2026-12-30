"""Atlas Refine, a supplemental normalized-output finite-query comparator.

The wire contract differs from Atlas. Records carry enclosures only for
the physical output y=N/(128D). There is no stored D or N and no analogy
between the four normalized intervals and an unnormalized five-field box.
"""
import ast
from collections import Counter
from hashlib import sha256
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
PINS = {
    "atlas/bench.py":"5f39fdbf8c76c09786b094876d085848c2be8e6ea1e01e91dbf57ea69f965353",
    "atlas/kernel.py":"0dff9f821d5d3bd131659d34932e9d8e1a11a472fedd0d18439e555e7c242058",
    "atlas_refine/kernel.py":"efe8be643d7d427ed4a31f65fe3e0d1b6e4339c028f6a0a8cee09c915995cb67"
}
for rel,h in PINS.items():
    if sha256((HOME/rel).read_bytes()).hexdigest()!=h:
        raise ValueError("source pin "+rel)

# Use a private namespace for the pinned split tables, arithmetic cores and
# setup schedule. No changes to sys.path or the frozen comparator files.
A = run_path(str(HOME/"atlas"/"bench.py"))
PINS.update(A["PINS"])
_METER = A["_METER"]
_need = A["_need"]
make = A["make"]
ALL = A["ALL"]
MASS_ERR = A["MASS_ERR"]
VALUE_ERR = A["VALUE_ERR"]
ROM_SIZE = A["ROM_SIZE"]
TREE_SIZE = A["TREE_SIZE"]
PREFIX = A["PREFIX"]
PLAN_OFFSET = A["PLAN_OFFSET"]
CONTRACT = "normalized_y"


def _instrument():
    path = HERE/"kernel.py"
    tree = ast.parse(path.read_text())
    for i,node in enumerate(tree.body):
        if isinstance(node,ast.FunctionDef):
            tree.body[i]=_METER.Instrument().visit(node)
    return compile(ast.fix_missing_locations(tree),str(path),"exec")


_KERNEL = _instrument()


class Meter(_METER.Meter):
    def __init__(self,cap,buf):
        self.mult = 0
        self.peak = 0
        super().__init__(cap,buf)
        exec(_KERNEL,self.fn.__dict__)

    def op(self,s,*xs):
        v = super().op(s,*xs)
        if s=="Mult":
            self.mult = max(self.mult,xs[0].bit_length(),xs[1].bit_length())
            _need(self.mult<=511,"multiplication operand")
        self.peak = max(self.peak,v.bit_length())
        return v


def _estimate(probes,eligible,meter):
    # The old estimate charges 20 credits per old record for dropping bits,
    # setting the shifts and joining metadata. Replace just that part.
    source = A["_estimate"](probes,eligible)
    n = len(ALL)
    old = Counter(RShift=5*n,abs=4*n,bit_length=2*n,Sub=3*n,max=4*n,
                  LShift=n,Add=n)
    units = Counter(source["units"])
    units.subtract(old)
    _need(min(units.values())>=0,"shared accounting")
    units.update(meter.t)
    credits = sum(units[k]*v for k,v in _METER.PRICE.items())
    base = source["credits"]
    _need(credits==base-20*n+meter.cost,"normalization bill")
    return dict(source,units=dict(units),credits=credits,contract=CONTRACT,
                all544_credits=base,retired_record_credits=20*n,
                normalization_credits=meter.cost,normalization_units=meter.t,
                all544_plus_normalization=base+meter.cost,
                normalization_peak=meter.peak,normalization_mult=meter.mult)


def build(rows,buf):
    """Seal only. No queries, BF16 words, decision tests or study inputs."""
    _need(type(buf) is bytes and buf==make(),"canonical ROM required")
    by_y = A["_rows"](rows)
    both = [int.from_bytes(buf[i:i+44],"little") for i in range(0,PREFIX,44)]
    H,L = both[:65],both[65:]
    tree = bytearray(TREE_SIZE)
    base = A["_witness"](rows,None)
    witnesses = {}
    eligible = 0
    cursor = 0
    meter = Meter(1<<32,buf)
    normalize = meter.fn.normalize
    for a in range(-16,17):
        end=cursor+2*(16-abs(a))+1-int(a==0)
        bs=[(buf[PLAN_OFFSET+2*i]-16,i,buf[PLAN_OFFSET+2*i+1])
            for i in range(cursor,end)]
        cursor=end
        accum=A["_centers"](H,L,by_y,a,bs)
        for (b,i,r),fields in zip(bs,accum,strict=True):
            d,*n = (x>>344 for x in fields)
            mask = base
            if any(abs(x)<=VALUE_ERR and not (base & (1<<j)) for j,x in enumerate(n)):
                eligible+=1
                if r not in witnesses:
                    witnesses[r]=A["_witness"](rows,(a,b))
                mask=witnesses[r]
            packed,e=normalize(d,n,mask)
            _need(52<=e<=187 and 0<=packed<(1<<216),"record bounds")
            at=A["_address"](i)
            tree[at:at+28]=packed.to_bytes(27,"little")+bytes([e])
        del accum
    return bytes(tree),_estimate(len(witnesses),eligible,meter)


def read(tree,buf,q,cap=24576):
    """One-slot AST-metered verdict. y_box and box both denote physical y."""
    x,y=A["_query"](q)
    _need(type(cap) is int and 0<=cap<=24576,"budget")
    _need(type(tree) is bytes and len(tree)==TREE_SIZE and
          type(buf) is bytes and len(buf)==ROM_SIZE,"wire")
    meter=Meter(cap,buf)
    f=meter.fn
    visits=[]
    trace=[]
    attempted=traffic=0
    negative=None

    def done(outcome,reason,words=()):
        return dict(status="YES" if words else "HOLD",outcome=outcome,words=words,
                    contract=CONTRACT,reason=reason,visits=visits,opens=[],attempts=attempted,
                    credits=meter.cost,units=meter.t,trace=trace,rom_bytes=traffic,
                    denied=meter.denied,negative=negative,mult=meter.mult,peak=meter.peak)
    try:
        meter.tick("rom")
        traffic=2
        offset=PREFIX+2*((x+16)*33+y+16)
        slot,j=buf[offset:offset+2]
        _need(1<=slot<=31 and j<18,"query address")
        visits.append(slot)
        data=tree[(slot-1)*512:slot*512]
        at=j*28
        packed=int.from_bytes(data[at:at+27],"little")
        e=data[at+27]
        _need(52<=e<=187,"exponent")
        scale,box,nonzero=f.unpack_y(packed,e)
        attempted=1
        words,ok=f.vote_y(scale,box)
        trace.append(dict(action="normalized",contract=CONTRACT,scale=scale,
                          y_box=box,box=box,words=words,ok=ok,cost=meter.cost))
        if ok:
            return done("YES","normalized",words)
        tiny,strict=f.exclude_y(scale,box,words,nonzero)
        impossible=tiny or strict
        negative=dict(rule="normalized_subnormal_or_midpoint",nonzero=nonzero,
                      tiny=tiny,strict=strict,impossible=impossible,cost=meter.cost)
        trace[-1]["negative"]=negative
        if impossible:
            return done("IMPOSSIBLE","tiny" if tiny else "strict")
        return done("HOLD","box")
    except _METER.Halt:
        return done("HOLD","budget")
