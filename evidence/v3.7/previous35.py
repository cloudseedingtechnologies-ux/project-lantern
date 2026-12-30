"""Alternative incumbent for irregular 2-tick traces. Never combine gains across schedules."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import *
from experiment import tick,old35
class Legacy(Eager):
    def __init__(self,op):
        super().__init__(op,2)
        self.stamps=deque()
    def step(self,t,full=False):
        while self.live>self.busy:
            waiting=self.live-self.busy
            if waiting<32 and self.stamps[0]+128>t:break
            u=max(self.free,self.stamps[0]+128 if waiting<32 else (t if full else 0))
            if u>t:break
            self.retire(u,None)
            self.busy=min(32,self.live);self.free=u+1+2*self.busy
            self.stamps.popleft()
        self.retire(t,None)
    def offer(self,t):
        self.step(t-1);self.retire(t,None)
        n=self.live-self.busy
        if n==160:
            self.step(t);return False
        if n%32==0:self.stamps.append(t)
        self.live+=1
        need(len(self.stamps)<=5 and self.live<=192,'timer')
        self.step(t,n==31)
        return True
def study(p,tag,b,g,pin,refs):
    ev=list(traces.gen(p,tag))
    m,get=setup(b,g,pin,True)
    # Five 16-bit timeout stamps. Round down the cap for the extra two bytes.
    size=sum(map(len,m))
    cap=min(992,2*((10624-1234-size)//3))
    ring=Ring(cap)
    op=3+(len(b)+127)//64
    q=Eager(op,2);prior=Legacy(op)
    observer=deque();sent=set();older=old35(ev,op);v36={i for i,(s,f) in enumerate(tick(ev,op,2,736)) if f>s}
    delay=peak=0;digest=hashlib.sha256()
    def post(s,f,x):
        nonlocal delay
        i=observer.popleft()
        t,y=ev[i]
        need(s>t and x==y and f-t<=2048 and i not in sent and get(m,x)==refs[x],'signed')
        sent.add(i);delay=max(delay,f-t)
        digest.update(struct.pack('>IIHIIQ',i,t,x,s,f,W._slot(*refs[x])))
    for i,(t,x) in enumerate(ev):
        u=t+1;q.advance(u,ring,post)
        granted=prior.offer(u)
        need(granted==(i in older),('legacy',p,tag,i))
        if granted or q.live+1-prior.live<=cap-192-2:
            need(q.live<cap,'capacity')
            q.live+=1;ring.append(x);observer.append(i)
        q.start(u,ring,post);peak=max(peak,q.live)
    while q.live:q.retire(q.free,ring);q.start(q.free,ring,post)
    need(older<=sent and not observer,'retained')
    yes={i for i,(t,x)in enumerate(ev)if refs[x][0]=='YES'}
    return dict(panel=p,trace=tag,offered=len(ev),earlier=len(older),old_yes=len(older&yes),served=len(sent),
        answers=len(sent&yes),added_yes=len((sent-older)&yes),added_no=len((sent-older)-yes),
        lost=len(older-sent),missed_v36=len(v36-sent),opening=op,work=2*len(sent)+q.jobs,
        cap=cap,peak=peak,max_delay=delay,bytes=1234+size+3*cap//2,signature=digest.hexdigest())
if __name__=='__main__':
    z=[]
    for p in (1,2,3):
        a=panel(p)
        for n in traces.traces:z.append(study(p,n,*a))
    table('earlier.csv',z)
    print('verified',len(z),'separate v3.5 comparisons')
