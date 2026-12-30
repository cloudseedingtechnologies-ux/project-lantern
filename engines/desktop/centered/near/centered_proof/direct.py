"""Independent direct checks at selected ticks. Python standard library only.

Run from this directory: python3 -IBS direct.py result_v1 result_v2 direct_records
No imports from the search implementation or reader. All matrix entries and
test comparisons use integers or fractions. Outputs include direct matrices
for 127 and 3823, encoded as signed hexadecimal integers in compressed JSON.
"""
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
from math import comb, factorial as fact, gcd, lcm
from pathlib import Path
import gzip
import json
import sys

P=1000000007
C=1<<64
TICKS=(1,113,127,169,171,191,255,341,343,681,683,1365,1367,2729,2731,
       3823,3847,4001,4093,4095,4097,4176,5457,1<<85,3<<81)
SAVE=(127,3823)

def require(flag):
    if not flag:
        raise ArithmeticError('direct check failed')

def compact(data):
    return (json.dumps(data,separators=(',',':'),sort_keys=True)+'\n').encode('ascii')

def product(a,b):
    z=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        if x:
            for j,y in enumerate(b):
                z[i+j]+=x*y
    return z

@cache
def shifted(d,p,label):
    """Binomial expansion in powers of v at each j+v."""
    powers=[p]* (d+1)
    if label=='L':
        powers[d//2]+=1
    elif label!='W':
        powers[int(label)]-=1
    n=sum(powers)
    m=min(powers)
    den=lcm(*range(1,n+2))
    integral=0
    table=[]
    for j in range(d+1):
        f=[1]
        for root,e in enumerate(powers):
            f=product(f,[(j-root)**(e-s)*comb(e,s) for s in range(e+1)])
        require(len(f)==n+1 and f[-1]==1 and not any(f[:m]))
        if j<d:
            # Integral on [j,j+1], constant sign on its open interior.
            integral+=abs(sum(val*(den//(r+1)) for r,val in enumerate(f)))
        table.append(tuple(fact(r)*f[r] for r in range(m,n+1)))
    return n,m,table,Q(integral,den)

def limits(d,a,k):
    if d==6:
        return 2**296,Q(1,2**4450)
    B=102*2**592
    b=(6*a).bit_length()
    M=min(168,2*(820//b))
    return B,2*B*Q(C,C-6)*Q(2**b,2**k)**(M+1)/(fact(M)*2**(M.bit_length()-1))

def make(a,k,d,p,label):
    n,m,table,integral=shifted(d,p,label)
    B,lam=limits(d,a,k)
    q=2**k
    weights=[a**(n-r) for r in range(m,n+1)]
    Z=Q(C,C-d)*(lam*fact(n)*q**(n-m)+Q(B*a**(n+1),q**(m+1))*integral)
    v=[]
    D=0
    for row in table:
        terms=[e*w for e,w in zip(row,weights)]
        D=gcd(D,*(z<<(64*i) for i,z in enumerate(terms)))
        v.append(sum(z<<(k*i) for i,z in enumerate(terms)))
    require(D>0 and all(z%D==0 for z in v))
    return dict(degree=n,m=m,area=[integral.numerator,integral.denominator],
                divisor=D,bound=Z.numerator//Z.denominator,V=v)

@cache
def extra(a,e):
    # Independent direct double gcd, no recurrence or closed form.
    out=0
    powers=[a**j for j in range(e+1)]
    for r in range(e+1):
        for s in range(e+1-r):
            out=gcd(out,fact(r)*fact(s)*powers[e-r-s])
    return out

def rank(rows):
    """Independent rank check on the constructed and divided G rows."""
    A=[[z//r['divisor']%P for z in r['V']] for r in rows]
    n=len(A)
    for i in range(n):
        k=next((j for j in range(i,n) if A[j][i]),None)
        require(k is not None)
        A[i],A[k]=A[k],A[i]
        for j in range(i+1,n):
            a,b=A[i][i],A[j][i]
            A[j]=[(a*y-b*x)%P for x,y in zip(A[i],A[j])]
    return len(rows)

def minors(v,w,m):
    terms=[v[0]*y-w[0]*x for x,y in zip(v[1:],w[1:])]
    require(all(z%m==0 for z in terms))
    return len(terms)

def verify(a,k,d,p,witness):
    n=(d+1)*p
    H=[make(a,k,d,p,c) for c in ('W','L')]
    S=[make(a,k,d,p,str(i)) for i in range(d+1)]
    dim=rank(S)
    Z=max(z['bound'] for z in S)
    G=gcd(*(z['divisor'] for z in S))
    T=a**n*extra(a,n-1)
    M=a**(n+1)*extra(a,n)
    require(M%T==0)
    V,W=H[0]['V'],H[1]['V']
    pairs=minors(V,W,M)+sum(minors(r['V'],h['V'],T) for r in S for h in H)
    D,E=(h['divisor'] for h in H)
    x,y=(h['bound']//h['divisor'] for h in H)
    data=dict(d=d,p=p,witness=witness,rank=dim,minor_count=pairs,Z=Z,G=G,T=T,M=M,
              Xmax=x,Ymax=y,c0=V[0]%M,c1=W[0]%M)
    if not witness:
        require(Z<G)
        data.update(transfer_threshold=G)
    elif witness in ([-1],[-2]):
        h=H[-1-witness[0]]
        transfer=lcm(G,T//gcd(h['V'][0],T))
        require(h['bound']<h['divisor'] and Z<transfer)
        data.update(transfer_threshold=transfer)
    else:
        transfer=lcm(G,T//gcd(V[0],W[0],T))
        require(Z<transfer)
        require(len(witness)==4 or (len(witness)==5 and witness[4]==0))
        r,s,t,u=witness[:4]
        A=V[0]*E
        B=W[0]*D
        N=M//gcd(A,B,M)
        det=r*u-s*t
        require(abs(det)==N)
        # Directly check both normalized integer combinations at every node.
        for z,b in ((r,s),(t,u)):
            require((z*A+b*B)%M==0)
            require(all((z*(j//D)+b*(l//E))%N==0 for j,l in zip(V,W)))
        i0=(abs(r)*x+abs(s)*y)//N
        j0=(abs(t)*x+abs(u)*y)//N
        require((2*i0+1)*(2*j0+1)<=8192)
        if len(witness)==4:
            require(i0==j0==0)
        DG=S[0]['divisor']
        cG=S[0]['V'][0]
        g=gcd(V[0]*DG,T)
        bmax=Z//DG
        projected=T//g
        inv=pow((V[0]*DG)//g,-1,projected)
        blocked=[]
        # Check both signs, solve with signed determinant and reduce by the gcd.
        for i in range(-i0,i0+1):
            for j in range(-j0,j0+1):
                if not(i or j):
                    continue
                X=(u*i-s*j)*N//det
                Y=(r*j-t*i)*N//det
                require(r*X+s*Y==N*i and t*X+u*Y==N*j)
                if abs(X)>x or abs(Y)>y:
                    continue
                rhs=cG*D*X
                if rhs%g:
                    blocked.append([i,j,None])
                    continue
                res=(rhs//g*inv)%projected
                dist=min(res,projected-res)
                require(dist>bmax)
                blocked.append([i,j,dist])
        data.update(transfer_threshold=transfer,N=N,det=det,quotient_radius=[i0,j0],
                    residue_limit=bmax,residue_modulus=projected,rejections=blocked)
    allrows=H+S
    for item in allrows:
        item['V']=[hex(x) for x in item['V']]
    data['row_order']=['W','L']+['G'+str(i) for i in range(d+1)]
    data['rows']=allrows
    return data

def main(base,delta,dst):
    entries={}
    paths=(base/'rows.jsonl.gz',delta/'extra.jsonl.gz',delta/'newstride.jsonl.gz')
    for path in paths:
        with gzip.open(path,'rb') as inp:
            for rec in map(json.loads,inp):
                a,k,u,v,p,w=rec
                require(1<=a and a%2==1 and 64<=k<=149 and a<=2**(k-64) and 6*a<2**41)
                tick=a<<(149-k)
                require(tick not in entries)
                entries[tick]=rec
    require(all(i in entries for i in range(1,4177)) and 4177 not in entries)
    require(len(entries)==29855)
    digest=sha256(b''.join(t.to_bytes(19,'big') for t in sorted(entries))).hexdigest()
    require(digest=='fdb3067c081e90cdafc37298b04ac5ca8a82c68f4866aa69e6079a3567faf0d5')
    dst.mkdir(mode=0o700)
    summary=dict(ticks=[],matrices=0,integer_rows=0,minor_count=0,prime=P,
                 table_positive=len(entries),table_positive_sha256=digest)
    for tick in TICKS:
        a,k,u,v,p,w=entries[tick]
        cases=[verify(a,k,6,u,v),verify(a,k,12,p,w)]
        packed=compact(dict(tick=tick,odd=a,k=k,cases=cases))
        if tick in SAVE:
            with (dst/(str(tick)+'.json.gz')).open('xb') as raw:
                with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as out:
                    out.write(packed)
        summary['ticks'].append([tick,sha256(packed).hexdigest()])
        summary['matrices']+=2
        summary['integer_rows']+=sum(len(z['rows']) for z in cases)
        summary['minor_count']+=sum(z['minor_count'] for z in cases)
    (dst/'direct.json').write_bytes(compact(summary))
    print('verified sampled ticks',len(summary['ticks']),'matrices',summary['matrices'],
          'integer rows',summary['integer_rows'],'exact minor checks',summary['minor_count'])

if __name__=='__main__':
    require(len(sys.argv)==4)
    main(*map(Path,sys.argv[1:]))
