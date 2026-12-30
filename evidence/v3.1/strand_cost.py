"""Independently add the recorded debits on the late Desktop Strand panel."""
from hashlib import sha256
import csv,sys,json,io,zipfile,gzip
from pathlib import Path
R=Path(__file__).resolve().parent
def need(x,m):
    if not x:raise ValueError(m)
def h(x):return sha256(x).hexdigest()
keys=['name','raw','method','tree','q','position','credits','pages','rom_bytes','tries','result','words']
methods=['Branch102','Strand','EagerReuse']
def parent(p):
    data=Path(p).read_bytes()
    need(h(data)=='a8a65a50f6218c44c8cc340d0570718f1503cdba703e80bd17e9c2da3a4ecdfb','external pin')
    z=zipfile.ZipFile(io.BytesIO(data));root='Lantern-Desktop-Strand-v1.0.0/'
    def read(f):return z.read(root+f)
    M=read('SHA256SUMS')
    need(h(M)=='60b9cf02f01adc271b67c4f7c99d4839248f9fe9ef7df74241b0543a817d982e','manifest')
    rows=M.decode().splitlines()
    names={root+'SHA256SUMS'}
    for row in rows:
        digest,name=row.split('  ',1)
        need(h(read(name))==digest,'hash '+name)
        names.add(root+name)
    need(len(z.namelist())==len(names)==382 and len(rows)==381 and set(z.namelist())==names,'inventory')
    def select(f,fields):
        return [{k:r[k]for k in fields}for r in csv.DictReader(read(f+'.csv').decode().splitlines())
                if r['method'] in methods and r.get('panel','Strand')=='Strand']
    def combine(n,cols):return sum([select('records/'+p+'/'+n,cols) for p in ('sbaseA','s7final')],[])
    obj=[combine('setup',keys[:4]+['setup','init']),combine('ledger',keys),
        select('tables/prefix','method H cold query_bytes YES IMPOSSIBLE HOLD'.split())]
    return json.dumps(obj,separators=(',',':')).encode()
def check(payload):
    s,c,refs=json.loads(payload)
    index={(r['method'],r['raw']):r for r in s}
    need(len(s)==len(index)==144 and len(c)==4608 and len(refs)==99,'sizes')
    seen=set();pairs={}
    for r in c:
        key=r['method'],r['raw'];i=int(r['position'])
        tag=r['raw'],i
        val=(r['q'],r['result'],r['words'])
        need(pairs.setdefault(tag,val)==val and index[key]['tree']==r['tree'],'join')
        need((key,i)not in seen and 1<=i<=32,'index')
        seen.add((key,i))
    need(len(pairs)==1536,'coverage')
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('method,H,init,seal,online,cold,source_records,public,query_bytes,tries,YES,IMPOSSIBLE,HOLD'.split(','))
    for m in methods:
        setups=[r for r in s if r['method']==m]
        need({r['init']for r in setups}=={'1316'} and len(setups)==48,'setup')
        setup=sum(int(r['setup'])for r in setups)
        for n in range(33):
            a=[r for r in c if r['method']==m and int(r['position'])<=n]
            def add(k):return sum(int(v[k])for v in a)
            t=1316+setup+add('credits');b=512*add('pages')+add('rom_bytes')
            cnt=[sum(v['result']==k for v in a)for k in ('YES','IMPOSSIBLE','HOLD')]
            x,=[v for v in refs if v['method']==m and int(v['H'])==n]
            need([t,b,*cnt]==[int(x[k])for k in ('cold','query_bytes','YES','IMPOSSIBLE','HOLD')],(n,m))
            w.writerow([m,n,1316,setup,add('credits'),t,add('pages'),add('rom_bytes'),b,add('tries'),*cnt])
if __name__=='__main__':
    file=R/'strand_cost.json.gz'
    if sys.argv[1:]:
        data=parent(sys.argv[1])
        if len(sys.argv)>2 and sys.argv[2]=='--create':
            with file.open('xb')as f:f.write(gzip.compress(data,mtime=0))
        need(gzip.decompress(file.read_bytes())==data,'input')
    check(gzip.decompress(file.read_bytes()))
