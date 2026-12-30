"""Retrospective S. Conditional root encoding with a 31-key physical cutoff."""
from pathlib import Path
import sys,struct,lzma
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import *
def repack(tree,occ):
    need(tree[511]==0,'tag lane')
    if occ>=32:return tree
    buf=bytearray()
    for i in range(8):
        for k,c in unpack_shard(tree[(7+i)*512:(8+i)*512],i):
            if c[0]:
                buf.extend(struct.pack('<hH',k,c[0]))
                for a in c[1:]:buf.extend(a.to_bytes(3,'little',signed=True))
    need(0<occ<=31 and len(buf)==16*occ,'header')
    # In-place schedule. Once the old tree is verified, move the original root
    # to slot 2. The displaced intermediate is recoverable from slots 4 and 5.
    return bytes(buf).ljust(511,b'\0')+bytes([occ])+tree[:512]+tree[1024:]
def sparse_iter(buf,n):
    for i in range(0,n*16,16):
        k,a=struct.unpack_from('<hH',buf,i)
        yield k,(a,*(int.from_bytes(buf[j:j+3],'little',signed=True) for j in range(i+4,i+16,3)))
def verify(tree,compressed,m,rows):
    from collections import defaultdict
    h=defaultdict(lambda:[0]*5)
    for k,a,b,c,d in rows:
        h[k]=[sum(t) for t in zip(h[k],(1,a,b,c,d))]
    if len(h)>31:return compressed==tree
    if compressed[511]!=len(h) or any(compressed[16*len(h):511]):return False
    if list(sparse_iter(compressed[:512],len(h)))!=sorted((k,tuple(v))for k,v in h.items()):return False
    fmt=plan('B',m)
    second=encode([a+b for a,b in zip(decode(compressed[1536:2048],fmt),decode(compressed[2048:2560],fmt))],fmt)
    return compressed[512:1024]+second+compressed[1024:]==tree
def reader(rom,t,m,q):
    need(len(t)==31*512 and 1<=abs(q)<=16,'scope')
    n=t[511]
    if not n:
        # Header at end of the same logical first read. Dense mode calls frozen P.
        z=evaluate(rom,t,m,q,'P',CAP-1);z['units']['Compare']+=1;z['credits']+=1
        for r in z['trace']:r['cost']+=1
        return z
    need(n<=31,'tag')
    met=Meter(CAP,rom);f=met.fn;exec(KERNEL,f.__dict__);met.tick('Compare')
    box=f.fine(met.fetch,sparse_iter(t[:512],n),q)
    w,ok=f.gate(box);trace=[dict(action='sparse',box=box,words=w,ok=ok,cost=met.cost)]
    if not ok:
        v=decode(t[512:1024],plan('B',m));g=grid(m);pre=f.prep_B(met.fetch,q,g)
        box=f.constant_B(met.fetch,v,q,g) or f.moment(v,pre)
        w,ok=f.gate(box);trace.append(dict(action='moment2',box=box,words=w,ok=ok,cost=met.cost))
    return dict(status='YES' if ok else 'HOLD',reason=trace[-1]['action'] if ok else 'hold',
                words=w if ok else (),credits=met.cost,units=met.t,trace=trace,attempts=len(trace),
                visits=[1] if len(trace)==1 else [1,2],opens=[])
def run():
    frozen,led,orig=hydrate();seed=json.loads((B/'seed.json').read_text())['seed']
    inputs=frozen+[('fresh',*r)for r in fresh.streams(seed)]
    rowsout=[];rom=meter.table()
    idx={(r['panel'],r['name'],int(r['q']),r['method']):r for r in from_csv('results/ledger.csv')}
    for p,n,f,m,rows,qs in inputs:
        raw=wire(rows);tree,k=build(raw,m);s=repack(tree,k);need(verify(tree,s,m,rows),'slot 2')
        for q in qs:
            a=idx[p,n,q,'P'];x=idx[p,n,q,'X']
            need(a['raw']==digest(raw) and a['tree']==digest(tree),'identity')
            z=reader(rom,s,m,q);audit(z,referee.reference(rows,q))
            words=' '.join('%04x'%i for i in z['words'])
            need((z['status']=='YES')==bool(a['words']) and words==(x if k<=31 and x['words'] else a)['words'],'coverage')
            if k<=31:
                need(z['trace'][0]['cost']==int(x['cost'])-257+k+1,'fine cost')
            else:need(z['credits']==int(a['cost'])+1,'moment cost')
            rowsout.append(dict(panel=p,name=n,q=q,raw=digest(raw),keys=k,tree=digest(s),action=z['reason'],
                words=words,upper=z['trace'][-1]['upper'],credits=z['credits'],visits=len(z['visits']),
                gates=len(z['trace']),div=z['units']['FloorDiv'],P_delta=int(a['cost'])-z['credits'],changed=int(words!=a['words'])))
    for m in (6,7):
        for k in (1,30,31,32,33,257,-1):
            rows=witness() if k==-1 else [(i%k-128,1,-1,-128,128) for i in range(2048)]
            tree,c=build(wire(rows),m);s=repack(tree,c);need(verify(tree,s,m,rows),'threshold')
            for q in (-16,1,16):
                z=reader(rom,s,m,q);audit(z,referee.reference(rows,q))
                need((z['trace'][0]['action']=='sparse')==(c<=31),'dispatch')
                if k==-1 and q==1:need(z['reason']=='hold' and z['visits']==[1,2],'negative')
    return rowsout
if __name__=='__main__':save(Path(sys.argv[1]),run())
