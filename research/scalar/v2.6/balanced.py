"""Run a paired historical or frozen prospective comparison. Usage in README.md."""
from pathlib import Path
import sys,json,csv,time,hashlib,itertools,struct,tempfile
from collections import Counter
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
from inputs26 import boot,need,S,pin
from ref26 import Ref
from checks26 import check
from checkpanel import panel
from math import ceil
methods=('legacy','shared18','fixed','adaptive','radius','reuse','joint','screen')
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def read(f):return json.loads(f.read_bytes())
def save(f,z):f.open('x').write(json.dumps(z,sort_keys=True,indent=2)+'\n')
def words(z):return ' '.join('%04x'%w for w in z['words'])
def before(old):
    for name,group in old.groups():
        for i,(_,_,fam,m,r,q) in enumerate(group):yield name+'_'+fam,i,m,r,q
    import panel as priorpanel
    yield from priorpanel.panel(read(S/'confirm/draw.json')['seed'])
def oldmap():
    d=Counter()
    for folder in ('scalar','confirm'):
        for r in csv.DictReader((S/folder/'observed/paired.csv').open()):
            if r.get('method',r.get('mode'))!='weighted':continue
            d[r['raw'],r['tree'],int(r['q']),int(r.get('credits',r.get('orig_cost'))),int(r.get('div',r.get('orig_div'))),r.get('words' if folder=='scalar' else 'orig_words')]+=1
    return d
def check_pins():
    for f,h in read(B/'balance_lock.json').items():need(pin(B/f)==h,f)
    w=read(B/'balance_seed.json');need(w['freeze']==pin(B/'balance_lock.json'),'frozen')
    return w['seed']
def report(recs):
    c=Counter(t['stage'] for t in recs)
    prices=sorted(t['credits'] for t in recs)
    d=dict(n=len(recs),stages=c,orders=Counter(str(j)for t in recs for j in t['degrees'] if j))
    for k in ('credits','delivered','impossible','zero','lost','gained','changed','visits','gates','checked_intervals','corners','div','rom','selection','first','again','after','shortened','higher','lower','same'):
        d[k]=sum(t[k] for t in recs)
    d.update(avoided=sum(t['avoided']for t in recs),peak=prices[-1],p50=prices[ceil(len(prices)*.50)-1],p95=prices[ceil(len(prices)*.95)-1],
      p99=prices[ceil(len(prices)*.99)-1],max_ppq=max(t['upper_ppq']or 0 for t in recs),root=sum(x['gates']==1 and x['delivered'] for x in recs))
    return d
def main(d,o,suite):
    need(suite in ('history','fresh','dev'),'suite')
    old=boot(d)
    import reader26,reader25,seal25,engine,screen26
    o.mkdir()
    ispast=suite!='fresh'
    rom=engine.meter.table()
    previous=oldmap()
    bank=set(r[0]for r in previous)
    for z in csv.DictReader((B/'fresh/streams.csv').open()):bank.add(z['raw'])
    if ispast:
        source=before(old)
        if suite=='dev':source=itertools.islice(source,4)
    else:source=panel(check_pins())
    controls=check(rom)
    records=[];streams=set();matches=0;cases=0; clock=time.perf_counter_ns
    n0=clock()
    with (o/'ledger.csv').open('x',newline='')as out,(o/'host.csv').open('x',newline='')as h,(o/'streams.csv').open('x',newline='')as sf:
        wh=csv.writer(h);wh.writerow(['stream','query_number','method','start_offset_ns','elapsed_ns'])
        ws=csv.writer(sf);ws.writerow(['stream','family','number','m','raw','seal','build_ns','validate_ns'])
        for i,(family,no,m,rows,qs) in enumerate(source):
            raw=engine.wire(rows);rawid=sha(raw);n1=clock()
            t=reader25.seal(engine.build(raw,m)[0],'weighted');n2=clock()
            t=seal25.validate(raw,m,t,'weighted');n3=clock()
            tid=sha(t);ref=Ref(rows)
            if not ispast:need(rawid not in bank and rawid not in streams and len(set(qs))==len(qs)==4,'not fresh')
            streams.add(rawid);ws.writerow([i,family,no,m,rawid,tid,n2-n1,n3-n2])
            for q in qs:
                r={};turn=cases%len(methods)
                for name in methods[turn:]+methods[:turn]:
                    a=clock()
                    z=reader25._read(t,rom,q) if name=='legacy' else screen26.read(t,rom,q,'joint') if name=='screen' else reader26.read_checked(t,rom,q,name)
                    b=clock();wh.writerow([i,cases,name,a-n0,b-a])
                    need(z['credits']==sum(engine.PRICE[j]*k for j,k in z['units'].items())<=24576,'cost')
                    need(z['reason']!='budget'and z['visits']in ([1],[1,*range(8,16)]) and 0<len(z['trace'])<=4,'limits')
                    r[name]=z
                base=r['legacy'];fix=r['fixed'];key=(rawid,tid,q,base['credits'],base['units']['FloorDiv'],words(base))
                if ispast:
                    need(previous[key]>0,('historical match',key));previous[key]-=1;matches+=1
                for name in methods:
                    z=r[name];tr=z['trace']
                    if name=='screen':ans,avoided=screen26.audit(z,ref,q,rom)
                    else:ans,avoided=ref.check(q,z),0
                    if z['reason']=='tiny':need(ans['impossible'],'tiny proof')
                    need(not base['words'] or z['words'],'lost delivery')
                    if name in ('fixed','shared18'):
                        need(words(z)==words(base),'fixed output')
                        if name=='shared18':need([(a['box'],a['scale'],a['words'],a['ok']) for a in z['trace']]==[(a['box'],a['scale'],a['words'],a['ok'])for a in base['trace']],'shared18')
                    order=z.get('orders',())
                    short=any(m and m<18 for m in order)
                    # A failed shortened first gate is followed by degree 18 unless already excluded.
                    extra=tr[1]['cost']-tr[0]['cost'] if short and len(tr)>1 else 0
                    if extra:need(tr[1]['box']==base['trace'][0]['box'],'retry identity')
                    first=tr[0]['cost']
                    record=dict(stream=i,avoided=avoided,family=family,number=no,query_number=cases,q=q,m=m,method=name,
                       raw=rawid,tree=tid,stage=z['reason'],delivered=int(ans['delivered']),words=words(z),upper_ppq=ans['upper_ppq'],
                       zero=int(ans['zero']),impossible=int(ans['impossible']),credits=z['credits'],div=z['units']['FloorDiv'],rom=z['units']['rom'],
                       visits=len(z['visits']),gates=len(tr),checked_intervals=ans['boxes'],corners=ans['corners'],selection=z.get('selection',0),
                       first=first,again=extra,after=z['credits']-first-extra,degrees=order,shortened=int(short),
                       lost=int(bool(base['words']and not z['words'])),gained=int(bool(z['words']and not base['words'])),
                       changed=int(bool(base['words']and z['words']and z['words']!=base['words'])),
                       higher=int(z['credits']>fix['credits']),lower=int(z['credits']<fix['credits']),same=int(z['credits']==fix['credits']),
                       trace_sha256=sha(canon(z)),**{'op_'+k:v for k,v in z['units'].items()})
                    if not records:writer=csv.DictWriter(out,fieldnames=list(record));writer.writeheader()
                    writer.writerow(record);records.append(record)
                cases+=1
            if i%100==0:print(i+1,cases,flush=True)
    total=clock()-n0
    if not ispast:
        bins=Counter((t['family'],t['q']) for t in records if t['method']=='legacy')
        need(len(bins)==160 and set(bins.values())=={8},'balance')
        need(all(a['words']==b['words'] for a,b in zip(records[6::8],records[7::8],strict=True)),'screen parity')
    if suite=='fresh':need(cases==1280 and len(streams)==320,'population')
    if suite=='history':need(cases==3984 and not any(previous.values()),'historic')
    stats=dict(cases=cases,distinct_streams=len(streams),records=len(records),history_matches=matches,controls=controls,rom=sha(rom),ledger=pin(o/'ledger.csv'))
    for fam in ['all',*sorted(set(t['family'] for t in records))]:
        subset=records if fam=='all' else [t for t in records if t['family']==fam]
        stats[fam]={name:report([t for t in subset if t['method']==name])for name in methods}
    save(o/'results.json',stats)
    print('PASS',suite,cases,total/1e9,{k:v['credits']for k,v in stats['all'].items()})
if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3])
