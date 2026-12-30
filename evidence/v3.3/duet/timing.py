"""Interleaved signed packet extraction and all-address consumption. No I/O while timed."""
from pathlib import Path
import sys,time,statistics,platform,hashlib,csv
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
import bridge as B
from bridge import need,H,d,seal,output,tick
REPS=8
def clocks():
    labels=B.truth();cases=B.cases()
    names={r['name']:(r['raw'],r['packet']) for r in csv.DictReader((R/'records.csv').read_text().splitlines())}
    samples=[]
    for rep in range(REPS):
        t=time.process_time_ns()
        if rep%2==0:
            session=d.Session();v=time.process_time_ns()
            steps=d.branch.compact.steps();z=time.process_time_ns()
            grid,small=v-t,z-v
        else:
            steps=d.branch.compact.steps();v=time.process_time_ns()
            session=d.Session();z=time.process_time_ns()
            grid,small=z-v,v-t
        need(steps==d.branch._STEPS and len(session.public)==65072,'init')
        for j,(name,family,raw,order)in enumerate(cases if rep%2==0 else cases[::-1]):
            u,p=names[name]
            target=[labels[u,q] for q in order]
            for pos in range(len(B.M)):
                m=B.M[(j+pos+rep)%4]
                a=time.perf_counter_ns();b=time.process_time_ns()
                hd=H(raw)
                packet=seal(m,raw,session)
                hp=H(packet)
                c=time.process_time_ns()
                result=output(packet,order)
                z=time.process_time_ns();e=time.perf_counter_ns()
                need(hd==u and hp==p and tick(result)==target,'clock join')
                samples.append(dict(rep=rep,name=name,method=m,position=pos,
                    init_ns=(small if m in ('EagerReuse','DuetLocal')else grid)if j==0 else 0,
                    seal_hash_ns=c-b,online_ns=z-c,cpu_ns=z-b,elapsed_ns=e-a))
    return B.csvtext(samples)
def combine(raw):
    names={r['name']for r in csv.DictReader((R/'records.csv').read_text().splitlines())}
    seen=set();positions=set();groups={}
    for r in csv.DictReader(raw.splitlines()):
        key=r['method'],int(r['rep']);n=r['name']
        need(n in names and key[0]in B.M and key[1]in range(REPS),'field')
        need((*key,n)not in seen,'repeat')
        seen.add((*key,n))
        pos=(n,key[1],int(r['position']))
        need(pos not in positions and pos[-1]in range(4),'position');positions.add(pos)
        q=groups.setdefault(key,B.Counter())
        need(int(r['cpu_ns'])==int(r['seal_hash_ns'])+int(r['online_ns']),'sum')
        for k in ('init_ns','seal_hash_ns','online_ns','cpu_ns','elapsed_ns'):q[k]+=int(r[k])
        q['total_ns']+=int(r['init_ns'])+int(r['cpu_ns'])
    need(len(seen)==len(positions)==REPS*96*4,'population')
    out=[]
    for m in B.M:
        a=[groups[m,r]for r in range(REPS)]
        out.append(dict(method=m,rounds=REPS,**{'median_'+k:statistics.median(b[k]for b in a)for k in a[0]},
             min_cpu_ns=min(b['cpu_ns']for b in a),max_cpu_ns=max(b['cpu_ns']for b in a),
             faster_than_eager=sum(x['total_ns']<groups['EagerReuse',j]['total_ns']for j,x in enumerate(a))))
    return B.csvtext(out)
if __name__=='__main__':print(clocks(),end='')
