"""Independent deterministic verification using exact Schur complements."""
import json,sys
from fractions import Fraction
from pathlib import Path
from math import isqrt
from random import Random
sys.path.insert(0,str(Path(__file__).resolve().parent))
from spectral import spectral_cap,eighth_cap,_square


def check(ok,why):
    if not ok:
        raise ArithmeticError(why)


def valid(G,cap):
    """True iff cap*I-G is positive semidefinite, including zero pivots."""
    M=[[Fraction(int(i==j)*cap-x) for j,x in enumerate(row)] for i,row in enumerate(G)]
    for i,row in enumerate(M):
        if row[i]<0:return False
        if row[i]==0:
            if any(row[i+1:]):return False
            continue
        for j in range(i+1,len(M)):
            coeff=M[j][i]/row[i]
            for k in range(i+1,len(M)): M[j][k]-=coeff*row[k]
    return True


def direct(M):
    return [[sum(x*y for x,y in zip(a,b)) for a in M] for b in M]


def old_and_power(M):
    tr=sum(row[i] for i,row in enumerate(M))
    for _ in range(3):
        ref=direct(M)
        check(_square(M)==ref,'signed packing vs direct multiplication')
        M=ref
    bound=max(sum(map(abs,row)) for row in M)
    for _ in range(3):
        v=isqrt(bound)
        bound=v+int(v*v<bound)
    return min(tr,bound),M


def check_one(G):
    old,A=old_and_power(G)
    x0,x1,x2=[spectral_cap(G,j) for j in range(3)]
    check(old>=x0>=x1>=x2>=0,'monotonicity')
    check(min(sum(r[i] for i,r in enumerate(G)),eighth_cap(A))==x2,'same eighth power')
    check(valid(G,x2),'underestimation')
    return (old,x0,x1,x2)


def sweep(seed=285899,count=360):
    rng=Random(seed)
    tighter=progress=exact=0
    for i in range(count):
        n=rng.randint(1,8)
        k=rng.randint(1,12)
        X=[[rng.randint(-10,10) for _ in range(k)] for _ in range(n)]
        if i%7==0:X[-1]=[0]*k
        if i%13==0:X[0]=X[-1]
        scale=1<<rng.choice((0,0,0,4,9,36))
        G=[[scale*x for x in row] for row in direct(X)]
        old,x0,x1,x2=check_one(G)
        tighter+=int(x2<old)
        progress+=int(x2<x0)
        exact+=int(not valid(G,x2-1))
    return dict(seed=seed,random_psd_matrices=count,strictly_smaller_than_old=tighter,
                strictly_smaller_after_iterations=progress,equals_true_ceiling=exact)


def controls():
    for G,v in [([[0]],0),([[1]],1),([[7,0],[0,0]],7),([[4,1],[1,4]],5),
                ([[16,-24],[-24,36]],52),([[2,-1,0],[-1,2,-1],[0,-1,2]],4)]:
        result=check_one(G)[-1]
        check(result==v and not valid(G,v-1),'known value or bad lower cap')
    bad=([[0,1],[1,0]],[[1,2],[5,1]],[[1.0]],[[True]],[[1],[2]])
    for G in bad:
        try:spectral_cap(G)
        except ValueError:pass
        else:raise AssertionError('invalid entry or shape')
    # A translated rank-one pair has an exact opposite once centered.
    V=[7,9,11,13]
    def greedy(xs,sgn):
        edges=sorted(((a+sgn*b)**2,i,j) for i,a in enumerate(xs) for j,b in enumerate(xs) if i<j)
        used=set();ans=[]
        for _,i,j in edges:
            if i in used or j in used:continue
            ans.append([i,j]);used.update([i,j])
        return ans
    anti=greedy(V,1)
    sims=greedy(V,-1)
    shifted=greedy([len(V)*x-sum(V) for x in V],1)
    check(anti==sims==[[0,1],[2,3]] and shifted==[[0,3],[1,2]],'shift example')
    return dict(raw=V,anti=anti,similar=sims,centered_anti=shifted)


if __name__=='__main__':
    print(json.dumps(dict(sweep=sweep(),translation=controls(),status='PASS',scope='Synthetic PSD spectra'),
                     indent=2,sort_keys=True))
