"""Independent synthetic tests of packing, normalization, proposals and tariff."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from math import comb,gcd
import os
from pathlib import Path
from runpy import run_path
from statistics import median
import sys
import time

HERE=Path(__file__).resolve().parent
HOME=HERE.parent
original_path=sys.path.copy()
B=run_path(str(HERE/"bench.py"))
A=B["A"]
T=run_path(str(HOME/"plane_truth"/"oracle.py"))
G=run_path(str(HOME/"plane_math"/"audit.py"))
CLOSE=run_path(str(HERE/"close.py"))
BOUND=run_path(str(HERE/"bounds.py"))
S=1<<344
U=1<<133
PRICE=G["TARIFF"]
QUERIES=tuple((a,b) for a in range(-16,17) for b in range(-16,17) if 0<abs(a)+abs(b)<=16)
C=Counter()
observed=Counter()
results=Counter()
digest=sha256()
timings=[]


def need(label,ok,detail=None):
    if not ok:
        raise RuntimeError((label,detail))
    C[label]+=1


def reject(fn,*args):
    try:
        fn(*args)
    except ValueError:
        C["malformed"]+=1
        return
    raise RuntimeError("malformed input was accepted")


def price(counter):
    return sum(v*PRICE[k] for k,v in counter.items())


def check_rom(buf):
    need("private_import",original_path==sys.path)
    need("ROM_size",len(buf)==69649)
    labels=[]
    for a,b in QUERIES:
        g=gcd(a,b)
        if a<0 or (a==0 and b<0):
            g=-g
        labels.append((a//g,b//g))
    rays=sorted(set(labels))
    i=0
    for x,y in product(range(-16,17),repeat=2):
        j=5676+2*((x+16)*33+y+16)
        if (x,y) in QUERIES:
            need("ROM_address",tuple(buf[j:j+2])==(1+i//18,i%18))
            k=7854+2*i
            need("ROM_plan",tuple(buf[k:k+2])==(y+16,rays.index(labels[i])))
            i+=1
        else:
            need("ROM_unused",buf[j:j+2]==bytes(2))
    need("ROM_padding",i==544 and len(rays)==160 and not any(buf[8942:]))
    return BOUND["check_rom"](buf)


def q688(rows,q,weights):
    # Direct contraction without bucketed grouping.
    a,b=q
    d=n0=n1=n2=n3=0
    for x,y,u,v,w,z in rows:
        p=weights[2048+a*x]*weights[2048+b*y]
        d+=p
        n0+=p*u
        n1+=p*v
        n2+=p*w
        n3+=p*z
    return d//S,(n0//S,n1//S,n2//S,n3//S)


def encode_independent(d,n,mask):
    # Scan possible exponents in descending order. Round with divmod and
    # an explicit tie test, independent of the producer's shift strategy.
    largest=max(map(abs,n))
    for e in range(187,51,-1):
        if largest*(1<<e)*2 < 128*d*((1<<54)-1):
            break
    else:
        raise ArithmeticError("no legal exponent")
    digits=[]
    for j,x in enumerate(n):
        k,r=divmod(x*(1<<e),128*d)
        rounded=k+int(2*r>=128*d)
        code=rounded+(1<<53)
        need("normalization_range",0<code<(1<<54))
        digits.append(0 if (mask>>j)&1 else code)
    packed=sum(z<<(54*j) for j,z in enumerate(digits))
    return packed,e


def direct_intervals(packed,e):
    box=[]
    for j in range(4):
        code=(packed>>(54*j))% (1<<54)
        if code==0:
            box.append((0,0))
        else:
            twice=code*2-(1<<54)
            box.append(((twice-1)*(1<<31)-1,(twice+1)*(1<<31)+1))
    return 1<<(e+32),box


def lift_cost(C,w):
    n=int((w&32767)>=128)
    C.update(BitAnd=1+n,Compare=3,Add=n,Sub=n,RShift=n,LShift=n,USub=int(w>=32768))


def gate(scale,box):
    # Reuse a separate bisect over exact BF16 grid points. Test the original
    # 10% condition directly at all 16 independent endpoints.
    active=sum(t!=(0,0)for t in box)
    cost=Counter(rom=1,Add=1+active,LShift=1+active,Sub=2*active,
                 BitAnd=4,RShift=4,Compare=4)
    words=[]
    for l,h in box:
        w=G["_proposal"](64*l,64*h,scale,cost)
        words.append(w)
        # The frozen proposal routine uses a product for 2^126. This
        # normalized implementation uses a shift by 132 instead.
        cost["Mult"]-=1
        cost["LShift"]+=1
        lift_cost(cost,w)
        cost.update(Mult=7,LShift=2,Sub=4,Add=1,max=1)
    cost.update(Compare=1)
    delivered=tuple(G["_unit"](w) for w in words)
    diff=[100*sum((k*U-scale*z)**2 for k,z in zip(corner,delivered))-
          sum((k*U)**2 for k in corner) for corner in product(*box)]
    return tuple(words),max(diff)<=0,cost


def exclusion(scale,box,words,cost):
    cost.update(Compare=1)
    if not any(t!=(0,0) for t in box):
        return False,False
    lower=upper=0
    small=True
    for (l,h),w in zip(box,words):
        z=G["_unit"](w)
        dist=abs((l+h)*U-2*scale*z)
        floor=max(0,dist-(h-l)*U)
        ceil=2*U*max(abs(l),abs(h))
        lower+=floor**2
        upper+=ceil**2
        small=small and ceil<=scale
        lift_cost(cost,w)
        cost.update(abs=3,max=2,LShift=4,Compare=1,Add=2,Sub=4,Mult=4)
    cost.update(Compare=1)
    return small,100*lower>upper


def check(rows,tree,buf,q,weights):
    i=QUERIES.index(q)
    j=i//18*512+i%18*28
    packed=int.from_bytes(tree[j:j+27],"little")
    e=tree[j+27]
    d,n=q688(rows,q,weights)
    true=T["reference"](rows,q)
    mask=sum(1<<k for k in range(4) if true.contains_y_at(k,0,0))
    need("record_exact",(packed,e)==encode_independent(d,n,mask),q)
    scale,box=direct_intervals(packed,e)
    ev=B["read"](tree,buf,q)
    rec,=ev["trace"]
    need("normalized_contract",rec["contract"]==ev["contract"]=="normalized_y" and
         rec["scale"]==scale and rec["box"]==rec["y_box"]==box,q)
    lo,hi=zip(*box)
    need("true_containment",true.contains_y(lo,hi,scale),q)
    need("exact_zero_witness",mask==sum(1<<k for k,t in enumerate(box) if t==(0,0)),q)
    words,ok,cost=gate(scale,box)
    need("gate",words==rec["words"] and rec["ok"] is ok,q)
    need("positive_tariff",rec["cost"]==price(cost)<=323,(ev["units"],cost))
    if ok:
        need("true_delivery",ev["outcome"]==ev["status"]=="YES" and
             ev["words"]==words and true.check(words)[0]=="PASS" and
             true.feasibility=="POSSIBLE" and ev["negative"] is None,q)
    else:
        tiny,strict=exclusion(scale,box,words,cost)
        neg=ev["negative"]
        need("negative_logic",neg["nonzero"] and neg["tiny"]==tiny and
             neg["strict"]==strict and neg["impossible"]==(tiny or strict) and
             ev["status"]=="HOLD" and not ev["words"],q)
        if tiny or strict:
            need("true_exclusion",ev["outcome"]=="IMPOSSIBLE" and true.feasibility=="IMPOSSIBLE",q)
        else:
            need("uncertain",ev["outcome"]=="HOLD",q)
    need("query_tariff",ev["credits"]==price(cost)<=461 and cost==Counter(ev["units"]),
         (q,ev["units"],dict(cost)))
    need("traffic",ev["visits"]==[1+i//18] and ev["attempts"]==1 and not ev["opens"] and
         ev["rom_bytes"]==2 and ev["denied"] is None,q)
    need("width",ev["peak"]<=448 and ev["mult"]<=223 and ev["units"]["wide"]==0,q)
    for key in ("mult","peak","credits"):
        observed[key]=max(observed[key],ev[key])
    observed["vote"]=max(observed["vote"],rec["cost"])
    results[ev["outcome"]]+=1
    digest.update(json.dumps(ev,sort_keys=True,separators=(",",":")).encode())
    return ev,true


def setup(label,rows,buf,original=False):
    wall,cpu=time.monotonic(),time.process_time()
    tree,s=(A if original else B)["build"](rows,buf)
    elapsed,duration=time.process_time()-cpu,time.monotonic()-wall
    timings.append(dict(label=label,original=original,cpu_seconds=round(elapsed,6),
        wall_seconds=round(duration,6),credits=s["credits"],sha256=sha256(tree).hexdigest()))
    need("store_size",len(tree)==15872)
    for slot in range(31):
        end=slot*512+28*min(18,544-slot*18)
        need("padding",not any(tree[end:(slot+1)*512]))
    need("setup_price",s["credits"]==price(s["units"]))
    frozen=9010910+26632*s["projected_witness_passes"]+s["projected_witness_queries"]
    if original:
        need("old_price",s["credits"]==frozen)
    else:
        n=544
        u=s["normalization_units"]
        need("normalization_rate",u["Sub"]>=5*n and u["Sub"]<=6*n)
        predicted=Counter(Add=13*n,Sub=u["Sub"],LShift=15*n,abs=4*n,bit_length=2*n,
                          max=3*n,min=n,FloorDiv=4*n,BitAnd=4*n,Compare=n)
        need("normalization_tariff",Counter(u)==predicted and
             80*n<=s["normalization_credits"]==price(u)<=81*n)
        need("shared_setup",s["all544_credits"]==frozen and
             s["credits"]==frozen-20*n+price(u)==s["all544_plus_normalization"]-20*n
             and s["normalization_peak"]<=416)
    return tree,s


def normalize_frontiers(buf):
    f=B["Meter"](1<<32,buf).fn
    found=set()
    for d in (2048*S//55-3328001,2048*S,2048*55*S+3328001):
        for e in range(53,188):
            t=d*((1<<54)-1)//(1<<(e-6))
            for dx in (-1,0,1):
                n=(t+dx,-t-dx,0,1)
                value=f.normalize(d,n,4)
                need("exponent_transition",value==encode_independent(d,n,4))
                found.add(value[1])
                scale,box=direct_intervals(*value)
                for j in (0,1,3):
                    l,h=box[j]
                    for p,q in product((n[j]-425984001,n[j]+425984001),(d-3328001,d+3328001)):
                        need("directed_extremes",128*l*q<=p*scale<=128*h*q)
    need("all_exponents",found==set(range(52,188)))


def grid(buf,full):
    f=B["Meter"](1<<32,buf).fn
    units=G["GRID"]
    for sign in (1,-1):
        for k in range(0,len(units)-1,1 if full else 127):
            u,v=units[k:k+2]
            expected=k+(k&1)
            if sign<0 and expected:
                expected+=32768
            need("BF16_half_even",f.nearest(sign*(u+v),2)==expected,k)
        for offset in (-1,0,1):
            factor=10**12
            x=sign*(10*factor+offset)
            scale=11*U*factor
            box=[(x,x)]+[(0,0)]*3
            words,ok=f.vote_y(scale,box)
            tiny,strict=f.exclude_y(scale,box,words,True)
            need("inclusive_threshold",ok==(offset>=0) and not tiny and strict==(offset<0)
                 and words==(1 if sign>0 else 32769,0,0,0),offset)
        for center in (1,2,3):
            scale=4*U
            box=[(sign*center,sign*center)]+[(0,0)]*3
            words,ok=f.vote_y(scale,box)
            tiny,strict=f.exclude_y(scale,box,words,True)
            need("tiny_threshold",not ok and tiny==(center<=2) and strict)
    z=[(0,0)]*4
    need("true_zero",f.vote_y(1,z)==((0,)*4,True) and
         f.exclude_y(1,z,(0,)*4,False)==(False,False))


def dense():
    # Deterministic modular coordinates cover all tick values. No random state.
    rows=[]
    for i in range(2048):
        x=i%257-128
        y=(i*i+17*i+31*(i//257))%257-128
        vals=((x*x+13*y+7*i)%257-128,(3*x*y+47*i*i)%257-128,
              (x*y*y+3*x+31*i)%257-128,(x*x*x-11*y+19*i)%257-128)
        rows.append((x,y,*vals))
    need("distinct_dense_keys",len(set(row[:2] for row in rows))==2048)
    return tuple(rows)


def deep():
    # Product of (1-X^j), j=1..12, repeated three times. At q=(1,0)
    # the nonzero value rounds to center zero even at maximal exponent.
    p=[1]
    for _ in range(3):
        for j in range(1,13):
            p=[a-b for a,b in zip(p+[0]*j,[0]*j+p)]
    rows=[]
    for i,c in enumerate(p):
        while c:
            v=max(-128,min(c,128))
            rows.append((i-117,i-117,v,-v,v,v))
            c-=v
    return rows+[(0,0,0,0,0,0)]*(2048-len(rows))


def examples():
    yield "empty",[(0,0,0,0,0,0)]*2048
    yield "repeated",[(1,1,128,-128,128,-128),(1,1,-128,128,-128,128)]*1024
    yield "projection",[(0,0,1,2,-3,4),(5,7,-1,-2,3,-4)]*1024
    yield "partial",[(0,0,1,2,-3,4),(5,7,-1,2,3,-4)]*1024
    yield "extreme",[(128,-128,-128,128,-128,128)]*2048
    yield "nontrivial",[(3,-11,-71,32,-4,1)]*1327+[(5,7,90,-20,1,2)]*721
    for order,k in ((13,1),(13,2),(13,4),(17,1)):
        rows=CLOSE["F"]["difference"](order,k)
        yield f"diff{order}_{k}",rows+[(0,0,0,0,0,0)]*(2048-len(rows))
    yield "deep",deep()


def budgets(tree,buf,q,ev,all_caps):
    t=ev["credits"]
    caps=range(t) if all_caps else sorted({0,1,3,4,10,ev["trace"][0]["cost"]-1,t-1})
    for c in caps:
        e=B["read"](tree,buf,q,c)
        need("budget_denial",e["reason"]=="budget" and e["status"]=="HOLD" and
             e["outcome"]=="HOLD" and e["denied"] and not e["words"] and
             price(e["units"])==e["credits"]<=c and e["visits"]==([] if c<4 else ev["visits"]),c)
    need("budget_exact",B["read"](tree,buf,q,t)==ev)


def special(buf,weights,full):
    raw=[(0,0,0,0,0,0)]*2048
    reject(B["build"],raw[:-1],buf)
    reject(B["build"],raw[:-1]+[(0,129,0,0,0,0)],buf)
    reject(B["build"],raw[:-1]+[(True,0,0,0,0,0)],buf)
    reject(B["build"],raw,buf[1:])
    reject(B["build"],raw,buf[:-1]+bytes([1]))
    for q in ((0,0),(9,8),(True,0),[1,0]):
        reject(B["read"],bytes(15872),buf,q)
    for c in (-1,24577,False):
        reject(B["read"],bytes(15872),buf,(1,0),c)
    reject(B["read"],bytes(15871),buf,(1,0))
    reject(B["read"],bytes(15872),buf,(1,0))
    for name,rows in examples():
        tree,s=setup(name,rows,buf)
        for q in ((-16,0),(16,0),(0,16),(0,-16),(7,-5),(-7,5),(1,0),(-1,0),(1,1),(1,-1),(9,-7)):
            ev,t=check(rows,tree,buf,q,weights)
            if q==(1,0):
                budgets(tree,buf,q,ev,False)
            if name=="deep":
                box=ev["trace"][0]["box"]
                if q==(1,0):
                    need("rounded_zero_nonzero",all(l<0<h and l+h==0 for l,h in box) and
                         ev["reason"]=="tiny" and t.feasibility=="IMPOSSIBLE")
                if q==(1,-1):
                    need("projected_zero",box==[(0,0)]*4 and ev["words"]==(0,0,0,0))
    for name,rows in CLOSE["controls"]():
        tree,s=setup("eta"+name,rows,buf)
        ev,t=check(rows,tree,buf,(1,0),weights)
        budgets(tree,buf,(1,0),ev,full and name in ("0","1e-13","below"))
        if name in ("above","below"):
            need("paired_hold",ev["outcome"]=="HOLD")
        else:
            need("resolved",ev["outcome"]==("YES" if t.feasibility=="POSSIBLE" else "IMPOSSIBLE"))


def sources():
    paths=[*B["PINS"],"atlas_refine/bench.py","atlas_refine/controls.py","atlas_refine/close.py",
           "atlas_refine/bounds.py","atlas/boundary.py","plane_truth/oracle.py",
           "referee/truth.py","plane_math/audit.py"]
    return {p:sha256((HOME/p).read_bytes()).hexdigest() for p in paths}


def run():
    full=sys.argv[1:]==["--full"]
    if sys.argv[1:] and not full:
        raise SystemExit("usage: controls.py [--full]")
    start,cpu=time.monotonic(),time.process_time()
    pins=sources()
    begin=time.process_time()
    buf=B["make"]()
    setup_cpu=time.process_time()-begin
    weights=check_rom(buf)
    normalize_frontiers(buf)
    grid(buf,full)
    rows=dense()
    tr,s=setup("dense",rows,buf)
    other,old=setup("dense",rows,buf,True)
    need("frozen_estimate",s["all544_credits"]==old["credits"])
    for label,trial in (("reversed",rows[::-1]),("repeat",rows)):
        for frozen in (True,False):
            actual=setup(label,trial,buf,frozen)
            need("permutation",actual==((other,old) if frozen else (tr,s)))
    medians={str(frozen):median(t["cpu_seconds"] for t in timings if t["original"]==frozen)
             for frozen in (True,False)}
    old_counts=Counter()
    old_peak=0
    for i,q in enumerate(QUERIES):
        if full or i%16==0:
            ev,t=check(rows,tr,buf,q,weights)
            rec=A["read"](other,buf,q)
            need("baseline",rec["outcome"]=="YES" and t.check(rec["words"])[0]=="PASS",q)
            old_counts[rec["outcome"]]+=1
            old_peak=max(old_peak,rec["credits"])
        if i%128==0:
            print("dense",i,file=sys.stderr,flush=True)
    special(buf,weights,full)
    need("isolation",pins==sources() and sys.path==original_path)
    print(json.dumps(dict(result="PASS",full=full,checks=dict(C),check_count=sum(C.values()),
          query_count=sum(results.values()),observed=dict(observed),outcomes=dict(results),
          ordered_event_sha256=digest.hexdigest(),source_sha256=pins,rom_sha256=sha256(buf).hexdigest(),
          setup_timings=timings,make_cpu_seconds=round(setup_cpu,6),dense_setup=s,
          dense_median_cpu_seconds=medians["False"],frozen_median_cpu_seconds=medians["True"],
          frozen_dense_outcomes=dict(old_counts),frozen_dense_peak_credits=old_peak,
          runtime=dict(cpu_seconds=round(time.process_time()-cpu,6),wall_seconds=round(time.monotonic()-start,6),
              python=sys.version,linux=os.uname().release,machine=os.uname().machine,
              cpu_affinity=sorted(os.sched_getaffinity(0)),optimize=sys.flags.optimize,
              isolated=sys.flags.isolated,no_site=sys.flags.no_site)),indent=2,sort_keys=True))


if __name__=="__main__":
    run()
