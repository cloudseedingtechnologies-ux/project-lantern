"""Follow-up capacity audit. Account for the previous batch being in service when more work arrives."""
from pathlib import Path
import sys
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
import service as S,combined as L
from service import batches,inputs,traces,store,table,need,H,chunks,Counter,OrderedDict,LIMIT,D
from bisect import bisect_left
import json
MODES=('direct','w16','t16','w64','t64')
def test(kind,s,name,ev,sty,pol,mode,setup,plan=None):
    # The second (arrival) queue shares the first queue's 64 grouping heads. A batch
    # needs the grouping heads only during service. Both sets of 8-byte slots are priced.
    isf=kind=='firefly';w=int(mode[1:])if mode!='direct'else 0
    queue=(16*(w+1)+128)if w else 0
    # Direct mode uses 1 slot in scratch.
    if isf:
        packet,expected,raw=setup
        a=S.Cache(packet,expected,s,int(sty),pol,mode)
        fixed=S.TOP+1024+1152+128+queue
        cap=(LIMIT-fixed)//18;a.cells=cap
        opening=S.TOP+32
    else:
        top,body,grids=setup
        fixed=len(top)+1024+192+24+queue;cap=(LIMIT-fixed)//18
        need(cap>=chunks(284),'cells')
        opening=len(top)
    cache=OrderedDict();used=old=bits=count=peak=0
    tlist=[x[0]for x in ev];lat=[];pending=0;dt=[];external=opening
    prev=prevprev=miss=hits=billing=completed=bat=bad=write=bound=0
    answers=bytearray()
    for at,b in (batches(ev,mode) if plan is None else plan(ev,mode)):
        # Worst logical pressure over the interval of this batch. At equality release first.
        n=len(b)
        if prevprev>b[0][0]:bad+=1
        bat+=1
        q={};delta=n+1+(n if plan else 0);last=None
        for i,(_,x) in enumerate(b):q.setdefault(x//32,[]).append((i,x%32))
        size=6 if isf else 8
        out=bytearray(n*size)
        if isf:a.cost=delta
        for j in sorted(q):
            if isf:
                data,last=a.page(j,last)
                for i,z in q[j]:out[6*i:6*i+6]=data[6*z:6*z+6]
                continue
            if count%64==0:old,bits=bits,0
            seen=(old|bits)>>j&1;count+=1;bits|=1<<j
            if j in cache:
                cache.move_to_end(j);v=cache[j];hits+=1
            else:
                end,u,root=L.struct.unpack_from('>H32s32s',top,66*j)
                start=int.from_bytes(top[66*j-66:66*j-64],'big')if j else 0
                v=body[start:end]
                need(u==grids[j][0]==v[8:40]and H(v)==root,'binding')
                delta+=3+(len(v)+63)//64;miss+=1;external+=len(v)
                if pol=='always' or seen:
                    while used+chunks(len(v))>cap:
                        _,z=cache.popitem(last=False);used-=chunks(len(z))
                    cache[j]=v;used+=chunks(len(v));write+=len(v);peak=max(peak,used)
            data=L.unpack(v,v[8:40])
            for i,z in q[j]:
                r=data[z];need(r==grids[j][2][z],'label')
                out[8*i:8*i+8]=L.W._slot(*r).to_bytes(8,'little')
        if isf:delta=a.cost
        answers+=out
        need(delta<=(17 if plan else 16)*n+1,'price')
        if plan:
            est=1+2*n+7*len(q)+8*len({j//8 for j in q})
            need(delta<=est,'group upper')
        start=max(prev,at)
        finish=start+delta;billing+=delta
        pending=max(pending,bisect_left(tlist,finish)-completed)
        bound=max(bound,n)
        completed+=n
        dt.extend(at-t for t,j in b)
        lat.extend(finish-t for t,j in b)
        prevprev,prev=prev,finish
    if isf:
        need(answers==b''.join(raw[j*6:j*6+6]for t,j in ev),'output')
        c=a.c;miss=c['page_reads'];hits=c['page_hits'];write=c['retained_writes'];peak=c['peak_cells']
        external+=c['directory_bytes']+c['page_bytes']
    limit=2*(w+1) if w else 1
    # A ring may pack multiple ready batches. Price an additional per-batch descriptor
    # in scratch only for <=2 batches. Declare any multi-batch spill out of contract.
    ready=pending<=limit and (bad==0 if w else True)
    late=sum(x>D for x in lat)
    need(peak<=cap and completed==len(ev),'length')
    return dict(test=kind,trace=name,width=sty,policy=pol,mode=mode,rows=completed,batches=bat,
        queue=queue,slots=limit,live=pending,extra_batches=bad,capacity_ok=int(ready),reserved=fixed+cap*18,
        max_batch=bound,pages=miss,hits=hits,opening=opening,external=external,retained_writes=write,peak_cells=peak,
        service=billing,p99=sorted(lat)[(99*len(lat)-1)//100],max_finish=max(lat),max_wait=max(dt),late=late,
        eligible=int(ready and not late),output=H(answers).hex())
def run():
    s=inputs();out=[];digests={}
    raw=(R/'data/rows.bin').read_bytes();roots=json.loads((R/'data/roots.json').read_bytes())
    for w in (0,32):
        tag='b'+str(w)
        t=(R/'data'/(tag+'.bin')).read_bytes(),(bytes.fromhex(roots[tag]),H(raw)),raw
        for name,ev in traces(s):
            for p in S.POL:
                for m in MODES:
                    out.append(test('firefly',s,name,ev,str(w),p,m,t))
    g=L.src()
    for v in ('adaptive','flat'):
        t=(*L.layout(g,v),g)
        for name,ev in L.events(s):
            for p in ('always','selective'):
                for m in MODES:
                    out.append(test('lantern',s,name,ev,v,p,m,t))
    for a in out:
        k=(a['test'],a['trace'])
        need(a['output']==digests.setdefault(k,a['output']),'equal outputs')
    store('bounded.csv',table(out))
    print('PASS bounded',len(out),sum(a['eligible']for a in out))
if __name__=='__main__':run()
