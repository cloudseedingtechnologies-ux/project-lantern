"""Same CPU arithmetic, same prechecked banks and identities. One CPU per process.
python3 -IBS matched.py BASE V29 [--check-only]
"""
from pathlib import Path
import sys,hashlib,json,os,platform,statistics,random,lzma
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cost import ck,BASE,need,digest,series,expanded,centered,trial,timing,lean_cpu,fast_center,moment,measure,workloads
import fast_direct

def controls():
    # Only differences in the common query body are the direct route and the certificate.
    tail=lambda p:p.read_text().split('def decide(',1)[1]
    expected=tail(BASE/'engineering/fast_center.py').replace('bank,t,rom):','bank,t,rom,weighted=True):',1)
    expected=expected.replace('selected=c.route(t)','selected=moment.route(t)').replace('certificate(f,*selected)','certificate(f,*selected,weighted)')
    need(tail(HERE/'fast_direct.py')==expected,'common body')
    # For left-to-right binary powering, start from the high set bit.
    for j in range(1,81):
        need(j.bit_length()-1+j.bit_count()-1<=j-1,'binary powering count')
    state=hashlib.sha256()
    stats={name:Counter() for name in ('E','edges','reflections')}
    im=(BASE/'scripts/series.bin').read_bytes()
    need(im==moment.provision(),'verified image')
    def test(tag,key,t,rows):
        bank=lean_cpu.build(rows)
        need(bank==trial.stream.build(rows) and trial.key(t,rows)==key,'bank and ordered identity')
        for i,(k,a,b) in enumerate((('center',centered.decide,fast_center.decide),
                   ('moment',moment.decide,fast_direct.decide),
                   ('expanded',expanded.decide,lambda bank,t,r:fast_direct.decide(bank,t,r,False)))):
            raw=a(bank,t,im)
            new=b(bank,t,im)
            need(raw==new,'complete record '+k+' '+key)
            stats[tag][k+'_'+new[1]]+=1
            state.update(trial.js([tag,key,k,new])+b'\n')
    for k,_,_,t,rows,_ in ck.rows('inputs'):test('E',k,t,rows)
    with lzma.open(HERE/'records/physical.jsonl.xz') as f:
        for _,_,_,t,rows,_,rec in map(json.loads,f):
            test('edges',rec[0][0],t,rows)
            test('reflections',rec[1][0],-t,[[x,6-j,w,c] for x,j,w,c in rows])
    need(stats['edges']==stats['reflections'] and sum(sum(v.values()) for v in stats.values())==3312,'coverage')
    return dict(record_sha256=state.hexdigest(),checked=3312,all_fields=True,decisions=stats)

def bench():
    src=Path(sys.argv[2]).resolve()
    ck.check(src/'SHA256SUMS',src)
    im=moment.provision()
    alt,_=timing.load(src)
    methods=dict(expanded=lambda b,t:fast_direct.decide(b,t,im,False),
          moment=lambda b,t:fast_direct.decide(b,t,im),centered=lambda b,t:fast_center.decide(b,t,im),
          adaptive=alt['reference'])
    timings={}
    reference=json.loads((HERE/'cost13.json').read_bytes())['results']
    for label,panel in workloads():
        need(reference[label]['keys']==[k for k,t,row in panel],'common timing population')
        sample=[(k,t,rows,lean_cpu.build(rows)) for k,t,rows in panel]
        # Preheat and require identical complete decisions to the independent reference.
        counts={k:Counter() for k in methods}
        for _,t,rows,bank in sample:
            actual={name:fn(bank,t) for name,fn in methods.items()}
            truth=actual.pop('adaptive')
            status='YES' if truth['feasible'] else 'NO'
            counts['adaptive'][status]+=1
            for name,report in actual.items():
                need(list(report[0])==truth['words'] and report[1] in (status,'HOLD'),'mismatch')
                counts[name][report[1]]+=1
        for name in methods:
            need(counts[name]==reference[label]['counts'][name],'decisions')
        records=[]
        # Two balanced cycles, with opposite method order on the second.
        for j in range(2):
            order=methods if j==0 else dict(reversed(list(methods.items())))
            records.append(dict(query=measure(order,sample,False),combined=measure(order,sample,True)))
        columns={}
        for setting in ('query','combined'):
            raw=[z for rec in records for z in rec[setting]['raw_rotation_method_cpu_wall_ns']]
            columns[setting]={}
            for name in methods:
                v=[r[2]/len(panel) for r in raw if r[1]==name]
                need(len(v)==8,'rotation')
                columns[setting][name]=[int(x) for x in (min(v),statistics.median(v),max(v))]
        timings[label]=dict(count=len(panel),matched_counts=counts,cpu_ns_min_median_max=columns,records=records)
    return timings
if __name__=='__main__':
    checked=controls()
    if sys.argv[-1]=='--check-only':print(json.dumps(checked,sort_keys=True,indent=2))
    else:
        measured=bench()
        print(json.dumps(dict(checked=checked,python=platform.python_version(),arch=platform.machine(),
            cores=len(os.sched_getaffinity(0)),script=digest(Path(__file__).read_bytes()),
            timings=measured,note='Development workload. Median of 8 rotated batch means. Build uses shared CPU implementation. All calls included. No fallback or inference benchmark.'),sort_keys=True,indent=2))
