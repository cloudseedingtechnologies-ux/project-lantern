"""Independent numerical, price and rounding review of the sealed Horizon reader."""
from pathlib import Path
import hashlib, sys, json, runpy, math
from collections import Counter, defaultdict
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'horizon10/compact.py': '6321d3a7a2b83255656decdaa2b7b9b1d4da0d32c85708c5fe5f22c9c8e6975a',
    'horizon10/moment.py': '193f1fc98fd1501e0fee451e0b1b09c83d5c86629c6083aa85d8e6e2b207708a',
    'horizon10/reach.py': 'ac3619c9905f81475280966f6848f915a0703937904f72bee59fa0c12475791d',
    'horizon10/repair.py': 'd2e4491a205b523e18c5951bacbc1d41a235e663d819b5bde7df72dad2a4a908',
    'horizon10/scatter.py': '765f2a9dc12224aed930c9c3da51b2403b3df4af5aba5783c1c8d05920bec0cc',
    'horizon10/spectrum.py': '8d12f11edf92e5d5223b8b779bfd9a1295b9b827e5ba4e89e527cb9ac5fa259d',
    'orbit9/reader.py': 'd26b8558ce10ef06139096a0beaa7187fcea29dd87be033a73bcdad4980232ad',
    'orbit9/kernel.py': 'a6cff9d578b3199633eaab100ff3277eb418cbc8ad8c87964b9ac7205f8a2f15',
    'orbit9/powers.py': '583a538544a4c398390b1688d90f9a05a9b6db4e6bf8c061b7cc93b479fdc8f5',
    'demand6/charge_gate.py': 'adb77d169b8234faecee1ed91d7c33cdc39b6101ce92c46ae1cda0c985b40b66',
    'budget480/deliver/contact.py': '7f53fcdf8e3028f0aa796b1f604c1c4f22d27c58a261afa5a07189c14c8aed3f',
}
def check(ok, reason):
    if not ok: raise ArithmeticError(reason)
def sha(b):
    return hashlib.sha256(b).hexdigest()
for k, pin in PINS.items():
    check(sha((ROOT/k).read_bytes()) == pin, k)
sys.path.insert(0,str(ROOT/'horizon10'))
import spectrum, compact, moment, reach, repair, scatter
CONTROL = runpy.run_path(str(ROOT/'budget480/deliver/contact.py'))

U = 1 << 1800

def up(n,d):
    return (n+d-1)//d

def exponent_intervals():
    # Compute e^(1/512) once then make a directed interval ladder.
    a = b = 1
    for i in range(1,145):
        a = a*(i<<9) + 1
        b *= i<<9
    l = (a*U)//b
    h = up((a*(145<<9)+2)*U,b*(145<<9))
    check(h-l == 1,'one tick')
    out = {0:(U,U)}
    for j in range(1,2049):
        p,q = out[j-1]
        p,q = p*l//U,up(q*h,U)
        out[j] = p,q
        out[-j] = (U*U)//q,up(U*U,p)
    return out
EX = exponent_intervals()
def fac(s,p):
    a,b = EX[s]
    check(a*(1<<p)//U == b*(1<<p)//U, 'unique floor')
    return a*(1<<p)//U
def split(z):
    return z//64*64,z%64
@lru_cache(maxsize=None)
def weight(s,f):
    u,v = split(s)
    if f == 105: return fac(u,243)*fac(v,243)
    if f == 348: return (fac(u,496)*fac(v,496)) >> 506
    check(f == 532,'precision')
    a,c = fac(u,672),fac(v,672)
    b,d = a % (1<<424),c % (1<<248)
    m = 1 << 672
    return (a*c - b*d - ((a-b)*d % m) - ((c-d)*b % m))//m
def verify_grid():
    bank, meta = spectrum.build()
    check(meta['price']==15963 and meta['public']==40742 and len(moment.RAYS)==160,'setup')
    for j in range(129):
        s = (j-32)*64 if j < 65 else j-65
        b0,b1,b2,_ = bank
        fields = b0[32*j:32*j+32],b1[63*j:63*j+63],b2[129*83+2*j:129*83+2*j+2]+b2[83*j:83*j+83]
        for b,p in zip(fields,[243,496,672]):
            check(int.from_bytes(b,'little') == fac(s,p),'coefficients')
    for k in range(-16,17):
        for x in range(-128,129):
            pos = 514*(k+16)+2*(x+128)
            check(int.from_bytes(bank[3][pos:pos+2],'little',signed=True)==k*x,'table')
    metrics = []
    coeffs = (1,1,-1,1,-1)
    for f,p,r in [(105,486,56<<243),(348,486,55),(532,672,220)]:
        m = spectrum.Meter(1<<28)
        rom = spectrum.Reader(bank,m)
        maxloss = 0
        digest = hashlib.sha256()
        for s,(l,h) in sorted(EX.items()):
            dots,_ = scatter.sums(m.op,[(s,coeffs)],rom,f,[0]*4)
            z = weight(s,f)
            check(dots == [i*z for i in coeffs],'computed products')
            check(0 < z*U <= l*(1<<p),'downward')
            loss = (1<<(243 if f==105 else p)) - (z*U)//(h<<(243 if f==105 else 0))
            maxloss = max(maxloss,loss)
            check(z*U >= h*((1<<p)-r),'relative bound')
            digest.update(z.to_bytes((p+13)//8,'big'))
        check(((1<<(132+f))+1)*r < 1<<p,'strict enclosure')
        metrics.append(dict(f=f,loss=maxloss,loss_scale=243 if f==105 else p,digest=digest.hexdigest(),width=m.width,mul=m.mul_width))
    return dict(grid=4097,fields=3*129,axes=33*257,setup=meta['price'],public_with_directions=meta['public']+320,paths=metrics)

# Fully independent physical nearest-word and squared-distance comparisons.
LATTICE = tuple(n if n<=255 else (128+(n%128))<<((n>>7)-1) for n in range(0x3f82))
def nearest(t,d):
    sign = 0x8000 if t < 0 else 0
    t = abs(t)
    l,h = 0,len(LATTICE)-1
    while h-l > 1:
        m = (h+l)//2
        if LATTICE[m]*d <= t:l = m
        else:h = m
    return sign | min((l,h), key=lambda v:(abs(t-LATTICE[v]*d),v&1))
def actual(w):
    return (-1 if w&32768 else 1)*LATTICE[w&32767]
def groups(rows,q):
    a,b = q
    bins = defaultdict(lambda:[0,0,0,0,0])
    for x,y,*v in rows:
        slot = bins[a*x+b*y]
        for j,i in enumerate([1,*v]):slot[j] += i
    return bins
def physical(bins):
    dlo = sum(z[0]*EX[s][0] for s,z in bins.items())
    dhi = sum(z[0]*EX[s][1] for s,z in bins.items())
    out = []
    names = []
    for j in range(1,5):
        k = next(iter(bins.values()))
        fixed = all(z[j]*k[0] == k[j]*z[0] for z in bins.values())
        def endpoint(t):
            return sum(z[j]*EX[s][t^(z[j]<0)] for s,z in bins.items())<<126
        a,b = endpoint(0),endpoint(1)
        l,h = a*(dlo if a>0 else dhi), b*(dhi if b>0 else dlo)
        d = dlo*dhi
        if fixed:word = nearest(k[j]<<126,k[0])
        else:
            word = nearest(l,d)
            check(nearest(h,d) == word,'precision shortfall')
        names.append(word)
        out.append((l,h))
    return tuple(names),out,d
def decision(w,bounds,d):
    lo = hi = 0
    for word,(l,h) in zip(w,bounds):
        z = actual(word)*d
        def err(t):
            return 99*(100*(t-z)**2-t*t)
        a,b = err(l),err(h)
        hi += max(a,b)
        lo += -100*z*z if 99*l<=100*z<=99*h else min(a,b)
    if hi<=0:return 'YES'
    if lo>0:return 'IMPOSSIBLE'
    raise ArithmeticError('unresolved physical comparison')
def trace(bins,out,bounds,d):
    for f,denom,center,hit,*_ in out['stages']:
        dots = [sum(z[j]*weight(s,f)for s,z in bins.items())for j in range(5)]
        check(dots[0]>0 and tuple(dots)==denom,'retained dot')
        for j,x in enumerate(center):
            t,v=divmod(dots[j+1]<<(126+f),dots[0])
            check(x==(t|bool(v)) and hit[j]==any(z[j+1] for z in bins.values()),'jam and witness')
            l,h=bounds[j]
            check((x-2)*d < l<<f and h<<f < (x+2)*d,'box')

# Retrospective invoice by direct formulas. These functions do not call the candidate meter.
def wide(*xs):return 2*int(any(x.bit_length()>511 for x in xs))
def mul(x,y):return 2+2*int(x.bit_length()+y.bit_length()>511)
def signed_center_price(x,d,f):
    cost = 0
    if f != 532:
        v = x<<(126+f)
        q,r = divmod(v,d)
        cost += 1+wide(x)+8+wide(v,d)+mul(q,d)+1+wide(v,q*d)
    else:
        h,l = divmod(d,1<<336)
        q = 0
        for shift in (327,331):
            v=x<<shift
            digit,r=divmod(v,d)
            cost+=1+wide(x)+8+wide(v,d)+mul(h,digit)+mul(l,digit)
            cost+=1+wide(h*digit)+1+wide((h*digit)<<336,l*digit)+1+wide(v,digit*d)
            x = r
            if shift==331:cost+=2+wide(q)+wide(q<<331,digit)
            q=(q<<shift)+digit
    cost+=1+wide(r)
    if r:cost+=2 if q%2 else 3+wide(q)
    return cost
def round_price(t,f,large,check_risk):
    x=abs(t)
    s=max(f,x.bit_length()-8)
    scale=1<<s
    q,r=divmod(x,scale)
    z=2*r
    c=(5+wide(x) if large else 0)+4+2*wide(x)+wide(r)
    contact=check_risk and (x<=1 or abs(z-scale)<=2)
    if check_risk:
        c+=1+wide(x)
        if x>1:c+=3+wide(z,scale)+2*wide(z-scale)
    c+=1+wide(z,scale)
    if z<=scale:c+=1+wide(z,scale)+2*int(z==scale)
    c+=int(z>scale or (z==scale and q%2))
    c+=2*int(large)+1+wide(t)+int(t<0)
    return c,bool(contact)
def squared(acc,x,hi):
    if not hi:return mul(x,x)+1+wide(acc,x*x)
    a,b=divmod(x,1<<266)
    p,q=divmod(acc,1<<532)
    r=b*b+((a*b)<<267)
    s=r+q
    return (2+2*wide(x)+mul(b,b)+mul(a,b)+1+wide(a*b)+1+wide(b*b,(a*b)<<267)
          +1+wide(r,q)+mul(a,a)+1+wide(p,a*a)+1+wide(s)+1+wide(p+a*a,s>>532)+1+wide(s,(1<<532)-1))
def gate_price(mu,f,check_risk,claimed,words,reason,risk):
    xs=list(map(abs,mu))
    peak=max(xs);K=1<<f;hi=f==532
    large=peak>=15*K
    c=4+sum(wide(x) for x in xs)+3+wide(peak)+1+wide(peak,15*K)
    if not large:
        c+=2+wide(peak)+wide(peak+2,K//2)
        if peak+2<=K//2:
            check((claimed,reason,risk)==('IMPOSSIBLE','tiny',0),'tiny gate')
            return c
    nearests=tuple(nearest(t,K) for t in mu)
    pos=b=mask=0
    for j,x in enumerate(xs):
        count,contact=round_price(mu[j],f,large,check_risk[j])
        c+=count
        mask+=int(contact)<<j
        if large:continue
        k=abs(actual(nearests[j]))
        c+=1
        c+=2 if not hi else 6+3*wide(x)+wide(64*x)+wide(2*x)+wide(96*x)
        delta=99*x-100*k*K
        v=abs(delta)+198
        c+=3+1+wide(99*x,100*k*K)+2+2*wide(delta)
        c+=squared(pos,v,hi)+5
        pos+=v*v
        b+=100*k*k
    if not large:
        if hi:
            count=pos>>532
            c+=1+1+wide(count,b*K)
            if count>=b*K:c+=1+wide(count,b*K)+int(count==b*K)*(1+wide(pos%K))
        else:c+=2+wide(pos,b*K*K)
    if large or pos<=b*K*K:
        check((claimed,words,risk)==('YES',nearests,mask),'positive gate')
        return c
    l=r=0
    for x,w in zip(xs,nearests):
        z=abs(actual(w))*K
        t=max(0,abs(x-z)-2)
        c+=4+wide(x,z)+2*wide(x-z)+wide(abs(x-z)-2)
        c+=3+2*wide(t)+wide(8*t) if hi else mul(t,10)
        c+=squared(l,10*t,hi)+squared(r,x+2,hi)+1+wide(x)
        l+=100*t*t;r+=(x+2)**2
    if hi:
        h1,l1=divmod(l,K);h2,l2=divmod(r,K)
        c+=1+wide(h1,h2)
        if h1<=h2:c+=1+wide(h1,h2)+int(h1==h2)*(1+wide(l1,l2))
    else:c+=1+wide(l,r)
    check(claimed==('IMPOSSIBLE'if l>r else'HOLD'),'negative gate')
    return c

def account(s,bins,q,mode,z):
    lean = mode!='Plain'
    cmp_count=0
    if lean:
        for n in s.counts:
            cmp_count+=1
            if n:break
    if lean and not any(s.counts):
        check(z['zero_prefix']and z['credits']==4 and not z['loads'],'prefix zero')
        return
    n,p=s.n,len(bins)
    table=n>14
    blocks=7*len(set(q)) if table else 0
    reads=blocks//7*514
    c=cmp_count+1+(2 if table else 6)*n+5*(n-p)+4*blocks
    if mode=='Light':plan=(105,)
    elif mode=='Mono':
        c+=6;plan=(348,) if 7*n+19*p<=23326 else (105,)
    elif 7*n+63*p<=21576:c+=10;plan=(105,532)
    elif 7*n+49*p<=22526:c+=10;plan=(532,)
    elif 7*n+33*p<=22376:c+=18;plan=(105,348)
    else:c+=18;plan=(348,) if 7*n+19*p<=23326 else (105,)
    cross=lean and len(plan)>1 and 7*n+(83 if plan[-1]==532 else 53)*p<=(21576 if plan[-1]==532 else 22376)
    check(plan==z['plan'] and cross==z['can_prove'],'policy')
    if lean:c+=5+3*sum(v>0 for v in s.counts)
    order=[]
    for x,y,_ in compact.decode(s.packet):
        score=q[0]*x+q[1]*y
        if score not in order:order.append(score)
    check(set(order)==set(bins),'domain')
    a1={s//64+32 for s in bins};b1={s%64+65 for s in bins};indices=a1|b1
    for stage in z['stages']:
        f,t,mu,hit,y,words,reason,risk=stage
        hi=f==532
        if f==105:
            pages={i//2 for i in indices}
            blocks+=len(pages);reads+=64*len(pages)-32*(64 in pages)
            c+=4*p+4*len(pages)
        elif f==348:
            blocks+=len(indices);reads+=63*len(indices)
            c+=9*p+4*len(indices)
        else:
            pages={i//33 for i in indices}
            blocks+=len(indices)+len(pages);reads+=83*len(indices)+66*len(pages)-6*(3 in pages)
            c+=4*(len(indices)+len(pages))
            limbs=[]
            for score in order:
                u,v=split(score)
                a,b=divmod(fac(u,672),1<<424)
                cc,d=divmod(fac(v,672),1<<248)
                c+=2+mul(a,cc)+2+2*wide(a*cc)+mul(a,d)+1+wide(a*d)+mul(cc,b)+1+wide(cc*b)+2
                limbs.append((a*cc)>>336)
            for j in range(5):
                h=sum(x*bins[v][j] for x,v in zip(limbs,order))
                c+=2+wide(h)+wide(h<<336,t[j]-(h<<336))
        dot=6 if hi else 3
        c+=p*dot
        for j,count in enumerate(s.counts):
            vv=[bins[k][j+1] for k in order]
            if lean and not count:continue
            if lean and count*3<=2*p:
                c+=p+dot*sum(bool(x)for x in vv)
            else:
                i=next((k for k,v in enumerate(vv) if v),p)
                c+=min(p,i+1)+(p-i)*dot
        if any(hit):
            if hi:c+=2+2*wide(t[0])
            c+=sum(signed_center_price(x,t[0],f) for x in t[1:])
            guard=[a and not (lean and s.fixed&(1<<j))for j,a in enumerate(hit)]
            c+=gate_price(mu,f,guard,y,words,reason,risk)
        else:check(y=='YES'and words==(0,0,0,0),'zero')
        if f==105 and cross and risk:
            first=bins[order[0]]
            for j in range(4):
                if not risk&(1<<j):continue
                bad=False
                for score in order:
                    c+=5
                    b=bins[score]
                    if b[j+1]*first[0]!=b[0]*first[j+1]:
                        bad=True;break
                if bad:break
    check((blocks,reads)==(z['loads'],z['public_reads']),('traffic',mode,q))
    check(c==z['credits'],('fee',mode,q,p,plan,c,z['credits'],z['units']))

def extra(s,q,z,r):
    if not z['uncertain'] or not tuple(moment.proofs(s.packet)):
        check(r['extra']==0,'no proof work')
        return
    charge=1
    mask=z['uncertain']
    f,_,mu,*_=z['stages'][-1]
    if z['credits']<=23976:
        for j,m,u,v,k in moment.proofs(s.packet):
            if not mask&(1<<j):continue
            charge+=5
            if q[0]*v!=q[1]*u:continue
            t=m<<(f+115)
            charge+=4+wide(mu[j],t)+2*wide(mu[j]-t)
            if abs(mu[j]-t)>1:continue
            positive=(q[0]if u else q[1])>0
            charge+=3+int(positive)
            if m:
                v=t+(3 if (k>0)^(positive and bool(k%2)) else -3)
                charge+=2+wide(t)+wide(v)+round_price(v,f,True,False)[0]
            mask&=~(1<<j)
    check((charge,mask,z['credits']+charge)==(r['extra'],r['uncertain'],r['credits']),'surcharge')

def fold(start,sign):
    return [((15*x+y+128)//4,(15*x+y+128)%4-128,*vals)
            for x,y,*vals in CONTROL['rows'](start,sign)]

def cliff(d):
    # Rearrange six ballast rows on a single projected-score line.
    # Their added residual is (1-X Y^-4)^d. Its homogeneous leading
    # form has one root, direction (4,1). Neither numerator nor
    # denominator at that direction depends on d.
    rows=[((15*x+y)//4,(15*x+y)%4,*vals)
          for x,y,*vals in CONTROL['rows'](-498,True)]
    x0,y0=divmod(-498,4)
    old=(x0,y0,64,0,0,0)
    for i in range(6):
        rows.remove(old)
        t=(-1)**i*math.comb(d,i)
        rows.append((x0+i,y0-4*i,64,t,-t,0))
    return rows

def key(s):
    x=max(-128,min(128,s//15))
    return x,s-15*x
def dense(n):
    rows=[]
    for j in range(n):
        k=key(-2048+4096*j//(n-1))
        count=2048//n+int(j<2048%n)
        rows.extend([(*k,(128,-128)[j%2],(j*73)%257-128,(j*47)%255-127,128)]*count)
    return rows
def small(n,offset):
    rows=[]
    for i in range(14):
        v=(-1)**i*math.comb(13,i)
        c=up(abs(v),128)
        r,t=divmod(v,c)
        for j in range(c):
            rows.append((*key(i),r+(j<t),0,0,0))
    budget=2048-len(rows)
    for j in range(budget):
        rows.append((*key(offset+j%(n-14)),0,0,0,0))
    return rows

def wire(rows):
    check(len(rows)==2048 and all(len(r)==6 and all(-128<=x<=128 for x in r)for r in rows),'raw')
    return b''.join(sum((v+128)*512**i for i,v in enumerate(r)).to_bytes(7,'little')for r in rows).ljust(20480,b'\0')
def compactness(rows,s):
    counts=defaultdict(lambda:[0,0,0,0,0])
    for x,y,*z in rows:
        c=counts[x,y]
        for j,i in enumerate([1,*z]):c[j]+=i
    expected={k:tuple(v)for k,v in counts.items()}
    decoded={(x,y):t for x,y,t in compact.decode(s.packet)}
    check(expected==decoded and len(decoded)==s.n,'exact packet')
    t=[v[0].bit_length()-1 for v in counts.values()]
    checks=list(moment.proofs(s.packet))
    check(s.used==32+6*len(checks)+up(54*s.n+5*sum(t),8)<=7680,'size')
    check(not any(s.packet[s.used:]) and sha(s.packet)==s.digest,'digest')
    n,c,f=compact.header(s.packet)
    fixed=0
    for j in range(1,5):
        first=next(iter(expected.values()))
        if all(row[j]*first[0]==first[j]*row[0]for row in expected.values()):fixed|=1<<(j-1)
    check(n==s.n and c==tuple(sum(int(row[j]!=0)for row in expected.values())for j in range(1,5))
             and f==fixed,'masks')
    for j,total,u,v,k in checks:
        check(total==sum(row[j+2]for row in rows),'mean')
        poly=groups(rows,(u,v))
        vals=[(poly[i][j+1]<<11)-total*poly[i][0] if i in poly else 0
              for i in range(min(poly),max(poly)+1)]
        # Divide from the highest degree, opposite to the candidate's prefix pass.
        for _ in range(abs(k)):
            r=0;out=[]
            for a in reversed(vals):
                r-=a
                out.append(r)
            check(r==0,'premature remainder')
            vals=out[-2::-1]
        check(k*sum(vals)>0,'quotient sign')
        for seq in (vals,vals[::-1]):
            r=0
            for a in seq:
                r+=k*a
                check(r>=0,'Abel condition')
    return len(checks)

def extremes():
    rows=dense(1024)
    s=compact.make(wire(rows))
    check(s.used==7584 and compactness(rows,s)==0,'full 1024')
    check(compact.make(wire(dense(1025))) is None,'capacity')
    # Layout-only control with made-up relation fields. Never query this image.
    dummy=tuple((j,(-1)**j*262144,i+1,-1,(-1)**i*127)for j in range(4)for i in range(4))
    packed=moment.encode(s,dummy)
    check(tuple(moment.proofs(packed.packet))==dummy and packed.used==7680 and
          tuple(compact.decode(s.packet))==tuple(compact.decode(packed.packet)),'full 16 fields')
    branches={}
    for n in range(1,1025):
        for p in range(1,n+1):
            # Enumerate declaration shape without assuming geometric feasibility of all pairs.
            if 7*n+63*p<=21576:budget,price,mode,rom=3000,63,'dual532',10965
            elif 7*n+49*p<=22526:budget,price,mode,rom=2050,49,'single532',10965
            elif 7*n+33*p<=22376:budget,price,mode,rom=2200,33,'dual348',8127
            elif 7*n+19*p<=23326:budget,price,mode,rom=1250,19,'single348',8127
            else:budget,price,mode,rom=1100,14,'single105',4128
            if mode.startswith('dual') and 7*n+(price+20)*p+budget<=24576:price+=20
            fee=7*n+price*p+budget
            peak=4097*12+2*p+rom+4096
            check(peak<=65536 and fee<=24576,'reserve')
            row=branches.setdefault(mode,[0,0,0])
            row[:]=[max(row[0],fee),max(row[1],peak),max(row[2],p)]
    return dict(used=packed.used,layout_only_fields=16,all_j_p=1024*1025//2,
                maxima_fee_scratch_live=branches)

def cases():
    full=(15,1)
    ye=(1,1)
    yield 'allzero',[(0,0,0,0,0,0)]*2048,[full]
    yield 'ends',[(-128,-128,128,-128,1,-1)]*2048,[full,(-15,-1)]
    tie=[(2,1,64,-64,128,0),(1,2,65,-65,-128,0),(1,2,64,-65,-128,0),(2,1,64,-65,128,0)]*512
    yield 'projected',tie,[ye,(0,1)]
    for n in (14,15,308,309,402,403,559,560,897,898,1024):
        yield f'dense{n}',dense(n),[full,ye] if n in (14,1024)else[full]
    for n,k in ((250,-1024),(380,-1960),(380,-1600),(380,17),(520,-1370),(732,-1600),(940,-1024)):
        yield f'small{n}_{k}',small(n,k),[full]
    for sign in [False,True]:
        yield 'original'+str(int(sign)), CONTROL['rows'](-2048,sign), [full,(-15,-1)]
        for start in (-638,-630):yield f'fold{start}_{int(sign)}',fold(start,sign),[(4,1),(-4,-1)]
    for d in range(1,6):yield f'cliff{d}',cliff(d),[(4,1),(-4,-1)]
def edge():
    counts=Counter()
    for f in (105,348,532):
        k=1<<f
        for sign in (-1,1):
            for off in (-4,0,4):
                t=sign*(10*k//9+off)
                meter=spectrum.Meter(24576)
                status,words,_,_=scatter.decide(meter.op,(t,0,0,0),f,[True,False,False,False],True)
                check(status=={-4:'YES',0:'HOLD',4:'IMPOSSIBLE'}[off] and
                  (status=='YES')==bool(words),'artificial threshold')
                counts[status]+=1
    return dict(counts)
def reject():
    s=compact.make(wire(dense(380)))
    calls=[(repair.ask,(s,0,0)),(repair.ask,(s,True,0)),(repair.ask,(s,16,-1)),
        (repair.ask,(s,1,0,-1)),(repair.ask,(s,1,0,True)),(repair.ask,(s,1,0,24577)),
        (compact.make,(b'?',)),(compact.make,(b'\xff'*20480,)),
        (compact.make,(bytes(20479)+b'!',)),(compact.make,(b'\xff\x01'+bytes(20478),)),
        (compact.make,(bytes(6)+b'\x40'+bytes(20473),))]
    for f,args in calls:
        try:f(*args)
        except ValueError:continue
        raise ArithmeticError('accepted invalid input')
    return len(calls)
def brief(words):
    return ' '.join(format(x,'04x')for x in words)
def trial():
    tally=Counter()
    counts={mode:Counter()for mode in (*reach.MODES,'Ray')}
    records=[]
    forced=[]
    peaks=Counter()
    origins=set()
    settings=set()
    cliff_ref={}
    plans=Counter()
    for name,rows,qs in cases():
        raw=wire(rows)
        s=compact.make(raw)
        check(sha(raw)==s.raw and s.raw not in origins,name)
        origins.add(s.raw)
        compactness(rows,s)
        e=moment.add(s)
        d=compactness(rows,e.seal)
        check(e.status=='ready'and e.seal.used==s.used+6*d and e.fee<=1400000,'evidence')
        record=dict(id=name,wire=s.raw,sites=s.n,setup=s.screen+s.extra,additional=e.fee,setup_reads=e.public_reads,
          bytes=e.seal.used,proofs=e.proofs,queries=[])
        if name=='fold-638_0':
            # Confirm the omitted direction independently. This trial is outside admission.
            m=spectrum.Meter(200000)
            data=[(x,y,(z[1]<<11)-131584*z[0])for x,y,z in compact.decode(s.packet)]
            degree=moment.factor(m.op,data,4,1)
            check(degree==77 and d==0,'missed order')
            forced.append([name,degree,m.credits])
        for q in qs:
            check((s.raw,q)not in settings,'query')
            settings.add((s.raw,q))
            bins=groups(rows,q)
            k,bounds,den=physical(bins)
            truth=decision(k,bounds,den)
            tally[truth]+=1
            req=dict(query=q,occupied=len(bins),nearest=brief(k),feasibility=truth,readers={})
            if name.startswith('cliff'):
                identity=sha(json.dumps(bins,sort_keys=True).encode())
                check(cliff_ref.setdefault(q,identity)==identity,'projection')
            for mode in counts:
                if mode=='Ray':
                    def call(cap):return repair.ask(e.seal,*q,cap)
                    z=call(24576)
                    extra(e.seal,q,lift,z)
                    check(z['decision']==lift['decision'],'changed verdict')
                else:
                    def call(cap):return reach.ask(s,*q,mode,cap)
                    z=call(24576)
                    account(s,bins,q,mode,z)
                    if mode=='Lift':lift=z
                check(not z['denied'] and z['visits']<=15 and z['attempts']<=2 and
                      z['mult']<=511 and z['width']<=1023 and z['credits']<=z['reserve']<=24576,'budget')
                check(z['decision']==truth or z['decision']=='HOLD','exclusion')
                trace(bins,z,bounds,den)
                for peak in ('credits','visits','mult','width','attempts','public_reads'):
                    peaks[peak]=max(peaks[peak],z[peak])
                status=z['decision']
                w=z['words']
                u=z['uncertain']
                check(bool(w)==(status=='YES'),'word status')
                out=counts[mode]
                out[status]+=1
                if w:
                    check(decision(w,bounds,den)=='YES','delivered accuracy')
                    diff=sum(1<<j for j in range(4) if k[j]!=w[j])
                    check((diff&~u)==0,('silent mismatch',name,q,w,k,u))
                    if diff:
                        out['numeric' if any(actual(x)!=actual(y)for x,y in zip(w,k))else 'sign_only']+=1
                    if u:out['flagged']+=1
                if mode=='Ray':
                    check(call(z['credits'])==z,'exact cap')
                    for cap in (0,z['credits']-1):
                        cut=call(cap)
                        check(cut['denied']and cut['decision']=='HOLD'and not cut['words']and
                             not cut['stages']and not cut['fixes'] and cut['credits']<=cap,'short cap')
                        out['denials']+=1
                depth=','.join(str(st[0])for st in z['stages'])
                plans[depth or 'zero']+=1
                req['readers'][mode]=[status,brief(w),u,z['credits'],depth,z['public_reads']]
            if name.startswith('cliff'):
                correct=(name!='cliff5'or q[0]<0)
                check((w==k)==correct and u==(6 if name=='cliff5'else 0),'cliff')
            record['queries'].append(req)
        records.append(record)
    return dict(wires=len(origins),requests=len(settings),distinct_truth=tally,by_mode=counts,peak=peaks,depth=plans,
        undercuts=counts['Ray']['denials'],cliff_projection_pins={str(q):v for q,v in cliff_ref.items()},
        external_direction=forced,columns=['decision','delivered','uncertain_mask','credits','stages','public_read_bytes'],
        records=records)
def main():
    check(len(sys.argv)==1,'usage')
    result=dict(pins=PINS,weights=verify_grid(),packing=extremes(),invalid=reject(),abstract=edge(),study=trial())
    print(json.dumps(result,sort_keys=True,indent=2))
if __name__=='__main__':main()
