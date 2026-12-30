"""Post hoc matched-vector contrasts found in sweep.csv.gz. Python 3.11+."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,sys,importlib.util
from collections import Counter,defaultdict
spec=importlib.util.spec_from_file_location('sweep',Path(__file__).resolve().with_name('sweep.py'))
sweep=importlib.util.module_from_spec(spec)
spec.loader.exec_module(sweep)
require=sweep.require

def main():
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("referee",type=Path)
    p.add_argument("results",type=Path)
    a=p.parse_args()
    r=sweep.module(a.referee,sweep.REF)
    streams={name:w for name,_,w,_ in sweep.streams(a.root)}
    summary=json.loads((a.results/'summary.json').read_bytes())
    data=gzip.decompress((a.results/'sweep.csv.gz').read_bytes())
    require(sweep.sha(data)==summary['csv_sha256'],'sweep CSV')
    table={(z['id'],int(z['a']),int(z['b'])):z for z in csv.DictReader(data.decode().splitlines())}
    require(len(table)==4352,"count")
    groups=defaultdict(Counter)
    gaps=[]
    coordinates=defaultdict(list)
    negatives=0
    def fresh(row):return row['prior_index']=='0'
    for (n,x,y),t in table.items():
        require(t['raw']==sweep.sha(streams[n]) and not t['issues'],'join')
        if t['truth']=='IMPOSSIBLE':
            coordinates[n].append((x,y))
            negatives+=int(table[n,-x,-y]['truth']=='POSSIBLE')
        if not fresh(t):continue
        groups[n,t['nearest']][t['truth']]+=1
        for v,u in [(x+1,y),(x,y+1)]:
            b=table.get((n,v,u))
            if not b or not fresh(b) or t['truth']==b['truth'] or t['nearest']!=b['nearest']:continue
            pair=[]
            for q,z in [((x,y),t),((v,u),b)]:
                truth,w,lo,hi,precision=r.judge(streams[n],*q)
                require((w,truth)==(z['nearest'],z['truth']),'pair oracle')
                require(hi-lo<=1 and (hi<0 if truth=='POSSIBLE' else lo>0),'gap')
                pair.append(dict(q=q,truth=truth,precision=precision,gap_1e210=[lo,hi]))
            gaps.append(dict(stream=n,wire=t['raw'],nearest=t['nearest'],pair=pair))
    strata={}
    for n,keys in coordinates.items():
        fixed=[(j,min(d)) for j,d in enumerate(zip(*keys)) if len(set(d))==1]
        require(len(fixed)==1,'slice')
        j,v=fixed[0]
        subset=[z for (k,x,y),z in table.items() if k==n and (x,y)[j]==v]
        strata[n]=dict(axis='xy'[j],constant=v,slice=Counter(t['truth'] for t in subset),
                       rest_possible=544-len(subset))
    mixed=[dict(stream=k[0],nearest=k[1],counts=c) for k,c in groups.items() if len(c)==2]
    out=dict(sweep_csv=summary['csv_sha256'],extra_mixed_groups=mixed,
             extra_mixed_rows=sum(sum(c['counts'].values()) for c in mixed),
             adjacent_extra_pairs=gaps,negated_possible=negatives,
             total_impossible=sum(len(keys) for keys in coordinates.values()),
             all_exclusion_slices=strata)
    print(json.dumps(out,indent=2,sort_keys=True))

if __name__=='__main__':main()
