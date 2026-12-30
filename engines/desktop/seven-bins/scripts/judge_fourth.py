"""Read closed series proofs in sequence, validate every field, then invoke the regular grader."""
import os,sys,json
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import judge,judge_final,series_test as st
from intake import need,dump
from truth import get,pin
def audit(src,dst):
    pin(src/"RAW")
    pin(src/"truth.sha256")
    counts=Counter()
    probes={}
    with (src/"inputs.jsonl").open('rb') as si,(src/"raw.jsonl").open('rb') as sr,(src/"proofs.jsonl").open("rb") as sp:
        for rec,(k1,results),(k2,proof) in zip(map(get,si),map(json.loads,sr),map(json.loads,sp),strict=True):
            key,fam,i,t,bank,o=rec
            need(k1==k2==key,"sidecar pairing")
            a,k=st.split(t)
            small=bool(a and a<65536 and a<<64<=1<<k)
            r=results["series"]
            if small:
                need(isinstance(proof,list) and len(proof)==5 and all(type(i) is int for i in proof),"certificate")
                sign,bits=st.small_check(tuple(proof),r,t,bank)
                counts["small"]+=1
                counts["vote_"+str(proof[-1])]+=1
                counts["small_"+r[1]]+=1
                if r[2]=="OPEN":
                    counts["open_"+r[1]]+=1
                if not probes:
                    for h,name in enumerate(("numerator","exponent","clipped","tail","vote")):
                        test=proof.copy()
                        test[h]+=1
                        try: st.small_check(tuple(test),r,t,bank)
                        except ValueError as exc: probes[name]=str(exc)
                        else: raise ValueError("accepted altered proof")
            else:
                need(proof is None and r==results["wide"],"bypass")
                counts["bypass"]+=1
    def extension(arm,row,t,d,n,w,g):
        if arm!="series":
            judge_final.verify(arm,row,t,d,n,w,g)
    result=judge.main(src,dst,judge_final.ALL+("series",),extension)
    need(counts["bypass"]+counts["small"]==result["total"],"coverage")
    dump(dst/"certificates.json",dict(routes=counts,negative_tests=probes))
if __name__=="__main__":
    os.umask(0o077)
    audit(Path(sys.argv[1]),Path(sys.argv[2]))
