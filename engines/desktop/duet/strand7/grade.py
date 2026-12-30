"""Retain signed results, numerical debits and row identities. Does not edit the lock."""
import os,json,lzma,sys
from pathlib import Path
from collections import Counter
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import wire,tariff as meter,fold,sealpin as lock
from fold import need,pg
import run
from inputs import sha,get,dumps,read,dump,listing
from run import physical
CEILING=23705
def same(x,y):return dumps(x)==dumps(y)
def checks(pub,client,raw,q,base,u,idx,bounds,probe,method):
    grid=method==wire.TABLE
    pub=pub if grid else None
    packet=client.packet
    z=meter.charged(packet,q,method,pub)
    ans=client.ask(q)
    key=(raw,q)
    need(z['denied']is None and z['credits']<=CEILING and z['peak_result']<=1023 and
         z['peak_multiplier']<=511 and z['pages']<=15 and 1<=z['attempts']<=2 and run.account(z),('budget',key))
    need((z['outcome'],z['words'],z['route'])==(ans.outcome,ans.words,ans.route),('meter',key))
    for k in ('outcome','words','box','stage','route','attempts','core'):
        need(same(z[k],base[k]),('signed match',key,k,z[k],base[k]))
    run.physical_check(z['box'],bounds)
    active=z['stage']!='mask'
    high=z['stage']in ('refined','marked')
    J=u['keys']
    M=u['magnitude']
    need(z['loads']==(([1,2,M]if grid else[1,0,0])if active else[0,0,0]),('fetches',key))
    need(z['pages']==(u['pages']if active else 1),'pages')
    need(z['rom_bytes']==((243+64*M)if grid else 83)*active,'public')
    if not grid:need(z['pages']<=base['pages'] and z['rom_bytes']==base['rom_bytes'],'regression')
    delta=base['credits']-z['credits']
    low=((6+7*idx+J-4*M)if grid else 7*(idx-u['nodes']))*active
    dot=(15*J-u['dot'])*(1+2*high)*active*(not u['reuse'])
    end=u['last']if q>0 else u['flip']
    leftover=delta-low-dot
    need(delta==base['pre']-z['pre']and low>=0 and dot>=0 and
         (leftover==0 if not high or u['reuse'] else 0<leftover<=37*(257-max(1,end))-3),('arithmetic',key,low,dot,leftover))
    cuts=[]
    if probe:
        t=z['credits']
        need(meter.charged(packet,q,method,pub,t)==z,('at cap',key))
        for credit in (0,t-1):
            v=meter.charged(packet,q,method,pub,credit)
            need(v['denied']and v['outcome']=='HOLD'and not v['words'] and v['credits']<=credit and
                 v['route']=='budget' and run.account(v),('cut',key))
            cuts.append((credit,v['credits'],v['denied'],v['pages'],v['rom_bytes']))
    return z,cuts,(low,dot,leftover)
def process(source,baseline,dest,external=None):
    seed=lock.check()
    dest.mkdir()
    B=get(baseline/'receipt.json')
    need(listing(baseline)==B['files'],'baseline manifest')
    meta=list(read(source))
    panel=[t for i,t in enumerate(meta)if i%B['total']==B['part']]
    need(len(panel)==B['streams'],'coverage')
    targets=None
    if external:
        t=get(external)
        need(t['seed']==seed and len(t['rows'])==len(panel)==48,'independent target')
        targets=t['rows']
    session=fold.Session()
    pub=session.public
    need(sha(pub)=='2c9bb376ad7f7032b96cbdeb0b073e36f20e612569fcfaea711942258f28a518','public image')
    meta=[];rows=[]
    with lzma.open(dest/'events.xz','xb',preset=2)as ef,lzma.open(dest/'packets.xz','xb',preset=2)as pf,lzma.open(baseline/'events.xz')as g:
        for index,(s,b)in enumerate(panel):
            raw=sha(b);name=s['name']
            bk=dict(scope=s['scope'],name=name,raw=raw,family=s['family'])
            origin=json.loads(next(g))
            need((raw,name)==(origin['raw'],origin['name']) and raw==s['raw'],'physical binding')
            br=origin['setup']['branch']
            J,C=br['keys'],br['ops']
            actual=physical.group(b)
            if targets:
                ref=targets[index]
                need((name,raw,s['queries'],s['family'])==(ref['name'],ref['raw'],ref['order'],ref['family']),'reader binding')
            options={}
            for method in wire.NAMES:
                p,u=meter.setup(b,method)
                tree=sha(p)
                need((u['keys'],u['mask'],u['prop'],u['base'])==(J,br['mask'],br['prop'],br['group']),'seal join')
                need(u['setup']<=70000 and u['bytes_used']<=4608,'setup cap')
                client=wire.Client(b,method,session if method==wire.TABLE else None,p)
                need(client.packet==p,'packet check')
                pf.write(p)
                u.update(active_dot=15*J if u['reuse'] else u['dot'],active_terms=5*J if u['reuse'] else u['terms'],
                         active_multiplies=5*J if u['reuse'] else u['multiplies'],active_links=0 if u['reuse'] else u['link_count'])
                options[method]=u,client,tree
                meta.append(dict(**bk,method=method,tree=tree,**{k:v for k,v in u.items()if k!='units'},
                    setup_units=dumps(u['units']),init=pg.INIT if method==wire.TABLE else 1316,public=pg.SIZE if method==wire.TABLE else 1328,reads=len(s['queries'])))
            for pos,q in enumerate(s['queries'],1):
                line=next(g)
                event=json.loads(line)
                need((raw,name,q)==(event['raw'],event['name'],event['q']),'event binding')
                bounds=physical.intervals(*actual,q)
                W,ties=physical.nearest(bounds)
                truth,ratio=physical.decision(bounds,W)
                need(same((bounds,W,ties,truth,ratio),[event[k]for k in ('bounds','nearest','ties','truth','ratio')]),'raw reference')
                if targets:need(ref['targets'][str(q)]==dict(words=W,ties=ties,decision=truth),('second reference',name,q))
                parent=event['events']['Branch102']
                need(truth==parent['outcome']and (parent['words']==W if truth=='YES'else not parent['words']),'parent accuracy')
                saved={}
                for method,(u,client,tree)in options.items():
                    paid,cuts,delta=checks(pub,client,raw,q,parent,u,C,bounds,targets is not None,method)
                    saved[method]=dict(paid=paid,cuts=cuts,delta=delta,tree=tree)
                link=sha(line)
                idx=run.record_event(ef,dict(raw=raw,name=name,q=q,parent=link,items=saved))
                for method,state in saved.items():
                    v=state['paid']
                    x,y,z=state['delta']
                    u=options[method][0]
                    rows.append(dict(**bk,q=q,position=pos,method=method,tree=state['tree'],event=idx,parent=link,
                        result=v['outcome'],words=physical.fmt(v['words']),truth=truth,nearest=physical.fmt(W),ties=ties,
                        credits=v['credits'],pages=v['pages'],rom_bytes=v['rom_bytes'],tries=v['attempts'],
                        stage=v['stage'],route=v['route'],pre=v['pre'],core=v['core'],bits=v['peak_result'],mult=v['peak_multiplier'],
                        saved_grid=x,saved_dot=y,saved_end=z,extra_rom=(8*(J-int(128 in [k+128 for k in actual[0]]))-4*u['magnitude']-8)if v['stage']!='mask'and method==wire.TABLE else 0))
            if index%32==0:print(index,name,flush=True)
        need(not g.read(1),'event tail')
    need(len(rows)==3*B['calls'],'query count')
    run.write(dest/'setup.csv',meta)
    run.write(dest/'ledger.csv',rows)
    results={}
    for method in wire.NAMES:
        y=[r for r in rows if r['method']==method]
        seat=sum(r['setup']for r in meta if r['method']==method)
        job=sum(r['credits']for r in y)
        results[method]=dict(Counter(r['result']for r in y),seal=seat,query=job,total=(pg.INIT if method==wire.TABLE else 1316)+seat+job,
            peak=max(r['credits']for r in y),records=sum(r['pages']for r in y),public_bytes=sum(r['rom_bytes']for r in y),
            **{k:sum(r[k]for r in y)for k in ('saved_grid','saved_dot','saved_end')})
    receipt=dict(streams=B['streams'],calls=B['calls'],part=B['part'],total=B['total'],three_caps=bool(targets),
        signed=True,physical=True,public_sha256=sha(pub),files=listing(dest),results=results)
    dump(dest/'receipt.json',receipt)
    print(dumps(receipt))
if __name__=='__main__':
    os.umask(0o077)
    process(*map(Path,sys.argv[1:]))
