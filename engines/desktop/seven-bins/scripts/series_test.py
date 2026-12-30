"""Exploratory signed series against every previous input and the post-lock stress controls.
The original records need to have been verified first. No claims of a new blind panel here.
Paths: extracted-v29, directory-of-panel-replays, wide-regression-directory, fresh-dest.
"""
import os,sys,csv,math,json,gzip
from pathlib import Path
from collections import Counter,defaultdict
from functools import lru_cache
H=Path(__file__).resolve().parent
R=H.parent
sys.path.insert(0,str(H))
import truth,trial,series,final_trial,judge,judge_final
from truth import sha,js,need,dump,ref,pin
from judge2 import dot
S=1<<4800
@lru_cache(maxsize=64)
def shadows(t):
    y=0
    for j in range(72,-1,-1):
        y=S//math.factorial(j)+(abs(t)*y>>149)
    u=[S]
    for j in range(12):
        u.append(u[-1]*y>>4800)
    return u
@lru_cache(maxsize=128)
def taylor(a,k):
    # Literal sum, no Horner and no clipping. Independent check on the 80-step recurrence.
    q=math.factorial(80)
    return tuple(sum((q//math.factorial(i)*(a*j)**i)<<((80-i)*k) for i in range(81)) for j in range(13))
def split(t):
    p=math.gcd(abs(t),1<<149)
    return abs(t)//p,150-p.bit_length()
def small_check(proof,z,t,bank):
    a,k=split(t)
    need(a and a<65536 and (a<<64)<=1<<k,"small domain")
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
    exact=dot(f,taylor(a,k))
    cap=1<<2250
    bound=phi<<(81*(12*a).bit_length()-6)
    s=((exact<<k)>bound)-((exact<<k)<-bound)
    need(proof==(a,k,min(cap,max(-cap,exact)),bound,s),"signed series shadow")
    need(s==0 or (abs(exact)<<k)*81*((82<<k)-12*a)>phi*(12*a)**81*(82<<k),"tail")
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
def rows(src,panels,legacy):
    trial.bind(src)
    import confirm
    need(Path(confirm.__file__)==src/"frozen/confirm.py","origin")
    with (legacy/"legacy.csv").open() as g:
        for row,(_,fam,_,t,stream) in zip(csv.DictReader(g),confirm.cases(),strict=True):
            need(not int(row["different_words"]) and int(row["tick"])==t,"legacy")
            yield "legacy",row["key"],t,stream,row["bank"],int(row["truth"]),int(row["equal"]),row["nearest_sha256"],row["wide"],row["record_sha256"]
    for name in ("archive","post","fresh","second","third"):
        p=panels/name
        pin(p/"RAW")
        pin(p/"truth.sha256")
        with (p/"inputs.jsonl").open('rb') as inputs,(p/"raw.jsonl").open('rb') as raw,(p/"truth.jsonl").open('rb') as tr:
            for (k,_,i,t,stream,o),(key,v),(k2,b,g) in zip(map(json.loads,inputs),map(json.loads,raw),map(json.loads,tr),strict=True):
                need(k==key==k2 and o==b,"panel join")
                yield name,k,t,stream,o,int(g["feasible"]),int(g["equality"]),sha(bytes.fromhex(trial.words(g["words"]))),v["wide"][1],sha(js(v["wide"]))
    pin(R/"stress/SHA256SUMS")
    for label,records,document in (("stress","requests","certificates"),("pairs","pairs","pair_certificates")):
      with gzip.open(R/("stress/"+records+".jsonl.gz")) as inputs:
        for row,c in zip(map(json.loads,inputs),json.loads((R/("stress/"+document+".json")).read_bytes()),strict=True):
            k,t,stream=row["key"],row["T"],row["rows"]
            bank=ref.make_bank(stream)
            g=ref.solve(bank,t)
            need(k==c['key'] and g["feasible"]==(c["exact"]=="YES") and not g["equality"],"stress")
            need(list(g["words"])==row["policy"]["z"],"stress words")
            wide=final_trial.report(series.wide.decide(bank,t,(H/"wide.bin").read_bytes()))
            need(wide[1]==row["policy"]["status"] and wide[8]==row["policy"]["rule"],"stress baseline")
            yield label,k,t,stream,trial.oriented(t,bank),int(g["feasible"]),0,sha(bytes.fromhex(trial.words(g["words"]))),wide[1],sha(js(wide))
def main(src,panels,legacy,dst):
    dst.mkdir(mode=0o700)
    counts=defaultdict(Counter)
    trans=defaultdict(Counter)
    groups=defaultdict(Counter)
    errors=[]
    rom=(H/"series.bin").read_bytes()
    need(rom==series.provision(),"provisioning")
    with (dst/"series.csv").open("x",newline="") as out,(dst/"stress.jsonl").open('xb') as stress:
        write=csv.writer(out,lineterminator="\n").writerow
        write("panel key bank truth equal wide series small rule interval near diff vote obs_bits record_sha256".split())
        for name,key,t,stream,o,ok,eq,word_sha,old,oldhash in rows(src,panels,legacy):
            bank=trial.stream.build(stream)
            need(trial.key(t,stream)==key and trial.oriented(t,bank)==o,"request")
            res=series.decide(bank,t,rom)
            report=final_trial.report(res[:10])
            proof=res[-1]
            w,v,tag,near,l,h,ph,b,rule,pen=report
            a,k=split(t)
            select=int(bool(a and a<65536 and a<<64<=1<<k))
            need((proof is not None)==select,"route")
            same=sha(bytes.fromhex(w))==word_sha
            bits=0
            vote=""
            if select:
                sign,bits=small_check(proof,report,t,bank)
                vote=proof[-1]
                if same: need(sign==("ZERO" if eq else "POS" if ok else "NEG"),"truth sign")
            else:
                need(sha(js(report))==oldhash,"unaltered fallback branch")
                sign="ZERO" if eq else "POS" if ok else "NEG"
            if (near and not same) or (v=="NO" and ok) or (v=="YES" and sign=="NEG"):
                errors.append([name,key,"bad claim"])
            stats=counts[name]
            stats[v]+=1
            stats["requests"]+=1
            stats["small"]+=select
            stats["differences"]+=int(not same)
            stats["lost_yes"]+=int(old=="YES" and v!="YES")
            stats["lost_no"]+=int(old=="NO" and v!="NO")
            stats["small_guard"]+=int(near and select)
            trans[name][old+":"+v]+=1
            groups[name][rule]+=1
            data=js([key,report,proof])
            write((name,key,o,ok,eq,old,v,select,rule,tag,near,int(not same),vote,bits,sha(data)))
            if name in ("stress","pairs"):
                stress.write(data+b"\n")
    data=dict(counts=counts,transitions=trans,by_rule=groups,errors=errors,csv=sha((dst/"series.csv").read_bytes()),
              stress=sha((dst/"stress.jsonl").read_bytes()),image_sha256=sha(rom))
    dump(dst/"series.json",data)
    print(data["csv"],len(errors),dict(counts["stress"]))
    need(not errors,"series discrepancies")
if __name__=="__main__":
    os.umask(0o077)
    main(*(Path(p).resolve() for p in sys.argv[1:]))
