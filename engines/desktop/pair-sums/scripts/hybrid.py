"""Original-priority receiver. The optional proposer uses only key features and prior decisions.
The receiver runs on stored integer witnesses, including adverse proposals.
"""
import sys,os,json,time,gzip
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compact import *
from witness import save,dump,jlines
from collections import Counter

def standard_columns(st):
    need(len(st.blobs)==6489 and not st.slots,'D64 only')
    columns=[[] for _ in range(6489)]
    for i,((a,sparse),axes) in enumerate(zip(st.keys,st.ax,strict=True)):
        for j,x in enumerate(mono(a,6)):
            if x:columns[j].append((i,x))
        for j,x in enumerate(mono(a,4)):
            if x:
                for k,y in axes:columns[84+j*183+k].append((i,x*y))
    st.columns=columns

def secondary(st,x,f,Z,energies,level):
    """Use the directional error only for a still-undecided result."""
    g=st.side
    status=ball(st,x,f,Z)
    if level==0 or status!='HOLD':return status,0
    need(g.cov and len(g.cov)==len(energies),'missing residual matrices')
    B,b,lo,hi=ingredients(st,x,f,Z)
    tail=K*f.units*ceilroot((st.n*E)**2*st.geo.L)
    lo-=tail;hi+=tail
    ell=K*f.rem
    basis=[quad(B,G) for G in g.cov]
    h=K*sum(ceilroot(r*t) for r,t in zip(energies,basis,strict=True))
    if lo>=0 and b+2*h+ell**2<=lo**2:return 'PASS',1
    if b>h and (b-h)**2>b*hi*hi:return 'MISS',1
    if level==2 and len(energies)==1:
        c=K*ceilroot(energies[0]);L=g.L[0];t=basis[0]
        u=sq([dot(row,B) for row in g.cov[0]])
        if lo>=0 and upper_sq(b,c,L,t,u)<=lo*lo:return 'PASS',2
        if strict_miss(b,c,L,t,u,hi):return 'MISS',2
        return 'HOLD',2
    return 'HOLD',1

def regional(st,x,r,Vf,expanded):
    a=dot(st.m,r);a2=st.n*sum(m*d*d for m,d in zip(st.m,r,strict=True))-a*a
    need(a2>=0,'centered coefficient energy')
    hat=[st.n*y+a*u for y,u in zip(Vf,st.U)]
    energies=[]
    return Bundle(*st.side.adjust(st,r,a,a2,hat,expanded=expanded,record=energies),st.side.units),energies

def assess_delivery(st,x,f,g,energy,level):
    for family,c,ell in [('code',g,energy),('base',f,[])]:
        for t in (100,99):
            Z=replace(st,x,c,t)
            if secondary(st,x,c,Z,ell,level if ell else 0)[0]=='PASS':
                return family+('_mean' if t==100 else '_tilted'),payload(Z)
    return 'HOLD',None

def pilot(src,dest,settings,level=2,allrungs=None,side_class=Small,ols=False):
    from delta import Delta
    dest.mkdir(mode=0o700)
    poly=coeffs(src);log=[]
    for k,rs,qs in itertools.chain(blocks('main'),blocks('sensitivity')):
        if k[0]=='permuted':continue
        st=Bank(rs,poly,'canonical','base',upper=spectral_cap)
        vs=[r[2] for r in sorted(rs,key=lambda r:(r[2],r[0],r[1],r[3]))]
        reduce_geo(st)
        data=list(st.queries(qs));live=[];opt=None
        for x in data:
            a,a2,f=base_stats(st,x)
            if ball(st,x,f,x.Z)!='PASS':live.append((x,f))
        if not live:continue
        ds=[delta_byte(vs[i],vs[j]) for i,j in st.pairs] if st.sw else []
        paired=bool(ds) and None not in ds
        options=settings[paired]
        for b in options:
            st.side=side_class(vs,st,b,b,directional=bool(level))
            expanded=list(map(st.side.expand,st.side.codes))
            for x,f in live:
                hist=[]
                g,e=regional(st,x,x.R,x.Vq,expanded)
                z,d=secondary(st,x,g,x.Z,e,level)
                mode,new=assess_delivery(st,x,f,g,e,level) if z!='PASS' else ('old',payload(x.Z))
                orig=z
                if z=='HOLD':
                    if opt is None:standard_columns(st);opt=Delta(st)
                    cap=len(st.pairs) if paired else len(st.m)
                    for rung,ids,w in opt.propose(x.R,cap,allrungs or (1,2,4,8,12,16,24,32,48,64,80,96,112,128,160,192,224,256,320,384,448,512),ols=ols):
                        g,e=regional(st,x,*st.residual(x,ids,w),expanded)
                        z,d=secondary(st,x,g,x.Z,e,level)
                        hist.append([len(ids),z,d])
                        if z!='HOLD':break
                log.append(dict(key=x.key,bits=b,paired=paired,base=orig,result=z,hist=hist,initial_delivery=mode))
        print(k,len(live),len(log),flush=True)
    save(dest/'out.jsonl',jlines(log))
if __name__=='__main__':
    pilot(Path(sys.argv[1]),Path(sys.argv[2]),((2,3,4),(2,3,4)),int(sys.argv[3]))
