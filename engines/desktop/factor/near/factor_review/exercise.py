"""Exact full-budget and short-budget tests of the individual candidate gate."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import accumulate
from bisect import bisect_right
import json,sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'duplex_review')]
import candidate_probe as p
import factor_ref as r
import contacts as c
import duplex_ref as duplex
from fixtures_local import cases

def call(box,address=1,cap=24576):
    p.sequence.clear()
    x,f,radius,m=box
    assert radius==2
    return json.loads(json.dumps(p.gate(x,f,m,cap,address=address)))

def denied(box,out,sequence):
    costs=list(accumulate(r.PRICE[k] for k in sequence))
    assert costs[-1]==out['credits']
    refused=Counter()
    for n in range(out['credits']):
        event=call(box,cap=n)
        j=bisect_right(costs,n)
        assert event['outcome']==event['status']=='HOLD' and event['reason']=='budget'
        assert not event['words'] and event['denied']==sequence[j]
        assert event['credits']==(costs[j-1] if j else 0)
        assert Counter(event['units'])==Counter(sequence[:j]) and tuple(p.sequence)==sequence[:j]
        assert event['attempts']==1+int(len(out['trace'])>1 and n>=out['trace'][0]['cost'])
        assert not event['opens'] and event['visits']==[1] and event['table_bytes']==0
        refused[event['denied']]+=1
    r.same(call(box,cap=costs[-1]),out)
    return refused

def negatives():
    b=c.threshold(1)
    z=call(b,3)
    assert r.audit(b,z,3)
    def update(name,y):
        if name=='total':y['credits']-=1
        if name=='swap':
            y['units']['wide']-=1
            y['units']['Add']+=2
            assert r.fee(y['units'])==y['credits']
        if name=='free retry':y['credits']-=y['trace'][0]['cost']
        if name=='plain proof':del y['trace'][0]['proof']
        if name=='inequality':y['trace'][0]['verdict']='IMPOSSIBLE'
        if name=='first debit':y['trace'][0]['cost']-=1
        if name=='moved center':y['trace'][1]['centers'][3]+=1
        if name=='incorrect fallback word':y['trace'][1]['words'][0]+=1
        if name=='false exclusion':y['negative']['impossible']=False
        if name=='negative debit':y['trace'][1]['negative']['cost']-=1
        if name=='wrong radius':y['trace'][0]['radius']=1
        if name=='wrong mask':y['trace'][0]['mask']=4
        if name=='bool as int':y['trace'][1]['ok']=0
        if name=='wrong record':y['visits']=[4]
        if name=='dropped attempt':y['attempts']=1
        if name=='wrong action':y['reason']='factor'
        if name=='foreign source':y['opens']=[1]
        if name=='false delivery':y['words']=y['trace'][0]['words']
        if name=='wrong proof':y['trace'][0]['proof']+=1
    seen={}
    for name in ('total','swap','free retry','plain proof','inequality','first debit',
                 'moved center','incorrect fallback word','false exclusion','negative debit',
                 'wrong radius','wrong mask','bool as int','wrong record','dropped attempt',
                 'wrong action','foreign source','false delivery','wrong proof','mispaired'):
        y=deepcopy(z)
        update(name,y)
        try:r.audit(c.threshold(-1) if name=='mispaired' else b,y,3)
        except ValueError as e:seen[name]=str(e)
        else:raise ValueError(name)
    return seen

def run():
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    assert p.meter.PRICE==r.PRICE
    sections={};contacts=[];short=Counter();caps=0
    def series(name,items):
        nonlocal short,caps
        p.stats.clear()
        rates=Counter();amount=maximum=0;events=sha256()
        for address,box,label,exhaust in items:
            event=call(box,address)
            seq=tuple(p.sequence)
            r.audit(box,event,address)
            assert Counter(seq)==Counter(event['units']) and r.fee(Counter(seq))==event['credits']
            rates[event['reason']+' '+event['outcome']]+=1
            amount+=event['credits'];maximum=max(maximum,event['credits'])
            events.update(json.dumps([label,event],separators=(',',':'),sort_keys=True).encode()+b'\n')
            if name=='thresholds':
                s,k,j,signs=label
                proof=event['trace'][0]
                d=c.COEFFICIENTS[s][3]*c.T
                assert proof['proof']==s*c.K+99*(k*k+2*k*d)
                assert proof['verdict']==('YES' if s<0 and k<=0 else 'IMPOSSIBLE' if s>0 and k>0 else 'MORE')
                if j==signs==0:
                    contacts.append(dict(sign=s,delta=k,first=proof['verdict'],first_cost=proof['cost'],
                                         result=event['outcome'],total=event['credits']))
            if exhaust:
                assert address==1
                short+=denied(box,event,seq)
                caps+=1
        sections[name]=dict(calls=sum(rates.values()),credits=amount,maximum=maximum,branches=rates,
                            peak_bits=dict(p.stats),event_sequence_sha256=events.hexdigest())
    def physical():
        for name,raw in cases():
            _,d=duplex.survey(raw)
            for q in duplex.QUERIES:
                yield abs(q),d[q][0],[name,q],False
    series('physical_boxes',physical())
    series('shapes',((1,b,j,False) for j,b in enumerate(c.shapes())))
    series('thresholds',((1,box,label,label[2]==0 and label[3] in (0,15)) for label,box in c.border()))
    def more():
        for f in (102,498):
            u=1<<f
            for h in [0,u//2-2,u//2,10*u//11,-10*u//11,u,15*u]:
                yield 1,((h,)*4,f,2,0),[f,h],True
        yield 1,((0,0,0,0),102,2,15),'zero',True
        yield 1,((-(1<<235),)*4,102,2,0),'full',True
    series('budget_repeats',more())
    return dict(status='PASS',panels=sections,contacts=contacts,all_cap_boxes=caps,
                short_budget=sum(short.values()),denied=short,rejected=negatives())

if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
