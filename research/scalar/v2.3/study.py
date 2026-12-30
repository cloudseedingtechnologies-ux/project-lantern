"""Frozen comparison. Scores reader outputs on exact prior streams and a separate seed."""
from pathlib import Path
import sys,os,time,csv,json,lzma,platform
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
from engine import *
import independent23 as ind
import fresh,referee,bounds23
from collections import Counter
from itertools import groupby
from math import comb
clock=time.perf_counter_ns
STAGES=('primary','stress','confirm','fresh')
def dump(x):return json.dumps(x,sort_keys=True,allow_nan=False,separators=(',',':'))
def from_csv(p):
    with (B/p).open()as f:return list(csv.DictReader(f))
def save(p,records):
    with p.open('x',newline='')as f:
        w=csv.DictWriter(f,fieldnames=records[0],lineterminator='\n')
        w.writeheader();w.writerows(records)
def hydrate():
    manifest=(B/'old/SHA256SUMS').read_text()
    need(digest(manifest.encode())=='b9e595da63b84c6326aa2fab11fab801517e3d96d8398eb11477ab248710a54d','v22 manifest')
    h={s[66:]:s[:64]for s in manifest.splitlines()}
    for p in (B/'old').rglob('*'):
        if p.is_file() and p!=B/'old/SHA256SUMS':
            need(digest(p.read_bytes())==h[p.relative_to(B/'old').as_posix()],'frozen parent')
    data=lzma.decompress((B/'old/inputs.bin.xz').read_bytes())
    need(digest(data)=='712d6aefc75813c0b254794b10bf2abc29869b3bd7df8081d128d2763f6a9a3e','raw parent')
    led={}
    for row in from_csv('old/group/queries.csv'):
        if row['method']!='G':continue
        k=row['panel'],row['name'],int(row['q'])
        need(k not in led,'duplicates');led[k]=row
    need(len(led)==896,'prior G')
    trace={}
    with lzma.open(B/'old/group/events.jsonl.xz','rt')as f:
        for line in f:
            row=json.loads(line)
            if row['method']=='G':
                k=row['panel'],row['name'],row['q']
                need(k not in trace and row['raw']==led[k]['raw'] and row['tree']==led[k]['tree'],'prior event binding')
                trace[k]=row['event']
    need(set(led)==set(trace),'row coverage')
    inputs=[]
    for j,row in enumerate(from_csv('old/group/builds.csv')):
        part,name=row['panel'],row['name']
        raw=data[j*20480:(j+1)*20480]
        need(digest(raw)==row['raw'],'packet')
        qs=tuple(k[2] for k in led if k[:2]==(part,name))
        need(len(qs)==4,'query count')
        r=led[part,name,qs[0]]
        inputs.append((part,name,r['family'],int(row['m']),list(ROW.iter_unpack(raw)),qs))
    need(len(inputs)==224 and sum(k[0]=='confirm'and r['yes']=='0' for k,r in led.items())==50,'target denominator')
    return inputs,led,trace
def condition(ref):
    if ref.zero:return 'zero'
    side,interval=ref._data(256)
    denom,_=referee._norm2(interval[1:])
    _,num=referee._norm2(referee._enclose(side,[tuple(abs(t)for t in col[1:])for col in ref.sums]))
    return 'sufficient' if num<=denom<<198 else 'outside_or_unknown'
def audit(z,ref):
    need(len(z['visits'])<=15 and len(z['opens'])<=2 and z['attempts']<=10 and z['credits']<=24576,'limits')
    need(sum(z['units'][x]*PRICE[x]for x in PRICE)==z['credits'],'charge')
    for a in z['trace']:
        ind.gate_check(a['box'],a['words'],a['ok'])
        v,u=pilot.audit(ref,a['box'],a['words'],a['ok'])
        a.update(verdict=v,upper=u)
    need(bool(z['words'])==(z['status']=='YES')==z['trace'][-1]['ok'],'status')
    if z['words']:need(z['words']==z['trace'][-1]['words'],'output')
def root_relation(old,new,m):
    fmt=plan('B',m)
    a=decode(old[:512],fmt);b=decode(new[:512],fmt)
    d=[u-v for u,v in zip(a[-10:],b[-10:])]
    need(a[:-10]==b[:-10] and d[0]==0 and min(d)>=0 and d[:5]==d[5:],'root residuals')
    return d[:5]
def witness():
    rows=[]
    for i in range(16):
        x=comb(15,i)*(-1)**(15-i)
        while x:
            t=max(-128,min(128,x))
            rows.append((i,t,0,0,0));x-=t
    need(len(rows)<=2048,'support')
    return rows+[(0,0,0,0,0)]*(2048-len(rows))
def controls(rom):
    c=Counter();bounds23.bounds();c.update(ind.controls())
    c['referee']=referee.self_test()
    for h in range(-2048,2049):
        lo,hi=referee._weight(h,256)
        a=int.from_bytes(rom[17*(2048+h):17*(2049+h)],'little')
        need(a<<128<=lo<=hi<=(a+int(h!=0))<<128,'rom')
        c['rom']+=1
    for rows in ([(k%257-128,127,-128,1,0) for k in range(2048)],[(0,1,-1,0,0)]*2048,witness()):
        for m in (6,7):
            buf,_=build(wire(rows),m);ind.check(rows,m,buf)
            for s in range(8):
                c0=key_count(wire(rows[0:512]));c1=key_count(wire(rows[512:1408]));c2=key_count(wire(rows[1408:]))
                x,y,z=(pack_shard(q,s)for q in (c0,c1,c2))
                need(merge_pair(merge_pair(x,y,s),z,s)==merge_pair(z,merge_pair(y,x,s),s)==buf[(s+7)*NODE:(s+8)*NODE],'alternate partition')
                c['merge']+=1
            for policy in 'PX':
                z=evaluate(rom,buf,m,1,policy);ref=referee.reference(rows,1);audit(z,ref)
                low=evaluate(rom,buf,m,1,policy,z['credits']-1)
                need(low['status']=='HOLD' and low['reason']=='budget','no credit bypass')
                c['budget']+=1
                if not rows[-1][1]:
                    need(z['status']=='HOLD' and not ref.zero,'impossible control')
                    c['impossible']+=1
    return dict(c)
def score(seed,out):
    start=clock();out.mkdir()
    frozen,led,original=hydrate()
    t=clock();rom=meter.table();rom_time=clock()-t
    tests=controls(rom)
    freshrows=[('fresh',*r) for r in fresh.streams(seed)]
    need(len(freshrows)==64 and len({digest(wire(r[4]))for r in freshrows})==64,'independent streams')
    need(len({digest(wire(sorted(r[4]))) for r in freshrows})==48,'multisets')
    receipts=[];builds=[];truth=[];times=[];freshdata=bytearray()
    policies=['G','P','X'];unique=set();pairs=Counter()
    with lzma.open(out/'events.jsonl.xz','xb',preset=3)as f:
        for ix,(part,name,family,m,rows,qs) in enumerate(frozen+freshrows):
            raw=wire(rows);rid=digest(raw)
            need(len(raw)==20480 and len(qs)==4 and len(set(qs))==4,'request parameters')
            if part=='fresh':freshdata.extend(raw)
            t=clock();new,nd=build(raw,m);new_time=clock()-t
            t=clock();old,od=group.seal_group(raw,m);old_time=clock()-t
            times.extend([dict(panel=part,name=name,action='sealGP',method=a,q=0,ns=b)for a,b in [('G',old_time),('P',new_time)]])
            need(ind.check(rows,m,new),'independent builder')
            diff=root_relation(old,new,m)
            meta=dict(panel=part,name=name,family=family,m=m,raw=rid)
            builds.append(dict(**meta,multiset=digest(wire(sorted(rows))),G=digest(old),P=digest(new),root=digest(new[:512]),key_groups=nd,local_groups=od,root_tightened=int(any(diff))))
            for j,q in enumerate(qs):
                key=part,name,q
                need(key not in unique,'duplicate');unique.add(key)
                ref=referee.reference(rows,q);cond=condition(ref)
                actual={}
                order=(ix*4+j)%3
                for a in policies[order:]+policies[:order]:
                    t=clock()
                    if a=='G':z=pilot.read(rom,raw,q,'B',m,old)
                    else:z=evaluate(rom,new,m,q,a)
                    times.append(dict(panel=part,name=name,action='query',method=a,q=q,ns=clock()-t))
                    audit(z,ref);actual[a]=z
                    if a=='G' and part!='fresh':
                        r=led[key]
                        need(r['raw']==rid and r['tree']==digest(old) and int(r['yes'])==int(z['status']=='YES'),'G pin')
                        need(dump(original.pop(key))==dump(z),'exact prior proof')
                    if a!='G':
                        need(z['reason']!='budget' and not z['opens'] and len(z['visits'])<=9,'bound')
                        if cond!='outside_or_unknown':need(z['status']=='YES','sufficiency')
                    last=z['trace'][-1];tid=digest(old if a=='G'else new)
                    w=' '.join('%04x'%n for n in z['words'])
                    receipts.append(dict(**meta,q=q,method=a,tree=tid,condition=cond,
                        yes=int(bool(w)),stage=z['reason'],words=w,upper=last['upper'] if w else '',
                        visits=len(z['visits']),pages=len(z['opens']),gates=z['attempts'],completed=len(z['trace']),
                        cost=z['credits'],div=z['units']['FloorDiv'],rom=z['units']['rom'],
                        bytes=512*len(z['visits'])+1280*len(z['opens'])))
                    f.write((dump(dict(**meta,q=q,method=a,tree=tid,event=z))+'\n').encode())
                if actual['P']['reason']!='root':
                    for attr in ['words','ok','box']:
                        need(actual['P']['trace'][-1][attr]==actual['X']['trace'][-1][attr],'fallback drift')
                if part=='confirm'and not actual['G']['words']:
                    truth.append(dict(**meta,q=q,original=actual['G']['reason'],P=actual['P']['reason'],
                        P_word=' '.join('%04x'%w for w in actual['P']['words']),upper=actual['P']['trace'][-1]['upper'],
                        P_credits=actual['P']['credits'],X_credits=actual['X']['credits']))
            if (ix+1)%64==0:print('checked',ix+1,flush=True)
    need(not original and len(truth)==50 and len(unique)==1152,'completion')
    save(out/'ledger.csv',receipts);save(out/'trees.csv',builds);save(out/'recovery50.csv',truth)
    (out/'fresh.raw').write_bytes(freshdata)
    (out/'control.json').write_text(dump(dict(controls=tests,rom=digest(rom),bounds=bounds23.bounds(),seed=seed))+'\n')
    elapsed=clock()-start
    save(out/'timing.csv',times)
    (out/'machine.json').write_text(dump(dict(ns=elapsed,rom_ns=rom_time,python=platform.python_version(),host=platform.platform()))+'\n')
    print('complete',len(receipts),flush=True)
if __name__=='__main__':
    freeze=B/'freeze.json';info=json.loads((B/'seed.json').read_text())
    need(info['pin']==digest(freeze.read_bytes()),'seed')
    need(all(digest((B/n).read_bytes())==v for n,v in json.loads(freeze.read_bytes()).items()),'source')
    score(info['seed'],Path(sys.argv[1]))
