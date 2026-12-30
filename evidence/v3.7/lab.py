"""Scalar EE3.7. Eager release, protected old admissions and a bounded standby entry."""
import sys,hashlib,csv,struct,io
from collections import deque
from pathlib import Path
HOME=Path(__file__).resolve().parent
sys.path[:0]=[str(HOME),str(HOME/'base')]
import lookup,traces
from common import C,W,H,need,loads,quick
from server import Ring
def table(name,rows):
    s=io.StringIO();w=csv.DictWriter(s,list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows);put(name,s.getvalue().encode())
def put(name,buf):
    p=HOME/'results'/name
    if '--record'in sys.argv:
        with p.open('xb') as f:f.write(buf)
    need(p.read_bytes()==buf,name)
def panel(p):
    g,v=C['source'](HOME/'fresh'/('new'+str(p)))
    b,_=C['encode'](g,v)
    pin=H(b)
    return b,g,pin,[x for row in v for x in row]
def capacity(m):
    return min(992,(10624-1232-m)//3*2)
def setup(b,g,pin,small):
    C['bind'](b,g,pin)
    return (lookup.pack(b),lookup.get) if small else (b,quick)
def index(p):
    b,g,pin,v=panel(p)
    m,get=setup(b,g,pin,True);s=sum(map(len,m));u=r=0
    for i,y in enumerate(v):
        need(C['get'](b,i)[0]==y==quick(b,i)==get(m,i),'words')
        need(W._read(W._slot(*y))==y,'signed')
        u+=loads(b,i);_,n,mask,_=lookup.locate(m,i);r+=4+(i//32%8)+mask+n
    bad=0
    for k in [0,7,22,41,109,231,232,len(b)-1,-1,-2]:
        x=bytearray(b)
        if k>=0:x[k]^=4
        try:setup(bytes(x),H(g) if k==-1 else g,H(pin) if k==-2 else pin,True)
        except ValueError:bad+=1
    need(bad==10,'mutation')
    put(str(p)+'.bin',b)
    return dict(panel=p,generation=g.hex(),pin=pin.hex(),wire=len(b),select=s,opening=3+(len(b)+127)//64,
        old_cap=736,raw_fit=capacity(len(b)),fit=capacity(s),worst=s+1232+3*capacity(s)//2,
        words=4*len(v),yes=sum(a=='YES' for a,_ in v),old_reads=u,new_reads=r,rejected=bad)
# Independent incumbent reconstruction. Iterate ticks, not service epochs.
def tick(ev,opening,per,cap):
    j=active=0;start=0;next_free=opening;waiting=deque();ans=[None]*len(ev)
    for t in range(ev[-1][0]+6000):
        if active and t==done:
            active-=1;done+=per
        if j<len(ev) and ev[j][0]+1==t:
            if len(waiting)+active<cap:waiting.append(j)
            else:ans[j]=(t,t)
            j+=1
        if waiting and t>=next_free:
            active=min(len(waiting),384)
            start=t;done=t+per+1;next_free=t+1+per*active
            for k in range(active):
                z=waiting.popleft();need(ev[z][0]<t,'pre')
                # ids need not be contiguous. Record in observer order.
                ans[z]=(start,t+1+per*(k+1))
        if j==len(ev) and not waiting:break
    need(None not in ans,'tick close')
    return ans

class Eager:
    def __init__(self,op,per):
        self.free=op;self.busy=0;self.live=0;self.per=per;self.jobs=0
    def advance(self,t,ring,emit):
        while self.free<t and self.live>self.busy:
            self.retire(self.free,ring)
            self.start(self.free,ring,emit)
        self.retire(t,ring)
    def retire(self,t,ring):
        r=max(0,min(self.busy,(self.free-t+self.per-1)//self.per))
        if ring is not None:ring.pop(self.busy-r)
        self.live-=self.busy-r;self.busy=r
    def start(self,t,ring,emit):
        if self.free<=t and self.live:
            need(self.busy==0,'overlap')
            self.busy=min(384,self.live);self.jobs+=1
            self.free=t+1+self.per*self.busy
            if ring is not None:
                for j in range(self.busy):emit(t,t+1+self.per*(j+1),ring.at(j))
def route(ev,op,per,cap,kind,emit,refcap=736):
    """No truth access. log contains observer-only IDs attached to a physical 12-bit address queue."""
    ref=Eager(op,per);q=Eager(op,per);ring=Ring(cap)
    protected=kind not in ('raw','wider')
    wait=kind in ('standby','tight')
    K=cap-refcap; margin=1 if kind=='tight' else 2
    need(not protected or K>margin,'headroom')
    temp=None;log=deque();held=promoted=expired=end_count=cancel=peak=clock=0
    def push(i,x):
        need(q.live<cap,'cap');q.live+=1;ring.append(x);log.append(i)
    def send(s,f,x):
        emit(log.popleft(),s,f,x)
    def drop(y,t):
        emit(y[0],t,t,y[2])
    for i,(t,x) in enumerate(ev):
        u=t+1
        ref.advance(u,None,None);q.advance(u,ring,send)
        if temp and u>temp[1]+128:
            drop(temp,temp[1]+128);temp=None;expired+=1
        take=ref.live<refcap
        if take:ref.live+=1
        if take and protected:
            if temp and q.live+1>=cap:
                drop(temp,u);temp=None;cancel+=1
            push(i,x)
        # A delayed admission goes to the tail only if it remains provably timely.
        if temp:
            age=u-temp[1]
            if q.live+1-ref.live<=K-margin and age+1+per*(q.live+1)+4<=2048:
                push(temp[0],temp[2]);promoted+=1;temp=None
        if not (take and protected):
            if (not protected and q.live<cap) or (protected and q.live+1-ref.live<=K-margin):
                push(i,x)
            elif wait and not temp and q.live<cap:
                temp=(i,u,x);held+=1
            else:emit(i,u,u,x)
        need(ring.n==q.live and q.live+int(bool(temp))<=cap,'physical')
        peak=max(peak,q.live+int(bool(temp)))
        ref.start(u,None,None);q.start(u,ring,send)
    if temp:
        clock=u-temp[1]
        if clock+1+per*(q.live+1)+4<=2048:
            push(temp[0],temp[2]);end_count=1
        else:drop(temp,u);cancel+=1
    while q.live:
        q.retire(q.free,ring);q.start(q.free,ring,send)
    need(not log and not ring.n and held==promoted+expired+cancel+end_count,'drain')
    return dict(peak=peak,jobs=q.jobs,end=q.free,held=held,promoted=promoted,expired=expired,
                cancelled=cancel,terminal=end_count,terminal_age=clock)
if __name__=='__main__':table('index.csv',[index(p)for p in range(1,4)])
