"""Independent integer arithmetic for the 128-column receipts. No search, candidate
receiver, dense oracle module, external ZIP, GPU or numerical library is imported."""
import sys,gzip,json,hashlib,random,collections
from pathlib import Path
from types import SimpleNamespace as Bag
from collections import deque,Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'weightedcheck'))
import audit_weighted as W
from audit_weighted import review as A,a,need,sha,seal,encode,rows,queries
COMMIT='e8db3d78f3ffc96342ef175872978a13a3696d50def67e7f384079bd85e0fefa'
FILES=['proofs.jsonl.gz','selected.jsonl.gz','decisions.jsonl.gz','usage.jsonl.gz','states.jsonl']
LIMIT=128
def read(path):
    return path.read_bytes()
def same(x,y):
    need(encode(x)==encode(y),'typed data disagreement')
def sources(scope):
    if scope=='prior':
        for group in ('main','sensitivity','extension'):
            spec=json.loads(a.pin(ROOT/'receipts/extension.json','extension.json')) if group=='extension' else None
            for head,rs,qs in a.blocks(group,spec):yield 'first',head,rs,qs
        raw=read(ROOT/'confirm/streams.json')
        need(sha(raw)==W.SEEDS['repair'],'challenge pin')
        for head,rs,qs in A.additional(json.loads(raw)):yield 'challenge',head,rs,qs
        for _,head,rs,qs in W.panels(ROOT,'challenge'):yield 'unequal',head,rs,qs
    elif scope=='further':
        for j in range(24):
            seed=1988201+j
            rng=random.Random(20290212+j)
            n=[0,1,12][j//8]
            selected=rng.sample(range(512),n)
            weights={i:rng.randrange(2,5) for i in selected}
            records=[(*z,weights.get(i,1)) for i,z in enumerate(rows(2,seed))]
            order=list(range(512))
            random.Random(3939221+j).shuffle(order)
            for tag,ix in [('original',range(512)),('permuted',order)]:
                head=tag,seed,512
                yield ['equal','one','several'][j//8],head,[records[i] for i in ix],list(queries(head,72771+j))
    else:raise ValueError('scope')
def bundle(scope):
    need(sha(read(ROOT/'receipts/CAP.sha256'))==COMMIT,'commitment')
    for line in (ROOT/'receipts/CAP.sha256').read_text().splitlines():
        h,k=line.split('  ')
        need(sha(read(ROOT/k))==h,'source changed '+k)
    path=ROOT/'cap'/scope
    raw=read(path/'lock.json')
    lock=json.loads(raw);hashes={};book=[]
    for name in FILES:
        data=read(path/name)
        if name.endswith('.gz'):data=gzip.decompress(data)
        hashes[name]=sha(data)
        records=[json.loads(x) for x in data.splitlines()]
        need(b''.join(encode(x)+b'\n' for x in records)==data,'noncanonical record')
        book.append(deque(records))
    n={'prior':168,'further':48}[scope]
    same(lock,dict(scope=scope,limit=LIMIT,n=n*72,streams=n,retries=sum(len(z[2]) for z in book[0]),uncompressed=hashes))
    return sha(raw),book

def prepare(head,rs,poly):
    s=a.Stream(head,rs,poly)
    if len(set(s.m))>1:
        pairs=A.old_match(s.v,[1]*len(s.m))
        opposite=all(a.ss(x+y for x,y in zip(s.v[i],s.v[j]))<=1 for i,j in pairs)
        if opposite and any(s.m[i]!=s.m[j] for i,j in pairs):
            g=W.prepare(s,4,True)
            return s,g,g.meta
    g=A.geometry(s)
    return s,g,A.bind(g,'angular' if len(g.G)==1 else 'precision200')

def verify_one(x,u,d,g,meta,packet):
    uid=seal([meta['seal'],x.key,u,d,x.qm,x.D,x.old])
    angular=meta['arm']!='precision200'
    if packet is not None:
        need(packet[0]==uid,'query binding')
        if angular:need(len(packet[1])<=LIMIT,'oversized support')
        else:need(all(size<=LIMIT and len(ids)<=LIMIT for size,ids,_ in packet[1]),'oversized rung')
    q=deque([encode(packet)+b'\n'] if packet is not None else [])
    if meta['arm']=='weighted4':
        start=W.guard(x,None,W.initial(x),x.Z,10)[0]
        answer=W.recover(Bag(witness=q),x,g,u,d,start)
    else:answer=A.reconstruct(x,g,meta,u,d,q)
    doc,z,route,steps=answer
    need(not q and doc['id']==uid and doc['terms']<=LIMIT,'proof consumption')
    need(doc['terms']==(len(steps[-1][0]) if steps else 0) and
         doc['attempted']==sum(len(h) for h,_ in steps),'step accounting')
    return doc,z,route

def mutations(x,u,d,g,m,packet,doc,passed):
    def reject(label,f):
        try:f()
        except ValueError:passed.add(label);return
        raise ValueError('control escaped '+label)
    uid,ids,hist=packet;co=hist[0][1];n=len(ids)
    def altered(arg):return verify_one(x,u,d,g,m,arg)[0]
    reject('missing',lambda:altered(None))
    reject('wrong identity',lambda:altered(['0'*64,ids,hist]))
    reject('duplicate column',lambda:altered([uid,ids[:1]+ids[:1]+ids[2:],hist]))
    reject('boolean',lambda:altered([uid,ids,[[n,[True]+co[1:]]]]))
    reject('oversize',lambda:altered([uid,list(range(129)),[[129,[0]*129]]]))
    reject('unread suffix',lambda:altered([uid,ids,hist+hist]))
    reject('wrong state',lambda:verify_one(x,u,d,g,dict(m,seal='e'*64),packet))
    reject('all coefficients zero',lambda:same(altered([uid,ids,[[n,[0]*n]]]),doc))
    for name in ('old_hex','hex'):
        changed=doc[name][:-4]+format(int(doc[name][-4:],16)^1,'04x')
        reject('last word '+name,lambda:same(doc,dict(doc,**{name:changed})))
    for name,value in [('original','HOLD'),('terms',n-1),('attempted',n+1),('method','HOLD')]:
        reject(name,lambda:same(doc,dict(doc,**{name:value})))
def retry_check(doc,initial,x,u,d,g,m,pk,extra,passed):
    uid=doc['id']
    need(doc['hex'] is None and m['arm']!='precision200','extra proof after a decision')
    need(extra['id']==uid and set(extra)=={'id','fits','work'} and type(extra['fits']) is list,'retry group')
    probes=[];seen=set(pk[1])
    # This check is deliberately independent of proposal order or floating decision hints.
    box=a.DenseBox(x);old,lo,hi=box.check(x.Z,10)
    need(old in ('MISS','PASS') and initial in (old,'HOLD'),'preliminary original')
    output=None;choice='first';new_terms=0
    for tag,ids,wts in extra['fits']:
        need(not doc['hex'] and type(tag) is str and type(ids) is list and 1<=len(ids)<=LIMIT,'trailing / malformed attempt')
        k=len(ids);new_terms+=k
        pk=[uid,ids,[[k,wts]]]
        doc,output,route=verify_one(x,u,d,g,m,pk)
        seen.update(ids);choice=tag
        need(doc['original'] in ('HOLD',old),'incorrect original on retry')
        probes.append([tag,doc['original'],doc['method'],route,k])
    delivered=None
    if output is not None:
        changed=output!=x.Z
        need(old==doc['original']==('MISS' if changed else 'PASS'),'misclassified original')
        status,l,h=box.check(output,200 if changed else 10)
        need(status=='PASS' and box.check(output,10)[0]=='PASS','output error')
        delivered=[l,h]
        kind='replacement' if changed else 'retention'
        if kind not in passed:
            passed[kind]=set()
            mutations(x,u,d,g,m,pk,doc,passed[kind])
    else:need(doc['method']=='HOLD','unreported refusal')
    return doc,pk,choice,new_terms,dict(initial=initial,old=old,before=[lo,hi],after=delivered,
        steps=probes,decision=doc['method'],columns_in_all_attempts=len(seen))

def run(scope,verbose=False):
    lockhash,(witness,selected,decisions,usage,states)=bundle(scope)
    poly={(r['radius'],r['degree']):r['coefficients_Q32'] for r in json.loads(
        a.pin(ROOT/'sources/v22/poly.json','poly.json'))['polynomials']}
    identities=set();methods=Counter();stats=Counter();keys=set();records=[];pairs={};passed={}
    aggregate=hashlib.sha256()
    for label,head,rs,qs in sources(scope):
        if verbose:print(label,head,file=sys.stderr,flush=True)
        canon=sorted(rs,key=lambda t:(t[2],t[0],t[1],t[3]))
        if head[0]!='permuted':
            s,g,m=prepare(head,rs,poly)
            canonical=canon
        else:need(canon==canonical,'reordered data mismatch')
        same(states.popleft(),dict(m,key=head,panel=label))
        entry=witness.popleft();same(head,entry[0])
        packets=deque(entry[1]);supp=deque(entry[2]);arm=m['arm']
        need(len(entry)==3 and len(qs)==72,'incomplete stream')
        stats['streams']+=1
        for key,u,d in qs:
            need(key not in keys,'duplicate key');keys.add(key)
            x=s.query(key,u,d);uid=seal([m['seal'],key,u,d,x.qm,x.D,x.old])
            need(uid not in identities,'duplicate identity');identities.add(uid)
            pk=packets.popleft() if packets and packets[0][0]==uid else None
            doc,z,route=verify_one(x,u,d,g,m,pk)
            cost=doc['attempted'];count=doc['rungs'];choice='first';proofs=[pk]
            summary=None
            if z is None and arm!='precision200':
                extra=supp.popleft()
                initial=doc['original']
                doc,pk,choice,more,summary=retry_check(doc,initial,x,u,d,g,m,pk,extra,passed)
                cost+=more;count+=len(extra['fits']);proofs.append(extra)
                stats['max_different_columns_in_retry']=max(stats['max_different_columns_in_retry'],summary['columns_in_all_attempts'])
                stats['physical_retries']+=1
                stats['extra_trials']+=len(extra['fits'])
                stats['extra_terms']+=more
                stats['failed_extra_trials']+=len(extra['fits'])-int(doc['hex'] is not None)
                if head[0]!='permuted':
                    records.append(dict(key=key,arm=arm,attempted=cost,winner=choice,**summary))
            if pk is not None:same(pk,selected.popleft())
            full=dict(doc,panel=label,arm=arm)
            same(full,decisions.popleft())
            charges=dict(key=key,id=uid,attempted=cost,proof_count=count,winner=choice)
            same(charges,usage.popleft())
            need((doc['hex'] is None)==(doc['method']=='HOLD'),'missing answer')
            if doc['hex']:
                stats['terms_delivered']+=doc['terms']
                need(len(doc['hex'])==256 and doc['original']==('PASS' if doc['hex']==x.old else 'MISS'),'uncharged alteration')
            else:stats[arm+'_refusal']+=1
            stats['records']+=1;stats['terms']+=doc['terms'];stats['attempted']+=cost;stats['integer_fits']+=count
            stats['peak']=max(stats['peak'],doc['terms']);stats['max_attempted_per_record']=max(stats['max_attempted_per_record'],cost)
            methods[doc['method']]+=1
            stats[arm+'_count']+=1
            stats[arm+'_peak']=max(stats[arm+'_peak'],doc['terms'])
            aggregate.update(encode([m['seal'],full,charges,proofs])+b'\n')
            if head[0] in ('original','permuted'):
                logical=key[1:]
                stripped=[pk[1:] if pk else None,proofs[0][1:] if proofs[0] else None,proofs[1]['fits'] if len(proofs)>1 else []]
                fingerprint=seal([u,d,stripped,summary,choice,cost,count,{k:v for k,v in doc.items() if k not in ('key','id')}])
                if head[0]=='original':pairs[logical]=fingerprint
                else:
                    need(pairs.pop(logical,None)==fingerprint,'different order outputs')
                    stats['identical_pairs']+=1
        need(not packets and not supp,'trailing path in stream')
        s.polyvalue.cache_clear()
    need(len(identities)==len(keys)==(12096 if scope=='prior' else 3456),'coverage')
    need(not pairs and not any((witness,selected,decisions,usage,states)),'incomplete consumption')
    need(stats['physical_retries']==2*len(records),'unpaired retry')
    return dict(scope=scope,commitment=COMMIT,lock_sha256=lockhash,methods=methods,
        counts=stats,controls={k:sorted(v) for k,v in passed.items()},record_digest=aggregate.hexdigest(),retry_cases=records)
if __name__=='__main__':
    if len(sys.argv)<2 or sys.argv[1] not in ('prior','further'):raise SystemExit('verify.py {prior,further} [--trace]')
    print(json.dumps(run(sys.argv[1],'--trace' in sys.argv),indent=2,sort_keys=True))
