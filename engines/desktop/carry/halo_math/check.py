"""Independent integer controls for normalized votes. No project imports or inputs."""
import json, os, sys
from bisect import bisect_right
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from math import comb, factorial

tests = Counter()
def check(key, condition):
    if not condition:
        raise ArithmeticError(key)
    tests[key] += 1

C, Q, B, S = 1<<126, 1<<480, 1<<344, 1<<544
tiers = {326:42, 248:32, 192:25, 24:4}
report = dict(environment=[sys.version.split()[0], sys.platform, sorted(os.sched_getaffinity(0)), os.nice(0)])
e = F(55*(56*2048*(1<<110)+1), 2048*B)
f = F(55*C*(56*262144*(1<<110)+1), 2048*B)
a, b = e+(1+e)/(1<<40), f+(1+f)/(1<<39)
u, j = F(1,1<<38), F(1,1<<24)
check('Quartz to clipped', e<F(1,1<<222) and f<F(1,1<<89) and (a+b)/(1-a)<u)
check('clipped to jam', 4096*u/(1-u)<j)
check('lower edge', (1<<(5-2))==8 and 10*(7-2)>2*(7+2))
check('upper edge', 16*(1-e)-f>15 and (1+u)/32<F(1,15))
check('upper gate', F(1,256)+F(1,15)+F(11,10)*(3+j)/120<F(1,10))
check('no optimum equality', 1/(F(1,10)-F(1,256))<11 and F(11,10)*11<13<F(9,10)*(1<<115))
check('old active ball', 1/(F(9,100)-F(1,256))<12 and F(56*127,110)>64)
check('old certified gap', F(9,10*12*(1<<102))>F(1,1<<106) and F(7262,1000*(1<<109))<F(1,1<<106))
check('screen cap', 64*(1+e)+f+2*F(1,1<<24)<65)
check('Prism screen', 32*(1+e)+f+2*F(1,1<<24)<33)
eps = F(672*(1<<134),Q)
check('Prism ratio', F(((1<<133)+65)*1343,Q-1343)<eps)
check('Prism sums', 262144*55*Q*Q<1<<984 and 262144*55*Q<1<<504)
check('relative loss', eps*(1<<326)<F(1,1024))
gaps = {}
for k in range(24,327):
    K = 1<<k
    nbytes = (k+14)//8
    check('Prism field', 4<=nbytes<=42 and 33*K<1<<(8*nbytes-1))
    if k in tiers:
        check('signed field', 65*K < 1<<(8*tiers[k]-1))
    diam = 2*(3+eps*K)
    alpha = F(11,10)*diam
    cut = F(11,10)*alpha/(1-alpha/K)
    check('gap', 0<cut<F(7262,1000) and diam/K<F(1,4) and 4*alpha/K<F(9,10))
    gaps[k] = (cut*10**9).__ceil__()
report['gap_coefficient_upper_in_billionths'] = {k:gaps[k] for k in tiers}
report['all_F_max_upper_in_billionths'] = max(gaps.values())

# Bound actual quantities in the frozen gate. x and y bound a lifted word and box coordinate.
def widths(D, x, y, N):
    g = (100*x+99*y)*D
    p = 2*(x+y)*D
    return [v.bit_length() for v in (N, 2*D*(1<<133), g, 4*g*g, 4*(10*p)**2)]
report['bits_N_clip_g_gap_exclusion'] = {
    'first': widths(1<<137, 1<<133, (1<<133)+(1<<123), (1<<144)+(1<<134)),
    'optional_10': widths(1<<137, 1<<133, (1<<133)+(1<<125), (1<<144)+(1<<136)),
    'deep': widths(1<<459, 67, 67, 67<<333)}
for N, clip, g, gap, exc in report['bits_N_clip_g_gap_exclusion'].values():
    check('gate widths', max(N,g)<=511 and max(clip,gap,exc)<=1023)
check('Quartz jam widths', ((2*2048*55*B+(1<<321))<<137).bit_length()<=499 and
      ((2*262144*55*B+(1<<329))<<130).bit_length()<=499)
check('deep widths', max(55*Q*Q, 262144*55*Q<<452)<1<<966 and 262144*55*Q<1<<504)

# Certified reference independent of the low-bit product. Directed degree-160 Taylor.
check('Taylor tail', 2*4**161*S<factorial(161))
bounds = {0:(S,S)}
for t in range(1,2049):
    p = d = 1
    for i in range(160,0,-1):
        d *= 512*i
        p = d+t*p
    lo = p*S//d
    bounds[t] = (lo,lo+2)
    bounds[-t] = (S*S//(lo+2), -(-S*S//lo))
check('exp(4)', bounds[2048][1]<55*S)
check('simultaneous zero collision', bounds[128][1]<2*S and
      257*7*2<1<<12 and 8**257>(1<<246)*(1<<492))
powers = [-2048]+[1<<i for i in range(12)]
rom = {t:bounds[t][0]>>64 for t in powers}
wire = b''.join(x.to_bytes(61,'little') for x in rom.values())
check('ROM', len(wire)==793 and len(wire)+68850<=69649)
W, errors = {}, []
for t,(lo,hi) in bounds.items():
    check('unique Q480 floor', lo>>64==hi>>64)
    w, n = (rom[-2048],t+2048) if t<0 else (Q,t)
    for i in range(12):
        if (n>>i)&1:
            prod = w*rom[1<<i]
            check('prefix product', 0<prod<1<<966)
            w = prod>>480
    W[t] = w
    check('weight loss', 0<=lo-(w<<64) and hi-(w<<64)<1265<<64 and (hi-(w<<64))*Q<671*lo)
    errors.append((hi-(w<<64),t))
worst,t = max(errors)
check('unique worst', bounds[t][0]-(W[t]<<64) > sorted(errors)[-2][0] and worst<450<<64)
report['Q480'] = dict(rom_sha256=sha256(wire).hexdigest(), order=powers, max_loss_tick=t,
                      max_loss_times_2pow64=[bounds[t][0]-(W[t]<<64), worst])

# Positive clipped BF16 table, 16 ticks per minimum subnormal, built directly in code order.
grid = [16*i for i in range(128)] + [16*m<<e for e in range(127) for m in range(128,256)]
grid = grid[:0x3f81]
check('BF16 span', grid[-1]==1<<137 and all(a<b for a,b in zip(grid,grid[1:])))
def word(n,d):
    i = bisect_right(grid, abs(n)//d)-1
    if i+1<len(grid):
        diff = 2*abs(n)-d*(grid[i]+grid[i+1])
        i += diff>0 or (diff==0 and (i&1))
    return i+32768 if n<0 and i else i

def lift(w):
    return (grid[w&32767]//16)*(-1 if w>=32768 else 1)

def jam(n,d,bits=12):
    x = min(abs(n),d<<137)
    h = 1<<max(0,(x//d).bit_length()-bits)
    v,r = divmod(x,d*h)
    if r:
        v |= 1
    return (-h if n<0 else h)*v, h

den = (1<<151)+1
for bits, width in ((12,19),(10,18)):
    count = (1<<bits)-1 + (137-bits)*(1<<(bits-1)) + 1
    check('signed code capacity', 2*count+2<=1<<width)
    # Include every normalized significand and clipping at exactly 2^137.
    seen = 0
    for exponent in range(139-bits):
        start = 1 if exponent==0 else 1<<(bits-1)
        end = start+1 if exponent==138-bits else 1<<bits
        for m in range(start,end):
            value = m<<exponent
            seen += 1
            check('step recovery', max(0,value.bit_length()-bits)==exponent and value<=1<<137)
    check('positive magnitudes', seen==count)
    for i,(l,r) in enumerate(zip(grid,grid[1:])):
        mid = (l+r)//2
        for delta in (-1,0,1):
            for sign in (-1,1):
                n = sign*(den*mid+delta)
                z,h = jam(n,den,bits)
                expected = i+int(delta>0 or (delta==0 and (i&1)))
                if sign<0 and expected:
                    expected += 32768
                check(f'both signs around every midpoint {bits} bits', mid%(2*h)==0 and abs(n-z*den)<h*den and
                      word(n,den)==word(z,1)==expected and (delta!=0 or z==sign*mid))
for n in (0, -1, 1, 1<<301, -(1<<301)):
    check('zero and clip', word(n,den)==word(jam(n,den)[0],1))
check('canonical zero', word(-8,1)==word(-1,1)==0)

# Normalized vote by literal corners and the constant-denominator exclusion.
def vote(J,R,K,nonzero):
    words = [word(16*z,K) for z in J]
    Z = [K*lift(w) for w in words]
    corners = product(*[(z-r,z+r) for z,r in zip(J,R)])
    if all(100*sum((x-y)**2 for x,y in zip(v,Z))<=sum(x*x for x in v) for v in corners):
        return 'YES',words
    upper = [abs(z)+r for z,r in zip(J,R)]
    lower = [max(0,abs(x-y)-r) for x,y,r in zip(J,Z,R)]
    if nonzero and (2*max(upper)<=K or 100*sum(t*t for t in lower)>sum(t*t for t in upper)):
        return 'IMPOSSIBLE',words
    return 'HOLD',words

# A distinct truth check from the directed 544-bit sums, no shared decision test.
def truth(X, decision, words):
    if decision=='HOLD':
        return
    def mindist(l,h,z):
        return max(0,l-z,z-h)
    if decision=='YES':
        err = sum(max(abs(l-lift(w)),abs(h-lift(w)))**2 for (l,h),w in zip(X,words))
        check('true delivery', 100*err<=sum(mindist(l,h,0)**2 for l,h in X))
    else:
        err = 0
        for l,h in X:
            a,b = [word(16*x.numerator,x.denominator) for x in (l,h)]
            check('unique endpoint vote', a==b)
            err += mindist(l,h,lift(a))**2
        check('true impossibility', 100*err>sum(max(abs(l),abs(h))**2 for l,h in X))

# Distinct axis keys at (t,0), query (1,0), represented by counts and realizable signed sums.
def diff(start, filler, lanes, extended=False, saturated=False):
    cs = [(-1)**(13-i)*comb(13,i) for i in range(14)]
    if extended:
        cs = [a+b for a,b in zip([0]+cs,cs+[0])]
    rows = []
    for i,c in enumerate(cs):
        if not c:
            continue
        v = [k*c for k in lanes]
        count = (max(map(abs,v))+127)//128
        rows.append((start+i,count,v))
    rows.append((filler,2048-sum(r[1] for r in rows),[0]*4))
    if saturated:
        for t,count,v in rows:
            v[0] = 128*count
    return rows

# Split each physical tick into a nontrivial (x,y) at query (1,1). Keep true weights.
def prism(name,rows,X,code,mask,actual):
    groups = [(47,t-47,n,list(v)) for t,n,v in rows]
    if any(mask):
        t,n,v = rows[-1]
        i = mask.index(True)
        groups[-1] = (47,t-47,n-2,list(v))
        pair = sorted([(0,t),(37,t-37)],key=lambda ab:W[ab[0]]*W[ab[1]])
        for sign,(x,y) in zip((1,-1),pair):
            groups.append((x,y,1,[sign*int(j==i) for j in range(4)]))
    check('Prism rows', sum(n for x,y,n,v in groups)==2048 and all(abs(x)<=128 and abs(y)<=128
           and n>0 and max(map(abs,v))<=128*n for x,y,n,v in groups))
    def raw(w):
        return [sum(([n]+v)[i]*w(x)*w(y) for x,y,n,v in groups) for i in range(5)]
    d,*u = [z>>124 for z in raw(lambda x:bounds[x][0]>>310)]
    check('Prism screen code', max(0,max(map(abs,u)).bit_length()-39)-(d.bit_length()-40)+125==code)
    pre = raw(W.__getitem__)
    T,*V = [z>>480 for z in pre]
    check('Prism accumulation', max(map(abs,pre))<1<<984 and 37*Q<T<1<<497)
    if any(mask):
        check('Prism true zero, negative floor', X[i]==(0,0) and pre[i+1]%Q!=0 and V[i]<0)
    for k in range(24,327):
        K = 1<<k
        mu = [C*K*v//T for v in V]
        check('Prism fit and box', all(abs(z)<33*K and z-2<=K*l<=K*h<=z+2 for z,(l,h) in zip(mu,X)))
        if any(mask):
            check('Prism true zero, mu', mu[i]==-1)
        verdict,words = vote(mu,[2]*4,K,True)
        check('Prism verdict', verdict==actual)
        truth(X,verdict,words)
    report.setdefault('Prism',{})[name] = dict(all_F=actual, true_zero_mu=-1 if any(mask) else None)

def control(name, rows, code, first, actual, local_fail=False):
    check('rows', sum(n for t,n,v in rows)==2048 and len(set(t for t,n,v in rows))==len(rows) and
          all(abs(t)<=128 and n>0 and len(v)==4 and max(map(abs,v))<=128*n for t,n,v in rows))
    def sums(w):
        return [sum(w(t)*([n]+v)[i] for t,n,v in rows) for i in range(5)]
    cols = list(zip(*[[n]+v for t,n,v in rows]))
    def interval(col):
        return [sum(x*bounds[t][side^(x<0)] for x,(t,n,v) in zip(col,rows)) for side in (0,1)]
    D,*N = map(interval,cols)
    X = [(min(F(C*l,d) for d in D),max(F(C*h,d) for d in D)) for l,h in N]
    db,*nb = sums(lambda t:(bounds[t][0]>>310)<<110)
    t,p = db.bit_length()-40,max(0,max(map(abs,nb)).bit_length()-39)
    c = p-t+125
    mask = [not any(col) for col in cols[1:]]
    mid2 = lambda x,k: ((2*(x>>k)+1)<<k)-1
    d = mid2(db,t)
    ns = [0 if m else mid2(n,p)<<130 for m,n in zip(mask,nb)]
    J,H = zip(*(jam(n,d) for n in ns))
    normal = [word(n,d) for n in ns]
    R = [0 if m else 2*max(H) for m in mask]
    out,words = vote(J,R,16,not all(mask))
    check('first words', words==normal)
    check('code bound', max(map(abs,ns))*(1<<max(0,-5-c))<d*(1<<max(0,5+c)))
    optional, steps = zip(*(jam(n,d,10) for n in ns))
    optionalR = [0 if m else 2*max(steps) for m in mask]
    check('optional 10 bits', vote(optional,optionalR,16,not all(mask))==(out,normal) and
          all(z-r<=16*l<=16*h<=z+r for (l,h),z,r in zip(X,optional,optionalR)))
    check('first box', all(z-r<=16*l<=16*h<=z+r for (l,h),z,r in zip(X,J,R)))
    failed = [i for i,((l,h),z,u) in enumerate(zip(X,J,H)) if 16*h<z-2*u or 16*l>z+2*u]
    check('common step control', bool(failed)==local_fail)
    check('first result', (code is None or c==code) and out==first)
    truth(X,out,words)
    if name=='true_ties':
        exact = [word(16*l.numerator,l.denominator) for l,h in X]
        check('distinct tie policies', [lift(w)>>115 for w in exact[:2]]==[256,-260] and
              [lift(w)>>115 for w in words[:2]]==[258,-258])
    deep = []
    if -2<=c<=5 and not all(mask):
        check('first with unmasked zero coordinates', vote(J,[2*max(H)]*4,16,True)[0]==first)
        T,*V = sums(W.__getitem__)
        for k,bsize in tiers.items():
            K = 1<<k
            mu = [C*K*v//T for v in V]
            check('deep fit', all(int.from_bytes(x.to_bytes(bsize,'little',signed=True),'little',signed=True)==x for x in mu))
            check('deep box', all(z-2<=K*l<=K*h<=z+2 for z,(l,h) in zip(mu,X)))
            verdict,w = vote(mu,[2]*4,K,True)
            check('second result', verdict==actual)
            truth(X,verdict,w)
            deep.append(verdict)
    if -1<=c<=4 and not all(mask):
        prism(name,rows,X,c,mask,actual)
    report.setdefault('controls',{})[name] = dict(code=c,J=J,H=max(H),words=words,first=out,
                                              deep_all_tiers=deep[0] if deep else None,local_miss=failed)

control('zero',[(0,2048,[0]*4)],None,'YES',None)
control('true_ties',[(0,2048,[257,-259,0,0])],None,'YES',None)
control('common_step',diff(-55,15,[0,4,0,0],saturated=True),None,'YES',None,True)
control('tiny',diff(-55,15,[1,0,0,0]),-3,'IMPOSSIBLE',None)
control('low_edge',diff(-55,15,[2,0,0,0]),-2,'IMPOSSIBLE','IMPOSSIBLE')
control('low_no',diff(-55,15,[4,0,0,0]),-1,'HOLD','IMPOSSIBLE')
control('low_yes',diff(-30,15,[-4,0,0,0]),-1,'HOLD','YES')
control('high_yes',diff(0,-25,[16,1,1,0],True),4,'HOLD','YES')
control('high_no',diff(0,-25,[16,1,1,1],True),4,'HOLD','IMPOSSIBLE')
control('high_edge',diff(0,-25,[32,1,1,1],True),5,'YES','YES')
# Two logical packet collisions, generated from explicit signed Laurent polynomials.
def construction(translates,base,fills):
    cs = [(-1)**(17-i)*comb(17,i) for i in range(18)]
    for _ in range(3):
        cs = [x+y for x,y in zip([0]+cs,cs+[0])]
    rows = [(i-10+b,(abs(g*x)+127)//128,g*x) for b,g in translates for i,x in enumerate(cs) if x]
    active = sum(n for t,n,v in rows)
    rows += [(sign*(i+base),n,0) for i,n in enumerate(fills) for sign in (-1,1)]
    check('collision legal rows', sum(n for t,n,v in rows)==2048 and len(set(t for t,n,v in rows))==len(rows)
          and all(abs(t)<=128 and n>0 and abs(v)<=128*n for t,n,v in rows))
    return active,rows

def old_box(db,nb,t,p,masked):
    def endpoints(x,k,err):
        return ((x>>k)<<k)-err, (((x>>k)+1)<<k)-1+err
    dl,dh = endpoints(db,t,56*2048*(1<<110)+1)
    l,h = (0,0) if masked else endpoints(nb,p,56*262144*(1<<110)+1)
    w = word((l+h)<<130,dl+dh)
    z = lift(w)
    if all(100*(C*v-m*z)**2<=(C*v)**2 for v in (l,h) for m in (dl,dh)):
        return 'YES', w
    u = 2*C*max(abs(l),abs(h))
    r = abs(C*(l+h)-(dl+dh)*z)
    penalty = -(-((r+C*abs(l+h))*(dh-dl))//(dl+dh))
    lower = max(0,r-C*(h-l)-penalty)
    return ('IMPOSSIBLE' if u<=dl or 10*lower>u else 'HOLD'),w

def stream(translates,base,fills,expected):
    active,rows = construction(translates,base,fills)
    fields,detail = {},{}
    for a in range(-16,17):
        parts = [(a*t,n,v) for t,n,v in rows]
        def sums(w):
            return tuple(sum(r[i]*w(r[0]) for r in parts) for i in (1,2))
        db,nb = sums(lambda t:(bounds[t][0]>>310)<<110)
        t,p = db.bit_length()-40,max(0,abs(nb).bit_length()-39)
        mask = 15 if not a else 14
        c = p-t+125
        high = mask!=15 and -2<=c<=5
        nmid = (((2*(nb>>p)+1)<<p)-1)<<130 if a else 0
        j,h = jam(nmid,((2*(db>>t)+1)<<t)-1)
        first,w = vote([j,0,0,0],[2*h if a else 0,0,0,0],16,bool(a))
        old,ow = old_box(db,nb,t,p,not a)
        check('collision first proposal', w[0]==ow)
        D = [sum(n*bounds[t][side] for t,n,v in parts) for side in (0,1)]
        L,U = [sum(v*bounds[t][side^(v<0)] for t,n,v in parts) for side in (0,1)]
        l,u = min(F(C*L,d) for d in D),max(F(C*U,d) for d in D)
        X = [(l,u)]+[(0,0)]*3
        check('collision first box', j-2*h<=16*l<=16*u<=j+2*h)
        truth(X,old,w)
        truth(X,first,w)
        check('collision screen', high==(abs(a) in (4,5)))
        check('collision outcomes', (first=='HOLD')==(abs(a)==4) and
              old==(expected if abs(a)==4 else first) and old!='HOLD')
        mu = None
        if high:
            check('collision unmasked radius', vote([j,0,0,0],[2*h]*4,16,True)==(first,w))
            T,V = sums(W.__getitem__)
            for k in (24,37):
                K = 1<<k
                z = K*C*V//T
                trial,w2 = vote([z,0,0,0],[2]*4,K,True)
                check('collision deep box', z-2<=K*l<=K*u<=z+2)
                check('collision deep result', trial==(first if k==24 else old))
                truth(X,trial,w2)
                if k==24:
                    mu = z
            if abs(a)==4:
                lower,upper = sorted([abs(l),abs(u)])
                check('collision optimizer', F(1,2)<lower<=upper<1)
                g0,g1 = 1/upper-F(11,10),1/lower-F(11,10)
                check('collision separation', g1<-F(1,10**11) if expected=='YES' else g0>F(1,10**11))
                detail['gap_times_10pow24'] = [(g0*10**24).__floor__(),(g1*10**24).__ceil__()]
        fields[a] = (t,p,c,mask,j,h,mu,first)
    panel = [[a,b,*fields[a]] for a in range(-16,17) for b in range(-16,17) if 0<abs(a)+abs(b)<=16]
    check('collision full grid', len(panel)==544 and sum(z[-2] is not None for z in panel)==96)
    detail.update(active_rows=active,fills=fills,at_abs4=expected)
    return panel,detail

def compare(label,translates,base,A,B):
    left,da = stream(translates,base,A,'YES')
    right,db = stream(translates,base,B,'IMPOSSIBLE')
    check('collision logical equality', left==right)
    check('collision totals', Counter(z[-1] for z in left)==dict(HOLD=50,YES=320,IMPOSSIBLE=174)
          and sum(-1<=z[4]<=4 and z[5]!=15 for z in left)==(50 if label=='original' else 96))
    payload = json.dumps(left,separators=(',',':')).encode()
    report.setdefault('logical_collisions',{})[label] = dict(
        logical_sha256=sha256(payload).hexdigest(), translates=translates, start=base, A=da, B=db,
        at_positive_4_5=[next(z for z in left if z[0]==a and z[1]==0) for a in (4,5)],
        codes=sorted(Counter(z[4] for z in left if z[-2] is not None).items()),
        tight_count=sum(-1<=z[4]<=4 and z[5]!=15 for z in left), final_24=Counter(z[-1] for z in left))

compare('original',[(0,2)],60,[143,53,667,4],[142,56,664,5])
compare('both_screens',[(0,7),(90,-2),(-90,-2)],26,[35,17,59,68],[30,32,44,73])
report.update(checks=tests, count=sum(tests.values()))
print(json.dumps(report,indent=2,sort_keys=True))
