"""Independent ordinal checker. Does not import any scheduler or numerical reader."""
from bisect import bisect_right
from collections import deque
import csv,struct,json,io,sys
from hashlib import sha256
from pathlib import Path
R=Path(__file__).resolve().parent
K=R.parent
pack=struct.pack

def check(ok,why):
    if not ok:raise ValueError(why)

def h(x):return sha256(x).digest()

def read(p):
    return list(csv.DictReader(p.read_text().splitlines()))

def old_mask(o,n):
    # A separate count recurrence on 32-way launches, no cost-based lookahead.
    # Until the final flush, every dispatch sees at least 32 items on this load.
    bad=[];s=o;seen=sent=0
    while sent+len(bad)<n:
        eligible=min(n,(s+1)//2)
        waiting=eligible-sent-len(bad)
        excess=max(0,waiting-160)
        check(excess<=eligible-seen,'old backlog')
        bad.extend(range(eligible-excess+1,eligible+1))
        dispatched=min(32,waiting,160)
        check(dispatched>0,'old busy')
        # A dispatched item was previously at most the 160th waiting. Five
        # batch durations plus one ingress tick fit the deadline.
        sent+=dispatched;seen=eligible;s+=1+2*dispatched
    check(bad==list(range(10433-32*o,n+1,65)),'old phase')
    return bad

def first_limit(o,q):
    # Sum d up to 766 separately by parity. At d >= 767 each launch is full.
    # Pair sum ceil(1/2)+...+ceil(m/2) = floor((m+1)^2 / 4).
    return q+767**2//4-o**2//4+(2*q-768)*384

def trial(n,o,Q,old,data=None):
    H=first_limit(o,Q)
    ideal=list(range(H+1,n+1,769))
    misses=[old[bisect_right(old,z)-1]for z in ideal]
    check(len(set(misses))==len(ideal) and all(0<=z-x<=64 for x,z in zip(misses,ideal)),'alignment')
    check(len(misses)==max(0,(n-H+768)//769),'necessary cardinality')
    if data is None:return H,ideal,misses
    order,records=data
    old=set(old[:bisect_right(old,n)]); skipped=set(misses)
    # Use the launches of the unshifted schedule. At each launch, test that
    # the permitted prefix on the shifted trace still has exactly that size.
    seen=served=seq=delay=peak=0
    old_yes=old_no=new_yes=new_no=0
    out=sha256();live=deque();end=0
    while served<n-len(misses):
        s=o+2*served+seq
        j=min(n,(s+1)//2)
        m=min(384,j-served-bisect_right(ideal,j))
        check(m>0 and m==min(384,j-served-bisect_right(misses,j)),'batch identity')
        for a in range(1,m+1):
            seen+=1
            while seen in skipped:seen+=1
            t=2*seen-2
            while live and live[0]<=t+1:live.popleft()
            f=s+1+2*a
            live.append(f)
            peak=max(peak,len(live));delay=max(delay,f-t)
            check(t<s<f<=t+2048 and len(live)<=Q,'arrival, deadline or slots')
            addr=order[(seen-1)%len(order)]
            yes,word=records[addr]
            if seen in old:new_yes+=yes;new_no+=1-yes
            else:old_yes+=yes;old_no+=1-yes
            out.update(pack('>IIHIIQ',seen-1,t,addr,s,f,word))
        served+=m;end=s+1+2*m;seq+=1
    check(served==n-len(misses) and n-len(old)==old_yes+old_no,'aggregate')
    return dict(opening=o,cap=Q,offers=n,horizon=H,ordinary_losses_of_old=sum(z not in old for z in ideal),
        preserved_answers=old_yes,preserved_exclusions=old_no,added_answers=new_yes,added_exclusions=new_no,
        issued=served,refused=len(misses),old_lost=0,max_delay=delay,peak=peak,batches=seq,finish=end,
        lost_yes=sum(records[order[(i-1)%len(order)]][0] for i in misses),
        first_refusal=misses[0]if misses else 0,
        refused_ids=h(b''.join(pack('>I',i) for i in misses)).hex(),outcome=out.hexdigest())

def data(p):
    idx='AB'.index(p)
    seed=bytes.fromhex(json.loads((K/'fresh/draw.json').read_text())['seeds'][idx])
    a=K/'fresh'/('new'+str(1+idx))
    origin=[v['name'] for v in read(a/'costs.csv')]
    targets={}
    for v in read(a/'calls.csv'):
        values=[int(x,16) for x in v['words'].split()]
        check(len(values)==4 and v['result'] in ('YES','IMPOSSIBLE'),'prior')
        yes=int(v['result']=='YES');w=0 if yes else 16383
        for k,item in enumerate(values):
            mag=item%32768;sgn=item//32768
            check(mag<=(0x3f80 if yes else 10) and sgn<=1,'domain')
            if yes:w+=(mag+sgn*16384)<<(15*k)
            else:w+=(mag+sgn*16)<<(15+5*k)
        targets[v['name'],int(v['q'])]=yes,w
    records=[targets[name,j]for name in origin for j in range(-16,17) if j]
    order=[]
    for j in range(81):
        domain=b'EE36-permutation\0'+seed+bytes([j])
        order.extend(i for _,i in sorted((h(domain+pack('>H',i)),i) for i in range(3072)))
    return order,records

def main(record):
    control=[]
    masks={o:old_mask(o,1000000)for o in (129,130,131,134)}
    for o,old in masks.items():
        for q in (704,736):
            H,ideal,shift=trial(1000000,o,q,old)
            check(len(set(x-y for x,y in zip(ideal[:65],shift[:65])))==65,'phases')
            a=next((x,y)for x,y in zip(ideal,shift)if x>y)
            short=trial(a[0]-1,o,q,old)[2]
            check(a[1] not in short and len(short)+1==bisect_right(shift,a[0]-1),'known horizon')
            control.append(dict(opening=o,cap=q,horizon=H,first_old=old[0],first_ideal=ideal[0],
                first_shifted=shift[0],losses_at_million=len(shift),max_shift=max(x-y for x,y in zip(ideal,shift)),
                truncation_control_end=a[0]-1,avoid_drop_at=a[1]))
    buf=io.StringIO();wr=csv.DictWriter(buf,fieldnames=list(control[0]),lineterminator='\n')
    wr.writeheader();wr.writerows(control)
    out=R/'controls.csv';b=buf.getvalue().encode()
    if record:
        with out.open('xb')as f:f.write(b)
    check(b==out.read_bytes(),'controls')
    scores=read(K/'results/priority.csv')
    got={(v['panel'],int(v['cap']),int(v['offers'])):v for v in scores}
    check(len(scores)==len(got)==6,'schedule count')
    for p in 'AB':
        u=data(p)
        wire=(K/'results'/(p+'.bin')).stat().st_size
        op=4+(wire+63)//64
        for q,n in [(704,390144),(736,390144),(736,1000000)]:
            row=got[p,q,n];ex=trial(n,op,q,masks[op],u)
            ex.update(panel=p,bytes=wire+1232+3*q//2)
            check(ex['bytes']<=10624,'memory')
            check({k:str(x)for k,x in ex.items()}==row,(p,q,n,[(k,v,row.get(k))for k,v in ex.items()if str(v)!=row.get(k)]))
            print('verified',p,q,n,ex['refused'],ex['old_lost'],flush=True)
    print('PASS',len(control),'phase controls and',len(scores),'ledger matches')

if __name__=='__main__':
    check(sys.argv[1:] in [[],['--record']],'usage')
    main(bool(sys.argv[1:]))
