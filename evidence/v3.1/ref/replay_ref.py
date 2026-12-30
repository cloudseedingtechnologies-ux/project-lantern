"""EE3.1 reference only. CPU, no network, standard library. Code is loaded from pinned parents."""
from pathlib import Path
import collections, csv, json, sys, io, hashlib, runpy, time, platform
R=Path(__file__).resolve().parent
def sha(x):return hashlib.sha256(x).hexdigest()
def need(v,msg):
    if not v:raise ValueError(msg)
def tick():return time.perf_counter_ns(),time.process_time_ns()
def dumps(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def table(rows):
    buf=io.StringIO()
    w=csv.DictWriter(buf,list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode('ascii')
def main():
    start=tick()
    perf=[]
    def span(stage,begin,panel='',name='',q=''):
        now=tick()
        perf.append(dict(stage=stage,panel=panel,name=name,q=q,wall_ns=now[0]-begin[0],cpu_ns=now[1]-begin[1]))
    need(sha((R/'freeze.json').read_bytes())=='568c1996394cb75f46014a24fdf26b7d39b16e5f26771540794e0221bec92851','freeze')
    need(sha((R/'draw.json').read_bytes())=='b31a73493dc3c376d8ad0d910ee5811bf16c53ce99ceba55a9a170680cea034d','draw')
    pins=json.loads((R/'freeze.json').read_bytes())['sha256']
    for f,d in pins.items():need(sha((R/f).read_bytes())==d,'pin '+f)
    I,O,S=[runpy.run_path(str(R/f))for f in ('inputs.py','oracle.py','second.py')]
    span('setup',start)
    # Distinguish file ingestion and generation from the two independent raw traversals.
    at=tick()
    streams=list(I['records']())
    span('source_and_generation',at)
    truth=[]
    families=collections.defaultdict(collections.Counter)
    stats=collections.defaultdict(collections.Counter)
    for p,n,b,order,f in streams:
        digest=sha(b)
        need(O['grouped'].cache_info().currsize<=1,'cache size')
        at=tick()
        g1=O['grouped'](b)
        span('oracle_raw',at,p,n)
        at=tick()
        g2=S['groups'](b)
        span('verifier_raw',at,p,n)
        need(g1==tuple((k,m,tuple(a)) for k,m,a in g2),'key summary')
        for a in [families[p+'/'+f],stats[p]]:
            a['streams']+=1
            a['raw_bytes_each_pass']+=len(b)
            a['raw_rows_each_pass']+=len(b)//10
            a['occupied_keys']+=len(g1)
        for pos,q in enumerate(order,1):
            at=tick()
            o=O['decide'](b,q)
            span('oracle_numeric',at,p,n,q)
            v=o['verdict']
            w=tuple(int(t,16)for t in o['words'].split())
            need(v in ('YES','IMPOSSIBLE') and len(w)==4,(n,q,o))
            at=tick()
            v2=S['check'](g2,q,(v,w))
            span('verifier_numeric',at,p,n,q)
            need(v==v2,(p,n,q,v,v2))
            truth.append(dict(panel=p,name=n,raw=digest,q=q,**o,position=pos,family=f))
            for a in [families[p+'/'+f],stats[p]]:
                a[v]+=1
                a['queries']+=1
                a['nearest_words']+=4
                a['negative_zero']+=w.count(0x8000)
                a['positive_zero']+=w.count(0)
                a['oracle_%d'%o['bits']]+=1
                a['key_terms_per_final_pass']+=len(g1)
                a['oracle_key_terms_all_passes']+=len(g1)*(O['BITS'].index(o['bits'])+1)
    need(len(truth)==3072,'all requested')
    data=table(truth)
    costs=table(perf)
    totals=collections.defaultdict(collections.Counter)
    for d in perf:
        sec=d['panel'] or 'all'
        totals[sec+'/'+d['stage']].update({f:d[f]for f in ('wall_ns','cpu_ns')})
    timing=dict(single_run=True,platform=platform.platform(),python=sys.version,stages=totals,csv_sha256=sha(costs))
    summary=dumps(dict(panel=stats,family=families,checks=len(truth),independent_reader_bits=S['B'],truth_sha256=sha(data),
                       dual_readers_agree=True,validator_weight_cache=S['weight'].cache_info()._asdict(),oracle_powers_cache=O['powers'].cache_info()._asdict()))
    stable={'truth.csv':data,'summary.json':summary}
    if sys.argv[1:]==['--create']:
        for file,obj in {**stable,'cost.csv':costs,'cost.json':dumps(timing)}.items():
            with (R/file).open('xb')as h:h.write(obj)
    elif sys.argv[1:]==['--timing']:
        print(dumps(timing).decode(),file=sys.stderr)
    else:need(not sys.argv[1:],'bad flags')
    for f,x in stable.items():need((R/f).read_bytes()==x,f)
    costlog=(R/'cost.csv').read_bytes()
    t=json.loads((R/'cost.json').read_bytes())
    need(t['csv_sha256']==sha(costlog),'timing log')
    rec=collections.defaultdict(collections.Counter)
    for d in csv.DictReader(costlog.decode().splitlines()):
        rec[(d['panel']or'all')+'/'+d['stage']].update({f:int(d[f])for f in ('wall_ns','cpu_ns')})
    need(rec==t['stages'],'stage timing totals')
    sys.stdout.buffer.write(summary)
if __name__=='__main__':main()
