"""Commit label-free vectors. Build labels later using an isolated oracle."""
from pathlib import Path
import runpy,csv,json,hashlib
B=runpy.run_path(str(Path(__file__).with_name('baseline.py')))
need=B['need']
KINDS=('chain','clusters','hub','walsh','dense')
def ident(g,n,s):return f'{g}.{n:02d}.{s}'
def make(g,n,seed):
    # Frozen v1.2 trials.make recurrence. No information from thresholds.
    t=70003+331*seed+n
    def draw(k):
        nonlocal t
        t=48271*t%2147483647
        return t%k
    def signed(k):return (1+draw(k))*(1-2*draw(2))
    v=[draw(7)-3 for _ in range(64)]
    c=[draw(6)-2 for _ in range(n)]
    U=[]
    for i in range(n):
        x=[0]*64
        if g=='chain':x[i]=signed(5);x[i+1]=signed(5)
        elif g=='clusters':
            for j in range(5):x[5*(i//4)+j]=signed(4)
        elif g=='hub':x[0]=signed(3);x[i+1]=signed(5)
        elif g=='walsh':x=[1-2*(((i+1)&j).bit_count()%2) for j in range(64)]
        elif g=='dense':x=[signed(2) for _ in range(64)]
        else:raise ValueError(g)
        U.append(x)
    return dict(id=ident(g,n,seed),kind=g,n=n,seed=seed,v=v,U=U,c=c)
def dump(rows):
    return (''.join(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n' for x in rows)).encode()
def build():
    files=B['verify']()
    frozen=list(csv.DictReader(files['decisions.csv'].decode().splitlines()))
    stage=[x for x in csv.DictReader(files['stages.csv'].decode().splitlines()) if x['suite']=='decisions']
    profiles={};miss=[];labels=[]
    for j,(r,a) in enumerate(zip(frozen,stage,strict=True),1):
        g,n,seed=r['geometry'],int(r['n']),int(r['seed'])
        key=ident(g,n,seed)
        if key not in profiles:profiles[key]=make(g,n,seed)
        d=dict(row=j,id=key,D=int(r['D']),exact=int(r['oracle']),mask=int(r['witness']),prev=int(a['upper']),stage=a['stage'])
        need(int(a['row'])==j and int(a['accepted'])==(d['prev']<=0) and d['prev']>=d['exact'],d)
        labels.append(d)
        if d['prev']>0>=d['exact']:miss.append(d)
    need((len(labels),len(profiles),len(miss))==(240,80,6),'counts')
    # Each new profile has a separate deterministically generated seed. No labels here.
    hold=[]
    for g in KINDS:
        for n in (4,8,12,16):
            for j in range(4):
                key=f'lantern:six-stars:v13:blind:20261227:{g}:{n}:{j}'.encode()
                seed=10000+int(hashlib.sha256(key).hexdigest()[:12],16)%1000000
                hold.append(make(g,n,seed))
    need(len({x['seed'] for x in hold})==80 and not set(x['id'] for x in hold)&set(profiles),'blind seeds')
    return {'original.csv':files['decisions.csv'],'original.jsonl':dump(profiles.values()),
        'original-labels.jsonl':dump(labels),'six.jsonl':dump(miss),'blind.jsonl':dump(hold)}
if __name__=='__main__':
    for k,d in build().items():
        with open(k,'xb') as f:f.write(d)
