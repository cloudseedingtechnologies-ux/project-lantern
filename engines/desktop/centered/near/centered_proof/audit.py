"""Verify every archived certificate without importing any search routine.

Run python3 -IBS audit.py result_v1 result_v2
Local parent inputs are used only for file identity, source order lookup,
and the historical tick-set comparison. Omit --parents only for portability.
"""
from collections import Counter
from functools import cache,lru_cache
from hashlib import sha256
from math import factorial as fact,gcd,lcm
from pathlib import Path
import ast
import gzip
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from direct import C,limits,require,shifted

EXPECTED=('25d820f877aca81e6f2324806aa8247853616c858407f03379628ed42d8a82a7',
          'a2bac55fb43efc2b8e113ba3c776b9a97382574ea29850e135d1e5fc790b5750',
          'fdb3067c081e90cdafc37298b04ac5ca8a82c68f4866aa69e6079a3567faf0d5')
def digest(ticks):
    return sha256(b''.join(t.to_bytes(19,'big') for t in sorted(ticks))).hexdigest()

def parent_files():
    root=Path(__file__).resolve().parents[1]
    def pinned(rel,expected):
        data=(root/rel).read_bytes()
        require(sha256(data).hexdigest()==expected)
        return data
    reader=pinned('desktop/base/post/centered.py','085f0c4ec8e52291e01ce11514787c95c9fa97344fa4c2c327a9522c23783707')
    base=json.loads(pinned('upstream/desktop_range.json','9a6caadc622b61c879d8bfe94988dc345ca07a5539a2a92ba7796da184ee503f'))
    astra=json.loads(pinned('upstream/desktop_result.json','f887c51dd87adea71220761b416ff8e9d4a9d8798cbb54bc09ef5b3939530c58'))
    orders,=[ast.literal_eval(n.value.args[0]) for n in ast.parse(reader).body
             if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='ORDERS']
    old={a<<(149-k) for a,k,p,om in base['proofs']}
    require(len(old)==1452 and digest(old)==base['ticks_sha256'])
    old.update(t for t,*_ in astra['added'])
    require(len(old)==1520 and digest(old)==astra['positive_sha256'])
    return orders,old

@cache
def profiles(d,p,kind):
    labels=[str(i) for i in range(d+1)] if kind=='all' else [kind]
    polys=[shifted(d,p,c) for c in labels]
    n,m,table,_=polys[0]
    I=max(z[3] for z in polys)
    data=[]
    for j in range(n-m+1):
        g=gcd(*(v[j] for z in polys for v in z[2]))
        data.append((g<<(64*j),table[0][j]))
    return n,m,I.numerator,I.denominator,tuple(reversed(data))

@lru_cache(maxsize=96)
def instance(a,d,p,kind):
    n,m,I,J,coefs=profiles(d,p,kind)
    terms=[(a**j*r,a**j*s) for j,(r,s) in enumerate(coefs)]
    D=gcd(*(r for r,s in terms))
    require(D>0)
    return D,tuple(s for r,s in terms),n,m,I*a**(n+1),J

@cache
def factorial_diagonal(e):
    return tuple(gcd(*(fact(i)*fact(j-i) for i in range(j+1))) for j in range(e+1))

@lru_cache(maxsize=96)
def minor_factor(a,e):
    return gcd(*(f*a**(e-j) for j,f in enumerate(factorial_diagonal(e))))

@lru_cache(maxsize=512)
def lemma(a,k,d):
    B,lam=limits(d,a,k)
    return B,lam.numerator,lam.denominator

def row(a,k,d,p,kind):
    D,terms,n,m,I,J=instance(a,d,p,kind)
    B,L,R=lemma(a,k,d)
    # Compute the two pieces over a common denominator in a different order.
    den=(C-d)*R*J*2**(k*(m+1))
    numerator=C*(B*I*R+fact(n)*J*L*2**(k*(n+1)))
    value=0
    if kind!='all':
        for term in terms:
            value=term+(value<<k)
    return D,value,numerator//den

def verify(a,k,d,p,w,stats):
    require(type(p) is int and 1<=p<=13 and type(w) is list and all(type(v) is int for v in w))
    G,_,Z=row(a,k,d,p,'all')
    stats['standard_integer_rows']+=d+1
    if not w:
        require(Z<G)
        stats['direct']+=1
        return
    n=(d+1)*p
    T=a**n*minor_factor(a,n-1)
    M=a**(n+1)*minor_factor(a,n)
    require(M%T==0)
    D,v,z0=row(a,k,d,p,'W')
    x=z0//D
    c=v%M
    stats['auxiliary_rows']+=1
    if w==[-1]:
        require(x==0 and Z<lcm(G,T//gcd(T,c)))
        stats['single']+=1
        return
    E,l,z1=row(a,k,d,p,'L')
    y=z1//E
    f=l%M
    stats['auxiliary_rows']+=1
    if w==[-2]:
        require(y==0 and Z<lcm(G,T//gcd(T,f)))
        stats['single']+=1
        return
    require(Z<lcm(G,T//gcd(T,c,f)))
    require(len(w)==4 or (len(w)==5 and w[4]==0))
    A=c*E
    B=f*D
    N=M//gcd(M,A,B)
    r,s,t,u=w[:4]
    det=r*u-s*t
    require(abs(det)==N and (r*A+s*B)%M==0 and (t*A+u*B)%M==0)
    stats['integer_relations']+=2
    left=(abs(r)*x+abs(s)*y)//N
    right=(abs(t)*x+abs(u)*y)//N
    if len(w)==4:
        require(left==right==0)
        stats['paired']+=1
        return
    stats['quotient']+=1
    count=(1+2*left)*(1+2*right)
    require(count<=8192)
    stats['quotient_box_points']+=count
    Dg,v0,_=row(a,k,d,p,'0')
    mult=c*Dg
    g=gcd(mult,T)
    reduced=T//g
    inv=pow(mult//g,-1,reduced)
    cG=(v0*D)%T
    for i in range(-left,left+1):
        for j in range(-right,right+1):
            if not (i or j):
                continue
            X=(u*i-s*j)*(1 if det>0 else -1)
            Y=(r*j-t*i)*(1 if det>0 else -1)
            if abs(X)>x or abs(Y)>y:
                continue
            stats['nonzero_candidates']+=1
            require(r*X+s*Y==N*i and t*X+u*Y==N*j)
            rhs=cG*X%T
            if rhs%g:
                stats['incompatible']+=1
                continue
            sol=rhs//g*inv%reduced
            require(min(sol,reduced-sol)*Dg>Z)
            stats['too_large']+=1

def audited(v1,v2,parents):
    if parents:
        orders,old=parent_files()
    files=[v1/'rows.jsonl.gz',v2/'extra.jsonl.gz',v2/'newstride.jsonl.gz']
    stats=Counter(); ticks=set(); samples={}
    for path,expected in zip(files,EXPECTED):
        with gzip.open(path,'rb') as body:
            for entry in map(json.loads,body):
                a,k,u,v,p,w=entry
                require(type(a)==type(k)==int and 0<a<=(2**41-1)//6 and a%2 and 64<=k<=149)
                t=a<<(149-k)
                require(t<=2**85 and t not in ticks)
                b=(6*a).bit_length()
                if parents:
                    require(orders[b]==min(168,2*(820//b)))
                ticks.add(t)
                verify(a,k,6,u,v,stats)
                verify(a,k,12,p,w,stats)
                if t in (127,191,3823):
                    samples[t]=entry
        require(digest(ticks)==expected)
    require({a<<(149-k) for a,k0 in json.loads((v2/'intervals.json').read_bytes()) for k in range(k0,150)}==ticks)
    if parents:
        require(old<ticks)
        stats['predecessor_positive']=len(old)
        stats['new_positive']=len(ticks-old)
    # Negative controls copied in memory only. Deliberately misclassify certificates.
    for t,change in [(127,lambda w:[]),(191,lambda w:[w[0]+1,*w[1:]]),(3823,lambda w:w[:4])]:
        a,k,_,_,p,w=samples[t]
        try:
            verify(a,k,12,p,change(w),Counter())
        except ArithmeticError:
            stats['rejected_mutations']+=1
        else:
            raise ArithmeticError('accepted changed witness')
    stats.update(positive=len(ticks),signed=2*len(ticks)+1,
                 first_missing=next(t for t in range(1,len(ticks)+2) if t not in ticks))
    return dict(stats,positive_sha256=digest(ticks))

if __name__=='__main__':
    require(len(sys.argv)==3 or sys.argv[3:]==['--parents'])
    print(json.dumps(audited(Path(sys.argv[1]),Path(sys.argv[2]),'--parents' in sys.argv),sort_keys=True))
