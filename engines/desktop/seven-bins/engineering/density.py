"""Unblinded timing sensitivity. Fill every zero with a reproducible nonzero normal BF16 value.
This changes target difficulty. Paired rows, tokens, exponents, ticks and order remain the same.
"""
import sys,random,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import compare_cpu as study
def dense(panels):
    g=random.Random(334799)
    def word(q):
        if q&32767:return q
        return (g.getrandbits(1)<<15)|g.randrange(0x3D00,0x3F81)
    sample=[]
    for label,k,t,rows,b in study.get(panels):
        new=[[a,j,[word(v) for v in x],c] for a,j,x,c in rows]
        key=study.trial.key(t,new)
        sample.append((label,key,t,new,study.trial.stream.build(new)))
    return sample
if __name__=="__main__":
    os.umask(0o077)
    study.observe(*(Path(z).resolve() for z in sys.argv[1:]),selector=dense,extra=dict(seed=334799,
        rule="replace each magnitude-zero BF16 by a random signed value with magnitude code in [0x3d00,0x3f80]",
        scope="development density sensitivity, not a new challenge. Same order and lengths, targets can change."))
