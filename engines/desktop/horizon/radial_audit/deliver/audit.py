"""Independent Meridian radial audit. Recompute centered signs from raw rows, not the quotient.
Run with python3 -IBS radial_audit/deliver/audit.py path/to/graded-records [path/to/another ...].
"""
from pathlib import Path
from functools import lru_cache
from collections import Counter, defaultdict
from hashlib import sha256
from math import factorial, gcd
import json, lzma, sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'meridian11'))
import reader11 as reader

def require(ok,context):
    if not ok:raise ArithmeticError(context)
def digest(x):return sha256(x).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sg(v):return (v>0)-(v<0)
def field(x,b):return ((x+(1<<(b-1)))%(1<<b))-(1<<(b-1))

def wire(b):
    require(len(b)==20480 and not any(b[14336:]),'padding')
    sites=defaultdict(lambda:[0]*5)
    for i in range(0,14336,7):
        a=int.from_bytes(b[i:i+7],'little')
        row=[((a>>(9*k))&511)-128 for k in range(6)]
        require(a>>54==0 and max(row)<=128,'raw fields')
        p=sites[row[0],row[1]]
        p[0]+=1
        for k,v in enumerate(row[2:],1):p[k]+=v
    return dict(sites)

def packet(s,sites):
    p=s.packet
    require(len(p)==15872 and digest(p)==s.digest,'packet binding')
    f=int.from_bytes(p[:8],'little')
    n=f>>59
    require(n<=16 and f%2048==len(sites),'counts')
    data=[]
    for i in range(n):
        z=int.from_bytes(p[32+6*i:38+6*i],'little')
        r=[]
        for w in (2,-10,4,5,-6,-8,-6,-6):
            z,x=divmod(z,1<<abs(w))
            r.append(x if w>0 else field(x,-w))
        require(z==0,'reserved bit')
        data.append(tuple(r))
    require(len({(r[0],r[3],r[4])for r in data})==n and
            all(v<=4 for v in Counter(a[0]for a in data).values()),'duplicate or overfull')
    # The remaining packet must still carry exactly the counts and value sums.
    at=32+6*n
    bits=int.from_bytes(p[at:s.used],'little')
    nb=0
    match={}
    for k in range(12):
        for j in range(int.from_bytes(p[8+2*k:10+2*k],'little')):
            x=field(bits,9)
            y=field(bits>>9,9)
            c=(1<<k)+((bits>>18)% (1<<k))
            v=[field(bits>>(18+k+(9+k)*i),9+k)for i in range(4)]
            require((x,y) not in match,'duplicate site')
            match[x,y]=[c]+v
            bits>>=54+5*k
            nb+=54+5*k
    require(match==sites and not bits and s.used==at+(nb+7)//8<=7680 and not any(p[s.used:]),'site layout')
    for j in range(4):
        total=sum(v[j+1]for v in sites.values())
        fixed=all((v[j+1]<<11)==v[0]*total for v in sites.values())
        require((f>>(55+j))&1==fixed,'fixed mask')
        nz=sum(v[j+1]!=0 for v in sites.values())
        require((f>>(11+11*j))%2048==nz,'sparse mask')
    return data

DEGREE=400
PREC=1792
S=1<<PREC
SCALE=1<<126
BASE=factorial(DEGREE)<<(9*DEGREE)
require(2*S*(4**(DEGREE+1))<factorial(DEGREE+1),'Taylor remainder')
CO=[1]
for i in range(DEGREE,0,-1):CO.append((CO[-1]*i)<<9)
require(CO[-1]==BASE,'Taylor scale')
@lru_cache(maxsize=4097)
def weight(s):
    require(-2048<=s<=2048,'tick')
    # Absolute error < 2 units. Compute anew for each signed score.
    z=0
    for c in CO:z=z*s+c
    return (z<<PREC)//BASE

def interval(a):
    t=e=0
    for s,v in a.items():
        t+=v*weight(s)
        e+=2*abs(v)
    return t-e,t+e
def dec(w):
    word=w&32767
    e,m=divmod(word,128)
    require(e!=255,'nonfinite')
    return (-1 if w>32767 else 1)*(m if e==0 else ((128+m)<<(e-1)))
def nearest(x,d):
    require(d>0,'positive normalizer')
    w=abs(x);a=0;b=0x4000
    while b-a>1:
        m=(a+b)//2
        if dec(m)*d<=w:a=m
        else:b=m
    h=(dec(a)+dec(b))*d
    return (32768 if x<0 else 0) + a + int(2*w>h or (2*w==h and (a&1)))
def square(lo,hi):return (0 if lo<=0<=hi else min(lo*lo,hi*hi),max(lo*lo,hi*hi))

def group(sites,u,v):
    proj=defaultdict(lambda:[0]*5)
    for (x,y),row in sites.items():
        p=proj[u*x+v*y]
        for i,a in enumerate(row):p[i]+=a
    return dict(proj)
def order(proj,j,t):
    # Ordinary moments equal logarithmic derivatives at 1. At first nonzero d,
    # M_d = (-1)^d d! Q(1) for P(T)=(1-T)^d Q(T). A nonzero coefficient
    # vector with p distinct scores has a nonzero moment before degree p.
    r={s:(b[j+1]<<11)-t*b[0] for s,b in proj.items()}
    if not any(r.values()):return 0
    for d in range(len(r)):
        total=sum(r.values())
        if total:
            require(d>=1,'centered residual')
            return d*sg(total)*(-1)**d
        for s in r:r[s]*=s
    raise ArithmeticError('nonzero projection has no order')
def _recompute(proj,j,u,v):
    require(type(j)is int and 0<=j<4,'lane')
    require(type(u)is type(v)is int and u>=0 and (u or v>0) and 1<=u+abs(v)<=16 and gcd(u,v)==1,'canonical ray')
    t=sum(b[j+1]for b in proj.values())
    exp=(abs(t)&-abs(t)).bit_length()-1 if t else 0
    odd=t>>exp
    h=order(proj,j,t)
    steps=[]
    values={}
    for sense in (1,-1):
        last=sg(h)
        for p in range(1,16//(u+abs(v))+1):
            k=p*sense
            lo,hi=interval({s*k:(b[j+1]<<11)-t*b[0] for s,b in proj.items()})
            require(sg(lo)==sg(hi),'undecided radius')
            si=sg(lo)
            require(bool(h)==bool(si),'identity')
            values[k]=si
            side=si*(-1 if k>0 and h%2 else 1)
            if side!=last:steps.append(k)
            last=side
    return dict(total=t,odd=odd,exp=exp,signed_order=h,cuts=tuple(steps),signs=values)
def recompute(raw,j,u,v):
    """From an unmodified 20,480-byte wire. All nonzero radii, no cap on changes."""
    return _recompute(group(wire(raw),u,v),j,u,v)
def _verify(proj,term):
    require(len(term)>=6 and all(type(x)is int for x in term),'term')
    j,odd,exp,u,v,h,*cuts=term
    require(odd==exp==0 or 257<=abs(odd)<=511 and odd%2 and 0<=exp<=9,'midpoint code')
    result=_recompute(proj,j,u,v)
    require((odd,exp)==(result['odd'],result['exp']),'wrong center')
    require(h==result['signed_order'],'wrong signed order')
    while cuts and not cuts[-1]:cuts.pop()
    require(tuple(cuts)==result['cuts'],'wrong transition')
    return result
def verify_claims(raw,claims):
    """Verify (lane,odd,exp,u,v,signed_order,*cuts). Return one reference dict per claim."""
    sites=wire(raw)
    results=[]
    seen=set()
    for term in claims:
        require(len(term)>=6 and all(type(x)is int for x in term),'term')
        j,_,_,u,v,_=term[:6]
        require((j,u,v)not in seen,'duplicate')
        seen.add((j,u,v))
        results.append(_verify(group(sites,u,v),term))
    return results
def relation(proj,term):
    require(len(term)==8 and (not term[5]or abs(term[5])>=2),'Meridian order or shape')
    return _verify(proj,term)['signs']

def check_refine(s,term,vals):
    # Probe all contact sides synthetically. Only one lane is exposed.
    j,odd,exp,u,v,h,g,l=term
    units=odd<<(exp+115)
    peak=0
    for k,side in vals.items():
        expected=nearest(4*units+side,4)
        for f in (105,348,532):
            for e in (-2,-1,0,1,2):
                m=reader.Meter(600)
                xs=[0]*4;xs[j]=(units<<f)+e
                words,mask,fix=reader.refine(m.op,s.packet,u*k,v*k,f,xs,[65535]*4,1<<j)
                peak=max(peak,m.credits)
                if abs(e)<2:
                    require(words[j]==expected and not mask and len(fix)==1,'side to word')
                else:require(mask==1<<j and words[j]==65535 and not fix,'contact range')
    return peak

def identity(proj,z):
    # A zero polynomial proves an exact threshold without exponential enclosures.
    coeff=Counter()
    for p,b in proj.items():
        for q,c in proj.items():
            for j,w in enumerate(z,1):
                coeff[p+q]+=(SCALE*SCALE*b[j]*c[j]-100*(SCALE*b[j]-w*b[0])*(SCALE*c[j]-w*c[0]))
    return not any(coeff.values())

def truth(proj,answer):
    box=[interval({s:b[i]for s,b in proj.items()}) for i in range(5)]
    A,B=box[0];require(A>0,'positive denominator')
    exact=[]
    for j,(a,b)in enumerate(box[1:],1):
        n=sum(v[j]for v in proj.values())
        if all(v[j]*2048==v[0]*n for v in proj.values()):w=nearest(SCALE*n,2048)
        else:
            possibilities={nearest(SCALE*t,c)for t in (a,b)for c in (A,B)}
            require(len(possibilities)==1,'rounding ambiguous')
            w=possibilities.pop()
        exact.append(w)
    ws=tuple(answer['words']);r=answer['decision']
    require(r in ('YES','HOLD','IMPOSSIBLE') and len(ws)==(4 if r=='YES'else 0),'payload')
    def test(words):
        z=list(map(dec,words))
        low=high=0
        for (lo,hi),v in zip(box[1:],z,strict=True):
            a,b=SCALE*lo,SCALE*hi
            x,y=square(a,b)
            e,f=square(a-max(v*A,v*B),b-min(v*A,v*B))
            low+=x-100*f;high+=y-100*e
        if low>=0:return True
        if high<0:return False
        require(identity(proj,z),'gate undecided')
        return True
    possible=test(exact)
    if r=='YES':
        require(possible and (tuple(exact)==ws or test(ws)),'false delivery')
        mismatch=sum(1<<i for i,w in enumerate(ws)if w!=exact[i])
        require(not (mismatch&~answer['uncertain']),'unreported discrepancy')
    if r=='IMPOSSIBLE':require(not possible,'false impossibility')
    return exact,possible

def review(uid,raw):
    sites=wire(raw)
    s=reader.ck.make(raw)
    if not s:
        require(len(sites)>1024,'unexplained capacity')
        return dict(id=uid,raw=digest(raw),status='capacity'),Counter(capacity=1)
    ev,notes=reader.witness.prepare(s)
    data=packet(ev.seal,sites)
    require(ev.seal.raw==digest(raw) and data==list(ev.proofs),'packet copy')
    require(ev.width<=1023 and ev.mult<=511 and ev.fee<=1400000,'limits')
    counts=Counter(active=1,terms=len(data))
    peak=0;seen=set()
    checks=[]
    for t in data:
        j,odd,exp,u,v,h,a,b=t
        proj=group(sites,u,v)
        vals=relation(proj,t)
        counts['identity' if not h else 'two'if b else 'one'if a else 'uniform']+=1
        counts['midpoint' if odd else 'zero']+=1
        counts['lane_radii']+=len(vals)
        peak=max(peak,check_refine(ev.seal,t,vals))
        for k in vals:
            q=(k*u,k*v)
            if q in seen:continue
            seen.add(q)
            answer=reader.compact_call(ev.seal,*q)
            require(answer['credits']<=24576 and answer['width']<=1023 and answer['mult']<=511 and answer['visits']<=15,'query limits')
            target,possible=truth({k*s:p for s,p in proj.items()},answer)
            counts['query_radii']+=1
            counts['direct']+=bool(answer.get('direct'))
            require(answer['credits']<=answer['reserve']<=24576,'envelope')
            counts['feasible']+=possible
            counts[answer['decision']]+=1
            counts['uncertain']+=bool(answer['uncertain'])
            counts['repaired_lanes']+=len(answer['fixes'])
            counts['altered_lanes']+=sum(x[1]!=x[2]for x in answer['fixes'])
            if answer['decision']=='YES':counts['different']+=tuple(target)!=tuple(answer['words'])
            checks.append([q,target,possible,answer['decision'],answer['words'],answer['uncertain'],answer['credits']])
    # Verify every reported proportional reuse separately from order and sign.
    for j,u,v,label,peer in notes:
        if label!='copy':continue
        t=sum(row[j+1]for row in sites.values())
        b=sum(row[peer+1]for row in sites.values())
        pairs=[(row[j+1]*2048-t*row[0],row[peer+1]*2048-b*row[0])for row in sites.values()]
        a,c=next(pair for pair in pairs if pair!=(0,0))
        require(a*c and all(y*a==x*c for x,y in pairs),'non-proportional reuse')
        counts['copied']+=1;counts['opposite']+=a*c<0
    return dict(id=uid,raw=s.raw,status=ev.status,packet=ev.seal.digest,claims=data,proofs=notes,
        checks_sha256=digest(canonical(checks)),peak_single_refine=peak,statistics=dict(counts)),counts

def batch(path):
    receipt=json.loads((path/'receipt.json').read_bytes())
    for name in ('wires.xz','streams.jsonl','ledger.jsonl.xz'):
        require(digest((path/name).read_bytes())==receipt['files'][name],'source file')
    total=Counter();proofs=[]
    with lzma.open(path/'wires.xz','rb')as f:
        with (path/'streams.jsonl').open()as index:
            for m in map(json.loads,index):
                raw=f.read(20480)
                require(digest(raw)==m['raw'],'wire identity')
                record,c=review(m['id'],raw)
                total.update(c);proofs.append(record)
        require(not f.read(),'wire tail')
    require(len(proofs)==receipt['streams'] and len({p['id']for p in proofs})==len(proofs),'stream count')
    return dict(source=receipt['files'],statistics=dict(total),streams=proofs)
def source():
    return {str(p.relative_to(ROOT)):digest(p.read_bytes())for p in [
        Path(reader.__file__),Path(reader.witness.__file__),Path(__file__).resolve()]}
if __name__=='__main__':
    require(len(sys.argv)>1,'supply graded record paths')
    before=source()
    batches=[batch(Path(p))for p in sys.argv[1:]]
    require(before==source(),'source changed')
    print(json.dumps(dict(files=before,degree=DEGREE,precision=PREC,batches=batches),indent=2,sort_keys=True))
