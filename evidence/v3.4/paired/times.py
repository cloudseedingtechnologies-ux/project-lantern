"""Clock rerun. Redirect stdout to a new CSV. Original timings are preserved."""
from pathlib import Path
import csv,sys,json,time,statistics,hashlib
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
import paired as A,replay
from paired import M,T,L,Q,H,tag,need
import compact
def order(i):
    a=[(m,t)for m in M for t in T];a=a[2*i:]+a[:2*i]
    return a if i%2==0 else a[::-1]
def reduction(lines):
    data={}
    need(len(lines)==32,'rounds')
    for rep in range(4):
        for j,(m,t) in enumerate(order(rep)):
            row=lines[rep*8+j]
            need((row['method'],row['policy'],int(row['rep']),int(row['slot']))==(m,t,rep,j),'order')
            group=data.setdefault(m+'-'+t,[])
            group.append(row)
    return {k:{field:statistics.median(int(a[field])for a in g) for field in ['cpu_ns','wall_ns','export_ns','calculation_ns']} for k,g in data.items()}
def run():
    panel=list(A.generate.streams(replay.seed()))
    costs=list(csv.DictReader((P/'costs.csv').read_text().splitlines()))
    ans={(r['name'],int(r['q'])):(r['result'],tuple(int(j,16)for j in r['words'].split()))for r in csv.DictReader((P/'calls.csv').read_text().splitlines())}
    out=[]
    for i in range(4):
        for j,(m,t)in enumerate(order(i)):
            proofs=[]
            tic=time.process_time_ns;begin=time.perf_counter_ns();cpu=tic()
            init=compact.steps();need(init==A.branch._STEPS,'public')
            calc=export=0
            for name,f,raw,qs in panel:
                t0=tic()
                uid=H(raw);pk=A.setups(raw,m);key=H(pk)
                a={q:A.get(pk,q) for q in qs}
                rows=[a[q] for q in Q]
                t1=tic()
                frame,pin,stat=L.frame(uid,key,m,rows,t)
                reopened=L.parse(tag(uid,key,m),frame,pin)
                need(rows==reopened,'reopen')
                t2=tic()
                calc+=t1-t0;export+=t2-t1
                proofs.append((name,uid,key,reopened,stat['size']))
            ns=tic()-cpu;wall=time.perf_counter_ns()-begin
            for (name,uid,key,rows,size),bill in zip(proofs,costs,strict=True):
                need((uid.hex(),key.hex(),size)==(bill['raw'],bill['packet'],int(bill[t]))and rows==[ans[name,q]for q in Q],'timed output')
            out.append(dict(rep=i,slot=j,method=m,policy=t,cpu_ns=ns,wall_ns=wall,calculation_ns=calc,export_ns=export))
    sys.stdout.buffer.write(A.table(out))
if __name__=='__main__':run()
