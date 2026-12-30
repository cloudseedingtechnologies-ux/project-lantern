"""Reconstruct legal seven-bin witnesses and check them with an integer-only dense oracle.
python3 -IBS state_test.py
python3 -IBS state_test.py --emit NEW.jsonl
"""
import json
import hashlib
import sys
import os
import random
from pathlib import Path
from math import prod,factorial,comb
sys.path.insert(0,str(Path(__file__).resolve().parent))
from packed_bank import U,CAP,W,SIZE,need,pack,unpack

A = 1 << 149
M = 1 << 144
B = M*U
RESERVE = CAP
PLACES = [4405]+[4404]*6
H = [(-1)**j*comb(6,j) for j in range(7)]
Z = (0,)*64
SEED = 19260413


def results():
    masses = 67*M
    # Avoid floating-point logs and rounded lower bounds.
    l = prod(masses*(2*m*B-RESERVE+1)**64 for m in PLACES)
    tags = (masses*(1<<156)**64)**7
    need((2**294+7)**7 < 7**7 << 2039,'mixed radix bound')
    need((CAP+7)**7 < 7**7 << 1101 and 7*135+1100==2045,'shift packing')
    need((1<<149)>4*7*7*3 and all(3**k>k+1 for k in range(1,7)),'node separation')
    need(sum(m+277 for m in PLACES)==32768,'balanced cut')
    need(all(max(H)<(m+67)*M for m in PLACES),'denominator offset')
    need(U==2**133 and B==2**277 and RESERVE==2**160,'units')
    need(10*(20*(1<<160)+1)<11*(1<<165),'margin')
    return dict(state_bits=(l-1).bit_length(),label_bits=(tags-1).bit_length(),
                state_bytes=((l-1).bit_length()+7)//8,label_bytes=((tags-1).bit_length()+7)//8,
                retained_bytes=SIZE,capacity_count=2*sum(m+277 for m in PLACES))


def word(z):
    n = abs(z)
    k = max(n.bit_length()-8,0)
    need(n<=U and ((n>>k)<<k)==n,'unrepresentable input')
    return ((k<<7)+(n>>k)) | ((z<0)<<15)


def units(w):
    need(type(w) is int and 0<=w<=65535 and (w&32767)<=0x3f80,'bad word')
    k = (w>>7)&255
    mag = (w&127) if k==0 else (128+(w&127))<<(k-1)
    return -mag if w&32768 else mag


def make_bin(j, total, d):
    # Each of m+277 physical slots is legal. Identical unary rows are run-length coded.
    m = PLACES[j]
    gap = (m+134)*M-1-d
    need(0<=gap<67*M,'mass outside alphabet')
    high,low = divmod(gap,M)
    whole,part = zip(*(divmod(x,B) for x in total))
    need(len(total)==64 and max(map(abs,whole))<=m,'digit overflow')
    for r in range(277):
        moved = (low>>(r-1))&1 if 1<=r<=144 else int(145<=r<145+2*high)
        e = min(r,144)-moved
        scale = 1<<(r-e)
        yield (e-144,j,tuple(word(((x>>r)&1)*scale) for x in part),1)
    p = 0
    for q in sorted({m}|set(map(abs,whole))):
        if q>p:
            yield (0,j,tuple(word(0 if abs(x)<=p else (U if x>0 else -U)) for x in whole),q-p)
            p=q


def raw(bins):
    out = [row for j,b in enumerate(bins) for row in make_bin(j,b[1:],b[0])]
    need(read(out)==(32768,0,bins),'physical reconstruction')
    return out


def read(rows):
    out = [[0]*65 for _ in range(7)]
    count = 0
    for a,j,w,c in rows:
        need(all(type(x) is int for x in (a,j,c)) and -144<=a<=0 and
             0<=j<7 and len(w)==64 and 0<c,'raw shape')
        count += c
        k = c << (144+a)
        out[j][0] += k
        for t,x in enumerate(w,1):
            out[j][t] += k*units(x)
    need(1<=count<=65536,'row count')
    return (count,0,tuple(map(tuple,out)))


def suffix(bins,axis,sgn):
    # At the preferred prefix the signed target numerator is (10 D + (X-1)^6)/11.
    out = []
    for j,(m,b) in enumerate(zip(PLACES,bins)):
        high = (m+134)*M - 1
        delta = (high+b[0]-H[j])%11
        d = high-delta
        q,rem = divmod(10*(d+b[0])+H[j],11)
        need(rem==0 and 0<=q<=RESERVE,'exact contact')
        v = [-y for y in b[1:]]
        v[axis] += sgn*q
        out.append((d,*v))
    return tuple(out)


def exp_interval(k):
    # Scale = 12! A^12. A one-unit upper charge pays the whole discarded series.
    need(0<=k<=42 and 2*42**13<13*A,'Taylor domain')
    low = sum(factorial(12)//factorial(i)*k**i*A**(12-i) for i in range(13))
    return low,low+int(k!=0)


def margin(bank, T, axis, sgn, preferred, label):
    # Independent degree-12 Taylor enclosure of exp(jT/A), before summing raw integers.
    powers = [exp_interval(j*T) for j in range(7)]
    def interval(xs):
        lo=hi=0
        for x,(l,h) in zip(xs,powers):
            lo+=min(x*l,x*h)
            hi+=max(x*l,x*h)
        return lo,hi
    D,E = interval([r[0] for r in bank])
    need(D>0,'denominator')
    coord = [interval([r[i] for r in bank]) for i in range(1,65)]
    a,b = coord[axis]
    if sgn<0:a,b=-b,-a
    if preferred:
        need(max(max(abs(v),abs(w)) for i,(v,w) in enumerate(coord) if i!=axis)==0,'single lane')
        # (E-a)/a upper bounds the relative error of Z = s e_axis.
        need(a>0 and b<D and ((E-a)<<1059)*10<a*((1<<1059)-10),'stronger promise')
        need(11*a>10*E,'strict pass')
        return 'unique signed unit'
    need(11*b<10*D,'shared answer still valid')
    if label:
        need(a>0 and all(2*max(abs(v),abs(w))<D for i,(v,w) in enumerate(coord)
                           if i!=axis),'other coordinates not forced')
        return 'infeasible'
    return 'preferred word excluded'


def short(v):
    return hashlib.sha256(json.dumps(v,separators=(',',':')).encode()).hexdigest()


def collisions(emit):
    def neutral(j):
        return ((PLACES[j]+134)*M-65,*Z)
    mid = tuple(neutral(j) for j in range(7))
    alt = tuple((r[0]+h,*Z) for r,h in zip(mid,H))
    tiny = tuple((r[0],*Z[:-1],h) for r,h in zip(mid,H))
    high = tuple(((m+134)*M-1,*([m*B-RESERVE]*64)) for m in PLACES)
    low = tuple(((m+67)*M,*([-m*B]*64)) for m in PLACES)
    # For the second test use a common offset so both prefixes belong to the small label set.
    lifted = tuple((r[0],*r[1:-1],r[-1]+32) for r in (mid))
    shifted = tuple((r[0],*r[1:-1],r[-1]+32) for r in tiny)
    report=[]
    for name,P,Q,axis,s,T,classifier in [
        ('denominator',mid,alt,0,1,1,True),
        ('numerator',lifted,shifted,63,-1,7,True),
        ('full_signed',high,low,31,1,3,False),
        ('full_reflected',low,high,1,-1,6,False)]:
        tail = raw(suffix(P,axis,s))
        both=[]
        for preferred,bank in [(True,P),(False,Q)]:
            rows = raw(bank)+tail
            state = read(rows)
            need(state==read(reversed(rows)),'reordered contraction')
            for fmt in W:
                need(state==unpack(pack(state,fmt),fmt),'codec')
            verdict=margin(state[2],T,axis,s,preferred,classifier)
            both.append(dict(verdict=verdict,rows=len(rows),count=state[0],sha256=short(rows)))
            if emit:
                record=dict(case=name,preferred=preferred,cut=32768,T=T,axis=axis,sign=s,
                            rows=rows,statement=verdict)
                emit.write(json.dumps(record,sort_keys=True,separators=(',',':'))+'\n')
        report.append(dict(case=name,T=T,axis=axis,sign=s,suffix=short(tail),cases=both))
    # Negative control. The hard pair ties exactly at T=0.
    tail = raw(suffix(mid,0,1))
    old = read(raw(mid)+tail)[2];other=read(raw(alt)+tail)[2]
    for seq in [old,other]:
        need(11*sum(r[1] for r in seq)==10*sum(r[0] for r in seq),'zero tick')
    try:
        margin(other,0,0,1,False,True)
    except ValueError as exc:
        need(str(exc)=='shared answer still valid','wrong control')
    else:
        raise ValueError('false disjointness silently passed')
    return report


def codec_checks():
    rng = random.Random(SEED)
    states = [(0,0,((0,)*65,)*7)]
    for cells in ([65536]+[0]*6, [16384]+[8192]*6, [9363]+[9362]*5+[9363]):
        for s in (-1,1):
            states.append((sum(cells),255,tuple((c*M,*([s*c*B]*64)) for c in cells)))
    # Integer envelope tests. Some stress vectors need not be reachable under raw BF16.
    for _ in range(64):
        cuts = sorted(rng.sample(range(1,65536),6))
        sizes = [v-u for u,v in zip([0]+cuts,cuts+[65536])]
        ds = [rng.randint(c,c*M) for c in sizes]
        values = tuple((d,*(rng.randint(-d*U,d*U) for j in range(64))) for d in ds)
        states.append((65536,rng.randrange(256),values))
    count=0
    for state in states:
        for layout,size in SIZE.items():
            b = pack(state,layout)
            need(len(b)==size and unpack(b,layout)==state,'roundtrip')
            count+=1
    controls={}
    for layout in SIZE:
        empty=pack(states[0],layout)
        bad_digit=bytearray(empty);bad_digit[145]=1
        bad_pad=bytearray(empty);bad_pad[144]|=128
        for title,b in [('short',empty[:-1]),('extra',empty+b'0'),
                        ('pad',bytes(bad_pad)),('digit',bytes(bad_digit))]:
            try:unpack(b,layout)
            except ValueError as exc:controls[layout+'_'+title]=str(exc)
            else:raise ValueError('invalid frame accepted')
    need(len(controls)==8,'missing negative control')
    return dict(round_trips=count,rejected=controls,seed=SEED)


if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)==1:
        examples=collisions(None)
    elif len(sys.argv)==3 and sys.argv[1]=='--emit':
        with Path(sys.argv[2]).open('x') as w:
            examples=collisions(w);w.flush();os.fsync(w.fileno())
    else:raise SystemExit(__doc__)
    print(json.dumps(dict(limits=results(),witnesses=examples,codec=codec_checks(),
                          zero_tick_false_claim='rejected'),sort_keys=True,indent=2))
