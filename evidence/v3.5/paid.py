"""Post-draw follow-up. A 4-tick hypothetical per-batch integrity fee.
Addresses occupy two bytes. Only the first ready time per chunk is needed.
Full release consumes 32, partial consumes the entire remaining FIFO.
Records and index stamps for the experiment are kept by an external observer."""
import struct,sys,runpy
from collections import Counter,deque
from pathlib import Path
R=Path(__file__).resolve().parent
A=runpy.run_path(str(R/'serve.py'))
C,W,need,emit=A['C'],A['W'],A['need'],A['emit']
def run(store,g,offers):
    data,pin=store;C['bind'](data,g,pin)
    free=A['bill'](len(data)+64)
    c=Counter(startup=free,hashes=1,hash_input=len(data),open_bytes=len(data)+64,
              bytes=len(data)+64,reserved=len(data)+64+1024+128+12*(64+4)+32*8)
    need(c['reserved']<=10624,'resident overflow')
    q=deque();sink={};idx=0;wait=0
    def advance(now,closed=False):
        nonlocal idx,free,wait
        # Dispatch at the first event when both ready to launch and idle.
        while q:
            t,chunk=q[0];n=len(chunk)//2
            if free>now and not closed:return
            if n<32 and now<t+128 and not closed:return
            start=max(free,min(now,t+128) if n<32 else now)
            # Never leap over an idle timeout or service boundary. See drive().
            if n==32 and closed:need(start==free or start==now,'close')
            q.popleft();wait-=n
            C['bind'](data,g,pin)
            c['hashes']+=1;c['hash_input']+=len(data)
            c['batches']+=1;c['service']+=5+2*n;c['batchpeak']=max(n,c['batchpeak'])
            free=start+5+2*n
            for x, in struct.iter_unpack('>H',chunk):
                v,(hd,ds,loads)=C['get'](data,x)
                c['heads']+=hd;c['residuals']+=ds;c['loads']+=loads;c['probes']+=1
                sink[idx]=(start,free,0,W._slot(*v))
                idx+=1
            now=free if closed else now
    def drive(cut):
        while q:
            nex=max(free,q[0][0]+128 if len(q[0][1])<64 else 0)
            if nex>cut:return
            # Already full on entry implies a previous service held it.
            advance(nex)
    for t,x in offers:
        drive(t)
        if not q or len(q[-1][1])==64:q.append((t+1,bytearray()))
        q[-1][1].extend(struct.pack('>H',x));wait+=1
        need(len(q)<=12 and wait<=384,'queue')
        c['qpeak']=max(c['qpeak'],wait);advance(t+1)
    advance(t+1,True)
    need(not q and not wait and idx==len(offers),'drain')
    return c,sink
def main():
    rows=[]
    for panel in ('dev','new1','new2','new3'):
        g,src,groups=A['slots'](panel);store=A['compact'](panel,g)
        for name,refs in groups.items():
            ev=[(int(v['t']),int(v['addr'])) for v in refs]
            c,sink=run(store,g,ev)
            clock,ledger=A['stats'](ev,refs,c,sink)
            need(c['max_latency']<=683 and c['eligible'] and c['YES']+c['NO']==3072,'late or lost')
            rows.append(dict(panel=panel,trace=name,clock=clock,sha256=A['H'](ledger).hex(),**{x:c[x]for x in
              'YES NO all_new all_new_no all_lost all_lost_no capacity late reserved startup service batches hashes hash_input heads residuals loads output qpeak max_latency p99'.split()}))
    emit('paid.csv',A['table'](rows))
    print('paid',len(rows),'rows')
if __name__=='__main__':main()
