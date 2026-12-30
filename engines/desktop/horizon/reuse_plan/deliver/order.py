"""Illustrative pair of valid synthetic permutations. Only the selection witness is measured."""
from pathlib import Path
import hashlib,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from selector import prefix,PROBE,early,counted,admit,FEE,HIST,RAW,GUARD,PROBE_FEE
def pack(rows):
    return b''.join(sum((x+128)<<(9*i)for i,x in enumerate(row)).to_bytes(7,'little') for row in rows).ljust(RAW,b'\0')
def main():
    v=[(i-128,0,0,0,0,0) for i in range(256)]*8
    result=[]
    for idx,rows in enumerate((v,sorted(v))):
        raw=pack(rows)
        m,g=counted(rows)
        assert m==1 and len(g)==256 and not admit(256,m,256,544,54400)
        n,r=prefix(raw[:7*PROBE])
        risk=early(n,r,544,54400)
        assert (n,r,risk)==((256,1,True),(48,1,False))[idx]
        result.append(dict(order=('cyclic','sorted')[idx],wire=hashlib.sha256(raw).hexdigest(),partialPairs=n,
            partialMarginal=r,fullPairs=len(g),marginal=m,earlyRejection=risk,
            route='Split',selectionCredits=GUARD+PROBE_FEE+(FEE+HIST)*(not risk),
            selectionBytes=3072+RAW*(not risk)))
    print(json.dumps(result,sort_keys=True,indent=2))
if __name__=='__main__':
    if not __debug__:raise ValueError('disable optimization')
    main()
