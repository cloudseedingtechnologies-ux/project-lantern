"""Compare closed-form setup and ordered query charges on synthetic controls."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import observe,fixtures,query,cost
from observe import need

KEYS=('outcome','status','words','reason','credits','units','attempts','denied','visits','opens','table_bytes')
Q=tuple(i for i in range(-16,17)if i)
UPPER=699315


def digest(x):return sha256(x).hexdigest()


def compare(expected,observed):
    for k in KEYS:
        need(expected[k]==observed[k],(k,expected[k],observed[k]))
    if expected['trace']:
        need(expected['trace'][0]['cost']==observed['first_cost'],'short cost')
    need(sum(query.PRICE[k]*n for k,n in observed['units'].items())==observed['credits'],'fee')
    if observed['denied']is not None:need(observed['outcome']=='HOLD'and not observed['words'],'denial')


def one(name,raw,source,observed,oracle,counts):
    ledger=cost.measure(raw)
    packet,units,hi,top=observed(raw)
    need(Counter(ledger['units'])==Counter(units),('setup mismatch',name,units,ledger))
    need(cost._cost(units)==ledger['credits']<=UPPER,('setup total',name))
    need(sum(ledger['phase_credits'].values())==ledger['credits'],'phases')
    receiver=source.Receiver(raw,packet)
    need(receiver.packet==packet,'seal')
    marks=[]
    out=[]
    for q in Q:
        entry=query.query(packet,q)
        answer=receiver.ask(q)
        need((answer.words,answer.outcome,answer.route)==(entry['words'],entry['outcome'],entry['reason']),
             ('answer',name,q))
        p=512*(abs(q)-1)+256*(q>0)
        if packet[p+1]:marks.append(q)
        price=entry['credits']
        for cap in (24576,price,price-1,0):
            x=oracle.read(packet,b'',q,cap)
            obs=query.query(packet,q,cap)
            compare(x,obs)
            need((obs['denied']is None)==(cap>=price),'denial boundary')
            counts['debit_comparisons']+=1
        counts['calls']+=1
        counts['total_query_credits']+=price
        counts['max_query_credits']=max(counts['max_query_credits'],price)
        counts['max_query_operand']=max(counts['max_query_operand'],entry['peak_multiplier'])
        counts['max_query_result']=max(counts['max_query_result'],entry['peak_result'])
        counts[entry['reason']]+=1
        counts[entry['outcome']]+=1
        out.append([q,entry['reason'],entry['outcome'],entry['words'],price])
    need(sorted(marks)==sorted(ledger['marked_queries']),'mark binding')
    return dict(raw=digest(raw),packet=digest(packet),setup=ledger,setup_peak_multiplier=hi,
                setup_peak_result=top,queries=out)


def boxes():
    for f in (498,102):
        u=1<<f
        for h in (-7,0,7):
            t=10*u//11+h
            yield f'edge{f}_{h}',(t,0,0,0),f,14
            yield f'four{f}_{h}',(-t,t,-t,t),f,0
        yield f'tie{f}',(u//2,-3*u//2,5*u//2,-7*u//2),f,0
        yield f'limit{f}',(16*u-1,1-16*u,16*u,-16*u),f,0
    yield 'all_zero',(0,0,0,0),102,15
    yield 'huge',(1<<235,-(1<<235),0,1),102,0


def abstract(oracle):
    groups=Counter()
    table={}
    for name,x,f,m in boxes():
        r=query.gate(x,f,m)
        paid=r['credits']
        for cap in range(paid+1):
            official=oracle.gate(x,f,m,cap)
            independent=query.gate(x,f,m,cap)
            compare(official,independent)
            need((cap==paid)==(independent['denied']is None),'every budget')
            groups['tests']+=1
            if independent['denied']=='wide':groups['denied_wide']+=1
        groups['cases']+=1
        if r['attempts']==2:groups['fallback_'+r['outcome']]+=1
        table[name]=dict(outcome=r['outcome'],words=r['words'],credits=paid,first=r['first_cost'],
                         units=r['units'],attempts=r['attempts'],multiplier=r['peak_multiplier'],
                         result=r['peak_result'])
    need(all(groups[k]>0 for k in ('fallback_YES','fallback_IMPOSSIBLE','fallback_HOLD','denied_wide')),
         'branch coverage')
    return dict(counts=groups,records=table)


def negative(raw,src):
    tests=0
    # Check actual source input validation and the analytic model independently.
    for x in (raw[:-1],raw+b'\0',raw[:2]+bytes.fromhex('8100')+raw[4:],bytearray(raw)):
        for fn in (src.Receiver,cost.measure):
            try:fn(x)
            except ValueError:tests+=1
            else:raise ArithmeticError('invalid raw accepted')
    packet=src.Receiver(raw).packet
    for i in (0,1,2,250,511,512,8191,8192,-1):
        bad=bytearray(packet)
        bad[i]^=1
        try:src.Receiver(raw,bytes(bad))
        except ValueError:tests+=1
        else:raise ArithmeticError('altered packet accepted')
    return tests


def run():
    sources=observe.sources()
    sealer=observe.setup(sources)
    official=observe.fixed_query(sources)
    portable=observe.portable(sources)
    pins={s.split()[1]:s.split()[0]for s in (HERE/'controls.sha256').read_text().splitlines()}
    records={}
    counts=Counter()
    for name,raw in fixtures.cases():
        need(digest(raw)==pins[name],'raw pin')
        records[name]=one(name,raw,portable,sealer,official,counts)
    need(len(records)==len(pins)==12,'cases')
    need(max(r['setup']['marks'] for r in records.values())>=6,'many marks')
    need(max(r['setup']['keys'] for r in records.values())==257,'all keys')
    need(max(r['setup']['scratch_upper']for r in records.values())==65022,'memory')
    need(all(cost._cost(cost._walk(i)[0])==9473 for i in range(1,17)),'step costs')
    return dict(status='PASS',streams=len(records),counts=counts,abstract=abstract(official),
                setup_upper=UPPER,negative=negative(raw,portable),records=records)


if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
