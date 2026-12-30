"""A weighted antipodal contrast. No equal-mass assumption inside a pair.
Specialized to complete signed-unit sum partitions. Fail closed outside that domain.
"""
from pathlib import Path
import sys,os,time,math
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'weighted'),str(ROOT/'study'),str(ROOT/'confirm')]
from angle import *
from route import scenarios

def symbol(t):
    need(type(t)==int and 0<=t<=128,'sum byte')
    v=[0]*64
    if t:v[(t-1)%64]=1 if t<=64 else -1
    return v

def partition(vs):
    # The equality constraint for the old theorem is deliberately absent.
    # Only the structural partition finder is reused. No old pair guard runs.
    pairs=canonical_pairs([(None,None,v,1) for v in vs])
    if sorted(itertools.chain.from_iterable(pairs))!=list(range(len(vs))):return []
    if any(delta_byte(vs[i],vs[j]) is None for i,j in pairs):return []
    return pairs

class Projection:
    def __init__(self,vs,st,bits=4,center=True):
        pairs=partition(vs)
        need(bits in (0,4) and pairs,'need complete signed-sum pairs')
        self.deltas=bytes(delta_byte(vs[i],vs[j]) for i,j in pairs)
        self.d=[st.m[i]-st.m[j] for i,j in pairs]
        self.center=center
        if not center:self.d=[0]*len(pairs)
        self.B=max(1,sq(self.d))
        self.bits=bits;self.units=2*self.B
        self.paired=True
        self.codes=[];e=[]
        for (i,j),t in zip(pairs,self.deltas,strict=True):
            vi=vs[i]
            if bits:
                code,x=Half.encode(vi,bits)
                need(len(code)==8*bits and Half.expand(code)==pack(x),'bad midpoint')
                self.codes.append(code)
            else:x=symbol(t)
            e.append([2*y-z for y,z in zip(vi,x,strict=True)])
        self.nbytes=len(pairs)*(1+8*bits)
        self.cross=[]
        M=[dot(v,self.d) for v in zip(*e)]
        G=gram(e,[1]*len(e))
        G=[[self.B*z-a*b for z,b in zip(row,M,strict=True)] for row,a in zip(G,M,strict=True)]
        self.cov=[G];self.L=[spectral_cap(G)]
        # st.geo was computed for ordinary global centering. Its original
        # equal-mass split can no longer be used, including by shortcuts.
        st.pairs=list(pairs)
        st.sw=False
        st.geo=Geometry([],[],[],st.geo.L,0,0)
        direct=[2*u for u in st.U]
        for k,((i,j),t) in enumerate(zip(pairs,self.deltas,strict=True)):
            sym=symbol(t)
            dec=unpack(Half.expand(self.codes[k]),64) if bits else sym
            direct=[v-2*st.m[j]*b-self.d[k]*x for v,b,x in zip(direct,sym,dec,strict=True)]
        if center:need(M==direct,'known total mismatch')
        else:need(not any(M),'inactive projection')

    def expand_all(self):
        if self.bits:return tuple(Half.expand(z) for z in self.codes)
        return ()

    def calc(self,st,r,nVf,expanded):
        n=st.n;h=self.B
        c=[st.m[i]*r[i]-st.m[j]*r[j] for i,j in st.pairs]
        a=dot(c,self.d)
        t=[h*z-a*d for z,d in zip(c,self.d,strict=True)]
        q=n*n*(h*sq(c)-a*a)
        need(q>=0 and dot(t,self.d)==0 and n*n*sq(t)==h*q,'center')
        hat=[2*h*v+2*n*a*u for v,u in zip(nVf,st.U,strict=True)]
        for z,(_,j),b in zip(t,st.pairs,self.deltas,strict=True):
            if b:
                mult=2*st.m[j]*(h*r[j]-a)+(0 if self.bits else z)
                hat[(b-1)%64]+=n*(mult if b<=64 else -mult)
        if self.bits:
            # Use arbitrary integers on exceptional large coefficients.
            if 32*sum(map(abs,t))<1<<127:
                v=unpack(sum(z*x for z,x in zip(t,expanded,strict=True)),64)
            else:
                v=[dot(t,u) for u in zip(*(unpack(x,64) for x in expanded),strict=True)]
            hat=[y+n*x for y,x in zip(hat,v,strict=True)]
        return hat,q
    def adjust(self,st,r,a,a2,hat,tight=True,expanded=None,record=None):
        # regional() supplies n V'f + a U. First recover n V'f exactly.
        nz=[v-a*u for v,u in zip(hat,st.U,strict=True)]
        center,q=self.calc(st,r,nz,expanded)
        record.append(q)
        return center,ceilroot(q*self.L[0])

def prepare(rs,poly,bits,center=True):
    st=Bank(rs,poly,'canonical','base',side=lambda v,s:Projection(v,s,bits,center),upper=spectral_cap)
    st.arm=('weighted' if center else 'ablation')+str(bits)
    return st

def binding(st):
    side=st.side
    saved=side.cov
    try:
        side.cov=None
        meta=identity(st)
    finally:
        side.cov=saved
    coords=[v for i,row in enumerate(saved[0]) for v in row[:i+1]]
    width=next(k for k in (2,4,8) if max(map(abs,coords))<1<<(8*k-1))
    vec=b''.join(scaled_int(x,width) for x in coords)
    desc=meta['ordered_components']
    desc['residual_matrix']=[len(vec),sha(vec)]
    name=st.arm
    meta.update(arm=name,seal=phash([name,200,width,desc]),matrix_count=1,gram_width=width,
                imbalance_norm2=sq(side.d),nonzero_imbalances=sum(bool(x) for x in side.d),
                serialized_bytes=sum(v[0] for v in desc.values()))
    return meta

def begin_mass(st,x):
    data=dict(original='HOLD',method='HOLD',hex=None,code_bytes=0,
              direction_attempts=0,direction_shortcut=0,rational_shortcut=0)
    # Only constant scores are eligible for this exact shortcut. Equal
    # scores WITHIN a pair do not in general cancel for unequal masses.
    if min(x.P)==max(x.P):
        need(monotone(),'Taylor grid')
        z,mode,h,size=finish_exact(x,(st.U,st.n,'constant_score',0))
        if h and z=='MISS' and verdict(readhex(h),st.U,st.n,P)!='PASS':mode,h='HOLD',None
        data.update(original=z,method=mode,hex=h)
        return data,None,None
    a=dot(x.R,st.m)
    a2=st.n*sum(m*y*y for m,y in zip(st.m,x.R,strict=True))-a*a
    hat=[st.n*v+a*u for v,u in zip(x.Vq,st.U,strict=True)]
    base=Bundle(hat,ceilroot(a2*st.geo.L))
    old=ball(st,x,base,x.Z)
    if old=='PASS':
        data.update(original='PASS',method='old',hex=payload(x.Z))
        return data,None,None
    data.update(original=old,code_bytes=st.side.nbytes)
    expanded=st.side.expand_all()
    f,e=regional(st,x,x.R,x.Vq,expanded)
    step(st,x,data,f,e)
    return data,expanded,f

def block(st,asks,meta,ref=None):
    if ref is None:
        from weighted_search import WeightedPilot
        solver=WeightedPilot(st)
    trial=[];w=[]
    for x,(key,u,d) in zip(st.queries(asks),asks,strict=True):
        uid=query_identity(meta['seal'],x,u,d)
        need(key==x.key,'identity')
        s,expanded,f=begin_mass(st,x)
        s['initial']=s['original']
        if ref is not None:
            tag,ids,hist=next(ref);need(tag==uid,'binding')
            if ids and st.columns is None:standard_columns(st)
            commit(st,x,s,expanded,ids,hist)
        elif s['hex'] is None and f is not None:
            ids,hist=solver.generate(x,s,expanded,f)
        else:ids=[];hist=[]
        if s['hex']:readhex(s['hex'])
        need((s['method']=='HOLD')==(s['hex'] is None),'hold')
        if s['hex'] is not None:
            need((s['original']=='PASS' and s['hex']==payload(x.Z)) or
                 (s['original']=='MISS' and s['hex']!=payload(x.Z)),'wrong change')
        trial.append(dict(key=key,id=uid,seal=meta['seal'],old_hex=payload(x.Z),**s,terms=len(ids),
                          attempted=sum(k for k,_ in hist),rungs=len(hist)))
        w.append([uid,ids,hist])
    return trial,w,dict(solver.cost) if ref is None else {}

def panels(scope):
    if scope=='imbalance':
        for k,rs,qs in scenarios():
            if any(sum(m==a for *_,m in rs)%2 for a in set(x[-1] for x in rs)):
                yield k,rs,qs
    elif scope=='external':
        from stress_inputs import third
        yield from third()
    elif scope=='equal':
        for k,rs,qs in corpus('all',ROOT/'receipts/extension.json'):
            if len(set(x[-1] for x in rs))==1 and partition([r[2] for r in sorted(rs,key=lambda r:(r[2],r[0],r[1],r[3]))]):
                yield k,rs,qs
    else:raise ValueError(scope)

def run_set(src,out,scope,bits,ref=None,center=True):
    out.mkdir(mode=0o700)
    poly=coeffs(src)
    replay=iter(map(json.loads,gzip.decompress(ref.read_bytes()).splitlines())) if ref else None
    rows=[];w=[];states=[];times=[]
    for prefix,rs,qs in panels(scope):
        t0=time.process_time_ns()
        st=prepare(rs,poly,bits,center);meta=binding(st)
        states.append(dict(key=prefix,**meta))
        t1=time.process_time_ns()
        a,b,c=block(st,qs,meta,replay)
        times.append(dict(key=prefix,prep=t1-t0,answer=time.process_time_ns()-t1,work=c))
        rows+=a;w+=b
    need(rows,'empty panel')
    raw=jlines(w)
    if ref:need(next(replay,None) is None and raw==gzip.decompress(ref.read_bytes()),'trailing trace')
    save(out/'decisions.jsonl',jlines(rows));save(out/'states.jsonl',jlines(states))
    save(out/'witness.jsonl.gz',gzip.compress(raw,mtime=0))
    dump(out/'timing.json',times)
    dump(out/'decision_lock.json',dict(decisions=sha(jlines(rows)),witness_uncompressed=sha(raw),states=sha(jlines(states)),records=len(rows)))
    print(scope,bits,len(rows),Counter(t['method'] for t in rows),max(t['terms'] for t in rows),flush=True)

if __name__=='__main__':
    import argparse
    os.umask(0o077)
    p=argparse.ArgumentParser()
    p.add_argument('sources',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('scope',choices=['imbalance','external','equal'])
    p.add_argument('bits',type=int,choices=[0,4])
    p.add_argument('--ref',type=Path)
    p.add_argument('--ablation',action='store_true',help='disable mass projection, keep the weighted contrast')
    a=p.parse_args()
    run_set(a.sources,a.out,a.scope,a.bits,a.ref,not a.ablation)
