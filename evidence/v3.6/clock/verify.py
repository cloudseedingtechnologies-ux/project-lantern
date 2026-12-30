"""Independent offline clock. No payloads, numerical labels or online code."""
from bisect import bisect_right
from hashlib import sha256
from struct import pack


def need(value, why):
    if not value:
        raise ValueError(why)


def audit(times, opening, stream=False, fixed=1, per=2, eager=False):
    """Reconstruct admission by the rank of the active batch's completed items.

    times are the original visible offer times, prior to ingress. The interval
    (last dispatch, server free] is evaluated in one group. After that there is
    no service in progress and all arrivals through the next trigger fit.
    """
    B, Q, W = (384,704,768) if stream else (64,384,128)
    if eager:W=0
    need(type(opening) is int and opening>=0 and type(fixed) is int and
         fixed>=1 and type(per) is int and per>=1,'clock parameters')
    ts=list(times)
    need(ts and all(type(t) is int for t in ts) and ts[0]>=0 and
         all(y>=x+2 for x,y in zip(ts,ts[1:])), 'times')
    ready=[t+1 for t in ts]
    m=len(ts)
    out=[None]*m
    q=[]  # indexes retained for the external observer only
    first=0
    free=opening
    prior_size=prior_start=0
    batches=served=rejected=late=peak=max_delay=0
    while first<m or q:
        # During opening and the preceding service, count successful
        # admissions from the exact number of outputs not yet committed.
        after=bisect_right(ready,free,first)
        for i in range(first,after):
            active=0
            if stream and prior_size:
                done=max(0,(ready[i]-prior_start-fixed)//per)
                active=prior_size-done
                need(0<=active<=prior_size,'active')
            if len(q)+active==Q:
                out[i]=pack('>IIB',ready[i],ready[i],1)
                rejected+=1
            else:
                q.append(i)
                need(len(q)+active<=Q,'capacity')
                peak=max(peak,len(q)+active)
        first=after
        if not q and first==m:
            break
        if len(q)>=B:
            start=free
        else:
            # At idle, first+missing-1 is the rank of the last offer
            # needed to launch a full batch. End flush is a real trigger.
            oldest=q[0] if q else first
            cut=min(ready[oldest]+W,ready[min(m-1,first+B-len(q)-1)])
            start=max(free,cut)
            after=bisect_right(ready,start,first)
            q.extend(range(first,after))
            need(len(q)<=B,'idle occupancy')
            peak=max(peak,len(q))
            first=after
        n=min(B,len(q))
        batches+=1
        prior_size,prior_start=n,start
        free=start+fixed+per*n
        need(n>0 and ready[q[n-1]]<=start,'batch')
        for j,i in enumerate(q[:n],1):
            finish=start+fixed+per*j if stream else free
            delay=finish-ts[i]
            on_time=delay<=2048
            if on_time:
                served+=1
                max_delay=max(max_delay,delay)
            else:
                late+=1
            out[i]=pack('>IIB',start,finish,0 if on_time else 2)
        del q[:n]
    need(served+rejected+late==m and None not in out,'balance')
    return dict(offered=m,batches=batches,served=served,rejected=rejected,late=late,
                peak=peak,max_delay=max_delay,end=free,clock=sha256(b''.join(out)).hexdigest())
