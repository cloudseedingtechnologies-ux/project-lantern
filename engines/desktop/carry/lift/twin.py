"""An alternate exact preprocessing path for the existing Relift packet format and meter."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lines
from lines import a,mix,x,c,supp,r,s,reader,need,w,project,primitive,reduce_lines,recover
SMALL=tuple(sorted((d for d in x.TABLE if sum(map(abs,d))<=4),key=lambda z:(sum(map(abs,z)),z)))
def first_choices(P):
    """Use coefficient tests, not query outcomes. Require low moments to vanish."""
    if len(P)<=128 or not w.w.b.powers_vanish(P):return [],{},{}
    L,R,info=recover(P,SMALL)
    return reduce_lines(L),R,info
def candidates(R):
    # All exact null directions yield factors. Ignore hidden higher moments and any numerical output.
    mask=a.directions(R,x.TABLE)
    return tuple(i for i in range(160)if mask>>i&1)
def within(C,H):
    z=a.merge(C+H)
    if r.allowed(z):return z
def choices(band):
    if not band:return []
    D=candidates(band)
    if len(D)>=6:
        compact,_=mix.m.repair(band,D)
        if compact and r.cost_bound(compact)<6000:return compact
    else:compact=[]
    K,Q,_=a.reduce(band)
    ratio=[(K,Q)]
    if not r.allowed(ratio):return compact
    return ratio if not compact or r.cost_bound(ratio)<r.cost_bound(compact)else compact
def compress(P):
    C,R,info=first_choices(P)
    if not C:return [],'none',{}
    if not R and r.allowed(C):return C,'carriers',info
    if not R:return [],'ineligible',info
    one=choices(R)
    parts=within(C,one)if one else None
    if parts:
        need(a.expand(parts)==P,'direct identity')
        return parts,'two-lines',info
    for kind,fn in [('freq',w.w.b.frequent),('null',w.w.b.annihilator)]:
        parts=C.copy()
        split=w.w.b.separate(R,fn(R))
        if not split or len(split)<2:continue
        for H in split:
            pkg=choices(H)
            if not pkg:break
            parts=a.merge(parts+pkg)
        else:
            if r.allowed(parts):
                need(a.expand(parts)==P,'frame identity')
                return parts,'lines-'+kind,info
    return [],'ineligible',info
def build(raw):
    bins,_=reader.table(raw);P=c.nz(bins)
    L,mode,info=compress(P)
    if L:
        need(r.allowed(L)and a.expand(L)==P,'candidate identity')
        tree=w.w.assemble(L,bins,P)
        return tree,dict(route=mode,roots=s.dump(info),active=len(P),keys=len(bins),groups=len(L),terms=sum(len(Q)for K,Q in L),
           depth=sum(len(K)for K,Q in L),quote=r.cost_bound(L),length=r.total_size(L))
    tree,h=mix.build(raw,'Stencil')
    return tree,dict(route='base-'+h['route'],roots=s.dump(info),active=len(P),keys=len(bins),groups=h['groups'],
             terms=h['terms'],depth=h['depth'],quote=h['quote'],length=h['bytes']+h['extra'])
def read(tree,table,q,cap=24576,stats=True):
    return x.read(tree,table,q,cap=cap,stats=stats)
def pilot():
    import time
    table=c.make()
    g,k=supp.matrix('repeat')
    for i,(n,_,p,qs) in enumerate(g.generate(k)):
        if i%2:continue
        raw=reader.pack(p)
        t=time.process_time()
        tree,h=build(raw)
        print(n,h,round(time.process_time()-t,3),flush=True)
        if h['route'].startswith('base-'):continue
        for q in ((1,0),(1,1),(0,1),(5,-2),(-7,9),(16,0)):
            z=read(tree,table,q)
            print(q,z['outcome'],z['credits'],len(z['visits']),end=' / ')
        print()
if __name__=='__main__':pilot()
