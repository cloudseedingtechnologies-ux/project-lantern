"""End-to-end timing on the 28 structured streams. All 544 queries. Resident ROM."""
from pathlib import Path
from collections import Counter
from math import ceil
from statistics import median
import os,sys,time,platform
HOME=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HOME/'ridge'))
import cases as c
from cases import b,r,t,l,s,atlas,need,digest
def clock(f,*args):
    t=time.monotonic_ns();a=time.process_time_ns()
    y=f(*args)
    return y,time.process_time_ns()-a,time.monotonic_ns()-t
def ridge(rows,buf):
    tr,meta=l.build(rows,buf)
    return r.extend(rows,buf,tr,meta)[0]
def tier(fn):return lambda rows,buf:fn(rows,buf)[0]
def run(root,out):
    out.mkdir()
    seed=c.seed()
    data={'band':[(p,name,rows)for p,name,_,rows,_ in t.panels(t.seed())if p in ('precision','last')],
          'ridge':[(p,name,rows)for p,name,_,rows in c.new(seed)]}
    started=time.monotonic_ns()
    tables={'base':b.make(),'full':l.r.make()}
    funcs={'Quartz':(tier(b.build),b.read,'base'),'Plus':(tier(l.r.build),l.r.read,'full'),
          'Band':(tier(l.build),l.read,'full'),'Ridge':(ridge,r.read,'full')}
    met=[];reads=[]
    for case,methods,reps in [('band',['Quartz','Plus','Band'],3),('ridge',['Band','Ridge'],4)]:
        gate=case=='band'
        refs={(x['panel'],x['name'],int(x['a']),int(x['b'])):x for x in s.rows(root/case/'ledger.csv')}
        pack={(x['panel'],x['name']):x for x in s.rows(root/case/'builds.csv')}
        for rep in range(reps):
            for i in range(len(data[case])):
                panel,name,rows=data[case][(i*5+rep*3)%len(data[case])]
                k=(rep+i)%len(methods)
                for position,m in enumerate(methods[k:]+methods[:k]):
                    f,g,kb=funcs[m];tab=tables[kb]
                    tree,st,sw=clock(f,rows,tab)
                    if gate:field=('original_tree','plus_tree','tree')[methods.index(m)]
                    else:field='band'if m=='Band'else'tree'
                    need(digest(tree)==pack[panel,name][field],'timing build')
                    bill=cpu=wall=0;status=Counter()
                    hdr=dict(panel=panel,name=name,rep=rep,position=position,method=m)
                    for j in range(544):
                        a,q=atlas['ALL'][(127*j+rep*41+i*17)%544]
                        ev,ns,elapsed=clock(g,tree,tab,(a,q))
                        key=refs[panel,name,a,q]
                        if m==methods[0]:f0,f1,f2='before','old_cost','old_actual'
                        elif m=='Plus':f0,f1,f2='plus','plus_cost','plus_actual'
                        else:f0,f1,f2='verdict','credits','actual'
                        need(key[f0]==ev['outcome']and int(key[f1])==ev['credits']and key[f2]==s.words(ev['words']),'timing read')
                        status[ev['outcome']]+=1
                        cpu+=ns;wall+=elapsed;bill+=ev['credits']
                        reads.append(dict(**hdr,index=j,a=a,b=q,outcome=ev['outcome'],credits=ev['credits'],cpu=ns,wall=elapsed,attempts=ev['attempts']))
                    met.append(dict(**hdr,setup_cpu=st,setup_wall=sw,read_cpu=cpu,read_wall=wall,credits=bill,
                                    yes=status['YES'],excluded=status['IMPOSSIBLE'],hold=status['HOLD']))
                print(case,rep,i,len(reads),flush=True)
    summary=[]
    for group in dict.fromkeys((t['panel'],t['method'])for t in met):
        panel,method=group
        rs=[u for u in met if (u['panel'],u['method'])==group]
        sub=[u for u in reads if (u['panel'],u['method'])==group]
        n=len(rs);charged=sum(u['credits']for u in rs)
        y=sum(u['yes']for u in rs)
        z=sum(u['excluded']for u in rs)
        need(len(sub)==n*544,'coverage')
        row=dict(panel=panel,method=method,builds=n,queries=n*544,yes=y,negative=z,hold=n*544-y-z,total_credits=charged)
        for k in ('cpu','wall'):
            tot=sum(u['setup_'+k]for u in rs);q=sum(u['read_'+k]for u in rs)
            ns=sorted(u[k]for u in sub)
            row.update({k+'_setup_ns':tot,k+'_read_ns':q,k+'_p50_ns':median(ns),k+'_p95_ns':ns[ceil(len(ns)*.95)-1],
                k+'_p99_ns':ns[ceil(len(ns)*.99)-1],k+'_yes_per_s':round(10**9*y/(tot+q),3),
                k+'_decisions_per_s':round(10**9*(y+z)/(tot+q),3)})
        summary.append(row)
    s.save(out/'summary.csv',summary);s.save(out/'samples.csv',met);s.save(out/'reads.csv',reads)
    s.jwrite(out/'host.json',dict(affinity=sorted(os.sched_getaffinity(0)),python=sys.version,machine=platform.machine(),
          scope='serial resident fixed-grid synthetic, exact full 544-query sweep in variable order after each seal',
          requests=len(reads),elapsed_ns_including_checks=time.monotonic_ns()-started))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
