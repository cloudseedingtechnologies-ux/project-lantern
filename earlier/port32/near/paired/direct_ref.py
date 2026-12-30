"""Separate validation of Swift. No importing the production reader."""
import struct
from functools import lru_cache
def require(flag):
    if not flag:raise ValueError('invalid direct evidence')
@lru_cache(1)
def table(data):
    require(len(data)==69649 and not any(data[62464:]))
    out={}
    for j in range(1024):
        q,d=divmod(j,64);key=(q+1,d+1)
        t=(q+1)*(d+1)
        lo=hi=a=b=1<<580
        for i in range(1,161):
            a=a*t//(512*i);b=(b*t+512*i-1)//(512*i)
            lo+=a;hi+=b
        # Tail below term 160 for exponents in [0,2].
        z=int.from_bytes(data[61*j:61*(j+1)],'little')
        require(lo>>100==z==(hi+b)>>100)
        out[key]=z
    return out
def layout(raw,payload,rom):
    require(len(raw)==20480 and len(payload)==15872)
    sums={}
    for k,*v in struct.iter_unpack('<5h',raw):
        require(all(-128<=x<=128 for x in [k]+v))
        row=sums.setdefault(k,[0]*5)
        for i,x in enumerate([1]+v):row[i]+=x
    n=len(sums);mask=sum(1<<j for j in range(4)if not any(r[j+1]for r in sums.values()))
    require(int.from_bytes(payload[:2],'little')==n and payload[2]==mask and not any(payload[3+14*n:]))
    for j,(k,row)in enumerate(sorted(sums.items())):
        buf=payload[3+j*14:17+j*14]
        require(struct.unpack('<hH',buf[:4])==(k,row[0]))
        b=int.from_bytes(buf[4:],'little')
        for v in row[1:]:
            require(v%(1<<20)==b%(1<<20))
            b>>=20
    powers=table(rom)
    def one(q):
        order=sorted(sums,key=lambda k:k*q)
        weights={order[0]:1<<480}
        for left,right in zip(order,order[1:]):
            w=weights[left]
            full,rem=divmod(abs(left-right),64)
            for part in [64]*full+([rem]if rem else []):
                w=w*powers[abs(q),part]//(1<<480)
                require(0<w<1<<492)
            weights[right]=w
        z=[sum(weights[k]*u[i]for k,u in sums.items())for i in range(5)]
        return (tuple((x<<456)//z[0]for x in z[1:]),330,2,mask)
    return one
