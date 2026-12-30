"""Independent post-lock join and margin inspection. No candidate imports.
Margin and proposal are graded independently. Signed 10% includes equality.
"""
from pathlib import Path
import json,sys,hashlib,os,csv,lzma
from collections import Counter,defaultdict
from copy import deepcopy
import io
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from truth import get,pin,need,save,sha,js,dump,ref

ARMS=("astra","patch","compact","fixed","direct")
def towords(code):
    need(len(code)==256 and all(c in "0123456789abcdef" for c in code),"encoding")
    return tuple(int(code[i:i+4],16) for i in range(0,256,4))
def inspect_margin(f,t,l,h,b,cache):
    # Returns sign at physical input, precision of direct enclosure, containment.
    bits=3072
    while True:
        if (f,bits) not in cache:
            cache[f,bits]=ref.enclosure(f,ref.weight_box(abs(t),bits))
        a,z=cache[f,bits]
        sign=ref.sign((a,z))
        included=l<<bits<=a<<(12*b) and z<<(12*b)<=h<<bits
        outside=l<<bits>z<<(12*b) or h<<bits<a<<(12*b)
        if (included or outside) and sign!=None:
            return ("ZERO" if not sign else "POS" if sign>0 else "NEG"),bits,included
        if bits>=24576:
            return None,bits,None
        bits*=2

def assess(rec,truth,raw,arms=ARMS,extension=None):
    key,fam,i,t,bank,o=rec
    need(key==truth[0]==raw[0] and o==truth[1],"pairing")
    g=truth[2]
    need(set(arms)==set(raw[1]),"coverage")
    d,*n=zip(*(bank if t>=0 else bank[::-1]))
    target=tuple(g["words"])
    nearest_sign="ZERO" if g["equality"] else "POS" if g["feasible"] else "NEG"
    need(len(target)==64,"target")
    cache={}
    polys={}
    results={}
    for arm in arms:
        code,result,sign,guard,l,h,digest,b,rule,pen=raw[1][arm]
        w=towords(code)
        diff=sum(x!=y for x,y in zip(target,w,strict=True))
        need(type(guard) is int and guard in (0,1) and type(l) is type(h) is type(b) is type(pen) is int
             and l<=h and pen>=0 and 0<=b<=500,"numeric fields")
        if w not in polys:
            polys[w]=ref.residual_margin(n,d,tuple(map(ref.units,w)))
        f=polys[w]
        need(digest==sha(js(f)) or (digest is None and arm=="patch" and 0<abs(t)<=16),"polynomial digest")
        expected="ZERO" if l==h==0 else "POS" if l>0 else "NEG" if h<0 else "OPEN"
        need(expected==sign and result in ("YES","NO","HOLD"),"sign tag")
        if arm in ("astra","patch"):
            tiny=arm=="patch" and 0<abs(t)<=16
            need(b==160 and rule==("tiny" if tiny else "original") and not pen,"baseline parameters")
            expected="YES" if l>=0 else "NO" if h<0 and guard else "HOLD"
            need(result==expected,"baseline decision")
            if arm=="patch" and not tiny:
                need(raw[1]["astra"]==raw[1]["patch"],"patch route")
        elif arm in ("direct","compact","fixed"):
            exponent=(sum(d)-1).bit_length()
            need(b==(160 if arm=="fixed" else 187-(exponent+5)//6),"shift")
            need((pen==0)==(not any(w)) and not pen&(pen-1),"penalty")
            expected=(("YES","margin") if l>=0 else
                      ("YES","target-zero") if not any(w) and g["zero"] else
                      ("NO","tiny") if not any(w) else
                      ("NO","nearest") if h<0 and guard else
                      ("NO","distance") if h< -pen else ("HOLD","open"))
            need((result,rule)==expected,"decision")
        else:
            need(extension is not None,"unknown arm")
            extension(arm,raw[1][arm],t,d,n,w,g)
        actual,bits,inside=inspect_margin(f,t,l,h,b,cache)
        if not diff:
            need(actual==nearest_sign or actual==None,"reference orientation")
        if actual is not None:
            need(g["feasible"] or actual=="NEG","reference ordering")
        wrong_yes=result=="YES" and actual=="NEG"
        wrong_no=result=="NO" and g["feasible"]
        results[arm]=dict(decision=result,rule=rule,proposed_sign=actual,interval=sign,guard=guard,
                 shifted_bits=12*b,contained=inside,enclosure_bits=bits,diff=diff,
                 wrong_yes=wrong_yes,wrong_no=wrong_no,wrong_guard=bool(diff and guard),
                 wrong_sign=sign!="OPEN" and actual!=None and sign!=actual,
                 strict_without_nearest=result=="NO" and not guard)
    return results

def totals(C,k,m,t):
    C['requests']+=1
    C['feasible' if t["feasible"] else 'infeasible']+=1
    C[m['decision']]+=1
    C["equality"]+=int(t["equality"])
    C["zero"]+=int(t["zero"])
    C["true_tie_queries"]+=int(bool(t["proof"]["ties"]))
    C["true_tie_words"]+=len(t["proof"]["ties"])
    C["accurate_proposals"]+=int(m["proposed_sign"] in ("POS","ZERO"))
    C["different_words"]+=m["diff"]
    C["different_vectors"]+=bool(m["diff"])
    C["different_vectors_on_YES"]+=bool(m["diff"] and m["decision"]=="YES")
    C["strict_without_nearest"]+=int(m["strict_without_nearest"])
    C["claimed_nearest"]+=m["guard"]
    C["enclosure_verified"]+=m["contained"] is True
    C["enclosure_unresolved"]+=m["contained"] is None
    C["enclosure_false"]+=m["contained"] is False
    C["correct_YES"]+=int(m["decision"]=="YES" and m["proposed_sign"] in ("ZERO","POS"))
    C["correct_NO"]+=int(m["decision"]=="NO" and not t["feasible"])
    C["hold_feasible"]+=int(m["decision"]=="HOLD" and t["feasible"])
    C["hold_infeasible"]+=int(m["decision"]=="HOLD" and not t["feasible"])
    for f in ("wrong_guard","wrong_yes","wrong_no","wrong_sign"):
        C[f]+=int(m[f])
    for f in ("YES","NO","HOLD"):
        C[f]+=0

def controls(rec,truth,raw):
    errors={}
    target=raw[1]['direct']
    for n in range(9):
        h=deepcopy(raw)
        v=h[1]['direct']
        if n==0:v[0]=v[0][:-4]+format(int(v[0][-4:],16)^1,"04x")
        if n==1:h[0]="f"*64
        if n==2:v[1]="YES" if v[1]!="YES" else "NO"
        if n==3:v[4]=v[5]+1
        if n==4:v[6]=None
        if n==5:v[7]+=1
        if n==6:del h[1]["fixed"]
        if n==7:v[3]=None
        if n==8:
            v[4]=v[5]=1
            v[1],v[2],v[8]="YES","POS","margin"
        try:
            check=assess(rec,truth,h)
            need(check["direct"]["contained"] is True,"enclosure disagrees")
        except ValueError as ex:
            errors[n]=str(ex)
        else:
            raise ValueError("missed mutation %d"%n)
    return errors

def main(src,dst,arms=ARMS,extension=None,original=None):
    pin(src/"RAW")
    pin(src/"truth.sha256")
    if original:pin(original/"RAW")
    dst.mkdir(mode=0o700)
    agg={k:Counter() for k in arms}
    bypair=defaultdict(Counter)
    byfam=defaultdict(lambda:defaultdict(Counter))
    reasons=defaultdict(Counter)
    bits=Counter()
    nearest_bits=Counter()
    enclosures=Counter()
    keys=Counter()
    oriented=Counter()
    failures=[]
    mutation=None
    h=hashlib.sha256()
    with (src/"inputs.jsonl").open() as s,(src/"truth.jsonl").open() as t,(src/"raw.jsonl").open() as r,\
         (dst/"judge.jsonl").open("xb") as q,(dst/"results.csv").open("x",newline="") as table:
        w=csv.writer(table,lineterminator="\n")
        w.writerow(["key","oriented","family","label","tick","possible","equal","zero","ties","nearest_bits","margin_bits"]+
            [a+"_"+f for a in arms for f in ("decision","word_differences","guard","actual_sign","rule","contained")])
        base=(original/"raw.jsonl").open() if original else None
        for inp,oracle,out in zip(s,t,r,strict=True):
            rec=get(inp)
            k,fam,i,st,bank,o=rec
            h.update(bytes.fromhex(k))
            keys[k]+=1
            oriented[o]+=1
            truth=json.loads(oracle)
            refout=truth[2]
            bits[refout["bits"]]+=1
            nearest_bits[refout["proof"]["rounded_at"]]+=1
            raw=json.loads(out)
            if base:
                other=json.loads(next(base))
                need(k==other[0] and all(raw[1][a]==v for a,v in other[1].items()),"first trial")
            res=assess(rec,truth,raw,arms,extension)
            if arms==ARMS and mutation is None:
                mutation=controls(rec,truth,raw)
            row=[k,o,fam,js(i).decode(),st,int(refout["feasible"]),int(refout["equality"]),int(refout["zero"]),
                 len(refout["proof"]["ties"]),refout["proof"]["rounded_at"],refout["bits"]]
            for a,m in res.items():
                totals(agg[a],a,m,refout)
                byfam[fam][a][m["decision"]]+=1
                reasons[a][m["rule"]]+=1
                enclosures[m["enclosure_bits"]]+=1
                if m["contained"]!=True or any(m[f] for f in ("wrong_yes","wrong_no","wrong_guard","wrong_sign")):
                    failures.append([k,a,m])
                row.extend([m["decision"],m["diff"],m["guard"],m["proposed_sign"],m["rule"],m["contained"]])
            w.writerow(row)
            q.write(js([k,res])+b"\n")
            for ax in arms:
                for bx in arms:
                    if ax!=bx:
                        bypair[ax+"_to_"+bx][res[ax]["decision"]+"_"+res[bx]["decision"]]+=1
        if base:
            need(next(base,None) is None,"trailing data")
            base.close()
    summary=dict(total=sum(keys.values()),distinct=len(keys),orientations=len(oriented),identity_digest=h.hexdigest(),
                 methods=agg,by_family=byfam,transitions=bypair,rules=reasons,nearest_bits=nearest_bits,
                 sign_bits=bits,interval_bits=enclosures,alterations=mutation,failures=failures)
    dump(dst/"metrics.json",summary)
    print("requests",summary["total"],"failed",len(failures),"metrics",sha((dst/"metrics.json").read_bytes()))
    need(not failures,"failed checks, inspect metrics")
    return summary
if __name__=="__main__":
    os.umask(0o077)
    main(Path(sys.argv[1]),Path(sys.argv[2]))
