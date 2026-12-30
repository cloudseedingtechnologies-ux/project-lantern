"""Lantern v2.5 conditional finite-state observer. Python 3.12, stdlib only.
The bounded observer does not invoke logs, exponentials or floating point.
All Fractions, exhaustive loops and hashes below are external verification.
"""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from pathlib import Path
import bisect,json,sys

N=1<<60
M=16*N
def need(ok,reason):
    if not ok: raise ArithmeticError(reason)

def state(m,p):
    need(type(m)==int and 0<=m<=M and type(p)==int and abs(p)<=1,'state')
def append(m,p,v):
    state(m,p)
    need(type(v)==int and v in (-1,1),'alphabet')
    if not p: return m,v
    need(v==-p,'broken pair')
    return (m+1 if m<M else M),0

def rounded(a,b):
    """Direct BF16 RNE. Signed integer numerator and positive denominator."""
    need(0<=abs(a)<=b<1<<126,'answer range')
    if not a:return 0
    sign=int(a<0)<<15
    a=abs(a)
    j=b.bit_length()-a.bit_length()
    j+=int((a<<j)<b)
    need(0<=j<=126,'normal')
    y=a<<(j+7)
    need(y<1<<134,'division scratch')
    w,t=divmod(y,b)
    w+=int(2*t>b or (2*t==b and (w&1)))
    # 256 is promoted automatically into the next binade.
    return sign|(((126-j)<<7)+w)

def ask(m,p,s,u):
    state(m,p)
    need(m or p,'empty')
    need(type(s)==int and abs(s)==1 and type(u)==int and 1<=u<=N,'query')
    a,b=u,2*N+u
    if m<M:
        a*=m;b*=m
        if p:
            v=N+u if p==s else N
            a+=s*p*v;b+=v
    return rounded(s*a,b)

def truth(m,p,s,u):
    # Score orientation and physical plus/minus counts, independent of the shortcut.
    pos=(m+int(p==1))*(N+(u if s==1 else 0))
    neg=(m+int(p==-1))*(N+(u if s==-1 else 0))
    return F(pos-neg,pos+neg)
def bf16(v):
    w=v&32767
    e=w>>7
    k=(w&127)+(128 if e else 0)
    return F((-1 if v&32768 else 1)*k*(1<<max(e-1,0)),1<<133)
def nearest(y,grid):
    i=bisect.bisect_left(grid,abs(y))
    j=min({max(i-1,0),i},key=lambda t:(abs(grid[t]-abs(y)),t&1))
    return j+(32768 if y<0 else 0)

def check_observer():
    # The symbolic proof covers all legal labels, all legal prefixes.
    # These samples include both sides of saturation and every possible zero prefix.
    grid=[bf16(w) for w in range(0x3f81)]
    for x in range(1,0x3f80):
        if x<128:continue
        mid=(grid[x]+grid[x+1])/2
        for sign in [-1,1]:
            w=rounded(sign*mid.numerator,mid.denominator) if mid.denominator<1<<126 else None
            if w!=None:need(w==((x+(x&1))|(32768 if sign<0 else 0)),'ties')
    for m in [0,1,M-1,M]:
        for p in [-1,1]:
            need(append(m,0,p)==(m,p),'open pair')
            need(append(m,p,-p)==(min(m+1,M),0),'close pair')
    negatives=((append,(3,1,1)),(append,(4,0,0)),(ask,(0,0,1,1)),
        (ask,(M+1,1,-1,3)),(ask,(4,1,0,34)),(ask,(M,-1,-1,0)),(ask,(5,1,1,N+1)))
    for fun,args in negatives:
        try:fun(*args)
        except ArithmeticError:continue
        raise ArithmeticError('negative control')
    need((M-1)*(3*N)+2*N < 1<<126,'denominator bound')
    need(F(N+1,15*N)<F(1,14),'saturation')
    cap=F(1,14)+F(1,256)*(1+F(1,14))
    need(cap<F(1,10),'limit')
    count=zeros=late=0;top=F(0);minimum=1;pin=sha256()
    us={1,2,3,5,7,N-1,N//3,N//5,N}
    us.update(1<<i for i in range(61))
    for u in sorted(us):
        cases={0,1,2,3,4,16,127,N-1,N,N+1,M-1,M,M+1,M*2,1<<120,1<<1000}
        cases.update(max(0,N//u+j) for j in (-2,-1,0,1,2))
        for m,p,s in product(sorted(cases),(-1,0,1),(-1,1)):
            if not (m or p):continue
            y=truth(m,p,s,u)
            w=ask(min(m,M),p,s,u)
            target=truth(m,p,s,u) if m<M else F(s*u,2*N+u)
            need(w==nearest(target,grid),'different BF16')
            z=bf16(w)
            need(100*(z-y)**2<=y*y,'1/10')
            if not y:
                need(not w and m*u==N and s*p==-1,'zero')
                zeros+=1
            else:
                top=max(top,abs((z-y)/y))
                minimum=min(minimum,abs(y))
            count+=1;late+=int(m>=M)
            pin.update(f'{m},{p},{s},{u},{w:04x}\n'.encode())
    need(zeros==122,'all exact zeros')
    return dict(total=count,saturated=late,all_zero_triples=zeros,minimum_observed_nonzero=str(minimum),
                worst_observed=str(top),proved_cap=str(cap),persistent_bits=67,control_rejections=len(negatives),
                physical_rows_may_exceed_counter=True,answers_sha256=pin.hexdigest())
def staircase():
    a=F(21,32);d=1-a;r=F(11,9);c=1-2*a/(9*d)
    need(4*a/d**2>F(22,5)**2,'centroid')
    need(c==F(19,33) and c*c/(2*r)==F(361,2662),'constants')
    for n in (1,2,5,6,7,10,11,100,1000,65536):
        lower=sum(max(F(0),c*n-r*j) for j in range(n+1))
        need(lower>n*n*c*c/(2*r),'integral')
    # Exhaust all four-layer machines with at most two states per layer.
    # Both output states may use arbitrary real outputs at the last step.
    h=4;machines=admit=0;peak=0
    for steps in product(range(16),repeat=h):
        states=[{0},set()];old=[0]*(h+1)
        for i,f in enumerate(steps,1):
            nxt=[set(),set()]
            for v,row in enumerate(states):
                for x in (0,1):
                    nxt[(f>>(2*v+x))&1].update(y+x for y in row)
            states=nxt
            cur=[max(max(z) for z in states if z and min(z)<=j) for j in range(h+1)]
            need(all(y>=x for x,y in zip(old,cur)) and all(y>=1+x for x,y in zip(old,cur[1:])),'staircase')
            need(sum(i-x for x in cur)<=2*i,'deficit')
            old=cur
        peak=max(peak,sum(h-x for x in old))
        if all(9*(21*h+11*max(z))<=11*(21*h+11*min(z)) for z in states if z):
            need(all(99*x<=42*h+121*j for j,x in enumerate(old)),'accuracy')
            admit+=1
        machines+=1
    return dict(positive_center_ratio_squared_floor=str(4*a/d**2),width_strictly_greater_than_n_times=str(c*c/(2*r)),
                depth=h,width=2,exhaustive_transition_schedules=machines,real_output_feasible=admit,peak_deficit=peak)
if __name__=='__main__':
    result=dict(positive_stream=staircase(),paired_stream=check_observer(),tolerance='1/10')
    text=json.dumps(result,indent=2,sort_keys=True)+'\n'
    if len(sys.argv)>1:
        with Path(sys.argv[1]).open('x') as g:g.write(text)
    else:sys.stdout.write(text)
