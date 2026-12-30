"""Extensions after first draw: FIFO empty suffix, protected terminal standby, prior-union obstruction."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import *
from experiment import tick,old35
from rescue import new
def admission(clock,ev):
    return {i for i,(a,b)in enumerate(clock) if b>a and b<=ev[i][0]+2048}
def eager(ev,op,c,cap,policy,send):
    # Reimplementation of virtual positions and actual packed slots in tick order.
    # FIFO substitutions can fill only the empty suffix, never pass an earlier issued ticket.
    # 'terminal' retains the most recent optional reject for an end signal only.
    # Sender tags are written into an observer channel, never inspected by the policy.
    closed=lead=free=tail=0;f=op;ring=Ring(cap);ids={};j=0;temp=None
    f0=op;n0=act0=0;openings=terminal=grants=skips=peak=0
    def write(k,x):
        b=ring.buf;o=3*(k//2)
        if k%2:b[o+1]=(b[o+1]&15)|((x&15)<<4);b[o+2]=x>>4
        else:b[o:o+2]=bytes([x&255,(b[o+1]&240)|(x>>8)])
    def append(idx,x):
        need(ring.n<cap,'overflow')
        k=(ring.r+ring.n)%cap;ring.append(x)
        if x<3072:ids[k]=idx
    # No clock work on idle ticks is charged. Iteration is the offline simulation.
    for u in range(ev[-1][0]+5000):
        if closed and u==free:
            ring.pop(1);closed-=1;free+=c
        if act0 and u==lead:
            n0-=1;act0-=1;lead+=c
        if temp and temp[1]+128<u:
            i,t,x=temp;send(i,t+128,t+128,x);temp=None
        if j<len(ev) and u==ev[j][0]+1:
            x=ev[j][1]
            if policy=='terminal':
                take=n0<736
                if take:n0+=1
                if take or ring.n+1-n0<=cap-736-2:
                    if ring.n+1==cap and temp:
                        i,t,v=temp;send(i,u,u,v);temp=None
                    append(j,x)
                else:
                    if temp:
                        i,t,v=temp;send(i,u,u,v);temp=None
                    if ring.n<cap:temp=(j,u,x)
                    else:send(j,u,u,x)
            elif policy=='just':
                # Simple deadline prediction control, without legacy reservations
                k=ring.n-closed
                if ring.n<cap and max(u,f)+1+c*(k+1)+k//384<=u-1+2048:append(j,x)
                else:send(j,u,u,x)
            elif policy=='fifo':
                k=ring.n-closed
                own=ring.n<cap and max(u,f)+1+c*(k+1)+k//384<=u-1+2048
                if own:
                    append(j,x);tail=0
                else:
                    h=k-tail
                    if tail and max(u,f)+1+c*(h+1)+h//384<=u-1+2048:
                        pos=(ring.r+ring.n-tail)%cap
                        need(ring.at(ring.n-tail)==4095,'no slot')
                        write(pos,x);ids[pos]=j;tail-=1;grants+=1
                    else:send(j,u,u,x)
                    if ring.n<cap:append(j,4095);tail+=1
            else:raise ValueError(policy)
            j+=1
            peak=max(peak,ring.n+int(temp is not None));need(peak<=cap,'physical slots')
            if j==len(ev) and temp:
                i,t,v=temp
                if u-t+1+c*(ring.n+1)+4<=2048:
                    append(i,v);terminal=1
                else:send(i,u,u,v)
                temp=None
        if policy=='terminal' and not act0 and n0 and u>=f0:
            act0=min(n0,384);lead=u+1+c;f0=u+1+c*act0
        if not closed and ring.n and f<=u:
            closed=min(384,ring.n);free=u+1+c;f=u+1+c*closed;openings+=1
            for off in range(closed):
                x=ring.at(off)
                if x==4095:skips+=1
                else:send(ids.pop((ring.r+off)%cap),u,u+1+c*(off+1),x)
            tail=min(tail,ring.n-closed)
        if j==len(ev) and not ring.n:break
    need(j==len(ev) and not ids and not ring.n,'close')
    return dict(peak=peak,terminal=terminal,reused=grants,void=skips,batches=openings,finish=f)
def bound(ev,mandatory,op):
    # Even a clairvoyant integer server that skips all setup must sometimes fail.
    # Earliest deadlines and releases share the same ordering. Greedy accept and
    # complete in order gives maximum possible count for identical two-tick jobs.
    f=op;loss=0
    for i in sorted(mandatory):
        t=ev[i][0]
        if max(f,t+1)+2>t+2048:loss+=1
        else:f=max(f,t+1)+2
    return loss
def trial(p,tag,ev,a,c,pol):
    b,g,pin,v=a;mem,read=setup(b,g,pin,True)
    op=3+(len(b)+127)//64
    cap=736 if pol!='terminal' else capacity(sum(map(len,mem)))
    raw=tick(ev,op,c,736)
    old=admission(raw,ev)
    other=None
    if pol=='terminal':
        other=[None]*len(ev)
        def track(i,s,f,x):other[i]=(s,f)
        route(iter(ev),op,2,cap,'immediate',track)
    rec=[None]*len(ev);traffic=len(b)+64
    def report(i,s,f,x):
        nonlocal traffic
        t,y=ev[i]
        need(rec[i]is None and x==y and s>t,'binding')
        if f>s:
            if pol!='just':need(v[x]==read(mem,x),'signed')
            traffic+=4+((x//32)%8)+sum(lookup.locate(mem,x)[1:3])
            need(f<=t+2048,'deadline')
        rec[i]=(s,f)
    metrics=eager(ev,op,c,cap,pol,report)
    need(None not in rec,'records')
    now=admission(rec,ev)
    if pol!='just':need(old<=now,'protected')
    if pol=='fifo':need(all(rec[i]==raw[i]for i in old) and len(now-old)==metrics['reused'],'reuse')
    if other:need(all(rec[i]==other[i]for i in admission(other,ev)),'imm')
    h=hashlib.sha256();hi=changes=0
    for i,(s,f) in enumerate(rec):
        t,x=ev[i]
        if s!=f:
            changes+=int(f<hi);hi=max(hi,f)
        h.update(struct.pack('>IIHIIQ',i,t,x,s,f,W._slot(*v[x]) if s<f else 0))
    if pol!='terminal':need(changes==0,'fifo')
    ar={i for i,(_,x)in enumerate(ev) if v[x][0]=='YES'}
    old35set=old35(ev,op) if pol=='terminal' else set()
    union=old|old35set
    return dict(panel=p,trace=tag,cost=c,policy=pol,offers=len(ev),prior=len(old),prior_yes=len(old&ar),
        kept=len(now&old),lost=len(old-now),added_yes=len((now-old)&ar),answers=len(now&ar),
        issued=len(now),excluded=len(now-ar),refused=len(ev)-len(now),inversions=changes,
        **metrics,opening=op,traffic=traffic,service=metrics['batches']+c*(len(now)+metrics['void']),
        bytes=1232+sum(map(len,mem))+cap*3//2,legacy_union=len(union) if pol=='terminal' else '',
        legacy_missing=len(old35set-now) if pol=='terminal'else '',
        unavoidable_union=bound(ev,union,op) if pol=='terminal'else '',
        unavoidable_yes=bound(ev,union&ar,op) if pol=='terminal'else '',digest=h.hexdigest())
def main():
    z=[]
    d=json.loads((HOME/'recovery-draw.json').read_text())
    for p in (1,2,3):
        a=panel(p)
        for t in traces.traces+('follow',):
            ev=list(new(p,d['seed']) if t=='follow'else traces.gen(p,t))
            z.append(trial(p,t,ev,a,2,'terminal'))
            for c in ((3,4)if t=='follow'else (3,)):
                for m in ('fifo','just'):z.append(trial(p,t,ev,a,c,m))
        print(p,'PASS',flush=True)
    table('follow.csv',z)
if __name__=='__main__':main()
