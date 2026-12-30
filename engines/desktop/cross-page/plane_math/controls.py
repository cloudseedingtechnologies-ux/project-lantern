"""Isolated replay using only public ROMs, synthetic records and fabricated boxes."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from math import comb
from pathlib import Path
from runpy import run_path
import json
import os
import sys
import time

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
proof = run_path(str(HERE/"bounds.py"))
a = proof["A"]
sys.path.insert(0,str(HOME/"plane"))
import reader as r

checks = Counter()
profile = {}
outcomes = Counter()
extremes = Counter()
ordered = sha256()


def need(label,ok,detail=None):
    if not ok:
        raise RuntimeError((label,detail))
    checks[label] += 1


def packet(rows,d):
    wire = r.pack(rows)
    need("wire_roundtrip", tuple(r.unpack(wire)) == tuple(rows))
    bins,ab = r.table(wire)
    stats = r.calc(bins,d)
    body = r.moments(stats,d)
    sieve,probes = r.sieve(bins,stats,d)
    pair = r.local(bins)
    trees = {}
    for policy in a["POLICIES"]:
        tally = r.charges(bins,ab) if policy=="Raw" else r.after(bins) if policy=="Group" else pair
        extra = r.caps(bins) if policy=="Rays" else sieve if policy=="Sieve" else b""
        tree = r.records(policy,d,tally,extra,body)
        need("physical_layout", len(tree)==15872 and len(body)==sum(map(sum,a["layout"](d)))
             and r.size(policy,d)==a["size"](policy,d) and not any(tree[a["size"](policy,d):]))
        trees[policy] = tree
    return trees,probes


def event(tag,d,q,tree,buf,kind,stats=True):
    e = r.read(tag,d,buf,*q,tree,stats=stats)
    need(kind, a["verify"](e,tag,d,q,tree,buf))
    p = profile.setdefault(f"{tag}{d}",Counter())
    p["queries"] += 1
    for key in ("credits","rom_bytes","mult","peak"):
        p[key] = max(p[key],e[key])
    p["wide"] = max(p["wide"],e["units"]["wide"])
    p["slots"] = max(p["slots"],len(e["visits"]))
    need("observed_widths", e["mult"] <= 382 and e["peak"] <= 765)
    outcomes[e["reason"]] += 1
    ordered.update(json.dumps(e,sort_keys=True,separators=(",",":")).encode("ascii"))
    return e


def reject_changes(e,tag,d,q,tree,buf):
    def reject(z):
        try:
            a["verify"](z,tag,d,q,tree,buf)
        except ValueError:
            checks["rejected_event_mutation"] += 1
        else:
            raise RuntimeError("mutation accepted")
    for field,value in (("attempts",2),("denied","wide"),("opens",[0]),("visits",[1]),
                        ("status","HOLD"),("reason","budget"),("credits",0),("rom_bytes",1),
                        ("words",(0,0,0,0))):
        reject(dict(e,**{field:value}))
    for field,value in (("words",(0,0,0,0)),("ok",False),("scale",1),("cost",1),("action","zero")):
        z = deepcopy(e)
        z["trace"][0][field]=value
        reject(z)
    for key in a["TARIFF"]:
        z = deepcopy(e)
        z["units"][key]+=1
        reject(z)
    z=deepcopy(e)
    lo,hi=z["trace"][0]["box"][1]
    z["trace"][0]["box"][1]=(lo,hi+1)
    reject(z)


def main_panel(d,buf,full):
    # Every q uses a nonzero denominator and all four value channels.
    # Full negative values exercise negative encodings and high widths.
    trees,_ = packet([(-128,-128,-128,-127,-126,-125)]*2048,d)
    for tag,tree in trees.items():
        qs = a["QUERIES"] if full else a["QUERIES"][::32]
        for j,q in enumerate(qs):
            e = event(tag,d,q,tree,buf,"query_sweep")
            need("constant_pass", e["status"]=="YES")
            if j == 0:
                reject_changes(e,tag,d,q,tree,buf)
                standard = r.read(tag,d,buf,*q,tree)
                need("instrumentation_invariance",
                     standard==dict(e,peak=0,mult=0))
                for cap in (0, e["credits"]-1):
                    short = r.read(tag,d,buf,*q,tree,cap)
                    need("budget_pause", short["credits"]<=cap and short["status"]=="HOLD"
                         and short["reason"]=="budget" and not short["words"] and short["denied"])


def difference():
    rows=[]
    for k in range(18):
        n=comb(17,k)
        for i in range(0,n,128):
            rows.append((k,0,(-1)**(17-k)*min(128,n-i),0,0,0))
    return rows+[(0,0,0,0,0,0)]*(2048-len(rows))


def controls(d,buf):
    null=(0,0,0,0,0,0)
    fixtures = [
        ("empty",[null]*2048,(1,0)),
        ("same",[(1,1,1,2,-3,4),(1,1,-1,-2,3,-4)]*1024,(13,3)),
        ("far",[(0,0,1,2,-3,4),(5,7,-1,-2,3,-4)]*1024,(7,-5)),
        ("rotated",[(0,0,1,2,-3,4),(5,7,-1,-2,3,-4)]*1024,(7,-4)),
        ("order17",difference(),(1,0)),
        ("order17_zero",difference(),(0,1)),
        ("partial",[(1,-2,1,1,1,-1),(1,3,-1,-1,-1,-1)]*1024,(1,0)),
    ]
    for dx,dy in ((1,0),(0,1),(1,1),(1,-1)):
        fixtures.append(("near",[(0,0,-128,128,-128,128),(dx,dy,128,-128,128,-128)]*1024,
                         (-8*dy,8*dx)))
    for i in range(4):
        values=tuple(-1 if j==i else 0 for j in range(4))
        fixtures.append(("one_column",[(3,-4,*values)]*2048,(1,-2)))
    for kind,rows,q in fixtures:
        trees,probe = packet(rows,d)
        if kind.startswith("order17"):
            need("all_zero_moments_need_all_rays",probe==160,probe)
        for tag,tree in trees.items():
            z=event(tag,d,q,tree,buf,"special_events")
            if kind=="empty":
                expected=True
            elif kind=="same":
                expected=tag!="Raw"
            elif kind in ("near","order17_zero"):
                expected=tag in ("Pair","Sieve","Rays")
            elif kind=="far":
                expected=tag in ("Sieve","Rays")
            else:
                expected=False
            need("zero_path_selection", (z["reason"]=="zero")==expected,(d,tag,kind,z["reason"]))
            if expected:
                need("zero_delivery",z["words"]==(0,0,0,0) and z["visits"]==[1])
            if kind=="order17":
                need("finite_difference_hold",z["status"]=="HOLD")


def gate_checks(buf,full):
    bill = r.Bill(1 << 31,buf,10)
    def check(box):
        prev = Counter(bill.t)
        word,ok = bill.fn.rectangle_wide(box)
        proposal,result,hist = a["gate"](box)
        need("gate_decision", tuple(word)==proposal and result is ok)
        need("gate_tariff", Counter(bill.t)-prev==hist)
        return result
    g = a["GRID"]
    for i in range(0,len(g)-1,2 if full else 254):
        p = g[i]+g[i+1]
        q = g[i+1]+g[i+2]
        check([(1<<127,1<<127),(p,p),(-p,-p),(q,q),(-q,-q)])
    for k in (0,110,115,116,117,118,119,120,121,122,123,124,125,200,230):
        m = 1 << k
        zero = [(0,0)]*3
        need("inclusive_10_percent",check([(m,m),(90*m,108*m)]+zero))
        need("outside_10_percent",not check([(m,m),(90*m-1,108*m+1)]+zero))
        if k:
            need("inclusive_10_percent",check([(90*m,110*m),(9900*m,9900*m)]+zero))
            need("second_end_rejection",not check([(90*m,110*m+1),(9900*m,9900*m)]+zero))
    d = 1<<240
    check([(d,d),(0,1),(-1,0),(-1,1),(-1,-1)])
    check([(d,d),(-128*d,-128*d),(128*d,128*d),(-1,1),(0,1)])
    check([(32,131072)]+[(0,0)]*4)


def source_hashes():
    paths = [HERE/x for x in ("audit.py","bounds.py","controls.py")]
    paths += [HOME/"plane"/x for x in ("bank.py","reader.py","project.py")]
    paths += [HOME/"study"/x for x in ("fast.py","device.py")]
    paths += [HOME/"referee"/"truth.py",HOME/"plane_truth"/"oracle.py"]
    paths += [HOME/"input"/"old"/x for x in ("numeric.py","meter.py","regulated.py")]
    return {str(x.relative_to(HOME)):sha256(x.read_bytes()).hexdigest() for x in paths}


def run():
    full = sys.argv[1:] == ["--full"]
    if not full and sys.argv[1:]:
        raise SystemExit("usage: controls.py [--full]")
    wall = time.monotonic()
    cpu = time.process_time()
    initial = source_hashes()
    volume = proof["directions"]()
    certs = []
    for d in a["DEGREES"]:
        buf = r.make(d)
        cert = proof["certify"](buf,d)
        certs.append(cert)
        if d==10:
            gate_checks(buf,full)
        for j in (0,1088,1089,1611,cert["polynomial_end"]-1,cert["polynomial_end"],8000,8047,8048,69648):
            bad=buf[:j]+bytes([buf[j]^1])+buf[j+1:]
            try:
                prices,c,*_=proof["decode"](bad,d)
                proof["residuals"](prices,c)
            except ValueError:
                checks["corrupt_ROM"] += 1
            else:
                raise RuntimeError(("ROM mutation accepted",d,j))
        controls(d,buf)
        main_panel(d,buf,full)
        print("checked",d,"at",round(time.process_time()-cpu,2),"CPU seconds",file=sys.stderr,flush=True)
    need("source_stability", initial==source_hashes())
    result = dict(status="PASS",full=full,checks=dict(checks),total_checks=sum(checks.values()),
                  source_sha256=initial,events_by_stop=dict(outcomes),
                  event_digest=ordered.hexdigest(),observed=profile,volume=volume,degrees=certs,
                  runtime=dict(cpu_seconds=round(time.process_time()-cpu,6),
                               wall_seconds=round(time.monotonic()-wall,6),
                               python=sys.version,linux=os.uname().release,machine=os.uname().machine,
                               cpu_affinity=sorted(os.sched_getaffinity(0)),
                               optimize=sys.flags.optimize,isolated=sys.flags.isolated,no_site=sys.flags.no_site))
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__=="__main__":
    run()
