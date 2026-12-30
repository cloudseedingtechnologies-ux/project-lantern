"""Development-only sweep with separate cost attribution."""
from pathlib import Path
import os,sys,time,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from planes import *
from intake import save,dump
from witness import jlines
def run(src,where,kind):
    need(kind in ('main','sensitivity'),'development only')
    where.mkdir(mode=0o700)
    poly=coeffs(src)
    for k,rs,qs in blocks(kind):
        t0=time.process_time()
        st=Bank(rs,poly,'canonical','base')
        st.geo=refine(st.geo)
        if not st.sw:st.pairs=[]  # discard unproductive split for this probe
        t1=time.process_time()
        inputs=list(st.queries(qs))
        t2=time.process_time()
        def check(x,bits,sketch):
            f=fit(st,x,x.R,x.Vq,sketch)
            old,t,z=choose(st,x,f)
            return dict(key=x.key,old=old,method=t,bits=bits,hex=payload(z) if z else None)
        table=[check(x,0,None) for x in inputs]
        times=[t1-t0,t2-t1,time.process_time()-t2]
        for bits in (1,2,3,4):
            t=time.process_time()
            vs=[r[2] for r in sorted(rs,key=lambda r:(r[2],r[0],r[1],r[3]))]
            side=Residual(vs,st,bits)
            t3=time.process_time()
            table.extend(check(x,bits,side) for x in inputs)
            times.append([bits,t3-t,time.process_time()-t3])
        name='_'.join(map(str,k))
        save(where/(name+'.jsonl'),jlines(table));dump(where/(name+'.json'),times)
        print(k,st.sw,[(b,sum(r['old']=='PASS' for r in table if r['bits']==b),sum(r['hex'] is None for r in table if r['bits']==b)) for b in range(5)],flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
