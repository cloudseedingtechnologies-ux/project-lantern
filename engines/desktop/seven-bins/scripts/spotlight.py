"""Exact binary brackets for the 47 E deliveries that the previous series rule held.
Use physical bins, recompute F and ||N||² directly and test both sides of each claim.
"""
from pathlib import Path
import os,sys,lzma,json,math,csv
from collections import Counter
H=Path(__file__).resolve().parent
R=H.parent
sys.path.insert(0,str(H))
from truth import need,sha,js,ref
def gap(f0,f1,q0,q1):
    # delta = 1/10-rho. delta > 2^-k iff F/Q > 20·2^-k -100·2^(-2k).
    need(0<f0<=f1<q0<=q1,"nonzero strict pass")
    rough=q0.bit_length()-f0.bit_length()+4
    for k in range(max(5,rough-4),rough+6):
        if f0<<(2*k)>q1*((20<<k)-100) and f1<<(2*(k-1))<q0*((20<<(k-1))-100):return k
    raise ValueError("no proved bracket")
def main():
    p=R/"evidence/fifth"
    results=[]
    with lzma.open(p/"inputs.jsonl.xz") as a,lzma.open(p/"truth.jsonl.xz") as b,lzma.open(p/"raw.jsonl.xz") as c,\
         (p/"results.csv").open() as s:
        for (key,family,i,t,rows,o),(k,ori,g),(k2,arms),r in zip(map(json.loads,a),map(json.loads,b),map(json.loads,c),csv.DictReader(s),strict=True):
            need(key==k==k2==r["key"] and o==ori==r["oriented"],"pair")
            if r['series_decision']!="HOLD":continue
            need(g['feasible'] and not g['equality'] and r['centered_decision']=="YES" and r['centered_rule']=="series","outcome")
            need(key==sha(js([t,sorted(rows)])) and arms["centered"][0]==arms["series"][0]=="".join("%04x"%w for w in g["words"]),"vector")
            bank=ref.make_bank(rows)
            d,*n=zip(*bank)
            z=tuple(map(ref.units,g["words"]))
            F=[0]*13
            Q=[0]*13
            for j in range(7):
                for h in range(7):
                    v=sum(x[j]*x[h] for x in n)
                    Q[j+h]+=v
                    F[j+h]+=v-100*sum((x[j]-y*d[j])*(x[h]-y*d[h]) for x,y in zip(n,z))
            w=ref.weight_box(t,g["bits"])
            f=ref.enclosure(F,w)
            need(list(f)==g["proof"]["margin"],"recomputed physical margin")
            q=ref.enclosure(Q,w)
            k=gap(*f,*q)
            # Recheck with a deeper independent dyadic mesh.
            deeper=ref.weight_box(t,g["bits"]+1024)
            need(gap(*ref.enclosure(F,deeper),*ref.enclosure(Q,deeper))==k,"second check")
            results.append(dict(key=key,family=family,serial=i,tick=t,odd=abs(t)//math.gcd(abs(t),1<<149),k=k,
                ties=len(g["proof"]["ties"]),reference_bits=g["bits"],bracket_inputs_sha256=sha(js([f,q]))))
    need(len(results)==47,"size")
    print(json.dumps(dict(definition="2^(-k) < 1/10 - best_relative_error < 2^(1-k). Absolute relative error, not percentage points.",
          families=Counter(x["family"] for x in results),ticks=len(set(abs(x["tick"]) for x in results)),
          closest=max(results,key=lambda v:v["k"]),widest=min(results,key=lambda v:v["k"]),
          rows=results),sort_keys=True,indent=2))
if __name__=="__main__":main()
