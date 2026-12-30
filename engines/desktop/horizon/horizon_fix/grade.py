"""Judge actual outputs, refusal behavior and per-lane nearest claims from the original ticks."""
from pathlib import Path
import sys,csv,lzma,json,hashlib,os
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import inputs,hybrid as hy,compact as ck,reach,repair,moment,tensor
from spectrum import old,need,sha
from assay import truth,fmt,numeric,dumps,get,tag,listing,snapshot
sw=hy.orbit
sp=hy.sp
def contract(ref,stage):
    f,dots,mu,active,y,w,route,risk=stage
    need(f in (105,348,532) and len(dots)==5 and dots[0]>0,'stage shape')
    need(ref.contains_y(tuple(a-2 for a in mu),tuple(a+2 for a in mu),1<<(133+f)),'containment')
    for x,m in zip(dots[1:],mu,strict=True):
        q,r=divmod(x<<(126+f),dots[0])
        need(q+int(bool(r)and q%2==0)==m,'jam')
    if y=='YES':need(ref.check(w)[0]=='PASS','intermediate')
    elif y=='IMPOSSIBLE':need(ref.feasibility=='IMPOSSIBLE','negative')
    else:need(y=='HOLD','state')
    need((route=='zero')==ref._zero,'zero witness')
def assess(obj,ref,nearest,truth,track=False):
    y=obj['decision'];w=tuple(obj['words']);t=obj['credits']
    need(type(t)is int and 0<t<=24576 and not obj.get('denied')and 0<=obj['visits']<=15 and obj['attempts']<=10,'charge')
    need((y=='YES'and len(w)==4)or(y in ('HOLD','IMPOSSIBLE')and not w),'output')
    need(y=='HOLD'or truth==('POSSIBLE'if y=='YES'else'IMPOSSIBLE'),'feasibility')
    mismatch=unproved=0
    if y=='YES':
        need(ref.check(w)[0]=='PASS','incorrect returned words')
        mismatch=sum(1<<i for i,(c,z)in enumerate(zip(w,nearest,strict=True))if c!=z)
        unproved=int(obj.get('uncertain',0)) if track else None
        if track:need(mismatch&~unproved==0,('false nearest claim',w,nearest,mismatch,unproved))
    return dict(y=y,w=fmt(w),v=t,b=obj['visits']*512+obj['public_reads'],visits=obj['visits'],attempts=obj['attempts'],
       miss=int(bool(mismatch)and numeric(w)!=numeric(nearest)),sign=int(bool(mismatch)and numeric(w)==numeric(nearest)),
       mismatch=mismatch,risk=unproved,cert=int(track and y=='YES'and not unproved))
def captest(z,f):
    t=z['credits']
    need(f(t)==z,'exact cap')
    cuts=[]
    for k in (t-1,0):
        a=f(k)
        need(a['denied']and not a['words']and not a['stages']and a['decision']=='HOLD'and 0<=a['credits']<=k,'cut')
        cuts.append([k,a['credits'],a['denied']])
    return cuts
def plan(raw,H):
    items,light,cost=ck.screening(raw)
    j=len(items);proceed=ck.eligible(j,light,H)
    early,fee,reads=hy.prefix(raw,H)
    need(not early or not proceed,'early decision')
    if j<=ck.MAX:
        plain=ck.finish(raw,items,light,cost)
        ev=tensor.add(plain)
        for h in (plain,ev.seal):
            need(ck.header(h.packet)==(j,h.counts,h.fixed)and
                 sorted(ck.decode(h.packet))==[(x,y,tuple(v))for x,y,v in items]and
                 len(h.packet)==15872 and h.used<=7680 and not any(h.packet[h.used:]),'layout')
        need(ev.width<=1023 and ev.mult<=511 and ev.fee<=moment.Budget,'sign work')
    else:plain=ev=None
    base=sp.prepare_wire(raw);q=sp.describe(base)
    mirror=hy.live.prepare_wire(raw,sp=sp);m=hy.live.describe(mirror,sp=sp)
    need(base.packet==mirror.packet and base.rom==mirror.rom and
        (q['setup'],q['public_reads'],q['raw_reads'])==(m['unpaired_setup'],m['unpaired_public'],m['unpaired_raw']),'mirror identity')
    h=hy.make(raw,H)
    hx=hy.receipt(h)
    goal=ev.seal.digest if proceed else m['packet']
    need(h.route==('Ray'if proceed else 'Checked')and hx['packet']==goal and hx['raw']==sha(raw),'planned')
    total=fee+(0 if early else cost)
    readsum=reads+(0 if early else ck.RAW)
    if proceed:
        total+=plain.extra+ev.fee
        readsum+=512*((plain.used+511)//512)+ev.public_reads
    else:
        total+=m['setup'];readsum+=m['raw_reads']+m['public_reads']
    need((h.setup,h.reads)==(total,readsum),'plan cost')
    return base,q,mirror,m,plain,ev,h,dict(sites=j,axis=light,screen=cost,probe=fee,probe_reads=reads,early=early,
              horizon=H,route=h.route,setup=h.setup,reads=h.reads,packet=goal)
def previous(z,m):
    x=m[z]
    need(x['outcome']in ('YES','IMPOSSIBLE')and not x['stopped'],'old result')
    return dict(decision=x['outcome'],words=tuple(int(v,16)for v in x['delivered'].split()),credits=int(x['credits']),
       visits=int(x['visits']),public_reads=int(x['public']),attempts=int(x['attempts']))
def row(uid,group,name,family,raw,calls,parent,emit,counters,strict):
    rows=sp.unpack(raw)
    need(old.pack(rows)==raw==sp.pack(rows),'input')
    base,bs,mirror,mi,s,ev,h,p=plan(raw,len(calls))
    ori=old.prepare(raw)
    need(p['sites']==ori.n,'sites')
    if parent:
        need(bs['packet']==parent['split_sha'] and bs['setup']==int(parent['split_seal'])and
            ori.plan==(parent['selected']=='Orbit')and ori.raw_sha==parent['raw'],'prior')
    if strict:
        restored=hy.receive(raw,len(calls),'Horizon',h.state.packet,hy.receipt(h))
        need(hy.receipt(restored)==hy.receipt(h),'receiver')
    models={}
    def add(k,fee,reads,packet,bank,available=True):
        models[k]=dict(prepare=fee,reads=reads,packet=packet,bank=bank,available=available)
    def early(obj):return obj['raw_reads']+obj['public_reads']
    add('Split',bs['setup'],early(bs),bs['packet'],'S')
    for key in ('Mirror','Signed','Checked'):add(key,mi['setup'],early(mi),mi['packet'],'S')
    add('Switch',ori.setup+(0 if ori.plan else bs['setup']),ck.RAW+(0 if ori.plan else early(bs)),ori.packet_sha if ori.plan else bs['packet'],'O'if ori.plan else'S')
    for key in (*reach.MODES,'Ray'):
        fee=p['screen'];reads=ck.RAW;pkt=''
        if s:
            fee+=s.extra;pkt=s.digest
            if key=='Ray':
                fee+=ev.fee;reads+=512*((s.used+511)//512)+ev.public_reads;pkt=ev.seal.digest
        add(key,fee,reads,pkt,'P'if key=='Ray'else'L',s is not None)
    add('Reach',models['Ray']['prepare']+(0 if s else mi['setup']),models['Ray']['reads']+(0 if s else early(mi)),
          ev.seal.digest if s else mi['packet'],'P' if s else'S')
    add('Horizon',h.setup,h.reads,hy.receipt(h)['packet'],'P'if h.route=='Ray'else'S')
    meta=dict(id=uid,group=group,name=name,family=family,raw=sha(raw),setup=models,planner=p,
        mirror_old=mi['mirror1_setup'],mirror_extra=mi['extension'],mirror_witness=mi['mirror']['zero_probes'],
        compact=ck.summary(s) if s else None,
        witness=dict(fee=ev.fee,proofs=ev.proofs,width=ev.width,mult=ev.mult,used=ev.seal.used,status=ev.status,rom=ev.public_reads)if ev else None)
    modes=reach.MODES if strict else ('Lift',)
    probes=set()
    for i,(a,b,olddata)in enumerate(calls,1):
        ref,k,possible,zero,ties=truth(rows,(a,b))
        if parent:need((fmt(k),possible)==(olddata['Split']['nearest'],olddata['Split']['truth']),'reference')
        vs={};cuts={};log={}
        def test(m,z,call,track):
            item=assess(z,ref,k,possible,track)
            vs[m]=item
            if call:
                case=m,item['y'],z.get('plan'),z.get('attempts'),bool(z.get('fixes'))
                if strict or case not in probes:
                    cuts[m]=captest(z,call);probes.add(case)
            return item
        v=sp.ask(base,a,b)
        br=test('Split',v,None,False)
        checked=hy.checked(mirror,a,b)
        zz=test('Checked',checked,lambda t:hy.checked(mirror,a,b,t),True)
        need((v['decision'],v['credits'])==(checked['decision'],checked['original'])and
             numeric(v['words'])==numeric(checked['words']),'retained result')
        signed=dict(checked,credits=checked['original']+checked['extra'])
        test('Signed',signed,None,False)
        log['dense']=checked['stages']
        if parent:
            prev=previous('Split',olddata)
            need((v['decision'],tuple(v['words']),v['credits'])==(prev['decision'],prev['words'],prev['credits']),'archived reader')
            choice=previous('Switch',olddata)
        elif ori.plan:
            choice=old.ask(ori,a,b,'Orbit')
        else:choice=v
        test('Switch',choice,None,False)
        if s:
            z=repair.ask(ev.seal,a,b)
            summary=test('Ray',z,lambda t:repair.ask(ev.seal,a,b,t),True)
            summary.update(extra=z['extra'],fixes=z['fixes'],deferred=z['deferred'])
            log['groups']=z['bins']
            need(z['zero_prefix']or z['bins']==len(ref._groups),'projected positions')
            for m in modes:
                if m=='Lift'and not strict and not z['extra']:
                    # Identical projected data with only the optional header removed.
                    x=dict(z,visits=(s.used+511)//512 if not z['zero_prefix']else 1)
                else:x=reach.ask(s,a,b,m)
                item=test(m,x,(lambda t:reach.ask(s,a,b,m,t))if strict else None,True)
                if strict:need(reach.ask(s,a,b,m,timing=True)==(x['decision'],x['words']),'plain')
                depth=x['stages'][-1][0]if x['stages']else 0
                item.update(f=depth,width=x['width'],mult=x['mult'],bound=x['reserve'])
                if m=='Lift':
                    need((x['stages'],x['credits']+z['extra'],x['decision'])==(z['stages'],z['credits'],z['decision']),'underlying')
                    for stage in x['stages']:contract(ref,stage)
                    if x['zero_prefix']:need(zero==15,'global zero')
                    log.update(stages=x['stages'],proof=x['proved_contact'],plan=x['plan'],classes=x['classes'],
                               bound=z['reserve'],width=z['width'],mult=z['mult'])
                elif strict:
                    for stage in x['stages']:contract(ref,stage)
        else:
            for m in (*modes,'Ray'):vs[m]=dict(y='HOLD',w='',v=0,b=0,visits=0,attempts=0,miss=0,sign=0,mismatch=0,risk=0,cert=0)
        branch=vs[h.route]
        if strict or i==1:
            proof=hy.ask(h,a,b)
            need(proof==(z if h.route=='Ray'else checked),'planned reader')
        for m,value in vs.items():
            c=counters[m];c[value['y']]+=1
            for field in ('v','b','cert','miss','sign'):c[field]+=value[field]
            c['peak']=max(c['peak'],value['v'])
        emit(dict(id=uid,q=[a,b],index=i,nearest=fmt(k),truth=possible,zeros=zero,ties=ties,results=vs,cuts=cuts,stage=log))
    need(len({(a,b)for a,b,_ in calls})==len(calls),'duplicates')
    return meta
def grade(streams,out,strict=True):
    out.mkdir(mode=0o700)
    counts=defaultdict(Counter)
    seen=set();calls=0
    with lzma.open(out/'wires.xz','xb',preset=3)as f,lzma.open(out/'ledger.jsonl.xz','xt',preset=2)as log,(out/'streams.jsonl').open('x')as index:
        def emit(v):log.write(dumps(v)+'\n')
        for uid,group,name,family,raw,queries,parent in streams:
            need(uid not in seen,'input id')
            meta=row(uid,group,name,family,raw,queries,parent,emit,counts,strict)
            seen.add(uid);calls+=len(queries)
            f.write(raw)
            index.write(dumps(meta)+'\n');index.flush()
            print('checked',uid,name,file=sys.stderr,flush=True)
    payload=dict(streams=len(seen),calls=calls,strict=strict,counts=counts,files=listing(out))
    snapshot(out/'receipt.json',payload)
    print(dumps(payload))
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='controls':cases=inputs.controls()
    elif mode=='pilot':
        import itertools
        cases=itertools.chain(inputs.controls(),itertools.islice(inputs.earlier(['ofresh']),1),inputs.earlier(['oext']))
    else:cases=inputs.earlier([mode])
    grade(cases,Path(sys.argv[2]),not mode.startswith('oarc'))
