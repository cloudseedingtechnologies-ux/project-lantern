"""Diagnostic only. Offline cross-checks three identities and bounded cofactor arithmetic."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from factor_notes import *
from cofactor import cofactor
def compare(top):
    notes=list(check(top))
    require(len(notes)==3,'count')
    hits={row['key']:row for row in notes}
    for i in (1,2):
        for row in pairs(top/('zoom'+str(i)),i+2):
            key,token,fam,label,t,r,shared,d,n,v,w=row
            if key not in hits:continue
            h=hits[key];j=h['pivot']
            W,G,B,x,ev=prefix(abs(t),True)
            H=[u>>B for u in W];den=sum(a*b for a,b in zip(H,d))
            c=[2*a-h['s']*b for a,b in zip(n[j],d)]
            gap=abs(sum(a*b for a,b in zip(c,H)))
            f=reader._poly(d,n,reader._vector(unpack(v[0])))
            u=sum(a*b for a,b in zip(c,W))
            require(abs(u)>1<<296 and gap<=1<<296 and v[2] and v[6]==j,'input proof')
            sign=1 if u>0 else -1
            sq=conv(c,c)
            require(cofactor(f,c,d,sq,sign,gap,den)==1,'positive sign')
            require(cofactor([-x for x in f],c,d,sq,sign,gap,den)==-1,'negative sign')
            require(not cofactor(f,c,d,sq,0,gap,den),'missing sign')
            require(not cofactor(f,c,d,sq,sign,den,den),'oversize')
            for k in range(13):
                g=list(f);g[k]+=1
                require(not cofactor(g,c,d,sq,sign,gap,den),'single coefficient perturbation')
            h.update(bounded_result=1,coefficient_mutations_rejected=13)
    return notes
if __name__=='__main__':print(json.dumps(compare(Path(sys.argv[1])),indent=2,sort_keys=True))
