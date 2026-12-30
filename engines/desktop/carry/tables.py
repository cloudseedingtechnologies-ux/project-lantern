"""Aggregate the exact comparison without mixing panels. No numerical producer imports."""
from pathlib import Path
from collections import defaultdict,Counter
import json,sys,io,csv,lzma,statistics
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_records import D,H,C,R,SPINE,load,need,sha
S=('Split',)
SETS=('history','dev','fresh','blind','witness','quest')
def rows(d):return csv.DictReader(io.StringIO(load(d,'ledger.csv').decode(),newline=''))
def builds(d):return [json.loads(line)for line in load(d,'builds.jsonl').splitlines()]
def save(out,name,data):
    with(out/(name+'.csv')).open('x',newline='')as f:
        wr=csv.DictWriter(f,fieldnames=tuple(data[0]),lineterminator='\n')
        wr.writeheader();wr.writerows(data)
def val(w):return tuple((0 if x=='8000' else int(x,16))for x in w.split())
def agg(src,key):
    cand=src/('c'+key);split=src/('s'+key)
    allmethods=D+H+((R if key in ('witness','quest')else ()))+C+S
    prev=src/('h'+key)if key not in ('witness','quest')else None
    totals=defaultdict(Counter)
    counts=defaultdict(Counter)
    pairs=defaultdict(Counter)
    changes=[]
    jars=[];profiles=Counter()
    for a,z in zip(builds(cand),builds(split),strict=True):
        need(a['name']==z['name']and a['raw']==z['raw'],'setup labels')
        u=z['build']['Split'];v=a['build']['Carry']
        total=z['charges']
        for m,bill in total.items():totals[m].update(prep=bill,streams=1)
        profiles.update(uses=v['tails'],reuse=v['reused'],raw=v['extra_raw_bytes'],rom=v['extra_rom_bytes'],
                        estimate=v['extra_estimate'],direct=v['plain_estimate'],streams=1)
        jars.append(dict(group=key,panel=a['panel'],name=a['name'],raw=a['raw'],queries=a['queries'],tails=v['tails'],
            route=v['route'],bits_old=v['bits'],bits_new=u['bits'],reused=v['reused'],extra_raw_bytes=v['extra_raw_bytes'],extra_rom_bytes=v['extra_rom_bytes'],
            plain=v['plain_estimate'],extra=v['extra_estimate'],**{k:total[k]for k in D+H+C+S}))
    history=rows(prev)if prev else None
    folders=[]
    for l,r in zip(rows(cand),rows(split),strict=True):
        need(l['event']==r['prior'],'join')
        mr=l.copy()
        if history:
            old=next(history)
            need(l['prior']==old['event'],'history')
            mr={**old,**mr}
        mr.update({k:v for k,v in r.items()if k.startswith('Split_')})
        status={m:mr[m+'_vote']for m in allmethods}
        words={m:mr[m+'_actual']for m in allmethods}
        marked=l['target']=='1'
        truth=l['feasible']
        for m,y in status.items():
            w=words[m]
            correct=y=='YES'
            cost=int(mr[m+'_cost'])
            near=mr['nearest']
            need(y=='HOLD'or truth==('POSSIBLE'if correct else'IMPOSSIBLE'),'incorrect')
            for subset in (('all','designated')if marked else ('all',)):
                t=counts[subset,m]
                t.update(calls=1,deliver=int(correct),excluded=int(y=='IMPOSSIBLE'),held=int(y=='HOLD'),
                     held_feasible=int(y=='HOLD'and truth=='POSSIBLE'),nonnearest=int(correct and val(w)!=val(near)),
                     zero_sign_only=int(correct and w!=near and val(w)==val(near)),credits=cost,tries=int(mr[m+'_tries']),
                     visits=int(mr[m+'_visits']),two=int(mr[m+'_visits'])==2,rom=int(mr[m+'_rom']))
                t['peak']=max(t['peak'],cost)
                t['peak_slots']=max(t['peak_slots'],int(mr[m+'_visits']))
            for new in ('Wedge','Prism','Carry','Split'):
                if m==new:continue
                both=correct and status[new]=='YES'
                pairs[m,new].update(n=1,retained=int(both),exact=int(both and w==words[new]),
                        changed=int(both and w!=words[new]),value_changed=int(both and val(w)!=val(words[new])),
                        gain=int(not correct and status[new]=='YES'),loss=int(correct and status[new]!='YES'),
                        new_proof=int(y!='IMPOSSIBLE'and status[new]=='IMPOSSIBLE'),
                        lost_proof=int(y=='IMPOSSIBLE'and status[new]!='IMPOSSIBLE'),
                        cost_delta=int(mr[new+'_cost'])-cost)
        if status['Prism']=='HOLD'or status['Carry']!=status['Split']or words['Carry']!=words['Split']:
            info={k:mr[k]for k in ('panel','name','raw','a','b','target','feasible','nearest')}
            for m in ('Wedge','Prism','Carry','Split'):info.update({m+'_'+k:mr[m+'_'+k]for k in ('vote','actual','cost')})
            changes.append(dict(group=key,**info,prior=l['event'],revision=r['event']))
    if history:need(next(history,None)is None,'incomplete')
    summary=[dict(group=key,subset=sub,method=m,**t,**(totals[m]if sub=='all'else dict(prep='',streams='')))for(sub,m),t in sorted(counts.items())]
    gains=[dict(group=key,old=a,new=b,**t,prep_delta=totals[b]['prep']-totals[a]['prep'])for(a,b),t in sorted(pairs.items())]
    return summary,gains,changes,jars,[dict(group=key,**profiles)]
def times(folder):
    rows=[]
    for k in ['blind','quest']:
        t=json.loads((folder/('time'+k+'.out')).read_bytes())
        need(t['panel']==k and t['repeats']==3,'timing rounds')
        for m in sorted(set(a['method']for a in t['rows'])):
            rr=[a for a in t['rows']if a['method']==m]
            n=10 if k=='blind'else 6
            need(len(rr)==3*n and all(r['n']==544 for r in rr),'timing coverage')
            item=dict(group=k,method=m,streams=n,reads_per_stream=544,rounds=3)
            for mode in ('cpu','wall'):
                a=[sum(x['seal_'+mode]for x in rr if x['round']==i)for i in range(3)]
                b=[sum(x['read_'+mode]for x in rr if x['round']==i)for i in range(3)]
                for tag,w in [('seal',a),('read',b),('combined',[x+y for x,y in zip(a,b)])]:
                    for stat,f in [('min',min),('median',statistics.median),('max',max)]:
                        item[tag+'_'+mode+'_'+stat+'_ns']=f(w)
            rows.append(item)
    return rows
def main(src,controls,out):
    out.mkdir(mode=0o700)
    names=('comparison','moves','changes','builds','sharing')
    stats=[agg(src,key)for key in SETS]
    for i,name in enumerate(names):save(out,name,[a for g in stats for a in g[i]])
    save(out,'host',times(controls))
    print('PASS',len(stats),len(names)+1)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
