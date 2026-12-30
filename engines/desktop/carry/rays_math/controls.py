"""Independent controls using only a synthetic mode-3 base prefix on selected hits."""
from collections import Counter
from hashlib import sha256
import json
from math import comb
import os
from pathlib import Path
from runpy import run_path
import time

HERE=Path(__file__).resolve().parent
HOME=HERE.parent
J=run_path(str(HERE/"harness.py"))
B,X,H,T,F=(J[x] for x in ("B","X","H","T","CLOSE"))
Q=1<<344
checks=Counter()
events=Counter()


def need(label,ok):
    if not ok:
        raise ArithmeticError(label)
    checks[label]+=1


def weight(buf,k):
    i,j=divmod(k,64)
    a,b=44*(32+i),44*(65+j)
    z=int.from_bytes(buf[a:a+44],"little")*int.from_bytes(buf[b:b+44],"little")//Q+29
    l,h=T["_weight"](k,384)
    need("directed_weight",(z-29)<<40<=l<=h<=(z+29)<<40)
    return z


def verify(rows,q,tree,buf,weights):
    a,b=q
    v=[0]*5
    for x,y,*values in rows:
        t=weights[a*x+b*y]
        for j,w in enumerate((1,*values)):
            v[j]+=w*t
    d,*ns=v
    p=max(0,max(map(abs,ns)).bit_length()-99)
    r=1<<p
    dc=d//(1<<261)
    nw=[n//r for n in ns]
    pattern=sum((n%(1<<100))<<(100*j)for j,n in enumerate((dc,*nw)))+(p<<500)
    e=B.read(tree,buf,q)
    need("selected",e["redirect"] is not None and e["attempts"]==1 and not e["denied"])
    i=e["redirect"]
    need("traffic",e["visits"]==[1,16+i//8] and not e["opens"] and e["credits"]<=24576)
    record=tree[7680+64*i:7680+64*(i+1)]
    need("record",pattern.to_bytes(64,"little")==record)
    need("decoding",B.decode(record)==(dc,tuple(nw),p))
    low=(dc-1)*(1<<261)-59392
    high=(dc+1)*(1<<261)+59392
    box=[(low,high)]+[(max(-128*high,(j-1)*r-7602176),min(128*high,(j+1)*r+7602176)) for j in nw]
    tr,=e["trace"]
    need("bankbox",tr["box"]==box and tr["scale"]==Q)
    truth=T["reference"](rows,q)
    lo,hi=zip(*box[1:])
    need("true_box",truth.contains(low,high,lo,hi,Q))
    words,ok,_=H["gate"](box)
    need("proposal",words==tr["words"] and ok==tr["ok"])
    if ok:
        need("true_delivery",e["outcome"]=="YES" and truth.check(e["words"])[0]=="PASS")
    else:
        d=low+high
        L=R=0
        tiny=True
        for (u,v),w in zip(box[1:],words):
            z=H["gate"].__globals__["_unit"](w)
            C=(u+v)<<126
            delta=((2*low)*abs(C-d*z)-(high-low)*abs(C))//d-((v-u)<<126)
            upper=max(abs(u),abs(v))<<127
            tiny=tiny and upper<=low
            L+=max(0,delta)**2
            R+=upper**2
        need("negative_rule",(tiny or 100*L>R)==e["negative"]["impossible"])
        if tiny or 100*L>R:
            need("true_exclusion",e["outcome"]=="IMPOSSIBLE" and truth.feasibility=="IMPOSSIBLE")
        else:
            need("honest_hold",e["outcome"]=="HOLD" and not e["words"])
    events[e["outcome"]]+=1
    return dict(outcome=e["outcome"],truth=truth.feasibility,reason=e["reason"],
                credits=e["credits"],hash=sha256(record).hexdigest(),shift=p)


def near(buf,wts):
    trials=[]
    offsets=("-1e-26","-1e-28","-6e-29","-4e-29","-2e-29","-1e-29","-1e-30","0",
             "1e-30","1e-29","2e-29","3e-29","4e-29","5.2e-29","6e-29","7e-29","8e-29",
             "9e-29","1e-28","1e-26")
    translated=("1.05e-28","1.1e-28","1.15e-28","1.2e-28","1.25e-28","1.3e-28")
    for shift,spec in ((0,offsets),(-122,translated)):
        for delta in spec:
            rows=tuple((x+shift,*v)for x,*v in F["rows"](delta))
            raw=B.reader.pack(rows)
            tree,m=B.build(raw,buf)
            need("simple_ray",m["stored"]==1 and m["entries"]==32 and tree[73]==B.TABLE.index((1,0)))
            report=verify(rows,(1,0),tree,buf,wts)
            l,h=F["exact"](rows,T)
            need("analytic_eta",(h<0)==(report["truth"]=="POSSIBLE"))
            if min(abs(l),abs(h))*(1<<92)>=F["SCALE"]:
                need("norm1_margin",report["outcome"]!="HOLD")
            trials.append(dict(report,offset=delta,translation=shift,lower=l,upper=h,raw_sha256=sha256(raw).hexdigest()))
    below,above=(next(t for t in trials if t["offset"]==s)for s in ("-1e-30","1e-30"))
    need("opposite_identical",below["hash"]==above["hash"] and below["truth"]!=above["truth"] and
         below["outcome"]==above["outcome"]=="HOLD")
    v=next(t for t in trials if t["offset"]=="1.25e-28")
    need("fails_93",v["lower"]*(1<<93)>F["SCALE"] and v["outcome"]=="HOLD")
    return trials


def polynomial(steps):
    p=Counter({(0,0):1})
    for u,v in steps:
        d=p.copy()
        for (x,y),n in p.items():
            d[x+u,y+v]-=n
        p=Counter({k:n for k,n in d.items() if n})
    return p


def as_rows(columns):
    rows=[]
    for j,col in enumerate(columns):
        for (x,y),n in col.items():
            while n:
                v=max(-128,min(128,n))
                n-=v
                rows.append((x,y,*(v if j==i else 0 for i in range(4))))
    need("row_domain",len(rows)<=2048 and all(-128<=v<=128 for r in rows for v in r))
    return tuple(rows+[(0,0,0,0,0,0)]*(2048-len(rows)))


def structural(buf,wts):
    order=sorted(range(160),key=lambda j:(-B.how(j),j))
    headers=[]
    for n in (7,8):
        directions=[B.TABLE[j] for j in order[:n]]
        steps=[(b,-a)for a,b in directions]
        rows=as_rows([polynomial(steps),polynomial([(1,0)]*(n+1)),polynomial([(0,1)]*(n+1))])
        raw=B.reader.pack(rows)
        P=B.c.nz(B.reader.table(raw)[0])
        need("root_count",set(X.roots(P))==set(order[:n]) and len(B.first(P))==n+1)
        tree,m=B.build(raw,buf)
        need("seven_capacity",m["candidates"]==n and m["stored"]==7 and
              m["entries"]==126 and list(tree[73:80])==order[:7])
        if n==7:
            for j in order[:7]:
                for k in range(B.how(j)):
                    verify(rows,B.tick(j,k),tree,buf,wts)
        headers.append(dict(degree=n,directions=directions,candidates=m["candidates"],
               stored=m["stored"],entries=m["entries"],unselected=directions[7:]))
    # A first scalar root need not indicate higher order in the vector.
    rows=as_rows([polynomial([(1,0)]),polynomial([(0,1)])])
    P=B.c.nz(B.reader.table(B.reader.pack(rows))[0])
    need("false_candidate",X.roots(P)==(B.TABLE.index((0,1)),) and
         sum(y*v[1] for (x,y),v in P.items())!=0)
    # Vanishing through degree 22 leaves a genuinely special ray outside the filter.
    cols=[]
    for n,r in ((8,3),(5,5)):
        terms=polynomial([(i,0)for i in range(1,n+1)]*r)
        cols.append({((x,0) if n==8 else (0,x)):z for (x,_),z in terms.items()})
    rows=as_rows(cols)
    P=B.c.nz(B.reader.table(B.reader.pack(rows))[0])
    need("beyond_cutoff",not X.roots(P) and not B.first(P) and
         sum(x**24*v[0]for (x,y),v in P.items()) and sum(y**25*v[1]for (x,y),v in P.items()))
    return headers


def run():
    wall,cpu=time.monotonic(),time.process_time()
    buf=B.make()
    weights={j:weight(buf,j)for j in range(-2048,2049)}
    headers=structural(buf,weights)
    trials=near(buf,weights)
    pins=dict(J["known"])
    pins["rays_math/controls.py"]=sha256(Path(__file__).read_bytes()).hexdigest()
    for name,code in pins.items():
        need("source_stable",sha256((HOME/name).read_bytes()).hexdigest()==code)
    print(json.dumps(dict(result="PASS",scope="fixed 64-byte selected branch, synthetic mode-3 prefix",
             headers=headers,near=trials,offset_units=F["SCALE"],checks=dict(checks),
             events=dict(events),source_sha256=pins,rom_sha256=sha256(buf).hexdigest(),
             runtime=dict(cpu_affinity=sorted(os.sched_getaffinity(0)),cpu_seconds=round(time.process_time()-cpu,6),
                          wall_seconds=round(time.monotonic()-wall,6))),
             sort_keys=True,indent=2))


if __name__=="__main__":
    run()
