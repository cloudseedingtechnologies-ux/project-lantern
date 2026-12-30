"""One physical preparation per stream. Matched tariff, deterministic joins."""
import sys,csv,gzip,json,hashlib,time,os,io
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
K=Path(__file__).resolve().parent
sys.path.insert(0,str(K))
import adaptive as A,irregular as I
import legacy,codec,panel,judge as J
M=A.M
modes=('frozen','direct','split','fused','adaptive')
keys=('y','words','risk','v','reads','visits','width','mul')
ns=time.perf_counter_ns
need=J.need
def sign(r):return r['y'],r['words'],r['risk']
def h(b):return hashlib.sha256(b).hexdigest()
def check(r):need(0<=r['v']<=24576 and r['width']<=1023 and r['mul']<=511 and r['visits']<=15)
def cfg():M.configure()
def freeze():
    for file in (K/'base/SHA256SUMS',K/'protocol.sha256'):
        for t in file.read_text().splitlines():
            dig,n=t.split('  ',1);need(h((file.parent/n).read_bytes())==dig)
    return h((K/'protocol.sha256').read_bytes())
def gz(name,body):
    with name.open('xb') as z:
        with gzip.GzipFile(fileobj=z,filename='',mode='wb',mtime=0) as f:f.write(body)
def past_cases():
    for tag,sid,f,w,calls in legacy.cases():
        qs=[(a,b,(y,words,risk),v) for ix,a,b,idx,y,words,risk,v in calls if not idx or tag!='sweep']
        yield tag,sid,f,w,qs
    for tag in ('primary','wide','zero','stress'):
        e=K/'base/evidence'/tag
        tab=list(csv.DictReader((e/'decisions.csv').open()))
        for sid,f,w,qq in panel.readpanel(tag,(K/'base/seed.txt').read_text().strip()):
            q=[]
            for i,((a,b),r) in enumerate(zip(qq,[t for t in tab if t['id']==sid],strict=True)):
                need((h(w),i,a,b)==(r['wire'],int(r['index']),int(r['a']),int(r['b'])))
                q.append((a,b,(r['m_y'],r['m_words'],int(r['m_risk'])),int(r['m_v'])))
            yield tag,sid,f,w,q
def old(task):
    tag,sid,f,w,qs=task
    st,meta=M.build(w); rows=[]
    for a,b,s,v in qs:
        z=A.query(st,a,b);check(z)
        need(sign(z)==s and z['v']<=v)
        rows.append(dict(panel=tag,id=sid,family=f,wire=meta['wire'],a=a,b=b,packet=meta['packet'],route=st[0],
                   prior=s[0],prior_words=s[1],prior_risk=s[2],prior_v=v,**{k:z[k] for k in keys}))
    return rows
def historical(out,jobs):
    out.mkdir()
    with ProcessPoolExecutor(max_workers=jobs,initializer=cfg) as pool:
        entries=[r for group in pool.map(old,past_cases()) for r in group]
    need(len(entries)==len({(r['wire'],r['a'],r['b']) for r in entries})==6656)
    c=Counter(r['y'] for r in entries)
    need(c==Counter(YES=6455,IMPOSSIBLE=201))
    s=io.StringIO();d=csv.DictWriter(s,fieldnames=list(entries[0]),lineterminator='\n')
    d.writeheader();d.writerows(entries)
    gz(out/'prior.csv.gz',s.getvalue().encode())
    report={'decisions':dict(c),'distinct':len(entries),'wires':len(set(t['wire'] for t in entries)),
        'signed':sum(r['y']=='YES' and r['risk']==0 for r in entries),'changes':0,'slower':0,
        'less_credits':sum(r['v']<r['prior_v'] for r in entries),'saved':sum(r['prior_v']-r['v'] for r in entries)}
    panel.save(out/'historical.json',report);print(report,flush=True)
def trial(task):
    j,lock,(sid,f,w,qs)=task
    start=ns();st,meta=M.build(w);prep_ns=ns()-start
    route,p=st;kind=p[:4].decode() if route=='Mosaic' else route
    need(meta['packet_bytes']<=15872)
    n,profiles=panel.decode(w,p) if route=='Mosaic' else (0,0)
    rows=J.parse(w)
    info=dict(id=sid,family=f,route=kind,terms=n,profiles=profiles,**{k:t for k,t in meta.items() if k!='route'})
    times=[];out=[];caps=0
    for i,(a,b) in enumerate(qs):
        v={};t={};off=(16*j+i)%5
        order=modes[off:]+modes[:off]
        if ((16*j+i)//5)%2:order=order[::-1]
        for m in order:
            t0=ns();v[m]=A.query(st,a,b,mode=m);t[m]=ns()-t0;check(v[m])
        times.append(dict(id=sid,index=i,prep=prep_ns if not i else 0,**{m:t[m] for m in modes}))
        x=v['adaptive'];orig=v['frozen']
        if i==0 and route=='Mosaic':
            for cap in (x['v'],x['v']-1,0):
                z=A.query(st,a,b,cap)
                need(z['v']<=cap and (z==x if cap==x['v'] else z['y']=='HOLD' and not z['words']))
                caps+=1
        # Score only after all five outputs, from the original physical rows.
        ref=J.evaluate(rows,a,b,list(v.values()))
        need(x['v']<=orig['v'] and x['reads']<=orig['reads'])
        if orig['y']!='HOLD':need(sign(x)==sign(orig))
        key=dict(id=sid,family=f,wire=meta['wire'],index=i,a=a,b=b,route=kind)
        ev=panel.obj(dict(**key,reader=x,packet=meta['packet'],policy='Mosaic-1.1',source=lock,reference=ref))
        proof=h(ev)
        record=dict(wire=meta['wire'],a=a,b=b,packet=meta['packet'],proof=proof,policy='Mosaic-1.1',
                    **{k:x[k] for k in keys[:6]})
        line=dict(**key,truth=ref['truth'],nearest=ref['nearest'],ties=ref['ties'],zeros=ref['zero_lanes'],proof=proof,
            terms=n,**{k:x.get(k,0) for k in ('hits','cancelled','jobs','batch','factors')},
            **{m+'_'+k:v[m][k] for m in modes for k in keys})
        out.append((line,ev,record))
    return info,out,times,caps
def fresh(out,seed,jobs,lock):
    out.mkdir()
    past=set((K/'base/past/wires.sha').read_text().splitlines())
    for tag in ('primary','wide','zero','stress'):
        past.update(t['wire'] for t in csv.DictReader((K/'base/evidence'/tag/'preparation.csv').open()))
    past.update(h(w) for tag,sid,f,w,qs in past_cases())
    cases=list(I.cases(seed))
    need(len(cases)==72)
    for sid,f,w,qs in cases:
        need(h(w) not in past and len(qs)==len(set(qs))==16)
        past.add(h(w))
    stats=[];data=[];clock=[];controls=0
    with ProcessPoolExecutor(max_workers=jobs,initializer=cfg) as pool:
        for info,L,t,c in pool.map(trial,[(j,lock,z) for j,z in enumerate(cases)]):
            stats.append(info);data.extend(L);clock.extend(t);controls+=c
            if len(stats)%8==0:print('fresh streams',len(stats),flush=True)
    rows,evs,records=[list(t) for t in zip(*data)]
    panel.table(out/'decisions.csv',rows);panel.table(out/'preparation.csv',stats);panel.table(out/'clock.csv',clock)
    gz(out/'proofs.jsonl.gz',b'\n'.join(evs)+b'\n')
    blob,note=codec.run(records);pin=bytes.fromhex(note['expected'])
    (out/'ledger.msc').write_bytes(blob);(out/'ledger.pin').write_bytes(pin)
    panel.save(out/'codec-time.json',note.pop('timing'))
    need(records==codec.decode(blob,pin) and all(r['proof']==h(y) for r,y in zip(records,evs,strict=True)))
    report={'budget_controls':controls,'wires':len(stats),'queries':len(rows),'truth':dict(Counter(t['truth'] for t in rows)),
        'modes':{m:{'decisions':dict(Counter(t[m+'_y'] for t in rows)),
        'credits':sum(t[m+'_v'] for t in rows)} for m in modes},'codec':note}
    panel.save(out/'summary.json',report);print(report['modes'],flush=True)
if __name__=='__main__':
    lock=freeze()
    M.F.audit_bank()
    print(M.F.bank()[1]['credits'],len(codec.controls()),J.R.controls(),flush=True)
    path=Path(sys.argv[2]);jobs=int(sys.argv[3])
    if sys.argv[1]=='historical':historical(path,jobs)
    elif sys.argv[1]=='fresh':fresh(path,(K/'seed.txt').read_text().strip(),jobs,lock)
    else:raise ValueError()

