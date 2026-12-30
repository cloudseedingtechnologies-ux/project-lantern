"""Harbor post-draw evaluation. Verify even unaffordable outcomes and held contacts.
Use receipts for the baseline. Recompute changed and new calls, keeping the actual words.
"""
from pathlib import Path
from collections import Counter
from contextlib import ExitStack
import lzma,json,hashlib,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import harbor as x
from seam import need,sha
import measure
from assay import dumps,listing,get,snapshot,tag,fmt
import shorecheck,ripplecheck
def lines(d):
    return map(json.loads,(d/'streams.jsonl').read_text().splitlines())
def digest(p):return sha((p/'receipt.json').read_bytes())
def grade(f,z,q,r,out,mode='pruned'):
    need(mode in ('pruned','eager'),'mode')
    eager=mode=='eager'
    dirs=[f,z,q,r]
    pins=[digest(d)for d in dirs]
    for d in dirs:
        p=get(d/'receipt.json')
        need(listing(d)==p['files'],'manifest')
        if d in (q,r):need(p['sources']==pins[:2],'parents')
    strict=get(f/'receipt.json')['strict']
    out.mkdir(mode=0o700)
    counts={u:Counter()for u in x.ENGINES}
    peaks={u:Counter()for u in x.ENGINES}
    with ExitStack()as ctx:
        def source(d,name):
            return map(json.loads,ctx.enter_context(lzma.open(d/(name+'.jsonl.xz'),'rt')))
        rr=source(f,'ledger')
        kk={'Shore':source(q,'calls'),'Ripple':source(r,'calls')}
        rawfile=ctx.enter_context(lzma.open(f/'wires.xz'))
        streams=ctx.enter_context((out/'streams.jsonl').open('x'))
        calls=ctx.enter_context(lzma.open(out/'calls.jsonl.xz','xt',preset=2))
        for m,n,g,h in zip(*map(lines,dirs),strict=True):
            uid=m['id'];raw=rawfile.read(20480);H=m['planner']['horizon']
            need(len(raw)==20480 and sha(raw)==m['raw']==n['raw']==g['raw']==h['raw']and
                 uid==n['id']==g['id']==h['id'],'wire')
            plans={};meta=dict(id=uid,raw=m['raw']);new={}
            for u,base in [('Shore',g),('Ripple',h)]:
                plan,bill=x.build(raw,H,u,eager);pin=x.receipt(plan)
                need(base['route']==plan.route and pin['raw']==m['raw'],'route')
                if bill is not None:
                    need(bill['prior']==base['binding']['packet']and bill['supplement']<=1400000,
                         'source charge')
                    need(plan.setup==base['setup']+bill['supplement']-bill['first']+bill['dispatch'],'sum')
                    need(0<=bill['relation']<=96 and 0<bill['used']<=7680,'size')
                else:need((plan.setup,plan.reads)==(base['setup'],base['reads']),'dense')
                new[u]=pin['packet']!=base['binding']['packet']
                if new[u]or strict:need(x.receive(raw,H,plan.state.packet,pin,u,eager)==plan,'reopen')
                plans[u]=plan
                meta[u]=dict(setup=plan.setup,reads=plan.reads,route=plan.route,details=bill,binding=pin,changed=new[u])
                counts[u].update(setup=plan.setup,reads=plan.reads,changed_packets=int(new[u]),
                     extra_setup=plan.setup-base['setup'],extra_reads=plan.reads-base['reads'])
            print(dumps(meta),file=streams,flush=True)
            physical=None
            for i in range(1,H+1):
                e=next(rr);query=e['q'];ref=None
                need((e['id'],e['index'])==(uid,i),'ordinal')
                result=dict(id=uid,i=i,q=query)
                for u,plan in plans.items():
                    ledger=next(kk[u])
                    need((ledger['id'],ledger['i'],ledger['q'])==(uid,i,query),'join')
                    base=ledger[plan.route]
                    cs=counts[u];pk=peaks[u]
                    # During historical comparisons an identical base packet,
                    # route and policy delegate to the exact frozen query routine.
                    if not strict and not new[u] and i>1:
                        item={k:base[k]for k in ('y','w','v','b','attempts','visits','width','mult',
                            'miss','sign','mismatch','risk','cert','trace')}
                        item['reuse']=True
                        cs['reused']+=1
                    else:
                        if physical is None:
                            physical=measure.taylor.Original(measure.independent.pack(raw))
                        if ref is None:
                            ref=physical.check(*query,None);k=tuple(ref['nearest'])
                            need((fmt(k),ref['feasible'])==(e['nearest'],e['truth']),'independent reference')
                        def ask(cost):return x.ask(plan,*query,cost)
                        report=ask(x.CAP)
                        item=measure.assess(report,e,ref,k)
                        digest0=tag(report)
                        if not new[u]:need(digest0==base['trace'],'same packet')
                        if plan.route==u:
                            audit=shorecheck if u=='Shore'else ripplecheck
                            audit.audit_stage(report,ref,physical,query)
                        item.update(trace=digest0,cuts=measure.probe(report,ask),reuse=False,
                           fixes=report.get('fixes',()),stripe=report.get('stripe',()),extra=report.get('stripe_fee',0),
                           plan=report.get('plan',()))
                        cs['computed']+=1
                    cs[item['y']]+=1
                    for key in ('v','b','miss','sign','cert'):cs[key]+=item[key]
                    for key in ('v','width','mult','attempts','visits'):pk[key]=max(pk[key],item[key])
                    for tag0,decide in [('delivery',lambda a:a['y']=='YES'),('strict',lambda a:a['y']=='IMPOSSIBLE'),
                         ('proof',lambda a:a['cert']),('nearest',lambda a:a['y']=='YES'and not a['mismatch'])]:
                        cs[tag0+'_gained']+=int(bool(decide(item))and not decide(base))
                        cs[tag0+'_lost']+=int(bool(decide(base))and not decide(item))
                    cs['word_changes']+=int(item['y']==base['y']=='YES'and item['w']!=base['w'])
                    cs['query_delta']+=item['v']-base['v']
                    result[u]=item
                print(dumps(result),file=calls)
            print(uid,file=sys.stderr,flush=True)
        need(not rawfile.read()and all(next(s,None)is None for s in [rr,*kk.values()]),'extra input')
    evidence=dict(mode=mode,sources=pins,counts=counts,peaks=peaks,files=listing(out))
    snapshot(out/'receipt.json',evidence)
    print(dumps(evidence))
if __name__=='__main__':grade(*map(Path,sys.argv[1:6]),*sys.argv[6:])
