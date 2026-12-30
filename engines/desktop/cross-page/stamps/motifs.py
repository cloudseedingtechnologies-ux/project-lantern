"""Exploratory seal-side repair. Remove sparse translates of products suggested by leading moments."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,math
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'rays')]
import trial_grid as g
from trial_grid import x,s,w,r,c,need,reader
a=x.a
ZERO=(0,0,0,0)
def motif(dirs):
    if not 6<=len(dirs)<=22:return
    coefficients={(0,0):1}
    degrees=[]
    for h in dirs:
        i,j=x.TABLE[h]
        u,v=(j,-i)if j>0 else(-j,i)
        degrees.append((u,v))
        q=Counter(coefficients)
        for (x0,y0),n in coefficients.items():q[x0+u,y0+v]-=n
        coefficients={k:v for k,v in q.items()if v}
        if len(coefficients)>192 or sum(map(abs,coefficients.values()))>4096:return
    sx=sum(abs(i)for i,j in degrees)
    sy=sum(abs(j)for i,j in degrees)
    max_d=min(127//max(max(i,abs(j)) for i,j in degrees),256//max(sx,sy),8)
    if max_d<1:return
    need(min(coefficients)==(0,0)and coefficients[0,0]==1,'leading term')
    return tuple(sorted(degrees)),tuple(sorted(coefficients.items())),max_d
def pursue(P,shape,rev=False):
    K,Z,d=shape
    end,unit=Z[-1 if rev else 0]
    rest=P.copy()
    out={}
    groups=defaultdict(dict)
    spanx=sum(x for x,y in K)
    ymin=sum(min(0,y)for x,y in K)
    ymax=sum(max(0,y)for x,y in K)
    stats=Counter()
    vol=list(c.l1(P))
    while rest:
        x0,y0=pos=max(rest)if rev else min(rest)
        color=tuple(z*unit for z in rest[pos])
        win=None
        for h in range(1,d+1):
            X,Y=x0-h*end[0],y0-h*end[1]
            if X< -128 or X+h*spanx>128 or Y+h*ymin<-128 or Y+h*ymax>128:continue
            hits=0;new=0
            # Pursue only an exact majority of the shifted stencil. Misses remain in R.
            for j,((i,l),m) in enumerate(Z):
                p=X+h*i,Y+h*l
                z=rest.get(p)
                if z is None:new+=1
                elif all(m*k==k1 for k,k1 in zip(color,z)):hits+=1
                if (hits+len(Z)-1-j)*2<=len(Z):break
            stats['tested']+=1
            if 2*hits>len(Z):
                v=hits-new,hits,-h,X,Y
                if win is None or v>win:win=v
        if not win:
            out[pos]=rest.pop(pos)
            continue
        gain,match,neg,X,Y=win
        h=-neg
        for (i,j),m in Z:
            pt=X+h*i,Y+h*j
            old=rest.get(pt,ZERO)
            a.add(rest,pt,tuple(-m*b for b in color))
            current=rest.get(pt,ZERO)
            for k in range(4):vol[k]+=abs(current[k])-abs(old[k])
        if max(vol)>262144:return [],stats
        need(pos not in rest,'strict lexicographic progress')
        groups[h][X,Y]=color
        stats['peeled']+=1
    if not groups:return [],stats
    parts=[]
    for h,bins in groups.items():
        terms=tuple((h*u,h*v)for u,v in K)
        parts.append((terms,bins))
    stats['left']=len(out)
    if out:
        residual,mode,num,bad=w.w.select(out,3)
        if not residual:return [],stats
        parts+=residual
    return a.merge(parts),stats
def repair(P,dirs):
    shape=motif(dirs)
    if not shape:return [],{}
    choices=[]
    for rev in (False,True):
        parts,stat=pursue(P,shape,rev)
        if r.allowed(parts):
            need(a.expand(parts)==P,'polynomial identity')
            choices.append((parts,dict(stat,reverse=int(rev))))
    if not choices:return [],{}
    return min(choices,key=lambda pair:(r.cost_bound(pair[0]),r.total_size(pair[0])))
def try_one(rows):
    raw=reader.pack(rows)
    P=a.coalesce(rows)
    active=x.roots(P)
    pack,info=repair(P,active)
    diag=[(len(K),len(R))for K,R in pack]
    print(len(P),'roots',len(active),'info',info,'shapes',diag,'quote',r.cost_bound(pack))
    if pack:
        return w.w.assemble(pack,reader.table(raw)[0],P)
if __name__=='__main__':
    gen,seed=g.matrix('grid')
    buf=c.make()
    for name,fam,rows,qs in gen.generate(seed):
        print(name,end=' ')
        tree=try_one(rows)
        if tree:
            counts=Counter()
            for q in qs:
                z=r.read('Early',tree,buf,q)
                counts[z['outcome']]+=1
            print(counts)
        print(flush=True)
