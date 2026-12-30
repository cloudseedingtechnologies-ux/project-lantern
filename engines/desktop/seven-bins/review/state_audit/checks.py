"""Run the independent retained-state audit with no candidate or outside data."""
from pathlib import Path
from hashlib import sha256
from fractions import Fraction as Q
from itertools import product,combinations
from math import isqrt
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from counts import finite,need,P
from audit import U,A,check_digits,scenario

def positive(n,d,J,K):
    C=3 if n%2==0 and d>=34 else 7
    m=n//(2*C*d)
    i=max(range(d),key=lambda i:abs(J[i]-K[i]))
    if K[i]<J[i]:J,K=K,J
    a=[i]+[j for j in range(d) if j!=i]
    j,k=([s[i] for i in a] for s in (J,K))
    need(2<=k[0]-j[0]<=2*m and all(0<=v<=2*m and v%2==0 for v in j+k),'prefix')
    b=[(x+y)//2 for x,y in zip(j,k)]
    h=119*n*n-198**2*sum(v*v for v in b[3:])
    need(h>0,'second-coordinate reality')
    r=[(9*n+1)//2,(400*n+isqrt(h)+99)//198,(200*n+99)//198]
    w=[v-mean for v,mean in zip(r,b)]+[0]*(d-3)
    need(all(0<=v<=5*(n-m) for v in w),'nonnegative suffix')
    for f,bad,data in [(4,5,j),(5,4,k)]:
        x=[v+q for v,q in zip(data,w)]
        need(4*n<x[0]<5*n and all(2*abs(v-n*u)<n for v,u in zip(x[1:],[2,1]+[0]*(d-3))),'neighbors')
        def loss(z):return 100*sum((v-n*u)**2 for v,u in zip(x,[z,2,1]+[0]*(d-3)))-sum(v*v for v in x)
        need(loss(f)<0<loss(bad),'word separation')

def contact():
    cases=0
    for d in range(3,7):
        for n in [14*d,14*d+1]:
            for j,k in combinations(product((0,2),repeat=d),2):
                positive(n,d,j,k);cases+=1
    more=0
    for d,n in [(34,204),(64,65536),(64,(1<<190)+10)]:
        a=2*(n//(6*d))
        for delta in [2,a]:
            for q in [0,a-delta]:
                for i in [0,1,2,d-1]:
                    s=[a]*d;t=[a-delta]*d
                    s[i]=q;t[i]=q+delta
                    positive(n,d,s,t);more+=1
    return dict(exhaustive=cases,large_dimension_probes=more,
        d64_n65536_bits=(171**64-1).bit_length())

def constants():
    need(2*U*Q(84,A)<Q(3,1000),'small drift')
    need(Q(603,1000)<Q(10,11)*Q(7,10),'small condition')
    need(Q(1,2)/Q(7,10)<Q(10,11),'alternative')
    need(24*8*U*Q(1,A)+Q(10,7*P)<Q(3,1000),'large drift')
    need((Q(1,256)+Q(3,1000))/(1-Q(3,1000))<Q(1,100),'large condition')
    need(Q(11,10*(10*2**161+1)*2**894)>Q(1,2**1059),'positive slack')
    need(Q(1,12*49)<Q(119,198**2) and Q(31,9*34**2)<Q(119,198**2),'root')
    need(Q(33,4)+Q(99,7)<Q(91,4) and Q(33,4)+33<Q(91,2),'derivative')
    for count in [31919,32288,32369]:
        need(Q(16384+count,65536)>Q(7,10),'denominator floor')

def review():
    pins={'README.md':'1882204d811c1c540808d402d2297c0bb66fd3ec5b174d2d9d95a54009abaf76',
          'NONNEGATIVE.md':'394bdc554de24321ffafecd61544a33bdedbb54e3e7f8f202733fe347f919ae1'}
    for filename,digest in pins.items():
        need(sha256((HERE.parent/'state'/filename).read_bytes()).hexdigest()==digest,'reviewed bytes')
    constants()
    modes=[('original',33003,32288,32288),('block',32922,32369,32369),('block',33372,32819,31919)]
    examples=[scenario(*args,kind) for args in modes for kind in ('near','cancellation','forced','boundary','extreme')]
    return dict(reviewed_sha256=pins,counts=finite(),BF16_digit_checks=check_digits(),
        positive=contact(),common_suffixes=examples,scope='Constructed streams only. No candidate queries.')

if __name__=='__main__':
    print(json.dumps(review(),sort_keys=True,indent=2))
