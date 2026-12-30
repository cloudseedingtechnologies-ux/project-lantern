"""Independent generated controls. Standalone runner. No study draw is used."""
from pathlib import Path
import sys, types, time, json
from collections import Counter
from math import comb
from itertools import product
from hashlib import sha256
from bisect import bisect_left

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path[:0] = [str(BASE/'input/old'), str(BASE/'study'), str(HERE)]
import meter, regulated, numeric, packed, referee
f = types.ModuleType('sources')
f.__dict__.update(a=None, c=None, meter=meter, numeric=numeric, packed=packed,
                  need=packed.need, digest=packed.digest, clock=time.perf_counter_ns,
                  HERE=BASE/'study')
sys.modules['sources'] = f
import device, rom, seal_review as sr

TAGS = ('E31', 'E23', 'E0', 'D344', 'D128')
LIMITS = dict(E31=17067, E23=17067, E0=17067, D344=9569, D128=6823)
SCALE = 1 << 126
LATTICE = tuple(i if i < 128 else ((i % 128)+128) << (i//128-1) for i in range(16257))
OLD = meter.table()
TAB = rom.public(OLD)
PEAK = Counter()


def need(ok, what):
    if not ok:
        raise ValueError(what)


class Observed(device.Bill):
    def op(self, s, *args):
        value = super().op(s, *args)
        PEAK['result'] = max(PEAK['result'], value.bit_length())
        if s == 'Mult':
            PEAK['mul_input'] = max(PEAK['mul_input'], *[x.bit_length() for x in args])
        return value


def reject(*args):
    try:
        sr.check(*args)
    except ValueError:
        return
    raise RuntimeError('corrupt seal accepted')


def lookup(t):
    return int.from_bytes(OLD[17*(2048+t):17*(2049+t)], 'little')


def table_and_width():
    need(len(TAB) == 69649, 'ROM size')
    T = 1 << 344
    def lane(i):
        return int.from_bytes(TAB[44*i:44*(i+1)], 'little')
    for i in range(129):
        u = 64*(i-32) if i < 65 else i-65
        lo, hi = referee._weight(u, 512)
        need(lo >> 168 == hi >> 168 == lane(i), 'exact Q344 lookup')
    codes = sorted({k*q for k in range(-128,129) for q in range(1,17)})
    need(len(codes)==1913, 'product alphabet')
    ranks = {t:i for i,t in enumerate(codes)}
    actual = 0
    for code in range(-2048,2049):
        at = 129*44+2*(2048+code)
        rank = int.from_bytes(TAB[at:at+2],'little')
        need(rank == ranks.get(code,65535), 'compressed rank')
        if rank != 65535:
            pos = 129*44+2*4097+17*rank
            need(int.from_bytes(TAB[pos:pos+17],'little') == 2*lookup(code)+(code!=0), 'midpoint')
        a, b = divmod(code,64)
        y = (lane(32+a)*lane(65+b))//T
        lo, hi = referee._weight(code,512)
        need(y << 168 <= lo <= hi <= (y+58) << 168, 'product enclosure')
        actual = max(actual, -((y*(1<<168)-hi)//(1<<168)))
        need(lo >> 384 == hi >> 384 == lookup(code), 'exact Q128 lookup')
    denom = 2048*(55*T+58)
    num = 128*denom
    echo = 0
    for m in (6,7):
        basis, delta, widths = sr._basis(m)
        maxs = [max(map(abs,col)) for col in zip(*basis.values())]
        for q in (*range(-16,0), *range(1,17)):
            d, c, mid, spread = rom.getecho(TAB,q,m)
            base = numeric.prep_B(lookup,q,packed.grid(m))
            need(d == base[0]*2 and mid-spread == base[2][0]*2 and
                 mid+spread == base[2][1]*2, 'residual identity')
            need(all(x-w == 2*l and x+w == 2*h for x,w,(l,h) in
                     zip(c,delta,base[1],strict=True)), 'coefficient identity')
            z = sum(M*(abs(x)+r) for M,x,r in zip(maxs[:-1],c,delta,strict=True))
            z += maxs[-1]*(abs(mid)+spread)
            echo = max(echo,(z*262144).bit_length())
            need(2048*z <= d*denom and 262144*z <= d*num, 'folded bounds')
    unit = 1 << 133
    bounds = dict(rectangle_lhs=4*(100*unit*denom+99*SCALE*num)**2,
                  rectangle_rhs=400*(unit*denom)**2,
                  exclusion_lhs=400*(2*SCALE*num+2*unit*denom)**2,
                  exclusion_rhs=4*(2*SCALE*num)**2)
    need(max(bounds.values()).bit_length() <= 1023, 'lane bound')
    return dict(split_ceiling=actual, split_values=129, split_products=4097, ranked=len(codes),
                folded_prescale_bits=echo, denominator_bits=denom.bit_length(),
                numerator_bits=num.bit_length(), d_square_operand_bits=(denom**2).bit_length(),
                magnitude_bits={k:x.bit_length() for k,x in bounds.items()})


def rounded(n,d):
    x = abs(n)
    j = bisect_left(LATTICE, (x+d-1)//d)
    candidates = range(max(0,j-1), min(j+1,len(LATTICE)))
    w = min(candidates, key=lambda i:(abs(x-d*LATTICE[i]), i%2))
    return 32768+w if n < 0 and w else w


def lift(w):
    return LATTICE[w % 32768] * (-1 if w >= 32768 else 1)


def lift_cost(w):
    return 4 + (w >= 32768) + 5*(w % 32768 >= 128)


def closest_cost(x,d,w):
    if not x:
        return 5
    y = min(abs(x),d*(1<<133))
    shift = max(0,(y//d).bit_length()-8)
    divisor = d << shift
    twice = 2*(y % divisor)
    return 34 + (twice <= divisor) + (twice == divisor) + (x < 0) + (x < 0 and w != 0)


def wide(x,y):
    return 2*(max(x.bit_length(),y.bit_length()) > 511)


def mul_extra(x,y):
    return 2*(x.bit_length()+y.bit_length() > 511)


def sum_square_cost(s,x):
    return 3+mul_extra(x,x)+wide(s,x*x)


def gate_cost(box, words, decision):
    """Independent 32-corner inequality plus the exact path-dependent tariff."""
    low, high = box[0]
    if low <= 0:
        need(not words and not decision, 'invalid denominator')
        return 1
    d = low+high
    need(tuple(words) == tuple(rounded((a+b)*SCALE,d) for a,b in box[1:]), 'BF16 midpoint')
    vals = [lift(w) for w in words]
    ok = True
    for den,*nums in product(*box):
        if 100*sum((n*SCALE-den*z)**2 for n,z in zip(nums,vals,strict=True)) > sum((n*SCALE)**2 for n in nums):
            ok = False
    need(ok == decision, 'corner decision')
    cost = 3
    active = []
    for (l,h),w in zip(box[1:],words,strict=True):
        cost += 3+closest_cost((l+h)*SCALE,d,w)+lift_cost(w)+1+(l == 0)
        if l or h:
            active.append((l,h,lift(w)))
            cost += 13
    if not active:
        return cost
    cost += 2
    target = 100*sum(v*v for v in vals)
    for den in (low,high):
        gap = 0
        for l,h,v in active:
            g = max(abs(100*den*v-99*j*SCALE) for j in (l,h))
            cost += 5+sum_square_cost(gap,g)
            gap += g*g
        rhs = target*den**2
        cost += 5+mul_extra(den,den)+mul_extra(target,den**2)+wide(gap,rhs)
        if gap > rhs:
            break
    return cost


def neg_cost(box, words, flags):
    nz = next((i for i,yes in enumerate(flags,1) if yes),0)
    if not nz:
        return 5
    dl, dh = box[0]
    cost = nz+5
    lower = size = 0
    small = True
    for (l,h),w in zip(box[1:],words,strict=True):
        u = 2*SCALE*max(abs(l),abs(h))
        small = small and u <= dl
        gap = abs((l+h)*SCALE-(dl+dh)*lift(w))
        a = max(0,gap-SCALE*(h-l)-(dh-dl)*(1<<133))
        cost += 16+lift_cost(w)+sum_square_cost(lower,a)+sum_square_cost(size,u)
        lower += a*a
        size += u*u
    if not small:
        cost += 3+mul_extra(100,lower)+wide(100*lower,size)
    return cost


def impossible(ref):
    _, box = ref._data(640)
    words = []
    for ends in box[1:]:
        choices = {rounded(v*SCALE,d) for v,d in product(ends,box[0])}
        need(len(choices) == 1, 'closest lattice word unresolved')
        words.append(choices.pop())
    return ref.check(words)[0] == 'NO'


def controls():
    yield 'maximum', [(128,128,-128,128,-128)]*2048
    yield 'minimum', [(-128,-128,128,-128,128)]*2048
    yield 'zero_key', [(0,0,0,0,0)]*2048
    yield 'tie', [(0,127,127,127,127),(0,126,126,126,126)]*1024
    for count in (22,23,24,30,31,32,34,35,257):
        yield 'support'+str(count), [(i%count-128, i%257-128, -128, 128, (-1)**i) for i in range(2048)]
    y = [(-128,1,0,0,0)]*127+[(128,1,0,0,0)]
    yield 'mass_floor', y*8+[(k,-x,b,c,d) for k,x,b,c,d in y]*8
    # 13th differences near multiples of the smallest BF16 subnormal.
    for multiplier in (2,3,4,6,8,11,31):
        values = []
        for j in range(14):
            n, r = divmod(multiplier*comb(13,j),128)
            for x in [128]*n+([r] if r else []):
                values.append((j,(-1)**(13-j)*x,0,0,0))
        need(len(values) <= 2048, 'subnormal fixture')
        yield 'subnormal'+str(multiplier), values+[(0,0,0,0,0)]*(2048-len(values))
    for p, dense in ((11,False),(13,False),(14,False),(15,False),(15,True),(17,True)):
        vals = []
        for j in range(p+1):
            n, r = divmod(comb(p,j),128)
            sign = (-1)**(p-j)
            for value in [128]*n+([r] if r else []):
                a = value*sign
                vals.append((j,a,-a,a,-a))
        vals += [(k,0,0,0,0)for k in (range(-128,129) if dense else ())]
        need(len(vals) <= 2048, 'control size')
        yield f'difference{p}_{dense}', vals+[(0,0,0,0,0)]*(2048-len(vals))


def review():
    counts, credits, outcomes, routes, boxes = (Counter() for _ in range(5))
    subnormal = {}
    for label, rows in controls():
        raw = packed.wire(rows)
        n = len({r[0] for r in rows})
        queries = (-16,-1,1,16)
        refs = {q:referee.reference(rows,q) for q in queries}
        reference_bins = sr._group(raw)
        flags = [any(r[j] for r in reference_bins.values()) for j in range(1,5)]
        for m in (6,7):
            for tag in TAGS:
                tree = device.build(tag,raw,m)
                need(sr.check(raw,m,tag,tree), 'valid seal')
                counts['seals'] += 1
                changes = (0,2,17,31,32,44,88,247,395,511,512,545,1023,15871)
                for off in changes:
                    bad = bytearray(tree)
                    bad[off] ^= 1
                    reject(raw,m,tag,bad)
                    counts['bad_seals'] += 1
                for q, ref in refs.items():
                    z = device.Reader(tag,TAB,q,m,tree,24576,instr=Observed).run()
                    stages = [s['action'] for s in z['trace']]
                    routes['+'.join(stages)] += 1
                    outcomes[tag+'/'+z['outcome']] += 1
                    cost, traffic, rom_ops = 1,0,0
                    if label.startswith('subnormal') and m==7 and q==1:
                        subnormal.setdefault(label,{})[tag] = [z['outcome'], z['trace'][-1]['words'][0], z['credits']]
                    for s in z['trace']:
                        route = s['action']
                        box = s['box']
                        words = s['words']
                        if route == 'echo':
                            cost += 270 if m == 6 else 289
                            traffic += 269 if m == 6 else 299
                            rom_ops += 4+m
                        elif route == 'wide':
                            cost += 35*n+10
                            traffic += 88*n
                            rom_ops += 2*n
                        else:
                            cost += 25*n+10
                            traffic += 19*n
                            rom_ops += 2*n
                        vote_cost = gate_cost(box,words,s['ok'])
                        need(vote_cost <= 387, 'rectangle bound')
                        cost += vote_cost
                        need(cost == s['cost'], ('gate bill',tag,label,q,m,cost,s['cost']))
                        lo,hi = zip(*box)
                        need(ref.contains(lo[0],hi[0],lo[1:],hi[1:],s['scale']), 'containment')
                        boxes[route] += 1
                    if z['negative']:
                        extra = neg_cost(box,words,flags)
                        need(extra <= 176, 'exclusion bound')
                        cost += extra
                        counts['negative_paths'] += 1
                    if z['outcome'] == 'IMPOSSIBLE':
                        need(impossible(ref), 'incorrect impossibility')
                        counts['negative_verified'] += 1
                    if z['words']:
                        need(ref.check(z['words'])[0] == 'YES', 'issued words')
                    need(cost == z['credits'] <= LIMITS[tag], ('bill total',cost,z['credits']))
                    need(traffic == z['table_bytes'] and rom_ops == z['units']['rom'], 'logical ROM traffic')
                    need(len(z['visits']) <= 9 and not z['opens'] and z['attempts'] <= 3, 'structural caps')
                    credits[tag] = max(credits[tag],cost)
                    counts['queries'] += 1
                    if label in ('maximum','difference15_True') and q == 1:
                        for cap in (0,1,cost-1):
                            short = device.Reader(tag,TAB,q,m,tree,cap).run()
                            need(short['reason']=='budget' and short['denied'] and
                                 short['credits'] <= cap and not short['words'], 'short budget')
                            counts['forced_stops'] += 1
    reject(raw,7,'unknown',tree)
    reject(raw,5,'E31',tree)
    reject(raw[:-1],7,'D128',tree)
    reject(raw,7,'D128',tree[:-1])
    reject(b'\x81\x00'+raw[2:],7,'E31',tree)
    need(subnormal['subnormal4']['D128'][0]=='HOLD' and
         subnormal['subnormal4']['D344'][:2]==['YES',1] and
         subnormal['subnormal3']['D344'][:2]==['IMPOSSIBLE',1], 'precision controls')
    return dict(counts=counts, observed_costs=credits, limits=LIMITS, outcomes=outcomes,
                subnormal_m7_q1=subnormal,
                routes=routes, boxes=boxes, observed_magnitude_bits=PEAK)


def main():
    paths = ['study/device.py','study/rom.py','study/fast.py','input/old/meter.py','input/old/regulated.py',
             'input/old/referee.py','input/old/numeric.py','input/old/packed.py']
    result = dict(inputs={p:sha256((BASE/p).read_bytes()).hexdigest() for p in paths},
                  table_sha256=sha256(TAB).hexdigest(), width=table_and_width(), review=review())
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()

