"""Qualify three matched solvers, a sealed schedule selector and the old Swift reader."""
from pathlib import Path
from collections import Counter
import os,lzma,sys,csv,json
D=Path(__file__).resolve().parent
R=D.parent
sys.path[:0]=[str(D),str(D/'kit'),str(D/'oracle'),str(R/'eager6'),str(R/'demand_ref')]
from inputs import need,dumps,get,sha,dump,listing,read
import pin,branch,choice,bill,ref,physical,eager,zero102,eager_meter,eager_bill
from swift_adapter import swift,direct
NAMES=('EagerReuse','Line102','Branch102','Safe102','Swift')
CHOICES=NAMES[1:3]
def write(f,rows):
    with f.open('x',newline='')as x:
        w=csv.DictWriter(x,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def byte(x):return hex(x)
def physical_check(box,limits):
    X,F,mask=box
    for j,(x,(a,b))in enumerate(zip(X,limits)):
        need((x-2)<<(physical.F-F)<=a<=b<=(x+2)<<(physical.F-F),'enclosure')
        need(((mask>>j)&1)==(a==b==0),'zero check')
def packed_truth(raw,base,err,stream):
    v=zero102.SignedReceiver(raw,base)
    a=physical.group(raw)
    for q,box in err.items():
        mask,marked,h=physical.packet_row(base,q)
        need(box==(tuple(h),498 if marked else 102,mask),'complete reference')
    if stream['scope']=='new':
        need(set(err)==set(stream['queries']),'new coverage')
    return v,a
def record_event(dest,d):
    b=dumps(d).encode('ascii')+b'\n'
    dest.write(b)
    return sha(b)
def account(d):
    return d['credits']==sum(n*bill.gate.PRICE[k]for k,n in d['units'].items())
def verify_signed(proc,answer,box,v):
    need(v['denied'] is None and v['box']==box and v['credits']<=24179 and
         v['peak_result']<=1023 and v['peak_multiplier']<=511 and v['pages']<=8 and v['attempts']<=2 and account(v),'paid query')
    need((answer.outcome,answer.words,answer.route)==(v['outcome'],v['words'],v['route']),'unmetered')
    cost=v['credits']
    need(proc(cost)==v,'exact cap')
    trials=[]
    for price in (0,cost-1):
        y=proc(price)
        need(y['denied'] and y['outcome']=='HOLD'and not y['words'] and y['credits']<=price and account(y),'withhold')
        trials.append([price,y['credits'],y['denied']])
    return trials
def test_swift(p,rom,q,bounds):
    v=swift.read(p,rom,q)
    need(len(v['trace'])==1 and v['denied']is None and v['credits']<=24576 and account(v),'swift budget')
    t=v['trace'][0]
    physical_check((t['centers'],330,t['mask']),bounds)
    need((v['outcome'],v['words'])==direct(p,rom,q),'swift unmetered')
    cost=v['credits']
    need(swift.read(p,rom,q,cost)==v,'swift cap')
    trials=[]
    for price in (0,cost-1):
        y=swift.read(p,rom,q,price)
        need(y['denied']and y['outcome']=='HOLD'and not y['words'] and y['credits']<=price and account(y),'swift withhold')
        trials.append([price,y['credits'],y['denied']])
    v.update(stage='swift',route=v['reason'],pages=len(v['visits']),rom_bytes=v['table_bytes'],core='',pre='',peak_multiplier='',peak_result='')
    return v,trials
def match(s,b,rom,target,eventfd,packetfd):
    raw=s['raw'];name=s['name'];need(sha(b)==raw,'input')
    p=eager.seal(b)
    g=eager_meter.measure(b)
    line,L=bill.setup(b,'Line102');br,B=bill.setup(b,'Branch102')
    both=ref.assess(b,br,line)
    direct_reader,a=packed_truth(b,p,both,s)
    ss,t=choice.seal(b)
    variant,cost=choice.select(L['mask'],L['keys'])
    need(variant==t and ss==(br if t=='Branch102'else line),'choice')
    J=L['keys'];neg=sum(k<0 for k in a[0]);C=B['ops']
    need(C<=min(254,126+J) and L['mask']==g['mask'] and J==g['keys'],'branch count')
    overhead=J+neg+254+2*C
    saving=7*(254-C) if L['mask']!=15 else 0
    need(B['credits']-L['credits']==overhead-neg,'meter excludes negative index')
    # Retain the preregistered conservative debit for each negative index.
    # The locked syntax meter omits indexing. Report both conventions explicitly.
    B=dict(B,index_surcharge=neg,protocol_credits=B['credits']+neg)
    if t=='Branch102':need(saving>=overhead+cost,'safe')
    old=swift.build(b,rom);sp=swift.account(b,old)
    pks=[p,line,br,ss,old]
    digest=[sha(x)for x in pks]
    for w in (p,line,br,old):packetfd.write(w)
    P=[];rows=[]
    init=(g['credits'],L['credits'],B['protocol_credits'],(B['protocol_credits'] if t=='Branch102'else L['credits'])+cost,sp['estimate']+20480)
    sizes=(8192,L['length'],B['length'],(B if t=='Branch102'else L)['length'],3+14*J)
    for method,ph,z,sz in zip(NAMES,digest,init,sizes,strict=True):
        P.append(dict(scope=s['scope'],name=name,family=s['family'],raw=raw,method=method,tree=ph,keys=J,neg=neg,mask=L['mask'],prop=L['prop'],
               terms=C,branch_extra=overhead,branch_saved=saving,setup=z,
               syntax_setup=z-(neg if method=='Branch102'or(method=='Safe102'and t=='Branch102')else 0),bytes_used=sz,reads=len(s['queries']),choice=t if method=='Safe102'else'',
               init=1316 if method!='Swift'else'',public=1328 if method!='Swift'else 62464))
    record_event(eventfd,dict(name=name,raw=raw,setup=dict(eager=g,line=L,branch=B,swift=sp,safe=[t,cost])))
    clients={m:branch.Client(b,m,d)for m,d in [('Branch102',br),('Line102',line)]}
    if target is not None:need((raw,name,s['queries'])==(target['raw'],target['name'],target['order']),'third reader')
    for idx,q in enumerate(s['queries']):
        k=(s['scope'],name,raw,q)
        bounds=physical.intervals(*a,q)
        W,ties=physical.nearest(bounds)
        decision,margin=physical.decision(bounds,W)
        box=both[q];physical_check(box,bounds)
        if target is not None:
            y=target['targets'][str(q)]
            need((W,ties,decision)==(y['words'],y['ties'],y['decision']),('independent',k))
        expected=direct_reader.ask(q)
        f={};tests={}
        for method,pk in [('EagerReuse',p),('Line102',line),('Branch102',br)]:
            if method=='EagerReuse':
                answer=expected
                proc=lambda cap:eager_bill.measure(pk,q,cap)
            else:
                answer=clients[method].ask(q)
                proc=lambda cap:bill.charged(pk,q,method,cap)
                need(answer==expected,('old reader differs',k))
            r=f[method]=proc(24576)
            tests[method]=verify_signed(proc,answer,box,r)
        m=f['Line102'];n=f['Branch102']
        need(m['stage']==n['stage'] and m['credits']-n['credits']==saving,'price theorem')
        need(all(r['credits']-r['pre']==f['EagerReuse']['credits']for r in f.values()),'paid tail')
        f['Safe102']=f[t];tests['Safe102']=['identical packet and code',t]
        f['Swift'],tests['Swift']=test_swift(old,rom,q,bounds)
        idn=record_event(eventfd,dict(name=name,raw=raw,q=q,nearest=W,truth=decision,ties=ties,bounds=bounds,ratio=margin,
                                     cuts=tests,events={u:w for u,w in f.items() if u!='Safe102'}))
        for method,code in zip(NAMES,digest,strict=True):
            z=f[method];w=z['words'];v=z['outcome']
            if method=='EagerReuse' and 'zero' in s:need([code,v,physical.fmt(w),z['credits']]==s['zero'][idx],('zero parent',k))
            if method=='Swift'and s.get('swift'):need([code,v,physical.fmt(w),z['credits']]==s['swift'][idx],('swift parent',k))
            if v=='YES':
                need(physical.decision(bounds,w)[0]=='YES' and decision=='YES' and len(w)==4,('delivery',k))
            else:
                need(not w and (v=='HOLD'or v==decision=='IMPOSSIBLE'),('claim',k))
            numeric=v=='YES'and physical.numeric(w)!=physical.numeric(W)
            sign=v=='YES'and not numeric and list(w)!=W
            row=dict(scope=s['scope'],name=name,family=s['family'],raw=raw,q=q,position=idx+1,method=method,tree=code,event=idn,result=v,
                words=physical.fmt(w),truth=decision,nearest=physical.fmt(W),ties=ties,nonnearest=int(numeric),sign_only=int(sign),
                credits=z['credits'],pages=z['pages'],rom_bytes=z['rom_bytes'],tries=z['attempts'],stage=z['stage'],route=z['route'],
                pre=z['pre'],core=z['core'],bits=z['peak_result'],mult=z['peak_multiplier'])
            rows.append(row)
    return P,rows
def main(src,dest,part,total,external=None):
    os.umask(0o077)
    seed=pin.check()
    dest.mkdir()
    raw=list(read(src))
    targets=None
    if external is not None:
        T=get(external);need(T['seed']==seed and len(T['rows'])==len(raw),'targets')
        targets=T['rows']
    rom=swift.make()
    meta=[];records=[]
    with lzma.open(dest/'events.xz','xb',preset=2)as f,lzma.open(dest/'packets.xz','xb',preset=2)as g:
        for i,(case,b)in enumerate(raw):
            if i%total!=part:continue
            p,w=match(case,b,rom,None if targets is None else targets[i],f,g)
            meta+=p;records+=w
            if i<5 or i%32<total:print(i,case['name'],flush=True)
    write(dest/'setup.csv',meta);write(dest/'ledger.csv',records)
    stats={t:dict(Counter(r['result']for r in records if r['method']==t),
                wrong_numeric=sum(r['nonnearest']for r in records if r['method']==t),wrong_sign=sum(r['sign_only']for r in records if r['method']==t),
                peak=max(r['credits']for r in records if r['method']==t),credits=sum(r['credits']for r in records if r['method']==t))for t in NAMES}
    report=dict(part=part,total=total,verified=True,summary=stats,streams=len(meta)//5,calls=len(records)//5,files=listing(dest))
    dump(dest/'receipt.json',report)
    print(dumps(stats))
if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),*map(Path,sys.argv[5:]))
