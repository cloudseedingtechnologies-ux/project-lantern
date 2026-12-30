"""Offline algebra for only the three Zoom development sign holds. No score changes."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from comparison import *
def conv(x,y):
    return [sum(x[j]*y[i-j] for j in range(7) if 0<=i-j<7)for i in range(13)]
def factor(f,c,d):
    u=conv(c,d);v=conv(c,c)
    for i in range(13):
        for j in range(i):
            h=u[i]*v[j]-u[j]*v[i]
            if h:
                a=Fraction(f[i]*v[j]-f[j]*v[i],h)
                b=Fraction(f[j]*u[i]-f[i]*u[j],h)
                require(all(a*w+b*s==z for w,s,z in zip(u,v,f)),'cofactor')
                return a,b
    raise ValueError()
def check(top):
    import math
    for i in (1,2):
        for row in pairs(top/('zoom'+str(i)),i+2):
            key,token,fam,label,t,r,shared,d,n,v,w=row
            ans,s,nr,lo,hi,flip,pick,sq,active,*_=v
            if s!='HOLD':continue
            require(nr and lo<0<=hi and pick>=0 and 0<abs(t)<=1<<34,'scope')
            z=unpack(ans)
            W,G,B,x,ev=prefix(abs(t),True)
            H=[u>>B for u in W];den=sum(a*b for a,b in zip(d,H))
            col=n[pick];num=sum(a*b for a,b in zip(col,H))
            raw=reader._round(num,den);k=raw if raw<32768 else 32768-raw
            gap,e,m=min((abs(2*num-den*(mag(k)+mag(k+i))),i,mag(k)+mag(k+i))for i in [-1,1])
            c=[2*a-m*b for a,b in zip(col,d)]
            f=reader._poly(d,n,reader._vector(z))
            a,b=factor(f,c,d)
            u=sum(v*w for v,w in zip(c,W))
            g=1<<296
            require(abs(u)>g and a*u>0 and ((abs(u)+g)<<32)<den<<B and abs(b)<(1<<32)*abs(a),'sign')
            yield dict(draw=i,label=label,key=key,pivot=pick,s=m,a=str(a),b=str(b),u_bits=abs(u).bit_length(),sign=1 if u>0 else -1,
             scale_den_lower_bits=(den<<B).bit_length(),proof_interval=[lo,hi],conclusion='positive',status='offline only')
if __name__=='__main__':
    a=list(check(Path(sys.argv[1])))
    require(len(a)==3,'count')
    print(json.dumps(a,indent=2,sort_keys=True))
