"""Separate retrospective overlap audit. No numerical case changes or resampling."""
from pathlib import Path
import csv,io,sys,json,runpy,hashlib,collections,zipfile
R=Path(__file__).resolve().parent
def h(b):return hashlib.sha256(b).hexdigest()
def need(v,reason):
    if not v:raise ValueError(reason)

def canonical(g):
    # Invariant under key translation and reflection, lane permutation and
    # per-lane sign changes. This detects a sufficient subset of dependencies.
    def form(sign):
        bins=g if sign>0 else tuple(reversed(g))
        keys=tuple((sign*(k-bins[0][0]),c)for k,c,_ in bins)
        lanes=[tuple(v[j] for _,_,v in bins)for j in range(4)]
        return keys,tuple(sorted(min(l,tuple(-x for x in l))for l in lanes))
    return min(form(-1),form(1))

def audit():
    I,O=[runpy.run_path(str(R/f))for f in ('inputs.py','oracle.py')]
    streams=list(I['records']())
    dic={}
    for t in csv.DictReader((R/'truth.csv').open()):
        address=(t['name'],int(t['q']))
        need(address not in dic,'duplicate address')
        dic[address]=t
    need(len(dic)==3072,'rows')
    modes=('raw','grouped','signed_permutations_and_key_shift_or_reflection','ordered_by_signed_q_status_and_words')
    keys={k:{p:collections.defaultdict(list)for p in ('demand','fresh')} for k in modes}
    totals=collections.defaultdict(collections.Counter)
    for p,n,b,qs,f in streams:
        g=O['grouped'](b)
        rows=[]
        for pos,q in enumerate(qs,1):
            t=dic.pop((n,q))
            need(t['raw']==h(b) and int(t['position'])==pos and t['family']==f and t['panel']==p,'catalog')
            rows.append((q,t['verdict'],t['words']))
        for mode,k in zip(modes,(h(b),g,canonical(g),tuple(sorted(rows)))):
            keys[mode][p][k].append(n)
            if p=='fresh' and k not in keys[mode]['demand']:
                totals[mode].update(t[1]for t in rows)
                totals[mode]['streams']+=1
    need(not dic,'leftover')
    result={}
    for mode,index in keys.items():
        a,b=index['demand'],index['fresh']
        result[mode]=dict(distinct_by_panel=[len(a),len(b)],common_classes=len(a.keys()&b.keys()),
                          matches={n:a[k]for k,l in b.items()if k in a for n in l},fresh_outside_demand=totals[mode])
    return result

def check_parent(zpath):
    root='Lantern-Desktop-Demand-v1.0.0/'
    zbytes=Path(zpath).read_bytes()
    need(h(zbytes)==json.loads((R/'freeze.json').read_bytes())['parent'],'parent SHA')
    with zipfile.ZipFile(io.BytesIO(zbytes))as z:
        members=z.namelist()
        need(len(members)==len(set(members))==306,'member count')
        manifest=z.read(root+'SHA256SUMS')
        listed={root+'SHA256SUMS'}
        for line in manifest.decode().splitlines():
            d,n=line.split('  ',1)
            f=root+n
            need(f not in listed and h(z.read(f))==d,'manifest '+n)
            listed.add(f)
        need(set(members)==listed,'completeness')
        for n in ('demand_panel/generate.py','records/new/raw.xz','records/new/streams.json'):
            need(z.read(root+n)==(R/Path(n).name).read_bytes(),n)
        ledger=csv.DictReader(z.read(root+'records/scoreB/ledger.csv').decode().splitlines())
        dic={(t['raw'],t['q']):t for t in csv.DictReader((R/'truth.csv').open()) if t['panel']=='demand'}
        for t in ledger:
            if t['method']!='Branch102':continue
            rec=dic.pop((t['raw'],t['q']))
            for k in ('name','family','position'):need(t[k]==rec[k],k)
            need(t['truth']==rec['verdict'] and t['nearest']==rec['words'],'historical truth')
        need(not dic,'missing historical records')
    print('Source checked. 305 hashes, 3 copied members and 2048 historical truth records matched.',file=sys.stderr)

if __name__=='__main__':
    if len(sys.argv)>1:check_parent(sys.argv[1])
    print(json.dumps(audit(),sort_keys=True,indent=2))
