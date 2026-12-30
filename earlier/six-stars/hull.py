"""Exact two-parent replacement and an explicit 512-prefix separation.
Run 'python3 -IBS hull.py'. Output is JSON. All calculations are integral.
"""
from pathlib import Path
import sys,itertools,random,io,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import solver,verify
from solver import need
from independent import oracle

def support(record,suffix):
    g,z=record
    return g+2*sum(p*q for p,q in zip(z,suffix,strict=True))

def mixture(x,A,B):
    """Return (p,q) proving x <= (p*A + (q-p)*B)/q pointwise,
    or None. Common continuation terms have already been removed.
    All parent records have g and a sequence of z components.
    """
    g,z=x; a,y=A; b,w=B
    need(len(z)==len(y)==len(w))
    def fits(p,q):
        cost=sum(abs(q*(u-v)-p*(t-v)) for u,t,v in zip(z,y,w))
        return q*(g-b)+2*cost<=p*(a-b)
    if fits(0,1):return 0,1
    if fits(1,1):return 1,1
    for u,t,v in zip(z,y,w):
        p,q=u-v,t-v
        if q<0:p,q=-p,-q
        if 0<p<q and fits(p,q):return p,q
    return None

def case(a=637,dense=False):
    U=[[2**i*int(i==j) for j in range(64)] for i in range(10)]
    U+=[[1]*10+[16*(6*(i==j)-1) for j in range(6)]+[0]*48 for i in range(6)]
    v=[0]*16+[28,10,8]+[0]*45
    if dense:
        def rotate(v):
            return [sum(k*(-1)**((i&j).bit_count()%2) for i,k in enumerate(v)) for j in range(64)]
        U=list(map(rotate,U));v=rotate(v);a*=8
    return dict(id=('walsh-' if dense else 'direct-')+str(a),u=U,v0=v,c=[0]*16,a=a)

def boost(x):
    # Integer-scaled transform preserving every signed inner product up to L^2.
    B=[2**(9-i) for i in range(10)]+[0]*54
    Q=1024; M=solver.dot(B,B); L=Q*Q-M
    def pair(w,r):
        t=solver.dot(B,w)
        return [L*k+2*j*(t+Q*r) for j,k in zip(B,w)],(Q*Q+M)*r+2*Q*t
    v,a=pair(x['v0'],x['a'])
    rows,c=zip(*(pair(w,r) for w,r in zip(x['u'],x['c'])))
    y=dict(id=x['id'].replace('direct','positive'),a=a,v0=v,u=list(rows),c=list(c))
    need(a>sum(c) and min(c)>0 and len(set(c[:10]))==1)
    old,g=profile(x)
    cur,h=profile(y)
    need(cur==old*L*L and all(z*L*L==r for row,col in zip(g,h) for z,r in zip(row,col)))
    return y,L

def profile(x):
    h=[2*(solver.dot(x['v0'],u)-x['a']*c) for u,c in zip(x['u'],x['c'])]
    need(not any(h))
    d=solver.dot(x['v0'],x['v0'])-x['a']**2+sum(solver.dot(u,u)-c*c for u,c in zip(x['u'],x['c']))
    j=[[solver.dot(u,v)-c*b for v,b in zip(x['u'],x['c'])] for u,c in zip(x['u'],x['c'])]
    return d,j

def compress(x):
    # Keep both endpoints after every step. Use the general mixture formula
    # on the actual projected vectors, with a separate proof for each deletion.
    d,j=profile(x); states=[(d,(0,)*16)];peak=1; transitions=removed=0
    for i in range(10):
        nxt=[]
        for g,z in states:
            for s in (-1,1):
                nxt.append((g+2*s*z[0],tuple(y+s*w for y,w in zip(z[1:],j[i][i+1:],strict=True))))
                transitions+=1
        peak=max(peak,len(nxt));nxt.sort(key=lambda q:q[1][-1])
        states=[nxt[0],nxt[-1]]
        for rec in nxt[1:-1]:
            need(mixture(rec,*states) is not None)
            removed+=1
    val=max(max(support(r,signs) for r in states)+
            2*sum(j[10+i][10+k]*signs[i]*signs[k] for i in range(6) for k in range(i))
            for signs in itertools.product((-1,1),repeat=6))
    return dict(maximum=val,peak_batch=peak,retained=2,prefix_transitions=transitions,
                removed=removed,terminal_evaluations=128)

def separation():
    x=case();d,j=profile(x)
    need(all(j[i][k]==0 for i in range(10) for k in range(i)))
    states=[(d,tuple(sum(s[i]*j[i][k] for i in range(9)) for k in range(9,16)))
            for s in itertools.product((-1,1),repeat=9)]
    states.sort(key=lambda r:r[1][-1])
    need([r[1] for r in states]==[(0,)+(v,)*6 for v in range(-511,512,2)])
    # Evaluate the complete suffix against all original states, two extremes
    # and the best possible depth-9 L1 compensation at width 256.
    paid=[]
    for A,B in zip(states[::2],states[1::2]):
        w=tuple((a+b)//2 for a,b in zip(A[1],B[1]))
        paid.append((max(g+2*sum(abs(u-v) for u,v in zip(z,w)) for g,z in (A,B)),w))
    vals=[]
    for eta in itertools.product((-1,1),repeat=7):
        tail=2*sum(j[9+i][9+k]*eta[i]*eta[k] for i in range(7) for k in range(i))
        exact=max(support(r,eta) for r in states)+tail
        hull=max(support(r,eta) for r in (states[0],states[-1]))+tail
        merged=max(support(r,eta) for r in paid)+tail
        need(exact==hull and exact<=merged)
        vals.append((exact,hull,merged))
    peaks=list(map(max,zip(*vals)))
    need(peaks==[0,0,12])
    return dict(states=len(states),suffixes=len(vals),exact=peaks[0],two_extremes=peaks[1],paid256=peaks[2])

def controls():
    # Every signed continuation for each of 500 generated triples.
    rng=random.Random(16432); used=0
    for _ in range(500):
        n=rng.randint(1,6)
        def rec():return rng.randint(-20,20),tuple(rng.randint(-5,5) for _ in range(n))
        x,A,B=rec(),rec(),rec()
        result=mixture(x,A,B)
        # Intersect the exact feasible half-lines independently.
        from fractions import Fraction
        lo,hi=Fraction(0),Fraction(1)
        for t in itertools.product((-1,1),repeat=n):
            y,a,b=(support(rec,t) for rec in (x,A,B))
            if a>b:lo=max(lo,Fraction(y-b,a-b))
            elif a<b:hi=min(hi,Fraction(y-b,a-b))
            elif y>b:hi=-1
        need((result is not None)==(lo<=hi))
        if result:
            used+=1
            need(lo<=Fraction(*result)<=hi)
    return dict(triples=500,provable=used,unproved=500-used)

def run():
    rows=[]
    for kind in ['direct','dense','positive']:
        for allowance in [636,637,638]:
            x=case(allowance,kind=='dense')
            scale=8 if kind=='dense' else 1
            if kind=='positive':x,scale=boost(x)
            raw=oracle.evaluate(x)
            score=(637**2-allowance**2)*scale**2
            proof=io.BytesIO()
            r=solver.solve(x,write=proof.write)
            verify.verify(x,r,io.BytesIO(proof.getvalue()))
            reduced=compress(x)
            need(raw['best']==score==r['maximum']==reduced['maximum'] and r['nodes']==13)
            rows.append(dict(id=x['id'],direct=raw,guard=r['guard'],dfs=r['maximum'],visits=r['nodes'],
                             scale=scale,peak=r['peak_prefixes'],verdict=r['verdict'],**reduced))
    return dict(separation=separation(),controls=controls(),supplement=rows)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
