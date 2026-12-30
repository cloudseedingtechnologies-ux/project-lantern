"""Causal queue, external page reader and bounded logical storage. One server, open before t=0."""
from pathlib import Path
import sys
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from archive33 import *
from collections import OrderedDict,Counter
from math import ceil
import csv,io
D=2048
LIMIT=10624
MODES=('direct','w16','w64','w256','t16','t64','t256','trim64')
POL=('decoded','packed','second','slot')
def traces(seed):
    def perm(tag,n):
        return sorted(range(n),key=lambda i:H(seed+tag+i.to_bytes(2,'big')))
    rnd=perm(b'uniform',N)
    pages=perm(b'pages',512)
    def draw(key,n):return [H(seed+key+i.to_bytes(2,'big'))for i in range(n)]
    n=4096;h=draw(b'hot',n);ticks=draw(b'arrivals',n)
    # A random set of eight hot pages changes at the halfway mark.
    def hot(i):
        return (pages[(i//2048)*8+h[i][0]%8]*32+(h[i][1]%32)) if h[i][2]<192 else rnd[i]
    tr=[('ordered',list(range(n))),('uniform',rnd[:n]),
        ('rotating',[hot(i)for i in range(n)]),
        ('striped',[32*pages[(i//256)*32+(i%32)]+(i//32)%8 for i in range(n)]),
        ('stalls',[hot(i) for i in range(n)]),('overload',rnd[n:2*n])]
    for name,seq in tr:
        t=0;events=[]
        for i,j in enumerate(seq):
            if i:
                t+= (2+ticks[i][1]%6 if name=='overload' else 18+ticks[i][1]%21)
                if name=='stalls' and i%29==0:t+=15000
            events.append((t,j))
        yield name,events
def batches(events,mode):
    # Timers fire without a new request. Source emits an explicit end.
    w=0 if mode in ('direct','trim64') else int(mode[1:])
    q=[]
    for t,i in events:
        if mode.startswith('t') and q:
            timeout=q[0][0]+D-1-16*len(q)
            if t>=timeout or t+1+16*(len(q)+1)>q[0][0]+D:
                yield min(t,timeout),q
                q=[]
        q.append((t,i))
        if len(q)>w:yield t,q;q=[]
    if q:yield q[-1][0],q

def chunks(n):return (8+n+15)//16
class Cache:
    def __init__(self,packet,expected,s,p,policy,mode):
        root,rawid=expected
        need(packet[:72]==struct.pack('>4sBBH32s32s',b'EE33',1,p,64,rawid,s) and H(packet[:TOP])==root,'top')
        self.wire=packet
        self.map=OrderedDict()
        self.policy=policy;self.c=Counter()
        self.cap=0 if mode=='direct' else int(mode[4:]if mode=='trim64' else mode[1:])
        queue=0 if not self.cap else 8*(self.cap+1)+128
        # Top + working scratch + u16 head table + 2x512-bit history + queue
        fixed=TOP+1024+1152+128+queue
        self.used=0;self.cells=(LIMIT-fixed)//18
        self.c.update(reserved=fixed+18*self.cells,queue=queue,cells=self.cells)
        self.epoch=-1;self.bits=0;self.oldbits=0;self.count=0
        self.cost=0
    def take(self,key):
        t=self.map.get(key)
        if t is not None:
            self.map.move_to_end(key)
            self.c['directory_hits' if key>=512 else 'page_hits']+=1
        return t
    def insert(self,key,buf):
        n=chunks(len(buf));need(n<=self.cells,'capacity')
        while self.used+n>self.cells:
            _,b=self.map.popitem(last=False);self.used-=chunks(len(b));self.c['evictions']+=1
        self.used+=n;self.c['peak_cells']=max(self.c['peak_cells'],self.used)
        self.map[key]=buf;self.c['retained_writes']+=len(buf)
    def read(self,pos,n,digest,k):
        buf=self.wire[pos:pos+n]
        need(len(buf)==n and H(buf)==digest,'body identity')
        self.c[k+'_reads']+=1;self.c[k+'_bytes']+=n;self.cost+=3+(n+63)//64
        return buf
    def directory(self,g):
        off=72+36*g
        stop,root=struct.unpack_from('>I32s',self.wire,off)
        start=struct.unpack_from('>I',self.wire,off-36)[0]if g else 0
        need(start+LEAF<stop and TOP+stop<=len(self.wire),'bounds')
        d=self.take(512+g)
        if d is None:
            d=self.read(TOP+start,LEAF,root,'directory')
            need(LEAF+struct.unpack_from('>H',d,238)[0]==stop-start,'leaf end')
            # slot uses an on-demand leaf, with subsequent promotion of the group.
            if self.policy!='slot' or self.reused:self.insert(512+g,d)
        return TOP+start+LEAF,d
    def page(self,j,last):
        # Count distinct page probes, including hits. The order is fixed by the batch.
        if self.count%256==0:self.oldbits,self.bits=self.bits,0
        bit=1<<j
        self.reused=bool((self.oldbits|self.bits)&bit)
        self.bits|=bit;self.count+=1
        t=self.take(j)
        if t is not None:
            self.c['hit_payload']+=len(t)
            return (t if self.policy=='decoded' else decode(t)),last
        g,ix=divmod(j,8)
        if not last or last[0]!=g:last=(g,*self.directory(g))
        start,d=last[1:]
        end,digest=struct.unpack_from('>H32s',d,34*ix)
        left=struct.unpack_from('>H',d,34*(ix-1))[0]if ix else 0
        need(53<=end-left<=224,'length')
        admit=self.policy in ('packed','decoded') or self.reused
        if admit and self.policy=='slot':
            # Stage the expected digest in the slot. Fill it only after verification.
            # A failed load aborts the entire query session.
            self.insert(j,digest+bytes(end-left-32))
            self.c['retained_writes']-=end-left-32
            digest=self.map[j][:32]
        body=self.read(start+left,end-left,digest,'page')
        rows=decode(body)
        if admit:
            if self.policy=='slot':
                self.map[j]=body;self.c['retained_writes']+=len(body)
            else:self.insert(j,rows if self.policy=='decoded' else body)
        else:self.c['bypass']+=1
        return rows,last

def simulate(packet,expected,s,p,policy,mode,events,return_sink=False):
    a=Cache(packet,expected,s,p,policy,mode)
    c=a.c;wait=[];lat=[];back=[];sink=bytearray();busy=0
    for at,batch in batches(events,mode):
        n=len(batch)
        need(n<=a.cap+1,'window')
        # A logical 8-byte slot holds the address and chain link then the 6-byte answer.
        # At most 64 group chains. Page order within a group is ascending.
        by={}
        for off,(_,x) in enumerate(batch):by.setdefault(x//32,[]).append((off,6*(x%32)))
        ans=bytearray(6*n);a.cost=n+1;last=None
        for j in sorted(by):
            r,last=a.page(j,last)
            for k,z in by[j]:ans[6*k:6*k+6]=r[z:z+6]
        need(a.cost<=16*n+1,'service envelope')
        if mode.startswith('t'):need(at+16*n+1<=batch[0][0]+D,'deadline')
        sink+=ans
        start=max(busy,at);busy=start+a.cost
        c['batches']+=1;c['max_batch']=max(n,c['max_batch'])
        c['service']+=a.cost
        c['probes']+=len(by)
        for t,i in batch:
            wait.append(at-t);back.append(start-at);lat.append(busy-t)
    need(c['probes']==c['page_reads']+c['page_hits'] and len(sink)==6*len(events),'counts')
    def pct(x):return sorted(x)[(99*len(x)-1)//100]
    c.update(rows=len(events),output=len(sink),opening=TOP+32,external=TOP+32+c['directory_bytes']+c['page_bytes'],
        hashes=1+c['directory_reads']+c['page_reads'],worst_wait=max(wait),p99_wait=pct(wait),
        worst_finish=max(lat),p99_finish=pct(lat),max_backlog=max(back),sum_latency=sum(lat),
        late=sum(x>D for x in lat),dispatch_late=sum(x>D for x in wait),
        unique_pages=len(set(x//32 for t,x in events)))
    need(c['reserved']<=LIMIT and c['peak_cells']<=a.cells,'logical')
    return c,bytes(sink)
def table(rows):
    io1=io.StringIO();w=csv.DictWriter(io1,list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows);return io1.getvalue().encode()
def main():
    s=inputs();raw=(R/'data/rows.bin').read_bytes()
    roots=json.loads((R/'data/roots.json').read_bytes());u=H(raw)
    out=[];keys=set()
    for name,events in traces(s):
        want=b''.join(raw[i*6:i*6+6]for t,i in events)
        for p in (0,)+W:
            tag='b'+str(p);file=(R/('data/'+tag+'.bin')).read_bytes()
            for pol in POL:
                for mode in MODES:
                    c,v=simulate(file,(bytes.fromhex(roots[tag]),u),s,p,pol,mode,events)
                    need(want==v,'fields')
                    row=dict(trace=name,width=p,policy=pol,window=mode,digest=H(v).hex())
                    out.append((row,c));keys.update(c)
        print('checked',name,len(out),flush=True)
    store('service.csv',table([dict(**a,**{k:z[k] for k in sorted(keys)})for a,z in out]))
if __name__=='__main__':main()
