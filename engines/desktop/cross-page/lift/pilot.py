from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lines as l
from lines import w,a,r,x,supp,mix
from itertools import product
def desc(P):
    return (len(P),len(x.roots(P)),[len(u)for u in a.reduce(P)[:2]])
def run(panel,ix):
    gen,k=supp.matrix(panel)
    name,_,rows,qs=list(gen.generate(k))[ix]
    P=a.coalesce(rows);lines,R,info,ls=l.cases(P)
    print(name,'residual',desc(R),'removed',[(len(k),len(p))for k,p in lines])
    def stamps(part):
        L=x.roots(part)
        z,info=mix.m.repair(part,L)
        print('   stamps',desc(part),r.cost_bound(z),info,'result',[(len(k),len(p)) for k,p in z])
        return z
    stamps(R)
    for b in (w.w.b.frequent,w.w.b.annihilator):
        F=b(R)
        print('frame',F)
        J=w.w.b.separate(R,F)
        if not J:continue
        parts=[]
        for band in J:
            ans=stamps(band)
            if not ans:break
            parts+=ans
        if len(parts)>=4:print('aggregate',r.cost_bound(a.merge(parts+lines)))
if __name__=='__main__':
    run('repeat',4)
    for k in [0,2,6]:run('repeat',k)
    run('grid',1)
