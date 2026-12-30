"""Independent readback of saved stream, packet, event, answer and cost identities.
Usage: python3 -IBS summary.py PACKAGE NEW_OUTPUT
"""
from pathlib import Path
from collections import defaultdict,Counter
from statistics import median
import csv,lzma,sys,json,hashlib,os
R=Path(sys.argv[1]).resolve()
O=Path(sys.argv[2])
sys.path[:0]=[str(R/'demand6'/'oracle'),str(R/'demand6')]
import physical as P
from inputs import listing,sha,read,need,dump,get
E,L,B,S,W=M=('EagerReuse','Line102','Branch102','Safe102','Swift')
U={'Add':1,'Sub':1,'USub':1,'Mult':2,'FloorDiv':8,'RShift':1,'LShift':1,'BitAnd':1,
   'abs':1,'min':1,'max':1,'bit_length':1,'Compare':1,'isqrt':64,'rom':4,'wide':2}
def price(a):
    need(all(type(v)is int and v>=0 for v in a['units'].values()) and a['credits']==sum(U[z]*n for z,n in a['units'].items()),'weighted sum')
def records(f):
    with f.open(newline='')as g:yield from csv.DictReader(g)
def save(file,data):
    with (O/file).open('x',newline='')as f:
        d=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        d.writeheader()
        d.writerows(data)
def init(m):return 1316 if m!=W else 0
def num(a,k):return int(a[k]or 0)
def fields(a,**extra):need(all(a[k]==str(s) for k,s in extra.items()),('fields',extra,{k:a[k]for k in extra}))
def group(ss,n):
    a={m:next(ss)for m in M}
    for m,v in a.items():
        fields(v,method=m,**{k:n[k]for k in ('scope','name','family','raw')})
    return a
def unpack(s,sums,f,p,metadata,past):
    h=s['raw']
    setup=group(sums,s)
    x=json.loads(next(f));g=x['setup']
    need(x['name']==s['name'] and x['raw']==h,'stream name')
    j=len(metadata[0]);neg=sum(k<0 for k in metadata[0])
    template=g['branch'];n=template['ops'];mask=template['mask'];prop=template['prop']
    price(g['line']);price(template)
    need((j,neg,mask,prop)==(template['keys'],template['index_surcharge'],sum(1<<(i-1) for i,z in metadata[1].items() if not z),sum(1<<(i-1)for i in metadata[1])),'independent geometry')
    need(n<=min(254,126+j)and n>=0,'size')
    add=j+neg+254+2*n;cut=7*(254-n) if mask!=15 else 0
    method,fee=g['safe']
    need((method,fee)==((B if j<=35 and mask!=15 else L),1 if mask==15 else 2),'selector')
    need(method==L or (cut-add>=390-11*j and cut-add>=fee),'safe saving')
    l=g['line']['credits']
    budget={E:g['eager']['credits'],L:l,B:l+add,W:30720+4*j}
    budget[S]=budget[method]+fee
    need(budget[B]==template['protocol_credits']==template['credits']+neg and budget[W]==20480+g['swift']['estimate'],'surcharge')
    if h in past:
        old=past[h]
        fields(old,credits=budget[E],packet=setup[E]['tree'])
    uses={E:8192,L:6+(101*j+7)//8,W:3+14*j}
    uses[B]=uses[L]+3*n
    uses[S]=uses[method]
    packets={k:p.read(15872)for k in (E,L,B,W)}
    packets[S]=packets[method]
    for m in M:
        b=packets[m]
        need(len(b)==15872 and not any(b[uses[m]:]),'padding '+m)
        fields(setup[m],keys=j,neg=neg,terms=n,mask=mask,prop=prop,reads=len(s['queries']),branch_extra=add,branch_saved=cut,
               choice=method if m==S else '',setup=budget[m],bytes_used=uses[m],tree=sha(b),public=1328 if m!=W else 62464,
               init=init(m)or'',syntax_setup=budget[m]-(neg if m==B or (m==S and method==B)else 0))
    return setup,method,packets[E],g['eager']['public_reads']*83
def event(t,rows,q,i,s,g,chosen,packet,meta):
    a=json.loads(t)
    need((a['raw'],a['name'],a['q'])==(s['raw'],s['name'],q),'q order')
    r=group(rows,s);w=a['events']
    need(set(w)=={E,L,B,W},'arm list')
    w[S]=w[chosen]
    need(a['cuts'][S]==['identical packet and code',chosen],'safe receipt')
    bounds=P.intervals(*meta,q)
    nearest,ties=P.nearest(bounds)
    d,rho=P.decision(bounds,nearest)
    need((bounds,nearest,ties,d,rho)==(list(map(tuple,a['bounds'])),a['nearest'],a['ties'],a['truth'],tuple(a['ratio'])if a['ratio'] else None),'truth')
    mask,mark,ctr=P.packet_row(packet,q)
    box=[ctr,498 if mark else 102,mask]
    for j,(lo,hi)in enumerate(bounds):
        need((ctr[j]-2)<<(P.F-box[1])<=lo<=hi<=(ctr[j]+2)<<(P.F-box[1]),'containment')
    for m in M:
        row=r[m];z=w[m];words=z['words'];state=z['outcome'];price(z)
        if m!=W:
            need(z['box']==box and z['credits']==z['pre']+w[E]['credits'] and
                (state,words)==(w[E]['outcome'],w[E]['words'])==(d,nearest if d=='YES'else[]),'matched')
            need(z['pages']<=8 and z['credits']<=24179 and z['peak_result']<=1023 and z['peak_multiplier']<=511 and z['attempts']<=2,'ceiling')
        need(z['denied']is None and 0<z['credits']<=24576 and z['pages']<=15 and z['attempts']<=10,'resource cap')
        if state=='YES':
            need(d=='YES'and len(words)==4 and P.decision(bounds,words)[0]=='YES','wrong delivery')
        else:need(not words and (state=='HOLD'or state==d=='IMPOSSIBLE'),'wrong other')
        numeric=state=='YES'and P.numeric(words)!=P.numeric(nearest)
        sign=state=='YES'and not numeric and words!=nearest
        fields(row,q=q,position=i,tree=g[m]['tree'],event=sha(t),result=state,words=P.fmt(words),truth=d,nearest=P.fmt(nearest),
           ties=ties,nonnearest=int(numeric),sign_only=int(sign),credits=z['credits'],pages=z['pages'],rom_bytes=z['rom_bytes'],
           tries=z['attempts'],stage=z['stage'],route=z['route'],pre=z['pre'],core=z['core'],bits=z['peak_result'],mult=z['peak_multiplier'])
        if m!=S:
            trials=a['cuts'][m]
            need(len(trials)==2 and all(v==y and 0<=x<=y and why for (v,x,why),y in zip(trials,(0,z['credits']-1))),'cut')
        if m in (E,W)and s.get('zero' if m==E else 'swift'):
            need([row['tree'],state,row['words'],z['credits']]==s['zero' if m==E else 'swift'][i-1],'prior')
    need(w[L]['credits']-w[B]['credits']==int(g[B]['branch_saved']),'step comparison')
    return r,rho
def check(src,part,total,past,identities):
    base=R/'records'/('scoreB' if src=='new'else ('aB','bB')[part])
    r=get(base/'receipt.json')
    need((r['files'],r['verified'],r['total'],r['part'])==(listing(base),True,total,part),'receipt')
    rows=records(base/'ledger.csv');sums=records(base/'setup.csv')
    processed=0;calls=0
    with lzma.open(base/'events.xz')as f,lzma.open(base/'packets.xz')as p:
        for idx,(s,b)in enumerate(read(R/'records'/src)):
            if idx%total!=part:continue
            h=s['raw'];need(b not in identities and (src=='new'or h in past),'raw identity')
            identities.add(b)
            meta=P.group(b)
            g,c,packet,rom=unpack(s,sums,f,p,meta,past)
            rr=[]
            for i,q in enumerate(s['queries'],1):
                row,rho=event(next(f),rows,q,i,s,g,c,packet,meta)
                rr.append((q,row,rho));calls+=1
            processed+=1
            yield s,g,rr,rom
        need(not f.read(1) and not p.read(1),'extra binary data')
    need(next(rows,None)is None and next(sums,None)is None and (processed,calls)==(r['streams'],r['calls']),'extra rows')
def tim(data):
    a=get(R/'controls'/'fresh6time.out');rounds=a['rounds']
    v=defaultdict(Counter);inputs=set();t=[];counts=Counter()
    need(len(a['samples'])==64*rounds*5 and rounds>=5,'sample size')
    for row in a['samples']:
        k=row['rep'],row['method'],row['raw']
        need(k not in inputs and k[2] in data and row['name']==data[k[2]] and 0<=k[0]<rounds and k[1]in M,'timing identity')
        inputs.add(k)
        counts[k[:2]]+=1
        for clock,s in [('cpu',''),('wall','wall_')]:
            x=[row[s+'setup_ns']]+row[s+'cumulative_ns']
            need(len(x)==33 and 0<x[0] and x==sorted(x),'measurement order')
            for i,y in enumerate(x):v[k[1],i,clock][k[0]]+=y
    need(len(counts)==5*rounds and set(counts.values())=={64},'rotations')
    for i in range(33):
        for m in M:
            row=dict(H=i,method=m)
            for c in ['cpu','wall']:
                vals=v[m,i,c]
                row[c+'_median_ns']=median(vals.values());row[c+'_min_ns']=min(vals.values());row[c+'_max_ns']=max(vals.values())
                for j in range(rounds):row[c+'_ns_'+str(j)]=vals[j]
            t.append(row)
    save('timing.csv',t)
    return dict(rounds=rounds,affinity=a['affinity'],init_median_ns={k:median(t)for k,t in zip(a['init_labels'],zip(*a['initialization_ns']))},
        cpu_median_ns={str(j):{m:median(v[m,j,'cpu'].values())for m in M}for j in (0,1,4,8,16,32)},
        cpu_wins={m:[j for j in range(1,33)if median(v[m,j,'cpu'].values())<median(v[E,j,'cpu'].values())]for m in M})
def summarize():
    os.umask(0o077);O.mkdir()
    past={x['raw']:x for x in records(R/'eager6'/'retrospective.csv')if x['tag']not in ['Fixed','trial','Four','Seal','Relay']}
    prior=set()
    allrows=[];changes=[];split=[];family=[];summary={}
    profile=defaultdict(Counter);samples={};hists=[];detailed=[];margins=[]
    for src,total in [('new',1),('old',2)]:
        ident=set();cases=set();stats=defaultdict(Counter);fam=defaultdict(Counter);oldprice=0
        for part in range(total):
            for s,g,rr,rom in check(src,part,total,past,ident):
                clean={k:s[k]for k in ('scope','name','family','raw')};hh=s['raw']
                if src=='new':samples[hh]=s['name']
                else:oldprice+=int(past[hh]['old'])
                if src=='new':need(len(rr)==32,'length')
                for m in M:
                    o=stats[m]
                    o['setup']+=int(g[m]['setup']);o['syntax_setup']+=int(g[m]['syntax_setup']);o['setup_rom']+=rom if m==E else 0
                    o['streams']+=1;o['max_packet']=max(o['max_packet'],int(g[m]['bytes_used']))
                    o['packet_used']+=int(g[m]['bytes_used'])
                j,b,c,mask,add,cut=(int(g[B][x])for x in ('keys','neg','terms','mask','branch_extra','branch_saved'))
                costs={m:int(g[m]['setup'])for m in M};qsum=Counter();rs=Counter();romq=Counter()
                fork=0;ties=0;zeros=0;held=0;signs=0
                for H,(q,r,rho)in enumerate(rr,1):
                    need((hh,q)not in cases,'duplicate request')
                    cases.add((hh,q))
                    margins.append(dict(batch=src,**clean,q=q,truth=r[E]['truth'],lower=''if rho is None else rho[0],upper=''if rho is None else rho[1]))
                    for m in M:
                        row=r[m];o=stats[m];v=row['result'];fi=fam[s['family'],m]
                        for c0 in [o,fi]:
                            c0['calls']+=1;c0[v]+=1;c0['credits']+=int(row['credits'])
                            for k in ('nonnearest','sign_only'):c0[k]+=int(row[k])
                        o['zero_targets']+=rho is None
                        o['tie_lanes']+=int(row['ties'])
                        o['reads']+=int(row['pages'])*512
                        o['rom']+=int(row['rom_bytes'])
                        o['fallback_calls']+=int(row['tries'])>1
                        o['hold_'+row['truth']]+=v=='HOLD'
                        o['stage_'+row['stage']]+=1
                        for k in ('credits','tries','pages','bits','mult'):
                            o['peak_'+k]=max(o['peak_'+k],num(row,k))
                        qsum[m]+=int(row['credits']);rs[m]+=512*int(row['pages']);romq[m]+=int(row['rom_bytes'])
                    ties+=int(r[E]['ties']);zeros+=rho is None;held+=r[W]['result']=='HOLD'
                    signs+=int(r[W]['sign_only'])
                    if (r[W]['result'],r[W]['words'])!=(r[E]['result'],r[E]['words']):
                        changes.append(dict(batch=src,**clean,q=q,truth=r[W]['truth'],swift=r[W]['result'],before=r[W]['words'],
                          matched=r[E]['result'],after=r[E]['words'],nearest=r[E]['nearest'],number=int(r[W]['nonnearest']),sign_only=int(r[W]['sign_only'])))
                    if src!='new':continue
                    vals={m:costs[m]+qsum[m]for m in M}
                    threshold=(896*H-508)//(7*H+4)
                    arm=B if mask!=15 and j<=threshold else L
                    select=1 if mask==15 else 2
                    need(vals[B]-vals[L]==add-H*cut and vals[S]<=vals[L]+2,'charge comparison')
                    if arm==B:need(vals[B]<=vals[L],'known horizon')
                    if H in (1,2,4,8,16,32):
                        detailed.append(dict(**clean,H=H,keys=j,negative=b,products=c,mask=mask,selected=g[S]['choice'],known_H=arm,
                           **vals,branch_minus_eager=vals[B]-vals[E],branch_minus_line=vals[B]-vals[L],sign_changes=signs))
                    for m in M+('KnownH',):
                        dst=profile[H,m];a=arm if m=='KnownH'else m
                        added=select if m=='KnownH'else 0
                        dst['setup']+=costs[a]+added;dst['syntax_setup']+=int(g[a]['syntax_setup'])+added
                        dst['queries']+=qsum[a];dst['streams']+=1;dst['query_read_bytes']+=rs[a];dst['rom_bytes']+=romq[a]
                        dst['setup_rom_bytes']+=rom if a==E else 0
                        dst['unrounded_used']+=int(g[a]['bytes_used'])
                        dst['zero_sign_differences']+=signs if a==W else 0
                        for mm in [E,L,B]:
                            delta=vals[a]+added-vals[mm]
                            dst['cheaper_'+mm]+=delta<0;dst['dearer_'+mm]+=delta>0;dst['same_'+mm]+=delta==0
        expect=(64,2048) if src=='new'else(1551,13152)
        need((len(ident),len(cases))==expect,'distinct cases')
        raw_overlap=len(prior&ident)
        if src=='new':prior=ident;newkeys=cases
        summary[src]={}
        for m in M:
            c=stats[m]
            t={k:c[k]for k in 'streams calls YES IMPOSSIBLE HOLD hold_YES hold_IMPOSSIBLE nonnearest sign_only tie_lanes zero_targets fallback_calls stage_ordinary stage_refined stage_marked stage_mask stage_sealed stage_swift setup syntax_setup credits setup_rom reads rom packet_used max_packet peak_credits peak_pages peak_tries peak_bits peak_mult'.split()}
            t.update(initialization=init(m),all_credits=c['setup']+c['credits']+init(m))
            allrows.append(dict(batch=src,method=m,**t))
            summary[src][m]={k:t[k]for k in 'YES IMPOSSIBLE HOLD hold_YES hold_IMPOSSIBLE nonnearest sign_only setup credits all_credits peak_credits peak_bits peak_mult'.split()}
        for (k,m),o in sorted(fam.items()):
            family.append(dict(batch=src,family=k,method=m,**{k:o[k]for k in ('calls','YES','IMPOSSIBLE','HOLD','sign_only','nonnearest','credits')}))
        print('Verified',src,len(ident),len(cases),flush=True)
    for (h,m),o in sorted(profile.items()):
        need(o['streams']==64,'prefix')
        row=dict(H=h,method=m,**o,cold=init(m)+o['setup']+o['queries'],syntax_cold=init(m)+o['syntax_setup']+o['queries'])
        split.append(row)
    points={i:{a['method']:a['cold']for a in split if a['H']==i}for i in range(1,33)}
    wins={m:[h for h,x in points.items()if x[m]<x[E]]for m in points[1]}
    save('prefix.csv',split);save('per_stream.csv',detailed);save('methods.csv',allrows)
    save('families.csv',family);save('repairs.csv',changes);save('margins.csv',margins)
    need(raw_overlap==len(newkeys&cases)==0,'disjointness')
    result=dict(fresh=2048,prior=13152,disjoint=True,raw_overlap=raw_overlap,request_overlap=len(newkeys&cases),
        before_eager_old_setup=oldprice,results=summary,prefixes={str(i):points[i]for i in(1,2,4,8,16,32)},lower_total_than_eager=wins,
        measurements=tim(samples),ratio_denominator=P.DEC,lock=sha((R/'demand6/lock.json').read_bytes()),draw=sha((R/'demand6/draw.json').read_bytes()))
    dump(O/'headline.json',result)
    print('PASS',sha((O/'headline.json').read_bytes()),len(changes),'Swift differences')
if __name__=='__main__':summarize()
