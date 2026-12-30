"""Exploratory review. Frozen Early (row-aware) and Relift with two alternate sealers."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import motifs as m
from motifs import x,c,w,s,g,r,reader,need,a
def build(raw,t,table=None):
    if t in ('Project','Relift','RayBank','Ladder','Subspace'):
        v,z=g.build(raw,table,t)
        return v,dict(route=z['route'],active=z['active'],keys=z['keys'],terms=z['terms'],depth=z['depth'],
            groups=z['groups'],bytes=z['bytes'],extra=z['extra_bytes'],directions=z['candidates'],
            stored=z['stored'],lifted=z['terms_alt'],peeled=0,left=0,reverse='',quote=z['quote'])
    if t=='Early':
        v,z=r.build(t,raw)
        return v,dict(route=z['route'],active=z['active'],keys=z['keys'],terms=z['terms'],depth=z['depth'],
            groups=z['groups'],bytes=z['bytes'],extra=0,directions='',stored='',lifted='',peeled=0,left=0,reverse='',quote=z['quote'])
    need(t in ('RawChoice','Stencil'),'supplemental variant')
    v,z=build(raw,'Relift')
    if v[0]!=3 or z['directions']+int.from_bytes(v[4:24],'little').bit_count()<6:return v,z
    if t=='RawChoice':
        alt,info=build(raw,'Early')
        if alt[0]!=4:return v,z
        info.update(route='physical',directions=z['directions'])
        return alt,info
    bins,_=reader.table(raw)
    P=c.nz(bins)
    dirs=x.roots(P)
    packs,info=m.repair(P,dirs)
    if not packs:return v,z
    out=w.w.assemble(packs,bins,P)
    z.update(route='stencil',depth=sum(len(K)for K,_ in packs),groups=len(packs),quote=r.cost_bound(packs),
        bytes=r.total_size(packs),terms=sum(len(R)for _,R in packs),extra=0,stored=0,
        lifted=0,peeled=info['peeled'],left=info['left'],reverse=info['reverse'])
    return out,z
def read(t,tree,table,q,stats=True):
    if t=='Early':return r.read('Early',tree,table,q,stats=stats)
    if t in ('RawChoice','Stencil'):return x.read(tree,table,q,stats=stats)
    return g.read(t,tree,table,q,stats=stats)
if __name__=='__main__':
    gen,k=g.matrix('grid')
    for name,f,rows,qs in gen.generate(k):
        raw=reader.pack(rows)
        for t in ('Early','RawChoice','Stencil'):
            tree,z=build(raw,t)
            print(name,t,z['route'],z['stored'],z['peeled'],z['depth'],z['terms'],z['bytes'],flush=True)
