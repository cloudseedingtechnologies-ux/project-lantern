"""Post hoc test. Freeze an indexed compressed snapshot only at handoff."""
import sys,csv,struct,hashlib,time,statistics
from pathlib import Path
from collections import defaultdict,Counter
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from flat import Flat,W,S,E,Q,need
C=S.C
sizes=C.SIZES
def export(f,b,m,u):
    mask=int.from_bytes(f.image[40:44],'little');n=mask.bit_count()
    need(f.tag==struct.pack('<4sBBBB32s',b'E31F',1,0,0,E.methods.index(m),u)
        and f.tag==f.image[:40] and C.H(f.image)==f.root and len(f.image)==44+(n*60+7)//8,'input')
    bits=int.from_bytes(f.image[44:],'little')
    need(bits>>(60*n)==0,'pad')
    ca=C.Cache(u,b,'lazy',m)
    out=bytearray(ca.image)
    struct.pack_into('<I',out,40,mask)
    d={};trials=0
    for off in range(0,32,b):
        rows=[]
        for i in range(off,off+b):
            if mask>>i&1:
                r=W._read(bits&W.MASK);bits>>=60
                rows.append(r);d[Q[i]]=r
        if rows:
            body,k=C.encode(rows);trials+=k
            struct.pack_into('<HB',out,44+3*(off//b),len(out),len(body))
            out+=body
    ca.image=bytes(out);ca.root=C.H(ca.image)
    need(ca.all()==d and len(out)+32<=512,'output')
    return ca,trials
def cases():
    truth=E.truth()
    for panel,name,uid,raw,order in E.inputs():
        u=bytes.fromhex(uid)
        for m in E.methods:
            for mode in S.ORDERS:
                f=Flat(u,1,'flat',m)
                for n,q in enumerate(S.seq(mode,order),1):
                    f.step(q,truth[uid].__getitem__)
                    if n in sizes:yield f,m,u,mode,n,order,truth[uid]
def run(clock):
    total=defaultdict(Counter)
    reps=range(3)if clock else range(1)
    for r in reps:
        for i,(f,m,u,mode,n,order,d) in enumerate(cases()):
            start=(i+r)%6
            for b in sizes[start:]+sizes[:start]:
                t=time.process_time_ns()
                a,tr=export(f,b,m,u)
                dt=time.process_time_ns()-t
                x=total[m,mode,n,b,r]
                if clock:
                    x['export_cpu_ns']+=dt
                else:
                    used=set(S.seq(mode,order)[:n])
                    need(a.all()=={q:d[q] for q in used},'wrong address')
                    k=len(f.image)+32;w=len(a.image)+32
                    # External reads of the source, write and readback of the final snapshot.
                    # Temporary creation of the blank in-memory cache is charged in SHA and time.
                    x.update(streams=1,used=len(used),staging=k,final=w,export_io=k+2*w,
                             export_sha_bytes=k-32+a.base+2*(w-32),export_sha_calls=4,trials=tr)
                    x['max_both']=max(x['max_both'],k+w)
    if clock:
        print('method,order,horizon,block,rep,export_cpu_ns')
        for k,t in sorted(total.items()):print(*k,t['export_cpu_ns'],sep=',')
        return
    ts=defaultdict(list)
    for row in csv.DictReader((R/'timings/export.csv').read_text().splitlines()):
        ts[row['method'],row['order'],int(row['horizon']),int(row['block'])].append(int(row['export_cpu_ns']))
    baseline={(r['method'],r['order'],int(r['horizon'])):r for r in csv.DictReader((R/'flat.csv').read_text().splitlines())}
    cached={(r['method'],r['order'],int(r['horizon']),int(r['block'])):r for r in csv.DictReader((R/'costs.csv').read_text().splitlines())if r['panel']=='all'and r['policy']=='lazy'}
    for i,(k,x)in enumerate(sorted(total.items())):
        m,order,n,b,_=k
        ctl=baseline[k[:3]];a=cached[k[:4]];t=ts[k[:4]]
        need(x['streams']==96 and x['staging']==int(ctl['final_bytes']) and x['final']==int(a['final_bytes']) and len(t)==3,'size')
        x.update(posthoc_export_cpu_ns=statistics.median(t),stage_cpu_ns=int(ctl['median_cpu_ns']),
                 combined_cache_traffic=int(ctl['cache_traffic'])+x['export_io'],inline_cpu_ns=int(a['median_cpu_ns']),inline_cache_traffic=int(a['cache_traffic']))
        obj=dict(method=m,order=order,horizon=n,block=b,**x)
        if not i:w=csv.DictWriter(sys.stdout,obj.keys(),lineterminator='\n');w.writeheader()
        w.writerow(obj)
if __name__=='__main__':run(sys.argv[1:]==['--clock'])
