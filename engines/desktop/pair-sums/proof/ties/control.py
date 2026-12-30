"""Paired 4-bit rounding control. Only synthetic values and the local spectral bound."""
from fractions import Fraction as F
from pathlib import Path
import json, random, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from spectral import spectral_cap


def need(test):
    if not test:raise AssertionError('control mismatch')


def err(x,even):
    # Input x in integer units. The decoder stores levels -15,-13,...,15.
    j,r=divmod(x+16,2)
    if even and r==0 and j%2:j-=1
    j=min(j,15)
    e=x-(-15+2*j)
    need(abs(e)==1-x%2)
    return e


def laws(even):
    r=[err(x,even) for x in range(-16,17)]
    mu=F(sum(r),33)
    mean_square=F(sum(x*x for x in r),33)
    return mu,mean_square,mean_square+63*mu**2


def gram(rows):
    # The other member of each pair has the opposite error exactly.
    # The Gram is averaged externally by dividing by the pair count.
    columns=list(zip(*rows))
    return [[sum(x*y for x,y in zip(a,b)) for a in columns] for b in columns]


def spectrum(raw,even):
    E=[[err(x,even) for x in row] for row in raw]
    A=gram(E)
    v=[1]*64
    lower=F(0)
    for _ in range(6):
        z=[sum(a*b for a,b in zip(row,v)) for row in A]
        d=sum(x*x for x in v)
        if not d:break
        lower=max(lower,F(sum(a*b for a,b in zip(z,v)),d))
        v=z
    upper=spectral_cap(A)
    need(lower<=upper)
    return dict(trace=sum(row[i] for i,row in enumerate(A)),lower_integer=lower.numerator//lower.denominator,upper_integer=upper)


def trial(seed):
    rng=random.Random(seed)
    rows=[[rng.randint(-16,16) for _ in range(64)] for _ in range(256)]
    a=spectrum(rows,False)
    b=spectrum(rows,True)
    need(a['trace']==b['trace'] and a['lower_integer']>b['upper_integer'])
    return dict(seed=seed,upper_ties=a,even_ties=b,proved_lower_ratio=str(F(a['lower_integer'],b['upper_integer'])))


if __name__=='__main__':
    a=laws(False);b=laws(True)
    need(a==(F(-15,33),F(17,33),F(14736,1089)))
    need(b==(F(1,33),F(17,33),F(624,1089)))
    result=dict(scope='Synthetic opposite pairs, uniform integer values, four bits',pairs_per_trial=256,
        expectation=dict(upper_mean=str(a[0]),even_mean=str(b[0]),same_second_moment=str(a[1]),
                         upper_largest_eigenvalue_of_expectation=str(a[2]),even_largest_eigenvalue_of_expectation=str(b[2]),
                         ratio=str(a[2]/b[2])),
        trials=[trial(seed) for seed in (71233,71234,71235,71236)])
    print(json.dumps(result,indent=2,sort_keys=True))
