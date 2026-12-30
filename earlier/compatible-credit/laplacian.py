"""Exploratory addendum. Witness plus signed Laplacian test.
No use of the blind suite. Integer arithmetic throughout."""
from pathlib import Path
import csv,io,json,sys,time,tracemalloc
from itertools import product

def index(i,j):
    return i*(i+1)//2+j if i>=j else j*(j+1)//2+i

def psd(A,n,stats):
    """Overwrites the packed lower triangle by scaled Schur complements."""
    prev=1
    for k in range(n):
        p=A[index(k,k)]
        if p<0:return False
        if p==0:
            if any(A[index(i,k)] for i in range(k+1,n)):return False
            continue
        stats['pivots']+=1
        for i in range(k+1,n):
            for j in range(k+1,i+1):
                h=index(i,j)
                t=p*A[h]-A[index(i,k)]*A[index(j,k)]
                z,r=divmod(t,prev)
                if r:raise AssertionError('non-exact division')
                stats['bits']=max(stats['bits'],abs(z).bit_length())
                stats['numerator']=max(stats['numerator'],abs(t).bit_length())
                stats['schur']+=1
                A[h]=z
        prev=p
    return True

def solve(p,D,slack):
    U,c,v=p['U'],p['c'],p['v']
    n=len(c)
    if n<1 or n!=len(U) or not v or any(len(u)!=len(v) for u in U):raise ValueError('shape')
    if not all(type(x)==int for u in [v,c,*U,[D]] for x in u):raise ValueError('integer model')
    if D<sum(map(abs,c)):raise ValueError('negative credit')
    dot=lambda x,y:sum(a*b for a,b in zip(x,y,strict=True))
    t=dict(flips=0,checks=0,schur=0,pivots=0,bits=0,numerator=0)
    base=dot(v,v)-D*D
    A=[0]*(n*(n+1)//2)
    z=[1]*n
    for i in range(n):
        base+=dot(U[i],U[i])-c[i]*c[i]
        A[index(i,i)]=dot(U[i],v)-D*c[i]
        if A[index(i,i)]<0:z[i]=-1
        for j in range(i):A[index(i,j)]=dot(U[i],U[j])-c[i]*c[j]
    def margin(i):
        return z[i]*(A[index(i,i)]+sum(z[j]*A[index(i,j)] for j in range(n) if i!=j))
    # Improving any one sign is a heuristic. No proof depends on its success.
    for _ in range(n):
        changed=False
        for i in range(n):
            t['checks']+=1
            if margin(i)<0:
                z[i]*=-1;t['flips']+=1;changed=True
        if not changed:break
    Q=base+2*sum(z[i]*(A[index(i,i)]+sum(z[j]*A[index(i,j)] for j in range(i))) for i in range(n))
    t.update(witness=Q,mask=sum((a>0)<<i for i,a in enumerate(z)),upper=None)
    if Q>0:return t
    S=4*n if slack else 1
    for i in range(n):A[index(i,i)]=S*margin(i)-(Q if slack else 0)
    for i in range(n):
        for j in range(i):A[index(i,j)]*=-S*z[i]*z[j]
    t['bits']=max(abs(a).bit_length() for a in A)
    if psd(A,n,t):t['upper']=0 if slack else Q
    return t

def physical(p,D,m):
    sign=lambda i:1 if m>>i&1 else -1
    return sum((v+sum(x*sign(i) for i,x in enumerate(col)))**2 for v,col in zip(p['v'],zip(*p['U'])))-(D+sum(sign(i)*x for i,x in enumerate(p['c'])))**2

def control():
    # Independent criterion for order three: all principal minors.
    tested=0
    for a,b,c,d,e,f in product(range(-2,3),repeat=6):
        truth=min(a,c,f,a*c-b*b,a*f-d*d,c*f-e*e,a*c*f+2*b*d*e-a*e*e-c*d*d-f*b*b)>=0
        t=dict(schur=0,pivots=0,bits=0,numerator=0)
        if psd([a,b,c,d,e,f],3,t)!=truth:raise AssertionError((a,b,c,d,e,f))
        tested+=1
    tiny=dict(v=[-1,2,2,1,1],U=[[1,1,0,0,0],[-1,0,0,0,0]],c=[0,0])
    vals=[physical(tiny,4,i) for i in range(4)]
    assert max(vals)==0 and solve(tiny,4,True)['upper'] is None
    out={'minor_checks':tested,'indefinite':dict(p=tiny,D=4,scores=vals)}
    for n in (4,8,16,32):
        l=1 if n in (8,32) else 2
        a={4:2,8:4,16:4,32:8}[n]
        v=[a]*(l*n)+[0]*(64-l*n)
        U=[[a if j//l==i else 0 for j in range(64)] for i in range(n)]
        p=dict(v=v,c=[1]*n,U=U)
        t=solve(p,2*n,False)
        if t['upper']!=0 or t['pivots']!=1:raise AssertionError(n)
        out[str(n)]=t
    return out

def run():
    P={p['id']:p for p in map(json.loads,open('original.jsonl'))}
    out=io.StringIO()
    writer=None
    for row in map(json.loads,open('original-truth.jsonl')):
        p=P[row['id']];D=row['D']
        for scaled in (False,True):
            t=solve(p,D,scaled)
            if physical(p,D,t['mask'])!=t['witness'] or t['witness']>row['exact']:raise AssertionError(row)
            if t['upper'] is not None and t['upper']<row['exact']:raise AssertionError((row,t))
            obj=dict(row=row['row'],id=row['id'],D=D,exact=row['exact'],slack=int(scaled),**t)
            if writer is None:
                writer=csv.DictWriter(out,fieldnames=list(obj),lineterminator='\n')
                writer.writeheader()
            writer.writerow(obj)
    return {'laplacian.csv':out.getvalue(),'laplacian.json':json.dumps(control(),indent=2,sort_keys=True)+'\n'}

if __name__=='__main__':
    start=time.process_time()
    for k,v in run().items():
        if sys.argv[1:] == ['--write']:
            with open(k,'x') as f:f.write(v)
        elif v!=Path(k).read_text():raise AssertionError(k)
    print('PASS Laplacian supplement. CPU seconds',time.process_time()-start)

