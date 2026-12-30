"""Disposable controls. Never draws a seed or runs an experimental reader."""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from math import factorial
from pathlib import Path
from runpy import run_path
import sys

HERE=Path(__file__).resolve().parent
v=run_path(str(HERE/"verify.py"))
g,gen_sha=v["load_generator"]()
wire=run_path(str(HERE/"wire.py"))
PAD="be3a21709711ca9f2ebd06ea9d5a4dce30d1f8817e2856906d8cd353a17200eb"
SEED=bytes(range(32))


def require(ok,msg):
    if not ok:raise ArithmeticError(msg)


def bad(fn,*args):
    try:fn(*args)
    except ValueError:return
    raise ArithmeticError("accepted malformed input")


def check_basic():
    for seed in ("", "ab"*31, "zk"*32,"a"*64+" ","0x"+"a"*62):
        bad(v["parse"],seed)
    for seed in (bytearray(32),None,bytes(33),bytes(31)):
        bad(lambda arg:next(g["cases"](arg)),seed)
    row=(0,)*6
    rows=(row,)*2048
    for q in ((0,0),(17,0),(1,-16),(1,),[1,0],(True,1),(0,0.5)):
        bad(v["reference"],rows,q)
    for val in ((-129,0,0,0,0,0),(0,0,0,0,0,129),(False,)*6,(1.0,)*6,row[:-1],list(row)):
        bad(v["validate"],(val,)+rows[1:])
    bad(v["validate"],rows[1:])
    bad(v["validate"],rows+(row,))
    packed=wire["encode"](rows)
    for invalid in (packed[:-1],packed+b"!",packed[:-1]+b"!",bytes([255,255])+packed[2:],
                    packed[:6]+b"\x80"+packed[7:],bytearray(packed)):
        bad(wire["decode"],invalid)
    # Nearest-even independently checked at, just below, and just above each midpoint.
    for k in range(0x3f80):
        x=v["units"](k)
        y=v["units"](k+1)
        for sign,mask in ((-1,32768),(1,0)):
            for t,answer in ((-1,k),(0,k+(k&1)),(1,k+1)):
                got=v["nearest"](sign*(2*(x+y)+t),4)
                require(got==(mask+answer,t==0),"bad midpoint")
                require(v["units"](mask+k)==sign*x,"sign decode")
    # x = 10/11, z = 1. Exact equality may be accepted, any smaller x here fails.
    for x in (999,1000,1001):
        got=v["decide"]([(x,x)],1100,1100,[1])
        require(got==("POSSIBLE" if x>=1000 else "IMPOSSIBLE"),"noninclusive gate")
    # Exact equality polynomial control, using a deliberately nonnearest candidate.
    p={0:(11,10,0,0,0),1:(22,20,0,0,0)}
    z=[v["nearest"](1<<126,1)[0],0,0,0]
    require(v["identity"](p,z),"equality identity")
    p[1]=(22,21,0,0,0)
    require(not v["identity"](p,z),"false equality identity")


# Independent direct Taylor enclosure for exp(h/512) on [0,8].
Q=1<<704
M=16
while factorial(M)<=2*Q*8**M:M+=1


@lru_cache(maxsize=4097)
def direct(h):
    if h==0:return Q,Q
    require(1<=h<=4096,"exponent beyond domain")
    a=d=1
    for j in reversed(range(1,M)):
        d*=j*512
        a=d+h*a
    u=a*Q//d
    return u,u+2


def scale(x,m):
    a,b=x
    return (m*a,m*b) if m>=0 else (m*b,m*a)


def add(*terms):
    return tuple(map(sum,zip(*terms,strict=True)))


def mulpos(x,y):
    a,b=x
    c,d=y
    require(0<=a<=b and 0<=c<=d,"nonpositive factor")
    return a*c//Q,-((-b*d)//Q)


def product_contacts():
    # No polynomial expansion, no projected rows, no candidate logic.
    for h in range(4097):
        a,b=direct(h)
        c,d=v["weight"](h,640)
        require(a<=d<<64 and c<<64<=b,"nonoverlapping weights")
    results={}
    for width,(steps,A,B,n,j) in g["FITS"].items():
        w,r=divmod(2048,width)
        d,e=add(*(scale(direct(i),w+int(i<r)) for i in range(width)))
        basis=[(Q,Q)]
        for k in steps:basis.append(mulpos(basis[-1],add(direct(k),(-Q,-Q))))
        def combine(spec):
            return add(*(scale(mulpos(basis[k],direct(h)),m<<126) for k,h,m in spec))
        a=combine(A)
        b=combine(B) if B else (0,0)
        u=combine(((n,j,1),))
        require(0<u[0]<=u[1] and 2*u[1]<d,"perturbation not a signed underflow")
        gaps=[]
        for side in (-1,1):
            x=add(a,scale(u,side))
            if width<512:
                xs=(x,scale(x,-1),u,(0,0))
                z=(1,-1,0,0)
            elif width==1024:
                xs=(x,scale(x,-1),add(b,scale(u,8*side)),scale(u,side))
                k=3 if side<0 else 4
                z=(k,-k,6,0)
            else:
                xs=(x,add(scale(b,-1),scale(u,side)),scale(u,-1),(0,0))
                z=(1,-1,0,0)
            # Verify each nearest cell by strict rational inequalities.
            # Bound the gate residual using -99 x^2 + 200xzD - 100 z^2 D^2.
            lo=hi=0
            for (l,h),k in zip(xs,z,strict=True):
                require(2*l>max((2*k-1)*d,(2*k-1)*e) and
                        2*h<min((2*k+1)*d,(2*k+1)*e),"expected rounding cell failed")
                require((l==h==0) or l*h>0,"unresolved sign")
                t=[min(l*l,h*h),max(l*l,h*h)]
                cross=(200*k*l*d,200*k*l*e,200*k*h*d,200*k*h*e)
                lo+=-99*t[1]+min(cross)-100*k*k*e*e
                hi+=-99*t[0]+max(cross)-100*k*k*d*d
            require((lo>0 if side==1 else hi<0),"unexpected feasibility")
            size=max(abs(lo),abs(hi))
            m=0
            while size*10**(m+1)<d*d:m+=1
            gaps.append(m)
        results[width]=gaps
    return results


def independent(path):
    if path is None:return None
    require(sha256(Path(path).read_bytes()).hexdigest()==PAD,"unrecognized optional oracle")
    return run_path(str(Path(path).resolve()))["reference"]


def pilot(path):
    ref=independent(path)
    out=v["panel"](SEED)
    doc=(v["serial"](out)+"\n").encode()
    data=out["rows"]
    digest=sha256(doc).hexdigest()
    require(digest=="8d99388da8d54379e768456446f13cdd2d2910b53ed8548b69ddeb881aaa131d",
            "pilot digest drift")
    meta={}
    ordered=[]
    ties=zero=negative=positive=0
    counts=(4,4,256,257,256,256,258,258,340,340,380,380,382,484,512,512,558,558,559,559,1536,1536,2048,2048)
    for i,(name,family,rows,qs) in enumerate(g["_cases"](SEED,meta)):
        focus,lanes=meta[family]
        rec=data[64*i:64*(i+1)]
        receipt=wire["identity"](name,rows,qs)
        ordered.append(receipt)
        require(all(r["raw"]==receipt["raw"] for r in rec),"raw identity")
        require(len(set(qs))==64 and qs.index(focus[0])<16 and qs.index(tuple(-a for a in focus[0]))>=48,
                "schedule")
        require(counts[i]==len({w[:2] for w in rows}),"support")
        for q,m in zip(qs,rec,strict=True):
            require(q==(m["a"],m["b"]) and m["name"]==name and m["family"]==family and m["j"]==counts[i],
                    "record identity")
            if ref is not None:
                r=ref(rows,q)
                require(r.feasibility==m["verdict"] and tuple(m["words"])==tuple(r.closest),"oracle disagreement")
            ties+=m["ties"].bit_count()
            zero+=m["zero"].bit_count()
            negative+=m["words"].count(32768)
            positive+=m["words"].count(0)-m["zero"].bit_count()
        if i%2==0:
            prev=(rows,qs,rec)
        else:
            old,oq,prior=prev
            require(qs==oq and rows!=old,"pair identity")
            k=qs.index(focus[0])
            pair=prior[k],rec[k]
            z=[tuple(r["words"][lanes.index(p)] for p in range(4)) for r in pair]
            decision=[r["verdict"] for r in pair]
            def mask(key,j=0):
                return tuple(p for p in range(4) if pair[j][key]&(1<<lanes.index(p)))
            proj=[v["project"](w,focus[0]) for w in (old,rows)]
            if family=="translation":
                for a,b in zip(prior,rec,strict=True):
                    require(all(a[key]==b[key] for key in ("words","ties","zero","verdict")),"translation failed")
                require(mask("ties")== (0,1) and mask("zero")== (2,3),"reference ties")
            elif family=="fan":
                require(sum(a!=b for a,b in zip(old,rows))==1,"fan intervention")
                for q in focus[:-1]:
                    j=qs.index(q)
                    require(prior[j]["zero"]==15 and rec[j]["zero"]==0,"fan zero or moved wire")
            elif family=="mass":
                require(all(a[1:]==proj[1][h][1:] for h,a in proj[0].items()),"changed signed sums")
                require(z[0]==z[1] and decision==["POSSIBLE","IMPOSSIBLE"],"mass flip")
            elif family=="vanish8":
                require(z==[(16128,48898,32768,0),(16129,48898,32768,0)] and mask("ties")==mask("ties",1)==(1,),
                        "double rounding control")
            elif family=="vanish9":
                require(z==[(16020,32768,0,0),(16020,0,32768,0)] and mask("zero")==mask("zero",1)==(3,),
                        "underflow sign control")
            elif family=="transpose":
                for q in focus[:8]:
                    j=qs.index(q)
                    require(prior[j]["zero"]==rec[j]["zero"]==15,"transpose zero")
            elif family=="seam":
                require(tuple(map(len,proj))==(341,342) and sum(a!=b for a,b in zip(old,rows))==1,"seam")
            elif family.startswith("fit"):
                width=int(family[3:])
                require(tuple(map(len,proj))==(width,width) and decision==["IMPOSSIBLE","POSSIBLE"],"contact sign")
                require(all(a[:2]==b[:2] for a,b in zip(old,rows)),"contact site drift")
                target=(1,32769,0 if width<512 else 32768,0)
                expected=[(3,32771,6,32768),(4,32772,6,0)] if width==1024 else [target,target]
                require(z==expected and all(r["ties"]==0 for r in pair),"contact word")
            else:raise ArithmeticError("unknown pair")
    hashes=sha256((v["serial"](dict(format="far-wire-v1",seed=SEED.hex(),generate_sha256=gen_sha,
                                    entries=ordered))+"\n").encode()).hexdigest()
    return dict(ascending_seed=SEED.hex(),stdout_sha256=digest,wire_stdout_sha256=hashes,records=len(data),
                decisions=dict(Counter(r["verdict"] for r in data)),exact_zero_lanes=zero,midpoint_lanes=ties,
                positive_underflows=positive,negative_underflows=negative)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--oracle")
    args=parser.parse_args()
    check_basic()
    result=dict(pilot=pilot(args.oracle),contact_upper_decades=product_contacts(),
                weight_overlap=4097,nearest_midpoint_signed_checks=0x3f80*6,
                generate_sha256=gen_sha,verify_sha256=sha256((HERE/"verify.py").read_bytes()).hexdigest())
    if args.oracle is not None:
        print("Optional oracle agrees on every ordered pilot record (words and verdict).",file=sys.stderr)
    print(v["serial"](result))
