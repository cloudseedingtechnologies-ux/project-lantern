from math import factorial
def exptable(k,n=48):
    h=n+1
    a=factorial(h)<<(h*k)
    l=[sum((factorial(h)//factorial(i))*j**i<<(k*(h-i)) for i in range(h)) for j in range(13)]
    u=[x+2*j**h for j,x in enumerate(l)]
    return a,l,u
def evalat(p,a,b):
    return sum(u*a**j*b**(12-j) for j,u in enumerate(p))
def sig(x):return (x>0)-(x<0)
def binlog(x,d):
    m=abs(x).bit_length()-d.bit_length()
    return m-int((abs(x)<<max(0,-m))<(d<<max(0,m)))
def dot(p,u,v):
    return sum(a*(u[j] if a>=0 else v[j]) for j,a in enumerate(p))
if __name__=='__main__':
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from probe import *
    for k in range(121,131):
        s=-1 if k==130 else 1
        z=deliver(k,s)
        p=z['f']
        a,l,u=exptable(k)
        m=dot(p,l,u)
        f=dot(p,u,l)
        c=sum(abs(x) for x in p)
        y=l[1]*(1<<4800)//a
        assert y==u[1]*(1<<4800)//a
        lo=evalat(p,y,1<<4800)
        hi=evalat(p,y+1,1<<4800)
        power=wide.powers(z['t'],wide.provision())[1]
        w=(((power[0]<<1600)|power[1])<<1600)|power[2]
        inp=evalat(p,w,1<<4800)
        sup=evalat(p,w+2**42,1<<4800)
        print(k,s,z['status'],z['sig'],binlog(m,a),binlog(m,a*c),sig(lo),sig(hi),sig(inp),sig(sup),binlog(lo,1<<57600))
