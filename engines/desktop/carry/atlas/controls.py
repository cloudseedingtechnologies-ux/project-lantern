"""Independent record, truth, gate and tariff checks for synthetic Atlas inputs."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from math import gcd
import os
from pathlib import Path
from random import Random
from runpy import run_path
from statistics import median
import sys
import time

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
before = sys.path.copy()
B = run_path(str(HERE/"bench.py"))
T = run_path(str(HOME/"plane_truth"/"oracle.py"))
G = run_path(str(HOME/"plane_math"/"audit.py"))
FIX = run_path(str(HERE/"boundary.py"))
S = 1<<344
QUERIES = tuple((x,y) for x in range(-16,17) for y in range(-16,17)
                if 1<=abs(x)+abs(y)<=16)
checks = Counter()
outcomes = Counter()
high = Counter()
digest = sha256()
timings = []


def need(label,ok,detail=None):
    if not ok:
        raise RuntimeError((label,detail))
    checks[label] += 1


def bad(fn,*args):
    try:
        fn(*args)
    except ValueError:
        checks["malformed"] += 1
        return
    raise RuntimeError("malformed input accepted")


def decode(data):
    return int.from_bytes(data,"little")


def rom(buf):
    need("private_import", before==sys.path)
    need("ROM_size",len(buf)==69649)
    pieces = [decode(buf[i:i+44]) for i in range(0,5676,44)]
    for h,value in zip([i*64 for i in range(-32,33)]+list(range(64)),pieces):
        lo,hi = T["_weight"](h,384)
        need("ROM_floor",lo>>40==hi>>40==value,h)
    weights = []
    for h in range(-2048,2049):
        x,y = divmod(h,64)
        w = (pieces[x+32]*pieces[y+65])//S+29
        lo,hi = T["_weight"](h,384)
        need("split_error", (w-29)<<40 <= lo <= hi <= (w+29)<<40,h)
        weights.append(w)
    labels = []
    for x,y in QUERIES:
        f = gcd(abs(x),abs(y))
        if x<0 or x==0 and y<0:
            f = -f
        labels.append((x//f,y//f))
    rays = sorted(set(labels))
    i=0
    for x in range(-16,17):
        for y in range(-16,17):
            at=5676+2*((x+16)*33+y+16)
            loc = tuple(buf[at:at+2])
            if (x,y) not in QUERIES:
                need("unused_address",loc==(0,0))
                continue
            need("address",loc==(1+i//18,i%18))
            off=7854+2*i
            need("schedule",tuple(buf[off:off+2])==(y+16,rays.index(labels[i])))
            i+=1
    need("unused_ROM",not any(buf[8942:]) and i==544 and len(rays)==160)
    return tuple(weights)


def expected_fields(rows,q,weights):
    # A direct 2,048-row Q688 computation. The producer takes two
    # separable passes and shifts only after the second contraction.
    a,b = q
    d = c0 = c1 = c2 = c3 = 0
    for x,y,v0,v1,v2,v3 in rows:
        w = weights[2048+x*a] * weights[2048+y*b]
        d += w
        c0 += w*v0
        c1 += w*v1
        c2 += w*v2
        c3 += w*v3
    return d//S,tuple(c//S for c in (c0,c1,c2,c3))


def check_entry(rows,q,weights,tree,buf,full):
    i=QUERIES.index(q)
    at=(i//18)*512+(i%18)*28
    n=decode(tree[at:at+28])
    dm = n & ((1<<40)-1)
    coefficients = tuple(((n>>(40*k))+(1<<39))%(1<<40)-(1<<39) for k in range(1,5))
    nb = (n>>200)&65535
    zmask = (n>>216)&15
    db = 310+(n>>220)
    if full:
        mass,c = expected_fields(rows,q,weights)
        need("independent_mass",dm==mass//(1<<db) and db==mass.bit_length()-40,q)
        need("independent_numerator",nb==max(0,max(map(abs,c)).bit_length()-39)
             and coefficients==tuple(x//(1<<nb) for x in c),q)
    true = T["reference"](rows,q)
    mask = sum((1<<j) for j in range(4) if true.contains_y_at(j,0,0))
    need("zero_witness",mask==zmask,q)
    e = B["read"](tree,buf,q)
    action, = e["trace"]
    dl = (dm<<db)-3328001
    dh = ((dm+1)<<db)+3328000
    intervals = [(dl,dh)]
    for j,y in enumerate(coefficients):
        intervals.append((0,0) if (mask>>j)&1 else ((y<<nb)-425984001,((y+1)<<nb)+425984000))
    need("directed_boxes",action["box"]==intervals and action["scale"]==S,q)
    lo,hi = zip(*intervals[1:])
    need("independent_containment",true.contains(dl,dh,lo,hi,S),q)
    words,ok,tariff = G["gate"](intervals)
    need("independent_gate",action["words"]==words and action["ok"] is ok,q)
    active=4-mask.bit_count()
    tariff.update(rom=1,Add=3+2*active,Sub=2+2*active,LShift=6+2*active,BitAnd=4)
    need("gate_cost",action["cost"]==sum(G["TARIFF"][k]*v for k,v in tariff.items()),q)
    if ok:
        need("delivery",e["outcome"]=="YES" and e["words"]==words and
             true.check(words)[0]=="PASS" and true.feasibility=="POSSIBLE",q)
    else:
        impossible = exclusion(intervals,words,mask,tariff)
        need("exclusion",e["outcome"]==("IMPOSSIBLE" if impossible else "HOLD")
             and not e["words"] and e["status"]=="HOLD",q)
        if impossible:
            need("true_impossible", true.feasibility=="IMPOSSIBLE",q)
    need("traffic",e["visits"]==[1+i//18] and not e["opens"] and e["rom_bytes"]==2
         and e["attempts"]==1 and e["denied"] is None,q)
    need("query_tariff",Counter(e["units"])==tariff and
         sum(G["TARIFF"][k]*v for k,v in tariff.items())==e["credits"],q)
    outcomes[e["outcome"]] += 1
    high["credits"]=max(high["credits"],e["credits"])
    high["wide"]=max(high["wide"],tariff["wide"])
    digest.update(json.dumps(e,sort_keys=True,separators=(",",":")).encode("ascii"))
    return e,true


def exclusion(box,words,mask,C):
    # Floor the complete rational lower bound in one operation.
    C.update(Compare=1)
    if mask==15:
        return False
    dl,dh = box[0]
    den,t = dl+dh,dh-dl
    C.update(Add=1,Sub=1)
    totals=[0,0]
    tiny=True
    for (lo,hi),w in zip(box[1:],words):
        u = max(abs(lo),abs(hi))<<127
        tiny = tiny and u<=dl
        center = (lo+hi)<<126
        width = (hi-lo)<<126
        p = abs(center-G["_unit"](w)*den)
        low = max(0,(2*dl*p - t*abs(center))//den-width)
        normal = int((w&32767)>=128)
        C.update(abs=4,max=2,LShift=3+normal,Compare=4,Add=4+normal,Sub=4+normal,
                 Mult=5,USub=2+int(w>=32768),FloorDiv=1,BitAnd=1+normal,RShift=normal)
        v=p+abs(center)
        C["wide"] += int(v.bit_length()+t.bit_length()>511)+2*int((v*t).bit_length()>511)
        for i,x in enumerate((10*low,u)):
            C["wide"] += int(2*x.bit_length()>511)
            C["wide"] += int(max(x*x,totals[i]).bit_length()>511)
            totals[i] += x*x
    if not tiny:
        C.update(Compare=1,wide=int(max(totals).bit_length()>511))
    return tiny or totals[0]>totals[1]


def seal(label,rows,buf):
    t = time.process_time()
    w = time.monotonic()
    tree,s = B["build"](rows,buf)
    cpu,duration = time.process_time()-t,time.monotonic()-w
    need("store_size",len(tree)==15872)
    for slot in range(31):
        used = 28*min(18,544-18*slot)
        need("slot_padding",not any(tree[slot*512+used:(slot+1)*512]),slot)
    need("setup_sum",sum(v*G["TARIFF"][k] for k,v in s["units"].items())==s["credits"])
    need("setup_bounds",s["credits"] == 9010910 + 26632*s["projected_witness_passes"] +
         s["projected_witness_queries"],s)
    timings.append(dict(label=label,cpu_seconds=round(cpu,6),wall_seconds=round(duration,6),
                        credits=s["credits"],witness_passes=s["projected_witness_passes"],
                        tree_sha256=sha256(tree).hexdigest()))
    return tree,s


def budgets(e,tree,buf,q):
    for cap in (0,1,3,4,10,e["trace"][0]["cost"]-1,e["credits"]-1):
        limited=B["read"](tree,buf,q,cap)
        need("budget_rejected",not limited["words"] and limited["reason"]=="budget"
             and limited["credits"]<=cap and limited["denied"] is not None)
    need("budget_exact",B["read"](tree,buf,q,e["credits"])==e)


def baseline(rows,buf):
    # A direct 544-query center-only baseline. Reuse the physical 129-word ROM.
    hi = [decode(buf[t:t+44]) for t in range(0,2860,44)]
    lo = [decode(buf[t:t+44]) for t in range(2860,5676,44)]
    w0,c0 = time.monotonic(),time.process_time()
    direct = []
    for a,b in QUERIES:
        den=s0=s1=s2=s3=0
        for x,y,v0,v1,v2,v3 in rows:
            h=a*x+b*y
            w=((hi[32+(h>>6)]*lo[h&63])>>344)+29
            den+=w
            s0+=w*v0
            s1+=w*v1
            s2+=w*v2
            s3+=w*v3
        direct.append((den,(s0,s1,s2,s3)))
    return direct,dict(cpu_seconds=round(time.process_time()-c0,6),
                       wall_seconds=round(time.monotonic()-w0,6),
                       arithmetic_credits=2048*544*37,row_visits=2048*544,
                       rom_bytes=2048*544*88)


def special(buf,weights):
    raw = [(0,0,0,0,0,0)]*2048
    bad(B["build"],raw[:-1],buf)
    bad(B["build"],raw[:-1]+[(0,129,0,0,0,0)],buf)
    bad(B["build"],raw[:-1]+[(True,0,0,0,0,0)],buf)
    bad(B["build"],raw,buf[1:])
    for q in ((0,0),(9,8),(0,True),[1,2]):
        bad(B["read"],bytes(15872),buf,q)
    cases = {
        "all_zero":raw,
        "opposite_same_key":[(1,1,128,-128,128,-128),(1,1,-128,128,-128,128)]*1024,
        "projected_zero":[(0,0,1,2,-3,4),(5,7,-1,-2,3,-4)]*1024,
        "partial_zero":[(0,0,1,2,-3,4),(5,7,-1,2,3,-4)]*1024,
        "extreme":[(128,-128,-128,128,-128,128)]*2048,
        "variable":[(-14,6,106,8,0,0)]*1280+[(5,7,90,20,0,0)]*512+[(14,-6,90,0,0,0)]*256,
    }
    for order,k in ((13,1),(13,2),(13,4),(17,1)):
        r=FIX["difference"](order,k)
        cases[f"order{order}_{k}"] = r+[(0,0,0,0,0,0)]*(2048-len(r))
    for label,rows in cases.items():
        tree,s=seal(label,rows,buf)
        for q in ((-16,0),(16,0),(0,16),(0,-16),(7,-5),(-7,5),(1,0),(-1,0),(1,1),(9,-7)):
            e,t = check_entry(rows,q,weights,tree,buf,True)
            if q==(1,0):
                budgets(e,tree,buf,q)
    result = []
    for delta in ("-1.001e-6","-1e-10","-1e-13","0","1e-13","1e-10","1.001e-6"):
        rows,actual=FIX["boundary"](delta)
        tree,s=seal("eta"+delta,rows,buf)
        e,t=check_entry(rows,(1,0),weights,tree,buf,True)
        budgets(e,tree,buf,(1,0))
        resolved=t.feasibility
        if abs(Decimal(actual))>=Decimal("1e-6"):
            need("separated",e["outcome"]==("YES" if resolved=="POSSIBLE" else "IMPOSSIBLE"))
        result.append(dict(requested_offset=delta,estimated_offset=actual,oracle=resolved,
                           outcome=e["outcome"],credits=e["credits"]))
    return result


def pins():
    names = ["atlas/"+x+".py" for x in ("bench","kernel","controls","boundary")]
    names += ["plane_truth/oracle.py","plane_math/audit.py","referee/truth.py",*B["PINS"]]
    return {x:sha256((HOME/x).read_bytes()).hexdigest() for x in names}


def run():
    full = sys.argv[1:] == ["--full"]
    if not full and sys.argv[1:]:
        raise SystemExit("usage: controls.py [--full]")
    wall,cpu = time.monotonic(),time.process_time()
    sources = pins()
    t = time.process_time()
    buf = B["make"]()
    rom_time = time.process_time()-t
    weights = rom(buf)
    rng = Random(402731)
    dense = tuple(tuple(rng.randrange(-128,129) for _ in range(6)) for _ in range(2048))
    tree,s = seal("dense",dense,buf)
    repeat,same = seal("repeat",dense,buf)
    need("deterministic", repeat==tree and s==same)
    reverse,other = seal("reverse",dense[::-1],buf)
    need("permutation",reverse==tree and s==other)
    raw_times=[x["cpu_seconds"] for x in timings]
    comp = None
    if full:
        direct,comp=baseline(dense,buf)
    for i,q in enumerate(QUERIES):
        if full or i%16==0:
            e,t = check_entry(dense,q,weights,tree,buf,True)
            if full:
                d,ns=direct[i]
                need("baseline_containment",t.contains(d-59392,d+59392,
                     tuple(x-7602176 for x in ns),tuple(x+7602176 for x in ns),S))
        if i%128==0:
            print("dense",i,file=sys.stderr,flush=True)
    boundary=special(buf,weights)
    need("unchanged_sources",pins()==sources and sys.path==before)
    print(json.dumps(dict(result="PASS",full=full,synthetic_seed=402731,checks=dict(checks),
        total_checks=sum(checks.values()),source_sha256=sources,ordered_event_sha256=digest.hexdigest(),
        outcomes=dict(outcomes),maxima=dict(high),boundary=boundary,seal_timings=timings,
        dense_base_setup=s,dense_median_cpu_seconds=median(raw_times),direct_center_only=comp,
        rom_sha256=sha256(buf).hexdigest(),make_cpu_seconds=round(rom_time,6),
        runtime=dict(cpu_seconds=round(time.process_time()-cpu,6),wall_seconds=round(time.monotonic()-wall,6),
                     python=sys.version,linux=os.uname().release,machine=os.uname().machine,
                     cpu_affinity=sorted(os.sched_getaffinity(0)),optimize=sys.flags.optimize,
                     isolated=sys.flags.isolated,no_site=sys.flags.no_site)),indent=2,sort_keys=True))


if __name__=="__main__":
    run()
