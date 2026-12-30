"""Matched single-process rotating host diagnostics, including construction, skipped readings and all abstentions."""
from pathlib import Path
import os,sys,time,platform,statistics,runpy,math,csv
HOME=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HOME/'lift'))
import evaluate as h
from evaluate import s,need,r,reader,c,mix,g,digest
from time import process_time_ns as cpu,perf_counter_ns as wall
M=('Stencil','RayBank','Twin','All544')
def interval(f,*args):
    w=wall();t=cpu();y=f(*args)
    return cpu()-t,wall()-w,y
def p(xs,pct):return sorted(xs)[math.ceil(len(xs)*pct/100)-1]
def summarize(samples,dst):
    out=[]
    for t in M:
        ss=[v for v in samples if v['method']==t]
        seals=[r for r in ss if r['index']==0]
        for size in [1,4,16,64]:
            c=[r for r in ss if 0<r['index']<=size]
            need(len(c)==len(seals)*size,'calls')
            n=sum(r['status']=='YES'for r in c)
            result=dict(method=t,reuse=size,streams=len(seals),queries=len(c),valid=n,excluded=sum(r['status']=='IMPOSSIBLE'for r in c),
                holds=sum(r['status']=='HOLD'for r in c),credits=sum(r['credits']for r in c))
            for mode in ('cpu','wall'):
                a=[r[mode]for r in seals]
                b=[r[mode]for r in c]
                for k,x in dict(total_seal=sum(a),total_read=sum(b),total=sum(a)+sum(b),
                       seal_p50=p(a,50),read_p50=p(b,50),read_p95=p(b,95),read_p99=p(b,99),
                       read_rate=round(n*1e9/sum(b),3),inclusive_rate=round(n*1e9/(sum(a)+sum(b)),3)).items():
                    result[mode+'_'+k]=x
            out.append(result)
    s.save(dst/'summary.csv',out)
def measure(root,dst,panel,reps):
    dst.mkdir()
    h.seed()
    A=runpy.run_path(str(HOME/'atlas'/'bench.py'))
    need(panel in ('repeat','confirm'),'choice')
    gen,key=h.matrix(panel)
    ev={}
    for folder in (['twinconfirm','atlasconfirm'] if panel=='confirm' else ['stamprepeat','twinrepeat','atlasrepeat']):
        for z in s.rows(root/folder/'ledger.csv'):
            if z['method']not in M:continue
            idx=(z['name'],int(z['a']),int(z['b']),z['method'])
            need(idx not in ev,'duplicate');ev[idx]=z
    need(len(ev)==len(M)*4352,'ledger coverage')
    cases=list(gen.generate(key))
    calls=[];rom={};tables=[]
    for label,fn in [('common',c.make),('bank',g.b.make),('atlas',A['make'])]:
        u,v,table=interval(fn)
        tables.append(dict(rom=label,cpu=u,wall=v,bytes=len(table),digest=digest(table)))
        rom[label]=table
    s.save(dst/'rom.csv',tables)
    anchors=wall()
    for rep in range(reps):
        for i in range(8):
            name,fam,rows,qs=cases[(i*3+5*rep)%8]
            raw=reader.pack(rows)
            order=(i+3*rep)%len(M)
            for pos,t in enumerate(M[order:]+M[:order]):
                buf=rom['atlas'if t=='All544'else'bank'if t=='RayBank'else'common']
                tm0=wall()-anchors
                if t=='All544':cs,ws,(tree,_)=interval(A['build'],rows,buf)
                else:cs,ws,(tree,_)=interval(h.build,raw,buf,t)
                def entry(ix,q,when,d,e,status,credits):
                    calls.append(dict(method=t,name=name,family=fam,rep=rep,position=pos,index=ix,
                            a=q[0],b=q[1],start=when,cpu=d,wall=e,status=status,credits=credits))
                entry(0,(0,0),tm0,cs,ws,'SEALED',0)
                hid=digest(tree);seen=set()
                for ix in range(64):
                    q=qs[(ix*127+i*139+rep*41)%544]
                    seen.add(q)
                    tm0=wall()-anchors
                    if t=='All544':cu,wu,z=interval(A['read'],tree,buf,q)
                    else:cu,wu,z=interval(h.read,t,tree,buf,q)
                    tag=ev[name,*q,t]
                    need(tag['tree']==hid and tag['actual']==s.words(z['words'])and tag['verdict']==z['outcome']
                          and int(tag['credits'])==z['credits']and int(tag['visits'])==len(z['visits']),'timing validation')
                    entry(ix+1,q,tm0,cu,wu,z['outcome'],z['credits'])
                need(len(seen)==64,'permutation')
            print(rep,i,len(calls),flush=True)
    meta=dict(panel=panel,reuse=64,affinity=sorted(os.sched_getaffinity(0)),time_with_control=wall()-anchors,
              note='Charged, instrumented CPython, warm ROM created once per family. Matched serial order within a shared CPU environment. No queue, no eviction.',
              machine=platform.machine(),version=platform.python_version(),platform=platform.system(),reps=reps)
    s.jwrite(dst/'host.json',meta);s.save(dst/'samples.csv',calls);summarize(calls,dst)
if __name__=='__main__':measure(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],int(sys.argv[4])if len(sys.argv)>4 else 3)
