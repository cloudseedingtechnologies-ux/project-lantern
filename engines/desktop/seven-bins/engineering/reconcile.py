"""Read-only reconciliation between Astra 2.4 and Desktop nearest BF16 1.1.
The Astra source contains every returned word. The earlier 8-word Cobalt record remains partial.
"""
import sys,json,hashlib,io,csv
from pathlib import Path
from collections import Counter
from fractions import Fraction
here=Path(__file__).resolve().parent
def check(x,t):
    if not x:
        raise ValueError(t)
def pin(n,d):
    p=here/n
    check(hashlib.sha256(p.read_bytes()).hexdigest()==d,n)
    return p
pin("optimal.py","68051f908128fc3401a86603473cc8128fc4e38c5d0ab2af7c67dcf459cf664b")
sys.path.insert(0,str(here))
import optimal as o
def table(f,h,key):
    data=list(csv.DictReader(io.StringIO(pin(f,h).read_text())))
    by={int(r[key]):r for r in data}
    check(len(data)==len(by)==50,"unique 50 lines")
    return by
def run():
    astra=table('Lantern_v2_4_Repairs.csv','f88313e11ef338a8000d2c70b3be1e2c5ebb1d3c755823383f2c2a3870d92699','receipt_line')
    desk=table('matched.csv','8ec7a10db76a66a431f3b13fa48fb4ff828eaad2dc980afff6cdd56baa2fc1a2','line')
    check(astra.keys()==desk.keys(),"joint keys")
    out=[]
    for line,a in sorted(astra.items()):
        d=desk[line]
        key=lambda x,s:(x['batch'],x['family'],int(x[s]),int(x['draw']),int(x['T']),int(x['gain']))
        k=key(a,'prefix')
        check(k==key(d,"n"),"bank key")
        box,W=o.target(k)
        norm=o.l2(box,W,(0,)*64)
        nearest=tuple(o.nearest(lo,W) for lo,hi in box)
        check(nearest==tuple(o.nearest(hi,W) for lo,hi in box),"nearest boundaries")
        z={'old':a['old_bf16_be_hex'],'astra':a['new_bf16_be_hex'],'pairs':d['base_64'],'nearest':d['optimal_64']}
        v={t:o.words(val,64) for t,val in z.items()}
        check(nearest==v['nearest'],"nearest recomputation")
        err={t:o.l2(box,W,p) for t,p in v.items()}
        check(100*err['old'][0]>norm[1] and all(100*err[t][1]<=norm[0] for t in ('astra','pairs','nearest')),"acceptance")
        for name,target in [('old','old'),('new','astra')]:
            check(hashlib.sha256(bytes.fromhex(z[target])).hexdigest()==a[name+'_bf16_sha256'],"vector digest")
            lo=Fraction(a[name+"_lower_pct"])/100
            hi=Fraction(a[name+"_upper_pct"])/100
            check(lo>=0 and lo**2*norm[1]<=err[target][0] and hi**2*norm[0]>=err[target][1],"Astra reported interval")
        ppq={t:o.ppq(h,norm) for t,h in err.items()}
        check(ppq["nearest"]==[int(d["optimal_lower_ppq"]),int(d["optimal_upper_ppq"])],"prior score")
        check(ppq["pairs"][1]==int(d["base_upper_ppq"]),"base score")
        def cmp(u,v):
            if z[u]==z[v]:
                return "same"
            if err[u][1]<err[v][0]:
                return u
            if err[u][0]>err[v][1]:
                return v
            return "overlap"
        out.append(dict(line=line,key=k,relative_error_ppq=ppq,paired_or_astra=cmp("pairs","astra"),
                        nearest_or_astra=cmp("nearest","astra"),differing_astra_lanes=sum(a!=b for a,b in zip(nearest,v["astra"])),
                        precision_degree=int(a["degree"])))
    def summary(tag):
        low,hi=[sorted(q['relative_error_ppq'][tag][i] for q in out) for i in range(2)]
        return {"max_error_ppq":[low[-1],hi[-1]],"twice_median_ppq":[low[24]+low[25],hi[24]+hi[25]]}
    return dict(shared_lines=len(out),unique_keys=len(set(r["key"] for r in out)),rows=out,
        distinct_words_from_astra=sum(a["differing_astra_lanes"] for a in out),
        nearest_or_astra=Counter(a["nearest_or_astra"] for a in out),
        paired_or_astra=Counter(a["paired_or_astra"] for a in out),
        degree=Counter(a["precision_degree"] for a in out),summary={t:summary(t) for t in z})
if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
