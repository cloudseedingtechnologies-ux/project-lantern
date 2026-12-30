"""Join raw challenges, clocks, packets and debit traces without changing experimental files."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,sys,json,statistics as st,lzma,hashlib,itertools,os
ROOT=Path(sys.argv[1]).resolve()
OUT=Path(sys.argv[2]).resolve()
sys.path[:0]=[str(ROOT/'demand6'),str(ROOT/'demand6'/'oracle')]
from inputs import sha,get,read,dumps,dump,need,listing
from charge_gate import PRICE
from physical import fmt,numeric
R=ROOT/'records'
CONTROL=ROOT/'controls'
A=('EagerReuse','Line102','Branch102','Safe102','Swift')
B=('Grid','Sieve','Fold')
C=('Local','Strand','StrandGrid')
ALL=A+B+C
PARENT=A[2]
DSETS=[('Factor','old','aB','old7a','s7a'),('Factor','old','bB','old7b','s7b'),
 ('Demand','new','scoreB','prior7','s7prior'),('Fold','panel7','base7a','score7a','s7first'),
 ('Strand','snew','sbaseA','s7grid','s7final')]
rows=defaultdict(list)

rawset=set();identities=set()
METRICS='calls YES IMPOSSIBLE HOLD lost_feasible lost_exclusion nonnearest zero_sign credits pages public_read high tries ties saved_grid saved_dot saved_end extra_rom page_loss credit_loss'.split()
SEAL='streams seal summary_payload radix attempts_reverted links attempted_links'.split()
MAX='peak bits mult max_pages max_summary max_setup'.split()
def num(r,k):return int(r.get(k)or 0)
def check(r,**x):
    for k,v in x.items():need(r[k]==str(v),('field',k,r[k],v))
def start(m):return 0 if m=='Swift'else 16616 if m in B+('StrandGrid',)else 1316
def logical(t):return t['pages']*512+t['public_read']
def score(a):return sum(PRICE[k]*v for k,v in a.items())
def csvs(folder,name):
    with (folder/(name+'.csv')).open()as f:yield from csv.DictReader(f)
def write(name,data):
    with (OUT/(name+'.csv')).open('x',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        w.writeheader();w.writerows(data)
def stat(t):
    return {k:t[k]for k in SEAL+METRICS+MAX}
def grouped(key):
    t=Counter()
    for m in key:
        for k in SEAL+METRICS:t[k]+=m[k]
        for k in MAX:t[k]=max(t[k],m[k])
    return t
def combine(m,t):
    p=start(m)
    extra=18020 if m in B+('StrandGrid',)else 0
    return dict(**stat(t),startup=p,hot=t['credits']+t['seal'],cold=t['credits']+t['seal']+p,query_bytes=logical(t),
        planner=extra,stress=t['credits']+t['seal']+p+extra+t['extra_rom']+t['radix'])
def same(x,y):return dumps(x)==dumps(y)
def require_price(a,b):
    need(score(a)==b,'sum of work')
def trace(t,cut,caps,raw):
    need(t['denied']is None and t['credits']<=24576 and 0<t['pages']<=15 and t['attempts']<=2,'budget')
    require_price(t['units'],t['credits'])
    if caps:
        need([p[0]for p in cut]==[0,t['credits']-1]and all(0<=p[1]<=p[0]and p[2]in PRICE for p in cut),'refusal')
    else:need(not cut,'prior check')
def clock_data(label,path,n,methods):
    a=get(CONTROL/path)
    h='strand7' if label=='Strand'else'fold7'
    need(a['seed']==get(ROOT/h/'draw.json')['seed'],'clock draw')
    raw={s['name']:s['raw']for s in rows[label]}
    reps=a['rounds']
    need(reps>=7 and len(raw)==n and len(a['samples'])==n*reps*len(methods)and len(a['affinity'])==1,'timing count')
    totals=defaultdict(list)
    seen=set()
    slots=set()
    for x in a['samples']:
        k=x['method'],x['rep'],x['name']
        j=x['position'],x['rep'],x['name']
        need(x['raw']==raw[x['name']]and x['method']in methods and k not in seen and j not in slots and
             x['rep']in range(reps)and x['position']in range(len(methods)),'timed sample')
        seen.add(k);slots.add(j)
        for field,first in [('cumulative_ns','setup_ns'),('wall_cumulative_ns','wall_setup_ns')]:
            v=[x[first]]+x[field]
            need(0<v[0]and len(v)==33 and v==sorted(v),'prefix time')
            totals[x['method'],x['rep'],field].append(v)
    for m in methods:
        ass='Swift'if m=='Swift'else'Grid'if m in B+('StrandGrid',)else'Step'
        startup=[z[ass]for z in a['init']]
        mid=int(st.median(startup))
        for h in range(33):
            def samples(t):return [sum(row[h]for row in totals[m,j,t])for j in range(reps)]
            c=samples('cumulative_ns');w=samples('wall_cumulative_ns')
            yield dict(panel=label,method=m,H=h,rounds=reps,initial_median_ns=mid,process_median_ns=int(st.median(c)),
               process_low=min(c),process_high=max(c),wall_median_ns=int(st.median(w)),wall_low=min(w),wall_high=max(w),
               cold_estimate_ns=mid+int(st.median(c)),observed_ns=dumps(c))
def section(ds,part,total):
    label,source,*sets=ds
    x=list(read(R/source))
    history=[(s,b)for i,(s,b)in enumerate(x)if i%total==part]
    paths=[R/w for w in sets]
    caps=[True,label in ('Fold','Strand'),label=='Strand']
    tags=[A,B,C]
    ledger=[csvs(i,'ledger')for i in paths]
    setup=[csvs(i,'setup')for i in paths]
    events=[lzma.open(i/'events.xz')for i in paths]
    images=[lzma.open(i/'packets.xz')for i in paths]
    for home in paths:
        r=get(home/'receipt.json')
        need((part,total,len(history))==(r['part'],r['total'],r['streams'])and listing(home)==r['files'],'stored group')
    if label in ('Fold','Strand'):
        small,full=('groups7','truth7')if label=='Fold'else('sgroups','struth')
        u=get(CONTROL/(small+'.json'));f=CONTROL/(full+'.json')
        need(sha(f.read_bytes())==u['targets_sha256']and
             sha(b''.join(b for s,b in history))==u.get('wires_sha256',u.get('ordered_wire_sha256')),'design')
        answers=get(f)['rows']
        need(len(answers)==len(history),'secondary targets')
    else:answers=None
    for j,(case,b)in enumerate(history):
        raw=case['raw'];name=case['name'];fam=case['family'];order=case['queries']
        need(b not in rawset and sha(b)==raw,'raw intersection')
        rawset.add(b)
        import struct
        nonzero=len({k for k,*v in struct.iter_unpack('<5h',b) if k})
        if answers:
            qref=answers[j]
            need((raw,name,fam,order)==(qref['raw'],qref['name'],qref['family'],qref['order']),'independent rows')
        e=json.loads(next(events[0]))
        need((e['name'],e['raw'])==(name,raw),'parent seal')
        states={};meta={};series={}
        for idx,arms in enumerate(tags):
            for m in arms:
                r=next(setup[idx]);meta[m]=r
                check(r,raw=raw,name=name,family=fam,method=m,reads=len(order),scope=case['scope'])
                if m=='Safe102':need(meta[r['choice']]['tree']==r['tree'],'alias')
                else:
                    pk=images[idx].read(15872)
                    need(len(pk)==15872 and r['tree']==sha(pk),'packet digest')
                need(num(r,'init')==start(m)and num(r,'keys')==num(meta[A[0]],'keys'),'price')
                if idx:require_price(json.loads(r['setup_units']),num(r,'setup'))
                t=states[m]=Counter(streams=1,seal=num(r,'setup'),summary_payload=num(r,'bytes_used'),
                   max_summary=num(r,'bytes_used'),max_setup=num(r,'setup'),radix=num(r,'radix'),
                   attempts_reverted=num(r,'reuse'),links=num(r,'active_links'),attempted_links=num(r,'link_count'))
                series[m]=[t.copy()]
        for pos,q in enumerate(order,1):
            need((raw,q)not in identities,'request duplicate');identities.add((raw,q))
            first=next(events[0]);a=json.loads(first)
            need((a['raw'],a['name'],a['q'])==(raw,name,q),'parent')
            parent=a['events'][PARENT]
            W=a['nearest'];target=a['truth']
            if answers:
                need(qref['targets'][str(q)]==dict(words=W,ties=a['ties'],decision=target),'independent truth')
            for idx,arms in enumerate(tags):
                if idx:
                    line=next(events[idx]);o=json.loads(line)
                    need((o['raw'],o['name'],o['q'],o['parent'])==(raw,name,q,sha(first))and set(o['items'])==set(arms),'row join')
                for m in arms:
                    r=next(ledger[idx]);s=meta[m]
                    check(r,raw=raw,method=m,name=name,family=fam,q=q,position=pos,tree=s['tree'],truth=target,
                          nearest=fmt(W),ties=a['ties'],event=sha(line if idx else first),scope=case['scope'])
                    if idx:
                        ev=o['items'][m];v=ev['paid']
                        check(r,parent=sha(first),tree=ev['tree'],bits=v['peak_result'],mult=v['peak_multiplier'])
                        trace(v,ev['cuts'],caps[idx],raw)
                        for k in ('box','outcome','words','stage','route','core','attempts'):
                            need(v[k]==parent[k],('parent match',k))
                        delta=ev['delta']
                        need(sum(delta)==parent['credits']-v['credits']and min(delta)>=0,'credit saving')
                        check(r,saved_grid=delta[0],saved_dot=delta[1],saved_end=delta[2])
                        if m in ('Local','Strand'):
                            need(parent['pages']>=v['pages']and parent['rom_bytes']==v['rom_bytes'],'local page')
                        if m in B+('StrandGrid',):
                            n=nonzero
                            check(r,extra_rom=(8*n-8-4*num(s,'magnitude'))if v['stage']!='mask'else 0)
                    else:
                        key=s['choice']if m=='Safe102'else m
                        v=a['events'][key]
                        trace(v,a['cuts'][key],True,raw)
                    check(r,result=v['outcome'],words=fmt(v['words']),credits=v['credits'],pages=v['pages'],rom_bytes=v['rom_bytes'],
                          stage=v['stage'],route=v['route'],tries=v['attempts'])
                    y=v['outcome'];w=v['words']
                    sign=y=='YES'and w!=W
                    if m!='Swift':need(y==target and w==(W if target=='YES'else[]),'signed')
                    else:need(y=='HOLD'and not w or y==target and (not w if y=='IMPOSSIBLE'else numeric(w)==numeric(W)),'baseline')
                    t=states[m]
                    t[y]+=1
                    t.update(calls=1,lost_feasible=int(y=='HOLD'and target=='YES'),lost_exclusion=int(y=='HOLD'and target!='YES'),
                        zero_sign=int(sign),credits=v['credits'],pages=v['pages'],public_read=v['rom_bytes'],
                        high=int(v['stage']in ('marked','refined')),tries=v['attempts'],ties=a['ties'],
                        saved_grid=num(r,'saved_grid'),saved_dot=num(r,'saved_dot'),saved_end=num(r,'saved_end'),extra_rom=num(r,'extra_rom'),
                        credit_loss=int(v['credits']>parent['credits']),page_loss=int(v['pages']>parent['pages']))
                    for metric,val in [('peak',v['credits']),('max_pages',v['pages']),('bits',num(r,'bits')),('mult',num(r,'mult'))]:t[metric]=max(t[metric],val)
                    if label in ('Fold','Strand')or pos==len(order):series[m].append(t.copy())
        rows[label].append(dict(name=name,raw=raw,family=fam,keys=num(meta[PARENT],'keys'),series=series))
    for a in events+images:need(not a.read(1),'unread tail');a.close()
    for t in ledger+setup:need(next(t,None)is None,'extra row')
def view(data,m,h):
    return grouped(r['series'][m][h]for r in data)
def main():
    os.umask(0o077)
    need(not OUT.resolve().is_relative_to(ROOT),'scratch outside package')
    OUT.mkdir()
    for idx,x in enumerate(DSETS):section(x,idx%2 if idx<2 else 0,2 if idx<2 else 1)
    need(len(rawset)==1727 and len(identities)==18784,'distinct inputs')
    t=list(clock_data('Fold','t7.json',64,A+B))+list(clock_data('Strand','stime.json',48,ALL))
    write('timings',t)
    panels=[];prefix=[];bygroup=[];per_stream=[]
    results={}
    for label,allrows in rows.items():
        results[label]={}
        for m in ALL:
            v=combine(m,view(allrows,m,-1))
            results[label][m]=v
            panels.append(dict(panel=label,method=m,**v))
            groupnames=sorted({x['family']for x in allrows})
            for g in groupnames:
                family=[x for x in allrows if x['family']==g]
                u=combine(m,view(family,m,-1))
                bygroup.append(dict(panel=label,family=g,method=m,**u))
            for r in allrows:
                v=r['series'][m][-1]
                b=r['series'][PARENT][-1]
                per_stream.append(dict(panel=label,raw=r['raw'],name=r['name'],family=r['family'],keys=r['keys'],
                      method=m,**stat(v),hot_delta=v['credits']+v['seal']-b['credits']-b['seal'],bytes_delta=logical(v)-logical(b)))
            if label not in ('Fold','Strand'):continue
            for h in range(33):
                ctr=Counter()
                for r in allrows:
                    v=r['series'][m][h];b=r['series'][PARENT][h]
                    c=v['seal']+v['credits']-b['seal']-b['credits'];d=logical(v)-logical(b)
                    for j,s in [('hot',c),('bytes',d)]:ctr[j+('_win'if s<0 else'_loss'if s>0 else'_tie')]+=1
                prefix.append(dict(panel=label,H=h,method=m,**combine(m,view(allrows,m,h)),
                     **{j+'_'+p:ctr[j+'_'+p]for j in ('hot','bytes')for p in ('win','tie','loss')}))
    sums={m:stat(view(sum(rows.values(),[]),m,-1))for m in ALL}
    for m in ALL:
        s=sums[m]
        if m!='Swift':need((s['YES'],s['IMPOSSIBLE'],s['HOLD'],s['zero_sign'])==(17423,1361,0,0),'combined')
    write('panels',panels);write('families',bygroup);write('prefix',prefix);write('per_stream',per_stream)
    report=dict(streams=len(rawset),requests=len(identities),observations=len(identities)*len(ALL),
       unique_raw_and_requests=True,results=results,descriptive=sums,branch=PARENT)
    dump(OUT/'headline.json',report)
    print(dumps(dict(streams=len(rawset),requests=len(identities),tables=listing(OUT))))
if __name__=='__main__':main()
