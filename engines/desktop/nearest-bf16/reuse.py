"""Costs of reuse at 12 to 72 questions per physical stream. No tuning.
Usage: python3 -IBS reuse.py BASE NEW_DIR --propose
       python3 -IBS reuse.py BASE EXISTING_DIR
       python3 -IBS reuse.py BASE EXISTING_DIR --time NEW_TIMING.json
"""
import sys,os,json,gzip,hashlib,statistics
from time import process_time_ns as tick
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import scan,panel
from run import need,put,sha
METHODS=['direct','resident','ordinary','weighted']
def init(base):
    global L,F
    L,F=scan.init(base)
    return L.coeffs(base/'sources')
def cases():
    for j,(k,rs,_) in enumerate(list(panel.inputs(L))[::2]):
        h=('reuse',k[1],k[2])
        yield h,rs,list(L.queries(h,611710+j))
def state(rs,method,t):
    if method!='resident':return scan.setup(rs,method,t)[0]
    F.verify_rows(rs)
    rank=sorted(range(len(rs)),key=lambda i:(rs[i][2],rs[i][0],rs[i][1],rs[i][3]))
    pairs=L.partition([rs[i][2] for i in rank])
    if not pairs:return scan.setup(rs,'direct',t)[0]
    order=[rank[k] for ij in pairs for k in ij]
    need(sorted(order)==list(range(len(rs))),'coverage')
    codes=bytes(F.d.delta_byte(rs[i][2],rs[j][2]) for i,j in zip(order[::2],order[1::2],strict=True))
    return scan.Scan(t,([rs[i][:2] for i in order],[rs[i][3] for i in order],codes,[rs[i][2] for i in order[::2]]))
def proofs(poly,folder,writing):
    t=F.Tables(poly)
    if writing:folder.mkdir(mode=0o700)
    stats=Counter();records=[]
    for key,rs,qs in cases():
        need(len(qs)==72,'questions')
        allbytes=[]
        for m in METHODS:
            st=state(rs,m,t)
            z=list(st.ask(qs))
            allbytes.append(L.canonical(z))
            if m=='direct':
                rows=z
                stats.update(v[2] if v[3] else 'HOLD' for v in z)
        need(len(set(allbytes))==1,'method disagreement '+str(key))
        records.append(dict(head=key,rows=rows,commit=L.phash([rs,qs])))
    raw=L.jlines(records)
    lock=dict(sha256=sha(raw),calls=sum(stats.values()),counts=dict(stats),methods=METHODS)
    need(len(records)==24 and lock['calls']==1728,'population')
    data=folder/'records.jsonl.gz'
    if writing:
        with data.open('xb') as f:f.write(gzip.compress(raw,mtime=0));f.flush();os.fsync(f.fileno())
        put(folder/'lock.json',lock)
    need(gzip.decompress(data.read_bytes())==raw and json.loads((folder/'lock.json').read_bytes())==lock,'changed data')
    print(json.dumps(lock,sort_keys=True))
def order(turn,j):
    s=(turn+j)%4
    return [METHODS[(s+t)%4] for t in (0,1,3,2)]
def measured(case,t,m):
    head,rs,qs=case
    a=tick();st=state(rs,m,t);b=tick()
    blocks=[];digests=[]
    for offset in range(0,72,12):
        got=list(st.ask(qs[offset:offset+12]))
        digests.append(L.phash(got))
        blocks.append(tick()-b)
    return dict(method=m,stream=head,setup=b-a,answers=blocks,digests=digests)
def timed(poly,path,dest):
    samples=list(cases())
    t=F.Tables(poly)
    data=dict(clock='process_time_ns',version=sys.version.split()[0],warmup=[measured(samples[0],t,m) for m in METHODS],
              build=[],timings=[])
    for turn in range(4):
        F.d.expgrid.cache_clear();F.d.tangent.cache_clear()
        a=tick();t=F.Tables(poly);data['build'].append(tick()-a)
        for j,case in enumerate(samples):
            for pos,m in enumerate(order(turn,j)):
                data['timings'].append(dict(turn=turn,stage=pos,**measured(case,t,m)))
        print('rotation',turn+1,flush=True)
    data['summary']=summarize(data,path)
    print(put(dest,data))
def summarize(data,path):
    raw=gzip.decompress((path/'records.jsonl.gz').read_bytes())
    need(sha(raw)==json.loads((path/'lock.json').read_bytes())['sha256'],'wrong receipt')
    cases=list(map(json.loads,raw.splitlines()))
    checks=[[L.phash(q['rows'][i:i+12]) for i in range(0,72,12)] for q in cases]
    need(len(data['build'])==4 and len(data['timings'])==384 and len(cases)==24,'coverage')
    for t,v in enumerate(data['timings']):
        turn,w=divmod(t,96);j,p=divmod(w,4)
        need((turn,p,order(turn,j)[p])==(v['turn'],v['stage'],v['method']),'wrong order')
        need(L.canonical(v['stream'])==L.canonical(cases[j]['head']) and checks[j]==v['digests'],'word, status or input')
        need(v['setup']>0 and 0<v['answers'][0] and len(set(v['answers']))==6 and sorted(v['answers'])==v['answers'],'time')
    report={}
    for m in METHODS:
        runs=[]
        for turn in range(4):
            group=[v for v in data['timings'] if v['method']==m and v['turn']==turn]
            start=data['build'][turn]+sum(x['setup'] for x in group)
            runs.append([start+sum(v['answers'][i] for v in group) for i in range(6)])
        report[m]=dict(runs=runs,twice_median=[sum(sorted(x)[1:3]) for x in zip(*runs,strict=True)])
    return report
if __name__=='__main__':
    os.umask(0o077)
    root,path=map(lambda x:Path(x).resolve(),sys.argv[1:3])
    poly=init(root)
    need(not path.is_relative_to(root),'separate scratch')
    if not sys.argv[3:] or sys.argv[3:]==['--propose']:proofs(poly,path,len(sys.argv)>3)
    elif sys.argv[3]=='--time':timed(poly,path,Path(sys.argv[4]))
    elif sys.argv[3]=='--measurements':
        d=json.loads(Path(sys.argv[4]).read_bytes())
        need(d['summary']==summarize(d,path),'summary mismatch')
        print('384 reuse timing records and 2304 blocks checked')
    else:raise SystemExit(__doc__)
