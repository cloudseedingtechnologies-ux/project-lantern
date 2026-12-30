"""Tie-even and sparse pair-sum side table on the development set only."""
from pathlib import Path
import os,sys,time,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from coded import *
from intake import save,dump
from witness import jlines
def run(src,where,kind):
    need(kind in ('main','sensitivity'),'development only')
    where.mkdir(mode=0o700)
    poly=coeffs(src)
    for k,rs,qs in blocks(kind):
        if k[0]=='permuted':continue
        st=Bank(rs,poly,'canonical','base')
        st.geo=refine(st.geo)
        inputs=list(st.queries(qs));table=[]
        vs=[r[2] for r in sorted(rs,key=lambda r:(r[2],r[0],r[1],r[3]))]
        for bits in (1,2,3,4):
            side=Coded(vs,st,bits)
            for x in inputs:
                old,route,z=pick(st,x,side)
                table.append(dict(key=x.key,old=old,method=route,bits=bits,hex=payload(z) if z else None))
        name='_'.join(map(str,k))
        save(where/(name+'.jsonl'),jlines(table))
        print(k,st.sw,[(b,sum(r['old']=='PASS' for r in table if r['bits']==b),sum(r['hex'] is None for r in table if r['bits']==b)) for b in range(1,5)],flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
