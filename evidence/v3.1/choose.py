"""Retrospective choice of handoff width per stream. All encodings and failed trials count."""
from pathlib import Path
import csv,sys,time,collections,json,statistics
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from defer import Flat,C,export,E,sizes,need
def groups():
    grid=E.truth()
    yield 'main',[(bytes.fromhex(k),v)for k,v in grid.items()]
    raw,_,_=json.loads(__import__('gzip').decompress((R/'strand_cost.json.gz').read_bytes()))
    import lzma
    t=collections.defaultdict(dict)
    for r in csv.DictReader(lzma.open(R/'strand/ledger.csv.xz','rt')):
        if r['method']=='Strand':
            q=int(r['q'])
            u=C.H(b'EE31/Strand/offline/v1/'+bytes.fromhex('a8a65a50f6218c44c8cc340d0570718f1503cdba703e80bd17e9c2da3a4ecdfb')+bytes.fromhex(r['raw']))
            t[u][q]=(r['result'],tuple(int(x,16)for x in r['nearest'].split()))
    need(len(t)==48 and len(raw)==144,'fresh')
    yield 'strand',list(t.items())
def run(clock):
    opts=[(8,),(16,),(32,),(8,16,32),sizes]
    obs={};m='Branch102'
    for panel,items in groups():
        stage=[]
        for u,d in items:
            f=Flat(u,1,'flat',m)
            for q in C.Q:f.step(q,d.__getitem__)
            stage.append((u,d,f))
        for r in range(5 if clock else 1):
            for z in opts[r:]+opts[:r]:
                footprint=0;k=panel+'_'+'.'.join(map(str,z))
                op=collections.Counter()
                dt=0
                for u,d,f in stage:
                    best=None;tmp=0
                    t=time.process_time_ns()
                    for b in z:
                        a,tr=export(f,b,m,u)
                        s=len(a.image)+32;old=0 if best is None else len(best.image)+32
                        tmp=max(tmp,316+s+old)
                        op.update(input_bytes=316,temp_write=s,readback=s,trials=tr,hash_calls=4,
                                  hash_bytes=284+a.base+2*(s-32),candidates=1)
                        if best is None or s<old:best=a
                        del a
                    dt+=time.process_time_ns()-t
                    need(best.all()==d,'mismatch')
                    footprint=max(footprint,tmp)
                    op.update({'winner_'+str(best.b):1,'wire':32+len(best.image)})
                if clock:print(k,r,dt,sep=',')
                else:obs[k]=dict(op,max_three_buffers=footprint)
    if not clock:
        timing=collections.defaultdict(list)
        for k,r,t in csv.reader((R/'timings/choose.csv').read_text().splitlines()):
            timing[k].append(int(t))
        for k in obs:
            need(len(timing[k])==5,'samples')
            obs[k]['cpu_median_ns']=statistics.median(timing[k])
        print(json.dumps(obs,sort_keys=True,indent=2))
if __name__=='__main__':run(sys.argv[1:]==['--clock'])
