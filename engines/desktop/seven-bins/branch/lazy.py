"""Alternative accuracy branch that reproduces the one centered proposal.
Use the low index as a midpoint locator. Only evaluate extra limbs if needed.
eager=True evaluates the high weights even if no such midpoint exists.
Returns actual squared margin endpoints scaled by 2^384 on the selected route.
"""
from desktop import check,encode,units
import quick,fast_center as fast,centered,wide
def delivery(bank,T,image,short,eager=False):
    b=bank if T>=0 else bank[::-1]
    L=quick.powers(abs(T),short)
    it=zip(*b)
    d=next(it)
    mass=sum(d)
    def dot(x):
        a,r,c,h,i,j,k=x
        return (a<<192)+r*L[1]+c*L[2]+h*L[3]+i*L[4]+j*L[5]+k*L[6]
    dd=dot(d)
    def upper():
        weights=fast.powers(T,image,centered.route(T))
        return weights,fast.contract(d,weights)
    high=upper() if eager else None
    limit=1<<(189+(mass-1).bit_length())
    words=[]
    guard=True
    nq=nr=sq=sr=resolved=0
    for v in it:
        n=dot(v)
        i=encode(n,dd)
        z=units(i)
        if T:
            low=z+units(i-1)
            top=z+units(i+1)
            if (((n<<1)-low*dd)<<37)<dd:
                side,mid=-1,low
            elif ((top*dd-(n<<1))<<37)<dd:
                side,mid=1,top
            else:
                side=0
            if side:
                if high is None:high=upper()
                resolved+=1
                W,(dh,dm,dl)=high
                nh,nm,nl=fast.contract(v,W)
                h,m,l=wide.norm((nh<<1)-mid*dh,(nm<<1)-mid*dm,(nl<<1)-mid*dl)
                if (i&1 if h==m==l==0 else ((h>=0)==(side==1))):
                    i+=side
                    z=units(i)
                weak=(h==0 and m==0 and l<=limit) or (h==-1 and m==wide.MASK and (wide.MASK^l)<limit)
                if weak and guard:
                    guard=i%2==0 and all(2*x==mid*y for x,y in zip(v,d))
        words.append(i if i>=0 else 32768-i)
        r=n-dd*z
        nq+=abs(n)
        nr+=abs(r)
        sq+=n*n
        sr+=r*r
    E=mass<<151
    center=sq-100*sr
    radius=0 if T==0 else E*((nq<<1)+400*nr+25664*E)
    check(center>radius)
    return tuple(words),"YES",guard,center-radius,center+radius,resolved
def decide(bank,t,image,short,eager=False):
    check(type(t) is int and abs(t)<=quick.A and len(image)==1298)
    if quick.select(bank,t):return "filtered",delivery(bank,t,image,short,eager)
    return "centered",fast.decide(bank,t,image)
