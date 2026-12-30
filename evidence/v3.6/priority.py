"""Follow-up. A known-length, gap-two trace, cost one plus two per output.
Schedule losses only where the predecessor did not make a commitment."""
from pathlib import Path
import sys,struct,hashlib,collections
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from common import *
from server import Ring
def horizon(q,o):
    return q+sum(min(384,(d+1)//2)for d in range(o,2*q-1))
def legacy(o,N):
    # Independent exhaustive historical admission recurrence with actual timeouts.
    from collections import deque
    hold=deque();free=o;bits=bytearray(N)
    def dispatch(t):
        nonlocal free
        n=min(32,len(hold));free=t+1+2*n
        for _ in range(n):
            i=hold.popleft();need(free-2*i<=2048,'old late');bits[i]=1
    for i in range(N):
        now=2*i+1
        if hold:
            at=max(free,0 if len(hold)>=32 else 2*hold[0]+129)
            if at<now:dispatch(at)
        if len(hold)<160:hold.append(i)
        if free<=now and (len(hold)>=32 or 2*hold[0]+129<=now):dispatch(now)
    while hold:dispatch(max(free,now))
    need([i+1 for i,b in enumerate(bits)if not b]==list(range(10433-32*o,N+1,65)),'old pattern')
    return bits
def execute(data,gen,pin,offers,n,cap,observe):
    C['bind'](data,gen,pin)
    first=free=3+(len(data)+127)//64
    q=Ring(cap)
    # Two stamps reserved as in the streaming reader even though eager does not need them.
    size=len(data)+1216+len(q.buf)+8+8
    need(size<=10624,'memory')
    pos0=10433-32*first;next_forced=horizon(cap,first)+1
    # All counters need at most 32 bits for these horizons. No list of future losses.
    def reserve(z):return z-(z-pos0)%65 if z<=n else n+1
    skip=reserve(next_forced);active=0;batches=peak=0
    ids=collections.deque() # observer IDs only, no policy access
    def drain(t):
        nonlocal active
        count=max(0,active-max(0,(free-t+1)//2))
        active-=count;q.pop(count)
    def launch(t):
        nonlocal active,free,batches
        need(active==0 and t>=free,'overlap')
        active=min(q.n,384);batches+=1
        for j in range(active):
            x=q.at(j);result=quick(data,x)
            observe(ids.popleft(),t,t+3+2*j,result,x)
        free=t+1+2*active
    for i,x in enumerate(offers,1):
        ready=2*i-1
        while free<ready and q.n>active:
            drain(free);launch(free)
        drain(ready)
        if i==skip:
            observe(i-1,ready,ready,None,x)
            next_forced+=769;skip=reserve(next_forced)
        else:
            need(q.n<cap,'extra loss')
            ids.append(i-1);q.append(x);peak=max(peak,q.n)
        if free<=ready and q.n:launch(ready)
    while q.n:
        drain(free)
        if q.n:launch(free)
    need(not ids and i==n,'requests')
    return dict(opening=first,peak=peak,bytes=size,batches=batches,finish=free)
def run(p,n,cap):
    data,g,pin,truth=source(p);o=3+(len(data)+127)//64
    order=D['order'](p);m=len(order)
    prior=legacy(o,n)
    saved=(R/'results'/(p+'-prior-mask.bin')).read_bytes()
    need(all(prior[i]==(saved[i//8]>>(i%8)&1)for i in range(245760)),'prior mask')
    correct=[W._slot(*y)for y in truth];hist=hashlib.sha256();drops=[]
    oldyes=oldno=gainy=gainn=sent=worst=0
    seen=bytearray(n)
    def observe(i,s,f,v,x):
        nonlocal oldyes,oldno,gainy,gainn,sent,worst
        need(not seen[i] and order[i%m]==x,'identity');seen[i]=1
        if v is None:
            need(not prior[i],'lost prior')
            drops.append(i+1);return
        need(2*i<s<f<=2*i+2048 and truth[x]==v,'delivery')
        sent+=1;worst=max(worst,f-2*i)
        yes=int(v[0]=='YES')
        if prior[i]:oldyes+=yes;oldno+=1-yes
        else:gainy+=yes;gainn+=1-yes
        hist.update(struct.pack('>IIHIIQ',i,2*i,x,s,f,correct[x]))
    c=execute(data,g,pin,(order[i%m]for i in range(n)),n,cap,observe)
    h=horizon(cap,o)
    need(sent+len(drops)==n and all(seen) and oldyes+oldno==sum(prior),'partition')
    need(len(drops)==max(0,(n-h+768)//769),'optimum')
    ideal=range(h+1,n+1,769)
    return dict(panel=p,offers=n,cap=cap,**c,horizon=h,ordinary_losses_of_old=sum(prior[j-1]for j in ideal),
        preserved_answers=oldyes,preserved_exclusions=oldno,added_answers=gainy,added_exclusions=gainn,
        issued=sent,refused=len(drops),old_lost=0,max_delay=worst,first_refusal=drops[0]if drops else 0,
        lost_yes=sum(truth[order[(i-1)%m]][0]=='YES' for i in drops),
        refused_ids=H(b''.join(struct.pack('>I',i)for i in drops)).hex(),outcome=hist.hexdigest())
def main():
    rows=[]
    for p in D['NEW']:
        for cap,n in ((704,390144),(736,390144),(736,1000000)):
            r=run(p,n,cap);rows.append(r)
            print(p,n,cap,r['issued'],r['old_lost'],r['max_delay'],flush=True)
    tab('priority.csv',rows)
if __name__=='__main__':main()
