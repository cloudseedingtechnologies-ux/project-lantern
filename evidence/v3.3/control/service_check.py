"""External accounting, including the upstream queue. Traces are shared inputs."""
from pathlib import Path
import sys, csv, json, hashlib, runpy, io
from bisect import bisect_left
from collections import Counter
R=Path(__file__).resolve().parent
P=R.parent
sys.path.insert(0,str(R))
from verify import records,opt,TOP,LEAF
from fields import check,digest,WIDTHS
def batches(ts,pg,policy):
    depth=int(''.join(x for x in policy if x.isdigit()) or 0)
    n=1 if policy in ('direct','trim64') else depth+1
    guard=policy in ('t16','t64','t256')
    groups=[];wait=[];i=0;pos=0;seen={}
    while i<len(ts):
        end=min(i+n,len(ts))
        if guard:
            first=ts[i]+2048
            # Longest prefix admissible at the time each fresh row arrives.
            for j in range(i+1,end):
                if ts[j]+16*(j-i+1)+1>first:
                    end=j;break
        fire=ts[end-1]
        if guard and end<len(ts) and end-i<n:
            fire=min(ts[end],first-(16*(end-i)+1))
        if guard:check(fire+(16*(end-i)+1)<=first,'deadline reserve')
        probes=[]
        for v in sorted(set(pg[i:end])):
            probes.append((v,seen.get(v,-2)>=pos//256-1))
            seen[v]=pos//256;pos+=1
        groups.append((i,end,fire,probes))
        wait.extend(fire-r for r in ts[i:end]);i=end
    wait.sort()
    queue=0 if depth==0 else 128+8*(depth+1)
    return n,groups,wait,queue
def audit(ts,pg,window,sizes,pol):
    n,batch,wait,queue=window
    pool=(10624-2376-2304-queue)//18
    state={};free=pool
    c=Counter()
    def put(k,l):
        nonlocal free
        cells=(l+23)//16
        while free<cells:
            first=next(iter(state));free+=(state.pop(first)+23)//16;c['evictions']+=1
        free-=cells;state[k]=l
        if pool-free>c['peak_cells']:c['peak_cells']=pool-free
        c['retained_writes']+=l
    finish=0;lat=[];peak=0;upstream=0;outside=0;dispatch=0
    for i,end,fire,probes in batch:
        paid=end-i+1
        leaf=None
        for key,reused in probes:
            if key in state:
                state[key]=state.pop(key);c['page_hits']+=1
                c['hit_payload']+=state[key]
                continue
            g=key//8-64
            if leaf!=g:
                leaf=g
                if g in state:state[g]=state.pop(g);c['directory_hits']+=1
                else:
                    c['directory_reads']+=1;paid+=8
                    if pol!='slot' or reused:put(g,272)
            l=sizes[key]
            c['page_reads']+=1;c['page_bytes']+=l
            paid+=3+(l+63)//64
            if pol in ('decoded','packed') or reused:
                put(key,192 if pol=='decoded' else l)
                if pol=='slot':c['retained_writes']+=32
            else:c['bypass']+=1
        check(paid<=16*(end-i)+1,'charge')
        begin=max(finish,fire);finish=begin+paid
        c['service']+=paid
        c['max_backlog']=max(c['max_backlog'],begin-fire)
        lat.extend(finish-v for v in ts[i:end])
        before=bisect_left(ts,finish)
        peak=max(peak,before-i)
        upstream=max(upstream,max(0,before-i-n))
        outside=max(outside,before-end)
        dispatch=max(dispatch,max(0,bisect_left(ts,begin)-i-n))
    lat.sort()
    c.update(queue=queue,cells=pool,reserved=10624-(10624-2376-2304-queue)%18,
        rows=len(ts),opening=2408,output=len(ts)*6,batches=len(batch),
        directory_bytes=272*c['directory_reads'],unique_pages=len(set(pg)),
        probes=sum(len(t[-1]) for t in batch),hashes=1+c['page_reads']+c['directory_reads'],
        max_batch=max(e-i for i,e,_,_ in batch),worst_finish=lat[-1],worst_wait=wait[-1],
        sum_latency=sum(lat),late=sum(v>2048 for v in lat),dispatch_late=sum(v>2048 for v in wait),
        p99_finish=lat[-41],p99_wait=wait[-41])
    c['external']=c['opening']+c['page_bytes']+c['directory_bytes']
    return c,(peak,n,upstream,outside,dispatch)
def main():
    src=runpy.run_path(str(P/'service.py'))
    seed=bytes.fromhex(json.loads((P/'draw.json').read_bytes())['seed'])
    raw=(P/'data/rows.bin').read_bytes()
    ref={}
    for name,arr in src['traces'](seed):
        ts=[t for t,k in arr];pg=[k//32 for t,k in arr]
        ref[name]=ts,pg,digest(b''.join(raw[6*k:6*k+6]for t,k in arr)).hex()
    _,prices=records(raw)
    sizes={b:[z[b or opt(z)][0] for z in prices] for b in (0,)+WIDTHS}
    cache={};seen=set();out=io.StringIO()
    write=csv.writer(out,lineterminator='\n').writerow
    write('trace width policy window peak_unfinished capacity excess outside_active before_dispatch_excess'.split())
    for r in csv.DictReader((P/'data/service.csv').read_text().splitlines()):
        nm,b,p,w,h=[r.pop(k)for k in 'trace width policy window digest'.split()]
        ts,pg,expected=ref[nm]
        check(h==expected and (nm,b,p,w)not in seen,'binding');seen.add((nm,b,p,w))
        if (nm,w) not in cache:cache[nm,w]=batches(ts,pg,w)
        c,extra=audit(ts,pg,cache[nm,w],sizes[int(b)],p)
        for k,value in r.items():
            if c[k]!=int(value):raise ValueError((nm,b,p,w,k,value,c[k]))
        check(set(c)<=set(r),'columns')
        write([nm,b,p,w,*extra])
    check(len(seen)==1344,'grid')
    path=R/'upstream.csv';b=out.getvalue().encode()
    if '--record' in sys.argv:
        with path.open('xb')as f:f.write(b)
    check(path.read_bytes()==b,'upstream')
    print('service_check PASS',len(seen),'rows')
if __name__=='__main__':main()
