"""Standalone integer audit of the 257-key, 2048-row moment question.

Only three data files are read. No code or numerical library from the
certificate producer is called. This checker does not search for witnesses.
"""
import hashlib
import json
import lzma
from itertools import combinations_with_replacement
from math import comb, factorial, gcd
from pathlib import Path
from struct import pack

ROOT = Path(__file__).resolve().parent
PINS = {
    'duals.json.xz':'57ebf60c0acb38a7f28d9978e0bcefd95e79b7d23c7922ea7c8fc4d33c34b86f',
    'witnesses.json':'b727c4f9fcb7b2097924533185c7b85e3222da0ba8b77bb9f4ba73de8d439a0b',
    'certificate.json':'d4a287df9d114f93a424b6ea8e08841a1f0458cbe2b7f885329e2d369a6d2d25',
}
L = 4096
D = 256
ORDER = 42
CHAIN = (2,3,4,5,7,11,13,2,3,4,5,7,9,2,3,4,5,7,8,2,3,5,2,3,2,3,2,3,4,6,2,2,2)
REJECTED = []

def must(ok, message):
    if not ok:
        raise ValueError(message)

def rejected(label, fn, *args):
    try:
        fn(*args)
    except ValueError:
        REJECTED.append(label)
        return
    raise ValueError('negative control accepted '+label)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def read(name):
    blob = (ROOT/name).read_bytes()
    must(sha(blob)==PINS[name], 'input digest')
    return json.loads(lzma.decompress(blob) if name.endswith('.xz') else blob)

def dot(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))

def mult(x,y):
    return [sum(x[i]*y[j-i] for i in range(max(0,j+1-len(y)),min(j+1,len(x))))
            for j in range(len(x)+len(y)-1)]

def peak(a):
    return max(map(abs,a))

def ints(a, n):
    return len(a)==n and all(type(x)is int for x in a)

def cyclotomics():
    # For each m, divide X^m-1 by the product for proper divisors.
    table = {}
    for m in range(1,20):
        a = [1]
        for d,b in table.items():
            if m%d==0:
                a = mult(a,b)
        r = [-1]+[0]*(m-1)+[1]
        c = [0]*(m+2-len(a))
        for j in reversed(range(len(c))):
            c[j] = r[j+len(a)-1]
            for i,k in enumerate(a):
                r[j+i] -= k*c[j]
        must(not any(r) and c[-1]==1, 'cyclotomic factorization')
        table[m] = c
    return table

PHI = cyclotomics()

def initial():
    # Compute the norm as a product of conjugates in the quotient ring.
    # Reduction modulo X^m-1 may precede reduction modulo Phi_m.
    R = [comb(ORDER,j)*(-1)**(ORDER-j) for j in range(ORDER+1)]
    counts = {}
    for m in CHAIN:
        k = counts.get(m,0)
        phi = PHI[m]
        d = len(phi)-1
        A = [1]+[0]*(m-1)
        units = [j for j in range(1,m) if gcd(j,m)==1]
        must(len(units)==d, 'conjugates')
        for j in units:
            v = [0]*m
            for i in range(k,len(R)):
                v[j*(i-k)%m] += R[i]*comb(i,k)
            A = [sum(v[i]*A[t-i] for i in range(m)) for t in range(m)]
        for i in reversed(range(d,m)):
            z = A[i]
            for j,b in enumerate(phi):
                A[i-d+j] -= z*b
        must(not any(A[1:]), 'norm is a constant')
        cheb = 2*64**k if k else 1
        must(abs(A[0])*factorial(k)**d > (L*cheb)**d, 'Chebyshev threshold')
        R = mult(R,phi)
        counts[m] = k+1
    must(len(R)==143,'initial divisor')
    return R,counts

def linear(R, target, threshold, bits, middle):
    # Restore the missing coordinates on both sides by the adjoint equations.
    n = len(target)
    d = len(R)-1
    must(n+d==D+1 and R[-1]==1 and abs(R[0])==1,'linear dimensions')
    must(ints(middle,d) and type(bits)is int and 1<=bits<=160,'linear data')
    scale = 1<<bits
    j = n//2
    u = [0]*j+middle+[0]*(n-j)
    for i in reversed(range(j)):
        u[i] = R[0]*(scale*target[i]-dot(R[1:],u[i+1:i+d+1]))
    for i in range(j,n):
        u[i+d] = scale*target[i]-dot(R[:-1],u[i:i+d])
    must(all(dot(R,u[i:i+d+1])==scale*t for i,t in enumerate(target)), 'linear identity')
    must(L*peak(u)<scale*threshold, 'strict dual bound')
    return (L*peak(u)*10**9)//(scale*threshold)

def weight(k):
    t = range(-128,129)
    if k==0:
        a = [1]*257
    elif k==1:
        a = list(t)
    elif k==3:
        a = [x*(x-1)*(x+1)//6 - 2048*x for x in t]
    elif k==4:
        y = [x*(x+1)*(x-1)*(x-2)//24 - 683*x*x for x in t]
        a = [z-(max(y)+min(y))//2 for z in y]
    else:
        raise ValueError('unsupported derivative')
    diff = a
    for _ in range(k):
        diff = [b-a for a,b in zip(diff,diff[1:])]
    must(set(diff)=={1}, 'weight leading coefficient')
    return a

def small_patterns(r, mass):
    # Every nonzero integral zero-sum tuple of l1 at most mass, up to sign.
    for n in range(1,mass//2+1):
        choices = []
        for group in combinations_with_replacement(range(r),n):
            mask = sum(1<<j for j in set(group))
            v = tuple(group.count(j) for j in range(r))
            for prev,y in choices:
                if not mask&prev:
                    yield tuple(a-b for a,b in zip(y,v))
            choices.append((mask,v))

def powers_zero(a,r,count):
    return all(sum(v*pow(i,j,r) for i,v in enumerate(a))%r==0 for j in range(1,count+1))

def residue(R,r,k,scale,b,cert):
    h = weight(k)
    M = L*peak(h)
    # A nonzero difference needs at least 43 indices by Vandermonde.
    if sum(abs(x)==peak(h) for x in h)<=ORDER:
        M -= 1
    mass = M//scale
    def legal(a):
        if sum(a)!=0:
            return False
        if r==8:
            return all(a[j]==-a[j+4] for j in range(4)) and all(
                (a[j]-a[j+2])%2==0 for j in range(6))
        if r==9:
            return (sum(a[:3])%3==0 and all(sum(a[j::3])==0 for j in range(3))
                    and all((a[j]-a[j+3])%3==0 for j in range(6)))
        if r==10:
            z = [(-1)**j*a[j] for j in range(5)]
            return all(a[j]==-a[j+5] for j in range(5)) and sum(z)==0 and powers_zero(z,5,2)
        return powers_zero(a,r,b-1)
    columns = []
    for j in range(258-len(R)):
        c = [sum(R[i]*h[i+j] for i in range((a-j)%r,len(R),r)) for a in range(r)]
        must(all(x%scale==0 for x in c) and legal([x//scale for x in c]), 'residue columns')
        columns.append(c)
    if r in (17,19):
        # Positive and negative multisets are equal by Newton's identities.
        must(mass//2<b<=r and r in (17,19), 'Newton range')
        return 0
    if r==10:
        # Directly enumerate the shorter, signed first half.
        must(not any(powers_zero(z,5,2) for z in small_patterns(5,mass//2)), 'ten exceptions')
        return 0
    cases = 0
    for a in small_patterns(r,mass):
        if not legal(a):
            continue
        s = [int(x>0)-int(x<0) for x in a]
        must(next(x for x in s if x)==1,'canonical sign')
        key = 'residue%d '%r+','.join(map(str,s))
        cert(key,[dot(s,c) for c in columns],scale*sum(map(abs,a)))
        cases += 1
    return cases

def force(data):
    pool = {}
    for label,d,bits,w in data:
        must((label,d) not in pool, 'distinct dual labels')
        pool[label,d] = bits,w
    R,exps = initial()
    ratios = []
    residues = {}
    def cert(key,row,threshold):
        label = key,len(R)-1
        must(label in pool,'missing linear proof')
        ratios.append(linear(R,row,threshold,*pool.pop(label)))
    def add(m):
        nonlocal R
        R = mult(R,PHI[m])
        exps[m] = exps.get(m,0)+1
    def check_residue(r,k,m,b=0):
        must(exps.get(r,0)==k, 'root multiplicity')
        residues[str(r)] = residue(R,r,k,m,b,cert)
        add(r)
    def idx():
        return range(258-len(R))
    def thirds(alternating):
        label = 'hex' if alternating else 'third'
        for j in range(3):
            cert(label+str(j),[(3*int(i%3==j)-1)*(-1 if alternating and i%2 else 1)
                               for i in idx()],2)
        add(6 if alternating else 3)
    def fourths(paired=False):
        for j in range(2):
            f = [(1 if i%4==j else -1 if i%4==j+2 else 0) for i in idx()]
            if paired:
                for s in (1,-1):
                    cert('pair%d %d'%(j,s),[(-1)**i+s*f[i] for i in idx()],2)
            else:
                cert('fourth'+str(j),f,1)
        add(2 if paired else 4)
    check_residue(17,0,289,10)
    check_residue(19,0,361,6)
    check_residue(11,1,161051,1)
    check_residue(7,3,40353607,3)
    thirds(False)
    check_residue(5,4,1220703125,2)
    check_residue(9,1,59049)
    fourths()
    check_residue(8,1,65536)
    cert(2,[(-1)**i for i in idx()],1)
    add(2)
    check_residue(10,0,400)
    cert('second',[(-1)**i for i in idx()],1)
    add(2)
    thirds(True)
    thirds(False)
    fourths(True)
    fourths()
    must(not pool and len(ratios)==238, 'complete dual inventory')
    must(len(R)==224 and R==R[::-1] and sum(map(abs,R))==21600>L, 'terminal divisor')
    return R,dict(norm_steps=len(CHAIN),l1=sum(map(abs,R)),degree=len(R)-1,
                  residue_tests=residues,duals=len(ratios),max_ratio_floor_ppb=max(ratios),
                  terminal=[(i,exps[i]) for i in sorted(exps)])

def subtree(R, N, s, vectors, nodes):
    # Full (N+1)-coordinate inequalities. The witness need not be symmetric.
    n = N+1-len(R)
    must(n>=1 and R==R[::-1] and s in (1,-1), 'reversal reduction')
    width = (n+1)//2 + int(n%2==0 and s==1)
    forms = []
    for half in vectors:
        must(ints(half,N//2+1) and 0<peak(half)<1<<64,'tree witness')
        y = half+[s*z for z in reversed(half[:(N+1)//2])]
        must(len(y)==N+1,'test length')
        v = [dot(R,y[j:j+len(R)]) for j in range(n+1)]
        g = [v[j]+s*v[n-j] for j in range(width)]
        forms.append((g,2*L*peak(y)))
    pending = [()]
    used = set()
    for selectors in nodes:
        must(pending and 1<=len(selectors)<=2,'complete tree')
        p = pending.pop()
        d = len(p)
        must(d<width,'surviving full assignment')
        lower = 2 if d==0 else None
        upper = None
        for j in selectors:
            must(type(j)is int and 0<=j<len(forms),'tree pointer')
            used.add(j)
            c,limit = forms[j]
            must(not any(c[d+1:]),'unexplored coordinates do not vanish')
            k = c[d]
            fixed = dot(p,c[:d])
            if k<0:
                k,fixed = -k,-fixed
            must(k>0,'nonzero split coefficient')
            lo = -((limit+fixed)//k)
            hi = (limit-fixed)//k
            lower = lo if lower is None else max(lower,lo)
            upper = hi if upper is None else min(upper,hi)
        must(upper-lower<5000,'excess branching')
        pending.extend(p+(t,) for t in reversed(range(lower,upper+1)))
    must(not pending and len(used)==len(forms),'unresolved subtree or extra witness')

def endpoints(R, trees):
    todo = {(N,s) for N in range(len(R),D+1) for s in (-1,1)}
    total = nodes = 0
    for N,s,ws,paths in trees:
        must((N,s) in todo,'missing or repeated degree and sign')
        todo.remove((N,s))
        subtree(R,N,s,ws,paths)
        total += len(ws)
        nodes += len(paths)
    must(not todo,'missing tree')
    return dict(nodes=nodes,duals=total,trees=len(trees))

def powers():
    # One Taylor enclosure of exp(1/512). Multiply directed intervals 256 times.
    M = 1<<768
    p = d = 1
    for j in range(1,101):
        p,d = p*j*512+1,d*j*512
    # d=100!*512^100. All remaining contributions are less than 1/d.
    A = M*p//d
    B = (M*(p+1)+d-1)//d
    a = b = M
    for _ in range(257):
        yield a,b
        a,b = a*A//M,(b*B+M-1)//M

def inspect(ask, given):
    A,B = ask['first'],ask['second']
    lane = ask['lanes']
    must(ints(A,257) and ints(B,257) and sum(A)==sum(B)==2048 and min(A+B)>=1,'source counts')
    must(len(lane)==4 and all(ints(v,257) for v in lane),'lane dimensions')
    order = ask['order']
    delta = [v-u for u,v in zip(A,B)]
    # Divisibility by (X-1)^order using integrations of coefficients.
    seq = list(delta)
    for _ in range(order):
        must(sum(seq)==0,'moment equality')
        run = 0
        tmp = []
        for x in seq[:-1]:
            run -= x
            tmp.append(run)
        seq = tmp
    must(sum(seq) and sum(seq)*factorial(order)==given['difference'],'first distinct moment')
    common = list(map(min,zip(A,B)))
    shared = bytearray()
    count_nonzero = 0
    for i,k in enumerate(common):
        v = [u[i] for u in lane]
        must(peak(v)<=128*k,'value capacity')
        for j in range(k):
            w = [max(0,min(128,abs(x)-128*j))*(-1 if x<0 else 1) for x in v]
            shared.extend(pack('<5h',i-128,*w))
            count_nonzero += int(any(w))
    must(count_nonzero==given['nonzero_rows'] and sum(common)==given['common_rows'],'row counts')
    must(given['first_different']==order and given['matched_through']==order-1 and given['q']==1,
         'case label')
    weights = list(powers())
    def total(v):
        terms = [(x*a,x*b) for x,(a,b) in zip(v,weights,strict=True)]
        return sum(map(min,terms)),sum(map(max,terms))
    def sq(l,h):
        return (0 if l<=0<=h else min(l*l,h*h),max(l*l,h*h))
    def norm(arr):
        a,b = zip(*(sq(l,h) for l,h in arr))
        return sum(a),sum(b)
    ns = [(l<<126,h<<126) for l,h in map(total,lane)]
    ledger = []
    for index,counts in enumerate((A,B)):
        out = given['ordered'][index]
        wire = shared+b''.join(pack('<5h',i-128,0,0,0,0)*(x-common[i]) for i,x in enumerate(counts))
        must(len(wire)==20480 and sha(wire)==given['raw_sha256'][index],'raw digest')
        a,b = total(counts)
        l,h = ns[0]
        must(0<a<=b<2*l<=2*h<3*a,'nonzero nearest unit')
        must(all(0<=2*u<=2*v<a for u,v in ns[1:]),'positive nearest zero')
        must(out['nearest']==[1,0,0,0],'nearest BF16 words')
        # Equivalent criterion ||99 N - 100 D Z||^2 <= 100 D^2.
        z = [(99*l-100*b,99*h-100*a)]+[(99*u,99*v) for u,v in ns[1:]]
        left,right = norm(z)
        must(right<100*a*a if not index else left>100*b*b,'opposite strict decisions')
        must(out['decision']==('YES' if not index else 'IMPOSSIBLE'),'reported decision')
        # Check the printed bounds on the relative error by squaring.
        err_min,err_max = norm([(l-b,h-a)]+ns[1:])
        eng_min,eng_max = norm(ns)
        dl,dh = out['signed_error_minus_tenth']
        scale = out['divisor']
        must(scale==10<<512 and dh==dl+1 and (dh<0 if not index else dl>0),'claimed gap')
        u,v = dl+scale//10,dh+scale//10
        must(0<=u<v and u*u*eng_max<=err_min*scale*scale and
             err_max*scale*scale<=v*v*eng_min,'relative error enclosure')
        ledger.append(out['decision'])
    return dict(first_different=order,shared_rows=sum(common),nonzero=count_nonzero,verdicts=ledger,
                count_l1=sum(map(abs,delta)),raw_sha256=given['raw_sha256'])

def controls(data, R, spec, given):
    import copy
    # Equality is insufficient for linear exclusion, and integer endpoints matter.
    unit = [1]+[0]*256
    linear([1],unit,L+1,16,[])
    rejected('non-strict dual',linear,[1],unit,L,16,[])
    rejected('missing dual',force,data['linear'][1:])
    bad = copy.deepcopy(data['linear'])
    bad[0][-1][0] += 1<<120
    rejected('excess dual norm',force,bad)
    rejected('invalid residue scale',residue,initial()[0],17,0,290,10,None)
    subtree([2049],1,1,[[1]],[[0]])
    rejected('feasible equality at t0 = 2',subtree,[2048],1,1,[[1]],[[0]])
    rejected('missing degree',endpoints,R,data['terminal'][1:])
    N,s,ws,paths = data['terminal'][0]
    rejected('missing branch',subtree,R,N,s,ws,paths[:-1])
    rejected('asymmetric divisor',subtree,[1,2],N,s,ws,paths)
    damaged = copy.deepcopy(ws)
    damaged[paths[0][0]][1] += 1
    rejected('nonzero unexplored coefficient',subtree,R,N,s,damaged,paths)
    rejected('overstated agreement',inspect,dict(spec,order=40),given)
    rejected('reversed evidence',inspect,spec,dict(given,ordered=given['ordered'][::-1]))
    rejected('mismatched raw data',inspect,spec,dict(given,raw_sha256=given['raw_sha256'][::-1]))
    offset = copy.deepcopy(given)
    offset['ordered'][1]['signed_error_minus_tenth'] = [
        v+1 for v in offset['ordered'][1]['signed_error_minus_tenth']]
    rejected('relative gap off one unit',inspect,spec,offset)

def main():
    data = read('duals.json.xz')
    cases = read('witnesses.json')
    refs = read('certificate.json')['pairs']
    must([x['order'] for x in cases]==[37,38,39],'witness inventory')
    pairs = [inspect(x,y) for x,y in zip(cases,refs,strict=True)]
    R,stats = force(data['linear'])
    tree = endpoints(R,data['terminal'])
    controls(data,R,cases[-1],refs[-1])
    print(json.dumps(dict(status='PASS',inputs=PINS,degree=D,count=2048,maximum_difference_l1=L,
                          moments_sufficient_through=41,matching_degree_bounds=[38,40],
                          linear=stats,endpoint=tree,pairs=pairs,rejected=REJECTED),
                     indent=2,sort_keys=True))

if __name__=='__main__':
    main()
