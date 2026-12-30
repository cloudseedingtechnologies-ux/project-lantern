"""Prior ledger cross-check and full-call replay against the independent truth intervals."""
from pathlib import Path
import sys,json,hashlib
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import stripe
from stripe_inputs import samples,compare_inputs,need,sha,dump
TA=stripe.c.shore.fast.price
def charge(t,cap):
    need(t['credits']==sum(TA[k]*v for k,v in t['units'].items())<=min(cap,t['reserve']),'price')
    need(t['width']<=1023 and t['mult']<=511 and t['visits']<=15,'width')
def compare(e,t):
    need(e['y']==t['decision'] and e['v']==t['credits'] and e['risk']==t['uncertain'],'old status')
    need(e['b']==t['public_reads']+512*t['visits'] and e['visits']==t['visits'],'old reads')
    need(e['w']==' '.join('%04x'%v for v in t['words']),'old words')
def trial(engine):
    r=stripe.c.BANKS[engine][0]
    legacy=compare_inputs(engine)
    truth=json.loads((D/'stripe_oracle.json').read_text())
    full=[];totals=Counter();peaks=Counter();by_stream={};h=hashlib.sha256()
    for name,wire,qs in samples():
        obj=r.make(wire,len(qs));z,receipt=stripe.prepare(obj,engine)
        ref=truth[name]
        need(ref['raw']==sha(wire),'oracle source')
        summary=Counter()
        for i,(a,b)in enumerate(qs):
            exp=ref['calls'][i];need(exp['q']==[a,b],'identity')
            old=r.ask(obj,a,b);compare(legacy[name,(a,b)],old)
            new=stripe.ask(z,a,b)
            need(dump(new)==dump(stripe.ask(z,a,b,rapid=True)),'host')
            need(old['decision']==new['decision']==exp['gate'] and not new['uncertain'],'gate')
            need(old['stages']==new['stages'] and old['fixes']==new['fixes'] and old['exact']==new['exact'],'base')
            charge(new,stripe.CAP)
            need(not new['denied']and new['credits']==old['credits']+new['stripe_fee'],'ledger')
            need(old['public_reads']==new['public_reads'],'public reads')
            flags=dict(calls=1,credit_before=old['credits'],credit_after=new['credits'],
                       extra=new['stripe_fee'],visit_delta=new['visits']-old['visits'],
                       public_bytes=new['public_reads'],packet_bytes=new['visits']*512)
            flags[new['decision']]=1
            if new['decision']=='YES':
                need(list(new['words'])==exp['words'],'signed nearest')
                diff=[j for j,w in enumerate(old['words'])if w!=exp['words'][j]]
                need(all(old['uncertain']&(1<<j) for j in diff),'claimed nearest changed')
                flags.update(cert_before=int(not old['uncertain']),cert_after=1,
                     disputed_before=int(bool(old['uncertain'])),resolved_lanes=len(new['stripe']),
                     changed_lanes=len(diff),changed_words=int(bool(diff)),
                     changed_values=int(any((old['words'][j]|exp['words'][j])&32767 for j in diff)))
            else:need(not new['words'],'strict result')
            count=new['credits'];cuts=[]
            caps={0,count-1,count}
            if new['stripe']:
                caps.update((old['credits'],old['credits']+1,(old['credits']+count)//2))
            for cap in sorted(caps):
                t=stripe.ask(z,a,b,cap)
                charge(t,cap)
                if cap<count:
                    need(t['decision']=='HOLD'and not t['words']and t['denied']and
                         not t['stages']and not t['stripe'],'partial')
                else:need(dump(t)==dump(new),'exact cut')
                cuts.append([cap,t['credits'],t['denied']]);h.update(dump(t)+b'\n')
            flags['caps']=len(caps)
            for k in ('credits','stripe_fee','visits','width','mult','public_reads'):
                peaks[k]=max(peaks[k],new[k])
            totals.update(flags);summary.update(flags)
            full.append(dict(id=name,index=i+1,query=[a,b],gate=exp['gate'],truth=exp['words'],
                old=list(old['words']),new=list(new['words']),risk_before=old['uncertain'],
                risk_after=new['uncertain'],updates=new['stripe'],plan=new['plan'],
                credits=[old['credits'],count],cuts=cuts,digest=sha(dump(new))))
        by_stream[name]=dict(summary)
    return dict(counts=totals,peak=peaks,streams=by_stream,rows=full,trace=h.hexdigest())
if __name__=='__main__':
    print(json.dumps({key:trial(key)for key in stripe.c.BANKS},sort_keys=True,separators=(',',':')))
