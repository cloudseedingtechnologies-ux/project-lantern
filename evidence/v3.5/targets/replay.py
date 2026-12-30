"""Independent extraction of the original-clock v3.4 bridge successes.
No imports from the v3.4 scheduler or from the v3.5 candidate.
"""
import sys,io,csv,json,struct,hashlib,itertools
from pathlib import Path
from collections import Counter,OrderedDict
R=Path(__file__).resolve().parent
P=R.parent/'parent'
H=lambda x:hashlib.sha256(x).digest()
Q=tuple(q for q in range(-16,17) if q)
D=2048
def check(ok,msg):
    if not ok:raise ValueError(msg)
def table(name):
    return list(csv.DictReader((P/name).read_text().splitlines()))
def as_bytes(rows):
    f=io.StringIO();w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    return f.getvalue().encode()
def save(name,b):
    p=R/name
    if sys.argv[1:]==['--record']:
        with p.open('xb') as f:f.write(b)
    check(p.read_bytes()==b,name)
def inputs():
    pins={'bridge/draw.json':'4ad8a10fc1ef5fa362f8316731668235dc2826c70266c29a2a58006b868e3d27',
          'bridge/costs.csv':'8659188a21a4428c12bd247bef9b6f366c7a9dfdbc991451cefe13edb2af08b4',
          'bridge/freeze.json':'faea377ad63a590c9bf6ce405eafc213ee4587577baa204a982e5eec568cb37b'}
    for k,h in pins.items():check(H((P/k).read_bytes()).hex()==h,k)
    z=json.loads((P/'bridge/draw.json').read_bytes())
    check(z['freeze']==pins['bridge/freeze.json'],'freeze')
    old=json.loads((P/'bridge/freeze.json').read_bytes())
    for k,h in old.items():
        if k.startswith('paired/'):check(H((P/k).read_bytes()).hex()==h,k)
    return bytes.fromhex(z['seed'])
def word(label,w):
    check(label in ('YES','IMPOSSIBLE') and len(w)==4,'verdict')
    no=label=='IMPOSSIBLE'
    v=16383 if no else 0
    for j,y in enumerate(w):
        check(0<=y<65536 and (y&32767)<=(10 if no else 16256),'domain')
        sign=y//32768
        code=(y%32768)+sign*(16 if no else 16384)
        v+=code<<(15+5*j if no else 15*j)
    check(0<=v<1<<60,'width')
    return v
def source():
    # Frozen paired/lanecode parser is used only for checking the original mixed packet.
    sys.path.insert(0,str(P/'paired'))
    import lanecode
    streams=table('paired/costs.csv')
    check(len(streams)==len({d['raw'] for d in streams})==len({d['name'] for d in streams})==96,'stream IDs')
    calls=table('paired/calls.csv')
    truth={(a['name'],int(a['q'])):(a['result'],tuple(int(w,16) for w in a['words'].split())) for a in calls}
    check(len(truth)==len(calls)==3072,'call IDs')
    pack=(P/'paired/frames.bin').read_bytes();i=0;order=[];keys=[]
    for sid,d in enumerate(streams):
        now=[truth[d['name'],q] for q in Q]
        tag=H(b'EE34-SCALAR'+b'DuetLocal'+bytes.fromhex(d['raw'])+bytes.fromhex(d['packet']))
        n=int.from_bytes(pack[i:i+2],'little');i+=2
        f=pack[i:i+n];i+=n
        check(len(f)==int(d['any'])==n and f[8:40]==tag and H(f[:-32])==f[-32:],'tag')
        check(lanecode.parse(tag,f[:-32],f[-32:])==now,'binding')
        keys.append(dict(sid=sid,name=d['name'],raw=d['raw'],packet=d['packet'],tag=tag.hex(),frame=f[-32:].hex()))
        order.extend((v,word(v,w)) for v,w in now)
    check(i==len(pack) and len(order)==3072 and sum(v=='YES' for v,_ in order)==3036,'records')
    return streams,order,keys
def traces(seed):
    ranked=sorted((H(seed+struct.pack('>H',i)),i) for i in range(3072))
    for kind in ('regular','fast','flood','hot'):
        t=0;ev=[]
        for j,(_,x) in enumerate(ranked):
            b=H(seed+b't'+struct.pack('>H',j))
            if j:
                t+=2 if kind=='flood' else 18+b[3]%21 if kind=='regular' else 2+b[3]%5
            if kind=='hot' and b[0]<192:x=256*(j//1536)+32*(b[1]%8)+b[2]%32
            ev.append((t,x))
        yield kind,ev

def former(record,ev,truth,sz):
    """Re-derive the old policy from the logical service price, then check its full ledger."""
    rule=record['method'];pace=record['flow']=='pace';reuse=record['policy']=='reuse'
    index=OrderedDict();epoch=set();previous=set();nprobe=0;occupied=0
    prices=Counter()
    def price(p):
        nonlocal epoch,previous,nprobe,occupied
        if nprobe%64==0:epoch,previous=set(),epoch
        promote=not reuse or p in previous or p in epoch
        epoch.add(p);nprobe+=1
        if p in index:
            index.move_to_end(p);return 0
        amount=sz[p];prices['page_bytes']+=amount;prices['page_reads']+=1
        if promote:
            cells=(amount+23)//16
            while occupied+cells>93:
                old=index.popitem(last=False)
                occupied-=old[1]
            index[p]=cells;occupied+=cells
        return 3+(amount+63)//64
    lag=0;ready=0;due=None;pending=[];pages=set();logs=[None]*len(ev)
    def close(start):
        nonlocal ready,due
        check(ready<=start and pending and len(pending)<=65,'dispatch')
        ready=start+1+2*len(pending)+sum(price(p) for p in sorted(pages))
        for k,a,u in pending:
            check(ready-a<=D and u<=start,'late')
            logs[k]=a,u,start,ready,0
        due=None;pending.clear();pages.clear()
    for k,(original,x) in enumerate(ev):
        first=original+lag;now=first+1;p=x//32
        while True:
            if due is not None and due<=now:close(due)
            n=1+len(pending);when=pending[0][1] if pending else first
            distinct=len(pages)+(p not in pages)
            limit=when+D-(1+2*n+8*distinct)
            if n<=65 and max(now,ready)<=limit:
                pending.append((k,first,now));pages.add(p)
                if rule=='adapt':
                    if n==1 or now-when>10*(n-1)+1:limit=min(limit,when+384)
                    if n>=12 and 2*distinct<=n:limit=now
                if rule=='work' or n==65:limit=now
                due=max(now,ready,limit)
                if due<=now:close(now)
                break
            if pending and ready<=now:
                close(now);continue
            if pace and now==first+1 and ready>now:
                lag+=ready+1-now;now=ready+1
                if pending:close(ready)
                continue
            logs[k]=first,now,now,now,1 if n>65 else 2
            break
    if pending:close(max(ready,now))
    h=hashlib.sha256();mask=set();n=Counter()
    for k,((orig,x),(a,u,s,f,r))in enumerate(zip(ev,logs,strict=True)):
        label,val=truth[x]
        if not r:
            n[label]+=1
            if f<=orig+D:mask.add(k);n['original_'+label]+=1
        h.update(struct.pack('>IIHIIIB',orig,a,x,u,s,f,r)+(0 if r else val).to_bytes(8,'little'))
    check(h.hexdigest()==record['ledger'],('ledger',record['trace'],rule,record['style'],record['flow'],record['policy']))
    for k in ('YES','IMPOSSIBLE','original_YES','original_IMPOSSIBLE'):
        check(n[k]==int(record[k]),k)
    check(nprobe==int(record['probes']) and lag==int(record['paused']) and prices['page_bytes']+6336==int(record['external']) and prices['page_reads']==int(record['page_reads']),'prices')
    return mask
def main():
    seed=inputs();streams,truth,keys=source();prior=table('bridge/costs.csv')
    tracebook=dict(traces(seed));tags=('trace','style','method','policy','flow')
    old={tuple(e[x] for x in tags):e for e in prior}
    check(len(old)==len(prior)==192,'policies')
    data=[];results={};policy_order=[]
    for name,ev in tracebook.items():
        offered=H(b''.join(struct.pack('>IH',*a) for a in ev)).hex()
        masks={}
        for params in itertools.product(('flat','uniform','dyad','any'),('work','latest','adapt'),('always','reuse'),('push','pace')):
            rec=old[(name,*params)];style=params[0]
            sizes=[int(s[style])-32 for s in streams]
            check(rec['input']==offered and int(rec['archive'])==6336+sum(sizes),'binding')
            masks[params]=former(rec,ev,truth,sizes)
            if name=='regular':policy_order.append('/'.join(params))
        a=masks['flat','latest','reuse','push'];b=masks['any','latest','reuse','push']
        p=set.union(*(m for k,m in masks.items() if k[-1]=='push'))
        u=set.union(*masks.values())
        yes={i for i,(t,x)in enumerate(ev) if truth[x][0]=='YES'}
        def count(mask):return dict(YES=len(mask&yes),IMPOSSIBLE=len(mask-yes))
        v={'ceiling':set(range(len(ev))),'flat':a,'mixed':b,'both':a&b,'either':a|b,'push_union':p,'all_union':u,'new_over_all':set(range(len(ev)))-u}
        results[name]={k:count(s)for k,s in v.items()}
        for i,(t,x)in enumerate(ev):
            label,val=truth[x]
            data.append(dict(trace=name,index=i,t=t,addr=x,verdict=label,word=val,flat=int(i in a),mixed=int(i in b),push_union=int(i in p),all_union=int(i in u)))
    values=as_bytes(data)
    save('sources.csv',as_bytes(keys))
    save('targets.csv',values)
    save('summary.json',(json.dumps(dict(target_sha256=H(values).hex(),threads=results,policies=policy_order),sort_keys=True,indent=2)+'\n').encode())
    print('PASS 192 parent schedules',H(values).hex())
    for t,z in results.items():print(t,[(k,m['YES'],m['IMPOSSIBLE'])for k,m in z.items()])
if __name__=='__main__':main()
