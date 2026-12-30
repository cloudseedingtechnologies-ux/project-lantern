"""Explicit post hoc screen on the fresh-panel refusals. No revision of the frozen test."""
import sys,os,math,gzip
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'cap'))
from batch import series,L
from orient_select import *
def opts(st,x):
    state=problem(st,x)
    obj,b,e,f,plan,y,v,G,Y,t=state
    for step in range(16+1):
        balance=step/16
        ids,r,a,h,err=force(plan,y,v,-1,128,balance)
        scale=np.linalg.norm(err)/math.sqrt(max(1e-20,1-h@h))
        miss=[];precise=[];passes=[]
        for i in range(17):
            tilt=i/16
            c=np.linalg.solve(r,a+tilt*scale*h)
            pc=integer(plan,ids,c)
            if not pc:continue
            z=grade(st,x,b,e,*pc)
            if z['original']=='MISS':miss.append(i)
            if z['hex']:passes.append(i)
            z2=grade(st,x,{**b,'original':'MISS'},e,*pc)
            if z2['hex']:precise.append(i)
        yield balance,miss,precise,passes
if __name__=='__main__':
    records=map(L.json.loads,gzip.open(ROOT/'cap/further/decisions.jsonl.gz'))
    keys={tuple(r['key']) for r in records if r['hex'] is None and r['key'][0]=='original'}
    for label,head,rs,qs in series('further'):
        picked=[q for q in qs if q[0] in keys]
        if not picked:continue
        st,meta=L.seal(rs,L.coeffs(ROOT/'sources'))
        for x in st.queries(picked):
            print('input',x.key,flush=True)
            for row in opts(st,x):print(row,flush=True)
