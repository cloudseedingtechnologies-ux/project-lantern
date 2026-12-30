"""Independent exact challenge for Beam. Use with the pinned source tree only."""
from pathlib import Path
import functools, hashlib, json, math, sys
from types import SimpleNamespace as NS

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE.parent
S, K, U = 1 << 816, 1 << 408, 1 << 126
E, TOL = 1 << 154, 1 << 194
N = 2048


def verify(pred, label):
    if not pred:
        raise ArithmeticError(label)


def sha(v):
    return hashlib.sha256(v).hexdigest()


for line in (HERE/'sources.sha256').read_text().splitlines():
    want, rel = line.split()
    verify(sha((ROOT/rel).read_bytes()) == want, rel)
sys.path.insert(0, str(ROOT/'orbit9'))
import powers as power  # Exact tariff binding, no prior trials or generators.


class CounterMeter(power.Meter):
    """Check the cost of each live completed operation against the tariff."""
    def op(self, name, *values):
        old = self.credits
        z = super().op(name, *values)
        n = max(abs(v).bit_length() for v in values)
        wide = n > 511 or (name == 'Mult' and sum(abs(v).bit_length() for v in values)>511)
        base = {'Mult': 2, 'FloorDiv': 8, 'max': len(values)-1}.get(name, 1)
        verify(self.credits-old == base + 2*wide and abs(z).bit_length() <= 1023, name)
        return z


def section(rel, start, stop=None, **env):
    """Execute contiguous source verbatim. Supply only the named dependencies."""
    text = (ROOT/rel).read_text()
    a = text.index(start)
    b = text.index(stop, a) if stop else len(text)
    exec(compile(text[a:b], str(ROOT/rel), 'exec'), env)
    return NS(**{k: v for k, v in env.items() if not k.startswith('_')})


spec = section('horizon_fix/spectrum.py', 'AXIS=', 'class Reader',
               power=power, Meter=CounterMeter, sha=sha, Counter=power.T['Counter'],
               need=verify, functools=functools)
moment = section('horizon_fix/moment.py', 'RAYS=', 'Budget=', math=math)
hy = section('horizon_fix/hybrid.py', 'def rays()', 'def prefix(',
             Meter=CounterMeter, need=verify, spectrum=spec, moment=moment,
             live=NS(STARTUP=None), functools=functools)
beam = section('horizon13/beam.py', 'B=408', power=power, Meter=CounterMeter,
               need=verify, sha=sha, lru_cache=functools.lru_cache, hy=hy)
chooser = section('horizon13/reader13.py', 'def choose(', 'def stage(', CAP=24576, F=816)
sc = section('horizon_fix/scatter.py', 'def round_word(', 'def square(')
witness = section('meridian12/sign12.py', 'def proofs(', 'from affine',
                  compact=NS(HEADER=32),
                  old=NS(signed=lambda v,k: (v ^ (1 << (k-1))) - (1 << (k-1))))
arc = section('meridian12/arc.py', 'def refine(', 'def direct(',
              witness=witness, reach=NS(scatter=sc))


def ceil(n, d):
    return -(-n//d)


DEG = 224
DEN = (1 << (9*(DEG+1))) * math.factorial(DEG+1)
COEFF = [DEN//(math.factorial(k) << (9*k)) for k in range(DEG+1)]


def taylor(s):
    x = 0
    for c in reversed(COEFF):
        x = x*s + c
    pad = 2*abs(s)**(DEG+1)
    return x-pad, x+pad


def limits():
    d_err, v_err = N*115+17, N*128*115+17
    e0 = U*(128*d_err+v_err)
    d_hi = 112641*S
    verify(N*S//55-d_err > 2**821 and 55*N*S+d_err < d_hi < 2**833, 'denominator')
    verify(e0 < 2**152 and 2*55+4+1 < 116 and 4 < S, 'product')
    for e, cap in [(E, 181), (e0, 178)]:
        verify(520*d_hi*e+404*e**2+4*S < S<<cap, 'gate perturbation')
    verify(128**119 > 119*127*2**817+1, 'contact pigeonhole')
    return dict(d_err=d_err, v_err=v_err, e0=e0,
                gate_exponent_with_e0=178, gate_exponent_with_beam_E=181)


def rom_check():
    raw, meta = beam.build()
    verify(len(raw) == 273*103 and meta['public'] <= 69649, 'ROM capacity')
    meter = CounterMeter(2000)
    f = beam.Factors(raw, meter)
    coeff = []
    for j in range(273):
        s = j if j < 256 else 256*(j-264)
        lo, hi = taylor(s)
        v = S*lo//DEN
        verify(v == S*hi//DEN, ('Taylor floor', j))
        coeff.append(v)
        top, low = f.get(j)
        verify((top, low) == divmod(v,K), ('ROM',j))
    for j in reversed(range(273)):
        verify(f.get(j) == divmod(coeff[j], K), 'revisit')
    verify(f.count == 342 and f.size == len(raw) and meter.credits == 1368, 'loads')
    # Recheck all 4097 scores by outward recursion from exp(±1/512).
    C = 1 << 1104
    maximum, where = 0, None
    for sign in (-1,1):
        a,b = taylor(sign)
        step, last = a*C//DEN, ceil(b*C, DEN)
        l = h = C
        for k in range(2049):
            s = k*sign
            j, i = divmod(s, 256)
            prod = coeff[i]*coeff[264+j]
            e = max(abs(prod*C - w*S**2) for w in (l,h))
            if e>maximum:
                maximum, where = e, s
            verify(e < 115*C*S, ('product bound', s))
            l,h = l*step//C, ceil(h*last,C)
    return raw, coeff, dict(bytes=len(raw), public=meta['public'], digest=sha(raw),
             startup=meta['price'], incremental=meta['increment'], width=meta['width'],
             multiplier=meta['mult'], exact_floors=len(coeff), rom_debits=meter.credits,
             full_scores=4097, worst_score=where, max_error_ticks_upper=ceil(maximum,C*S))


def split_check():
    # Mixed sign and unnormalised low limbs. Values include both width extremes.
    pools = ([-2**426,-K-1,-1,0,1,K-1,2**426-1], [-2**425,-K,-1,0,K-1,2**425],
             [-2**429,-K,-1,0,1,K+2,2**429-1], [-K,-1,0,1,K-1])
    m = CounterMeter(10**6)
    its = 0
    for h in pools[0]:
        for l in pools[1]:
            for a in pools[2]:
                for b in pools[3]:
                    start = m.credits
                    actual = beam.mul(m.op,h,l,a,b)
                    verify(actual == (K*h+l)*(K*a+b)//S and m.credits-start <=31,
                           ('signed floor',h,l,a,b))
                    its += 1
    return dict(products=its, width=m.width, multiplier=m.mul_width)


def group_cases():
    # Each entry has an explicit legal planar key, query, row count and four
    # aggregate tick totals. Tick totals split among repeated rows by divmod.
    yield 'exact-zero', (1,0), [(0,0,N,0,0,0,0)], 15
    for side in (-128,128):
        yield 'edge'+str(side), (16,0), [(side,0,N,128*N,-128*N,N,-N)], 15
    for mult in (1,2,4,7):
        for base in (0,-112):
            rows = []
            for j in range(14):
                c = (-1)**(13-j)*math.comb(13,j)*mult
                rows.append((base+j,0,ceil(abs(c),128),c,-c,0,0))
            rows.append((base,0,N-sum(r[2] for r in rows),0,0,0,0))
            yield 'poly%d_%d'%(mult,base), (1,0), rows, 12
    for fixed in (0,15):
        data = []
        for s in range(-256,256):
            x, y = divmod(s,2)
            if fixed:
                data.append((x,y,4,257,259,-257,-259))
            else:
                ox = 1 if x<127 else -1
                data += [(x,y,2,128,129,-128,-129),
                         (x+ox,y-2*ox,2,129,130,-129,-130)]
        yield 'midpoint'+str(fixed), (2,1), data, fixed
    rows = []
    for k in range(-128,129):
        n = 8 if k<120 else 7
        rows.append((k,0,n,128*n,-128*n,k,(-1)**(k+128)))
    rows[-1] = (128,0,8,1024,-1024,128,1)
    yield 'all-blocks', (16,0), rows, 3
    yield 'late-axis', (1,0), [(i,0,8,0,0,0,0 if i<127 else 1)
                               for i in range(-128,128)], 7


def magnitude(bits):
    k,b = divmod(bits & 32767,128)
    return b if k == 0 else (128+b) << (k-1)


def nearest(u, d):
    """Binary search the BF16 codebook, including the tie at a binade seam."""
    a,b = 0, 0x3f81
    while b-a>1:
        m = (a+b)//2
        if d*magnitude(m) <= abs(u):
            a=m
        else:
            b=m
    left = abs(u)-d*magnitude(a)
    right = d*magnitude(b)-abs(u)
    return (a+int(left>right or (left==right and a%2))) + 32768*(u<0)


def reference(data, t, decision, words, mask):
    # Independent direct Taylor enclosures on original projected score ticks.
    total = [0]*5
    radius = [0]*5
    for s,co in data:
        l,h = taylor(s)
        for j,c in enumerate(co):
            total[j] += c*(l+h)//2
            radius[j] += abs(c)*(h-l)//2
    d = total[0]
    pad = radius[0]
    verify(d > pad > -1, 'interval order')
    nr = []
    for j in range(1,5):
        x, y = total[j], radius[j]
        error = U*(abs(x*t[0]-d*t[j])+y*t[0]+pad*abs(t[j]))
        verify(error <= (d-pad)*E, 'true homogeneous residual')
        first = data[0][1]
        if all(c[j]*first[0] == c[0]*first[j] for _,c in data):
            word = nearest(U*first[j], first[0])
        else:
            choices = {nearest(U*(x+r*y), d+z*pad) for r in (-1,1) for z in (-1,1)}
            verify(len(choices)==1, ('independent nearest',choices))
            word = choices.pop()
        nr.append(word)
        if decision=='YES' and not mask & (1 << (j-1)):
            verify(word == words[j-1], ('unflagged nearest', word,words))
    low = high = 0
    for j,word in enumerate(words if decision=='YES' else nr,1):
        z = magnitude(word) * (-1 if word & 32768 else 1)
        x = U*total[j]
        y = U*radius[j]
        a = abs(x-d*z)
        b = y+pad*abs(z)
        low += 100*max(0,a-b)**2 - (abs(x)+y)**2
        high += 100*(a+b)**2 - max(0,abs(x)-y)**2
    if decision == 'YES':
        verify(high<=0, 'false delivery')
    elif decision == 'IMPOSSIBLE':
        verify(low>0, 'false impossibility')
    return nr


def group_check(rom, coeff):
    results = {}
    for name, query, rows, fixed in group_cases():
        v = {}
        sites = set()
        for x,y,n,*ticks in rows:
            verify(max(abs(x),abs(y))<=128 and n>0 and max(map(abs,ticks))<=128*n, name)
            sites.add((x,y))
            s = query[0]*x+query[1]*y
            a = v.setdefault(s,[0]*5)
            for j,c in enumerate([n]+ticks):
                a[j] += c
        verify(sum(a[0] for a in v.values()) == N and len(sites)<=1024, name)
        bins = list(v.items())
        axes = list(range(5))
        hit = tuple(any(c[i] for c in v.values()) for i in range(1,5))
        blocks = set(s//256 for s in v)
        indices = {s%256 for s in v} | {264+j for j in blocks}
        reads = len(indices)+len({i//4 for i in indices})
        p = len(bins)
        want = tuple(sum(sum(coeff[s%256]*c[k] for s,c in bins if s//256==j)
                         *coeff[264+j]//S for j in blocks) for k in axes)
        for order in (bins,bins[::-1]):
            m=CounterMeter(90000)
            reader=beam.Factors(rom,m)
            t, seen, count = beam.grouped(m.op,order,reader,axes)
            upper = 32*p+4+170*len(blocks)+4*reads
            verify((t,seen,count)==(want,hit,len(blocks)) and reader.count==reads and
                   m.credits<=upper and m.width<=841 and m.mul_width<=427, ('groups',name))
        prices = []
        cuts = []
        for cap in (800,None,-1,0):
            if cap is None or cap==-1:
                cap = prices[0] + (0 if cap is None else -1)
            z=CounterMeter(cap)
            try:
                out = beam.decide(z.op,t,hit,fixed)
            except power.Stop:
                verify(prices and cap<prices[0] and z.credits<=cap and z.denied, (name,cap))
                cuts.append(cap)
                continue
            verify(not prices or cap==prices[0], 'cut did not stop')
            prices.append(z.credits)
        verify(len(cuts)==len(prices)==2 and max(prices)<=602, ('gate',name))
        contact, answer, words, why, risk, g = out
        nr = reference(bins,t,answer,words,risk)
        if name.startswith('midpoint'):
            verify(risk==(0 if fixed else 15), ('midpoint contact', risk))
        results[name] = dict(sites=len(sites), bins=p, blocks=count, grouped=m.credits,
                             gate=prices[0], flags=risk, decision=answer, path=why,
                             returned=words, nearest=nr, exact_and_cut_caps=True)
    return results


def lane_check():
    d = 1 << 827
    hi,lo = divmod(d,K)
    m = CounterMeter(10**8)
    n = fixed_tests = worst = carries = 0
    for bit in range(0x3f80):
        x = magnitude(bit)
        y = magnitude(bit+1)
        center = d*(x+y)//2
        sign = -1 if bit % 3 else 1
        offsets = (0,)
        if (bit & 127) in (0,1,126,127):
            offsets = (-E-U,-E,-U,0,U,E,E+U)
        for delta in offsets:
            u = center+delta
            before=m.credits
            word, ref, flag, u0, level = beam.lane(m.op,sign*(u//U),d,hi,lo,True,False)
            worst=max(worst,m.credits-before)
            wanted=bit+(bit%2 if not delta else int(delta>0))
            want_ref=sign*((x+y)<<815) if abs(delta)<=E else 0
            verify((word,ref,flag,u0,level)==(wanted+32768*(sign<0),want_ref,
                  abs(delta)<=E,u,d*magnitude(wanted)), ('lane',bit,delta))
            n+=1
            carries+=int(bit%128==127 and wanted==bit+1)
            if 116 <= (bit>>7)-1 and abs(delta)<=E:
                z = beam.lane(m.op,sign*(u//U),d,hi,lo,True,True)
                verify(z[0]==bit+bit%2+32768*(sign<0) and not z[2], ('fixed',bit))
                fixed_tests+=1
    zero=0
    for val in (0,U,-U,E,-E,E+U,-E-U):
        w,ref,flag,u,z=beam.lane(m.op,val//U,d,hi,lo,True,False)
        verify((w,ref,flag,u,z)==(32768*(val<0),0,abs(val)<=E,abs(val),0), 'zero contact')
        zero+=1
    verify(worst<=76,'lane credits')
    return dict(distinct_midpoints=0x3f80, unresolved_side_tests=n,
                fixed_midpoint_tests=fixed_tests, zero_contacts=zero, carries=carries,
                largest_single_debit=worst, width=m.width, multiplier=m.mul_width)


def margin_cases():
    d = 11<<824
    one = 10<<824
    limit = TOL*S//(20*d*U)
    for move in (0,1,-1,limit-1,limit,limit+1,-limit-1,-limit,-limit+1):
        yield d,[one+move*U,0,0,0]
    d = 1<<827
    for n in range(15):
        for e in (-E-U,-E,0,E,E+U):
            yield d,[(2*n+1)*d//2+e, -d//2+e, d//2-e, -d//2]
    for i in range(128):
        yield d,[(((i*113+j*31)%959)+1)*d//64*(-1)**j for j in range(4)]


def margin_check():
    tallies = {}
    peak = tests = ambiguous = comparisons = 0
    example = {}
    for d,vals in margin_cases():
        t = (d, *(z//U for z in vals))
        z=[((abs(x)+d//2)//d)*(-1 if x<0 else 1) for x in vals]
        g = sum((100*(x-y*d)**2-x*x)//S for x,y in zip(vals,z))
        m=CounterMeter(800)
        c,decision,words,reason,risk,actual = beam.decide(m.op,t,[True]*4,0)
        want = 'YES' if g<=-TOL else 'IMPOSSIBLE' if g>=TOL else 'HOLD'
        verify(decision==want and g==actual and m.credits<=602, ('gate',decision,g,actual))
        if decision=='YES':
            verify(tuple(nearest(x,d) for x in vals)==words,'nearest words')
        dominated = any(2*abs(abs(x)%d - d//2)<=2*E for x in vals)
        ambiguous += dominated
        tests += 1
        tallies[reason]=tallies.get(reason,0)+1
        peak=max(peak,m.credits)
        example.setdefault(reason,dict(gate=g,credits=m.credits))
        for bits in range(16):
            v=[x+(E if bits>>j & 1 else -E) for j,x in enumerate(vals)]
            best=sum(100*min(x%d,(-x)%d)**2 - x*x for x in v)
            verify(abs(best-g*S)<(S<<181), 'minimum-gate bound')
            if decision=='IMPOSSIBLE':
                verify(best>0,'nearest ambiguity')
            if decision=='YES':
                proposed=sum(100*(x-d*magnitude(w)*(-1 if w>>15 else 1))**2-x*x
                             for x,w in zip(v,words))
                verify(abs(proposed-g*S)<(S<<181) and proposed<0,'fixed gate')
            comparisons+=1
    verify(set(tallies)=={'margin','overlap','exclusion'}, 'all gate branches')
    return dict(center_cases=tests, uncertain_midpoint=ambiguous,
                corners=comparisons, outcomes=tallies, largest_debit=peak, first=example)


def corrections():
    def pack(items):
        records = bytearray(32)
        records[7]=len(items)<<3
        for j,odd,exp,x,y,order,flags in items:
            z = j | (odd&1023)<<2 | exp<<12 | x<<16 | (y&63)<<21 | (order&7)<<27 | flags<<30
            records.extend(z.to_bytes(6,'little'))
        return bytes(records)
    count=peak=0
    for parity in (0,1):
        for sign in (1,-1):
            for exp in range(10):
                n = 254+parity
                odd = sign*(2*n+1)
                midpoint = odd << (931+exp)
                for order in (-2,0,2):
                    items=[(j,odd,exp,1,1,order,0) for j in range(4)]
                    m=CounterMeter(600)
                    words,mask,updates=arc.refine(m.op,pack(items),1,1,816,
                                                     [midpoint]*4,[0]*4,15)
                    expected=nearest(midpoint+order,1<<816)
                    verify(words==(expected,)*4 and mask==0 and len(updates)==4,'correction')
                    peak=max(peak,m.credits)
                    count+=1
    items=[(j,257,9,1,1,2,65) for j in range(4) for _ in range(3)]
    items.extend((j,-511,9,1,1,-2,65) for j in range(4))
    m=CounterMeter(600)
    w,mask,z=arc.refine(m.op,pack(items),1,1,816,[-511<<940]*4,[0]*4,15)
    verify(mask==0 and len(z)==4 and m.credits<=544,'16 witnesses')
    mm=CounterMeter(600)
    w2,mask2,z2=arc.refine(mm.op,pack(items),1,0,816,[-511<<940]*4,[1]*4,15)
    verify(mask2==15 and not z2 and w2==(1,)*4,'mismatched direction')
    return dict(signed_reference_calls=count, peak_reference_debit=peak,
                sixteen_field_stress=m.credits, opposite_direction=mm.credits)


def plans():
    m=CounterMeter(10**8)
    worst=0
    tested=0
    levels={}
    for a in range(2,6):
        for n in range(1,1025):
            h=24576-2900-578*a-7*n
            limits=[h//(6*a-3),(h-900)//(9*a+1),
                    (h-900)//(9*a+21),(24576-1250-7*n)//(4+3*a)]
            points={1,n}
            for p in limits:
                if 1<=p<=n:
                    points.add(p)
                if 1<=p+1<=n:
                    points.add(p+1)
            for p in points:
                start=m.credits
                route,cross,upper = chooser.choose(m.op,n,p,a)
                worst=max(worst,m.credits-start)
                expected = ((105,816) if p<=limits[1] else (816,) if p<=limits[0]
                            else (348,) if p<=limits[3] else (105,))
                verify(route==expected and cross==(p<=limits[2]) and upper<=24576,
                       ('policy',n,p,a))
                tested+=1
                label=str(route)+('+' if cross else '')
                levels[label]=levels.get(label,0)+1
    verify(worst<=25,'selection')
    return dict(boundary_inputs=tested, plans=levels, peak=worst)


def run():
    raw,coeff,rom=rom_check()
    return dict(inputs=sha((HERE/'sources.sha256').read_bytes()), bounds=limits(),
                startup=rom, split=split_check(), grouped=group_check(raw,coeff),
                gate=margin_check(), lanes=lane_check(), refine=corrections(), routing=plans())


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
