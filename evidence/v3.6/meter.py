"""Optional CPU trials. Run separately from other jobs. New CSV goes to stdout."""
import sys,csv,time,struct
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from common import *
import server
def stripped():
    s=(P/'compact'/'replay.py').read_text()
    start=s.index('class Get:');end=s.index('def audit(')
    text=s[start:end]
    for part in [';self.reads+=n',';self.heads+=1',';self.steps+=1',',(g.heads,g.steps,g.reads+2+2*(i<95)+mask)']:
        need(part in text,'counter');text=text.replace(part,'')
    env=C.copy()
    exec(compile(text,'<v35-without-tallies>','exec'),env)
    return env['get']
old=C['get'];raw=stripped()
def previous(blob,x):return old(blob,x)[0]
def flat(blob,x):
    i,q=divmod(x,32);o=36+i*240+(15*q>>1)
    return W._read((int.from_bytes(blob[o:o+8],'little')>>(4*(q&1)))&W.MASK)
def trial():
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['phase','panel','rep','arm','n','cpu_ns','wall_ns','setup_ns','fingerprint'])
    arms=['v35','v35clean','rapid','flat']
    bindings=dict(zip(arms,(previous,raw,quick,flat)))
    # Four Latin rotations plus reversed rotations. Every call includes generation checking once per grid.
    for j,p in enumerate(D['OLD']+D['NEW']):
        b,g,pin,truth=source(p)
        pack=b'FLOT'+g+b''.join(W.pack(truth[k:k+32])for k in range(0,len(truth),32));fp=H(pack)
        order=([x for _,x in D['original'](p,'flood')] if p in D['OLD'] else D['order'](p)[:3072])
        ref=[truth[x]for x in order];need(sorted(order)==list(range(3072)),'order')
        stamp=H(b''.join(W._slot(*y).to_bytes(8,'big')for y in ref)).hex()
        for a,reader in bindings.items():
            need([reader(pack if a=='flat'else b,x)for x in order]==ref,'warmup')
        for rep in range(8):
            u=(rep+j)%4;l=arms[u:]+arms[:u]
            for arm in (l if rep<4 else l[::-1]):
                reader=bindings[arm];t0=time.process_time_ns()
                if arm=='flat':
                    need(H(pack)==fp and pack[4:36]==g,'flat')
                    active=pack
                else:active=C['bind'](b,g,pin)
                t1=time.process_time_ns();w1=time.perf_counter_ns()
                answers=[reader(active,x)for x in order]
                w2=time.perf_counter_ns();t2=time.process_time_ns()
                need(answers==ref,arm)
                out.writerow(('lookup',p,rep,arm,len(ref),t2-t1,w2-w1,t1-t0,stamp))
        sys.stdout.flush()
    # A real online scheduling loop with one 8-byte consumer slot. No numerical reseal.
    for j,p in enumerate(D['NEW']):
        b,g,pin,truth=source(p);ev=D['trace'](p,'test12');n=len(ev)
        words=bytearray(8)
        fmt=struct.Struct('>Q')
        evhash=H(b''.join(struct.pack('>IH',t,x)for t,x in ev)).hex()
        def sink(i,s,f,y,x):
            if y is None:raise ValueError('drop')
            fmt.pack_into(words,0,W._slot(*y))
        for rep in range(4):
            for arm in (['v35clean','rapid'] if (rep+j)%2==0 else ['rapid','v35clean']):
                server.quick=bindings[arm]
                a=time.process_time_ns();t=time.perf_counter_ns()
                r=server.online(iter(ev),(b,g,pin),'eager384',1,2,sink)
                m=time.perf_counter_ns()-t;cpu=time.process_time_ns()-a
                need(r['peak']<=704 and int.from_bytes(words,'big')==W._slot(*truth[ev[-1][1]]),'end')
                out.writerow(('loop',p,rep,arm,n,cpu,m,0,evhash));sys.stdout.flush()
if __name__=='__main__':trial()
