"""Bind the physical requests and fold the 23 parent arms and new readers into transparent tables.
The inputs have already passed the source-specific numerical and charge checks.
"""
from pathlib import Path
import sys,json,csv,hashlib,lzma
from collections import Counter,defaultdict
from statistics import median
def need(x,m):
    if not x:raise ValueError(m)
def get(f):return json.loads(f.read_bytes())
def emit(f,rows):
    with f.open('x',newline='')as g:
        w=csv.DictWriter(g,fieldnames=rows[0],lineterminator='\n')
        w.writeheader();w.writerows(rows)
def digest(x):return hashlib.sha256(x).hexdigest()
def load(p):
    with p.open(newline='')as f:yield from csv.DictReader(f)
def norm(s):return tuple(0 if w=='8000'else int(w,16) for w in s.split())
def grade(k,t,r):
    a=r['result'];z=r['words'];y=r['nearest'];u=norm(z);b=norm(y)
    yes=a=='YES';v=r['feasible']=='POSSIBLE';i=a=='IMPOSSIBLE';h=a=='HOLD'
    need(yes+i+h==1 and len(b)==4 and len(u)==(4 if yes else 0) and (h or yes==v),('vote',k,t,r))
    non=int(yes and u!=b)
    sz=int(yes and u==b and z!=y)
    need(non==int(r.get('nonnearest',non))and sz==int(r.get('zero_sign',sz)),('nearest',t))
    cost=int(r['credits']);p=int(r['visits']);o=int(r['opens']);n=int(r['attempts'])
    need(0<cost<=24576 and 1<=p<=15 and 0<=o<=2 and 0<=n<=10,('cap',k,t,r))
    return dict(possible=int(v),delivered=int(yes),impossible=int(i),held=int(h),feasible_held=int(h and v),
                nonnearest=non,sign_only=sz,credits=cost,attempts=n,visits=p,opens=o,read_bytes=512*p+1280*o,
                multiple=int(n>1),tail=int(int(r.get('last',0))>330),tie_schedule=int(r.get('tie')=='True'))
METHODS='HTight P S31 Astra13 Local13 E31 D344 MixU Tab32 Root32 Deep32 Fold32 Lens32 Beam32 Round32 Shelf32 Swift Port32 Trim32 Sequential Guarded Extra338 Reserve'.split()
PAIRS=[('Astra13','Port32'),('HTight','Port32'),('Local13','Port32'),('MixU','Port32'),('S31','Port32'),
       ('Port32','Trim32'),('Trim32','Sequential'),('Sequential','Guarded'),('Guarded','Extra338'),
       ('Guarded','Reserve'),('Extra338','Reserve'),('Port32','Reserve'),('Shelf32','Reserve'),
       ('Swift','Reserve'),('Astra13','Reserve'),('HTight','Reserve')]
PANELS={'mix':('adMix','ja',2944),'trial':('adTrial','jtrial',256),'grid':('adGrid','jgrid',2048),
        'ctrl':('adControls','jctrl',608)}
for t,n in zip('Witness Low Marked Higher Again Apex'.split(),[128,128,256,64,256,64]):
    PANELS[t]=('ad'+t,'j'+t,n)
def readpanel(archive,sig):
    a,j,N=PANELS[sig]
    db={}
    streams=get(archive/a/'streams.json')
    raw=lzma.decompress((archive/a/'streams.xz').read_bytes())
    need(len(raw)==20480*len(streams),'size')
    for id,e in enumerate(streams):
        h=digest(raw[id*20480:(id+1)*20480])
        for q in e['queries']:
            k=e['panel'],e['name'],h,q
            need(k not in db,'dupe source');db[k]={}
    need(len(db)==N,'case count')
    for src in [j,'t'+sig,'r'+sig]:
        folder=archive/src
        rec=get(folder/('receipt.json'if src==j else'summary.json'))
        need(rec['status']=='PASS','receipt')
        for f,sha in rec['files'].items():need(digest((folder/f).read_bytes())==sha,(src,f))
        for r in load(folder/'ledger.csv'):
            k=r['panel'],r['name'],r['raw'],int(r['q'])
            m=r.get('method','Trim32')
            need(m not in db[k],('dupe method',k,m))
            if m=='Trim32':
                u=db[k]['Port32']
                need((r['before'],r['old_cost'],r['port'])==(u['result'],u['credits'],u['tree']),'trim')
                r.update(result=r['after'],tree=r['trim'],visits='1',opens='0')
            if src=='r'+sig:need(r['trim_result']==db[k]['Trim32']['result'] and r['port_result']==db[k]['Port32']['result'],'coupling')
            db[k][m]=r
    for k,b in db.items():
        need(set(b)==set(METHODS) and len({(r['family'],r['feasible'],r['nearest'])for r in b.values()})==1,('join',k))
    return db

# Keep the actual prior and new experiments separate. A name by itself is not an identity.
PRIOR=set(PANELS)
for tag,n in [('Four',320),('All',2560),('Seal',192),('SealGrid',1536),('Relay',192),('RelayGrid',1536)]:
    PANELS[tag]=('ad'+tag,'j'+tag,n)
PRIMARY=[*PANELS,'Side','Fixed']
TRIO=['Factor498','Low102','Side102','Zero102']
FULL=METHODS+['Refill498','Quick99','Quick99R','Peak354','Peak354R','Duplex498','Sign498','Factor498','Factor330']
AUGMENT=FULL+TRIO[1:]
need(len(METHODS)==23 and len(FULL)==32 and len(set(AUGMENT))==35,'arms')
REPORT=[('Reserve','Refill498'),('Guarded','Refill498'),('Reserve','Peak354'),('Reserve','Quick99'),
    ('Peak354','Peak354R'),('Quick99','Quick99R'),('Reserve','Duplex498'),('Refill498','Duplex498'),
    ('Round32','Duplex498'),('Beam32','Duplex498'),('Shelf32','Duplex498'),('Sign498','Duplex498'),
    ('Shelf32','Factor330'),('Duplex498','Factor498'),('Factor330','Factor498'),
    ('Factor498','Low102'),('Factor498','Side102'),('Side102','Zero102')]
REPORT.extend((x,'Zero102')for x in FULL if (x,'Zero102')not in REPORT)
def identity(r):return r['panel'],r['name'],r['raw'],int(r['q'])
def eq(a,b):return (a['result'],a['words'])==(b['result'],b['words'])
def read_new(parent,records,tag):
    old=tag in PRIOR
    location=parent if old else records
    source=location/(PANELS[tag][0] if tag in PANELS else 'ad'+tag)
    expected=get(source/'streams.json')
    physical=lzma.decompress((source/'streams.xz').read_bytes())
    need(len(physical)==len(expected)*20480,'raw size')
    request={}
    for i,r in enumerate(expected):
        need(digest(physical[20480*i:20480*(i+1)])==r['raw'],'raw pin')
        for j,q in enumerate(r['queries'],1):
            k=r['panel'],r['name'],r['raw'],q
            need(k not in request,'input duplicate')
            request[k]=j
    many=tag in PANELS
    db=readpanel(location,tag) if many else {k:{}for k in request}
    need(request.keys()==db.keys(),'raw join')
    extra=['c','d','y','bm','z','w']if many else['z','w']
    ids={k.name:digest(k.read_bytes())for k in source.iterdir()}
    for a in extra:
        folder=records/(a+tag)
        x=get(folder/'receipt.json')
        need(x['verified'],'receipt')
        need(x.get('inputs',ids)==ids,'source')
        need(x['files']=={item.name:digest(item.read_bytes())for item in folder.iterdir()if item.name!='receipt.json'},'files')
        names=set(x['methods'])
        counts=Counter();totals=Counter();obs=Counter()
        for r in load(folder/('grades.csv' if a=='c' else'ledger.csv')):
            k=identity(r);m=r['method']
            need(m in names and k in db,'identity')
            if m in db[k]:
                need(a=='z' and m=='Factor498' and r['proof']==db[k][m]['proof']and
                    eq(r,db[k][m]) and r['credits']==db[k][m]['credits'],'cross-stage repeat')
            else:db[k][m]=r
            counts[m]+=1;totals[m]+=int(r['credits']);obs[m,r['result']]+=1
        need(sum(counts.values())==x['events']==len(names)*len(db),'coverage')
        for m,y in x['methods'].items():
            need(counts[m]==y['calls']==len(db)and totals[m]==y['credits'],'summary')
            for outcome in ['YES','HOLD','IMPOSSIBLE']:need(obs[m,outcome]==y.get(outcome,0),'summary counts')
    for k,b in db.items():
        need(set(b)==set(AUGMENT if many else TRIO),'methods')
        need(len({(r['family'],r['feasible'],r['nearest'])for r in b.values()})==1,'truth labels')
        t=b['Zero102'];s=b['Side102'];f=b['Factor498']
        need(int(s['source_order'])==request[k],'request order')
        need(s['words']==t['side_words'] and s['credits']==t['side_price'],'side identity')
        need(t['result']==s['result']==f['result']==b['Low102']['result'],'result lost')
        need(norm(s['words'])==norm(t['words']),'numeric difference')
        if t['result']=='YES':
            need(int(s['certified'])==1 and int(t['word_proof'])==1 and t['words']==t['nearest'],'signed nearest')
            zeros=sum(v=='0000'for v in s['words'].split())
            suffix=4+zeros+t['words'].split().count('8000')
            need(int(t['post_price'])==suffix,'post cost')
        if many:
            need(eq(b['Shelf32'],b['Factor330']) and eq(b['Duplex498'],f),'short gate')
            need(f['tree']==b['Duplex498']['tree'] and b['Shelf32']['tree']==b['Factor330']['tree'],'layout')
            need(all(b[m]['result']==f['result'] for m in ('Refill498','Sign498','Peak354R','Quick99R')),'high decisions')
    return db,expected
def tally(B):
    return [B.get(k,0)for k in METRICS]
METRICS='calls possible delivered impossible held feasible_held nonnearest sign_only credits attempts visits opens read_bytes multiple'.split()
def add(table,key,d):
    rec=table[key]
    for k,v in d.items():rec[k]+=v
def pair(r,w):
    a=r['result'];b=w['result'];common=a==b=='YES'
    n=int(w['credits'])-int(r['credits'])
    return dict(calls=1,kept=int(common),gained=int(a!='YES'and b=='YES'),lost=int(a=='YES'and b!='YES'),
        excluded_new=int(a!='IMPOSSIBLE'and b=='IMPOSSIBLE'),excluded_lost=int(a=='IMPOSSIBLE'and b!='IMPOSSIBLE'),
        changed_numeric=int(common and norm(r['words'])!=norm(w['words'])),changed_bits=int(common and r['words']!=w['words']),
        credits_delta=n,more=int(n>0),less=int(n<0),equal=int(n==0))
def stats(db,tag,buckets,comparisons,families,unions):
    base=set(AUGMENT if tag in PANELS else TRIO)
    pairs=[(x,y)for x,y in REPORT if x in base and y in base]
    for k,b in db.items():
        f=b['Zero102']['family']
        scopes=[tag]+unions
        if tag=='Side' and int(b['Side102']['source_order'])<=4:scopes.append('Side_first4')
        for m,r in b.items():
            a=grade(k,m,r)
            a.update(calls=1)
            for sub in [*scopes,None]:
                if sub is None:dst=families[tag,f,m]
                elif sub=='pooled' and m not in TRIO:continue
                else:dst=buckets[sub,m]
                for key in METRICS:dst[key]+=a[key]
                dst['peak']=max(dst['peak'],int(r['credits']))
        for x,y in pairs:
            changes=pair(b[x],b[y])
            for sub in scopes:
                if sub=='pooled'and (x not in TRIO or y not in TRIO):continue
                add(comparisons,(sub,x,y),changes)
def packet_check(records,tag,db):
    # Real packet bytes, not just a hash equality. j contains 13 newly built packets per stream.
    j=records/('j'+tag)
    arms=get(j/'receipt.json')['methods'][5:]
    pos=arms.index('Port32')
    items=get(records/('ad'+tag)/'streams.json')
    streams={}
    with lzma.open(j/'packets.xz','rb')as src:
        for v in items:
            buf=src.read(15872*len(arms))
            need(len(buf)==15872*len(arms),'packet inventory')
            tree=buf[pos*15872:(pos+1)*15872]
            for q in v['queries']:
                r=db[v['panel'],v['name'],v['raw'],q]['Port32']
                need(digest(tree)==r['tree'],'packet lookup')
                streams.setdefault((tree,q),[]).append(r)
        need(not src.read(1),'trailing bytes')
    collisions=[]
    for (tree,q),items in streams.items():
        for i,r in enumerate(items):
            for s in items[:i]:
                if r['feasible']==s['feasible']:continue
                need(s['result']==r['result']=='HOLD','unjustified evaluation')
                collisions.append(dict(panel=tag,family=r['family'],name1=s['name'],name2=r['name'],raw1=s['raw'],raw2=r['raw'],
                    q=q,packet_hash=r['tree'],first=s['feasible'],second=r['feasible']))
    return collisions

def check_other(controls,tag,db):
    labels={'Four':'raw5.out','Seal':'paired-check.json','Relay':'refRelay.out','Side':'refSide.out','Fixed':None}
    if tag not in labels:return 0
    fname=labels[tag]
    spec=get(controls/fname if fname else controls.parent/'near/zero_panel/verify.log')
    by_id={(n,h,q):b['Zero102'] for (p,n,h,q),b in db.items()};seen=set()
    need(len(by_id)==len(db),'ambiguous id')
    for r in spec.get('rows',spec.get('streams',[])):
        series=r.get('targets',{})
        if tag=='Four' and r.get('nearest')is not None:series={r['q']:{'decision':r['truth'],'nearest':r['nearest']}}
        for q,e in series.items():
            k=r['name'],r['raw'],int(q)
            need(k not in seen,'repeated review');seen.add(k)
            v=by_id[k]
            d=e.get('decision','YES')
            need(v['result']==('YES'if d=='FEASIBLE'else d),('external vote',k,tag,d))
            target=' '.join('%04x'%x for x in e['nearest'])
            need((v['nearest']==target if tag=='Fixed' else norm(v['nearest'])==norm(target)),('external nearest',tag,k,v['nearest'],target))
    need(len(seen)==dict(Four=64,Seal=144,Relay=192,Side=1024,Fixed=480)[tag],'independent rows')
    return len(seen)
def timing(controls,expected):
    out=[]
    for f in sorted(controls.iterdir()):
        if f.name=='bench5.out':series='initial';p='Four'
        else:
            ids=[key for key in ['metric5','pairedTime','sideTime5','zTime5'] if f.stem.startswith(key)]
            if not ids:continue
            series=ids[0];p=f.stem[len(series):]
        t=get(f);a=t['samples']
        need(t['streams']==len(expected[p]),'timed streams')
        h={};counts=Counter()
        for v in a:
            r=(v['panel'],v['name'],v['raw'],v['queries'])
            k=v['method'],v['rep']
            need(v['total']==v['seal']+v['query'] and r in expected[p],'measure id')
            if k not in h:h[k]=Counter()
            for key in ['total','seal','query','wall']:h[k][key]+=v[key]
            counts[k,r]+=1
        need(len(counts)==len(a)==len(t['methods'])*t['rounds']*t['streams'],'measure repeats')
        for m in t['methods']:
            def sample(k):return [h[m,j][k]for j in range(t['rounds'])]
            def fmt(x):return '%.6f'%(x/1e6)
            out.append(dict(series=series,scope=p,method=m,rounds=t['rounds'],streams=t['streams'],
                init_group_ns=t['init_group_ns'],cpu_median_ms=fmt(median(sample('total'))),
                min_ms=fmt(min(sample('total'))),max_ms=fmt(max(sample('total'))),
                seal_median_ms=fmt(median(sample('seal'))),reads_median_ms=fmt(median(sample('query'))),
                wall_median_ms=fmt(median(sample('wall'))),source=f.name))
    return out
def geometry(records,p,expected):
    def key(v):return v['panel'],v['name'],v['raw']
    a={key(v):v for v in load(records/('z'+p)/'geometry.csv')}
    b={key(v):v for v in load(records/('w'+p)/'geometry.csv')}
    need(set(a)==set(b)==set(map(key,expected)),'geometry')
    for c in expected:
        u=a[key(c)];v=b[key(c)]
        need(all(u[i]==v[i]for i in ['keys','mask']) and int(u['marks'])==int(v['marks'])*(4-int(u['mask']).bit_count()),'marked lanes per marked address')
        left={i:int(u[i])for i in ('keys','mask','marks','contacts','by_low','ties','walks','by_high','unproved_contacts','uncertain_ordinary','changed','low_changes','proved_queries')}
        right={'sign_'+i:int(v[i])for i in ('by_low','walks','by_high','unknown_checked','changes')}
        yield dict(scope=p,panel=c['panel'],name=c['name'],family=c['family'],raw=c['raw'],queries=len(c['queries']),
            setup_base=int(v['base_setup']),scratch_base=int(v['base_scratch']),marked_addresses=int(v['marks']),**left,sign_checks=int(v['sign_checks']),**right)
def lift(db,g):
    data=[]
    for (p,n,h,q),b in db.items():
        i=int(n[-2:])
        if 16<=i<32:
            u=g[n]
            for m in AUGMENT:
                a=b[m]
                data.append(dict(set=(i-16)//4,member=(i-16)%4,name=n,raw=h,keys=u['keys'],q=q,method=m,status=a['result'],credits=int(a['credits']),
                    possible=a['feasible'],nearest=a['nearest'],returned=a['words'],setup_factor=u['setup_base']))
    groups=defaultdict(list)
    for a in data:groups[a['set'],a['q'],a['method']].append(a)
    for k,rs in groups.items():
        need(len(rs)==4 and len({(v['possible'],v['nearest'])for v in rs})==1,('lift',k))
    need(len(groups)==16*len(AUGMENT),'lift count')
    return data
def main(parent,records,controls,out):
    out.mkdir(exist_ok=False)
    buckets,comparisons,families=[defaultdict(Counter)for _ in range(3)]
    addenda={};collisions=[];repairs=[];zero=[];lifts=[];seen={};setups=[];timed={}
    signed=defaultdict(Counter)
    for tag in PRIMARY:
        print(tag,flush=True)
        db,samples=read_new(parent/'records',records,tag)
        include=tag not in ('trial','Four','Seal','Relay','Fixed')
        unions=(['historical']if tag in PRIOR else [])+(['common']if tag in PANELS else [])+['pooled']if include else []
        stats(db,tag,buckets,comparisons,families,unions)
        timed[tag]={(c['panel'],c['name'],c['raw'],len(c['queries']))for c in samples}
        extra=check_other(controls,tag,db)
        if extra:addenda[tag]=extra
        if tag in ('Four','Seal','Relay'):collisions+=packet_check(records,tag,db)
        g=list(geometry(records,tag,samples));setups+=g
        if tag=='Relay':lifts=lift(db,{v['name']:v for v in g})
        for (p,n,h,q),b in db.items():
            key=h,q
            a=b['Factor498'];s=b['Side102'];t=b['Zero102']
            ids=tuple((m,b[m]['result'],b[m]['words'],b[m]['nearest'],b[m]['credits'])for m in TRIO)
            if tag!='Fixed':
                if key in seen:need(ids==seen[key],('conflicting repeat',tag,key))
                else:seen[key]=ids
            if t['result']=='YES':
                fix=int(t['words']!=t['naive']);suffix=int(t['post_price'])
                main_delta=int(t['credits'])-int(t['side_price'])-suffix
                need(main_delta==t['words'].split().count('8000')-t['naive'].split().count('8000'),'core price delta')
                for sub in [tag]+unions:
                    signed[sub].update(dict(naive_wrong=fix,suffix=suffix,core_delta=main_delta,core_changed=int(main_delta!=0)))
                if include or tag=='Fixed':
                    details=dict(scope=tag,panel=p,name=n,raw=h,q=q,family=t['family'],factor=a['words'],low=b['Low102']['words'],
                           side=s['words'],naive=t['naive'],zero=t['words'],nearest=t['nearest'],factor_price=a['credits'],side_price=s['credits'],
                           core_change=main_delta,post_price=suffix,zero_price=t['credits'],naive_wrong=fix,sign_routes=t['sign_routes'])
                    if norm(a['words'])!=norm(s['words']):repairs.append(details)
                    if s['words']!=t['words'] or fix:zero.append(details)
    need(len(seen)==13152 and buckets['pooled','Zero102']['calls']==len(seen),'distinct')
    need(buckets['common','Zero102']['calls']==12128 and buckets['historical','Zero102']['calls']==6496,'common counts')
    def fold(D,names,fields):
        return [dict(**dict(zip(names,k)),**{p:D[k][p] for p in fields})for k in sorted(D)]
    emit(out/'methods.csv',fold(buckets,['scope','method'],METRICS+['peak']))
    emit(out/'changes.csv',fold(comparisons,['scope','baseline','candidate'],list(next(iter(comparisons.values())))))
    emit(out/'families.csv',fold(families,['scope','family','method'],METRICS+['peak']))
    for name,table in [('setup',setups),('timings',timing(controls,timed)),('collisions',collisions),('repairs',repairs),
                       ('zero_adjustments',zero),('lifts',lifts)]:emit(out/(name+'.csv'),table)
    headline=dict(verified=True,unique=len(seen),common=12128,archived_method_calls=sum(r['calls']for(p,m),r in buckets.items()if p in PRIMARY),
        distinct_packet_conflicts={p:len({(c['name1'],c['name2'])for c in collisions if c['panel']==p})for p in ['Four','Seal','Relay']},
        opposing_calls=Counter(c['panel']for c in collisions),separate_controls=addenda,
        pooled={m:buckets['pooled',m]for m in TRIO},signed=signed,
        fixed={m:buckets['Fixed',m]for m in TRIO},scope='Fixed separate. Trials excluded from common and pooled sums. All observations are synthetic.')
    print(headline['pooled']['Zero102'])
    with (out/'headline.json').open('x')as g:json.dump(headline,g,indent=2,sort_keys=True);g.write('\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
