"""Check finite horizon witnesses and compare a second, event-based clock."""
from collections import deque
import csv,io,hashlib,struct,runpy,sys
from pathlib import Path
R=Path(__file__).resolve().parent
V=runpy.run_path(str(R/'verify.py'))
audit,need=V['audit'],V['need']


def tick(ts,op,stream=False,fixed=1,per=2,eager=False):
    """Tick-level reference for short controls only. Pop before arrival before dispatch."""
    B,Q,W=(384,704,768) if stream else (64,384,128)
    if eager:W=0
    fifo=deque();active=deque();t=0;m=len(ts);out=[None]*m
    i=peak=served=rejected=late=batches=max_delay=0
    while i<m or fifo or active:
        while active and active[0][0]==t:
            finish,s,j=active.popleft();bad=t-ts[j]>2048
            out[j]=(s,t,2 if bad else 0)
            served+=not bad;late+=bad
            if not bad:max_delay=max(max_delay,t-ts[j])
        if i<m and ts[i]+1==t:
            occ=len(fifo)+(len(active) if stream else 0)
            if occ==Q:
                out[i]=(t,t,1);rejected+=1
            else:
                fifo.append(i);peak=max(peak,occ+1)
            i+=1
        if not active and t>=op and fifo and (len(fifo)>=B or i==m or t>=ts[fifo[0]]+1+W):
            n=min(B,len(fifo));batches+=1
            for j in range(1,n+1):
                active.append((t+fixed+per*(j if stream else n),t,fifo.popleft()))
        t+=1
    signature=hashlib.sha256(b''.join(struct.pack('>IIB',*v) for v in out)).hexdigest()
    return dict(offered=m,batches=batches,served=served,rejected=rejected,late=late,
                peak=peak,max_delay=max_delay,end=t-1,clock=signature)


def witness():
    series=[
        [0],[0,1+128,1+768],[0,128,896],[0,127,895],
        [2*i+(i//64) for i in range(769)],
        [2*i+(i//384) for i in range(1155)],
        [2*i+((i//383)*805) for i in range(1411)],
        [4*i+(i//16)*12 for i in range(159)],
        [2*i for i in range(5000)],
        [2*i+((i//41)*131) for i in range(4097)]]
    # EOS before open, both timeout edges, release ties, full and short groups,
    # rejection during active issue, and a deliberately overloaded late control.
    for s,ts in enumerate(series):
        for stream,early in [(False,False),(True,False),(True,True)]:
            for fixed,per in [(1,2),(5,2),(1,4)]:
                kw=dict(stream=stream,eager=early,fixed=fixed,per=per)
                a=audit(ts,134,**kw);b=tick(ts,134,**kw)
                need(a==b,('tick',s,kw,a,b))
    return len(series)*9


def horizon(opening):
    return 704+sum(min(384,(d+1)//2) for d in range(opening,1407))


def main(record):
    checked=witness();print('Event controls',checked,flush=True)
    cases=[]
    def test(mode,n,op,c,loss,rate=False):
        tv=[2*i+i//384 for i in range(n)] if rate else range(0,2*n,2)
        r=audit(tv,op,stream=mode!='batch64',fixed=c,eager=mode=='eager')
        need(r['rejected']==loss and r['served']==n-loss and r['late']==0,(mode,n,op,c,loss,r))
        cases.append(dict(policy=mode,arrival='slack384' if rate else 'two',opening=op,fixed=c,**r))
        return r
    for m,c,h,lat in [('batch64',1,41024,903),('stream384',1,246464,1411),('stream384',5,49856,1419)]:
        a=test(m,h,134,c,0);test(m,h+1,134,c,1)
        need(a['max_delay']==lat and a['peak']==(384 if m=='batch64' else 704),'tight')
    a=test('stream384',49152,134,5,0)
    need((a['peak'],a['max_delay'])==(702,1409),'paid')
    test('stream384',248832,134,1,4)
    a=test('stream384',248832,134,1,0,True)
    need(a['peak']==384 and a['max_delay']==770,'rate')
    for op,h in [(129,389376),(130,389311),(131,389246),(134,389047)]:
        need(horizon(op)==h,'sum')
        for n in (h,h+1,390144):
            a=test('eager',n,op,1,max(0,(n-h+768)//769))
            need(a['peak']==704 and a['max_delay']==1411,'eager')
    for n in [248832,389816,389817,1000000]:
        test('eager',n,134,1,max(0,(n-horizon(134)+768)//769))
    out=io.StringIO();w=csv.DictWriter(out,fieldnames=list(cases[0]),lineterminator='\n')
    w.writeheader();w.writerows(cases);p=R/'stress.csv';b=out.getvalue().encode('ascii')
    if record:
        with p.open('xb') as f:f.write(b)
    need(p.read_bytes()==b,'stress mismatch')
    print('PASS',len(cases),'clock tests',hashlib.sha256(b).hexdigest())


if __name__=='__main__':
    need(sys.argv[1:] in [[],['--record']],'usage')
    main(bool(sys.argv[1:]))
