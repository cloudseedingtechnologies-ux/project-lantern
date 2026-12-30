"""Direct program check at every listed signed tick. Three legal streams per tick.
Two bracket 1/10 by a sixth-order contact and the last combines 64 exact rounding ties.
"""
from pathlib import Path
import os,sys,json,hashlib
from math import comb
from collections import Counter
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H),str(R/"scripts")]
import centered,trial
from truth import ref,js,need,sha
def controls():
    for sign in [-1,1]:
        rows=[]
        for j in range(7):
            z=10+(-1)**j*sign*comb(6,j)
            rows.extend([[-144,j,[z if z>=0 else 32768-z]+[0]*63,1],[-144,j,[0]*64,10]])
        yield sign,rows,[1]+[0]*63
    mids=[7]*2+[9]*30+[11]*32
    need(sum(a*a for a in mids)==6400,"shell")
    rows=[[-144,j,w,1] for j in range(7) for w in (mids,[0]*64)]
    yield 0,rows,[4]*32+[6]*32
def main():
    r=json.loads((H/"region.json").read_bytes())
    Q=[0]+[s*(int(a)<<(149-k)) for a,(k0,p,m) in r["ranges"].items() for k in range(k0,150) for s in (-1,1)]
    need(len(set(Q))==len(Q)==2509,"ticks")
    h=hashlib.sha256()
    counts=Counter()
    image=(R/"scripts/series.bin").read_bytes()
    need(image==centered.provision(),"image")
    for sign,rows,w in controls():
        b=ref.make_bank(rows)
        need(b==trial.stream.build(rows),"stream")
        for t in sorted(Q):
            r=centered.decide(b,t,image)
            g=ref.solve(b,t)
            accurate=not t or sign>=0
            equality=not t or sign==0
            need(r[3] and r[1]==("YES" if accurate else "NO") and list(r[0])==w==g["words"],"decision")
            need(accurate==g["feasible"] and equality==g["equality"] and not g["zero"],"truth")
            need(len(g["proof"]["ties"])==(64 if not sign else 0),"ties")
            counts[r[1]]+=1
            counts["equality"]+=int(equality)
            counts["ties"]+=len(g["proof"]["ties"])
            h.update(js([t,sign,r])+b"\n")
    print(json.dumps(dict(status="PASS",ticks=len(Q),cases=3*len(Q),counts=counts,
        outputs_sha256=h.hexdigest(),note="Supplemental controls on three fixed banks, outside all panel totals."),
        sort_keys=True,indent=2))
if __name__=="__main__":main()
