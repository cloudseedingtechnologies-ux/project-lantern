"""Second implementation of the chosen proof search. Iterative with a
contiguous 200-word array for n<=16, fixed input guards and no DP allocation.
Python interpreter and scalar temporaries are measured separately."""
from array import array
import time,tracemalloc,resource,io,csv,json,runpy,sys
from pathlib import Path

def entry(i,j):
    return i*(i-1)//2+j if i>j else j*(j-1)//2+i
def compact(p,D):
    U=p['U'];v=p['v'];c=p['c'];n=len(c);d=len(v)
    if (not 1<=n<=16 or len(U)!=n or not 1<=d<=64 or type(D)!=int or D<0 or D>256
        or any(len(row)!=d for row in U) or any(type(x)!=int or abs(x)>5 for row in U for x in row)
        or any(type(x)!=int or abs(x)>3 for x in c) or any(type(x)!=int or abs(x)>3 for x in v)):
        raise ValueError('outside checked range')
    if D<sum(abs(x) for x in c):return False,None,0,0
    # 0..119 interactions, 120..135 fields, 136..151 mutable fields,
    # 152..167 row capacities, 168..199 pending mask and base pairs.
    W=array('q',[0])*200
    if W.itemsize!=8:raise ValueError('64-bit storage required')
    C=sum(x*x for x in v)-D*D
    for i in range(n):
        C+=sum(x*x for x in U[i])-c[i]*c[i]
        W[120+i]=sum(v[k]*U[i][k] for k in range(d))-D*c[i]
        for j in range(i):
            W[entry(i,j)]=sum(U[i][k]*U[j][k] for k in range(d))-c[i]*c[j]
    mask=(1<<n)-1;live=mask;plus=0
    best=None;visits=0;stack=0;peak=1
    while True:
        visits+=1
        if visits>256:return False,None,256,peak
        for i in range(n):
            if not (live>>i&1):continue
            x=W[i+120];r=0
            for j in range(n):
                if i==j:continue
                e=W[entry(i,j)]
                if live>>j&1:r+=abs(e)
                else:x+=e if plus>>j&1 else -e
            W[i+136]=x;W[i+152]=r
        while live:
            for i in range(n):
                if live>>i&1 and abs(W[i+136])>=W[i+152]:break
            else:break
            z=1 if W[136+i]>=0 else -1
            C+=2*z*W[136+i];live^=1<<i
            if z>0:plus|=1<<i
            for j in range(n):
                if live>>j&1:
                    a=W[entry(i,j)];W[136+j]+=a*z;W[152+j]-=abs(a)
        H=L=C;score=-1
        for i in range(n):
            if not live>>i&1:continue
            x=abs(W[i+136]);r=W[i+152]
            if r>score:k=i;score=r
            H+=2*x+r;L+=2*x;W[i+152]=x
            for j in range(i):
                if live>>j&1:
                    e=W[entry(i,j)]
                    if (W[i+136]<0)!=(W[j+136]<0):e=-e
                    L+=2*e
                    if e<0:
                        payment=min(-e,W[i+152],W[j+152])
                        W[i+152]-=payment;W[j+152]-=payment;H-=4*payment
        if L>0:return False,None,visits,peak
        if H<=0:
            best=H if best is None else max(best,H)
            if stack==0:return True,best,visits,peak
            stack-=1;z=W[168+2*stack];C=W[169+2*stack];live=z&mask;plus=z>>n
            continue
        if stack>=16 or visits+stack+2>256:return False,None,visits,peak
        live^=1<<k
        x=W[136+k]
        W[168+2*stack]=live|((plus if x>=0 else plus|(1<<k))<<n)
        W[169+2*stack]=C-2*abs(x)
        if x>=0:plus|=1<<k
        C+=2*abs(x);stack+=1;peak=max(peak,1+stack)
def measure():
    graph=runpy.run_path('graph.py')
    fp=io.StringIO();w=csv.writer(fp,lineterminator='\n')
    w.writerow('suite,row,geometry,n,pass,upper,nodes,active_plus_pending,array_bytes,cpu_ns,graph_traced_bytes,compact_traced_bytes,rss_kib'.split(','))
    for suite in ['original','blind']:
        P={r['id']:r for r in map(json.loads,open(suite+'.jsonl'))}
        for r in map(json.loads,open(suite+'-truth.jsonl')):
            p=P[r['id']];D=r['D']
            t=time.process_time_ns();ok,b,n,peak=compact(p,D)
            elapsed=time.process_time_ns()-t
            tracemalloc.start()
            z,cost=graph['search'](p,D,256)
            ma=tracemalloc.get_traced_memory()[1];tracemalloc.stop()
            tracemalloc.start()
            repeat=compact(p,D)
            mb=tracemalloc.get_traced_memory()[1];tracemalloc.stop()
            if ok!=(z<=0) or ok!=(r['exact']<=0) or (ok and (b!=z or b<r['exact'])) or repeat!=(ok,b,n,peak):
                raise AssertionError((suite,r,z,repeat))
            w.writerow([suite,r['row'],p['kind'],p['n'],int(ok),b,n,peak,1600,elapsed,ma,mb,resource.getrusage(0).ru_maxrss])
    return fp.getvalue()
if __name__=='__main__':
    value=measure()
    with open('compact.csv','x') as f:f.write(value)
