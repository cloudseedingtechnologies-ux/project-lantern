"""Serial timing on exact same rows. Include full sealer and 64 query reads on all 24 streams."""
import sys,time,os,platform
from pathlib import Path
from collections import Counter,defaultdict
from statistics import median
HOME=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HOME/'quartz'))
from compare import h,b,grid,variants,s,need,digest,atlas
def clock(f,*xs):
    w=time.monotonic_ns();v=time.process_time_ns()
    y=f(*xs)
    return y,time.process_time_ns()-v,time.monotonic_ns()-w
def measure(src,dst,reps):
    dst.mkdir()
    h.seed()
    ids={(r['panel'],r['name'],r['method']):r for r in s.rows(src/'builds.csv')}
    votes={(r['panel'],r['name'],int(r['a']),int(r['b'])):r for r in s.rows(src/'ledger.csv')}
    samples=[];queries=[];timing=[];tables={}
    for kind,fn in [('original',b.old),('quartz',b.make)]:
        for rep in range(reps):
            b.old.cache_clear();b.make.cache_clear()
            buf,v,w=clock(fn);timing.append(dict(kind=kind,rep=rep,cpu=v,wall=w,digest=digest(buf)))
            tables[kind]=buf
    s.save(dst/'rom.csv',timing)
    cases=[v for v in grid()if v[0]!='control']
    need(len(cases)==24 and len(ids)==160,'suite')
    start=time.monotonic_ns()
    for rep in range(reps):
        for ix in range(len(cases)):
            p,name,fam,rows,qs=cases[(ix*5+rep*7)%len(cases)]
            r=(ix+rep)%4
            for pos,t in enumerate(variants[r:]+variants[:r]):
                new=t.startswith('Quartz')
                buf=tables['quartz'if new else'original']
                step=b.read if new else atlas['read']
                (tree,record),v,w=clock(b.build,rows,buf,t)
                iv=ids[p,name,t]
                need(digest(tree)==iv['tree']and str(record['credits'])==iv['estimated'],'tree')
                read_cpu=0;read_wall=0;votes_count=Counter()
                info=dict(method=t,panel=p,name=name,rep=rep,position=pos)
                for j in range(64):
                    q=qs[(127*j+ix*139+rep*41)%544]
                    y,u,z=clock(step,tree,buf,q)
                    truth=votes[p,name,*q]
                    need(s.words(y['words'])==truth['actual'if new else'old_actual']and
                          y['outcome']==truth['verdict'if new else'before']and
                          str(y['credits'])==truth['credits'if new else'old_cost'],'query output')
                    queries.append(dict(**info,index=j+1,a=q[0],b=q[1],status=y['outcome'],charge=y['credits'],cpu=u,wall=z))
                    votes_count[y['outcome']]+=1;read_cpu+=u;read_wall+=z
                samples.append(dict(**info,cpu=v,wall=w,read_cpu=read_cpu,read_wall=read_wall,delivery=votes_count['YES'],
                   excluded=votes_count['IMPOSSIBLE'],hold=votes_count['HOLD'],estimated=record['credits']))
            print(rep,ix,len(samples),flush=True)
    s.save(dst/'samples.csv',samples);s.save(dst/'reads.csv',queries)
    summary=[]
    keyed={(r['method'],r['panel'],r['name'],r['rep']):r for r in samples}
    for panel in ['all','grid','repeat','confirm']:
        for t in variants:
            rs=[v for v in samples if v['method']==t and (panel=='all' or v['panel']==panel)]
            orig=[keyed['All544',r['panel'],r['name'],r['rep']]for r in rs]
            s1=dict(method=t,panel=panel,n=len(rs),calls=64*len(rs),delivered=sum(r['delivery']for r in rs),
                 excluded=sum(r['excluded']for r in rs),hold=sum(r['hold']for r in rs))
            for key in ('cpu','wall'):
                A=[v[key]for v in rs];B=[v[key]for v in orig]
                C=sum(v['read_'+key]for v in rs)
                s1[key+'_total_setup_ns']=sum(A)
                s1[key+'_total_read_ns']=C
                s1[key+'_median_setup_ns']=median(A)
                s1[key+'_setup_faster']=sum(u<v for u,v in zip(A,B,strict=True))
                s1[key+'_ratio_total_setup']=round(sum(B)/sum(A),5)
                s1[key+'_median_ratio_setup']=round(median(v/u for u,v in zip(A,B)),5)
                s1[key+'_rate_inclusive']=round(s1['delivered']*1e9/(sum(A)+C),3)
            summary.append(s1)
    s.save(dst/'summary.csv',summary)
    s.jwrite(dst/'host.json',dict(affinity=sorted(os.sched_getaffinity(0)),machine=platform.machine(),py=sys.version,
        repetitions=reps,reuse=64,wall_ns_including_readback=time.monotonic_ns()-start,
        setup='Independent cold ROM cost recorded separately. Resident ROM. No evictions. Serial charged read. 64 systematic calls each.'))
if __name__=='__main__':measure(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3])if len(sys.argv)>3 else 4)
