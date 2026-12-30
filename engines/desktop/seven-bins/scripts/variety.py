"""How different are the D questions when projected onto the final sign decision?
This is descriptive only. The normalization can discard information used by the algorithms.
"""
from pathlib import Path
from collections import defaultdict,Counter
import os,sys,json,csv,lzma,math
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H)]
from truth import sha,js,ref,need
def main():
    table=defaultdict(lambda:defaultdict(set))
    counts=Counter()
    a=R/"evidence/fourth"
    with lzma.open(a/"inputs.jsonl.xz") as src,lzma.open(a/"raw.jsonl.xz") as raw,(a/"results.csv").open() as led:
        for (k,f,i,t,stream,o),(k2,r),row in zip(map(json.loads,src),map(json.loads,raw),csv.DictReader(led),strict=True):
            need(k==k2==row['key'] and o==row['oriented'],"join")
            bank=ref.make_bank(stream)
            d,*n=zip(*(bank if t>=0 else bank[::-1]))
            z=[ref.units(int(r['series'][0][i:i+4],16)) for i in range(0,256,4)]
            g=ref.residual_margin(n,d,z)
            need(sha(js(g))==r["series"][6],"polynomial")
            q=math.gcd(*g) or 1
            reduced=tuple(v//q for v in g)
            normalized=min(reduced,tuple(-v for v in reduced))
            roles=["all",f]
            if r['wide'][1]=="HOLD" and r['series'][1]!="HOLD":
                roles.append("recovered")
                counts[f]+=1
                need(r['wide'][0]==r['series'][0],"the words changed")
            for role in roles:
                tbl=table[role]
                tbl['physical'].add(k)
                tbl['oriented'].add(o)
                tbl['absolute_ticks'].add(abs(t))
                tbl['tick_and_polynomial'].add((abs(t),g))
                tbl['positive_scaling_removed'].add((abs(t),reduced))
                tbl['scaling_and_global_sign_removed'].add((abs(t),normalized))
    print(json.dumps(dict(groups={k:{s:len(z) for s,z in t.items()} for k,t in table.items()},
        recovered_by_family=counts),sort_keys=True,indent=2))
if __name__=="__main__":main()
