"""Benchmarks run one at a time. No model or hardware throughput claims."""
import csv,json,time,resource,hashlib,sys,runpy,os
from pathlib import Path
from fractions import Fraction
R=runpy.run_path('refine.py');A=R['A'];G=A['G']
legacy=runpy.run_path('legacy.py')
budgets=(16,32,64,128,256,512,1024)
ORD=['order_'+a for a in A['O']['KINDS'] if a!='natural']
METHODS=['graph','legacy','base',*ORD,'global','two','four','eight','adaptive','hull','discrete','filtered','exact','gauge','rank1','rank2','rank4','select','combo']
fields='dataset row geometry n seed D exact B method upper gap pass unsafe peak retained steps generated bands gram charges edge_visits forced splits pruned cutoff failed_cap proj_ops support_calls support_dp support_terms dp_fallback capacity loss where worst_credit passes debit cpu_ns wall_ns rss_kib'.split()
def method(name,p,D,b,old):
    if name=='graph':return G['search'](p,D,b)
    if name=='legacy':return old(p,D,b)
    if name=='select':return R['selective'](p,D,b)
    if name.startswith('order_'):return A['evaluate'](p,D,b,'base',name[6:])
    return A['evaluate'](p,D,b,name,('predicted' if name=='combo' else 'natural'))
def write(dataset,methods,bs,file,verify=None):
    P={x['id']:x for x in map(json.loads,open(dataset+'.jsonl'))}
    original={x['row']:x['prev'] for x in map(json.loads,open('original-labels.jsonl'))}
    cases=list(map(json.loads,open(dataset+'-truth.jsonl')))
    with legacy['pinned']() as old:
        c=csv.DictWriter(file,fieldnames=fields,lineterminator='\n')
        c.writeheader()
        start=time.process_time()
        for name in methods:
            t0=time.process_time()
            for b in bs:
                wins=0
                for r in cases:
                    p=P[r['id']];D=r['D'];truth=r['exact']
                    wall=time.perf_counter_ns();begin=time.process_time_ns()
                    score,st=method(name,p,D,b,old)
                    cpu=time.process_time_ns()-begin;ns=time.perf_counter_ns()-wall
                    passed=score is not None and score<=0
                    wins+=passed
                    data={k:st.get(k,0) for k in fields}
                    data.update(dataset=dataset,row=r['row'],geometry=p['kind'],n=p['n'],seed=p['seed'],D=D,exact=truth,
                       B=b,method=name,upper=score,gap='' if score is None else score-truth,unsafe=int(passed and truth>0),
                       cpu_ns=cpu,wall_ns=ns,rss_kib=resource.getrusage(0).ru_maxrss)
                    data['pass']=int(passed)
                    c.writerow(data)
                    if score is not None and score<truth or (name!='legacy' and data['peak']>b):
                        file.flush();raise AssertionError(data)
                    if name=='legacy' and b==256 and dataset=='original' and score!=original[r['row']]:
                        raise AssertionError(('historical',data,original[r['row']]))
                    if verify is not None:
                        registered=next(verify)
                        for k in fields[:-3]:
                            if str(data[k] if data[k] is not None else '')!=registered[k]:raise ValueError((name,k,r,data[k],registered[k]))
                file.flush()
                if b==256:print(name,b,wins,end=' ',flush=True)
            print('cpu',round(time.process_time()-t0,3),flush=True)
        print('total CPU',time.process_time()-start)
if __name__=='__main__':
    dataset=sys.argv[1]
    names=sys.argv[2].split(',') if len(sys.argv)>2 else METHODS
    with open(dataset+'-campaign.csv','x') as out:write(dataset,names,budgets,out)
