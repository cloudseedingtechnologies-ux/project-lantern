"""Optional branch chosen before proposing any BF16 output. CPU analogue.
Contract: a verified image, validated integer bank and one signed tick.
NO and HOLD are possible only through the unmodified centered policy.
The delivery guard may be false even for a certified accurate vector.
"""
from desktop import check,encode,units
import fast_center
A=1<<149
S=1<<192
HEADER=b"LQ01"+bytes([192,46,18,6,149,64,7,15])
def provision():
    from math import factorial
    check(factorial(47)>2*S)
    last=0
    buf=bytearray(HEADER)
    for i in range(46,0,-1):
        v=S//factorial(i)
        y,r=divmod(v,i+1)
        check(y==last)
        last=v
        buf.append(r)
    return bytes(buf)
def select(bank,t):
    # Only compare positive integers. Earlier bin and coordinate win ties.
    j=max(range(7),key=lambda j:bank[j][0])
    a=bank[j]
    i=max(range(1,65),key=lambda i:abs(a[i]))
    pos=neg=0
    for v in bank:
        x=v[i]
        if x>=0:pos=pos+x if pos else x
        else:neg=neg-x if neg else -x
    b=(1<<150)+abs(t)
    b2=b*b
    b3=b2*b
    b6=b3*b3
    b12=b6*b6
    b15=b12*b3
    return (max(pos,neg)<<2250)>(min(pos,neg)+(a[0]<<9))*b15
def powers(t,rom):
    check(len(rom)==58 and rom[:12]==HEADER)
    c=y=rom[12]
    for j in range(46,1,-1):
        c=c*j+rom[59-j]
        y=c+((y*t)>>149)
    x=S+((y*t)>>149)
    z=[S,x]
    for _ in range(5):z.append(z[-1]*x>>192)
    return z
def delivery(bank,T,rom):
    b=bank if T>=0 else bank[::-1]
    L=powers(abs(T),rom)
    it=zip(*b)
    d=next(it)
    mass=sum(d)
    def dot(x):
        a,r,c,h,i,j,k=x
        return (a<<192)+r*L[1]+c*L[2]+h*L[3]+i*L[4]+j*L[5]+k*L[6]
    dd=dot(d)
    words=[]
    guard=True
    nq=nr=sq=sr=0
    for v in it:
        n=dot(v)
        i=encode(n,dd)
        z=units(i)
        words.append(i if i>=0 else 32768-i)
        r=n-dd*z
        nq+=abs(n)
        nr+=abs(r)
        sq+=n*n
        sr+=r*r
        if guard and T:
            for side in (-1,1):
                mid=z+units(i+side)
                if (abs((n<<1)-mid*dd)<<39)<dd:
                    if i%2 or any((x<<1)!=mid*y for x,y in zip(v,d)):
                        guard=False
                        break
    E=mass<<151
    center=sq-100*sr
    radius=0 if T==0 else E*((nq<<1)+400*nr+25664*E)
    check(center>radius)
    # Margin endpoints scaled by 2^384. Separate record format from the wide reader.
    return tuple(words),"YES",guard,center-radius,center+radius
def decide(bank,t,image,short):
    check(type(t) is int and abs(t)<=A)
    if select(bank,t):return "quick",delivery(bank,t,short)
    return "centered",fast_center.decide(bank,t,image)
