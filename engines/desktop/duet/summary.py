"""Study joins and pricing checks. Nothing in this file decides a candidate answer."""
from pathlib import Path
import csv,sys,lzma,json,hashlib,os,statistics as st
from collections import Counter,defaultdict
ROOT=Path(sys.argv[1]).resolve()
OUT=Path(sys.argv[2]).resolve()
R=ROOT/'records'
C=ROOT/'controls'
sys.path.insert(0,str(ROOT/'duet8'))
import grade as g,duet as d,run,wire,fees
from grade import need,get,dumps,dump,listing,sha,read
from run import physical
PARENT=run.NAMES
GRID=d.fold.NAMES
BASE=PARENT+GRID+wire.NAMES
NEW=d.NAMES
ALL=BASE+NEW
E=PARENT[0]
G=GRID+(wire.TABLE,)+tuple(t for t in NEW if t!='DuetLocal')
def startup(m):return 0 if m=='Swift'else 16616 if m in G else 1316
def records(p,base):
    with (p/(base+'.csv')).open()as f:yield from csv.DictReader(f)
def write(name,z):
    with (OUT/(name+'.csv')).open('x',newline='')as f:
        k=csv.DictWriter(f,fieldnames=list(z[0]),lineterminator='\n')
        k.writeheader()
        k.writerows(z)
def match(r,**fields):
    for name,v in fields.items():need(r[name]==str(v),(name,r[name],v))
def add(q,e):
    for k,v in e.items():q[k]=max(q[k],v) if k in ('max_online','max_pages','max_seal','bits','mult') else q[k]+v
    return q
def merge(v):
    r=Counter()
    for z in v:add(r,z)
    return r
def init(m,seal,pub,radix,pairs,sz):
    return Counter(streams=1,seal=seal,public_seal=pub,radix=radix,extra_pairs=4*pairs,logical_payload=sz,
                   calls=0,online=0,records=0,public_query=0,YES=0,IMPOSSIBLE=0,HOLD=0,zero_sign=0,
                   max_seal=seal,max_online=0,max_pages=0)
def priced(m,t):
    startup_charge=startup(m)
    total=t['online']+t['seal']+startup_charge
    query=t['records']*512+t['public_query']
    raw=t['streams']*20480
    plan=18020 if m in G else 0
    return dict(t,init=startup_charge,cold=total,hot=total-startup_charge,query_bytes=query,
        raw_bytes=raw,reads=raw+query+t['public_seal'],plan=plan,stress=total+plan+t['extra_pairs']+t['radix'])
def timing():
    o=get(C/'dtime.out')
    need(o['seed']==g.pin8.check()and o['rounds']>=7 and len(o['affinity'])==1,'clock')
    n=o['rounds']
    need(len(o['samples'])==n*48*len(ALL),'elapsed')
    keys=set()
    slots=set()
    counts=defaultdict(list)
    for x in o['samples']:
        u=x['method'];p=x['rep'];r=x['raw'];slot=x['position']
        need(r in fresh and x['name']==fresh[r][0]['name']and u in ALL and p in range(n)and slot in range(len(ALL)),'sample id')
        need((p,r,u)not in keys and (p,r,slot)not in slots,'duplicate time')
        keys.add((p,r,u));slots.add((p,r,slot))
        for kind,f,l in [('cpu','setup_ns','cumulative_ns'),('wall','wall_setup_ns','wall_cumulative_ns')]:
            z=[x[f]]+x[l];need(0<z[0]and len(z)==33 and sorted(z)==z,'time')
            counts[p,u,kind].append(z)
    for m in ALL:
        v='Swift'if m=='Swift'else 'Grid'if m in G else 'Step'
        base=int(st.median(x[v]for x in o['init']))
        for h in range(33):
            def samples(k):return [sum(x[h] for x in counts[p,m,k])for p in range(n)]
            y=samples('cpu');w=samples('wall')
            yield dict(method=m,H=h,rounds=n,initial_median_ns=base,process_median_ns=int(st.median(y)),process_low=min(y),
             process_high=max(y),wall_median_ns=int(st.median(w)),wall_low=min(w),wall_high=max(w),
             cold_estimate_ns=base+int(st.median(y)),observed_ns=dumps(y))
def identities(b):
    solo,duet,loc,par,choose=[b[k]for k in NEW]
    for m in NEW:
        u=b[m]
        need(u['setup']==fees.price(u['core_units'])+fees.price(u['base_units'])and u['peak']<=1023 and u['mult']<=511,'tariff')
    if duet['mask']==15:
        need(len({v['setup']for v in b.values()})==1 and not any(v['public_read']for v in b.values()),'mask bypass')
        return 0,0
    M=duet['mags']
    r=16*(16+4*M)
    h=duet['needed']
    v=sum(6+37*(min(k,h[str(-int(q))])-1)for q,k in h.items() if int(q)>0 and str(-int(q)) in h)
    need(solo['setup']-duet['setup']==r+v and solo['public_read']==2*duet['public_read']==32*(243+64*M),'paired price')
    need(loc['setup']-duet['setup']==366+226*loc['steps']-31*M,'local price')
    need(choose['pair_dot']==par['pair_dot'] and choose['parity']==int(par['pair_dot']<par['two_dot']),'inner win')
    return r,v
observed=set()
provenance=defaultdict(list)
fresh={}
joins=[]
scopes=defaultdict(Counter)
pair_rows=[]
def newgroups(k,seq,targets=None):
    path=R/k
    a=get(path/'receipt.json')
    need(listing(path)==a['files']and list(NEW)==a['methods'],'study receipt')
    meta=records(path,'setup')
    lines=records(path,'ledger')
    keep=Counter()
    with lzma.open(path/'events.xz')as f:
        for j,(group,r,b,original)in enumerate(seq):
            if j%a['total']!=a['part']:continue
            raw=sha(b)
            need(b not in observed and raw==r['raw'],'fresh physical stream')
            observed.add(b)
            name=r['name']
            line=next(f)
            x=json.loads(line)
            need((x['raw'],x['name'],x['panel'],x['family'])==(raw,name,group,r['family']),'physical')
            key=x['packet']
            provenance[key].append(raw)
            ec=x['eager']['credits']
            if original is not None:need((key,ec)==original,'parent')
            if targets:
                ext=targets['rows'][j]
                need((raw,name,r['queries'])==(ext['raw'],ext['name'],ext['order']),'target join')
            event=sha(line)
            u=x['methods']
            left,right=identities(u)
            states={E:init(E,ec,x['eager']['public_reads']*83,0,0,8192)}
            for m in NEW:
                meta_row=next(meta)
                s=u[m]
                match(meta_row,name=name,raw=raw,method=m,family=r['family'],panel=group,tree=key,event=event,eager=ec,
                      eager_public=x['eager']['public_reads']*83,**{k:v for k,v in s.items()if type(v)is int})
                states[m]=init(m,s['setup'],s['public_read'],s['radix'],s['loads'][2],8192)
            series={m:[v.copy()]for m,v in states.items()}
            order=r['queries']+[q for q in g.TICKS if q not in r['queries']]
            need(len(order)==32==len(set(order)),'order')
            addresses={}
            for p,q in enumerate(order,1):
                y=next(lines)
                previous=int(q in r['queries']and original is not None)
                match(y,name=name,raw=raw,panel=group,family=r['family'],tree=key,event=event,pos=p,q=q,earlier=previous)
                fee=int(y['credits'])
                cuts=json.loads(y['cuts'])
                need(len(y['evidence'])==64 and 0<fee<=24576 and y['result']==y['truth']in ('YES','IMPOSSIBLE') and
                    y['words']==(y['nearest']if y['result']=='YES'else '') and not int(y['zero_sign'])and not int(y['nonnearest']),'true output')
                if targets:
                    t=ext['targets'][str(q)]
                    match(y,truth=t['decision'],nearest=physical.fmt(t['words']),ties=t['ties'])
                    need([z[0]for z in cuts]==[fee-1,0] and all(0<=n<=c and op in fees.gate.PRICE for c,n,op in cuts),'denial')
                else:need(cuts==[],'development')
                addresses[q]=y
                keep[y['result']]+=1
                keep['cost']+=fee;keep['prior_calls']+=previous
                for s in ('Fresh'if targets else 'Archived'if previous else 'Additional','Union'):
                    c=scopes[s]
                    c['calls']+=1;c[y['result']]+=1;c['ties']+=int(y['ties']);c['fee']+=fee
                    c['max_online']=max(c['max_online'],fee)
                for m,v in states.items():
                    add(v,dict(calls=1,online=fee,records=1,max_pages=1,max_online=fee,**{y['result']:1}))
                    if targets:series[m].append(v.copy())
            keep['streams']+=1
            if targets:fresh[raw]=r,series,addresses
            obj=dict(panel=group,name=name,raw=raw,family=r['family'],tree=key,keys=u['Duet']['keys'],mask=u['Duet']['mask'],
                M=u['Duet']['mags'],low_save=left,high_save=right,solo_walks=u['Solo']['walks'],shared_walks=u['Duet']['walks'],
                solo_steps=u['Solo']['steps_built'],shared_steps=u['Duet']['steps_built'],parity=u['Choose']['parity'],
                dot_gain=16*max(0,u['Choose']['two_dot']-u['Choose']['pair_dot']) if u['Choose']['mask']!=15 else 0,
                choose_gain=u['Duet']['setup']-u['Choose']['setup'],**{m:states[m]['seal']for m in (E,)+NEW})
            pair_rows.append(obj)
            joins.append((group,r,states))
        need(next(meta,None)is None and next(lines,None)is None and not f.read(1)and keep==Counter(a['counts']),'complete')

def external():
    for section,methods in [('dparent',PARENT),('dbasegrid',GRID),('dbaselocal',wire.NAMES)]:
        p=R/section
        need(listing(p)==get(p/'receipt.json')['files'],'baseline files')
        setup=records(p,'setup')
        ledger=records(p,'ledger')
        with lzma.open(p/'packets.xz')as packets,lzma.open(p/'events.xz')as events:
            for raw,(r,series,truth)in fresh.items():
                if section=='dparent':
                    header=json.loads(next(events))
                    need(header['raw']==raw and header['name']==r['name'],'parent id')
                meta={}
                for m in methods:
                    y=next(setup)
                    match(y,raw=raw,method=m,name=r['name'],family=r['family'])
                    if m=='Safe102':need(y['tree']==meta[y['choice']]['tree'],'alias')
                    else:
                        z=packets.read(15872)
                        need(len(z)==15872 and y['tree']==sha(z),'packet')
                    need(int(y.get('init')or 0)==startup(m),'startup')
                    if 'setup_units'in y:need(fees.price(json.loads(y['setup_units']))==int(y['setup']),'base bill')
                    if m==E:
                        need(y['tree']==next(iter(truth.values()))['tree']and series[m][0]['seal']==int(y['setup']),'baseline')
                    else:series[m]=[init(m,int(y['setup']),0,int(y.get('radix','0')),0,int(y['bytes_used']))]
                    meta[m]=y
                for pos,q in enumerate(r['queries'],1):
                    ln=next(events)
                    event=json.loads(ln)
                    need(event['raw']==raw and event['q']==q,'event')
                    ref=truth[q]
                    if section=='dparent':
                        ref['prior_event']=sha(ln)
                        need(sha(dumps([event['bounds'],event['events'][E]]).encode())==ref['evidence'],'raw target and query trace')
                    else:need(event['parent']==ref['prior_event'],'prior event pointer')
                    for m in methods:
                        y=next(ledger)
                        v=event['events'][meta[m].get('choice')or m]if section=='dparent'else event['items'][m]['paid']
                        match(y,method=m,raw=raw,q=q,position=pos,tree=meta[m]['tree'],event=sha(ln),truth=ref['truth'],nearest=ref['nearest'],
                              result=v['outcome'],credits=v['credits'],words=physical.fmt(v['words']),pages=v['pages'],rom_bytes=v['rom_bytes'],route=v['route'])
                        need(run.account(v) and v['denied']is None and v['credits']<=24576 and 1<=v['pages']<=15,'parent query')
                        if m!= 'Swift':
                            match(y,result=ref['result'],words=ref['words'])
                        if m==E:
                            match(y,credits=ref['credits'],route=ref['route'],pages=1,rom_bytes=0)
                            continue
                        if m=='Swift':need(y['nonnearest']=='0','unsigned')
                        s=series[m][-1].copy()
                        add(s,dict(calls=1,online=v['credits'],max_online=v['credits'],records=v['pages'],public_query=v['rom_bytes'],
                            extra_pairs=4*v.get('loads',(0,0,0))[2]if m in G else 0,max_pages=v['pages'],
                            zero_sign=int(y.get('sign_only','0')),**{y['result']:1}))
                        series[m].append(s)
            need(not packets.read(1)and not events.read(1) and next(setup,None)is None and next(ledger,None)is None,'parent tail')

def gains(choices):
    return dict(wins=sum(a<b for a,b in choices),ties=sum(a==b for a,b in choices),losses=sum(a>b for a,b in choices))
def all_panels():
    for group in ['Factor','Demand','Fold','Strand','Duet','Union']:
        for m in (E,)+NEW:
            data=[y for label,r,y in joins if group in (label,'Union')]
            v=merge(y[m]for y in data)
            yield dict(panel=group,method=m,**priced(m,v),**gains([(s[m]['seal'],s[E]['seal'])for s in data]))
def prefix():
    for h in range(33):
        for m in ALL:
            data=[s[m][h] for r,s,tr in fresh.values()]
            v=merge(data)
            yield dict(method=m,H=h,**priced(m,v),**gains([(s[m][h]['seal']+s[m][h]['online'],s[E][h]['seal']+s[E][h]['online'])for r,s,tr in fresh.values()]))
def per_stream():
    for raw,(r,series,tr) in fresh.items():
        for m in ALL:
            for h in (0,1,4,8,16,32):
                x=series[m][h]
                yield dict(raw=raw,name=r['name'],family=r['family'],H=h,method=m,
                           **{k:v for k,v in priced(m,x).items()if k not in ('cold','init','stress','plan')})
def families():
    for f in sorted(set(r['family']for r,s,t in fresh.values())):
        for m in ALL:
            data=[s[m][32]for r,s,t in fresh.values()if r['family']==f]
            yield dict(family=f,method=m,**{k:v for k,v in priced(m,merge(data)).items()if k not in ('cold','init','stress','plan')})

def main():
    os.umask(0o077)
    need(not OUT.resolve().is_relative_to(ROOT),'scratch')
    OUT.mkdir()
    for i in range(2):newgroups('dold'+str(i),g.history(ROOT/'prior'))
    spec=get(C/'dgroups.json')
    tr=get(C/'dtruth.json')
    n=list(read(R/'dnew'))
    need(spec['ordered_wire_sha256']==sha(b''.join(b for _,b in n)) and spec['targets_sha256']==sha((C/'dtruth.json').read_bytes())and
         spec['seed']==tr['seed']==g.pin8.check(),'draw')
    newgroups('dscore',[('Duet',r,b,None)for r,b in n],tr)
    need(len(joins)==len(observed)==1775 and len(fresh)==48,'stream inventory')
    external()
    sums=list(all_panels())
    p=list(prefix())
    walk=list(timing())
    write('timings',walk)
    write('panels',sums)
    write('prefix',p)
    write('seals',pair_rows)
    write('streams',list(per_stream()))
    write('families',list(families()))
    aliases=[dict(packet=k,members=len(v),originals=' '.join(v))for k,v in sorted(provenance.items())if len(v)>1]
    write('equivalent',aliases)
    stats={}
    for q in ('Fresh','Archived','Additional','Union'):
        need(scopes[q]['calls']=={'Fresh':1536,'Archived':18784,'Additional':36480,'Union':56800}[q],'partition')
        stats[q]=dict(scopes[q])
    def study(z):
        n=[s for s in pair_rows if z=='All'or s['panel']==z]
        return dict(streams=len(n),choose_loss_after_dot_win=sum(s['dot_gain']>0 and s['choose_gain']<0 for s in n),
            choose_loss=sum(s['choose_gain']<0 for s in n),choose_win=sum(s['choose_gain']>0 for s in n),
            **{k:sum(s[k]for s in n)for k in 'low_save high_save solo_walks shared_walks solo_steps shared_steps parity dot_gain choose_gain'.split()})
    stats.update(paired=study('Duet'),paired_all=study('All'),repeated_packets=len(aliases),total_distinct_packets=len(provenance),
        max_equivalence=max(map(len,provenance.values())),all_packets=1775*5,
        fresh={t['method']:t for t in p if t['H']==32},disjoint=True,streams=1775)
    dump(OUT/'headline.json',stats)
    print('verified',len(observed),len(fresh),len(p),len(walk),stats['total_distinct_packets'],stats['Union'])
if __name__=='__main__':main()
