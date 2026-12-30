"""Analytic and synthetic checks for the 1.0.0 measurement rules.
No auditor imports and no benchmark execution. Time units are nanoseconds.
"""
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from math import comb
from statistics import median


def cdf(n,k,p):
    """Binomial Pr(X<=k), Decimal p strictly between zero and one."""
    q=1-p
    term=q**n
    total=term
    for i in range(1,k+1):
        term=term*p*(n-i+1)/(q*i)
        total+=term
    return total


def upper(n,k):
    """One-sided 95 percent exact-binomial upper limit, numerically inverted."""
    lo,hi=D(0),D(1)
    for _ in range(120):
        p=(lo+hi)/2
        if cdf(n,k,p)<D('.05'):hi=p
        else:lo=p
    return (lo+hi)/2


def allowed(n):
    # Exact integer inequality Pr_{p=.01}(X<=k) <= .05
    mass=99**n
    denominator=100**n
    total=mass
    k=0
    while 20*total<=denominator:
        k+=1
        mass=mass*(n-k+1)//(99*k)
        total+=mass
    return k-1


def diag(n,slow):
    step=10**6
    duration=n*step
    if slow:
        arrivals=[i*step for i in range(n)]
        service=1_000_800
    else:
        arrivals=[i*step+(700000 if i<n//2 else 950000) for i in range(n)]
        service=100_000
    starts=[]; finishes=[]
    for a in arrivals:
        s=max(a,finishes[-1] if finishes else 0)
        starts.append(s); finishes.append(s+service)
    end=max(duration,finishes[-1])
    pct99=sorted(f-a for f,a in zip(finishes,arrivals))[(99*n+99)//100-1]
    def depth(stop):
        def snapshot(j):
            x=j*duration//10
            return sum(a<=x<b for a,b in zip(arrivals,stop))
        def mean(j):
            l,h=j*duration//10,(j+3)*duration//10
            return F(sum(max(0,min(b,h)-max(a,l)) for a,b in zip(arrivals,stop)),h-l)
        delta=median([snapshot(j) for j in (7,8,9)])-median([snapshot(j) for j in (1,2,3)])
        return delta,mean(6)-mean(1),snapshot(10)
    b,q=depth(finishes),depth(starts)
    inside=sum(f<=duration for f in finishes)
    # All requests correct, captured through drain, no drops or censoring.
    ok=(n>=1000 and duration>=10**9 and pct99<=2_000_000 and 100*inside>=99*n and
        end*99<=duration*100 and all(d<=0 and m<=1 for d,m,_ in (b,q)))
    print('slow' if slow else 'phase',n,'p99_ns',pct99,'drain_ns',end-duration,
          'in_window',inside,'correct_QPS',round(n*10**9/end,6),
          'outstanding (delta, mean change, end)',b,'waiting',q,'run_time_screens_2ms',ok)
    return pct99,ok


def main():
    with localcontext() as c:
        c.prec=50
        for n in (512,1000,10000):
            k=n//100
            print('n',n,'empirical late limit',k,'one-sided 95% upper for late fraction',
                  format(upper(n,k),'.9%'),'largest late count giving upper <= 1%',allowed(n))
        for p in (D('.005'),D('.01'),D('.011')):
            p0=cdf(1000,10,p)
            print('true late',p,'chance time quantile clears in one run',format(p0,'.9%'),
                  'all 6 independent',format(p0**6,'.9%'))
        print('6/6 successful independent sessions, one-sided 95% lower pass probability',
              format(D('.05')**(D(1)/6),'.9%'))
    print('median range coverage (6 independent continuous draws)',1-F(2,2**6))
    print('max positive QPS delta ratio over matched, qualified baseline',F(100,99)-1)
    if diag(1000,True)!=(1792000,True): raise ValueError('short overload example')
    if diag(10000,True)!=(8920000,False): raise ValueError('long overload example')
    if diag(1000,False)!=(100000,False):raise ValueError('phase example')


if __name__=='__main__':
    main()
