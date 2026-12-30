"""Independent small synthetic checks of structural division and numerical events."""
from collections import Counter
from hashlib import sha256
from itertools import product
from math import comb, gcd
from pathlib import Path
from runpy import run_path
import json
import os
import sys
import time

HERE=Path(__file__).resolve().parent
H=run_path(str(HERE/"harness.py"))
packed=run_path(str(HERE/"inplace.py"))
D,R=H["alg"],H["rx"]
plane,bank=H["plane"],H["bank"]
oracle=H["oracle"]
S=1<<344
Z=(0,0,0,0)
checks=Counter()
maxima=Counter()
summaries={}
outcomes=Counter()
negative=Counter()


def need(label,ok,detail=None):
    if not ok:
        raise RuntimeError((label,detail))
    checks[label]+=1


def combine(P,Q):
    out={}
    for k in set(P)|set(Q):
        v=tuple(x+y for x,y in zip(P.get(k,Z),Q.get(k,Z)))
        if any(v):
            out[k]=v
    return out


def multiply(P,u,v):
    return combine(P,{(x+u,y+v):tuple(-s for s in a) for (x,y),a in P.items()})


def expansion(items):
    total={}
    for steps,terms in items:
        for u,v in steps:
            terms=multiply(terms,u,v)
        total=combine(total,terms)
    return total


def direct_zeros(P):
    # Four independent projected sums, no mixed-radix or hull filtering.
    m=0
    for i,(a,b) in enumerate(bank.RAYS):
        groups={}
        for (x,y),vals in P.items():
            z=a*x+b*y
            row=groups.setdefault(z,[0]*4)
            for j,v in enumerate(vals):
                row[j]+=v
        if not any(any(row) for row in groups.values()):
            m+=1<<i
    return m


def direct_division(P,u,v):
    # Coefficient recurrence Q(k)=P(k)+Q(k-step), sweeping a full small
    # rectangle instead of grouping lattice lines and expanding gap runs.
    Q={}
    xs,ys=zip(*P)
    for x in range(min(xs),max(xs)+1):
        for y in range(min(ys),max(ys)+1):
            vec=tuple(a+b for a,b in zip(P.get((x,y),Z),Q.get((x-u,y-v),Z)))
            if any(vec):
                Q[x,y]=vec
    if multiply(Q,u,v)!=P or len(Q)>2048:
        return None
    if any(sum(abs(v[j])for v in Q.values())>262144 for j in range(4)):
        return None
    return Q


def structural():
    lattice=tuple(product((-1,0,1),(0,1)))
    dirs=[(u,v)for u in range(3)for v in range(-2,3) if u or v>0]
    for vector in product((-1,0,1),repeat=len(lattice)):
        P={p:(x,-2*x,0,127*x) for p,x in zip(lattice,vector) if x}
        need("zero_mask_small",D.directions(P,bank.RAYS)==direct_zeros(P))
        if not P:
            continue
        factors,quotient,_=D.reduce(P)
        need("small_reconstruction",expansion([(factors,quotient)])==P)
        allowed={(x*k,y*k) for x,y,n in D.candidates(P)
                 for k in D.strides(P,x,y,n) if D.cancels(P,-y,x)}
        for u,v in dirs:
            expected=direct_division(P,u,v)
            actual=D.split(P,u,v)
            need("rectangle_division",actual==expected,(P,u,v))
            if actual is not None:
                need("no_admissible_factor_missed", (u,v) in allowed)
            short=packed["trial"](P,u,v)
            need("packed_equivalence",(None if short is None else short[0])==actual)
    examples=[]
    for count in (8,9):
        P={(x,y):(-x,0,0,0)for x in (-128,128)for y in range(count)}
        result=packed["trial"](P,1,0)
        if count==8:
            need("packed_extremes",result[1]==(2048,8,256) and D.split(P,1,0)==result[0])
        else:
            need("packed_overflow_rejection",result is None and D.split(P,1,0) is None)
    P={(0,0):(1,0,0,0),(1,-1):(-1,0,0,0)}
    need("lattice_residue",D.cancels(P,1,1) and D.split(P,2,-2) is None)
    for x,y in ((4,-6),(0,8),(7,0),(5,3)):
        Q={(-9,4):(11,-4,6,7),(-8,2):(2,0,0,-1),(-7,1):(-9,4,-2,0)}
        P=multiply(Q,x,y)
        need("nonprimitive",D.split(P,x,y)==Q==packed["trial"](P,x,y)[0])
    for n,coeff in ((1,1),(1,2002),(3,1),(16,1)):
        P={(x,y):(coeff if x<0 else -coeff,0,0,0)for x in (-65,66)for y in range(n)}
        K,Q,fail=D.reduce(P)
        if n==1 and coeff==2002 or n==16:
            need("structural_limit",not K and D.split(P,1,0) is None)
        if n==3:
            need("expansion_cost",len(Q)==393 and R.allowed([((),P)]) and not R.allowed([(K,Q)]))
        need("prime_factor",expansion([(K,Q)])==P)
        examples.append(dict(lines=n,amplitude=coeff,recovered=K,failures=fail,
                             original_terms=len(P),quotient_terms=len(Q),
                             original_packet=R.total_size([((),P)]),reduced_packet=R.total_size([(K,Q)])))
    return examples


def rows_from_terms(P,pad=True):
    rows=[]
    for (x,y),v in sorted(P.items()):
        remain=list(v)
        while any(remain):
            values=[max(-128,min(128,t)) for t in remain]
            rows.append((x,y,*values))
            remain=[a-b for a,b in zip(remain,values)]
    if pad:
        rows.extend((j,-127,0,0,0,0) for j in range(-70,70))
    if len(rows)>2048:
        raise ValueError("fixture too large")
    return tuple(rows+[(0,0,0,0,0,0)]*(2048-len(rows)))


def along(order,amplitude,step):
    return {(-128+i*step,0):(amplitude*comb(order,i)*(-1)**i,0,0,0)
            for i in range(order+1)}


def branches(multi):
    P={}
    for j in range(34):
        for i in range(6):
            c=comb(5,i)*(-1)**i
            P[-119+i,-45+j]=(c,-2*c,3*c,0)
            P[20+j,90+i]=(0,0,c,0)if multi else (c,-2*c,3*c,0)
    return P


def fixtures():
    yield "zero",rows_from_terms({})
    yield "direct",rows_from_terms({(0,0):(1,2,-4,128)},False)
    yield "monomial",rows_from_terms({(-128,128):(-128,128,0,1)})
    yield "nonprimitive",rows_from_terms(multiply({(-8,10):(19,-1,128,0)},4,-6))
    yield "crossed",rows_from_terms(multiply(multiply({(-4,7):(1,-1,-2,0)},3,-5),0,4))
    yield "extreme",rows_from_terms({(-128,128):(1,0,0,0),(128,-128):(-1,0,0,0)})
    yield "prime_growth",rows_from_terms({(x,y):(1 if x<0 else -1,0,0,0)
                                         for x in (-65,66)for y in range(3)})
    yield "prime_volume",rows_from_terms({(-65,0):(2002,0,0,0),(66,0):(-2002,0,0,0)})
    for order,amp,step in ((13,1,1),(13,2,1),(13,4,1),(17,1,1),(17,1,15)):
        yield f"diff_{order}_{amp}_{step}",rows_from_terms(along(order,amp,step))
    yield "colors",rows_from_terms(branches(True))
    yield "lines",rows_from_terms(branches(False))


def int_at(data,i,k,signed=False):
    return int.from_bytes(data[i:i+k],"little",signed=signed)


def decode_packet(tree,rows,info):
    support=Counter((x,y)for x,y,*v in rows)
    P={}
    for x,y,*v in rows:
        updated=tuple(a+b for a,b in zip(P.get((x,y),Z),v))
        if any(updated):
            P[x,y]=updated
        elif (x,y)in P:
            del P[x,y]
    need("packing",len(tree)==15872 and not any(tree[info["bytes"]:]))
    need("support",len(P)==info["active"] and len(support)==info["keys"])
    bits=direct_zeros(P)
    need("full_zero_mask",int_at(tree,4,20)==bits)
    if tree[0]!=4:
        need("fallback",info["route"]=="Ladder")
        return None
    n=tree[1]
    offset=int_at(tree,2,2)
    need("header",1<=n<=64 and n==info["groups"] and not any(tree[24:32]))
    at=32
    items=[]
    for _ in range(n):
        depth=tree[at]
        size=int_at(tree,at+1,2)
        vol=tuple(int_at(tree,at+3+3*j,3) for j in range(4))
        at+=15
        factors=tuple((int_at(tree,i,1,True),int_at(tree,i+1,1,True))for i in range(at,at+2*depth,2))
        at+=2*depth
        need("factor_range",depth<=48 and all((u>0 or u==0 and v>0)
             and max(abs(u),abs(v))<=127 for u,v in factors)
             and all(sum(abs(v[j])for v in factors)<=256 for j in (0,1)))
        H0={}
        for _ in range(size):
            data=int_at(tree,at,13)
            y,x=divmod(data%(1<<18),512)
            data>>=18
            val=[]
            for _ in range(4):
                data,z=divmod(data,1<<20)
                val.append(z if z<1<<19 else z-(1<<20))
            need("term_range",data==0 and x<=256 and y<=256 and any(val)
                 and (x-128,y-128)not in H0)
            H0[x-128,y-128]=tuple(val)
            at+=13
        need("term_l1",1<=size<=2048 and max(vol)<=262144 and
             tuple(sum(map(abs,col)) for col in zip(*H0.values()))==vol)
        items.append((factors,H0))
    need("full_numerator_reconstruction",at==offset and expansion(items)==P)
    need("packet_policy",offset+2610==info["bytes"]<=7680 and info["quote"]<=16000)
    moments={}
    for r in range(23):
        shift=max(0,7*r-64)
        width=(13+min(7*r,64)+7)//8
        for i in range(r+1):
            m=sum(c*x**i*y**(r-i) for (x,y),c in support.items())
            z=int_at(tree,at,width,True)
            need("quantized_mass_field",z==(2*m+(1<<shift))//(2<<shift))
            moments[r,i]=z*(1<<shift)
            at+=width
    need("packet_end",at==info["bytes"])
    return items,moments


def mult_box(left,right):
    products=[x*y for x,y in product(left,right)]
    return min(products)//S, -((-max(products))//S)


def numerator(items,q,centers):
    a,b=q
    sums=[[0,0]for _ in range(4)]
    for K,H0 in items:
        scale=(S,S)
        for u,v in K:
            c=S-centers[a*u+b*v]
            scale=mult_box(scale,(c-29,c+29))
        for j in range(4):
            total=sum(v[j]*centers[a*x+b*y] for (x,y),v in H0.items())
            cost=29*sum(abs(v[j])for v in H0.values())
            low,high=mult_box(scale,(total-cost,total+cost))
            sums[j][0]+=low
            sums[j][1]+=high
    return sums


def box_check(raw,trace,q,centers,panels):
    items,moments=raw
    a,b=q
    nums=numerator(items,q,centers)
    previous=None
    for record in trace:
        if record["action"]=="zero":
            need("zero_box",record["box"]==[(32,131072)]+[(0,0)]*4)
            continue
        degree=int(record["action"][6:])
        e,_,_,*cs=panels[abs(a)+abs(b),degree]
        D=sum(c*sum(comb(r,j)*a**j*b**(r-j)*moments[r,j] for j in range(r+1))
              for r,c in enumerate(cs))
        error=2048*e+(1<<286)
        cap=128*(D+error)
        box=[(D-error,D+error)]+[(max(l,-cap),min(h,cap))for l,h in nums]
        if previous:
            box=[(max(l,x),min(h,y)) for (l,h),(x,y)in zip(previous,box)]
        need("independent_box",box==record["box"] and record["scale"]==S,q)
        previous=box


def check_exclusion(event,is_stride):
    if event["negative"] is None:
        return
    z=event["trace"][-1]
    (dl,dh),*num=z["box"]
    d=dl+dh
    scale=dh-dl
    upper=lower=0
    tiny=True
    import struct
    for (l,h),word in zip(num,z["words"]):
        x=struct.unpack(">f",struct.pack(">I",word<<16))[0]
        t,u=x.as_integer_ratio()
        delivered=(t<<133)//u
        m=(l+h)<<126
        L=(2*dl*abs(m-d*delivered)-scale*abs(m))//d-((h-l)<<126)
        U=max(abs(l),abs(h))<<127
        if U>dl:
            tiny=False
        lower+=max(L,0)**2
        upper+=U*U
    strict=100*lower>upper
    need("negative_logic",event["negative"]["impossible"]==(strict or is_stride and tiny))
    negative[event["reason"]]+=1


def numerical(buf,centers,panels):
    axis=((-16,0),(-1,0),(0,-16),(0,1),(1,0),(16,0),(0,16),(7,-5),(-7,9),(8,-8),(3,2))
    for name,rows in fixtures():
        raw=plane.pack(rows)
        built={t:R.build(t,raw)for t in R.PROGS}
        packets={t:decode_packet(tree,rows,info) for t,(tree,info) in built.items()}
        summaries[name]={}
        for t,(tree,info) in built.items():
            summaries[name][t]={k:info[k]for k in ("route","terms","depth","groups","bytes","failed_divisions")}
        for q in axis:
            ref=oracle["reference"](rows,q)
            for tag,(tree,info)in built.items():
                ev=R.read(tag,tree,buf,q)
                if packets[tag] is not None:
                    box_check(packets[tag],ev["trace"],q,centers,panels)
                for rec in ev["trace"]:
                    (dl,dh),*num=rec["box"]
                    ll,hh=zip(*num)
                    need("oracle_containment",ref.contains(dl,dh,ll,hh,rec["scale"]),(tag,q,name))
                    words,ok,_=gate(rec["box"])
                    need("corner_gate",tuple(rec["words"])==words and rec["ok"] is ok)
                if ev["outcome"]=="IMPOSSIBLE":
                    need("negative_truth",ref.feasibility=="IMPOSSIBLE",(name,q,tag))
                if ev["words"]:
                    need("delivered_truth",ref.check(ev["words"])[0]=="PASS",(name,q,tag))
                if ev["reason"]=="zero":
                    need("zero_delivery",ref.closest==Z and ref.check(Z)[0]=="PASS")
                check_exclusion(ev,packets[tag] is not None)
                outcomes[ev["reason"]]+=1
                maxima["multiplicand_bits"]=max(maxima["multiplicand_bits"],ev["mult"])
                maxima["output_bits"]=max(maxima["output_bits"],ev["peak"])
                maxima["attempts"]=max(maxima["attempts"],ev["attempts"])


def run():
    cpu,wall=time.process_time(),time.monotonic()
    examples=structural()
    buf=H["weights"].make()
    cert=run_path(str(HERE/"proof.py"))
    centers,panels,report=cert["certify"](buf,H)
    numerical(buf,centers,panels)
    hashes=dict(H["sources"])
    for path in ("harness.py","proof.py","controls.py","inplace.py"):
        hashes["stride_proof/"+path]=sha256((HERE/path).read_bytes()).hexdigest()
    for f,h in hashes.items():
        need("source_stable",sha256((HERE.parent/f).read_bytes()).hexdigest()==h,f)
    print(json.dumps(dict(status="PASS",checks=dict(checks),total=sum(checks.values()),
          sources=hashes,limits=examples,proof=report,summaries=summaries,outcomes=dict(outcomes),
          negative_reasons=dict(negative),observed=dict(maxima),
          runtime=dict(python=sys.version,linux=os.uname().release,machine=os.uname().machine,
          cpu_affinity=sorted(os.sched_getaffinity(0)),optimize=sys.flags.optimize,
          isolated=sys.flags.isolated,no_site=sys.flags.no_site,
          cpu_seconds=round(time.process_time()-cpu,6),wall_seconds=round(time.monotonic()-wall,6))),
          indent=2,sort_keys=True))


gate=H["gate"]
if __name__=="__main__":
    run()
