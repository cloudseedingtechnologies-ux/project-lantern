"""Physical all-address replay, including unseen query directions of old streams.
Each reader builds an entire signed packet. Identical packets share the signed Eager query function.
"""
from pathlib import Path
import hashlib,csv,json,lzma,os,sys
from collections import Counter
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import duet as d, fees, pin8
from duet import need
import run
from run import physical, sha, dumps, get, read, dump, listing
METHODS=d.NAMES
TICKS=tuple(q for m in range(1,17)for q in (-m,m))

def check_legacy(src):
    """Bind the four raw filesets and parent packet hashes to the released Strand checksums."""
    inv={s[66:]:s[:64] for s in (H.parent/'source8/Strand.SHA256SUMS').read_text().splitlines()}
    packets={}
    for t in ('old','new','panel7','snew','aB','bB','scoreB','base7a','sbaseA'):
        paths=['setup.csv'] if t in ('aB','bB','scoreB','base7a','sbaseA') else ['receipt.json','streams.json','raw.xz']
        for n in paths:
            p=src/t/n
            need(sha(p.read_bytes())==inv['records/'+t+'/'+n],'history digest')
            if n=='setup.csv':
                for r in csv.DictReader(p.open()):
                    if r['method']=='EagerReuse':
                        k=r['raw']
                        need(k not in packets,'duplicate prior')
                        packets[k]=(r['tree'],int(r['setup']))
    need(len(packets)==1727,'prior')
    return packets

def history(src):
    p=check_legacy(src)
    raw_seen=set()
    for label,g in [('Factor','old'),('Demand','new'),('Fold','panel7'),('Strand','snew')]:
        for record,b in read(src/g):
            need(b not in raw_seen,'duplicate history')
            raw_seen.add(b)
            yield label,record,b,p.pop(record['raw'])
    need(not p,'unread data')

def denied(client,q,cost):
    need(cost>0,'positive charge')
    bad=[]
    for cap in (cost-1,0):
        t=client.paid(q,cap)
        need(t['denied']is not None and t['outcome']=='HOLD'and not t['words']and t['route']=='budget'
             and t['credits']<=cap and run.account(t),'bad refusal')
        bad.append([cap,t['credits'],t['denied']])
    return bad

def check_one(r,b,prior,session,row,group,uf,wf,stats,with_ledger):
    name,raw=r['name'],r['raw']
    vals=dict(panel=group,name=name,raw=raw,family=r['family'])
    e=run.eager.seal(b)
    tree=sha(e)
    old=run.eager_meter.measure(b)
    if prior:need((tree,old['credits'])==prior,'eager parent')
    need(sha(b)==raw and len(e)==15872 and e[8192:]==bytes(7680),'physical')
    if row is not None:need((name,raw,r['family'],r['queries'])==(row['name'],row['raw'],row['family'],row['order']),'independent input')
    clients={}
    bodies={}
    for method in METHODS:
        local=None if method=='DuetLocal' else session
        packet,aux=fees.setup(b,method,None if local is None else session.public)
        need(packet==e,('charged packet',raw,method))
        clients[method]=d.Client(b,method,local,e)
        need(clients[method].packet==packet and aux['setup']==fees.price(aux['base_units'])+fees.price(aux['core_units']),'implementation')
        bodies[method]=aux
        if 'stages' in bodies['Solo']:need(aux['stages']==bodies['Solo']['stages'],'path change')
    active=int(old['mask']!=15)
    a,c,l,p,u=[bodies[m]for m in METHODS]
    need(a['public_read']==2*c['public_read'] and c['setup']<=a['setup'] and l['public_read']==1328*active,'pair claim')
    need(c['walks']<=a['walks']and c['steps_built']<=a['steps_built']and a['needed']==c['needed'],'shared walk')
    need(u['pair_dot']==p['pair_dot']and (u['parity']==int(u['pair_dot']<u['two_dot'])if active else not u['parity']),'selector')
    wh=run.record_event(uf,dict(**vals,packet=tree,eager=old,methods=bodies))
    for method,x in bodies.items():
        obj={k:v for k,v in x.items()if type(v)is int}
        stats.append(dict(**vals,method=method,tree=tree,event=wh,eager=old['credits'],eager_public=old['public_reads']*83,**obj))
    basis=physical.group(b)
    actual=r['queries'];prev=set(actual)
    order=actual+[q for q in TICKS if q not in prev]
    need(len(order)==32 and set(order)==set(TICKS),'address coverage')
    res=Counter()
    for i,q in enumerate(order):
        bounds=physical.intervals(*basis,q)
        W,ties=physical.nearest(bounds)
        verdict,_=physical.decision(bounds,W)
        if row is not None:need(row['targets'][str(q)]==dict(words=W,ties=ties,decision=verdict),'shifted truth')
        mask,marked,x=physical.packet_row(e,q)
        box=(tuple(x),498 if marked else 102,mask)
        run.physical_check(box,bounds)
        client=clients['Duet']
        t=client.paid(q)
        need(not t['denied']and t['credits']<=24576 and t['pages']==1 and t['rom_bytes']==0 and t['box']==box and
             1<=t['attempts']<=2 and run.account(t),'economic')
        actual_result=t['outcome']
        need((actual_result==verdict or actual_result=='HOLD')and
             (not t['words']if actual_result!='YES'else physical.decision(bounds,t['words'])[0]=='YES'),'verdict')
        sign=int(actual_result=='YES' and list(t['words'])!=W)
        nonnear=int(sign and physical.numeric(t['words'])!=physical.numeric(W))
        for method,other in clients.items():
            y=other.ask(q)
            need((y.outcome,y.words,y.route)==(actual_result,t['words'],t['route']),'plain')
        if with_ledger:
            need(client.paid(q,t['credits'])==t,'exact cap')
            cuts=denied(client,q,t['credits'])
        else:cuts=[]
        res[actual_result]+=1
        res['cost']+=t['credits']
        res['nonnearest']+=nonnear
        res['zero_sign']+=sign-nonnear
        res['prior_calls']+=int(q in prev and prior is not None)
        wf.writerow(dict(**vals,tree=tree,event=wh,q=q,pos=i+1,earlier=int(q in prev and prior is not None),truth=verdict,
                         nearest=physical.fmt(W),ties=ties,result=actual_result,words=physical.fmt(t['words']),zero_sign=sign-nonnear,
                         nonnearest=nonnear,credits=t['credits'],attempts=t['attempts'],route=t['route'],cuts=dumps(cuts),
                         evidence=sha(dumps([bounds,t]).encode())))
    return res

def main(src,output,part,total,external=None):
    seed=pin8.check()
    need(total>0 and 0<=part<total,'part')
    session=d.Session()
    need(sha(session.public)=='2c9bb376ad7f7032b96cbdeb0b073e36f20e612569fcfaea711942258f28a518','public')
    if external:
        confirm=get(external)
        need(total==1 and confirm['seed']==seed and len(confirm['rows'])==48,'truth')
        rows=list(read(src))
        need(len(rows)==48 and all(len(r['queries'])==32 for r,b in rows),'coverage')
        pool=[('Duet',r,b,None)for r,b in rows]
    else:pool=history(src)
    output.mkdir()
    stats=[];counts=Counter()
    fields='panel name raw family tree event q pos earlier truth nearest ties result words zero_sign nonnearest credits attempts route cuts evidence'.split()
    with lzma.open(output/'events.xz','xb',preset=2)as f,(output/'ledger.csv').open('x',newline='')as fd:
        cw=csv.DictWriter(fd,fieldnames=fields,lineterminator='\n')
        cw.writeheader()
        for j,(group,r,b,old)in enumerate(pool):
            if j%total!=part:continue
            target=confirm['rows'][j] if external else None
            counts.update(check_one(r,b,old,session,target,group,f,cw,stats,bool(external)))
            counts['streams']+=1
            if counts['streams']%32==0:print(counts['streams'],j,flush=True)
    run.write(output/'setup.csv',stats)
    receipt=dict(counts=dict(counts),methods=METHODS,part=part,total=total,external=bool(external),files=listing(output))
    dump(output/'receipt.json',receipt)
    print(dumps(receipt))
if __name__=='__main__':
    os.umask(0o077)
    main(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),*map(Path,sys.argv[5:]))
