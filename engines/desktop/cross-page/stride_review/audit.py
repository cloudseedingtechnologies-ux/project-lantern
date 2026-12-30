"""Independent verifier for Stride events, including shortened budgets.

verify(t,tree,buf,q,event,cap=24576,stats=None) returns True or raises ValueError.
The physical stream, its zero index and the certified ROM are prerequisites.
No reader modules, runs, sampled fixtures or input streams are imported here.
"""
from importlib.util import module_from_spec, spec_from_file_location
from collections import Counter
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _dep(label,path):
    spec = spec_from_file_location(label,path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


O = _dep('_independent_ladder',HERE.parent/'oblique_review/audit.py')
G,Q,C,U = O.G,O.Q,O.C,O.U
CAP = 24576
TAGS = ('Wide','Multi','Lines','Early')
need, uint, sint, charge = O.need, O.uint, O.sint, O.charge
NORM_MAX = 262144
LAYOUT = tuple(((20+min(64,7*i))//8,max(7*i-64,0)) for i in range(23))


def mass_size(d):
    return sum((i+1)*w for i,(w,p) in enumerate(LAYOUT[:d+1]))


def mass_cost(d):
    return 4*(d+4)+(d+1)+15*comb(d+2,2)+6


def endpoints(t):
    return (10,22) if t=='Early' else (22,)


def ceilings(t):
    need(t in TAGS,'method')
    cap = 1+6+16000+91+20+249
    for k,d in enumerate(endpoints(t)):
        cap += mass_cost(d)+13+10*bool(k)+429
    out = {'zero':50,'binomial':cap,'fallback':1+max(O.ceilings('Ladder').values())}
    need(max(out.values())<=CAP,'overall ceiling')
    return out


def _query(t,tree,buf,q,cap,stats):
    need(t in TAGS and type(q) is tuple and len(q)==2 and
         all(type(x) is int for x in q) and q in G.DINDEX,'input parameters')
    need(len(tree)==15872 and len(buf)==69649 and tree[0]<=4,'packet or table length')
    need(type(cap) is int and 0<=cap<=CAP,'invalid budget')
    need(stats is None or type(stats) is bool,'stats mode')


def _packet(tree):
    groups,off = tree[1],uint(tree,2,2)
    need(1<=groups<=64 and 32<off<=7680-mass_size(22),'group bounds')
    need(not any(tree[24:32]),'header padding')
    pos = 32
    work = 0
    out = []
    for _ in range(groups):
        r,n = tree[pos],uint(tree,pos+1,2)
        volume = tuple(uint(tree,j,3) for j in range(pos+3,pos+15,3))
        pos += 15
        need(0<=r<=48 and 1<=n<=2048 and pos+2*r+13*n<=off,'group lengths')
        K = tuple((sint(tree,j,1),sint(tree,j+1,1)) for j in range(pos,pos+2*r,2))
        need(all((u>0 or u==0 and v>0) and max(u,abs(v))<=127 for u,v in K),'segment')
        need(all(sum(abs(k[i]) for k in K)<=256 for i in (0,1)),'segment envelope')
        pos += 2*r
        H = []
        for _ in range(n):
            raw = uint(tree,pos,13)
            x,y = raw%512-128,(raw>>9)%512-128
            raw >>= 18
            v = tuple((((raw>>(20*j)) & 1048575)^524288)-524288 for j in range(4))
            need(-128<=x<=128 and -128<=y<=128 and raw>>80==0 and any(v),'list coding')
            need(not H or H[-1][:2]<(x,y),'unsorted points')
            H.append((x,y,v))
            pos += 13
        need(volume==tuple(sum(abs(z[j]) for x,y,z in H) for j in range(4))
             and max(volume)<=NORM_MAX,'absolute sums')
        out.append((K,H,volume))
        work += 35*n+70*r+208
    need(pos==off and work<=16000,'component quote')
    return off,out,work


def _moments(tree,off,d):
    for r,(w,shift) in enumerate(LAYOUT[:d+1]):
        for j in range(r+1):
            item = sint(tree,off,w)
            off += w
            need(abs(item<<shift)<=2048*128**r,'mass moment')
            if not r:
                need(item==2048,'total mass')
            yield r,j,item,shift


def _tiny_proof(box):
    # In units of the smallest positive BF16, a component is C*N/D.
    # Ties at half a unit are harmless. Zero attains the minimum norm
    # of the error and the separately verified target is nonzero.
    return all(2*C*abs(n)<=box[0][0] for pair in box[1:] for n in pair)


class Replay(O.Replay):
    """Closed-form operation totals. Independent numerical replay of each group."""
    def __init__(self,t,tree,buf,q):
        self.t,self.tree,self.buf = t,tree,buf
        self.a,self.b = q
        self.norm = abs(q[0])+abs(q[1])
        self.C = Counter(Compare=1,rom=1,BitAnd=1,LShift=1)
        self.mult = self.peak = 0
        self.size,self.traffic = 32,1
        idx = G.DINDEX[q]
        need(buf[O.RAY+33*(q[0]+16)+q[1]+16]==idx,'direction table')
        self.zero = bool(uint(tree,4,20) & self.value(1<<idx))

    def mass(self,off,d):
        self.size = off+mass_size(d)
        pos = O.COEF+44*(58*(self.norm-1)+(0 if d==10 else 32))
        E,_,_,*coeff = [sint(self.buf,pos+44*j,44) for j in range(d+4)]
        terms = comb(d+2,2)
        self.C.update(Add=d+1+terms+2,Mult=4*terms+1,Sub=terms+1,LShift=terms+1,rom=terms+d+4)
        self.traffic += 44*(d+4)+3*terms
        total = 0
        for r,j,z,p in _moments(self.tree,off,d):
            b = comb(r,j)
            need(uint(self.buf,5676+3*(r*(r+1)//2+j),3)==b,'binomial')
            k = self.mul(self.mul(self.mul(b,self.a**j),self.b**(r-j)),coeff[r])
            total = self.value(total+self.mul(k,self.value(z<<p)))
        radius = self.mul(2048,E)+(1<<286)
        need(0<2*radius<Q and total>radius,'positive mass')
        self.value(total-radius,total+radius)
        return total-radius,total+radius

    def groups(self,items):
        result = [(0,0)]*4
        for self.dirs,H,vol in items:
            sums = [0]*4
            for x,y,v in H:
                w = self.exp(x,y)
                for i,z in enumerate(v):
                    sums[i] = self.value(sums[i]+self.mul(w,z))
            self.C.update(Mult=4*len(H)+8,Add=4*len(H)+12,Sub=4)
            box = [(s-29*r,s+29*r) for s,r in zip(sums,vol,strict=True)]
            if self.dirs:
                factor = self.factors()
                box = [self.product(pair,factor) for pair in box]
            result = [(self.value(x+l),self.value(y+h)) for (x,y),(l,h) in zip(result,box,strict=True)]
        return result

    def boxes(self):
        if self.zero:
            yield 'zero',1,[(32,131072)]+[(0,0)]*4
            return
        off,parts,quote = _packet(self.tree)
        start = charge(self.C)
        numbers = self.groups(parts)
        need(charge(self.C)-start<=quote,'component subtotal')
        self.C.update(Mult=44,abs=2,Add=1)
        for i in range(22):
            self.mul(self.a**i,self.a)
            self.mul(self.b**i,self.b)
        old = None
        for d in endpoints(self.t):
            mass = self.mass(off,d)
            u = mass[1]*128
            self.C.update(LShift=1,USub=4,min=4,max=4)
            out = [mass]+[(max(-u,l),min(u,h)) for l,h in numbers]
            if old:
                out = [(max(a,c),min(b,d1)) for (a,b),(c,d1) in zip(old,out,strict=True)]
                self.C.update(min=5,max=5)
            yield 'factor'+str(d),Q,out
            old = out

    def tiny(self,box):
        for l,h in box[1:]:
            self.C.update(abs=2,max=1,LShift=1,Compare=1)
            if self.value(max(abs(l),abs(h))<<127)>box[0][0]:
                return False
        need(_tiny_proof(box),'subnormal exclusion')
        return True


def _full(t,tree,buf,q,event):
    stride = tree[0]==4
    if stride:
        r = Replay(t,tree,buf,q)
    else:
        r = O.Replay('Ladder',tree,buf,q)
        r.C.update(Compare=1)
    tr = event['trace']
    need(event['opens']==[] and event['attempts']==len(tr),'gate count')
    for i,(action,scale,box) in enumerate(r.boxes()):
        need(i<len(tr),'missing gate')
        s = tr[i]
        need(s['action']==action and s['scale']==scale,'stage')
        need(tuple(map(tuple,s['box']))==tuple(box),'box')
        words,ok = r.gate(box)
        need(tuple(s['words'])==words and s['ok'] is ok,'gate')
        need(s['cost']==charge(r.C),'stage charge')
        if ok:
            break
    need(len(tr)==i+1,'extra gates')
    if ok:
        reason,outcome,negative = action,'YES',None
    else:
        tiny = stride and r.tiny(box)
        bad = tiny or r.strict(box,words)
        reason,outcome = (('tiny' if tiny else 'strict'),'IMPOSSIBLE') if bad else ('box','HOLD')
        negative = dict(nonzero=True,impossible=bad,cost=charge(r.C))
        if stride:
            negative.update(tiny=tiny)
    need(event['words']==list(words if ok else ()) or event['words']==(words if ok else ()),'delivery')
    need(event['status']==('YES' if ok else 'HOLD') and event['outcome']==outcome,'outcome')
    need(event['reason']==reason and event['negative']==negative,'certificate')
    need(event['visits']==list(range(1,(r.size+511)//512+1)) and r.size<=7680,'record visits')
    need(event['units']=={k:r.C[k] for k in G.TARIFF},'tariff by category')
    need(event['rom_bytes']==r.traffic,'ROM')
    bound = ceilings(t)['zero' if r.zero else 'binomial' if stride else 'fallback']
    need(event['credits']==charge(r.C)<=bound,'total')
    return r.peak,r.mult


def verify(t,tree,buf,q,event,cap=CAP,stats=None):
    """Validate one event as returned or JSON-decoded. Pass cap for restricted calls.

    With stats=None, zero telemetry is accepted for the timing-only reader.
    Set stats=True to require the actual multiplication and result widths.
    """
    try:
        _query(t,tree,buf,q,cap,stats)
        if event['denied'] is None:
            widths = _full(t,tree,buf,q,event)
        else:
            need(cap<CAP,'spurious full-budget denial')
            widths = _cut(t,tree,buf,q,event,cap)
        need(event['credits']<=cap,'budget exceeded')
        need(widths[0]<=1023 and widths[1]<=511,'integer width')
        got = (event['peak'],event['mult'])
        need((stats is not False and got==widths) or
             (stats is not True and got==(0,0)),'width telemetry')
        return True
    except (KeyError,IndexError,TypeError,OverflowError,AttributeError) as exc:
        raise ValueError('malformed event') from exc


_prefix = _dep('_independent_stride_prefix',HERE/'prefix.py')


def sequence(t,tree,buf,q,cap=CAP,record=False):
    """Return the independent budget machine. Optional operation log for tests."""
    from types import SimpleNamespace
    r = _prefix.Machine(SimpleNamespace(**globals()),t,tree,buf,q,cap,record)
    r.run()
    return r


def _cut(t,tree,buf,q,event,cap):
    r = sequence(t,tree,buf,q,cap)
    need(r.denied is not None and event['denied']==r.denied,'denied operation')
    need(event['status']==event['outcome']=='HOLD' and event['reason']=='budget','budget stop')
    need(event['negative'] is None and not event['words'],'premature certificate')
    need(event['visits']==list(range(1,r.slots+1)) and event['opens']==[],'cut reads')
    need(event['credits']==r.paid and event['units']==r.count,'cut bill')
    need(event['rom_bytes']==r.traffic and event['attempts']==r.attempts,'cut quantities')
    need(len(event['trace'])==len(r.trace),'cut completion count')
    for a,b in zip(r.trace,event['trace'],strict=True):
        need(a==dict(b,box=list(map(tuple,b['box'])),words=tuple(b['words'])),'cut trace')
    return r.peak,r.mult
