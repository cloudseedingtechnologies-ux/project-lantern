"""Reopen the frozen Demand inputs and compare all high-path calls and conditional alternatives."""
from pathlib import Path
from collections import Counter, defaultdict
import argparse
import csv
import hashlib
import io
import json
import lzma
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stride import POLICIES, need, branch, charged, bill, initialize
from inputs import read, listing


def digest(b):
    return hashlib.sha256(b).hexdigest()


def issued(out):
    return ' '.join('%04x'%i for i in out['words'])


def spend(out):
    return sum(bill.gate.PRICE[k]*v for k,v in out['units'].items())


def check(caps, table, packet, q, expected):
    price=expected['credits']
    need(charged(packet,q,table,cap=price)==expected,'exact debit')
    for c in (price-1,0):
        denied=charged(packet,q,table,cap=c)
        need(denied['outcome']=='HOLD' and not denied['words'] and denied['denied']
            and denied['credits']==spend(denied)<=c,'cutoff')
    caps.add((table.policy,expected['stage'],q<0))


def replay(records,target):
    tables={name:initialize(name) for name in POLICIES}
    stats={}
    caps=set()
    raw_seen=set()
    out=io.StringIO()
    ledger=None
    for label,sd,source,bit,mod in [('new','scoreB','new',0,1),('prior','aB','old',0,2),('prior','bB','old',1,2)]:
        part=records/sd
        meta=json.loads((part/'receipt.json').read_bytes())
        need(meta['files']==listing(part),'manifest')
        bits=stats.setdefault(label,{n:Counter()for n in tables})
        with (part/'ledger.csv').open(newline='')as f,(part/'setup.csv').open(newline='')as g:
            rows=iter(x for x in csv.DictReader(f)if x['method']=='Branch102')
            entries=iter(x for x in csv.DictReader(g)if x['method']=='Branch102')
            for i,(s,b)in enumerate(read(records/source)):
                if i%mod!=bit:
                    continue
                e=next(entries)
                need(e['raw']==s['raw']==digest(b) and e['raw'] not in raw_seen,'stream')
                raw_seen.add(e['raw'])
                packet=None
                for v in bits.values():
                    v.update(streams=1,setup=int(e['setup']))
                for p,q in enumerate(s['queries'],1):
                    r=next(rows)
                    need((r['raw'],r['name'],int(r['q']),int(r['position']),r['tree'])==(s['raw'],s['name'],q,p,e['tree']),'identity')
                    old_cost=int(r['credits'])
                    for v in bits.values():
                        v.update(calls=1,old=old_cost,old_rom=int(r['rom_bytes']))
                    if r['stage'] not in ('marked','refined'):
                        need(r['stage']in('mask','ordinary'),'stage')
                        for v in bits.values():
                            v.update(credits=old_cost,rom=int(r['rom_bytes']))
                            v['peak']=max(v['peak'],old_cost)
                        continue
                    if packet is None:
                        packet=branch.seal(b)
                        need(digest(packet)==r['tree'],'correct seal')
                    old=bill.charged(packet,q,'Branch102')
                    need(old_cost==old['credits']==spend(old) and r['result']==old['outcome']
                         and issued(old)==r['words'] and old['stage']==r['stage'],'reference')
                    for name,table in tables.items():
                        x=charged(packet,q,table)
                        need(all(old[k]==x[k]for k in ('box','outcome','words','route','core','stage','pages','attempts','denied')),'equality')
                        need(x['denied']is None and x['credits']==spend(x)<old_cost
                             and x['peak_result']<=1023 and x['peak_multiplier']<=511,'price')
                        if (name,x['stage'],q<0) not in caps:
                            check(caps,table,packet,q,x)
                        v=bits[name]
                        v.update(high=1,credits=x['credits'],high_old=old_cost,high_price=x['credits'],rom=x['rom_bytes'],
                                 saved=old_cost-x['credits'],anchor_reads=x['anchor_reads'])
                        v['peak']=max(v['peak'],x['credits'])
                        v['bits']=max(v['bits'],x['peak_result'])
                        v['mult']=max(v['mult'],x['peak_multiplier'])
                        row=dict(panel=label,name=s['name'],raw=s['raw'],q=q,position=p,stage=r['stage'],
                              decision=r['result'],words=r['words'],method=name,before=old_cost,
                              after=x['credits'],rom_bytes=x['rom_bytes'],anchor_reads=x['anchor_reads'],
                              box_sha256=digest(json.dumps(x['box']).encode()))
                        if ledger is None:
                            ledger=csv.DictWriter(out,fieldnames=list(row),lineterminator='\n')
                            ledger.writeheader()
                        ledger.writerow(row)
            need(next(rows,None)is None and next(entries,None)is None,'trailing')
    for label,policies in stats.items():
        for name,v in policies.items():
            need(v['old']==v['credits']+v['saved'],'totals')
            v['baseline_cold']=v['old']+branch.INIT_CREDITS+v['setup']
            v['candidate_cold']=v['credits']+tables[name].startup+v['setup']
            v['cold_savings']=v['baseline_cold']-v['candidate_cold']
    payload=out.getvalue().encode('ascii')
    if target:
        if target.exists():
            need(payload==target.read_bytes(),'exact ledger')
        else:
            with target.open('xb') as f:
                f.write(payload)
            need(payload==target.read_bytes(),'ledger readback')
    return dict(panels=stats,ledger_sha256=digest(payload),caps=sorted(caps))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('records',type=Path)
    p.add_argument('--ledger',type=Path)
    args=p.parse_args()
    print(json.dumps(replay(args.records,args.ledger),sort_keys=True,indent=2))
