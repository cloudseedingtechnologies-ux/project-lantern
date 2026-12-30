from pathlib import Path
import hashlib,csv,json,sys,lzma
p=Path(sys.argv[1])
examples=p/'portable'/'samples'
examples.mkdir()
out=[]
def data(f):return json.loads(f.read_bytes())
def read(f):return list(csv.DictReader(f.open()))
def sha(x):return hashlib.sha256(x).hexdigest()
for tag,which in [('All',[('refill00',-1),('refill01',-1),('refill40',1),('refill57',1)]),('RelayGrid',[('relay38',-1)]),('Side',[('side10',-1),('side10',2)]),('Fixed',[('zero00',-1)])]:
    d=p/'records'/('ad'+tag)
    e=data(d/'streams.json')
    raw=lzma.decompress((d/'streams.xz').read_bytes())
    methods={'Factor498':'factor','Side102':'side','Zero102':'zero'}
    rows={(r['name'],int(r['q']),r['method']):r for k in ('z','w')for r in read(p/'records'/(k+tag)/'ledger.csv')}
    for name,q in which:
        k=next(i for i,r in enumerate(e)if r['name']==name)
        b=raw[k*20480:(k+1)*20480]
        assert sha(b)==e[k]['raw']
        path=examples/(name+'.bin')
        if not path.exists():path.write_bytes(b)
        assert path.read_bytes()==b
        record=dict(name=name,q=q,scope=tag,raw=sha(b),readers={})
        for key,t in methods.items():
            r=rows[name,q,key]
            assert r['raw']==sha(b)
            record.update(nearest=r['nearest'],feasible=r['feasible'])
            record['readers'][t]=dict(packet=r['tree'],status=r['result'],words=r['words'])
        assert record['readers']['zero']['words']==(record['nearest']if record['feasible']=='POSSIBLE'else'')
        out.append(record)
with (examples/'truth.json').open('x')as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n')
