"""Paired single-process timing experiment. No decisions depend on timing."""
from pathlib import Path
import gc,sys,csv,lzma,platform,os
from time import process_time_ns as cpu,perf_counter_ns as wall
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'orbit9'))
from assay import need,sha,r,sw,sp,listing,get,METHODS,fmt,dumps
from freeze import check
def clock(records,rounds):
    seed=check()
    need(get(records/'receipt.json')['files']==listing(records),'records')
    logs=[]
    data=lzma.decompress((records/'wires.xz').read_bytes())
    wires=[]
    with (records/'streams.csv').open() as f:
        for i,row in enumerate(csv.DictReader(f)):
            raw=data[i*r.RAW:(i+1)*r.RAW]
            need(sha(raw)==row['raw']and row['group']=='fresh','wire')
            wires.append((row['id'],raw))
    need(len(wires)==32 and len(data)==r.RAW*32,'length')
    ledger={}
    with lzma.open(records/'decisions.csv.xz','rt')as f:
        for item in csv.DictReader(f):
            need(not item['stopped'],'denied request cannot be timed as completed')
            k=item['id'],item['method']
            query=int(item['a']),int(item['b'])
            ledger.setdefault(k,[]).append((query,item['packet'],item['outcome'],item['delivered']))
    need(len(ledger)==32*len(METHODS)and all(len(v)==32 for v in ledger.values()),'truth')
    start=cpu()
    pk=sp.initialize()
    split_ns=cpu()-start
    start=cpu()
    bank=r.public()
    orbit_ns=cpu()-start
    need(len(pk)==69649 and len(bank)==15093,'initialization')
    def run(i,m,rep,position):
        key,raw=wires[i]
        qs=ledger[key,m]
        calls=[t[0] for t in qs]
        times=[];ws=[];outputs=[]
        w=wall();c=cpu()
        if m=='Split':
            state=sp.prepare_wire(raw)
            rh=sha(raw)
            sig=sha(state.packet)
        elif m=='Switch':
            state=sw.start(raw)
            rh=state.raw
            sig=state.state.packet_sha if state.route=='Orbit'else sha(state.state.packet)
        else:
            state=r.prepare(raw)
            rh=state.raw_sha
            sig=state.packet_sha
        times.append(cpu()-c);ws.append(wall()-w)
        for q in calls:
            if m=='Split':z=sp.ask_plain(state,*q)
            elif m=='Switch':z=sw.plain(state,*q)
            else:z=r.plain(state,*q,m)
            outputs.append(z)
            times.append(cpu()-c);ws.append(wall()-w)
        need(rh==sha(raw) and all((sig,y,fmt(words))==(p,t,b)for (y,words),(_,p,t,b)in zip(outputs,qs,strict=True)),'after timing')
        return (key,m,rep,position,times,ws)
    for k in (0,7,30):
        for m in METHODS:run(k,m,-1,-1)
    for j in range(rounds):
        gc.collect()
        for w in range(32):
            i=(w+3*j)%32
            k=(i+j)%len(METHODS)
            order=METHODS[k:]+METHODS[:k]
            if i%2:order=order[::-1]
            for t,m in enumerate(order):logs.append(run(i,m,j,t))
        print('trial',j+1,file=sys.stderr,flush=True)
    return dict(seed=seed,unit='ns',clock='process_time_ns and perf_counter_ns, cumulative from preparation',
         rounds=rounds,host=platform.platform(),python=platform.python_version(),cpus=sorted(os.sched_getaffinity(0)),
         split_init=split_ns,orbit_init=orbit_ns,warm=[0,7,30],logs=logs)
if __name__=='__main__':print(dumps(clock(Path(sys.argv[1]),int(sys.argv[2]))))
