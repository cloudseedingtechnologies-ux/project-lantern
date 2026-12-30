"""Independent replay of six full-budget oblique readers.

verify(t,tree,buf,q,event) assumes a bound packet, zero index and certified table.
It reads no study input. The existing plane_math module supplies the independent
BF16 binary search and 32-corner gate tariff; all other counters are derived here.
"""
from collections import Counter
from bisect import bisect_left
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from math import comb, factorial, gcd
from pathlib import Path

_PATH = Path(__file__).resolve().parent.parent/'plane_math/audit.py'
_spec = spec_from_file_location('_plane_gate_independent', _PATH)
G = module_from_spec(_spec)
_spec.loader.exec_module(G)
Q = 1 << 344
C = 1 << 126
U = 1 << 133
TAGS = ('Moment','Factor','Sparse','Blend','Steps','Ladder')
FACTORED = ('Factor','Blend','Ladder')
SPARSE = ('Sparse','Blend','Steps','Ladder')
MULTI = ('Steps','Ladder')
DEGREES = (10,14,22)
RAY = 129*44+276*3
COEF = RAY+33**2
CAP = 24576


def need(ok,why):
    if not ok:
        raise ValueError(why)


def uint(b,i,w):
    return int.from_bytes(b[i:i+w],'little')


def sint(b,i,w):
    return int.from_bytes(b[i:i+w],'little',signed=True)


def wide(*xs):
    return int(any(x.bit_length()>511 for x in xs))


def wide_mul(a,b):
    return int(a.bit_length()+b.bit_length()>511)


def charge(counts):
    return sum(G.TARIFF[k]*v for k,v in counts.items())


@lru_cache(maxsize=46)
def format_for(r,mass):
    p = 16 if mass else 36
    b = 0
    while (factorial(r) << b) < (23 << (2*r+p)):
        b += 1
    b = min(7*r,b)
    return (13 if mass else 20)+b,7*r-b


def packet_size(mode,n,degree):
    if mode == 0:
        return 80
    if mode == 1:
        return 80+14*n
    bits = sum((r+1)*(format_for(r,True)[0]+(4 if mode==3 else 0)*format_for(r,False)[0])
               for r in range(degree+1))
    return 80+(13*n if mode==2 else 0)+(bits+7)//8


def ceilings(t):
    """Maxima for a valid seal, using independent upper bounds on each phase."""
    need(t in TAGS,'method')
    costs = {0:49}
    if t in SPARSE:
        costs[1] = 7+128*38+30+429+249
    degrees = DEGREES if t in MULTI else (22,)
    for mode in ([2,3] if t in SPARSE else [3]):
        k = 18 if t in FACTORED else 0
        cols = 1 if mode==2 else 5
        base = 8+91+k*70+(128*35+24 if mode==2 else 0)
        for i,d in enumerate(degrees):
            base += (d+1)+4*(d+4)+(11+4*cols)*comb(d+2,2)+7*cols
            base += 13+(176 if k else 0)+(10 if i else 0)+429
        costs[mode] = base+249
    need(max(costs.values()) <= CAP, 'credit ceiling')
    return costs


def _independent_impossible(box):
    """Necessary check on a claimed exclusion, independent of the strict formula.

    Relax the common denominator to one denominator per axis. For a positive
    interval, evaluate lattice neighbors on either side of C*lo/dh, where a
    continuous word would first give zero distance. Negative axes reflect.
    """
    dl,dh = box[0]
    sq = upper = 0
    for l,h in box[1:]:
        upper += (max(abs(l),abs(h))*C)**2
        if l <= 0 <= h:
            continue
        if h < 0:
            l,h = -h,-l
        j = bisect_left(G.GRID,(C*l+dh-1)//dh)
        cand = G.GRID[max(0,j-1):j+1]
        squarert = min(max(0, C*l-dh*x, dl*x-C*h) for x in cand)
        sq += squarert*squarert
    return 100*sq > upper


class Replay:
    def __init__(self,t,tree,buf,q):
        need(t in TAGS and type(q) is tuple and len(q)==2 and
             all(type(x) is int for x in q) and q in G.DINDEX,'parameters')
        need(len(tree)==15872 and len(buf)==69649,'record length')
        self.t,self.tree,self.buf = t,tree,buf
        self.a,self.b = q
        self.norm = abs(q[0])+abs(q[1])
        self.C = Counter()
        self.traffic = self.mult = self.peak = 0
        self.mode, count = tree[0], tree[1]
        self.n = uint(tree,2,2)
        self.flags = uint(tree,4,20)
        self.mag = tuple(uint(tree,i,3) for i in range(24,36,3))
        self.dirs = tuple((sint(tree,i,1),sint(tree,i+1,1)) for i in range(36,36+count*2,2))
        need(self.mode in ceilings(t) and max(self.mag)<=262144,'mode or magnitudes')
        need(count<=18 and not any(tree[36+count*2:80]),'factor padding')
        need(not count or (t in FACTORED and self.mode>=2),'factor route')
        need(all((x>0 or x==0 and y>0) and max(x,abs(y))<=64 and gcd(x,y)==1
                 for x,y in self.dirs),'factor direction')
        need(all(sum(abs(k[j]) for k in self.dirs)<=256 for j in (0,1)),'factor widths')
        if not self.mode:
            need(not self.n and not any(self.mag) and self.flags==(1<<160)-1,'empty map')
        else:
            need(1<=self.n<=2048 and any(self.mag),'support')
            if t in SPARSE:
                need((self.mode==3)==(self.n>128),'support cutoff')
        index = G.DINDEX[q]
        need(self.buf[RAY+(self.a+16)*33+self.b+16]==index,'ray')
        self.zero = bool(self.flags & (1<<index))
        self.value(1<<index)
        self.C.update(rom=1,BitAnd=1,LShift=1)
        self.traffic += 1
        self.size = 80

    def value(self,*xs):
        self.peak = max(self.peak,*(x.bit_length() for x in xs))
        return xs[0]

    def mul(self,x,y):
        self.mult = max(self.mult,x.bit_length(),y.bit_length())
        return self.value(x*y)

    def exp(self,x,y):
        t = self.mul(self.a,x)+self.mul(self.b,y)
        h,s = divmod(t,64)
        need(-2048<=t<=2048,'logit')
        u = uint(self.buf,(h+32)*44,44)
        v = uint(self.buf,(s+65)*44,44)
        w = self.mul(u,v)
        need(w.bit_length()>511,'split product')
        self.C.update(Mult=3,Add=2,RShift=2,BitAnd=1,rom=2,wide=2)
        self.traffic += 88
        return w//Q+29

    def listing(self,full):
        width = 14 if full else 13
        cols = 5 if full else 4
        self.size = 80+width*self.n
        out = [0]*cols
        for pos in range(80,self.size,width):
            bits = uint(self.tree,pos,width)
            x,y = (bits % 512)-128,(bits//512 % 512)-128
            bits //= 1<<18
            values = []
            if full:
                values.append(bits%4096)
                bits //= 4096
            for _ in range(4):
                bits,z = divmod(bits,1<<20)
                values.append(z-(1<<20) if z>=524288 else z)
            need(-128<=x<=128 and -128<=y<=128 and not bits,'list encoding')
            w = self.exp(x,y)
            for j,z in enumerate(values):
                out[j] = self.value(out[j]+self.mul(w,z))
        self.C.update(Mult=cols*(self.n+2),Add=cols*(self.n+1),Sub=cols)
        radius = (2048,*self.mag) if full else self.mag
        return [(x-29*r,x+29*r) for x,r in zip(out,radius,strict=True)]

    def product(self,ab,cd):
        corners = [[self.mul(x,y) for y in cd] for x in ab]
        lows = [min(pair) for pair in corners]
        highs = [max(pair) for pair in corners]
        lo,hi = min(lows),max(highs)
        extra = sum(wide_mul(x,y) for x in ab for y in cd)
        extra += 2*sum(wide(*pair) for pair in corners)+wide(*lows)+wide(*highs)
        extra += wide(lo)+2*wide(hi)+wide((-hi)//Q)
        self.C.update(Mult=4,min=3,max=3,RShift=2,USub=2,wide=extra)
        return lo//Q,-((-hi)//Q)

    def factors(self):
        pair = (Q,Q)
        for x,y in self.dirs:
            z = Q-self.exp(x,y)
            self.C.update(Sub=2,Add=1)
            pair = self.product(pair,(z-29,z+29))
        return pair

    def poly(self,d):
        cols = 1 if self.mode==2 else 5
        off = 80+(13*self.n if cols==1 else 0)
        self.size = packet_size(self.mode,self.n,d)
        payload = uint(self.tree,off,self.size-off)
        at = COEF+44*(58*(self.norm-1)+sum(j+4 for j in DEGREES if j<d))
        e,u,v,*coeff = [sint(self.buf,at+44*i,44) for i in range(d+4)]
        budget = (2048,) if cols==1 else (2048,*self.mag)
        active = sum(x!=0 for x in budget)
        terms = comb(d+2,2)
        self.C.update(Mult=terms*(3+cols)+active,Sub=terms+cols,Add=terms*cols+cols+active+d+1,
                      Compare=cols+active,LShift=terms*cols,rom=d+4+terms)
        self.traffic += (d+4)*44+3*terms
        sums = [0]*cols
        for r,w in enumerate(coeff):
            for j in range(r+1):
                b = comb(r,j)
                need(uint(self.buf,5676+3*(r*(r+1)//2+j),3)==b,'binomial lookup')
                x = self.mul(b,self.a**j)
                x = self.mul(x,self.b**(r-j))
                factor = self.mul(x,w)
                for k in range(cols):
                    width,shift = format_for(r,k==0)
                    payload,m = divmod(payload,1<<width)
                    if m >= 1 << (width-1):
                        m -= 1 << width
                    moment = m << shift
                    need(abs(moment) <= (2048 if not k else 262144)*128**r,'rounded moment')
                    sums[k] = self.value(sums[k]+self.mul(moment,factor))
        out = []
        for i,(s,n) in enumerate(zip(sums,budget,strict=True)):
            radius = self.mul(e,n)+(v if i else u) if n else 0
            self.value(radius,s-radius,s+radius)
            out.append((s-radius,s+radius))
        return out

    def boxes(self):
        if self.zero:
            yield 'zero',1,[(32,131072)]+[(0,0)]*4
            return
        self.C.update(Compare=1)
        if self.mode==1:
            yield 'direct',Q,self.listing(True)
            return
        self.C.update(Compare=1)
        signed = self.listing(False) if self.mode==2 else None
        fac = self.factors()
        self.C.update(Mult=44,abs=2,Add=1)
        for i in range(22):
            self.mul(self.a**i,self.a)
            self.mul(self.b**i,self.b)
        old = None
        for d in DEGREES if self.t in MULTI else (22,):
            pts = self.poly(d)
            mass = pts[0]
            limit = 128*mass[1]
            self.C.update(LShift=1,USub=4,max=4,min=4)
            out = [mass]
            for z in signed or pts[1:]:
                lo,hi = self.product(z,fac) if self.dirs else z
                out.append((max(-limit,lo),min(limit,hi)))
            if old is not None:
                self.C.update(min=5,max=5)
                out = [(max(a,c),min(b,f)) for (a,b),(c,f) in zip(old,out,strict=True)]
            yield ('split' if signed else 'dense')+str(d),Q,out
            old = out

    def gate(self,box):
        words,ok,hist = G.gate(box)
        self.C.update(hist)
        lo,hi = box[0]
        den = lo+hi
        self.value(den)
        active = []
        for (l,h),w in zip(box[1:],words,strict=True):
            x = min(abs(self.mul(l+h,C)),self.mul(den,U))
            if x:
                step = den << max(0,(x//den).bit_length()-8)
                self.mul(step,x//step)
            if l or h:
                active.append((self.mul(l,99*C),self.mul(h,99*C),self.mul(10,G._unit(w))))
        for d in (lo,hi):
            gap = norm = 0
            for a,b,v in active:
                z = self.mul(v,d)
                val = self.mul(10,z)
                g = max(abs(val-a),abs(val-b))
                gap += self.mul(g,g)
                norm += self.mul(z,z)
                self.value(gap,norm)
            if gap>norm:
                break
        return words,ok

    def strict(self,box,words):
        low,high = box[0]
        den,span = high+low,high-low
        self.C.update(Add=1,Sub=1,Compare=1)
        left = right = 0
        for (l,h),w in zip(box[1:],words,strict=True):
            norm = int(w%32768 >= 128)
            self.C.update(BitAnd=1+norm,Compare=3,Add=norm,LShift=norm,
                          RShift=norm,Sub=norm,USub=int(w>=32768))
            a = (l+h)*C
            p = abs(a-self.mul(den,G._unit(w)))
            prod = self.mul(p+abs(a),span)
            # Lower bound in one rational expression, rounded down.
            diff = self.mul(10,max(0,(2*low*p-abs(a)*span)//den-(h-l)*C))
            size = 2*C*max(abs(l),abs(h))
            sq1,sq2 = self.mul(diff,diff),self.mul(size,size)
            extra = wide_mul(p+abs(a),span)+2*wide(prod)
            extra += wide_mul(diff,diff)+wide_mul(size,size)+wide(left,sq1)+wide(right,sq2)
            self.C.update(Add=4,Sub=4,LShift=3,abs=4,Mult=5,max=2,
                          USub=2,FloorDiv=1,wide=extra)
            left += sq1
            right += sq2
            self.value(left,right)
        self.C.update(wide=wide(left,right))
        if left>right:
            need(_independent_impossible(box),'independent BF16 distance test')
        return left>right


def verify(t,tree,buf,q,event):
    """Verify a complete unrestricted event. Return True or raise ValueError."""
    r = Replay(t,tree,buf,q)
    need(event['denied'] is None and event['opens']==[], 'full-budget query only')
    tr = event['trace']
    need(1<=len(tr)<=3 and event['attempts']==len(tr), 'trace shape')
    hit = False
    for i,(action,scale,box) in enumerate(r.boxes()):
        need(i<len(tr),'missing stage')
        s = tr[i]
        need(s['action']==action and s['scale']==scale,'route')
        need(tuple(map(tuple,s['box']))==tuple(box),'box mismatch')
        words,hit = r.gate(box)
        need(tuple(s['words'])==words and s['ok'] is hit,'gate mismatch')
        need(charge(r.C)==s['cost'],'stage credit mismatch')
        if hit:
            break
    need(i+1==len(tr),'extra stage')
    if hit:
        reason,outcome,negative = action,'YES',None
    else:
        excluded = r.strict(box,words)
        reason,outcome = ('strict','IMPOSSIBLE') if excluded else ('box','HOLD')
        negative = dict(impossible=excluded,nonzero=True,cost=charge(r.C))
    need(event['reason']==reason and event['outcome']==outcome,'final result')
    need(event['negative']==negative and tuple(event['words'])==(words if hit else ()),'certificate')
    need(event['status']==('YES' if hit else 'HOLD'),'delivery')
    need(event['visits']==list(range(1,(r.size+511)//512+1)) and r.size<=7680,'record visits')
    need(event['rom_bytes']==r.traffic,'table bytes')
    need(event['units']=={k:r.C[k] for k in G.TARIFF},'tariff categories')
    need(event['credits']==charge(r.C)<=ceilings(t)[0 if r.zero else r.mode],'credit bound')
    need(r.peak<=1023 and r.mult<=511,'integer width')
    # In the timing-only mode both telemetry fields are zero by design.
    need((event['peak'],event['mult']) in ((r.peak,r.mult),(0,0)),'width telemetry')
    return True
