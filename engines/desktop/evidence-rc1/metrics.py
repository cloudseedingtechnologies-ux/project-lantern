"""All decisions use exact rationals. A proper enclosure denotes an OPEN interval."""
from fractions import Fraction as F
from functools import lru_cache
from reference import need, pow2, scale, rat, interval, TAU

PASS='PASS'
FAIL='FAIL'
HOLD='HOLD'
NA='NA'
def status(ok):return PASS if ok else FAIL
def combine(*xs):
    if not xs:return HOLD
    return FAIL if FAIL in xs else PASS if all(x==PASS for x in xs) else HOLD
def contains(truth,lo,hi):
    a,b=truth
    if lo>hi or hi<a or lo>b:return FAIL
    if lo<=a and b<=hi:return PASS
    if a!=b and (hi==a or lo==b):return FAIL
    return HOLD
def quadratic(i,A,B,C):
    # For A>0, determine A*t^2+B*t+C <= 0 throughout the reference.
    a,b=i
    need(a<=b and A>0,'positive quadratic')
    def f(t):return (A*t+B)*t+C
    if max(f(a),f(b))<=0:return PASS
    t=min(b,max(a,-B/(2*A)))
    y=f(t)
    if y>0 or y==0 and t in (a,b):return FAIL
    return HOLD
def norm2(x):
    return sum((v*v for v in x if v),F(0))
def diff2(x,y):
    need(len(x)==len(y),'shape')
    return sum(((a-b)**2 for a,b in zip(x,y) if a!=b),F(0))
def delivery(i,axis,z):
    need(len(z)==64,'actual output length')
    return quadratic(i,1-TAU**2,-2*z[axis],norm2(z))
def ball(i,axis,y,e):
    need(len(y)==64 and e>=0,'ball')
    return quadratic(i,F(1),-2*y[axis],norm2(y)-e*e)
def box(y,z,e):
    # ||a*y-z|| + a*e <= tau*||z||. Square, isolate and square with sign check.
    a=1-TAU**2
    d=diff2([a*t for t in y],z)
    k=(a*e)**2
    rest=TAU**2*norm2(z)-d-k
    return status(e>=0 and rest>=0 and rest**2>=4*k*d)
GRID={'FP64':(53,-1022,1023),'FP32':(24,-126,127),'BF16':(8,-126,127)}
def floorlog(x):
    e=x.numerator.bit_length()-x.denominator.bit_length()
    return e-int(x<pow2(e))
@lru_cache(8192)
def rounding(x,mode,direction='nearest'):
    if x==0:return F(0)
    if x<0:
        need(direction=='nearest','direction')
        return -rounding(-x,mode)
    p,emin,emax=GRID[mode]
    grid=pow2(max(emin,floorlog(x))-p+1)
    m,r=divmod(x,grid)
    if direction=='up':m+=int(r>0)
    elif direction=='nearest':m+=int(2*r>grid or (2*r==grid and m%2!=0))
    else:raise ValueError(direction)
    answer=m*grid
    if answer>pow2(emax+1)-pow2(emax+1-p):raise OverflowError('return format overflow')
    return answer
def format_ok(z,mode):
    try:return status(all(rounding(x,mode)==x for x in z))
    except OverflowError:return FAIL
@lru_cache(None)
def attainable(i,mode):
    a,b=i if i[0]>=0 else (-i[1],-i[0])
    need(0<=a<=b,'target has fixed sign')
    # Inactive components can only worsen squared error. Test if the positive
    # format grid meets the scalar tolerance interval. This includes subnormals.
    worst=rounding((1-TAU)*b,mode,'up')
    best=rounding((1-TAU)*a,mode,'up')
    verdict=PASS if worst<=(1+TAU)*a else FAIL if best>(1+TAU)*b else HOLD
    lo=rounding(i[0],mode);hi=rounding(i[1],mode)
    return verdict,(rat(lo) if lo==hi else 'undecided')
def rel_interval(i,axis,z):
    if i==(0,0):
        return 'undefined for zero target'
    need(i[0]*i[1]>0,'nonzero')
    # Exact squared relative error for arbitrary coordinates, convex in 1/t.
    a,b=sorted([1/i[0],1/i[1]])
    s=norm2(z)
    if not s:return interval((F(1),F(1)))
    if diff2(z,[z[axis] if j==axis else 0 for j in range(64)])==0:
        # The distance in units of the target is scalar in these fixtures.
        u,v=sorted((z[axis]*a-1,z[axis]*b-1))
        return [rat(0 if u<=0<=v else min(u*u,v*v)),rat(max(u*u,v*v)),'closed']
    f=lambda r:s*r*r-2*z[axis]*r+1
    return [rat(f(max(a,min(b,z[axis]/s)))),rat(max(f(a),f(b))),'closed']
def link_claims(c,target,y,z,b,weighted,progressive,prog_target):
    # 411, section 4. Also evaluate the alternative V(s) comment in 407.
    # No radius is used to decide contract accuracy.
    rep,bw,bp,ba,bo,E=b
    if min(b)<0:raise ValueError('negative radius')
    L={}
    L['link1']=status(rep>=0)
    L['link2']=contains(target,weighted-bw,weighted+bw)
    L['link2_Vs']=contains(prog_target,progressive-bw,progressive+bw)
    L['link3']=status(abs(weighted-progressive)<=bp)
    L['link4']=ball((progressive,progressive),c,y,ba)
    L['output_diagnostic']=status(diff2(y,z)<=bo**2)
    L['pre_sum']=status(E>=sum(b[:4]))
    L['proxy']=ball(target,c,y,E)
    L['box_03']=box(y,z,E)
    return L
def progressive_target(s,groups,vs,ref):
    # Interval for sum(w* V(s)), preserving exact cancellation of tied rows.
    key,w= ('max',ref['near']) if s['family']=='max' else ('other',ref['tail'])
    vals=[u for g,u in zip(groups,vs) if g==key]
    mean=sum(vals,F(0))/len(vals)
    if key=='other':
        a,b=scale(w,vs[groups.index('tail')]-mean)
        return mean+a,mean+b
    near,far=[sum((x-mean for g,x in zip(groups,vs) if g==kind),F(0)) for kind in ('near','far')]
    # Shift by the exact average of the maxima. Correct for the ties at d=0.
    if not s['d_exp']:near,far=near+far,F(0)
    a,b=scale(w,near)
    x,y=scale(ref['far'],far)
    return mean+a+x,mean+b+y
MANDATORY=frozenset(('format','accuracy','weight_witness','link1','link2','link2_Vs','link3',
                     'link4','output_diagnostic','pre_sum','proxy','box_03'))
def certificate(claims,proof):
    # No implicit pass on an empty or incomplete evidence set.
    if proof==FAIL:return FAIL
    if not isinstance(claims,dict):return HOLD
    if set(claims)-MANDATORY or FAIL in claims.values():return FAIL
    if set(claims)!=MANDATORY or proof!=PASS:return HOLD
    return combine(*claims.values())

def envelope_claims(c,target,y,budget,tags,orig,prog,lo,hi):
    """Enclose even per-token mixtures of the two permitted ex_hi evaluation orders."""
    def image(v):
        a,b=F(0),F(0)
        for t,x in zip(tags,v):
            if not x:continue
            left,right=lo[t]*x,hi[t]*x
            a+=min(left,right);b+=max(left,right)
        return a,b
    def within(target,span,B):
        l,h=span
        if contains(target,l-B,h+B)==FAIL:return FAIL
        if contains(target,h-B,l+B)==PASS:return PASS
        return HOLD
    s=image(orig)
    p=image(prog)
    u=image([a-b for a,b in zip(orig,prog)])
    # Here span endpoints are attainable, so do not use strict endpoint logic on them.
    rep,bw,bp,ba,bo,E=budget
    other=norm2(y)-y[c]*y[c]
    dmin=max(p[0]-y[c],y[c]-p[1],0)
    dmax=max(abs(p[0]-y[c]),abs(p[1]-y[c]))
    return dict(link2_all_orders=within(target,s,bw),
                link3_all_orders=PASS if -bp<=u[0]<=u[1]<=bp else FAIL if u[1]<-bp or u[0]>bp else HOLD,
                link4_all_orders=PASS if dmax*dmax+other<=ba*ba else FAIL if dmin*dmin+other>ba*ba else HOLD,
                weighted_min=rat(s[0]),weighted_max=rat(s[1]))
