"""E grading. Decodes every word, recomputes every common guard as in series_test,
and reconstructs the new signed Taylor proof by literal unbounded integer summation.
"""
from pathlib import Path
import sys,json,math,os,runpy,lzma,csv
from collections import Counter,defaultdict
from functools import lru_cache
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H),str(R/"post")]
import judge,judge_final,series_test,followup
from truth import need,js,sha,ref,pin,dump,get
from judge2 import dot
from series_test import shadows,split,small_check

@lru_cache(maxsize=80)
def center_basis(a,k,m):
    c=math.factorial(m)
    b=[(c//math.factorial(j))<<(k*(m-j)) for j in range(m+1)]
    return tuple(sum(v*(a*r)**i for i,v in enumerate(b)) for r in range(-6,7))

def centered_check(proof,z,t,bank):
    a,k=split(t)
    need(a and (6*a).bit_length()<=41 and (a<<64)<=1<<k,"small domain")
    L=shadows(t)
    d,*n=zip(*(bank if t>=0 else bank[::-1]))
    den=dot(d,L[:7])
    w,v,tag,near,l,h,ph,b,rule,pen=z
    words=judge.towords(w)
    values=tuple(map(ref.units,words))
    ok=True
    for row,word,un in zip(n,words,values):
        q=dot(row,L[:7])
        idx=ref.nearest_index(q,den)
        need(ref.raw(idx)==word,"rounded word")
        for step in (-1,1):
            m=un+ref.signed_index(idx+step)
            if abs(m*den-2*q)<=1<<(189+(sum(d)-1).bit_length()):
                ok &= not idx%2 and all(m*x==2*y for x,y in zip(d,row,strict=True))
    f=ref.residual_margin(n,d,values)
    center=dot(f,L)
    phi=sum(map(abs,f))
    zz=dot(values,values)
    charge=0 if not zz else 1<<(188+((zz-1).bit_length()+1)//2+2*(den.bit_length()-4800))
    need((ph,b,pen,near,l,h)==(sha(js(f)),400,charge,int(ok),center-(phi<<64),center+(phi<<64)),"small shadow")
    need(tag==("ZERO" if not h and not l else "NEG" if h<0 else "POS" if l>0 else "OPEN"),"interval sign")
    ell=(6*a).bit_length()
    m=2*min(84,820//ell)
    exact=dot(f,center_basis(a,k,m))
    cap=1<<2250
    bound=phi*(1<<((m+1)*ell))//(1<<(m.bit_length()-1))
    s=((exact<<k)>bound)-((exact<<k)<-bound)
    need(proof==(a,k,min(cap,max(-cap,exact)),bound,s),"centered Taylor sum")
    need(not s or abs(exact<<k)*(m+1)*(((m+2)<<k)-6*a)>phi*(6*a)**(m+1)*((m+2)<<k),"tail")
    if l>=0: result="YES","margin"
    elif not zz: result="NO","tiny"
    elif ok and h<0: result="NO","nearest"
    elif h< -charge: result="NO","distance"
    elif s>0: result="YES","series"
    elif s<0 and ok: result="NO","series"
    else:
        tr=[sum(math.comb(j,i)*f[j] for j in range(i,13)) for i in range(13)]
        if min(tr)>=0: result="YES","positive-cone"
        elif ok and any(f) and max(tr)<=0: result="NO","negative-cone"
        elif ok and any(f):
            g=judge_final.judge3.dual(n,d,values)
            j=judge_final.judge3.depth(g)
            result=("NO","tangent") if not any(map(sum,g)) else ("NO","polar-"+str(j)) if j is not None else ("HOLD","open")
        else: result="HOLD","open"
    need((v,rule)==result,"series trace")
    sign,bits,contained=judge.inspect_margin(f,t,l,h,b,{})
    need(contained and sign and (s==0 or sign==("POS" if s>0 else "NEG")),"small proof sign")
    return sign,bits

def older():
    keys,oriented=set(),set()
    with lzma.open(R/"evidence/series/series.csv.xz","rt") as f:
        for r in csv.DictReader(f):
            keys.add(r["key"])
            oriented.add(r["bank"])
    with (R/"evidence/fourth/results.csv").open() as f:
        for r in csv.DictReader(f):
            keys.add(r["key"])
            oriented.add(r["oriented"])
    for r in json.loads((R/"post/controls.json").read_bytes())["stress"]["selected"]:
        t,rows=followup.construct(r["k"],r["a"])
        bank=ref.make_bank(rows)
        d,*n=zip(*(bank if t>=0 else bank[::-1]))
        need(sha(js([t,sorted(rows)]))==r["key"],"post-D key")
        keys.add(r["key"])
        oriented.add(sha(js([abs(t),d,n])))
    need(len(keys)==16882,"prior keys")
    return keys,oriented
def confirmed(arm,pf,row,wide,t,bank):
    a,k=split(t)
    active=a and (a<<64)<=1<<k and (a<65536 if arm=="series" else (6*a).bit_length()<=41)
    if active:
        need(type(pf) is list and len(pf)==5 and all(type(x) is int for x in pf),"missing or malformed")
        (small_check if arm=="series" else centered_check)(tuple(pf),row,t,bank)
    else:
        need(pf is None and row==wide,"wide bypass")
    return bool(active)
def pair(key,o,side):
    need(len(side)==3 and side[0]==key and side[1]==o and set(side[2])=={"series","centered"},"proof pairing")
def main(src,dst):
    for f in ("RAW","truth.sha256"):pin(src/f)
    region=json.loads((R/"post/region.json").read_bytes())
    signed={int(a)<<(149-k) for a,(first,*_) in region["ranges"].items() for k in range(first,150)}|{0}
    need(len(signed)==1255,"range count")
    before,old=older()
    counts=defaultdict(Counter)
    variety=defaultdict(lambda:defaultdict(set))
    probes={}
    common=Counter()
    sides=("series","centered")
    with (src/"inputs.jsonl").open("rb") as ri,(src/"raw.jsonl").open("rb") as rr,(src/"proofs.jsonl").open("rb") as rp:
        for rec,(k,rows),side in zip(map(get,ri),map(json.loads,rr),map(json.loads,rp),strict=True):
            key,fam,i,t,bank,o=rec
            need(key==k,"candidate pairing")
            pair(key,o,side)
            common["earlier_physical"]+=int(key in before)
            common["earlier_oriented"]+=int(o in old)
            common["in_theorem"]+=int(abs(t) in signed)
            if abs(t) in signed:need(rows["centered"][1]!="HOLD","theorem counterexample")
            for arm in sides:
                c=counts[arm]
                record=rows[arm]
                pf=side[2][arm]
                active=confirmed(arm,pf,record,rows["wide"],t,bank)
                c["active" if active else "bypass"]+=1
                if active:
                    c["decision_"+record[1]]+=1
                    c["vote_"+str(pf[-1])]+=1
                    if record[2]=="OPEN":c["open_"+record[1]]+=1
                    if arm=="centered":
                        a=pf[0]
                        c["larger_numerator"]+=int(a>=65536)
                        c["degree_"+str(2*min(84,820//(6*a).bit_length()))]+=1
                        if not probes:
                            for j,name in enumerate(("a","k","clipped","bound","vote","missing","key","oriented")):
                                q=pf.copy()
                                if j<5:q[j]+=1
                                if j==5:q=None
                                try:
                                    pair(key,o,["" if j==6 else key,"" if j==7 else o,side[2]])
                                    confirmed(arm,q,record,rows["wide"],t,bank)
                                except ValueError as error:probes[name]=str(error)
                                else:raise ValueError("alteration accepted "+name)
            d,*n=zip(*(bank if t>=0 else bank[::-1]))
            z=tuple(map(ref.units,judge.towords(rows["centered"][0])))
            f=ref.residual_margin(n,d,z)
            u=math.gcd(*f) or 1
            f0=tuple(x//u for x in f)
            tags=["overall",fam]
            if rows["series"][1]=="HOLD" and rows["centered"][1]!="HOLD":
                tags.append("recovered")
                common["changed_recovery_words"]+=int(rows["series"][0]!=rows["centered"][0])
            if rows["centered"][1]=="HOLD":tags.append("unresolved")
            for tag in tags:
                b=variety[tag]
                b["physical"].add(key)
                b["oriented"].add(o)
                b["absolute_ticks"].add(abs(t))
                b["tick_polynomial"].add((abs(t),tuple(f)))
                b["positive_scaling_removed"].add((abs(t),f0))
                b["global_sign_and_scaling_removed"].add((abs(t),min(f0,tuple(-x for x in f0))))
    def verify(arm,row,t,d,n,w,g):
        if arm not in sides:judge_final.verify(arm,row,t,d,n,w,g)
    result=judge.main(src,dst,("astra","patch","wide")+sides,verify)
    for arm in sides:need(counts[arm]["active"]+counts[arm]["bypass"]==result["total"],"route count")
    key=bytes.fromhex((R/"SEED5").read_text())
    val=runpy.run_path(str(R/"challenge5/blind.py"))["validate"](key)
    dump(dst/"validation.json",val)
    dump(dst/"certificates.json",dict(routes=counts,coverage=common,negative_tests=probes,
        diversity={tag:{k:len(x) for k,x in tbl.items()} for tag,tbl in variety.items()}))
if __name__=="__main__":
    os.umask(0o077)
    main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
