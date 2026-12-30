"""Offline raw-row cross-check of the last exact inequality in each adaptive arm.
Run with arguments CHECKER_DIR V22 PROPOSALS_GZ ADAPTIVE_JSONL. JSON to stdout.
"""
from pathlib import Path
import sys,hashlib,json,gzip
from math import isqrt,factorial
from itertools import combinations
from collections import Counter
from fractions import Fraction
from functools import cache

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import check_frozen as cf
need = cf.check
C = 2**85
S = 2**133
E = 3206557
BASE = 84+183*35
def ceilroot(v):
    return 0 if v==0 else 1+isqrt(v-1)

def inner(x,y):
    return sum(a*b for a,b in zip(x,y))

def gram(rows,m):
    n=sum(m)
    cols=list(zip(*[row[2] for row in rows]))
    sums=[inner(col,m) for col in cols]
    G=[]
    for i,col in enumerate(cols):
        a=[w*(n*t-sums[i]) for w,t in zip(m,col)]
        G.append([inner(a,b) for b in cols])
    H=G
    for _ in range(3):
        H=[[inner(a,b) for b in H] for a in H]
    r=max(sum(map(abs,row)) for row in H)
    for _ in range(3):r=ceilroot(r)
    trace=sum(row[i] for i,row in enumerate(G))
    return sums,cols,G,min(r,trace),trace

def mon(a,m):
    return [a[0]**i*a[1]**j*a[2]**k for i in range(m+1)
        for j in range(m-i+1) for k in range(m-i-j+1)]

def features(rows):
    # Evaluate the pivot functions on raw keys. No packed value moments.
    mat=[[] for i in range(BASE+64)]
    pairs={}
    for slot,(a,b,_) in enumerate(rows):
        for i,v in enumerate(mon(a,6)):
            if v:mat[i].append((slot,v))
        nz=[j for j,t in enumerate(b) if t]
        for i,w in enumerate(mon(a,4)):
            if not w:continue
            for j in nz:
                mat[84+183*i+j].append((slot,b[j]*w))
                k=j+(61 if b[j]>0 else 122)
                mat[84+183*i+k].append((slot,(8 if abs(b[j])==4 else abs(b[j]))*w))
        for p in combinations(nz,2):
            if p not in pairs and len(pairs)<64:pairs[p]=len(pairs)
            if p in pairs:mat[BASE+pairs[p]].append((slot,b[p[0]]*b[p[1]]))
    return mat

def powers():
    # Independently enclose exp for all signed score ticks and check the T30 charge.
    table=cf.exp_grid()
    P={}
    for tick in range(-768,769):
        x=Fraction(tick,256)
        approx=sum(x**j/factorial(j) for j in range(31))
        p=(C*approx)//1
        a,b=table[abs(tick)]
        if tick<0:a,b=cf.S**2//b,-(-cf.S**2//a)
        need((p-E)*cf.S<=a*C<=b*C<=(p+E)*cf.S,'T30 enclosure')
        P[tick]=p
    axes={}
    for t in range(-64,65):
        a,b=table[4*abs(t)]
        if t<0:a,b=cf.S**2//b,-(-cf.S**2//a)
        # The ideal floor is unique on these inputs. At zero the enclosure is exact.
        need((a<<20)//cf.S==(b<<20)//cf.S,'atom ambiguity')
        axes[t]=(a<<20)//cf.S-2**20-(t<<14)
    return P,axes

def main(v22,witness,results):
    js=lambda f:json.loads(f.read_bytes())
    coeff={(row['radius'],row['degree']):row['coefficients_Q32']
           for row in js(v22/'poly.json')['polynomials']}
    @cache
    def scalar(s,T,j):
        return sum(k*s**i*32**(6-i) for i,k in enumerate(coeff[T,j]))
    P,A=powers()
    jobs,_,_=cf.generate()
    outcomes = [json.loads(line) for line in results.read_text().splitlines()]
    need(len(outcomes)==len(jobs)==1728,'outcome count')
    labels={tuple(obj['key']):obj for obj in map(json.loads,(Path(sys.argv[1])/'verdicts.jsonl').read_text().splitlines())}
    record=Counter()
    with gzip.open(witness,'rt') as fp:
        todo=iter(map(json.loads,fp))
        prev=None
        for key,job in jobs.items():
            if prev!=key[:3]:
                prev=key[:3]
                rows=job[0][:key[2]]
                m=[256 if key[0]=='two_cell' and i<2 else 1 for i in range(len(rows))]
                n=sum(m)
                sums,cols,G,cap,trace=gram(rows,m)
                mat=features(rows)
                proposal={}
                for _ in range(144):
                    k,arm,piv,path=next(todo)
                    proposal[tuple(k),arm]=piv,path[-1]
                need(len(proposal)==144,'distinct proposals')
            lab=labels[key]
            k,hexout,size,path=outcomes[lab['receipt_line']-1]
            buf=bytes.fromhex(hexout)
            need(tuple(k)==key and hashlib.sha256(buf).hexdigest()==lab['d64_sha256'],'binding')
            Z=cf.from_bf16(buf)
            a0,u,r=job
            T,g=key[-2:]
            approx=[];q=[]
            for a,b,_ in rows:
                z=inner(a,u)
                delta=g*inner(b,r)
                approx.append(P[8*z+delta])
                lift=(delta<<15)+sum((8 if abs(x)==4 else abs(x))*A[(1 if x>0 else -1)*g*t]
                                      for x,t in zip(b,r) if x)
                q.append((scalar(z,T,6)<<23)+scalar(z,T,4)*lift)
            D=inner(m,approx)
            need(D>n*E,'positive mass')
            drift2=sum((99*S*x-1600*n*w)**2 for x,w in zip(sums,Z))
            rhs=isqrt(sum((160*n*(D-n*E)*w)**2 for w in Z))-n*E*ceilroot(drift2)
            for arm in ('mixed','old'):
                piv,(k,L,theta)=proposal[key,arm]
                fit=[0]*len(rows)
                need(len(piv)==L==len(theta),'terminal length')
                for p,c in zip(piv,theta):
                    for i,w in mat[p]:fit[i]+=w*c
                residual=[a-b-(f<<35) for a,b,f in zip(approx,q,fit)]
                total=inner(m,residual)
                centered=[n*d-total for d in residual]
                rs,zero=divmod(inner(m,[x*x for x in centered]),n)
                need(zero==0,'centering')
                # Use original p and remove centered residual directly in raw value space.
                wts=[w*(n*p-c) for w,p,c in zip(m,approx,centered)]
                B=[99*S*inner(wts,col)-1600*n*D*t for col,t in zip(cols,Z)]
                mag=inner(B,B)
                quad=inner(B,[inner(row,B) for row in G])
                K=99*S*(ceilroot(rs)+n*E)
                spec=ceilroot(mag)+K*ceilroot(cap)
                loose=ceilroot(mag)+K*ceilroot(trace)
                upper=min(spec,ceilroot(mag+2*K*ceilroot(quad)+K*K*cap))
                packed,slack,V=path[arm]
                ok=int(upper<=rhs)
                need((int(slack),int(V))==(rhs-upper,rs),'terminal slack or scatter mismatch')
                need(packed[-1]==[L,sum(p>=BASE for p in piv),ok,int(spec<=rhs),int(loose<=rhs)],'flags')
                need(ok==lab['accurate'],'terminal truth')
                record[arm+'_checks']+=1
                record[arm+'_accepted']+=ok
                if not lab['gate']:record[arm+'_recoveries']+=ok
        need(next(todo,None) is None,'extra proposal')
    report=dict(counts=record,proposals_sha256=hashlib.sha256(witness.read_bytes()).hexdigest(),
        results_sha256=hashlib.sha256(results.read_bytes()).hexdigest(),T30_checked_ticks=len(P),
        atom_checked_ticks=len(A),terminal_slack_mismatches=0,terminal_scatter_mismatches=0,
        terminal_flag_mismatches=0,incorrect_terminal_passes=0)
    print(json.dumps(report,indent=2,sort_keys=True))
if __name__=='__main__':main(*map(Path,sys.argv[2:]))
