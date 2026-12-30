"""Carry arithmetic controls. Uses no project inputs or candidate imports."""
import json, os, sys
from collections import Counter, defaultdict
from fractions import Fraction as R
from hashlib import sha256
from itertools import product
from math import factorial

tests, peaks = Counter(), Counter()
def check(name, ok):
    if not ok:
        raise ArithmeticError(name)
    tests[name] += 1

def tracked(label, x, limit=1023):
    n = abs(x).bit_length()
    if n > limit:
        raise OverflowError((label,n))
    peaks[label] = max(peaks[label],n)
    return x

def mul(x,y):
    return tracked('product',tracked('operand',x,511)*tracked('operand',y,511))

H = 1<<336
M = H*H
C,Q = 1<<126,1<<480
def high(x,y):
    a,b = divmod(x,H)
    c,d = divmod(y,H)
    middle = tracked('cross sum',mul(a,d)+mul(b,c)+(mul(b,d)>>336))
    return tracked('weight',mul(a,c)+(middle>>336))

def split(x,v):
    a,b = divmod(x,H)
    return tracked('split sum',(mul(a,v)<<336)+mul(b,v))

def ratio(v,t,f):
    a = min(310,126+f)
    b = 126+f-a
    p = tracked('first dividend',v<<a)
    q = tracked('first quotient',p//t,318)
    rem = p-split(t,q)
    check('Euclidean remainder', 0<=rem<t and b<=312)
    mu = tracked('final quotient',(q<<b)+tracked('second dividend',rem<<b)//t)
    check('signed split division', mu==(v<<(126+f))//t)
    return mu

# Unrestricted-size reference only, unit 2^-768. Positive Taylor sum and directed reciprocal.
S = 1<<768
check('Taylor remainder', 2*8**241*S<factorial(241))
def direct(j):
    if not j:
        return S,S
    n=d=1
    for i in range(240,0,-1):
        d *= 512*i
        n = d+j*n
    u = n*S//d
    return u,u+2

rho = direct(1)[0]>>96
check('rho floor', rho==direct(1)[1]>>96 and rho.bit_length()==673)
def floor480(t):
    l,h = direct(abs(t))
    if t<0:
        l,h = S*S//h, -(-S*S//l)
    check('Q480 floor', (l>>288)==(h>>288))
    return l>>288

ticks = [-2048]+[1<<i for i in range(2,12)]
rom = rho.to_bytes(85,'little')+b''.join(floor480(t).to_bytes(61,'little') for t in ticks)
check('ROM allocation',len(rom)==756 and 69649-68850-len(rom)==43)
check('t=1 and t=2', (rho>>192)==floor480(1) and (high(rho,rho)>>192)==floor480(2))
w=M
worst=R(0)
for j in range(4097):
    if j:
        nxt=high(w,rho)
        check('split recurrence', nxt==w*rho//M and nxt>w)
        w=nxt
    lo,hi = direct(j)
    check('prefix loss', M<=w<3025*M and (w<<96)<=lo and (hi-(w<<96))*M<=2*j*lo)
    worst=max(worst,R((hi-(w<<96))*M,lo))
    for v in (-262144,128,262144):
        check('split weighted sum', split(w,v)==w*v)
check('endpoint exponential',hi<3025*S)
out = dict(host=[sys.version.split()[0],sys.platform,sorted(os.sched_getaffinity(0)),os.nice(0)],
           rom=dict(bytes=len(rom),after_rho=ticks,sha256_payload=sha256(rom).hexdigest()),
           relative_error_times_M_ceiling=worst.__ceil__())

# Screen and the integer margin for the frozen Q234 Quartz path.
P,B = 1<<234,1<<344
bD=R(56*2048*(1<<110)+1,37*B)
bN=R(C*(56*262144*(1<<110)+1),37*B)
check('center fractions', bD<R(1,1<<222) and bN<R(1,1<<89) and 32*bD+bN<R(1,1<<80))
check('tight screen', R(1,4)*(1-bD)-bN>R(1,5) and 32*(1+bD)+bN+R(2,1<<44)<R(65,2))
check('first vote high', 16*(1-bD)-bN>15 and R(1,256)+R(1,15)+R(11,10)*(3+R(1,1<<24))/120<R(1,10))
check('first vote low', 10*(7-2)>2*(7+2))
d = R(56,P)+R(1,37*B)
err = (2*C*(R(128*56,P)+R(1,37*B))+12*d)/(1-d)
L,U=R(999,10000),R(1001,10000)
check('norm bounds', 1/(L-R(1,256))<12 and 1/L<R(1002,100) and U*12<2)
check('relative bin displacement', err<R(1,1<<94) and 424*err+99*err**2<R(1,1<<85))
for m,unit,den in ((3,1,200),(R(1002,100),4,2020)):
    check('old verdict gap', 100*m*m*(U+R(1,10))<den and (unit-R(1,32))*512>den)

def nearest(x,K):
    a,b=divmod(abs(x),K)
    a+=int(2*b>K or (2*b==K and a%2))
    return -a if x<0 else a

def vote(mu,K):
    packed = sum((x%(1<<20))<<(20*i) for i,x in enumerate(mu)).to_bytes(10,'little')
    low = int.from_bytes(packed,'little')
    check('four low parts', [((x>>20)<<20)+((low>>(20*i))%(1<<20)) for i,x in enumerate(mu)]==mu)
    gate=limit=need=size=0
    lifted=[]
    for x in mu:
        k=nearest(x,K)
        z=k*K
        lifted.append(z)
        check('nearest', abs(k)<=32 and 2*abs(x-z)<=K and (2*abs(x-z)!=K or not k%2))
        a=abs(mul(99,x)-mul(100,z))+198
        b=mul(10,z)
        c=mul(10,max(0,abs(x-z)-2))
        h=abs(x)+2
        gate=tracked('gate sum',gate+mul(a,a))
        limit=tracked('bound sum',limit+mul(b,b))
        need=tracked('exclusion sum',need+mul(c,c))
        size=tracked('size sum',size+mul(h,h))
    corners=product(*[(x-2,x+2) for x in mu])
    literal=all(100*sum((y-z)**2 for y,z in zip(pt,lifted))<=sum(y*y for y in pt) for pt in corners)
    check('normalized corners', (gate<=limit)==literal and not (literal and need>size))
    if need>size:
        # Minimum residual over the entire integer word lattice, component by component.
        lower=sum(min(max(0,abs(x-j*K)-2)**2 for j in range(-34,35)) for x in mu)
        check('strict exclusion',100*lower>sum((abs(x)+2)**2 for x in mu))

alpha_max=R(11,10)*2*(3+R(1,1<<29))
check('uniform gap', R(11,10)*alpha_max/(1-alpha_max/(1<<44))<R(7261,1000))
check('universal preparation bits', 3025*M<1<<684 and (3025*M*262144<<310)<1<<1012 and
      (3025*M*2048<<312)<1<<1007)
check('universal gate bits', (320<<496)<1<<505 and 4*(320<<496)**2<1<<1012)
schedule=defaultdict(list)
gap={}
for n in range(545):
    h=max(1,(n+18)//19)
    W=min(64,128//h)
    f=min(496,8*W+12)
    check('schedule', 4<=W<=64 and n<=19*h and h*W*4<=512 and (n<=228)==(f>=92))
    check('branch', (n<=38 and f==496) or (39<=n<=57 and f==348) or (58<=n and 44<=f<=268))
    schedule[W,f].append(n)
for (W,f),ns in schedule.items():
    K=1<<f
    check('field bound',33*K<1<<(8*W+19))
    eps=R(8192*(1<<134),M) if f>268 else R(672*(1<<134),Q)
    check('center error', K*eps<=R(1,1<<29))
    alpha=R(11,10)*2*(3+K*eps)
    g=R(11,10)*alpha/(1-alpha/K)
    check('new gap',5*alpha/K<R(9,10) and g<R(7261,1000))
    gap[f]=(g*10**12).__ceil__()
    for t in (2048*M,2047*w+M,2048*w):
        for v in (-128*t,-t+1,-1,0,1,t-1,128*t):
            ratio(v,t,f)
    for j in (-32,-2,-1,0,1,2,32):
        for r in (0,1,K//2-1,K//2,K//2+1,K-1):
            center=j*K+r
            for u0 in (center,-center):
                upper=u0>>20
                lo=u0%(1<<20)
                raw=upper.to_bytes(W,'little',signed=True)
                check('signed transport',(int.from_bytes(raw,'little',signed=True)<<20)+lo==u0)
            if abs(center)*2<65*K:
                vote([center,-center,0,1],K)
    vote([32*K,-32*K,32*K,-32*K],K)
    vote([K//2,-K//2,K//2,-K//2],K)
    vote([32*K-K//2,32*K-K//2,-32*K+K//2,-32*K+K//2],K)
out.update(schedule=[[min(ns),max(ns),W,f] for (W,f),ns in schedule.items()],
           gap_coefficient_in_trillionths_rounded_up=gap, peaks=peaks,checks=tests,count=sum(tests.values()))
print(json.dumps(out,sort_keys=True,indent=2))
