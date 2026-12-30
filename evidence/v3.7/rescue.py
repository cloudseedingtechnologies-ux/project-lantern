"""Follow-up. Slot reassignment for higher service costs. No future arrival or label in admission."""
import sys,os,json,hashlib,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import *
from experiment import tick
B=384
Q=736
VOID=4095

def reinterpret(ev,opening,c,report):
    # A physical slot is a twelve-bit value. Inactive codes encode a FIFO list of holes.
    ring=Ring(Q)
    def set_at(slot,val):
        # Same low-nibble packing as base/server.py
        need(0<=slot<Q and 0<=val<4096,'range')
        b=ring.buf;j=3*(slot//2)
        if slot%2:b[j+1]=(b[j+1]&15)|((val&15)<<4);b[j+2]=val>>4
        else:b[j]=val&255;b[j+1]=(b[j+1]&240)|(val>>8)
    def get_at(slot):return ring.at((slot-ring.r)%Q)
    first=last=None
    holes=peak=unused=swaps=batches=live=0
    f=opening;active=0
    # Recording channel only. Policy decisions do not use the identities.
    name={}
    def retire(t):
        nonlocal active
        n=max(0,min(active,(f-t+c-1)//c))
        ring.pop(active-n);active=n
    def freehole():
        nonlocal first,last,holes
        j=first;k=get_at(j)
        need(k>=3072,'not a hole')
        first=None if k==VOID else k-3072
        if first is None:last=None
        holes-=1
        return j
    def launch(u):
        nonlocal active,f,unused,batches
        need(u>=f and active==0 and ring.n,'ready')
        active=min(B,ring.n);f=u+1+c*active;batches+=1
        for k in range(active):
            slot=(ring.r+k)%Q
            w=get_at(slot)
            if w<3072:report(name.pop(slot),u,u+1+c*(k+1),w)
            else:
                need(freehole()==slot,'order');unused+=1
    def finish(t,k):
        # k is zero-based among the waiting slots at readiness t
        return max(t,f)+c*(k+1)+1+k//B
    for i,(start,x) in enumerate(ev):
        t=start+1
        while f<t and ring.n>active:
            retire(f);launch(f)
        retire(t)
        put=ring.n<Q
        own=put and finish(t,ring.n-active)<=start+2048
        rescued=False
        if not own and holes:
            rank=(first-ring.r)%Q-active
            need(0<=rank<ring.n-active,'cannot edit active')
            if finish(t,rank)<=start+2048:
                slot=freehole()
                set_at(slot,x);name[slot]=i
                swaps+=1;rescued=True
        if put:
            slot=(ring.r+ring.n)%Q
            if own:
                ring.append(x);name[slot]=i
            else:
                if last is None:first=slot
                else:set_at(last,3072+slot)
                last=slot;ring.append(VOID)
                holes+=1;peak=max(peak,holes)
            live=max(live,ring.n)
        if not (own or rescued):report(i,t,t,x)
        if f<=t and ring.n:launch(t)
    while ring.n:
        retire(f)
        if ring.n:launch(f)
    need(not name and not holes,'end')
    return dict(peak=live,batches=batches,finish=f,swaps=swaps,void=unused,peak_empty=peak)
def new(p,draw):
    rng=random.Random(int.from_bytes(hashlib.sha256(bytes.fromhex(draw)+bytes([p])).digest(),'big'))
    t=0;left=0
    for i in range(32768):
        if not left:
            left=rng.randint(800,3000)
            typ=rng.choice(((1,1,1,2),(1,2,2,3),(1,2,3,4),(2,4,5,8),(1,1,2,9)))
            subset=rng.randint(1,96)
        if i:t+=rng.choice(typ)
        left-=1
        yield t,rng.randrange(subset*32)
def trial(p,tag,b,g,pin,truth,ev,c):
    op=3+(len(b)+127)//64
    base=tick(ev,op,c,Q)
    mem,read=setup(b,g,pin,True)
    saved=[None]*len(ev);count=0
    def log(i,s,f,x):
        nonlocal count
        t,y=ev[i]
        need(x==y and saved[i] is None,'ID')
        if s!=f:
            need(t<s<f<=t+2048 and read(mem,x)==truth[x],'check')
            count+=4+((x//32)%8)+sum(lookup.locate(mem,x)[1:3])
        saved[i]=s,f
    met=reinterpret(iter(ev),op,c,log)
    sig=hashlib.sha256();old=yes=kept=late=oy=added=no=delay=reorders=0;high=0
    for i,((t,x),(u,v),(s,f))in enumerate(zip(ev,base,saved,strict=True)):
        isy=int(truth[x][0]=='YES')
        valid=u!=v and v<=t+2048
        old+=valid;oy+=valid*isy;late+=int(u!=v and not valid)
        if valid:need((s,f)==(u,v),'lost');kept+=1
        if s!=f:
            reorders+=int(f<high);high=max(high,f)
            delay=max(delay,f-t);yes+=isy;no+=1-isy
            if not valid:added+=isy
        sig.update(struct.pack('>IIHIIIIQ',i,t,x,u,v,s,f,W._slot(*truth[x]) if s!=f else 0))
    need(old+met['swaps']==yes+no and met['void']+met['swaps']==late,'mass')
    return dict(panel=p,trace=tag,cost=c,offered=len(ev),old=old,old_yes=oy,late=late,kept=kept,
        lost=old-kept,yes=yes,added=added,no=no,rejected=len(ev)-yes-no,
        reorder=reorders,delay=delay,opening=op,bytes=sum(map(len,mem))+1232+1104,
        traffic=count+len(b)+64,work=met['batches']+c*(late+old),**met,digest=sig.hexdigest())
def freeze():
    paths=['rescue.py','experiment.py','lab.py','lookup.py','traces.py','fresh/draw.json',
           'base/SHA256SUMS','results/index.csv','RECOVERY.md']
    return {n:H((HOME/n).read_bytes()).hex() for n in paths}
def main():
    path=HOME/'recovery-draw.json'
    if '--once' in sys.argv:
        lock=json.dumps(freeze(),sort_keys=True).encode()
        with (HOME/'recovery.lock').open('xb')as f:f.write(lock)
        with path.open('x')as f:json.dump(dict(pin=H(lock).hex(),seed=os.urandom(32).hex()),f,indent=2)
        return
    lock=(HOME/'recovery.lock').read_bytes()
    d=json.loads(path.read_text())
    need(json.loads(lock)==freeze() and d['pin']==H(lock).hex(),'lock')
    rows=[]
    for p in (1,2,3):
        args=panel(p)
        for name in traces.traces:rows.append(trial(p,name,*args,list(traces.gen(p,name)),3))
        for c in (2,3,4):rows.append(trial(p,'follow',*args,list(new(p,d['seed'])),c))
        print(p,len(rows),sum(a['added'] for a in rows),flush=True)
    table('slots.csv',rows)
if __name__=='__main__':main()
