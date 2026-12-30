"""EE35. Online policies only receive (original arrival, logical address).
The external scorer joins trace identities and truth after each run."""
from pathlib import Path
import collections as co,struct,sys,runpy,hashlib,csv,json,io,time
R=Path(__file__).resolve().parent
C=runpy.run_path(str(R/'compact/replay.py'))
import word60 as W,lanecode as L
from cache32 import Q
from collections import Counter
H=lambda b:hashlib.sha256(b).digest()
def need(t,m):
    if not t:raise ValueError(m)
D=2048
LIMIT=10624
def table(seq):
    f=io.StringIO();w=csv.DictWriter(f,fieldnames=list(seq[0]),lineterminator='\n')
    w.writeheader();w.writerows(seq);return f.getvalue().encode()
def emit(name,b):
    u=R/'results'/name
    if '--record'in sys.argv:
        with u.open('xb')as h:h.write(b)
    need(u.read_bytes()==b,name)
def slots(panel):
    src=R/('parent/paired' if panel=='dev' else 'fresh/'+panel)
    g,t=C['source'](src)
    # Freezing the query domain also binds the meaning of each ordinal address.
    refs=[W._slot(v,w)for grid in t for v,w in grid]
    rows=list(csv.DictReader((R/'targets'/('targets.csv'if panel=='dev'else panel+'.csv')).read_text().splitlines()))
    groups={}
    for r in rows:
        x=int(r['addr']);a=groups.setdefault(r['trace'],[])
        need(int(r['index'])==len(a) and int(r['word'])==refs[x] and W._read(refs[x])[0]==r['verdict'],'reference')
        a.append(r)
    need(len(groups)==4 and all(len(k)==3072 for k in groups.values()),'size')
    return g,src,groups
def bill(k):return 3+(k+63)//64
def compact(panel,gen):
    inf=json.loads((R/'compact/results.json').read_bytes())[panel]
    data=(R/'compact'/(panel+'.bin')).read_bytes()
    pin=bytes.fromhex(inf['sha256'])
    need(gen.hex()==inf['generation'],'generation')
    return C['bind'](data,gen,pin),pin
def resident(store,gen,ev,mode):
    # One 4-byte pending slot (address + low 16-bit timestamp), one 8-byte output.
    # Reference instrumentation copies sequence IDs to the external recorder only.
    data,pin=store
    B=32;capacity=160
    total=len(data)+64+1024+128+4*capacity+8*B
    need(total<=LIMIT,'resident memory')
    data=C['bind'](data,gen,pin)
    c=Counter(reserved=total,open_bytes=len(data)+64,bytes=len(data)+64,hashes=1,hash_input=len(data))
    fifo=co.deque();sink={};burst=0
    opening=0 if mode=='warm' else bill(c['open_bytes'])
    rehash=mode in ('batch','hash64')
    c['startup']=opening;free=opening
    fee=dict(one=1,two=2,three=3).get(mode,0)
    def step(now,close=False):
        nonlocal free
        # No future arrivals. A timeout and any previous finish are real events.
        while fifo:
            at=fifo[0][1]+1+128
            if len(fifo)>=B:at=min(at,fifo[B-1][1]+1)
            if close:at=min(at,now)
            start=max(free,at)
            if not close and start>now:return
            n=min(B,len(fifo))
            cost=1+(2+fee)*n
            if rehash:
                C['bind'](data,gen,pin)
                c['hashes']+=1;c['hash_input']+=len(data)
                if mode=='hash64':cost+=(len(data)+63)//64
            free=start+cost
            c['service']+=cost;c['batches']+=1
            c['batchpeak']=max(c['batchpeak'],n)
            for _ in range(n):
                i,t,x=fifo.popleft()
                need(t+1<=start and start-t<65536,'stamp')
                v,(hd,ds,loads)=C['get'](data,x)
                c['heads']+=hd;c['residuals']+=ds;c['loads']+=loads;c['probes']+=1
                # Late results are charged but must not be issued.
                sink[i]=(start,free,0 if free<=t+D else 2,W._slot(*v))
    for i,(t,x) in enumerate(ev):
        ready=t+1
        step(ready-1)
        if len(fifo)>=capacity:
            sink[i]=(ready,ready,1,0)
        else:
            fifo.append((i,t,x))
            c['qpeak']=max(c['qpeak'],len(fifo))
        step(ready)
    step(ready,True)
    need(not fifo and free>=0,'drain')
    return c,sink
# EX35. Each 32-byte expected hash binds the ordered generation and slot.
# The trusted 96 x 34-byte table supplies expected hashes and the original end offsets.
def directory(src,gen):
    old=(src/'frames.bin').read_bytes();off=0;payload={};tops=[]
    origins=list(csv.DictReader((src/'costs.csv').read_text().splitlines()))
    for i,r in enumerate(origins):
        n=int.from_bytes(old[off:off+2],'little');off+=2
        x=old[off:off+n-32];h=old[off+n-32:off+n];off+=n
        tag=H(b'EE34-SCALAR'+b'DuetLocal'+bytes.fromhex(r['raw'])+bytes.fromhex(r['packet']))
        L.parse(tag,x,h)
        # Carry the separate decision mask and zero-pad nothing.
        payload[i]=bytes([x[3]])+x[40:]
    need(off==len(old) and len(payload)==96,'member count')
    wire=bytearray()
    for i,x in payload.items():
        wire+=x
        tops.append(struct.pack('>H32s',len(wire),H(b'EX35'+gen+bytes([i])+x)))
    return b''.join(tops),bytes(wire)
def external(storage,gen,ev,mode):
    top,wire=storage
    # Two 65-slot queues, 96 2-byte group heads, controls, 96 2-byte residency
    # pointers and trusted root/generation. 1024 B working buffers.
    fixed=len(top)+64+1024+2*65*8+192+128+192
    need(len(top)==3264,'manifest')
    def end(i):return 0 if i<0 else int.from_bytes(top[34*i:34*i+2],'big')
    def length(i):return end(i)-end(i-1)
    rank=sorted(range(96),key=lambda i:(length(i),i))
    local={};c=Counter(reserved=fixed,open_bytes=len(top)+64,hashes=1,hash_input=len(top))
    def check(i,x):
        b=b'EX35'+gen+bytes([i])+x
        need(H(b)==top[34*i+2:34*i+34],'frame')
        c['hashes']+=1;c['hash_input']+=len(b)
    for i in rank:
        if c['reserved']+length(i)>LIMIT:break
        v=wire[end(i-1):end(i)]
        check(i,v);local[i]=v
        c['reserved']+=len(v);c['open_bytes']+=len(v)
    c['resident']=len(local);c['bytes']=c['open_bytes']
    free=0 if mode=='warm' else bill(len(top)+64)+sum(bill(len(v))for v in local.values())
    c['startup']=free
    sink={};q=[];pg=set();fire=0
    def launch(start):
        nonlocal free,q,pg
        cost=1+2*len(q)
        c['batches']+=1;c['batchpeak']=max(c['batchpeak'],len(q))
        # Output slots reused in place. Process one external frame at a time.
        tmp={}
        for j in sorted(pg):
            if j in local:
                v=local[j];c['loads']+=len(v)
            else:
                v=wire[end(j-1):end(j)];cost+=bill(len(v))
                c['bytes']+=len(v);c['reads']+=1
            check(j,v);c['probes']+=1
            # Adapt the old parser after independent digest and position verification.
            tag=bytes(32);x=b'E34'+v[:1]+bytes([1,0,0,0])+tag+v[1:]
            data=L.parse(tag,x,H(x))
            c['hashes']+=2;c['hash_input']+=len(x)*2
            for i,t,y in q:
                if y//32==j:tmp[i]=W._slot(*data[y%32])
        need(start>=free and cost<=1+2*len(q)+7*len(pg),'external reserve')
        free=start+cost;c['service']+=cost
        for i,t,y in q:
            need(free<=t+D,'external late')
            sink[i]=(start,free,0,tmp[i])
        q=[];pg=set()
    for i,(t,x) in enumerate(ev):
        now=t+1
        if q and fire<=now:launch(fire)
        while True:
            p=pg|{x//32}
            seal=(q[0][1]if q else t)+D-(1+2*(len(q)+1)+7*len(p))
            if len(q)<65 and max(now,free)<=seal:
                q.append((i,t,x));pg=p
                c['qpeak']=max(c['qpeak'],len(q))
                fire=max(now,free) if len(q)==65 else seal
                if fire<=now:launch(fire)
                break
            if q and free<=now:launch(now);continue
            sink[i]=(now,now,1,0)
            break
    if q:launch(max(free,now))
    return c,sink
def stats(ev,refs,c,sink):
    need(len(sink)==len(ev)==len(refs)==3072 and c['reserved']<=LIMIT,'outcomes')
    delay=[];incl=Counter();cost=Counter();clock=hashlib.sha256();ledger=bytearray();end=0
    for i,(t,x)in enumerate(ev):
        s,f,r,w=sink[i];end=max(end,f)
        v=refs[i]
        need(s>=t+1 and f>=s,'time')
        if r!=1:need(w==int(v['word']),'word')
        need((r!=2 or f-t>D)and(r!=0 or f-t<=D),'absolute deadline')
        yes=v['verdict']=='YES'
        if r==0:
            c['YES' if yes else 'NO']+=1
            delay.append(f-t)
        else:c['capacity'if r==1 else 'late']+=1
        sets=[int(v['flat']),int(v['mixed']),int(v['flat'])|int(v['mixed']),int(v['push_union']),int(v['all_union'])]
        for tag,bit in zip(('flat','mixed','either','push','all'),sets):
            if yes:
                if bit:incl[tag+'_kept'if r==0 else tag+'_lost']+=1
                elif r==0:incl[tag+'_new']+=1
            elif bit and r:incl[tag+'_lost_no']+=1
            elif not bit and not r:incl[tag+'_new_no']+=1
        clock.update(struct.pack('>II',s,f))
        ledger+=struct.pack('>IHIIBQ',t,x,s,f,r,w)
    c.update(end=end,offered=len(ev),ingress=len(ev),output=8*len(delay),max_latency=max(delay,default=0),
        p99=sorted(delay)[(99*len(delay)-1)//100] if delay else 0)
    c.update(incl)
    need(c['YES']+c['NO']+c['capacity']+c['late']==3072,'balance')
    c['eligible']=int(c['all_lost']==c['all_lost_no']==0)
    return clock.hexdigest(),bytes(ledger)
def main():
    out=[];clk=[];fields=set('all_lost_no push_lost_no either_lost_no mixed_lost_no flat_lost_no all_lost push_lost either_lost mixed_lost flat_lost'.split())
    for panel in ('dev','new1','new2','new3'):
        gen,src,groups=slots(panel)
        a=compact(panel,gen);b=directory(src,gen)
        # Publication copies of external top are offline, expected trusted input.
        emit(panel+'.top',b[0])
        for name,refs in groups.items():
            ev=tuple((int(x['t']),int(x['addr']))for x in refs)
            need(all(ev[i][0]>=ev[i-1][0]+2 for i in range(1,len(ev))),'rate')
            for reader,setup,arm,modes in [(resident,a,'local',('warm','cold','batch','one','two','three','hash64')),
                                          (external,b,'external',('warm','cold'))]:
                for mode in modes:
                    t=time.process_time_ns()
                    c,sink=reader(setup,gen,ev,mode)
                    elapsed=time.process_time_ns()-t
                    clock,ledger=stats(ev,refs,c,sink)
                    key=dict(panel=panel,trace=name,reader=arm,mode=mode)
                    if arm=='local' and mode in ('cold','batch','warm'):
                        need(c['eligible'] and c['capacity']==c['late']==0,'protect')
                        if mode=='cold':emit(panel+'-'+name+'.bin',ledger)
                    out.append((dict(**key,clock=clock,sha256=H(ledger).hex()),c))
                    fields.update(c)
                    clk.append(dict(**key,process_ns=elapsed))
        print(panel,'checked',len(out),flush=True)
    emit('service.csv',table([dict(**k,**{f:c[f]for f in sorted(fields)})for k,c in out]))
    if '--record'in sys.argv:emit('clocks.csv',table(clk))
    print('PASS',len(out))
if __name__=='__main__':main()
