"""Join the actual replay and CPU observations. Generate every six-horizon total."""
from pathlib import Path
from collections import Counter,defaultdict
import gzip,csv,sys,statistics,json,io
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
import study as L
C=L.C;E=L.E;Q=E.Q
def read(path):
    return csv.DictReader(gzip.open(R/path,'rt',newline=''))
def run():
    # query event stream plus two uncached controls
    cc=L.readcharges()
    cases=list(E.inputs())
    agg=defaultdict(Counter)
    stamp=defaultdict(lambda:defaultdict(Counter))
    counters=L.COUNTS+L.LOCAL+['gate2','promoted','hash_bytes','index_read','state_read','state_write','calls_over']
    def begin(panel,name,m,b,order,p):
        return (panel,name,m,b,order,p)
    def tags(row):
        return begin(row['panel'],row['name'],row['method'],int(row['b']),row['order'],row['policy'])
    def records():
        for r in read('trace.csv.gz'):
            yield tags(r),int(r['n']),{k:int(r[k])for k in counters},int(r['chosen']=='D')
        for panel,name,u,raw,perm in cases:
            for m in E.methods:
                for order in L.ORDERS:
                    for n,q in enumerate(L.seq(order,perm),1):
                        t=cc[u,m][q]
                        f=dict.fromkeys(counters,0)
                        f.update({k:t[k]for k in L.COUNTS})
                        f.update(miss=1,fills=1,promoted=int(t['stage']in ('marked','refined')),gate2=int(t['attempts']==2))
                        yield begin(panel,name,m,0,order,'none'),n,f,0
    info={}
    for panel,name,u,raw,perm in cases:
        for m in E.methods:
            c=cc[u,m];d=c[1]
            initial=0 if m==L.B or not d['setup_rom'] else 16+sum((8 if v['stage']=='marked' else 4) for v in cc[u,L.B].values())
            info[name,m]=dict(streams=1,setup=d['setup'],setup_rom=d['setup_rom'],setup_div=initial,raw_input=20480,
                raw_digest=20480,packet=15872,live_summary=d['summary']+3084*(m==L.T))
    old=None;horizons=C.SIZES
    for key,n,r,delta in records():
        panel,name,m,b,order,p=key
        if key!=old:
            E.need(n==1,'n')
            old=key;group=Counter(info[name,m])
            base=76+3*(32//b)if b else 0
            group.update(initial_frame=base,index_bytes=base-76 if b else 0,
                hash_input=20480+(base-32 if b else 0),hash_count=2 if b else 1)
        pages=r['pages']+r['extra_pages']
        debit=r['credits']+r['extra']
        if b:
            E.need(r['state_read']==r['bytes_before']+47+r['block_read']+r['miss']*(r['bytes_before']-32-r['block_read']),'read')
            E.need(r['state_write']==r['bytes_after']*r['miss'],'write')
            E.need(r['hash_bytes']==r['bytes_before']-32+r['miss']*(r['bytes_after']-32),'hash')
            E.need(r['index_read']==3+r['miss']*(base-76),'index')
        E.need(r['calls_over']==int(debit>24576),'over')
        group.update({k:v for k,v in r.items()if k not in ('used','bytes_before','bytes_after')})
        group.update(hash_input=r['hash_bytes'],hash_count=1+r['miss'] if b else 0,
                     hits=1-r['miss'],calls=1,delta_writes=delta,source_gt8=int(pages>8),source_over=int(pages>15),attempts_over=int(r['attempts']>10),source_bytes=pages*512,
                     cache_page_reads=int(b>0),cache_page_writes=int(b>0)*r['miss'],raw_opens=0,any_over=int(pages>15 or debit>24576 or r['attempts']>10),with_cache_over=int(pages+int(b>0)*(1+r['miss'])>15 or debit>24576 or r['attempts']>10))
        for k,v in [('max_cache',r['bytes_after']),('max_debit',debit),('max_pages',pages),('max_attempts',r['attempts'])]:
            group[k]=max(group[k],v)
        if n in horizons:
            for pop in ('all',panel):
                a=agg[(pop,m,b,p,order,n)]
                for k,v in group.items():
                    if k.startswith('max_'):a[k]=max(a[k],v)
                    else:a[k]+=v
                a.update(final_bytes=r['bytes_after'],live_slots=r['used'])
    data=gzip.decompress((R/'timings/observations.csv.gz').read_bytes())
    E.need(E.h(data)==json.loads((R/'timings/env.json').read_text())['sha256'],'timing')
    seen=set();peaks=Counter()
    for t in csv.DictReader((R/'timings/peaks.csv').read_text().splitlines()):
        k=tags(t)[2:]
        peaks[k]=max(peaks[k],int(t['peak']))
    for r in csv.DictReader(data.decode().splitlines()):
        panel,name,m,b,order,p=tags(r);rep=int(r['rep'])
        key=tags(r)+(rep,)
        E.need(key not in seen and int(r['cpu'])==sum(int(r[k])for k in ('init','setup','reader','cache_and_loop')),'time split')
        seen.add(key)
        for pop in ('all',panel):
            d=stamp[pop,m,b,p,order][rep]
            for k in ('cpu','wall','init','setup','reader','cache_and_loop','h1','h2','h4','h8','h16','h32'):d[k]+=int(r[k])
    E.need(len(seen)==96*3*26*3 and len(agg)==1404,'obs')
    out=io.StringIO()
    for i,((pop,m,b,p,order,n),a)in enumerate(sorted(agg.items())):
        a['init']=1316
        a['cold_credits']=1316+a['setup']+a['credits']+a['extra']
        a['individually_cold']=a['cold_credits']+1316*(a['streams']-1)
        a['div_total']=50+a['setup_div']+a['div']
        a['logical_traffic']=sum(a[k]for k in ('raw_input','raw_digest','packet','setup_rom','initial_frame','source_bytes','rom_bytes','extra_rom','state_read','state_write'))+1328
        a['cache_traffic']=a['initial_frame']+a['state_read']+a['state_write']
        a['transfer_full_pages']=a['logical_traffic']-a['cache_traffic']+512*(a['cache_page_reads']+a['cache_page_writes']+int(bool(b))*a['streams'])
        a['cold_div_per_stream_init']=a['div_total']+50*(a['streams']-1)
        a['public_loads']=(a['setup_rom']+a['rom_bytes']+a['extra_rom'])//83
        keys=stamp[pop,m,b,p,order]
        def times(k):return sorted(v[k] for v in keys.values())
        event=times('h'+str(n))
        obj=dict(panel=pop,method=m,block=b,policy=p,order=order,horizon=n,**dict(sorted(a.items())),
                 min_cpu_ns=event[0],median_cpu_ns=event[1],max_cpu_ns=event[2])
        for k in ('wall','init','setup','reader','cache_and_loop','cpu'):
            obj[k+'_med_ns_32']=times(k)[1]if n==32 else ''
        obj['max_python_traced_4streams']=peaks[m,b,order,p]if pop=='all'and order=='draw'and n==32 else ''
        if i==0:w=csv.DictWriter(out,list(obj),lineterminator='\n');w.writeheader()
        w.writerow(obj)
    sys.stdout.write(out.getvalue())
if __name__=='__main__':run()
