"""One-pass packed address service. The recorder alone sees per-offer identities and truth."""
import sys,struct,hashlib,time,runpy,csv
from pathlib import Path
from collections import deque
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from common import A,C,W,D,quick,H,need,loads,tab,source,read
from clock.verify import audit

# Timestamp per chunk, never per address. Only pending chunks need a stamp.
# Active addresses in streaming mode form the prefix of the same ring.
class Ring:
    def __init__(self,cap):
        self.buf=bytearray(3*cap//2);self.r=0;self.n=0;self.cap=cap
    def append(self,x):
        i=(self.r+self.n)%self.cap;a=3*(i//2)
        b=self.buf
        if i&1:
            b[a+1]=(b[a+1]&15)|((x&15)<<4);b[a+2]=x>>4
        else:
            b[a]=x&255;b[a+1]=(b[a+1]&240)|(x>>8)
        self.n+=1
    def at(self,j):
        i=(self.r+j)%self.cap;a=3*(i//2);b=self.buf
        return (b[a+1]>>4)+(b[a+2]<<4) if i&1 else b[a]+((b[a+1]&15)<<8)
    def pop(self,k):
        self.r=(self.r+k)%self.cap;self.n-=k

def online(ev,store,policy,fixed,per,post):
    """Push traffic, completion before equal admission before equal dispatch.
    Issue one word at a time for stream. A future commit epoch reserves the
    address until that epoch. post is a write-only event log. No truth/clock
    from the observer ever feeds capacity or dispatch."""
    b,g,pin=store
    C['bind'](b,g,pin)
    stream=policy!='batch64';eager=policy=='eager384'
    B,cap,wait=(384,704,0 if eager else 768)if stream else (64,384,128)
    ring=Ring(cap);stamps=deque();q=0
    mem=len(b)+64+1024+128+len(ring.buf)+4*((cap+B-1)//B)+(8 if stream else B*8)
    need(mem<=10624,'resident overflow')
    opening=free=3+(len(b)+127)//64
    peak=batches=work=hash_bill=0
    # Outside the storage model: recorder IDs in FIFO order, never used in policy.
    ids=deque()
    def retire(t):
        if ring.n>q:
            left=max(0,(free-t+per-1)//per)
            ring.pop(max(0,ring.n-q-left))
    def advance(limit,drain=False):
        nonlocal q,free,batches,work,hash_bill
        while q:
            launch=max(free,min(stamps[0]+wait,limit) if drain else stamps[0]+wait)
            if q>=B:launch=max(free,limit if not drain else free)
            if not drain and launch>limit:return
            if q>=B and free>0 and free<limit:
                # Normal calls with a full waiting batch are either at actual
                # last readiness or at the first service-free tick.
                raise ValueError('missed full event')
            retire(launch)
            need(ring.n==q,'active')
            n=min(q,B);q-=n;stamps.popleft()
            if fixed==5:
                C['bind'](b,g,pin);hash_bill+=1
            batches+=1;work+=fixed+per*n;free=launch+fixed+per*n
            for j in range(n):
                x=ring.at(j);result=quick(b,x)
                at=launch+fixed+per*(j+1) if stream else free
                post(ids.popleft(),launch,at,result,x)
            if not stream:ring.pop(n)
            if not drain:return
    # Explicit event times between arrivals, including full-service completions.
    def until(cut):
        while q:
            when=max(free,stamps[0]+wait) if q<B else free
            if when>cut:break
            advance(when)
        retire(cut)
    for i,(t,x) in enumerate(ev):
        until(t);ready=t+1;retire(ready)
        if ring.n==cap:post(i,ready,ready,None,x)
        else:
            if q%B==0:stamps.append(ready)
            ring.append(x);q+=1;ids.append(i)
            need(len(stamps)<=(cap+B-1)//B,'stamps')
            peak=max(peak,ring.n)
        if q and free<=ready and (q>=B or stamps[0]+wait<=ready):
            # Full trigger at this ready event, including an equal completion.
            free=ready
            advance(ready)
    advance(ready,True);retire(free)
    need(not q and not ring.n and not stamps and not ids,'close')
    return dict(opening=opening,peak=peak,batches=batches,end=free,reserved=mem,hashes=1+hash_bill,
                hash_input=(1+hash_bill)*len(b),service=work,ingress=i+1,open_bytes=len(b)+64)

def legacy():
    # Drop-in binding-only change. All four fields of the launch record must
    # reproduce the sealed prior ledger. Old counts are instrumented separately.
    c=A['C'];get=c['get'];c['get']=lambda b,x:(quick(b,x),(0,0,loads(b,x)))
    logs=[]
    try:
        for p in D['OLD']:
            b,g,k,refs=source(p)
            for profile in ('regular','fast','flood','hot'):
                ev=D['trace'](p,profile)
                metrics,ans=A['resident']((b,k),g,ev,'cold')
                raw=bytearray()
                for i,(t,x)in enumerate(ev):
                    s,f,r,w=ans[i]
                    need(not r and W._read(w)==refs[x] and t<f<=t+2048,'previous')
                    raw.extend(struct.pack('>IHIIBQ',t,x,s,f,r,w))
                need(bytes(raw)==(R/'previous/results'/(p+'-'+profile+'.bin')).read_bytes(),'ledger')
                logs.append(dict(panel=p,profile=profile,offered=len(ev),verified=len(ev),sha256=H(raw).hex()))
    finally:c['get']=get
    tab('legacy.csv',logs)

def run(p,profile,policy,fixed,per):
    b,g,pin,refs=source(p)
    if profile=='beyond':
        aa=D['order'](p)
        ev=[(i*2,aa[i%len(aa)])for i in range(127*3072)]
    else:ev=D['trace'](p,profile)
    size=len(ev)
    observed=[None]*size
    def post(i,s,f,y,x):
        need(observed[i] is None and x==ev[i][1],'position')
        observed[i]=(s,f,y)
    c=online(iter(ev),(b,g,pin),policy,fixed,per,post)
    got=hashlib.sha256();order=hashlib.sha256();clk=hashlib.sha256()
    missing=bytearray();dropped=late=yes=no=lost=mx=total=nr=0
    for i,(t,x)in enumerate(ev):
        s,f,v=observed[i];expected=refs[x]
        order.update(struct.pack('>IH',t,x))
        if v is None:flag=1;w=0;dropped+=1
        else:
            need(expected==v and t<s<f,'wrong')
            w=W._slot(*v);total+=loads(b,x)
            if f>t+2048:flag=2;late+=1
            else:
                flag=0;mx=max(mx,f-t)
                if v[0]=='YES':yes+=1
                else:no+=1
        if flag:
            lost+=int(expected[0]=='YES')
            missing.extend(struct.pack('>I',i))
        clk.update(struct.pack('>IIB',s,f,flag))
        got.update(struct.pack('>IBQ',i,flag,w))
    c.update(offered=size,served=yes+no,rejected=dropped,late=late,max_delay=mx,clock=clk.hexdigest())
    del observed
    v=audit([t for t,x in ev],c['opening'],policy!='batch64',fixed,per,policy=='eager384')
    for a,y in v.items():need(c[a]==y,(p,profile,policy,a,c[a],y))
    return dict(panel=p,profile=profile,policy=policy,fixed=fixed,per=per,**c,YES=yes,excluded=no,
                lost_yes=lost,lost_exclusions=dropped+late-lost,
                issued_bytes=8*(yes+no),read_bytes=total,order=order.hexdigest(),outcomes=got.hexdigest(),
                missing=H(missing).hex())
def main():
    legacy();seq=[]
    for job in D['jobs']():
        row=run(*job);seq.append(row)
        if row['panel'] in D['OLD'] or job[1]=='main80':
            need(row['served']==row['offered'],'primary')
        if row['panel']in D['NEW']:print(*job,row['served'],row['rejected'],row['late'],flush=True)
    tab('schedules.csv',seq)
    for p in D['NEW']:
        follow=[run(p,t,'eager384',1,2) for t in ('main80','spill81','beyond')]
        tab(p+'-eager.csv',follow)
    print('verified',len(seq),'schedules and 6 follow-ups')
if __name__=='__main__':main()
