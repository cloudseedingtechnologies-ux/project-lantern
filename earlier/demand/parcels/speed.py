"""Serial warm interpreter setup plus all calls, CPU and elapsed. No assertion of speedup."""
from pathlib import Path
from time import perf_counter_ns,process_time_ns
import sys,lzma,csv,os,platform,gc,json,statistics
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H));import parcel
from parcel import branch,need
from inputs import read,sha
def run(records):
    inputs=list(read(records/'new'))
    need(len(inputs)==64,'panel')
    with (records/'packNew'/'ledger.csv').open()as f:
        expected={(r['raw'],int(r['q'])):(r['verdict'],r['words'],r['four'],r['three'])for r in csv.DictReader(f)}
    with (records/'scoreB'/'ledger.csv').open()as f:
        old={(r['raw'],int(r['q'])):r['tree']for r in csv.DictReader(f)if r['method']=='Branch102'}
    need(len(expected)==len(old)==2048,'keys')
    def one(r,raw,m):
        calls=r['queries'];h=r['raw']
        if m=='Three':
            w=perf_counter_ns();t=process_time_ns()
            packet=parcel.three(raw)[1]
            cold=process_time_ns()-t;w0=perf_counter_ns()-w
            groups=parcel.unthree(packet)
            full=process_time_ns()-t;wf=perf_counter_ns()-w
            need(groups==branch.relay._group(raw)and sha(packet)==expected[h,calls[0]][3],'group')
        else:
            create=parcel.Four if m=='Four'else branch.Client
            w=perf_counter_ns();t=process_time_ns()
            p=create(raw)
            cold=process_time_ns()-t;w0=perf_counter_ns()-w
            values=[p.ask(q)for q in calls]
            full=process_time_ns()-t;wf=perf_counter_ns()-w
            sig=sha(p.packet)
            for q,y in zip(calls,values,strict=True):
                need((y.outcome,' '.join('%04x'%i for i in y.words))==expected[h,q][:2] and
                     sig==(expected[h,q][2]if m=='Four'else old[h,q]),'measurement mismatch')
        return cold,full,w0,wf
    names=['Branch102','Four','Three']
    for i in (0,25,31,47,62):
        for m in names:one(*inputs[i],m)
    ts=[]
    for j in range(7):
        gc.collect()
        costs={m:[0]*4 for m in names}
        for i in range(64):
            shift=(i+j)%3
            order=names[shift:]+names[:shift]
            if j%2:order.reverse()
            for m in order:
                v=one(*inputs[(i+17*j)%64],m)
                costs[m]=[x+y for x,y in zip(costs[m],v)]
        ts.append(costs)
    desc=['seal_cpu','all_cpu','seal_wall','all_wall']
    median={m:dict(zip(desc,map(statistics.median,zip(*(d[m]for d in ts)))))for m in names}
    return dict(rounds=7,times=ts,version=1,units='nanoseconds per panel',names=desc,median=median,
                python=platform.python_version(),affinity=sorted(os.sched_getaffinity(0)),
                distinction='Three measures seal plus one full unpack check per stream. Four and Branch include all 32 queries per stream. Public init excluded.')
if __name__=='__main__':print(json.dumps(run(Path(sys.argv[1])),sort_keys=True))
