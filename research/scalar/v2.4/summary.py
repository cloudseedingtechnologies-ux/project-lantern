"""Independent statement-to-ledger rollup, with timings deliberately separate."""
from collections import Counter, defaultdict
from pathlib import Path
import json,csv,lzma,sys,hashlib
B=Path(__file__).resolve().parent
def need(v):
    if not v:raise ValueError("binding")
def read(p):
    with p.open()as f:return list(csv.DictReader(f))
def dump(x):
    return json.dumps(x,indent=2,sort_keys=True)+'\n'
def save(path,rows):
    with path.open('x',newline='')as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
def group(pairs):
    t={}
    for method in pairs[0]:
        x=[g[method]for g in pairs]
        pos=[r for r in x if r['words']]
        v=dict(n=len(x),yes=len(pos),root=sum(r['visits']=='1' for r in pos),stages=dict(Counter(r['stage'] for r in x)),
          max_error_upper=max((float(r['upper'])for r in pos),default=None))
        for k in ('credits','visits','attempts','pages','rom','div','gates'):
            u=[int(r[k])for r in x]
            v[k]=[sum(u),max(u)]
        t[method]=v
    for m in ('H','P','X','S23','S31','T18','A1'):
        b=Counter()
        for r in pairs:
            u,z=r[m]['words'],r['A13']['words']
            b['kept' if u==z and z else 'changed' if u and z else 'gained' if z else 'lost' if u else 'neither']+=1
        t[m+'_to_A13']=dict(b)
    return t
def main(folder):
    r=read(folder/'ledger.csv');b=read(folder/'builds.csv')
    trees={(x['panel'],x['name']):x for x in b};need(len(trees)==416)
    by=defaultdict(dict);h=hashlib.sha256()
    with lzma.open(folder/'proofs.xz','rb') as f:
        for item,line in zip(r,f,strict=True):
            h.update(line);d=json.loads(line);e=d.pop('event')
            need(all(str(z)==item[k]for k,z in d.items()))
            method=item['method'];stream=(item['panel'],item['name']);key=(*stream,item['q'])
            need(e['credits']==int(item['credits']) and ' '.join('%04x'%z for z in e['words'])==item['words'])
            need(item['raw']==trees[stream]['raw'] and trees[stream][method]==item['tree'] and method not in by[key])
            by[key][method]=item
    need(len(by)==1664 and all(len(g)==10 for g in by.values()))
    total=dict(trace=h.hexdigest(),panels={},families={})
    panels=total['panels'];y=list(by.values())
    panels['all']=group(y)
    for name in ('primary','stress','confirm','astra','cobalt','new'):
        p=[r for r in y if r['H']['panel']==name];panels[name]=group(p)
        if name in ('cobalt','new'):
            total['families'][name]={f:group([x for x in p if x['H']['family']==f]) for f in sorted({x['H']['family'] for x in p})}
    c=json.loads((B/'v2_3_crosspage_ablation_and_prospective_receipt.json').read_bytes())
    for p in ('primary','stress','confirm','cobalt'):
        a=panels[p]['H'];x=c['panels'][p if p!='cobalt' else 'prospective_256']['H-Tight']
        need((a['n'],a['yes'],a['root'],a['credits'][1],a['pages'][0],round(a['credits'][0]/a['n'],1),round(a['max_error_upper'],6))==
              (x['total'],x['certified'],x['root_only'],x['max_credits'],x['raw_opens'],x['mean_credits'],x['max_true_rel_err']))
    target=[v for (p,n,q),v in by.items() if p=='cobalt' and v['H']['yes']=='0']
    need(len(target)==34 and all(v['H']['family']=='adj_noncancel' for v in target))
    total['target']=group(target)
    export=[]
    for v in target:
        a=v['A13']
        export.append(dict(stream=a['name'],raw=a['raw'],q=a['q'],H_reason=v['H']['stage'],H_credits=v['H']['credits'],
         P_stage=v['P']['stage'],T14=v['T14']['yes'],A14=v['A14']['yes'],T18=v['T18']['yes'],A1=v['A1']['yes'],
         A13=a['stage'],words=a['words'],upper=a['upper'],credits=a['credits'],slots=a['visits'],gates=a['gates'],divisions=a['div']))
    d=json.loads((B/'difference.json').read_bytes());need(len(d['calls'])==32)
    close=0
    for u in d['calls']:
        z=next(x['A13']for x in y if x['A13']['panel']=='new' and x['A13']['raw']==u['raw'] and x['A13']['q']==str(u['q']))
        need(not z['words'] or u['decision']=='FEASIBLE')
        close+=int(z['words'].split()==u['nearest'])
    total['high_order_nearest_A13']=close
    matched=0
    for (p,n,q),v in by.items():
        if p=='new' and v['H']['family']=='near_same':
            other=n.replace('near_same','near_split')
            w=by[p,other,q]
            need(trees[p,n]['multiset']==trees[p,other]['multiset'] and trees[p,n]['root']==trees[p,other]['root'])
            need(all(v['A13'][k]==w['A13'][k] for k in ['credits','stage','words']));matched+=1
    total['matched_layout']=matched
    save(folder/'join34.csv',export);(folder/'summary.json').open('x').write(dump(total))
if __name__=='__main__':main(Path(sys.argv[1]))
