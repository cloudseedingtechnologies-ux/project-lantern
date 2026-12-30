"""Sign-of-underflow diagnostic. Fixed integer fixtures, no random inputs."""
import struct
F=(1,2,3,5,7,4,11,9,13,1,8,12,10,6,2,3,5,7,1,4,3,9,6,2,8,4,5,1,11,7,3,13,5,2,1,8,10,11,9,2,3,1,7)
# Each entry (a,h) contributes h times the antisymmetric part of X^a P(X).
GROUPS=(
    ('simple',36,((-126,1),(-104,-1))),
    ('dual',40,tuple(enumerate((-1,4,-6,4,-5,4,0,1,2,-1),-127))),
    ('three',36,tuple(enumerate((0,-1,0,0,-1,1,-1,1,0,-1,1,0,0,0,-1,0,-1,1,1,0,1,0),-127))),
    ('reversed',36,((-126,1),)),
    ('sparse',21,())
)
def poly(factors):
    p=[1]
    for h in factors:p=[a-b for a,b in zip([0]*h+p,p+[0]*h)]
    return p
def coeffs(j,terms):
    if not terms:
        return -16,poly([1]*13+[2]*6+[3]*2)
    p=poly(F[:j]);a=[0]*255
    for k,h in terms:
        for i,z in enumerate(p,k):
            a[127+i]+=h*z
            a[127-i]-=h*z
    return -127,a
def wire(j,c,start,side):
    # One four-row block supports a doubled signal sum up to 512 ticks.
    count=[max(1,(abs(x)+255)//256)for x in c]
    if sum(count)>512:raise ValueError('capacity')
    for i in range(512-sum(count)):count[i%len(c)]+=1
    raw=bytearray()
    for k,(x,r) in enumerate(zip(c,count),start):
        a,b=divmod(x,2*r)
        for u in range(2*r):
            for v in (0,1):
                z=(a+int(u<b))*(side if side else (1-2*v))
                high=(127+int(2*(u%2)+v>0))*(1-2*(j%2))
                t=[z,-z,high,(1-2*v)*128]
                raw.extend(struct.pack('<5h',k,*(t[j%4:]+t[:j%4])))
    if len(raw)!=20480:raise ValueError('row count')
    return bytes(raw)
def cases():
    for j,(name,degree,terms)in enumerate(GROUPS):
        start,c=coeffs(degree,terms)
        for i,side in enumerate((1,-1,0)):
            yield f'zero{j*3+i:02d}',wire(j,c,start,side)
