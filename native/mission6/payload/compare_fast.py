"""Run python3 -IBS compare_fast.py PATH_TO_ASTRA_v25_ticks PATH_TO_COBALT_tick131_attack.
Read JSON inputs only. Recheck certificates with a common discrete-node rule."""
from pathlib import Path
from functools import cache
from itertools import accumulate
from math import factorial,gcd,lcm
from fractions import Fraction as F
from hashlib import sha256
import sys,json
def check(b,s):
    if not b:raise ArithmeticError(s)
def digest(nums):return sha256(b''.join(x.to_bytes(19,'big')for x in sorted(nums))).hexdigest()
def eye(d):return [[int(x==y)for y in range(d)]for x in range(d)]
def full(A):
    """Use 65537, an independent small prime. Modular full rank proves exact rank."""
    v=[[r%65537 for r in row]for row in A]
    for j in range(len(v)):
        pivot=next((i for i in range(j,len(v)) if v[i][j]),None)
        if pivot is None:return False
        v[j],v[pivot]=v[pivot],v[j]
        for i in range(j+1,len(v)):
            v[i]=[(x*v[j][j]-y*v[i][j])%65537 for x,y in zip(v[i],v[j])]
    return True
@cache
def profile(mult):
    # Tabulate actual derivatives by the product recurrence D^s((x-r)p).
    n=sum(mult);m=min(mult);nodes=range(len(mult))
    L=lcm(*range(1,n+2))
    deriv=[];areas=[]
    for i in nodes:
        V=[1]
        for r,count in enumerate(mult):
            for _ in range(count):
                V=[(i-r)*v+j*w for j,(v,w) in enumerate(zip(V+[0],[0]+V))]
        check(not any(V[:mult[i]]) and V[mult[i]]!=0 and V[-1]==factorial(n),'roots')
        # integrate Taylor expansion at i over one whole unit cell
        if i!=len(mult)-1:areas.append(F(sum((V[o]//factorial(o))*(L//(o+1)) for o in range(m,n+1)),L))
        deriv.append([u//factorial(m)for u in V[m:]])
    return deriv,areas,tuple(gcd(*col)for col in zip(*deriv))
def verify(T,mults,Z):
    a=T//(T&-T);k=149-((T&-T).bit_length()-1);q=1<<k;C=1<<64
    d=len(mults)-1;b=(6*a).bit_length()
    check(64<=k<=149 and 0<a<=255 and a*C<=q and d in (6,12),'domain')
    M=min(168,1640//b//2*2)
    H=1<<296 if d==6 else 102<<592
    gap=(F(1,1<<4450) if d==6 else F(2*H*C,(C-6)*factorial(M)*(1<<(M.bit_length()-1)))*F(1<<b,q)**(M+1))
    vals=[];charges=[];mat=[]
    for x in mults:
        n=sum(x);m=min(x)
        D,areas,G=profile(tuple(x))
        # independent polynomial evaluation in q/a modulo a prime after divisibility.
        factors=[a**(n-m-i)for i in range(n-m+1)]
        g=gcd(*((v*t<<64*i)for i,(v,t)in enumerate(zip(G,factors))))
        check(g>0 and g%65537 and all(((v*t)<<(k*i))%g==0 for i,(v,t)in enumerate(zip(G,factors))),'integer division')
        w=[t*pow(q,i,65537)*pow(g,-1,65537)%65537 for i,t in enumerate(factors)]
        mat.append([sum(a1*a2 for a1,a2 in zip(r,w))%65537 for r in D])
        K=F(C,(C-12)*g*factorial(m))
        A=K*H*F(a**(n+1),q**(m+1))
        U=K*factorial(n)*gap*(1<<(k*(n-m)))
        vals.append([A*y for y in areas])
        charges.append(U+F(d*a,q)*A*sum(map(abs,areas)))
    check(full(mat)and full(Z),'rank')
    bounds=[]
    for z in Z:
        v=list(accumulate((sum(v*w for v,w in zip(z,row)if v) for row in zip(*vals)),initial=F(0)))
        bounds.append((max(v)-min(v))/2+sum(abs(a1)*a2 for a1,a2 in zip(z,charges)if a1))
    check(max(bounds)<1,('failed',T,d,float(max(bounds))))
    return max(bounds)
mid=[[4-int(i==j) for i in range(7)]for j in range(7)]
def astra(h,p):
    def row(n,s):return [p-int(j in [0,4,8,12,2,10,6,1,11,3][:n])+s*(j==6)for j in range(13)]
    return [row(n,0)for n in range(h,4,-1)]+[row(4,s)for s in range(4)]+[row(0,s)for s in range(13-h)]
def cobalt(N,mixed):
    extras=[(),(1,),(5,7),(5,6,7),(2,5,7,10),(1,5,6,7,11)]
    if mixed:extras[1],extras[2]=extras[2],extras[1]
    check(0<=N<=6,'rows')
    return [[11+(j in s)for j in range(13)]for s in extras[:N]]+[[12+s*(j==6)for j in range(13)]for s in range(13-N)]
def run(A,C):
    p=json.loads((A/'prior.json').read_text());prior=set(p['positive_24'])
    cert=json.loads((A/'panel.json').read_text())['certificates']
    v=prior|{r[0]for r in cert}
    j=json.loads((C/'tick131_receipt.json').read_text())['extension_results']
    ex=j['milestone_full_mixed_multiplicity_extension']
    extra={r['tick']:r['m11_rows']for r in ex['unsheared_new_records']}
    sh=ex['sheared_new_positive_ticks']
    u=prior|{127}|set(extra)|set(sh)
    check(digest(v)=='e0b88d3011bc2d7526e96ed2e68390293a7642d83d34b58276cd8d454f1ec2b5','Astra pin')
    check(digest(u)==ex['positive_sha256']=='98db7272a8e01c97f31c7cb23a36146f81266f92614897ade3d2e2128d164614','Cobalt pin')
    check(not full([[1,0],[1,0]])and full([[0,1],[1,0]]),'rank controls')
    def stats(s):return dict(signed=2*len(s)+1,positive_sha256=digest(s),first_missing=next(t for t in range(1,500)if t not in s))
    cands={'Astra':stats(v),'Cobalt':stats(u),'both':stats(u&v),'union':stats(u|v),'only_Astra_positive':len(v-u),'only_Cobalt_positive':sorted(u-v)}
    def bound(t,m,Z):
        a=verify(t,m,Z);b=verify(t,mid,eye(7))
        return [-(-x.numerator*10**35//x.denominator) for x in [a,b]]
    margin={}
    for t in sorted(set(extra)|set(sh)):
        Z=j['headline_k149_exact_Z_certificates'][str(t)]['Z_matrix']if t in sh else eye(13)
        margin[t]=bound(t,cobalt(extra.get(t,5),t in sh),Z)
    allv={}
    for t,a,k,h,b,o,z in cert:
        check(t==a<<(149-k),'tick')
        allv[t]=bound(t,astra(h,b),z)
    cands['recheck']={'cobalt':len(margin),'astra':len(allv),'common_discrete_rule_ceiling_scale':'1e35','order':['margin','midpoint'],'prime':65537,
                     'astra_max':[max(x[i]for x in allv.values())for i in range(2)],'cobalt_max':[max(x[i]for x in margin.values())for i in range(2)],
                     'astra_151':allv[151],'unique_cobalt':{t:margin[t]for t in sorted(u-v)}}
    print(json.dumps(cands,indent=2,sort_keys=True))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
