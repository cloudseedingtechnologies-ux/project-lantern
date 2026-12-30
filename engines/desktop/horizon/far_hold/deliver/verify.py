"""Independent physical-target evaluator. Uses only Python standard-library integers."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from re import fullmatch
from struct import pack


def validate(rows):
    if type(rows) not in (tuple,list) or len(rows)!=2048:
        raise ValueError("2048 ordered row tuples required")
    for row in rows:
        if type(row) is not tuple or len(row)!=6 or any(type(t) is not int or abs(t)>128 for t in row):
            raise ValueError("row must have 6 integer ticks in [-128,128]")


def project(rows,query):
    if (type(query) is not tuple or len(query)!=2 or any(type(v) is not int for v in query)
        or not 1<=sum(map(abs,query))<=16):
        raise ValueError("nonzero integer query of L1 norm at most 16 required")
    a,b=query
    result={}
    for x,y,s,t,u,v in rows:
        h=a*x+b*y+2048
        if h not in result:result[h]=[1,s,t,u,v]
        else:
            w=result[h]
            w[0]+=1
            w[1]+=s
            w[2]+=t
            w[3]+=u
            w[4]+=v
    return result


def upward(x,y):
    return -(-x//y)


@lru_cache(maxsize=8)
def base(p):
    """Bound exp(1/512) on the grid 2^-p by a Taylor sum and a tail coupon."""
    s=1<<p
    top=bot=1
    m=0
    while 2*s>=bot*(m+1)*512:
        m+=1
        top=top*(m*512)+1
        bot*=m*512
    t=(top<<p)//bot
    return t,t+2


@lru_cache(maxsize=24582)
def weight(h,p):
    if not 0<=h<=4096:raise ValueError("bad shifted exponent")
    if h==0:return 1<<p,1<<p
    if h==1:return base(p)
    if h&1:
        a,b=weight(h-1,p)
        c,d=base(p)
    else:
        a,b=weight(h//2,p)
        c,d=a,b
    return (a*c)>>p,-((-b*d)>>p)


def nearest(num,den):
    """Return nearest-even BF16 bits and exact midpoint flag. Inputs in units of 2^-133."""
    if den<=0 or abs(num)>(den<<134):raise ValueError("rounding outside certified domain")
    sign=0x8000 if num<0 else 0
    u=abs(num)
    shift=max(0,(u//den).bit_length()-8)
    div=den<<shift
    n,rem=divmod(u,div)
    tie=2*rem==div
    round_up=2*rem>div or (tie and n&1)
    return sign+128*shift+n+int(round_up),tie


def units(word):
    if type(word) is not int or not 0<=word<=65535 or word&0x7fff>0x4000:
        raise ValueError("unexpected word magnitude")
    exponent,sub=divmod(word&0x7fff,128)
    u=sub if exponent==0 else (128+sub)<<(exponent-1)
    return -u if word&0x8000 else u


def sq(x,y):
    if x>y:raise ArithmeticError("inverted interval")
    a=x*x
    b=y*y
    return (0 if x<=0<=y else min(a,b)),max(a,b)


def decide(xs,d,e,words):
    lo=hi=0
    for (x,y),word in zip(xs,words,strict=True):
        z=units(word)
        u,v=sorted((d*z,e*z))
        a,b=sq(x-v,y-u)
        c,f=sq(x,y)
        lo+=100*a-f
        hi+=100*b-c
    return "POSSIBLE" if hi<=0 else "IMPOSSIBLE" if lo>0 else None


def identity(groups,words):
    """Is the polynomial of the gate exactly zero? Used only for unresolved gate ties."""
    out={}
    z=[units(w) for w in words]
    items=[]
    for h,(count,*s) in groups.items():
        x=[v<<126 for v in s]
        err=[10*(a-b*count) for a,b in zip(x,z,strict=True)]
        items.append((h,x,err))
    for h,x,err in items:
        for k,y,f in items:
            dot=sum(u*v-a*b for u,v,a,b in zip(err,f,x,y,strict=True))
            out[h+k]=out.get(h+k,0)+dot
    return not any(out.values())


def evaluate(groups):
    c,*s=next(iter(groups.values()))
    fixed={}
    ties=zero=0
    for i,v in enumerate(s):
        if all(w[i+1]*c==w[0]*v for w in groups.values()):
            fixed[i],tie=nearest(v<<126,c)
            zero|=int(v==0)<<i
            ties|=int(tie)<<i
    if len(fixed)==4:
        words=list(fixed.values())
        verdict=decide([(v<<126,v<<126) for v in s],c,c,words)
        if verdict is None:raise ArithmeticError("exact comparison failed")
        return dict(words=words,ties=ties,zero=zero,verdict=verdict)
    identity_checked=False
    for p in (640,1280,2560,5120):
        lo=[0]*5
        hi=[0]*5
        for h,bucket in groups.items():
            l,r=weight(h,p)
            for i,k in enumerate(bucket):
                lo[i]+=k*(l if k>=0 else r)
                hi[i]+=k*(r if k>=0 else l)
        d,e=lo[0],hi[0]
        if not 0<d<=e:raise ArithmeticError("bad mass")
        xs=[(lo[i]<<126,hi[i]<<126) for i in range(1,5)]
        words=[]
        for i,(x,y) in enumerate(xs):
            if i in fixed:words.append(fixed[i])
            else:
                first=nearest(x,e if x>=0 else d)[0]
                last=nearest(y,d if y>=0 else e)[0]
                if first!=last:break
                words.append(first)
        if len(words)<4:continue
        verdict=decide(xs,d,e,words)
        if verdict is None and not identity_checked:
            if identity(groups,words):verdict="POSSIBLE"
            identity_checked=True
        if verdict:return dict(words=words,ties=ties,zero=zero,verdict=verdict)
    raise ArithmeticError("uncertain after final precision, retain original draw")


def reference(rows,query):
    validate(rows)
    return evaluate(project(rows,query))


def load_generator():
    path=Path(__file__).resolve().with_name("generate.py")
    buf=path.read_bytes()
    scope={"__name__":"_far_hold_generator","__file__":str(path)}
    exec(compile(buf,str(path),"exec"),scope)
    return scope,sha256(buf).hexdigest()


def panel(seed):
    source,digest=load_generator()
    out=[]
    names=set()
    seen=set()
    for name,family,rows,queries in source["cases"](seed):
        validate(rows)
        raw=sha256(b"".join(pack("<6h",*row) for row in rows)).hexdigest()
        j=len({row[:2] for row in rows})
        if (name in names or raw in seen or type(queries) is not tuple or
            len(queries)!=64 or len(set(queries))!=64):
            raise ValueError("duplicate panel or query")
        seen.add(raw)
        names.add(name)
        for q in queries:
            record=evaluate(project(rows,q))
            out.append(dict(name=name,family=family,raw=raw,j=j,a=q[0],b=q[1],**record))
    if len(out)!=24*64:raise ValueError("wrong panel length")
    return dict(format="far-hold-v1",seed=seed.hex(),generate_sha256=digest,rows=out)


def serial(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"))


def parse(s):
    if not fullmatch(r"[0-9A-Fa-f]{64}",s):raise ValueError("64 hex digits required")
    return bytes.fromhex(s)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--seed",type=parse,required=True)
    print(serial(panel(parser.parse_args().seed)))
