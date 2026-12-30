"""Reconcile credited operations, per-family shifts, timings and paired identity counts."""
from pathlib import Path
import csv,json,math,sys,statistics
from collections import defaultdict,Counter
B=Path(__file__).resolve().parent
def read(s):return json.loads(Path(s).read_bytes())
def rows(s):return list(csv.DictReader(Path(s).open()))
def quant(v,p):return sorted(v)[math.ceil(p*len(v))-1]
def out(p,v):
    with Path(p).open('x',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(v[0]));w.writeheader();w.writerows(v)
def summary(target):
    tables=[];results=[];host=[]
    for panel in ('fresh','balanced','history'):
        base=B/panel
        a=read(base/'results.json');t=rows(base/'ledger.csv');groups=defaultdict(dict)
        times=defaultdict(list)
        for r in t:
            groups[r['method']][int(r['query_number'])]=r
        for r in rows(base/'host.csv'):times[r['method']].append(int(r['elapsed_ns']))
        for m,g in groups.items():
            s=a['all'][m]
            if sum(int(x['credits'])for x in g.values())!=s['credits']:raise ArithmeticError()
            f={'panel':panel,'method':m,**{k:s[k]for k in ('n','delivered','zero','impossible','changed','lost','gained','credits','div','p50','p95','p99','peak','gates','visits','rom','checked_intervals','corners','shortened','max_ppq')}}
            f.update(saves_vs_fixed_pct=round(100*(1-s['credits']/a['all']['fixed']['credits']),5),
                     saves_vs_legacy_pct=round(100*(1-s['credits']/a['all']['legacy']['credits']),5))
            tables.append(f)
            h=times[m];host.append(dict(panel=panel,method=m,n=len(h),p50_us=quant(h,.5)/1000,p95_us=quant(h,.95)/1000,p99_us=quant(h,.99)/1000,
                         sum_ns=sum(h),delivered_per_instrumented_s=round(1e9*s['delivered']/sum(h),3)))
        fx=groups['fixed'];allset=list(fx)
        subsets={'all':allset,'low_q':[i for i in allset if abs(int(fx[i]['q']))<=7],
                 'high_q':[i for i in allset if abs(int(fx[i]['q']))>7]}
        if panel!='history':
            for fam in sorted({x['family']for x in fx.values()}):
                ix=[i for i in allset if fx[i]['family']==fam]
                subsets['family_'+fam]=ix
                if fam in ('bridge','threeway'):
                    subsets[fam+'_first']=[i for i in ix if i%4==0]
                    subsets[fam+'_rest']=[i for i in ix if i%4]
            if panel=='fresh':subsets['ex_controls']=[i for i in allset if fx[i]['family']not in ('tiny','zero')]
        for k,v in subsets.items():
            for u,m in [('legacy','joint'),('fixed','adaptive'),('reuse','joint'),('fixed','reuse'),('fixed','joint')]+([('joint','screen')]if panel=='balanced'else []):
                x,y=groups[u],groups[m];ds=defaultdict(int);cc=Counter();start=0;end=0
                for i in v:
                    if x[i]['raw']!=y[i]['raw']or x[i]['q']!=y[i]['q']or x[i]['tree']!=y[i]['tree']:raise ValueError('pair')
                    b=int(x[i]['credits']);c=int(y[i]['credits']);ds[x[i]['stream']]+=b-c;cc[b-c]+=1
                    start+=b;end+=c
                results.append(dict(panel=panel,subset=k,baseline=u,variant=m,requests=len(v),streams=len(ds),before=start,after=end,
                    saving_pct=round(100*(1-end/start),5),cheaper=sum(n for z,n in cc.items()if z>0),dearer=sum(n for z,n in cc.items()if z<0),
                    equal=cc[0],extra_two=cc[-2],cheaper_streams=sum(z>0 for z in ds.values()),dearer_streams=sum(z<0 for z in ds.values()),
                    equal_streams=sum(z==0 for z in ds.values()),worst_credit_change=-min(cc),best_credit_change=-max(cc)))
    out(target/'Lantern_v26_Scores.csv',tables);out(target/'paired_effects.csv',results)
    if target==B:out(target/'instrumented_cpu.csv',host)
if __name__=='__main__':summary(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else B)

