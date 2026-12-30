"""Bind the physical requests and fold 23 independent reader arms into transparent tables.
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
def compare_rows(sig,X,Y,pairs):
    agg=Counter()
    for a,b in pairs:
        A=a['result'];B=b['result'];w=a['words'];v=b['words']
        c=int(b['credits'])-int(a['credits'])
        agg.update(calls=1,kept=int(A==B=='YES'),lost=int(A=='YES'and B!='YES'),new_yes=int(A!='YES'and B=='YES'),
          lost_exclusions=int(A=='IMPOSSIBLE'and B!='IMPOSSIBLE'),new_exclusions=int(A!='IMPOSSIBLE'and B=='IMPOSSIBLE'),
          changed_words=int(A==B=='YES' and w!=v),numeric_change=int(A==B=='YES'and norm(w)!=norm(v)),credits_delta=c,
          costs_more=int(c>0),costs_less=int(c<0),unchanged_cost=int(c==0))
    if X in ('Port32','Trim32','Sequential','Guarded','Extra338'):
        need(not any(agg[t]for t in ('lost','lost_exclusions','changed_words')),('earlier',sig,X,Y,agg))
    return dict(sample=sig,baseline=X,candidate=Y,**agg)
def wire_usage(archive,sig):
    bag=defaultdict(list)
    for b in load(archive/('r'+sig)/'builds.csv'):
        m=b['method'];z=int(b['s_end']);a=int(b['marks'])*int(b['active']);r=0
        if int(b['extended']):
            need(m in ('Reserve','Extra338')and a>0,'mark')
            r=1 if m=='Extra338'else min(10,(512-z)//a)
            need(r>=1 and int(b['available'])==(338 if m=='Extra338'else 328+8*r),'fraction')
        used=z+r*a
        need(0<=used<=512,'bytes')
        bag[m].append((used,r,int(b['sparse']),int(b['available'])))
    for m,L in sorted(bag.items()):
        yield dict(sample=sig,method=m,streams=len(L),sparse_streams=sum(x[2]for x in L),extended=sum(x[1]>0 for x in L),
                   max_end=max(x[0]for x in L),max_f=max(x[3]for x in L),max_extra_bytes_per_lane=max(x[1]for x in L))
def permute(buckets,ctrl):
    raw=get(ctrl/'adsecond.out')
    ids={(x['name'],x['raw'],x['q']):x['multiset']for x in raw['requests']}
    groups=defaultdict(list)
    for (p,n,h,q),rows in buckets.items():
        if rows['Port32']['family']=='permutations':groups[ids[n,h,q],q].append(rows)
    need(len(groups)==8,'groups')
    for label in METHODS:
        out=dict(sample='trial',method=label,groups=len(groups))
        changes=0
        for key in ('tree','result','words','credits','attempts'):
            out[key+'_changes']=sum(len({r[label][key]for r in g})>1 for g in groups.values())
        if label in raw['changed_by_order']:
            changes=sum(len({tuple(r[label][f]for f in ('result','words','credits','tree','reason'))for r in g})>1 for g in groups.values())
            need(changes==raw['changed_by_order'][label],('permutation',label))
        yield out
def checkgrid(partial,grid):
    count=Counter()
    index={(n,h,q):w for (_,n,h,q),w in grid.items()}
    for (_,n,h,q),w in partial.items():
        old=index[n,h,q]
        for t,r in w.items():
            skip={'panel','reuse','proof'}
            keys=[f for f in r if f not in skip and r[f]!=old[t][f]]
            need(not keys,('grid',t,n,h,q,keys))
            count[t]+=1
    need(len(count)==23 and set(count.values())=={256},'grid size')
    return sum(count.values())
def times(ctrl):
    groups=defaultdict(lambda:defaultdict(Counter))
    def put(s,m,r,a,b):
        need(a>0 and b>=0,'time data')
        groups[s,m][r].update(setup=a,reads=b,both=a+b)
    for kind in ['benchA','benchD','reuseA','reuseD','extensions']:
        f=get(ctrl/(kind+'.json'))
        need(len(f['rows'])==len(f['methods'])*(64 if kind!='extensions' else 196)*f['rounds'],'timing sample')
        for x in f['rows']:
            m=x['method'];r=x['rep']
            if kind.startswith('bench'):put(kind,m,r,x['seal_cpu'],x['read_cpu'])
            elif kind.startswith('reuse'):
                for n,b in zip([1,2,4,8,16,32],x['reads'],strict=True):put(kind+'-'+str(n),m,r,x['seal'],b)
            else:
                need(x['total']==x['seal']+x['reads'],'time')
                put('paired-'+x['panel'],m,r,x['seal'],x['reads'])
    for t,v in get(ctrl/'mirror-time.json')['ns'].items():
        for r,a in enumerate(v):put('seal-only',t,r,a,0)
    rows=[]
    for (s,m),by_round in groups.items():
        n=len(by_round)
        need(n==(7 if s=='seal-only'else 5 if s.startswith('paired-')else 3),'rounds')
        out=dict(sample=s,method=m,repeats=n)
        for what in ('setup','reads','both'):
            t=[v[what]for v in by_round.values()]
            for stat in (min,median,max):
                out[what+'_'+stat.__name__+'_ns']=stat(t)
        rows.append(out)
    return rows
def build(archive,controls,out):
    out.mkdir(mode=0o700)
    scores=[];compare=[];wire=[];held=[];physical={};trial={};cohorts=[];total=0;confirmed=0
    groups={};overlap=[];seen=Counter()
    for sig in PANELS:
        db=readpanel(archive,sig)
        if sig=='trial':
            trial=db
            emit(out/'permutations.csv',list(permute(trial,controls)))
        if sig=='grid':confirmed=checkgrid(trial,db)
        wire.extend(wire_usage(archive,sig))
        if sig!='grid':
            for t in ('trial','mix','controls'):
                if sig==('ctrl'if t=='controls'else t):
                    pin=get(controls/('mirror-'+t+'.json'))
                    need(pin['entries']==len({(k[0],k[1])for k in db}),'global')
        total+=len(db)
        roll=defaultdict(Counter)
        for (p,n,h,q),b in db.items():
            k=(p,n,h,q)
            feasible=b['Port32']['feasible']
            roll['all','all'].update(n=1)
            same=(feasible,b['Port32']['nearest'])
            u=(h,q)
            if u in physical:need(same==physical[u],('truth',sig,n,q))
            physical[u]=same
            seen[u]+=1
            for t,r in b.items():
                stats=grade(k,t,r)
                for family in (None,r['family']):
                    c=roll[family,t]
                    c.update(stats);c['calls']+=1
                    c['peak']=max(c['peak'],int(r['credits']))
            if b['Port32']['result']=='HOLD' or b['Reserve']['result']=='HOLD':
                x=dict(sample=sig,panel=p,name=n,raw=h,q=q,truth=feasible,nearest=b['Port32']['nearest'])
                for t in ['Port32','Trim32','Guarded','Extra338','Reserve','Shelf32','Swift']:
                    x[t]=b[t]['result'];x[t+'_credits']=b[t]['credits']
                x['reserve_words']=b['Reserve']['words']
                x['f_final']=b['Reserve']['last']
                held.append(x)
        for (family,t),c in roll.items():
            if t=='all':continue
            need(c['calls']==c['delivered']+c['held']+c['impossible'],'balance')
            if family is None:need(c['calls']==len(db),('scope',sig,t))
            (scores if family is None else cohorts).append(dict(sample=sig,family='all'if family is None else family,method=t,**c))
        for i,j in PAIRS:
            compare.append(compare_rows(sig,i,j,((b[i],b[j])for b in db.values())))
        ids={(h,q)for _,_,h,q in db}
        for source,S in groups.items():
            if ids&S:overlap.append(dict(sample1=source,sample2=sig,shared_exact_raw_q=len(ids&S)))
        groups[sig]=ids
    need(total==6752 and confirmed==23*256 and len(scores)==23*len(PANELS),'universe')
    for sig in PANELS:
        for t in METHODS:
            x=next(x for x in scores if x['sample']==sig and x['method']==t)
            parts=[x for x in cohorts if x['sample']==sig and x['method']==t]
            for k in x:
                if type(x[k])==int:need(x[k]==(max if k=='peak'else sum)(u[k]for u in parts),'partition '+sig+' '+t+' '+k)
            if t in ('Guarded','Sequential','Reserve','Extra338'):
                raw=get(archive/('r'+sig)/'summary.json')['methods'][t]
                for label,dest in [('YES','delivered'),('IMPOSSIBLE','impossible'),('HOLD','held'),('peak','peak'),
                                  ('credits','credits'),('tail','tail'),('nonnearest','nonnearest'),('zero_sign','sign_only')]:
                    need(raw.get(label,0)==x[dest],(sig,t,label))
    emit(out/'methods.csv',scores)
    emit(out/'cohorts.csv',cohorts)
    emit(out/'changes.csv',compare)
    emit(out/'retries.csv',held)
    emit(out/'layout.csv',wire)
    emit(out/'overlap.csv',overlap)
    emit(out/'process_time.csv',times(controls))
    show=['calls','delivered','impossible','held','credits','nonnearest','peak']
    short=lambda x:{k:x[k]for k in show}
    head=dict(recorded_requests=total,recorded_method_events=23*total,distinct_raw_query=len(physical),
      distinct_feasible=sum(a=='POSSIBLE'for a,_ in physical.values()),distinct_infeasible=sum(a=='IMPOSSIBLE'for a,_ in physical.values()),
      duplicate_histogram=dict(Counter(seen.values())),common_trial_grid_events=confirmed,
      post_draw_trials='Grid contains the original trial. Reserve uses the development data. The family was known on the second draw. Counts do not indicate independent samples.',
      by_panel={x['sample']:short(x)for x in scores if x['method']=='Reserve'},
      trial={x['method']:short(x)for x in scores if x['method']in ('Astra13','Port32','Shelf32','HTight','MixU','Swift')and x['sample']=='trial'},
      precommitted_locks=['near/paired/agreement.py','near/trim/transfer.py','near/trim_s/freeze.py','near/reserve/stress.py'])
    need(all(x['held']==0 for x in head['by_panel'].values()),'open case')
    (out/'headline.json').write_text(json.dumps(head,indent=2,sort_keys=True)+'\n')
    print(json.dumps(head,sort_keys=True))
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
