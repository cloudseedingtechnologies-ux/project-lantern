"""Exact replay. Integer arithmetic validates the proposal including its effect on the vector.
The frozen fixture, query and coefficient inputs supply no scoring labels to this process.
"""
from pathlib import Path
import sys,hashlib,json,gzip
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sketch as s
from sketch import need,C,S,E,root
from collections import Counter
def centered(cov):
    n,v=cov.n,cov.s
    return [[n*cov.g[i][k]-v[i]*v[k] for k in range(i+1)] for i in range(64)]
def quad(b,G):
    return sum(x*(x*row[-1]+2*sum(t*y for t,y in zip(row[:-1],b))) for x,row in zip(b,G))
def assess(ctx,target,z,R0,Rs,norm_only=False):
    # sum of residuals, n times squared centered residual. target includes the mean correction.
    n,L,G=ctx
    y,bar,base=target
    B=[x+y0*R0 for x,y0 in zip(y,bar)]
    b2=sum(x*x for x in B)
    A=root(Rs)+n*E
    margin=base
    # Coarse trace, tight spectral, and covariance-direction tests.
    scale=99*S*A
    def upper(lam):
        return root(b2)+scale*root(lam)
    loose=upper(L[0]); spec=upper(L[1])
    if norm_only and spec<=margin:return 1,1,int(loose<=margin),spec
    d=quad(B,G)
    need(0<=d<=L[1]*b2,'covariance cap')
    direct=root(b2+2*scale*root(d)+scale*scale*L[1])
    best=min(spec,direct)
    return int(best<=margin),int(spec<=margin),int(loose<=margin),best
def context(bank,entries):
    G=centered(bank.cov);n=bank.cov.n
    L=(sum(row[-1] for row in G),bank.cov.cap())
    need(0<=L[1]<=L[0],'caps')
    w=tuple(bank.hist.values())
    cases=[]
    for key,(Z,V,p,R) in entries:
        D=s.le.dot(w,p)
        need(D>n*E and len(Z)==len(V)==64,'positive mass')
        # Center term before the low-rank correction.
        y=[n*(99*S*v-1600*D*t) for v,t in zip(V,Z)]
        bar=[99*S*v for v in bank.cov.s]
        drift=[v-1600*n*t for v,t in zip(bar,Z)]
        base=mathfloor((160*n*(D-n*E))**2*s.le.n2(Z))-n*E*root(s.le.n2(drift))
        cases.append((key,Z,R,(y,bar,base)))
    return (n,L,G),w,cases
from math import isqrt as mathfloor

def run(v22,witness,dest):
    dest.mkdir(mode=0o700,exist_ok=False)
    s.load(v22)
    fp=gzip.open(witness,'rt')
    def get():return json.loads(next(fp))
    zs=hashlib.sha256()
    records=(dest/'decisions.jsonl').open('x')
    ctr=Counter()
    for bank,entries in s.blocks():
        n=len(bank.hist)
        ctx,mul,cases=context(bank,entries)
        result=[{} for k in entries]
        columns=[[] for _ in bank.Z]
        for i,(a,b) in enumerate(bank.hist):
            for j,x in s.addr(a,b,bank.slots).items():columns[j].append((i,x))
        for route in ['mixed','old']:
            prefix,arm,size,rank,pivots=get()
            need((prefix,arm,size)==(list(entries[0][0][:3]),route,n),'prefix')
            need(len(set(pivots))==len(pivots)==rank<=n and min(pivots)>=0 and
                 max(pivots)<(len(bank.Z) if arm=='mixed' else s.BASE),'features')
            packed=[bank.Z[i] for i in pivots]
            sparse=[columns[i] for i in pivots]
            for level in s.levels(n):
                l,coeff=get()
                need(l==level and len(coeff)==len(entries),'rank')
                k=min(level,rank)
                pairs=sum(t>=s.BASE for t in pivots[:k])
                for i,((key,Z,R,target),row) in enumerate(zip(cases,coeff)):
                    need(len(row)==k and all(type(w)==int and abs(w)<2**62 for w in row),'coefficients')
                    # Accumulate the fitted term F c, and independently F^T (1,V) by stored moment reads.
                    fx=[0]*n
                    enc=0
                    for val,channel,blob in zip(row,sparse,packed):
                        enc+=val*blob
                        for t,x in channel:fx[t]+=val*x
                    # Decode before restoring the common 2^35 scale. Validate all lane bounds.
                    mag=sum(abs(x)*m for x,m in zip(fx,mul))
                    need(mag*16<1<<127,'unsafe decode')
                    d,*h=s.moments(enc)
                    need(d==s.le.dot(mul,fx),'mix mass')
                    res=[x-(t<<35) for x,t in zip(R,fx)]
                    a0=sum(x*m for x,m in zip(res,mul))
                    a2=ctx[0]*sum(x*x*m for x,m in zip(res,mul))-a0*a0
                    y,bar,base=target
                    B=[b+(99*S*ctx[0]*v<<35) for b,v in zip(y,h)]
                    ok,spec,trace,upper=assess(ctx,(B,bar,base),Z,a0,a2,True)
                    need(trace<=spec<=ok,'nesting')
                    result[i].setdefault(arm,[]).append([l,k,pairs,ok,spec,trace])
                    ctr[route]+=1
        for i,(key,Z,R,_) in enumerate(cases):
            vec=''.join(map(s.hexword,Z))
            zs.update(bytes.fromhex(vec))
            records.write(json.dumps([key,vec,n,result[i]],separators=(',',':'))+'\n')
        print(entries[0][0][:3],n,flush=True)
    need(not fp.read(1),'trailing proposal')
    fp.close();records.close()
    summary=dict(parent_sha256=s.PARENT,decisions_sha256=s.digest(dest/'decisions.jsonl'),
            bf16_sha256=zs.hexdigest(),fixed_vector_tests=ctr,weight_radius=E,weight_scale=C)
    (dest/'certificate.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
    print('PASS',summary)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
