"""Measured CPU on in-memory backing. Includes simulation and output checks. Excludes table setup from lookup times."""
from pathlib import Path
import csv,json,time,statistics,sys
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from archive33 import inputs,rows,H,need,W,compile_archive
from service import traces,table
from bounded import test
def measure():
    s=inputs();r=rows(s);sets={}
    idx={(a['trace'],a['width'],a['policy'],a['mode']):a for a in csv.DictReader((R/'data/bounded.csv').read_text().splitlines()) if a['test']=='firefly'}
    results=[]
    def bench(rep,item,k,fn,*args):
        t=time.perf_counter_ns();a=time.process_time_ns()
        d=fn(*args)
        z=time.process_time_ns()-a;wall=time.perf_counter_ns()-t
        results.append(dict(repeat=rep,kind=item,trace=k[0],width=k[1],policy=k[2],mode=k[3],cpu_ns=z,elapsed_ns=wall))
        return d
    seq=list(traces(s))
    for rep in range(3):
        for w in ((0,)+W)[rep:]+((0,)+W)[:rep]:
            b,h,z=bench(rep,'build',('-',str(w),'-','-'),compile_archive,r,s,w)
            need(b==(R/('data/b%d.bin'%w)).read_bytes(),'pack')
            sets[w]=(b,(bytes.fromhex(h),H(r)),r)
        for tr,ev in seq:
            arms=[('packed','direct'),('slot','direct'),('slot','w64'),('slot','t64'),('slot','t16')]
            for p,m in arms[rep:]+arms[:rep]:
                k=(tr,'0',p,m)
                d=bench(rep,'lookup',k,test,'firefly',s,tr,ev,'0',p,m,sets[0])
                need(all(str(v)==idx[k][f]for f,v in d.items()),'meter')
    sys.stdout.buffer.write(table(results))
def stats():
    a=list(csv.DictReader((R/'data/raw-times.csv').read_text().splitlines()))
    need(len(a)==111,'clocks')
    cols='kind trace width policy mode'.split()
    out=[]
    for k in sorted(set(tuple(r[i]for i in cols)for r in a)):
        g=[r for r in a if tuple(r[i]for i in cols)==k]
        need(len(g)==3 and {r['repeat']for r in g}=={'0','1','2'},'rounds')
        x=[int(r['cpu_ns'])for r in g]
        out.append(dict(**dict(zip(cols,k)),median_ns=statistics.median(x),minimum=min(x),maximum=max(x),
                         elapsed_median_ns=statistics.median(int(r['elapsed_ns'])for r in g)))
    sys.stdout.buffer.write(table(out))
if __name__=='__main__':measure() if '--clock'in sys.argv else stats()
