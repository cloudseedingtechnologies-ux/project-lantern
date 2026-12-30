"""One refinement of extension.py, with the original files left intact.

python3 -IBS quotient.py result_v1 <new-output-directory>

Each successful quotient check appends a marker 0 to a four-integer
congruence witness. This means a bounded enumeration using the existing
G_0 row. No parent archive code is imported.
"""
from collections import Counter
from hashlib import sha256
from math import gcd,lcm
from pathlib import Path
import gzip
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from extension import anchor,bound,check,digest,extra,integer_data,proof,schedule

CAP=8192
V1_POS='25d820f877aca81e6f2324806aa8247853616c858407f03379628ed42d8a82a7'

def crossing(A,B,M,x,y):
    """Consider only adjacent Euclidean relations around the change of dominant term."""
    h=gcd(A,B,M)
    N=M//h
    g=gcd(A//h,N)
    L=N//g
    r,s=L,0
    t,u=((B//h)*pow(A//(h*g),-1,L))%L,-g
    while t and t*x>abs(u)*y:
        q,v=divmod(r,t)
        r,t,s,u=t,v,u,s-q*u
    rows=[(r,s,t,u)]
    if t:
        q,v=divmod(r,t)
        rows.append((t,u,v,s-q*u))
    def cost(row):
        r,s,t,u=row
        w=(abs(r)*x+abs(s)*y)//N
        h=(abs(t)*x+abs(u)*y)//N
        return (2*w+1)*(2*h+1),w,h,row,N
    return min(map(cost,rows))

def attempt(a,k,d,p):
    """Return a witness, outcome, box size, and number of nonzero cases inspected."""
    n=(d+1)*p
    Z=bound(a,k,d,p,d+1)
    G,_=integer_data(a,d,p,d+1)
    T=a**n*extra(a,n-1)
    M=a**(n+1)*extra(a,n)
    check(M%T==0)
    D0,z0=integer_data(a,d,p,-1)
    D1,z1=integer_data(a,d,p,-2)
    x=bound(a,k,d,p,-1)//D0
    y=bound(a,k,d,p,-2)//D1
    c0=anchor(z0,k,M)
    c1=anchor(z1,k,M)
    if Z>=lcm(G,T//gcd(c0,c1,T)):
        return None,'transfer',0,0
    A,B=c0*D1,c1*D0
    # Conservative search cutoff. No impossibility claim follows from it.
    if 2*x*y>CAP*(M//gcd(A,B,M)):
        return None,'screen',0,0
    count,w,h,rows,N=crossing(A,B,M,x,y)
    if count>CAP:
        return None,'cap',count,0
    r,s,t,u=rows
    check(abs(r*u-s*t)==N and (r*A+s*B)%M==0 and (t*A+u*B)%M==0)
    DG,zG=integer_data(a,d,p,0)
    cG=anchor(zG,k,T)
    g=gcd(c0*DG,T)
    beta=pow(c0*DG//g,-1,T//g)*cG*D0%T
    threshold=g*(Z//DG)
    tests=0
    for i in range(w+1):
        for j in range(-h if i else 1,h+1):
            X=u*i-s*j
            Y=-t*i+r*j
            if abs(X)>x or abs(Y)>y:
                continue
            tests+=1
            z=beta*X%T
            if min(z,T-z)<=threshold:
                return None,'survivor',count,tests
    return list(rows)+[0],'quotient',count,tests

def compact(data):
    return (json.dumps(data,separators=(',',':'),sort_keys=True)+'\n').encode('ascii')

def summary(got):
    return dict(positive=len(got),signed=1+2*len(got),positive_sha256=digest(got),
                first_missing=next(i for i in range(1,len(got)+2) if i not in got))

def run(src,dst):
    got={a<<(149-k) for a,k,*_ in map(json.loads,gzip.open(src/'rows.jsonl.gz','rb'))}
    check(digest(got)==V1_POS and len(got)==27645)
    dst.mkdir(mode=0o700)
    results={}; intervals=[]; special={}
    for name,first,last in [('extra',1,4095),('newstride',4097,10921)]:
        before=set(got)
        totals=Counter(); failures=[]; peak=0
        path=dst/(name+'.jsonl.gz')
        with path.open('xb') as raw:
            with gzip.GzipFile(fileobj=raw,filename='',mode='wb',compresslevel=6,mtime=0) as out:
                for a in range(first,last+1,2):
                    lowest=None
                    for k in range(149,63,-1):
                        if a>1<<(k-64):
                            break
                        tick=a<<(149-k)
                        if tick in before:
                            lowest=k
                            continue
                        totals['attempted']+=1
                        u,v=schedule(a,k)
                        margin,phase=proof(a,k,12,v)
                        size=tests=0
                        if margin is None:
                            margin,phase,size,tests=attempt(a,k,12,v)
                        if margin is not None:
                            near,how=proof(a,k,6,u)
                            if near is None:
                                phase='midpoint_'+how
                                margin=None
                        if margin is None:
                            failures.append([a,k,phase,size,tests])
                            totals['failure_'+phase]+=1
                            break
                        check(tick not in got)
                        got.add(tick)
                        lowest=k
                        totals['success_'+phase]+=1
                        totals['total_box_size']+=size
                        totals['inspected']+=tests
                        peak=max(size,peak)
                        entry=[a,k,u,near,v,margin]
                        if tick in (3823,3833,3847,3917,4001,4093,4095,4097,4101):
                            special[tick]=[entry,size,tests]
                        out.write(compact(entry))
                    if lowest is not None:
                        intervals.append([a,lowest])
        (dst/(name+'_failures.json')).write_bytes(compact(failures))
        results[name]=dict(first_odd=first,last_odd=last,stats=dict(totals),max_box=peak,
                           positive_added=len(got-before),combined=summary(got),
                           compressed_sha256=sha256(path.read_bytes()).hexdigest())
        print(name, json.dumps(results[name],sort_keys=True),flush=True)
    rebuilt={a<<(149-k) for a,k0 in intervals for k in range(k0,150)}
    check(rebuilt==got)
    results['cap']=CAP
    results['schema']='[a,k,p6,w6,p12,w12] with optional final 0 in w12 for quotient enumeration'
    (dst/'examples.json').write_bytes(compact(special))
    (dst/'intervals.json').write_bytes(compact(intervals))
    (dst/'summary.json').write_bytes(compact(results))

if __name__=='__main__':
    check(len(sys.argv)==3)
    run(Path(sys.argv[1]),Path(sys.argv[2]))
