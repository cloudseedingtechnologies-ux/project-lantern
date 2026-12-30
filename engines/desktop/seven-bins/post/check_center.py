"""Post-study all-row comparison and independent unrestricted centered Taylor sum."""
import sys,os,json,hashlib,gzip,csv,lzma
from pathlib import Path
from math import factorial,gcd
from functools import lru_cache
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H),str(R/"scripts")]
import followup,centered,series,trial,final_trial,judge,series_test as st
from truth import sha,js,ref,need,pin,dump
from judge2 import dot

@lru_cache(maxsize=256)
def direct(a,k,m):
    # Common denominator m! 2^(km), evaluated literally on all thirteen signed nodes.
    g=factorial(m)
    scalars=[(g//factorial(i))<<(k*(m-i)) for i in range(m+1)]
    return tuple(sum(v*(a*j)**i for i,v in enumerate(scalars)) for j in range(-6,7))

def shadow(f,t):
    q=1<<149
    u=gcd(abs(t),q)
    a=abs(t)//u
    k=149-u.bit_length()+1
    b=(6*a).bit_length()
    if not(0<a and b<=41 and (a<<64)<=1<<k):return None
    m=min(168,2*(820//b))
    ell=1<<(m.bit_length()-1)
    v=dot(f,direct(a,k,m))
    phi=sum(map(abs,f))
    cap=1<<2250
    h=phi*(1<<(b*(m+1)))//ell
    y=v<<k
    s=(y>h)-(y< -h)
    if s:
        need(abs(y)*(m+1)*(((m+2)<<k)-6*a)>phi*(6*a)**(m+1)*((m+2)<<k),"true tail")
    return a,k,(v if abs(v)<cap else cap*(1 if v>=0 else -1)),h,s

def controls():
    n=0
    bounds=[]
    gate=0
    for b in range(3,42):
        m=min(168,2*(820//b))
        need(m==centered.ORDERS[b] and b*m<=1640 and b*(m+1)+601-5<2250+64,"order")
        need(601+m*b<2250 and (168<<(2250+149))+(1<<2241)<1<<2407,"lane")
        for a in set([((((1<<(b-1))+5)//6)|1),((((1<<b)-1)//6)-1)|1]):
            if (6*a).bit_length()!=b:continue
            for k in set([149,64+(a-1).bit_length()]):
                need((a<<64)<=1<<k and b<=k-61,"domain")
                need((1<<(k-1))>6*a,"tail ratio")
                t=a<<(149-k)
                for i in range(5):
                    f=[0]*13
                    if i<2:f[0 if i else 12]=(-1 if i else 1)*((1<<600)-1)
                    if i in (2,3):
                        f[0],f[12]=1,(-1)**i
                        f[6]=-2 if i==2 else 0
                    need(centered.certificate(f,a,k)==shadow(f,t),"formula")
                    n+=1
                for u in (t,-t):
                    need(centered.route(u)==(a,k),"signed choice")
                    gate+=1
        bounds.append([b,m])
    need(len(centered.ORDERS)==42,"table size")
    need(centered.route(0)==centered.route(1<<149)==centered.route((1<<41)+1)==None,"bypass")
    need((H/"centered.py").read_text().split("def decide(",1)[1]==(R/"scripts/series.py").read_text().split("def decide(",1)[1],"body")
    return dict(order_bounds=bounds,polynomial_identities=n,branch_tests=gate,largest_rounds=168,
             centered_source=sha((H/"centered.py").read_bytes()))
def sources(src,panels,legacy):
    with lzma.open(R/"evidence/series/series.csv.xz","rt") as saved:
        for q,obj in zip(st.rows(src,panels,legacy),csv.DictReader(saved),strict=True):
            tag,k,t,stream,o,ok,eq,words,old,d=q
            need(k==obj["key"] and tag==obj["panel"],"prior")
            yield tag,k,t,stream,obj["series"],ok,words
    d=panels/"fourth"
    pin(d/"RAW")
    pin(d/"truth.sha256")
    with (d/"inputs.jsonl").open() as s,(d/"raw.jsonl").open() as u,(d/"truth.jsonl").open() as v:
        for (k,label,i,t,rows,o),(k2,raw),(k3,ori,g) in zip(map(json.loads,s),map(json.loads,u),map(json.loads,v),strict=True):
            need(k==k2==k3 and o==ori,"D")
            yield "D",k,t,rows,raw["series"][1],int(g["feasible"]),sha(bytes.fromhex(trial.words(g["words"])))
    for r in json.loads((H/"controls.json").read_bytes())["stress"]["selected"]:
        t,rows=followup.construct(r["k"],r["a"])
        need(trial.key(t,rows)==r["key"],"post")
        yield "after_D",r["key"],t,rows,r["old"],int(r["feasible"]),r["nearest_sha256"]

def compare(src,p,legacy,dst):
    a=controls()
    rom=(R/'scripts/series.bin').read_bytes()
    need(rom==centered.provision(),"image")
    counts=defaultdict(Counter)
    signcases=Counter()
    h=hashlib.sha256()
    rows=Counter()
    reasons=Counter()
    disagreements=[]
    seen=set()
    for tag,key,t,stream,old,possible,wordhash in sources(src,p,legacy):
        need(key not in seen and key==trial.key(t,stream),"row")
        seen.add(key)
        b=trial.stream.build(stream)
        z=centered.decide(b,t,rom)
        w,v,sig,near,l,u,f,_,rule,pen,pf=z
        need(shadow(f,t)==pf,"unbounded certificate")
        if pf is not None:
            rows["selected"]+=1
            arg,k,_,_,s=pf
            m=min(168,2*(820//(6*arg).bit_length()))
            signcases[m]+=1
            d,*n=zip(*(b if t>=0 else b[::-1]))
            need(f==ref.residual_margin(n,d,tuple(map(ref.units,w))),"independent direct margin")
            g,bits,contained=judge.inspect_margin(f,t,final_trial.flat(l),final_trial.flat(u),400,{})
            need(g and contained and (not s or (g=="POS" if s>0 else g=="NEG")),"centered sign")
        else:
            rows["bypass"]+=1
            need(v==old,"same decision outside new schedule")
        digest=sha(bytes.fromhex(trial.words(w)))
        if digest!=wordhash or (v=="YES" and not possible) or (v=="NO" and possible):
            disagreements.append([tag,key,v,old,digest,wordhash])
        counts[tag][old+"_"+v]+=1
        reasons[rule]+=1
        h.update(js([key,final_trial.report(z[:10]),pf])+b"\n")
    dump(dst,dict(controls=a,records=len(seen),routes=rows,reasons=reasons,polynomial_orders=signcases,
                  by_panel=counts,changed_words_or_wrong_claims=disagreements,
                  complete_record_sha256=h.hexdigest()))
    print(len(seen),dict(rows),dict(reasons),len(disagreements))
    need(not disagreements,"retain discrepancies")
if __name__=="__main__":
    os.umask(0o077)
    if len(sys.argv)==1:print(json.dumps(controls(),sort_keys=True,indent=2))
    else:compare(*(Path(p).resolve() for p in sys.argv[1:]))
