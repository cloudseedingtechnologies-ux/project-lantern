"""Request-level joins for scalar study. Never join on answer, family alone or file position."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sources import *
from freeze import check,METHODS
from delta import pairs
from collections import defaultdict,Counter
def iden(r):
    return (r['panel'],r['name'],r['raw'],r['m'],r['q'])
def aggregate(tag,rows0):
    by=defaultdict(list)
    for r in rows0:by[r['method']].append(r)
    out=[]
    for t in METHODS:
        rr=by[t];N=len(rr)
        add=lambda k:sum(int(r[k])for r in rr)
        mx=lambda k:max(int(r[k])for r in rr)
        need(N and len({iden(r)for r in rr})==N,'requests')
        counts=Counter(r['result'] for r in rr)
        out.append(dict(panel=tag,method=t,n=N,yes=counts['YES'],impossible=counts['IMPOSSIBLE'],hold=counts['HOLD'],
              possible_held=sum(r['feasible']=='POSSIBLE'and not r['words'] for r in rr),
              nearest=sum(r['words']==r['nearest']and bool(r['words'])for r in rr),
              missed_proposals=add('accurate_failed_proposals'),
              max_relative_upper=max((float(r['upper'])for r in rr if r['upper']),default=''),
              credits=add('credits'),max_credits=mx('credits'),records=add('visits'),max_records=mx('visits'),
              raw_opens=add('opens'),read_bytes=add('read_bytes'),rom_bytes=add('rom_bytes'),
              rom_lookups=add('rom'),tries=add('attempts'),projection=sum(r['reason']=='projection' for r in rr),
              table32_setup_only=35*32*sum(int(r['keys'])for r in rr if r['index']=='1')if t=='Tab32'else ''))
    return out
def collect(src,out):
    check();pin_originals()
    out.mkdir()
    old=rows(src/'development'/'ledger.csv')
    new=rows(src/'prospective'/'ledger.csv')
    need(len(old)==27*1408 and len(new)==27*768,'panels')
    panel=lambda k:[r for r in old if r['panel']==k]
    shared=panel('primary')+panel('stress')+panel('confirm')
    subsets=dict(development=old,Astra=shared+panel('fresh'),Cobalt=shared+panel('prospective'),common=shared,
        primary=panel('primary'),stress=panel('stress'),confirm=panel('confirm'),Astra256=panel('fresh'),Cobalt256=panel('prospective'),
        full=new,prefix=[r for r in new if int(r['index'])<=int(r['reuse'])])
    need(len(subsets['prefix'])==480*27,'prefix')
    results=[];contrasts=[];details=[]
    for name,v in subsets.items():
        results.extend(aggregate(name,v))
        for t,vs in [('S31','S23'),('E31','S31'),('E23','S23'),('E0','P'),('U13','U9'),('A9','U9'),('L9','U9'),('G9','U9'),
                   ('A9','L9'),('A13','U13'),('Mix','MixU'),('E31','G'),('E23','E31')]+[('MixU',m)for m in METHODS if m!='MixU']:
            report=pairs(v,t,vs)
            if (t,vs) in (('E31','S31'),('E23','S23'),('E0','P')):
                need(not report['lost']and not report['changed'],'preserve')
            contrasts.append(dict(panel=name,**report))
    for key1,band in [('family',lambda r:r['family']),('block',lambda r:r['name'][:3]),('reuse',lambda r:r['reuse']),('size',lambda r:r['keys'])]:
        by=defaultdict(list)
        for r in new:by[band(r)].append(r)
        for cat in sorted(by):
            for x in aggregate('full',by[cat]):details.append(dict(partition=key1,category=cat,**x))
    save(out/'scalar.csv',results)
    save(out/'scalar-pairs.csv',contrasts)
    save(out/'scalar-strata.csv',details)
    def agree(v):
        idx=defaultdict(dict)
        for r in v:idx[iden(r)][r['method']]=r
        return idx
    id0=agree(old);id1=agree(new);recovered=[]
    for k,row in id0.items():
        if not row['HTight']['words']:
            ref=row['MixU']
            need(ref['words']==ref['nearest']==row['P']['words']==row['S31']['words']==row['X']['words'],'restored')
            entry={key:ref[key] for key in ('panel','name','family','raw','m','q','nearest','upper')}
            for tag in ('HTight','HScaled','HSafe','P','X','S31','E31','MixU'):
                z=row[tag]
                entry.update({tag+'_'+key:z[key] for key in ('result','reason','credits','words','proof')})
            recovered.append(entry)
    need(len(recovered)==66 and sum(r['panel']=='prospective'for r in recovered)==34,'HTight recoveries')
    save(out/'h-tight-66.csv',recovered)
    for n,r in enumerate(rows(AS/'Lantern_v2_3_Recovered_50.csv'),1):
        row=id0[iden(r)]
        need(row['P']['words']==r['P_word']==row['E31']['words'] and not row['G']['words'] and row['MixU']['words'],'50')
    need(n==50,'size')
    diff=[]
    for k,row in id1.items():
        base=row['S31'];r=row['MixU']
        item={key:r[key]for key in ('name','family','raw','m','q','keys','reuse','index','nearest','feasible')}
        item['outcome']='same'if base['words'] and r['words']==base['words']else 'changed' if base['words']and r['words']else 'lost'if base['words']else 'recovered'if r['words'] else 'no_delivery'
        for tag in ('S23','S31','E23','E31','MixU'):
            u=row[tag]
            item.update({tag+'_'+key:u[key]for key in ('words','result','credits','upper')})
        diff.append(item)
    save(out/'fresh-words.csv',diff)
    # Re-tabulate original 576-call paired support test as published, without changing its policies.
    x=rows(AS/'cutoff.csv')
    hist=[]
    for k in range(1,37):
        v=[r for r in x if int(r['keys'])==k]
        need(len(v)==16 and all(r['yes']=='1'and r['changed']=='0'for r in v),'cutoff')
        hist.append(dict(keys=k,requests=len(v),P_minus_S=sum(int(r['P_minus_S'])for r in v),
                  cheaper=sum(int(r['P_minus_S'])>0 for r in v),more_costly=sum(int(r['P_minus_S'])<0 for r in v)))
    save(out/'Astra-cutoff.csv',hist)
    sizes=[]
    for n,ids in [('development',id0),('new',id1)]:
        sizes.append(dict(panel=n,logical_streams=len(ids)//4,ordered_requests=len(ids),
            unique_raw_digests=len({k[2]for k in ids}),unique_raw_query=len({(k[2],k[4])for k in ids}),
            unique_raw_query_degree=len({k[2:] for k in ids}),possible=sum(x['MixU']['feasible']=='POSSIBLE'for x in ids.values())))
    save(out/'scalar-size.csv',sizes)
    print(dump(sizes))
if __name__=='__main__':collect(*map(Path,sys.argv[1:]))
