"""Replay online stage requests against a striped temporary file. No future-state lookahead."""
import os,tempfile
from wire import check
from packet import PAGE

def full(blob):
    # Value blocks in refinement-major order, newest page first.
    return blob[:11*PAGE]+b''.join(blob[m*PAGE:(m+1)*PAGE] for i in range(3)
        for j in (3,2,1,0) for m in [11+3*j+i])
def regions(ids,gap):
    out=[]
    for i in sorted(ids):
        if out and i-out[-1][1]<=gap:out[-1][1]=i+1
        else:out.append([i,i+1])
    return out
def replay(buf,label,mode,pct,path):
    with tempfile.TemporaryFile() as f:
        f.write(full(buf));f.flush()
        for prefetch in range(13):
            for price in [0,1,12]:
                cache={};cost=calls=0
                def read(start,end):
                    nonlocal cost,calls
                    payload=os.pread(f.fileno(),(end-start)*PAGE,start*PAGE)
                    check(len(payload)==(end-start)*PAGE)
                    cost+=end-start;calls+=1
                    for j in range(start,end):
                        sub=payload[(j-start)*PAGE:(j-start+1)*PAGE]
                        idx=j if j<11 else 11+3*(3-(j-11)%4)+(j-11)//4
                        check(sub==buf[idx*PAGE:(idx+1)*PAGE])
                        cache[j]=sub
                read(0,11+prefetch)
                for s in path:
                    needed={11+4*b+(3-j) for j,n in enumerate(s) for b in range(n)}
                    missing=needed-set(cache)
                    if price==12 and missing:
                        # V66 prefix reference fills any skipped blocks from the current end.
                        read(max(cache)+1,max(missing)+1)
                    else:
                        for start,end in regions(missing,price):read(start,end)
                    check(needed<=cache.keys())
                check(cost>=11+sum(path[-1]))
                yield dict(label=label,mode=mode,pct=pct,prefetch=prefetch,
                           policy={0:'ranges',1:'bridge1',12:'prefix'}[price],blocks=cost,calls=calls)
