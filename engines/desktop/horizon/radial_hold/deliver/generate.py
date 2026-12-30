"""Sealed private synthetic panel. No disk reads. Metadata belongs only to the grader."""
from hashlib import sha256
from math import comb

# Fixed stride prefixes from the prior independent direction and contact controls.
E=(1,1,2,3,3,5,4,7,6,9,8,11,5,13,2,7,1,4,17,10,3,1,5,4,7,11,6,1,5,2,
   16,9,8,12,6,4,3,9,15,13,19,11,7,3,10,2,14,8,5,2,1,3,1,4,5,7)
D=(1,1,2,3,3,5,4,7,6,9,8,11,5,13,17,19,14,2,1,7,11,13,16,12,10,23,
   4,9,15,10,3,25,7,5,2,8,6,22,20,1,8,5,17,11,12,4,3,1,2,5,7,9,13,
   4,29,31,1,11,9,21,3,19,7,13,6,18,15,10,5,16,14,8,17)
Y=(1,1,2,3,3,5,4,7,6,9,8,11,5,13,17,19,14,23,11,12,16,10,7,4,2,9,
   13,15,1,25,5,21,20,6,7,8,17,18,12,19,2,15,3,22,10,13,4,6,1,11,
   14,8,9,5,3,4,7,1,21,2,17,9,16,23,5,11,13,6,10)

def check(ok,msg):
    if not ok:
        raise ValueError(msg)

class Tape:
    def __init__(self,seed,label):
        check(type(seed) is bytes and len(seed)==32,'expected 32 seed bytes')
        self.tag=b'radial-1\0'+seed+label.encode('ascii')+b'\0'
        self.counter=0
    def choose(self,n):
        check(0<n<2**32,'choice')
        while True:
            r=sha256(self.tag+self.counter.to_bytes(8,'little')).digest()
            self.counter+=1
            u=int.from_bytes(r[:4],'little')
            if u<2**32//n*n:
                return u%n
    def mix(self,items):
        a=list(items)
        for i in range(len(a)-1,0,-1):
            j=self.choose(i+1)
            a[i],a[j]=a[j],a[i]
        return a
    def sign(self):
        return 1-2*self.choose(2)

def combine(*pieces):
    # linear combination of shifted dense coefficient vectors
    z=[0]*max(len(p)+h for h,b,p in pieces)
    for h,b,p in pieces:
        for i,a in enumerate(p):
            z[h+i]+=b*a
    return z

def product(strides,*extra):
    p=[1]
    for k,a,b in [(r,1,-1) for r in strides]+list(extra):
        p=combine((0,a,p),(k,b,p))
    return p

def terminal(p,shifts):
    return combine(*[(abs(k),1 if k>=0 else -1,p) for k in shifts])

def center(p):
    return {i-len(p)//2:a for i,a in enumerate(p) if a}

def echo(prefix,k):
    a=terminal(product(prefix[:k]),(0,20,25,-195,-249))
    b=product(prefix[:k+5])
    return a,b

def points(coeffs,base,requested=0):
    active=set().union(*coeffs)
    if requested:
        check(len(active)<=requested,'too many initial sites')
        for s in range(-512,512):
            if len(active)==requested:
                break
            active.add(s)
    out={}
    for s in sorted(active):
        v=tuple(p.get(s,0)for p in coeffs)
        c=1
        for h,w in zip(base,v):
            if h%2:
                c=max(c,1+(abs(w)-1)//(512-h if w>0 else 512+h))
            else:
                check(h==0 or (h==256 and not w),'unexpected constant')
                c=max(c,(abs(w)+127)//128)
        for h,w in zip(base,v):
            if h%2:
                c+=(-h*w-c)%4
                break
        out[s]=(c,v)
    return out

def packed(p,base,a,extra=None,requested=0,side=1,fork=False):
    # Reserve all physical rows before spreading the remaining zero-residual ballast.
    sites=points(p,base,requested)
    free=2048-sum(c for c,v in sites.values())
    check(free>=0,'site capacity')
    if extra is None:
        extra={min(sites) if side<0 else max(sites):free}
    check(sum(extra.values())==free and set(extra)<=sites.keys(),'ballast')
    rows=[]
    for s,(c,v) in sites.items():
        c+=extra.get(s,0)
        if fork:
            t=(s//8)*8+(-s)%8
            x,y=(s+t)//8,(s-t)//2
            check(4*x-y==t,'second projection')
        else:
            x=max(-128,min(128,s//a))
            y=s-a*x
        check(a*x+y==s,'projection')
        sums=[]
        for m,r in zip(base,v):
            if m%2:
                check((m*c+r)%4==0,'midpoint congruence')
                sums.append((m*c+r)//4)
            else:
                sums.append(m*c//4+r)
        qr=[divmod(val,c)for val in sums]
        rows.extend((x,y,*(q+int(i<rem)for q,rem in qr))for i in range(c))
    return rows

def exact(tie):
    rows=[]
    for s in range(-256,256):
        x,y=divmod(s,3)
        h=1+abs(s)%17
        for u in (0,1):
            z=h*(1-2*u)
            # Two sites share the score. Their physical row sums cancel only on-axis.
            for i in (0,1):
                v=(64+z+int(u==i==0),65-z-int(u==i==0)) if tie else (z,-z)
                rows.append((x+u,y-3*u,*v,2*z,-3*z))
    return rows

def templates():
    # Yield label, family, common transform group, primitive, lane centers and raw rows.
    for alt in (0,1):
        second=(119,-1,2) if alt else (119,2,-1)
        t=product(E[:53],(178,2,-1),second)
        base=(257,0,0,0)
        label='switch'+str(alt)
        yield label,'switch',label,3,base,packed((center(t),{},{},{}),base,3)
        u=product(Y[:58],(178,2,-1),second,(89,2,-1))
        base=(0,0,0,256*alt)
        label='triple'+str(alt)
        yield label,'triple',label,3,base,packed((center(u),center([-x for x in u]),{},{}),base,3)
    for h in (-1,1):
        a,b=echo(D,57)
        y=combine((0,-1,a),(80,4*h,b))
        base=(257,259,0,0)
        label='dual'+str(h)
        yield label,'dual','dual',4,base,packed((center(a),center(y),{},{}),base,4)
        a,b=echo(D,59)
        p=combine((0,1,a),(80,h,b))
        base=(257,0,0,0)
        label='single'+str(h)
        yield label,'single','single',4,base,packed((center(p),{},{},{}),base,4)
    for j,(profile,k) in enumerate(((D,68),(Y,64))):
        a,b=echo(profile,k)
        x=combine((0,1,a),(80,-1,b))
        y=combine((0,1,a),(80,1,b))
        base=(0,0,0,256*j)
        label='echo'+str(j)
        yield label,'echo',label,4,base,packed((center(x),center(y),center(a),{}),base,4)
    for k in (65,67):
        f=product(D[:k])
        a=center(terminal(f,(0,292,-363)))
        for j,t in enumerate(((0,137,-255),(0,20,25,-195,-249))):
            b=center(terminal(f,t))
            inv={(s//8)*8+(-s)%8:v for s,v in b.items()}
            base=(0,0,0,256*j)
            label='fork'+str(k)+str(j)
            yield label,'fork',label,4,base,packed((a,inv,{},{}),base,4,side=2*j-1,fork=True)
    # Ballast on seven sites. Adjacent partners differ by a sixth finite difference.
    a=center(product(D[:62],(178,2,-1)))
    b={i-7:4*(-1)**i*comb(13,i) for i in range(14)}
    base=(0,0,0,0)
    for w,start,step,cs in ((9,-246,11,(131,68,155,42,191,59,120)),
                            (11,61,10,(112,170,32,81,195,56,120))):
        for h in (0,1):
            add={start+j*step:c+h*(-1)**j*comb(6,j)for j,c in enumerate(cs)}
            pair='ulp'+str(w)
            yield pair+'_'+str(h),'ulp',pair,4,base,packed((a,b,{},{}),base,4,extra=add)
    a=center(product(E,(178,2,-1)))
    base=(257,0,0,0)
    for J in (558,559):
        yield 'edge'+str(J),'edge','edge',4,base,packed((a,{},{},{}),base,4,requested=J)
    f=product(D[:69])
    a=center(terminal(f,(0,292,-363)))
    b=center(terminal(f,(0,137,-255)))
    base=(0,0,0,256)
    for side in (-1,1):
        yield 'wide'+str(side),'wide','wide',4,base,packed((a,b,{},{}),base,4,requested=1024,side=side)
    for tie in (0,1):
        base=(257,259,0,0) if tie else (0,0,0,0)
        yield 'exact'+str(tie),'exact','exact',3,base,exact(tie)

def draw(seed):
    for i,(tag,family,group,a,base,rows) in enumerate(Tape(seed,'order').mix(templates())):
        t=Tape(seed,group)
        sx,sy,swap=t.sign(),t.sign(),t.choose(2)
        order=t.mix(range(4))
        signs=[t.sign() for _ in order]
        def xy(x,y):
            return (sy*y,sx*x) if swap else (sx*x,sy*y)
        q=xy(a,1)
        r=xy(a,-1)
        queries=[(k*q[0],k*q[1])for k in range(1,16//(a+1)+1)]
        if family=='fork':
            queries.extend((k*r[0],k*r[1])for k in (1,2,3))
        else:
            queries.extend([xy(a,0),xy(a,2)])
        queries=t.mix(queries+[(-x,-y) for x,y in queries])
        data=t.mix([(*xy(x,y),*(signs[j]*u[lane] for j,lane in enumerate(order)))
                    for x,y,*u in rows])
        check(len(data)==2048 and all(len(row)==6 and max(map(abs,row))<=128
                                     for row in data),'physical wire')
        check(6<=len(set(queries))==len(queries)<=12 and
              all(1<=abs(x)+abs(y)<=16 for x,y in queries),'queries')
        yield 'rad%02d'%i,family,data,queries,dict(tag=tag,group=group,base=base,q=q,r=r,
                                                  order=order,signs=signs)

def cases(seed_bytes):
    for name,family,rows,queries,meta in draw(seed_bytes):
        yield name,family,rows,queries
