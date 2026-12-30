"""Same historical reader policies priced against the three fresh challenge sets."""
from pathlib import Path
import sys,io,csv,json,hashlib,struct,itertools
from collections import Counter,OrderedDict
R=Path(__file__).resolve().parent
P=R.parent
sys.path.insert(0,str(R))
from replay import H,D,check,inputs,save,as_bytes,traces,Q,word
def table(k):return list(csv.DictReader((P/k).read_text().splitlines()))
def source(base):
    # Frozen paired/lanecode parser is used only for checking the original mixed packet.
    sys.path.insert(0,str(P/'parent'/'paired'))
    import lanecode
    streams=table(base+'/costs.csv')
    check(len(streams)==len({d['raw'] for d in streams})==len({d['name'] for d in streams})==96,'stream IDs')
    calls=table(base+'/calls.csv')
    truth={(a['name'],int(a['q'])):(a['result'],tuple(int(w,16) for w in a['words'].split())) for a in calls}
    check(len(truth)==len(calls)==3072,'call IDs')
    pack=(P/base/'frames.bin').read_bytes();i=0;order=[];keys=[]
    for sid,d in enumerate(streams):
        now=[truth[d['name'],q] for q in Q]
        tag=H(b'EE34-SCALAR'+b'DuetLocal'+bytes.fromhex(d['raw'])+bytes.fromhex(d['packet']))
        n=int.from_bytes(pack[i:i+2],'little');i+=2
        f=pack[i:i+n];i+=n
        check(len(f)==int(d['any'])==n and f[8:40]==tag and H(f[:-32])==f[-32:],'tag')
        check(lanecode.parse(tag,f[:-32],f[-32:])==now,'binding')
        keys.append(dict(sid=sid,name=d['name'],raw=d['raw'],packet=d['packet'],tag=tag.hex(),frame=f[-32:].hex()))
        order.extend((v,word(v,w)) for v,w in now)
    check(i==len(pack) and len(order)==3072 and sum(v=='YES' for v,_ in order)>0,'records')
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
    """Re-derive the old policy from the logical service price and return its full ledger digest."""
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
    record.update(ledger=h.hexdigest(),external=6336+prices['page_bytes'],probes=nprobe,
        page_reads=prices['page_reads'],paused=lag,end=max(ready,now),offered=len(ev),
        YES=n['YES'],IMPOSSIBLE=n['IMPOSSIBLE'],original_YES=n['original_YES'],
        original_IMPOSSIBLE=n['original_IMPOSSIBLE'],declined=len(ev)-n['YES']-n['IMPOSSIBLE'])
    return mask
def one(panel,base,seed,ledger):
    streams,truth,keys=source(base)
    tracebook=dict(traces(seed))
    data=[];results={};policy_order=[]
    for name,ev in tracebook.items():
        offered=H(b''.join(struct.pack('>IH',*a) for a in ev)).hex()
        masks={}
        for params in itertools.product(('flat','uniform','dyad','any'),('work','latest','adapt'),('always','reuse'),('push','pace')):
            rec=dict(zip(('trace','style','method','policy','flow'),(name,*params)));style=params[0]
            sizes=[int(s[style])-32 for s in streams]
            rec['input']=offered;rec['archive']=sum(sizes)+6336
            masks[params]=former(rec,ev,truth,sizes)
            ledger.append(dict(panel=panel,**rec))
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
    if panel=='parent':
        check((R/'targets.csv').read_bytes()==values,'legacy targets')
        old=table('parent/bridge/costs.csv')
        key=lambda r: tuple(r[k] for k in ('style','trace','method','policy','flow'))
        check(len(set(map(key,old)))==len(set(map(key,ledger)))==192,'schedules')
        for row,last in zip(sorted(ledger,key=key),sorted(old,key=key),strict=True):
            for k,x in row.items():
                if k!='panel':check(str(x)==last[k],(k,x,last[k]))
        return
    save(panel+'.csv',values)
    print(panel,H(values).hex(),{k:v['new_over_all']for k,v in results.items()},flush=True)
    return dict(target_sha256=H(values).hex(),threads=results)
def main():
    check(H((R/'replay.py').read_bytes()).hex()=='bb7cd3424cc12edb37e243239aea6205064bceb33532c2cdaf1e736a0ac8acd5','legacy')
    one('parent','parent/paired',inputs(),[])
    schedule=(P/'schedules.json').read_bytes()
    check(H(schedule).hex()=='2c0d4d9addf714d52a61e5d0c7d326259d647c69454d4508e14428cf6323976e','schedule')
    index=json.loads(schedule)
    draw=(P/'fresh/draw.json').read_bytes()
    check(H(draw).hex()=='9673dd5e8c8e2026e8d35ead2eb33482f56db868ddcbdec90904107396a94714','fresh draw')
    check(H((P/'fresh/freeze.json').read_bytes()).hex()==json.loads(draw)['freeze'],'new manifest')
    catalog=json.loads((P/'fresh/summary.json').read_bytes())['catalog']
    check([t['panel']for t in catalog]==['new1','new2','new3'],'fresh order')
    results={};ledger=[]
    for t in catalog:
        name=t['panel'];base='fresh/'+name
        for k,h in t['sha256'].items():check(H((P/base/k).read_bytes()).hex()==h,k)
        results[name]=one(name,base,bytes.fromhex(index[name]),ledger)
    save('new-bridges.csv',as_bytes(ledger))
    save('new-summary.json',(json.dumps(results,sort_keys=True,indent=2)+'\n').encode())
    print('PASS 192 parent and',len(ledger),'new schedules')
if __name__=='__main__':main()
