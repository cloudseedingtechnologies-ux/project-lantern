"""Competitive raw-value baseline. Reads every stored value on each query.
No feature dictionary, no checkpoint labels. Same T30 weights and integer norm test.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from pair_sum import *
class Raw:
    def __init__(self,rs,poly):
        need(0<len(rs)<=512 and 0<sum(m for a,b,v,m in rs)<=1024,'length')
        for a,b,v,m in rs:
            need(type(m)==int and m>0 and (len(a),len(b),len(v))==(3,61,64) and all(type(t)==int for t in a+b+v)
                 and max(map(abs,a))<=8 and sum(map(abs,b))<=4 and max(map(abs,v))<=16,'values')
        self.keys=[key_el((a,b)) for a,b,v,m in rs];self.m=[m for a,b,v,m in rs]
        self.n=sum(self.m);self.ax=[lift(s) for _,s in self.keys];self.poly=poly
        self.v=[pack(v)*m for a,b,v,m in rs];self.U=unpack(sum(self.v),64)
        self.geo=SimpleNamespace(L=(128*self.n)**2)
    def run(self,qs,retain=True):
        prior=None
        for key,u,d in qs:
            t,g=key[-2:]
            need(len(u)==3 and len(d)==61 and all(type(x)==int for x in (*u,*d,t,g)) and
                 t in (1,2) and sum(map(abs,u))<=4*t and max(map(abs,d))<=4 and g in (0,1,2,4,8,16),'question')
            signature=(t,tuple(u),tuple(d))
            if prior!=signature:
                major=[dot(a,u) for a,_ in self.keys]
                minor=[sum(d[j]*x for j,x in sparse) for a,sparse in self.keys]
                if retain:
                    core=[scalar_poly(self.poly[t,6],v)<<23 for v in major]
                    aux=[scalar_poly(self.poly[t,4],v)<<10 for v in major]
                prior=signature
            P=[expgrid(8*a+g*b) for a,b in zip(major,minor)]
            D=dot(self.m,P);need(D>self.n*E and min(P)>0 and 16*D<1<<127,'weight lanes')
            num=unpack(dot(P,self.v),64)
            f=Bundle([self.n*v for v in num],0)
            x=SimpleNamespace(D=D)
            old='NONE';orig=None
            if retain:
                beta=axis(g,d)
                q=[a+l*sum(beta[j]*v for j,v in h) for a,l,h in zip(core,aux,self.ax)]
                mass=dot(self.m,q)
                need(mass>0 and 16*sum(abs(v)*m for v,m in zip(q,self.m))<1<<127,'base lanes')
                orig=tuple(cast(v,16*mass) for v in unpack(dot(q,self.v),64))
                old=ball(self,x,f,orig)
            z=orig if old=='PASS' else None
            if old in ('NONE','MISS'):
                trial=tuple(cast(v,16*D) for v in num)
                if quality(self,x,f,trial,200):z=trial
            yield dict(key=key,old_hex=payload(orig) if orig else None,original=old,hex=payload(z) if z else None)

def direct_reference(src,dst,seeds=SEED_PATH):
    dst.mkdir(mode=0o700)
    a=[];b=[];t0=time.process_time();poly=coeffs(src)
    for key,rs,qs in corpus('all',seeds):
        st=Raw(rs,poly)
        a.extend(st.run(qs));b.extend(st.run(qs,False))
    save(dst/'raw_keep.jsonl',jlines(a));save(dst/'raw_new.jsonl',jlines(b))
    print('direct raw',len(a),Counter(x['original'] for x in a),sum(v['hex'] is None for v in a+b),
           'seconds',round(time.process_time()-t0,3))
if __name__=='__main__':
    os.umask(0o077);direct_reference(Path(sys.argv[1]),Path(sys.argv[2]))
