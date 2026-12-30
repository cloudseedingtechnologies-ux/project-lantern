"""Development ablation of scalar-only guards. No access to dense labels."""
from pathlib import Path
import os,sys,time,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compact import *
from intake import save,dump
from witness import jlines

def sweep(src,out):
    out.mkdir(mode=0o700);poly=coeffs(src)
    for k,rs,qs in itertools.chain(blocks('main'),blocks('sensitivity')):
        if k[0]=='permuted':continue
        st=Bank(rs,poly,'canonical','base')
        vs=[r[2] for r in sorted(rs,key=lambda r:(r[2],r[0],r[1],r[3]))]
        st.geo=refine(st.geo);reduce_geo(st)
        data=list(st.queries(qs))
        result=[];stats=[]
        for b in (1,2,3,4):
            st.side=Small(vs,st,b,b)
            options=[(None,True)]+([(None,False),(4,False)] if len(st.side.L)>1 and b==3 else [])
            for hi,tight in options:
                if hi:st.side=Small(vs,st,b,b,hi)
                items=[dict(key=x.key,bits=b,hi=hi,tight=tight,**route(st,x,tight=tight)) for x in data]
                result+=items
                stats.append((b,hi,tight,sum(v['old']=='PASS' for v in items),sum(v['hex'] is None for v in items)))
        save(out/('_'.join(map(str,k))+'.jsonl'),jlines(result))
        print(k,st.sw,stats,flush=True)
if __name__=='__main__':sweep(Path(sys.argv[1]),Path(sys.argv[2]))
