"""Blind synthetic direction panel. Calling cases(seed) reads no files. See README.md."""
from hashlib import sha256
from math import gcd

# Integer product profiles. The labels refer to the search in design.py.
# penalty 7, maximum 25
A=(
    1,1,2,3,3,5,4,7,6,9,8,11,5,13,17,19,14,2,1,7,11,13,16,12,10,
    23,4,9,15,10,3,25,7,5,2,8,6,22,20,1,8,5,17,11,12,4,3,1,2,5,
    7,9,13,4,3,1,10,11,2,6,14,8,5,19,14,9,15,11,13,17,6,16,7,8,21,
    3,4,18,12,
)
# penalty 5, maximum 25
B=(
    1,1,2,3,3,5,4,7,6,9,8,11,5,13,17,19,14,11,23,12,16,10,7,4,2,
    1,13,15,9,10,25,6,5,8,20,7,3,17,4,13,21,15,19,11,2,9,5,1,6,7,
    3,4,2,8,12,1,18,5,14,6,10,22,16,9,3,11,14,8,2,7,12,3,4,10,2,
    1,5,17,
)
# penalty 9, maximum 25
C=(
    1,1,2,3,3,5,4,7,6,9,8,11,5,13,2,7,1,4,17,10,19,14,5,9,23,
    11,16,6,12,15,21,7,13,8,3,2,18,10,9,12,3,15,8,6,4,2,5,14,20,1,
    22,7,17,1,13,11,4,19,16,6,10,25,3,9,5,4,2,14,8,11,7,12,10,3,2,
    1,5,
)
# penalty 7, maximum 31
D=(
    1,1,2,3,3,5,4,7,6,9,8,11,5,13,17,19,14,2,1,7,11,13,16,12,10,
    23,4,9,15,10,3,25,7,5,2,8,6,22,20,1,8,5,17,11,12,4,3,1,2,5,
    7,9,13,4,29,31,1,11,9,21,3,19,7,13,6,18,15,10,5,16,14,8,17,23,2,
    26,6,14,19,4,10,9,
)
# penalty 15, maximum 25
E=(
    1,1,2,3,3,5,4,7,6,9,8,11,5,13,2,7,1,4,17,10,3,1,5,4,7,
    11,6,1,5,2,16,9,8,12,6,4,3,9,15,13,19,11,7,3,10,2,14,8,5,2,
    1,3,1,4,5,7,23,1,13,11,17,9,19,7,8,6,10,2,4,3,5,1,11,
)
# penalty 13, maximum 25
F=(
    1,1,2,3,3,5,4,7,6,9,8,11,5,13,2,7,1,4,17,10,3,1,5,4,7,
    11,6,1,5,2,16,9,19,23,14,13,7,3,8,2,12,11,9,5,4,1,6,7,2,3,
    8,1,15,10,4,3,5,1,13,11,17,9,19,7,21,6,2,5,3,1,4,2,
)

def need(v,detail):
    if not v:
        raise ValueError(detail)

class Tape:
    """Version-independent reproducible shuffling from a 32-byte input."""
    def __init__(self,seed):
        need(type(seed) is bytes and len(seed)==32,'seed must be exactly 32 bytes')
        self.domain=b'directional-panel-20261229-v1\x00'+seed
        self.index=0
    def below(self,n):
        need(0<n<1<<32,'choice width')
        while True:
            x=int.from_bytes(sha256(self.domain+self.index.to_bytes(8,'big')).digest()[:4],'big')
            self.index+=1
            if x < (1<<32)//n*n:
                return x%n
    def mix(self,items):
        v=list(items)
        for i in range(len(v)-1,0,-1):
            j=self.below(i+1)
            v[i],v[j]=v[j],v[i]
        return v
    def pick(self,seq):
        return seq[self.below(len(seq))]
    def sign(self):
        return 2*self.below(2)-1

def polynomial(factors,length):
    p=[1]
    for k in factors:
        p=[a-b for a,b in zip(p+[0]*k,[0]*k+p)]
    if length:
        p=[2*a-b for a,b in zip(p+[0]*length,[0]*length+p)]
    return p

def catalog():
    # family, lane style, profile, optional exponent L in (2-T^L), midpoint numerator, stencil
    group=[('mid',A,257),('mid',B,259),('mid',C,265),
           ('sign',D[:80],0),('sign',D[:81],0),('sign',D[:82],0)]
    for name in ('linear','quadratic','flat'):
        for i,(mode,base,m) in enumerate(group):
            kind={'linear':'line','quadratic':('square','cross')[i%2],'flat':('cube','none')[i%2]}[name]
            yield name,mode,base,0,m,kind
    for k,L,m in ((73,6,259),(74,15,257),(77,14,0),(77,47,0),(78,19,0),(79,37,0)):
        yield 'mixed','mid' if m else 'sign',D[:k],L,m,'line'
    for base,k,L,m in ((E,63,179,257),(F,64,180,259),(F,65,186,257),
                       (D,72,179,0),(D,73,185,0),(D,77,178,0)):
        yield 'radial','mid' if m else 'sign',base[:k],L,m,'line'
    for k,m in ((67,259),(68,257),(69,265),(70,259),(71,257),(73,259)):
        yield 'paired','both',D[:k],0,m,'pair'
    for mode,m in (('tie',257),('tie',259),('zero',0),('zero',0)):
        yield 'controls',mode,(),0,m,'shadow'
    for k in (81,82):
        yield 'controls','tiny',D[:k],0,0,'line'

def form(a,b,score,r):
    y=r[score%a]
    x=(score-b*y)//a
    need(a*x+b*y==score and max(abs(x),abs(y))<=128,'embedding')
    return x,y

def sites(tape,entry):
    group,mode,F,L,m,kind=entry
    multi=group=='radial'
    dirs=[(a,b)for a in range(5,12) if not F or sum(k%a==0 for k in F)>=3
          for b in range(1,(8 if multi else 15)-a+1) if gcd(a,b)==1]
    a,b=tape.pick(dirs)
    residues=[]
    for i in range(a):
        y=(i*pow(b,-1,a))%a
        if 2*y>a:
            y-=a
        residues.append(y+a*(tape.below(3)-1))
    p=polynomial(F,L) if F else [0]*512
    offset=-(len(p)//2)+tape.below(10*a+1)-5*a
    origin=tape.below(17)-8
    # The last two elements of each tuple are signed residuals, prior to the value encoding.
    pts=[]
    for j,z in enumerate(p):
        x,y=form(a,b,j+offset,residues)
        if not F:
            u=tape.pick((1,3,5,7,9))*tape.sign()
            w=tape.sign()*tape.pick((1,5,11,17,29))
            for s in (1,-1):
                pts.append((x+(s<0)*b,y-(s<0)*a,u*s if m else 0,w*s))
        elif z:
            pts.append((x,y,z if m else 0,z if mode!='mid' else 0))
    # An invisible signed perturbation. (b,-a) is perpendicular to (a,b).
    vectors={'line':[(b,-a)],'square':[(b,-a)]*2,'cube':[(b,-a)]*3,'cross':[(b,-a),(0,1)]}
    kinds=['line','square'] if kind=='pair' else [kind] if kind in vectors else []
    for j,stencil in enumerate(kinds):
        terms={(origin,-65+28*j):tape.sign()}
        for u,v in vectors[stencil]:
            fresh=dict(terms)
            for (x,y),z in terms.items():
                fresh[x+u,y+v]=fresh.get((x+u,y+v),0)-z
            terms=fresh
        for (x,y),z in sorted(terms.items()):
            pts.append((x,y,z if m and j==0 else 0,z if not m or j else 0))
    need(len({v[:2]for v in pts})==len(pts)<=1024,'distinct sites')
    return a,b,offset,pts

def counts(tape,m,pts):
    cs=[]
    for _,_,p,w in pts:
        c=max(1,(abs(w)+127)//128)
        if m:
            c=max(c,((abs(p)-1)//(512-m if p>0 else 512+m))+1)
            c+=(-m*p-c)%4
        cs.append(c)
    spare=2048-sum(cs)
    block=4 if m else 1
    need(spare>=0 and spare%block==0,'row budget')
    # Keep a different denominator in every draw. Repeats of the same score are legal.
    for _ in range(spare//block):
        cs[tape.below(len(pts))]+=block
    return cs

def draw(seed):
    """Yield cases with construction metadata for the separate offline controls."""
    t=Tape(seed)
    for ordinal,entry in enumerate(t.mix(catalog())):
        group,mode,F,L,m,kind=entry
        a,b,offset,pts=sites(t,entry)
        cs=counts(t,m,pts)
        flipx,flipy,swap=t.sign(),t.sign(),t.below(2)
        def transform(x,y):
            return (y*flipy,x*flipx) if swap else (x*flipx,y*flipy)
        order=t.mix(range(4))
        signs=[t.sign()for _ in range(4)]
        rows=[]
        for (x,y,p,w),c in zip(pts,cs):
            need((m*c+p)%4==0,'integer target')
            anchor=(m*c+p)//4 if m else (0 if mode in ('zero','tiny') else 64*c)
            vals=(anchor,w,-w,-anchor if m else 0)
            need(all(abs(v)<=128*c for v in vals),'tick range')
            qr=[divmod(signs[j]*vals[lane],c)for j,lane in enumerate(order)]
            u,v=transform(x,y)
            rows.extend((u,v,*(h+(k<rem)for h,rem in qr))for k in range(c))
        need(len(rows)==2048 and all(max(map(abs,r))<=128 for r in rows),'physical')
        q=transform(a,b)
        q2=transform(2*a,2*b) if group=='radial' else transform(a+1,b)
        q3=transform(a,b-1)
        q4=transform(a,b+1)
        qs=[p for z in (q,q2,q3,q4) for p in (z,(-z[0],-z[1]))]
        need(len(set(qs))==8 and all(1<=abs(x)+abs(y)<=16 for x,y in qs),'directions')
        desc=dict(mode=mode,factors=F,length=L,mid=m,stencil=kind,order=order,
                  signs=signs,offset=offset,direction=q)
        yield 'dir%02d'%ordinal,group,t.mix(rows),t.mix(qs),desc

def cases(seed_bytes):
    """Generate the prospective wires and ordered addresses. No source files are read."""
    for name,family,rows,queries,_ in draw(seed_bytes):
        yield name,family,rows,queries
