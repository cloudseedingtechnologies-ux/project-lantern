"""Exact box decision. Input endpoints are integers in units of 2**-133.
Outputs are decoded BF16 in the same units, with signed zeros identified.
The goal is feasibility at t, not minimizing absolute error on a known point.
"""
from bisect import bisect_left

S=1<<133
def magnitude(code):
    if not 0<=code<0x7f80:
        raise ValueError("nonfinite BF16")
    e,f=divmod(code,128)
    return (128+f)<<(e-1) if e else f
def decode(u):
    return (-1 if u&32768 else 1)*magnitude(u&32767)
MAX=0x7f7f
GRID=tuple(magnitude(k) for k in range(MAX+1))
def neighbors(n,b):
    """Bracketing finite BF16 integers for the rational n/b in scaled units."""
    a=abs(n)
    j=bisect_left(GRID,(a+b-1)//b)
    sg=-1 if n<0 else 1
    if j>MAX:
        return (sg*GRID[-1],)
    if GRID[j]*b==a:
        return (sg*GRID[j],)
    return sg*GRID[j-1],sg*GRID[j]
def nearest(n,b):
    a=abs(n)
    j=bisect_left(GRID,(a+b-1)//b)
    if j>MAX:
        j=MAX
    elif j>0 and (2*a < (GRID[j]+GRID[j-1])*b or
                  (j%2 and 2*a==(GRID[j]+GRID[j-1])*b)):
        j-=1
    return -GRID[j] if n<0 else GRID[j]

def term(z,l,h,P,Q):
    """Q times squared violation for the worse endpoint. t²=P/Q."""
    u=Q*(z-l)**2-P*l*l
    v=Q*(z-h)**2-P*h*h
    return max(u,v)
def risk(z,box,P,Q):
    if len(z)!=len(box) or not 0<=P<Q or not box:
        raise ValueError("bad target")
    return sum(term(a,l,h,P,Q) for a,(l,h) in zip(z,box))

def choose(box,num,den):
    if not box or not 0<=num<den:
        raise ValueError("bad target")
    P,Q=num*num,den*den
    D=Q-P
    mid=[]; uniform=[]; best=[]
    real=0
    for l,h in box:
        if l>h:
            raise ValueError("inverted interval")
        # Real minimizer z = projection of d*(l+h)/2 onto [l,h].
        a=2*Q
        n=max(a*l,min(a*h,D*(l+h)))
        real+=term(n,a*l,a*h,P,Q)
        mid.append(nearest(l+h,2))
        uniform.append(nearest(D*(l+h),a))
        best.append(min(neighbors(n,a),key=lambda z:term(z,l,h,P,Q)))
    choices={'mid':mid,'global':uniform,'adapt':best}
    vals={k:risk(v,box,P,Q) for k,v in choices.items()}
    if vals['adapt']>min(vals.values()) or real>vals['adapt']*(2*Q)**2:
        raise ArithmeticError("dominance violated")
    return choices,dict(**{k:v<=0 for k,v in vals.items()},real=(real<=0))

if __name__=='__main__':
    print('Distances in BF16 example, squared deficits per pair times 100')
    box=[(27*S,27*S),(10*S,16*S)]*32
    choices,flags=choose(box,1,10)
    for k,z in choices.items():
        print(k,[q/S for q in z[:2]],risk(z,box,1,100)/(32*S*S))
    print(flags)
