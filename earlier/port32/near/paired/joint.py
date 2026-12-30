"""Grade the two stacks together. Only integer assertions determine verdicts.
No parameter in these calls carries prior decisions or labels into a reader.
"""
from pathlib import Path
from collections import Counter
from contextlib import ExitStack
import csv,lzma,json,os,sys,struct
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import roster as r
import device as d
import sources as s
from export import read,need,digest
FIXED=('HTight','P','S31','Astra13','Local13')
PRIOR=('E31','D344','MixU','Tab32')
ALL=FIXED+PRIOR+r.NEW
def old():
    base=HERE.parent/'parent'
    m=(base/'MANIFEST.rc1').read_bytes()
    need(digest(m)=='f9628a93f2f7df196afc032d164d85b300840cc316366750ee4d099af04dba96','parent')
    index={u[66:]:u[:64]for u in m.decode().splitlines()}
    results={}
    for tag in ('development','prospective'):
        p=base/(tag+'.csv.xz')
        need(digest(p.read_bytes())==index['records/'+tag+'/ledger.csv.xz'],'earlier')
        with lzma.open(p,'rt')as f:
            for x in csv.DictReader(f):
                if x['method'] in PRIOR+FIXED:
                    panel={'fresh':'astra','prospective':'cobalt','blind':'desktop'}.get(x['panel'],x['panel'])
                    key=panel,x['name'],int(x['q']),x['method']
                    need(key not in results,'duplicate')
                    results[key]=x
    need(len(results)==2176*7,'previous')
    return results
def words_recorded(z):
    return tuple(int(w,16)for w in z.split())
def base_key(panel,name,h,q,t,tree):
    return dict(panel=panel,name=name,raw=h,q=q,method=t,tree=tree)
def compact(x):return (s.dump(x)+'\n').encode()
def inspect(z,ref,box):
    r.core.check(z,ref,box)
    info=s.summary(z)
    visits=z['visits']
    need(len(set(visits))==len(visits) and all(1<=p<=31 for p in visits),'page')
    need(0<info['credits']==sum(z['units'][k]*v for k,v in s.meter.PRICE.items())<=24576,'credits')
    need(not z['denied'] and info['gates']==info['attempts']==1 and z['trace'][0]['cost']<=info['credits'],'policy')
    a=z['trace'][0]
    need(a['ok']==bool(z['words'])==(z['status']=='YES'),'delivery')
    need(bool(z['negative'])!=bool(z['words']),'evidence')
    return dict(**info,upper=ref.check(z['words'])[1]if z['words']else '',
        accurate_failed_proposals=int(not z['words'] and ref.check(a['words'])[0]=='PASS'))
def grade(z,ref):
    if z['trace']:
        for trace in z['trace']:
            if 'bits'in trace:
                scale=1<<trace['bits']
                need('scale'not in trace or trace['scale']==scale,'binding')
                trace['scale']=scale
    return s.check_event(z,ref)
def norm(words):
    return tuple(x if x!=32768 else 0 for x in words)
def bind(prev,entry,keys):
    for k in keys:
        need(str(entry[k])==prev[k],(entry['name'],entry['q'],entry['method'],k,prev[k],entry[k]))
def run(src,prior,out,count=None):
    out.mkdir(mode=0o700)
    s.pin_originals()
    receipt=json.loads((prior/'receipt.json').read_bytes())
    need(receipt['methods']==list(FIXED)and all(digest((prior/k).read_bytes())==v for k,v in receipt['files'].items()),'comparison pin')
    expected=old()
    tables=d.tables(set(PRIOR),s.meter.table())
    new={k:r.rom(k)for k in r.NEW}
    ids=set();seen=set();rows=[];builds=[];counts=Counter();store_ids={};proofs=Counter()
    with ExitStack()as stack:
        def reader(name):return stack.enter_context(lzma.open(prior/name,'rb'))
        def writer(name):return stack.enter_context(lzma.open(out/name,'xb',preset=2))
        a,b=reader('events.jsonl.xz'),reader('packets.xz')
        f,g=writer('events.jsonl.xz'),writer('packets.xz')
        meta=stack.enter_context((out/'setup.jsonl').open('xb'))
        for ix,(panel,name,family,m,raw,qs,reuse)in enumerate(read(src)):
            if count is not None and ix>=count:break
            seen.add(panel)
            h=digest(raw)
            bins=d.raw_bins(raw)
            need((panel,name)not in store_ids and m in (6,7) and all(0<abs(q)<=16 for q in qs)and len(qs)==len(set(qs)),'duplicate')
            info=dict(panel=panel,name=name,family=family,m=m,raw=h,keys=len(bins),reuse=reuse)
            hashes={}; packets={};validate={}
            for t in ALL:
                extra={}
                if t in FIXED:packet=b.read(15872)
                elif t in PRIOR:packet=d.build(t,raw,m,tables[t])
                else:
                    packet=r.build(t,raw,new[t])
                    validate[t]=r.validate(t,raw,packet,new[t])
                    extra=r.meta(t,raw,packet)
                    need(extra['keys']==info['keys'] and all(y>=0 for y in extra['units'].values()),'cost')
                need(len(packet)==15872,'space')
                hashes[t]=digest(packet)
                if t not in FIXED:g.write(packet)
                packets[t]=packet
                setup=dict(**info,method=t,tree=hashes[t],calls=len(qs),geometry=extra)
                meta.write(compact(setup))
                builds.append(dict(**info,method=t,tree=hashes[t],calls=len(qs),**{k:extra.get(k,'')for k in
                      ('active','marks','width','bytes_used','raw_bytes','rom_bytes','estimate')}))
            store_ids[panel,name]=hashes
            for j,q in enumerate(qs):
                ref=s.truth.reference(raw,q);truth=ref.feasibility;closest=ref.closest
                need(truth in ('POSSIBLE','IMPOSSIBLE') and closest is not None,('cannot grade',panel,name,q))
                counts['queries']+=1
                for t in ALL:
                    k=(panel,name,q,t)
                    need(k not in ids,'duplicate request')
                    ids.add(k)
                    identity=base_key(panel,name,h,q,t,hashes[t])
                    if t in FIXED:
                        line=a.readline()
                        x=json.loads(line)
                        z=x.pop('event')
                        need(x==identity,'source or packet mismatch')
                        details=grade(z,ref)
                    else:
                        if t in PRIOR:
                            z=d.read(t,tables,q,m,packets[t])
                            details=grade(z,ref)
                        else:
                            z=r.read(t,packets[t],new[t],q)
                            box=validate[t](q)
                            details=inspect(z,ref,box)
                            branch=(t,z['outcome'],z['reason'],z['trace'][0]['fraction'],z['units']['wide']>0)
                            if branch not in proofs:
                                n=z['credits']
                                need(r.read(t,packets[t],new[t],q,n)==z,'inclusive cap')
                                for cap in (0,n-1):
                                    bad=r.read(t,packets[t],new[t],q,cap)
                                    need(bad['outcome']=='HOLD' and bad['denied'] and not bad['words'],'budget')
                            proofs[branch]+=1
                        line=compact(dict(**identity,event=z))
                        f.write(line)
                    delivered=z['words']
                    label=details['result']
                    need(label in ('YES','HOLD','IMPOSSIBLE') and (label=='YES')==bool(delivered),'outcome')
                    if label=='IMPOSSIBLE':need(truth=='IMPOSSIBLE','exclusion')
                    if delivered:need(truth=='POSSIBLE' and ref.check(delivered)[0]=='PASS','error')
                    record=dict(**info,q=q,index=j+1,method=t,tree=hashes[t],feasible=truth,nearest=s.words(closest),
                        **details,proof=digest(line),nonnearest=int(bool(delivered)and norm(delivered)!=norm(closest)),
                        zero_sign=int(bool(delivered)and norm(delivered)==norm(closest)and tuple(delivered)!=tuple(closest)),
                        bits=z['trace'][0]['fraction']if t in r.NEW else '')
                    if k in expected:
                        bind(expected.pop(k),record,['raw','tree','feasible','nearest','result','words','credits','opens',
                              'visits','attempts','div','rom','wide','gates','reason','denied'])
                        counts['earlier_comparisons']+=1
                    rows.append(record)
                    counts['grades']+=1
            if ix%64==63:print(ix+1,counts,flush=True)
        need(a.read(1)==b.read(1)==b'','trailing')
    need(counts['grades']==len(ALL)*counts['queries']==len(ids),'coverage')
    need(counts['queries']==receipt['totals']['queries'],'query binding')
    if count is None and 'primary'in seen:need(not expected,('missing',list(expected)[:2]))
    s.save(out/'ledger.csv',rows);s.save(out/'builds.csv',builds)
    s.jwrite(out/'counts.json',dict(checks=[[*b,v]for b,v in sorted(proofs.items())]))
    s.jwrite(out/'receipt.json',dict(status='PASS',methods=ALL,inputs={k:digest((src/k).read_bytes())for k in
                   ('streams.json','streams.xz')},legacy=digest((prior/'receipt.json').read_bytes()),counts=counts,
                   streams=len(store_ids),tariff_tests=3*len(proofs),files={p.name:digest(p.read_bytes())for p in out.iterdir()}))
    print(counts,'branches',len(proofs))
if __name__=='__main__':run(*(Path(k)for k in sys.argv[1:4]),*map(int,sys.argv[4:]))
