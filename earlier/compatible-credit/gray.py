"""Medium-size exact validation. Stream Gray signs with higher-index fields.
72 CPU seconds hard budget across sizes. Pilot n=12 plus n=20 cost estimate."""
import time,json,resource,runpy
G=runpy.run_path('graph.py')
make=runpy.run_path('fixtures.py')['make']
def gray(p,deadline):
    c=p['c'];n=len(c);u=p['U'];dot=G['dot']
    v=[x-sum(col) for x,col in zip(p['v'],zip(*u))]
    z=dot(v,v);s=-sum(c)
    # Immediately before flip j, only bit j-1 is plus among lower signs.
    # Maintain v0 dot u_j plus higher contributions; lower terms are fixed
    # when needed. All signs initially minus.
    low=[[dot(x,y) for y in u[:i]] for i,x in enumerate(u)]
    h=[dot(p['v'],u[j])-sum(low[i][j] for i in range(j+1,n))-sum(low[j])+
       (2*low[j][j-1] if j else 0) for j in range(n)]
    winners={s:(z,0)}
    start=time.process_time()
    for t in range(1,1<<n):
        if not t%262144 and time.process_time()>deadline:raise TimeoutError(n)
        bit=t&-t;j=bit.bit_length()-1
        change=-2 if t&(bit<<1) else 2
        z+=2*change*h[j]
        s+=change*c[j]
        if s not in winners or winners[s][0]<z:winners[s]=(z,t^(t>>1))
        for i,w in enumerate(low[j]):h[i]+=change*w
    for s,(z,mask) in winners.items():
        sign=[1 if mask&(1<<i) else -1 for i in range(n)]
        direct=sum((x+sum(a*b for a,b in zip(sign,col)))**2 for x,col in zip(p['v'],zip(*u)))
        if (direct,dot(sign,c))!=(z,s):raise AssertionError((n,s,z))
    return winners,time.process_time()-start
def run():
    from math import isqrt
    deadline=time.process_time()+72;records=[];cpu=[];last=0
    for n in (12,20,24):
        p=make('dense',n,317)
        if n>12 and time.process_time()+last*(1<<(n-prev))*1.6>deadline:
            cpu.append(dict(n=n,deferred=True));break
        try:table,last=gray(p,deadline)
        except TimeoutError:cpu.append(dict(n=n,timeout=True));break
        prev=n;cpu.append(dict(n=n,cpu_s=last,peak_kib=resource.getrusage(0).ru_maxrss))
        T=max(isqrt(z)+(isqrt(z)**2<z)-s for s,(z,k) in table.items())
        for D in (T-1,T,T+max(1,T//8)):
            q,mask=max((z-(D+s)**2,k) for s,(z,k) in table.items())
            a,stat=G['search'](p,D,256)
            if a<q:raise AssertionError((p['id'],a,q))
            if n==12:
                answers,_=runpy.run_path('truth.py')['oracle'](p)
                if [z for d,z,k in answers if d==D]!=[q]:raise AssertionError('pilot')
            records.append(dict(n=n,D=D,id=p['id'],exact=q,mask=mask,upper=a,states=stat['peak'],nodes=stat['generated'],
              vertices=1<<n,lower_updates=(1<<n)-n-1))
    return records,cpu
if __name__=='__main__':
    for name,d in zip(['gray.json','gray-time.json'],run()):
        with open(name,'x') as f:json.dump(d,f,sort_keys=True,indent=2)

