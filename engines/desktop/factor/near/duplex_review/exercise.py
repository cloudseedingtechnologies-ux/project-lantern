"""Offline round-trip and geometry controls using physical rows. Never imports a candidate."""
import sys,struct,json
from pathlib import Path
from hashlib import sha256
from functools import cache
from itertools import product
from collections import Counter

sys.path.insert(0,str(Path(__file__).resolve().parent))
import duplex_ref as ref
from fixtures_local import cases
sha=lambda b:sha256(b).hexdigest()
T=1<<656
ROM=ref.table()
KINDS=('Duplex498','Sign498')

@cache
def exp(t):
    # Exact rational polynomial and a geometric bound on the omitted terms.
    n=d=1
    for j in range(192,0,-1):
        d*=512*j
        n=t*n+d
    a=512*193
    u=2*abs(t)**193
    e=(a*n-u)*T//(a*d)
    assert e==(a*n+u)*T//(a*d)==ref.exp656(t)
    return e

@cache
def track(q):
    step=exp(abs(q))
    ws=[T]
    for _ in range(256):
        hi,lo=divmod(ws[-1],1<<328)
        c,d=divmod(step,1<<328)
        w=hi*c+((hi*d+lo*c+((lo*d)>>328))>>328)
        assert w==ws[-1]*step//T
        ws.append(w)
    return tuple(ws if q>0 else reversed(ws))

def sumrow(col,w):
    return sum(a*b for a,b in zip(col,w,strict=True))

def encode(s,d):
    x=abs(s)<<129
    h=0
    while x>=1024*d:
        d*=2
        h+=1
    m,r=divmod(x,d)
    if r and not m%2:m+=1
    return 131072*(s<0)+1024*h+m

def serialize(raw):
    keys,*cols=zip(*struct.iter_unpack('<5h',raw))
    # Compute the structural zero mask rowwise, separately from the fixed reference.
    mask=0
    for i,col in enumerate(cols):
        bykey=Counter()
        for k,x in zip(keys,col):bykey[k]+=x
        if not any(bykey.values()):mask+=1<<i
    a=4-mask.bit_count()
    slots=[]
    lists={-1:[[],[]],1:[[],[]]}
    marks={-1:0,1:0}
    truths={}
    for j in range(16):
        for sign in [-1,1]:
            q=sign*(j+1)
            exact=[exp(k*q) for k in keys]
            truths[q]=[(sumrow(v,exact)<<126,sum(exact)) for v in cols]
            w=[e>>406 for e in exact]
            d=sum(w)
            s=[sumrow(v,w)for v in cols]
            mark=any((abs(x)<<128)>=d for x in s) and all((abs(x)<<122)<d for x in s)
            if mark:
                marks[sign]+=1<<j
                w=[track(q)[k+128] for k in keys]
                d=sum(w)
                s=[sumrow(v,w)for v in cols]
            long=b''.join(((x<<(624 if mark else 228))//d).to_bytes(63,'little',signed=True) for x in s)
            slots.append(bytes([mask,mark])+long+bytes(2))
            if mark:lists[sign][1].append(long)
            else:
                short=0
                for i in range(3,-1,-1):
                    if mask>>i&1:continue
                    short=short*262144+encode(s[i],d)
                lists[sign][0].append(short.to_bytes((18*a+7)//8,'little'))
    roots,extra=[],[]
    for sign in [-1,1]:
        plain,hard=lists[sign]
        header=bytes((mask,len(lists[-1][1])//2))+marks[sign].to_bytes(2,'little')
        roots.append((header+b''.join(plain+hard[:1])).ljust(512,bytes(1)))
        for k in range(1,len(hard),2):
            extra.append(b''.join(hard[k:k+2]).ljust(512,bytes(1)))
    packets=[b''.join(e).ljust(15872,bytes(1))for e in (slots,roots+extra)]
    return packets,truths,mask

def nearest(x,d):
    def number(w):
        j,m=divmod(w,128)
        return m if not j else (128+m)<<(j-1)
    lo,hi=0,0x3f80
    while hi>lo+1:
        m=(lo+hi)//2
        if number(m)*d>abs(x):hi=m
        else:lo=m
    w=min((lo,hi),key=lambda w:(abs(number(w)*d-abs(x)),w%2))
    return (w+32768 if w and x<0 else w),number(w)*(-1 if x<0 else 1)

def audit(box,y):
    c,f,r,m=box
    u=1<<f
    words,z=zip(*(nearest(v,u)for v in c))
    bounds=[]
    true=[]
    for i,(x,(num,d))in enumerate(zip(c,y)):
        rr=0 if m>>i&1 else r
        bounds.append([x-rr,x+rr])
        if rr:
            # The physical mean differs from this independent Q656 ratio by < 2^-516.
            assert (abs(x*d-num*u)<<516)+d*u <= rr*d<<516
            a,b=[nearest((num<<516)+k*d,d<<516) for k in [-1,1]]
            assert a==b
            true.append(a[0])
        else:
            assert x==num==0
            true.append(0)
    ok=all(100*sum((p-z0*u)**2 for p,z0 in zip(point,z))<=sum(p*p for p in point)
           for point in product(*bounds))
    active=[i for i in range(4)if not m>>i&1]
    tiny=all(abs(c[i])+r<=u//2 for i in active)
    lower=sum(max(0,abs(c[i]-z[i]*u)-r)**2 for i in active)
    upper=sum((abs(c[i])+r)**2 for i in active)
    name='YES' if ok else 'IMPOSSIBLE' if tiny or 100*lower>upper else 'HOLD'
    return name,words,tuple(true)

def mutate(p,i,k=1):
    b=bytearray(p)
    b[i]^=k
    return b

def run():
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    for q in range(1,17):
        for k in range(-128,129):exp(q*k)
    stats=Counter()
    pairs=[]
    bad=[]
    rows=[]
    def reject(why,r,p,rom,k):
        try:ref.layout(r,p,rom,k)
        except ValueError as e:bad.append([why,str(e)])
        else:raise ArithmeticError('accepted '+why)
    for name,raw in cases():
        packets,y,mask=serialize(raw)
        a,b=[ref.layout(raw,p,ROM,k)for p,k in zip(packets,KINDS)]
        marked={s:[q for q in sorted(a,key=abs)if q*s>0 and a[q][0][1]==498] for s in [-1,1]}
        for q in a:
            (x,visit),(z,root)=a[q],b[q]
            s=1 if q>0 else -1
            pages=[2 if q>0 else 1]
            if q in marked[s]:
                j=marked[s].index(q)
                assert x==z
                if j:pages.append(3+(len(marked[-1])//2 if s>0 else 0)+(j-1)//2)
            assert visit==[abs(q)] and root==pages and x[3]==z[3]==mask
            outcome,w,t=audit(x,y[q])
            state,v,t2=audit(z,y[q])
            assert (state,t2)==(outcome,t)
            assert state!='HOLD' or q in marked[s]
            stats.update([state])
            stats.update(ordinary=int(q not in marked[s]),marked=int(q in marked[s]),overflow=int(len(root)==2))
            if state=='YES':
                stats.update(changed=int(w!=v),duplex_nonnearest=int(w!=t),sign_nonnearest=int(v!=t))
            if q==1 and name.startswith('mid'):
                assert state=='YES' and w[0]==0x3e80 and v[0]==0x3e81
                assert t[0]==(0x3e81 if name=='mid_0' else 0x3e80)
                pairs.append(dict(name=name,word_duplex=w[0],word_sign=v[0],nearest=t[0]))
        rows.append(dict(name=name,raw=sha(raw),mask=mask,marks=marked,packets=list(map(sha,packets))))
        if name.startswith('asym'):
            assert sorted(map(len,marked.values()))==[1,4]
            for k,p in zip(KINDS,packets):
                reject(k+' truncation',raw,p[:-1],ROM,k)
                reject(k+' extension',raw,p+b'x',ROM,k)
                for i in (0,1,2,3,4,255,511,512,513,515,1024,1276,1535,1536,1788,8191,15871):
                    reject(k+' byte '+str(i),raw,mutate(p,i),ROM,k)
        if name=='mixed_14':
            reject('ordinary unused high bit',raw,mutate(packets[1],6,128),ROM,KINDS[1])
            for i in (0,4095,4096,65279,65280,66607,66608,69410,69648):
                reject('ROM byte '+str(i),raw,packets[0],mutate(ROM,i),KINDS[0])
        if name=='range':
            reject('invalid key',mutate(raw,1,1),packets[0],ROM,KINDS[0])
            reject('invalid length',raw[:-1],packets[1],ROM,KINDS[1])
            reject('swapped packet',raw,packets[1],ROM,KINDS[0])
    assert len(set(x['raw']for x in rows))==len(rows)
    return dict(status='PASS',rom=sha(ROM),records=rows,calls_per_method=stats,midpoint=pairs,rejected=bad)

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
