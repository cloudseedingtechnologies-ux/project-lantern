"""Independent physical referee for the bounded two-key attention problem, offline only.

All returned interval endpoints are in units of the least subnormal BF16 word
scaled by 2**960. Intervals include the true target even at exact midpoints.
The acceptance check acts on signed BF16 words, with equality allowed.
"""
from collections import Counter
from functools import lru_cache
from math import factorial
from hashlib import sha256

SCALE=1152
DIGITS=960
DEGREE=300

def require(t,msg):
    if not t:
        raise ArithmeticError(msg)

@lru_cache(1)
def weights():
    """An exact Taylor polynomial on every signed score, rounded down once."""
    n=DEGREE
    require((2*4**(n+1)<<SCALE)<factorial(n+1) and 8<=n+2,"Taylor remainder")
    # The j-th coefficient after clearing n! 512**n is n!/j! times 512**(n-j).
    coeff=[1]
    for j in range(n,0,-1):
        coeff.append(coeff[-1]*j*512)
    den=coeff[-1]
    result=[]
    for s in range(-2048,2049):
        f=1
        for x in coeff[1:]:
            f=f*s+x
        result.append((f<<SCALE)//den)
    require(min(result)>(1<<(SCALE-6)) and max(result)<(1<<(SCALE+6))
            and result[2048]==(1<<SCALE) and
            all(a<b for a,b in zip(result,result[1:])),"Taylor table")
    return tuple(result)

def weight_digest():
    return sha256(b"".join(t.to_bytes(145,"little")for t in weights())).hexdigest()

def decode(word):
    """Unsigned 16-bit BF16 code to signed integer in least subnormal units."""
    require(type(word)is int and 0<=word<65536,"BF16 code")
    e,r=divmod(word&32767,128)
    require(e<255,"finite BF16")
    magnitude= r if e==0 else (r+128)<<(e-1)
    return -magnitude if word&32768 else magnitude

def nearest(n,f):
    """Round n/2**f, units as in decode(). Sign of strict negative underflow retained."""
    u=abs(n)
    step=max(0,u.bit_length()-8-f)
    top=1<<(f+step)
    a,r=divmod(u,top)
    if r+r>top or (r+r==top and a&1):
        a+=1
    word=128*step+a
    require(word<32640,"outside bounded target")
    return word | (32768 if n<0 else 0)

def probed(words, box, f):
    """Return lower and upper bounds on 100||y-z||²-||y||² times 2**(2f)."""
    low=high=0
    for code,(lo,hi) in zip(words,box,strict=True):
        z=decode(code)<<f
        dl,du=lo-z,hi-z
        size=max(lo*lo,hi*hi)
        residual=0 if dl<=0<=du else min(dl*dl,du*du)
        low+=100*residual-size
        high+=max(100*dl*dl-lo*lo,100*du*du-hi*hi)
    return low,high

class Original:
    """Precompute only exact multiplicity of equal six-field rows."""
    def __init__(self,rows):
        require(len(rows)==2048 and all(type(r)is tuple and len(r)==6 and
                all(type(v)is int and -128<=v<=128 for v in r)for r in rows),"physical rows")
        self.original=rows
        self.distinct=tuple((x,y,n,p*n,q*n,r*n,t*n)for (x,y,p,q,r,t),n in Counter(rows).items())
        self.total=tuple(sum(r[i]for r in rows)for i in range(2,6))
        self.empty=tuple(not any(r[i]for r in rows)for i in range(2,6))
        self.w=weights()

    def check(self,a,b,delivered):
        require(type(a)is int and type(b)is int and 1<=abs(a)+abs(b)<=16,"query")
        # No grouping by the new reader's packet, active scores or constant rows.
        d=h=i=j=k=0
        w=self.w
        for x,y,n,p,q,r,t in self.distinct:
            g=w[a*x+b*y+2048]
            d+=n*g
            h+=p*g
            i+=q*g
            j+=r*g
            k+=t*g
        require((1<<(SCALE+5))<d<(1<<(SCALE+17)),"mass")
        # |d X - 2^126 N| <= 2^146. In units of 2^-960, radius two
        # covers this term plus the final signed floor.
        require(d>1<<(146+DIGITS),"bounded weighted ratio")
        bins=None
        def projection():
            nonlocal bins
            if bins is None:
                bins={}
                for x,y,u,v,w,z in self.original:
                    key=a*x+b*y
                    if key not in bins:
                        bins[key]=[0,0,0,0,0]
                    B=bins[key]
                    B[0]+=1
                    B[1]+=u
                    B[2]+=v
                    B[3]+=w
                    B[4]+=z
            return bins

        box=[]
        codes=[]
        midpoint=zero=negz=0
        for index,n in enumerate((h,i,j,k)):
            m=(n<<(126+DIGITS))//d
            if self.empty[index]:
                require(n==0,"null lane")
                lo=hi=0
            else:
                lo,hi=m-2,m+2
                if nearest(lo,DIGITS)!=nearest(hi,DIGITS):
                    # Nonconstant cases that the finite precision does not
                    # resolve must fail the audit, never be treated as exact ties.
                    s=self.total[index]
                    require(all(2048*g[index+1]==s*g[0]for g in projection().values()),
                            ("inconclusive rounding",a,b,index))
                    exact=s<<(115+DIGITS)
                    require(lo<=exact<=hi and m==exact,"proportional value")
                    lo=hi=exact
                    if exact:
                        midpoint|=1<<index
            code=nearest(lo,DIGITS)
            require(code==nearest(hi,DIGITS),"rounding ambiguity")
            if lo==hi==0:
                zero|=1<<index
            elif code==32768:
                negz|=1<<index
            codes.append(code)
            box.append((lo,hi))
        floor,ceiling=probed(codes,box,DIGITS)
        polynomial_identity=False
        if floor<=0<ceiling:
            # Clear the exact positive denominator. Test identity of every
            # Laurent coefficient to decide equality, irrespective of exponent.
            pol=Counter()
            z=tuple(map(decode,codes))
            terms=[]
            for s,g in projection().items():
                c=tuple(v<<126 for v in g[1:])
                e=tuple(x-y*g[0]for x,y in zip(c,z))
                terms.append((s,c,e))
            for s,c,e in terms:
                for t,g,k in terms:
                    pol[s+t]+=sum(100*x*y-u*v for x,y,u,v in zip(e,k,c,g))
            require(not any(pol.values()),("inconclusive threshold",a,b))
            polynomial_identity=True
        possible=ceiling<=0 or polynomial_identity
        if delivered:
            lo,hi=probed(delivered,box,DIGITS)
            require(possible and (hi<=0 or (polynomial_identity and
                    tuple(map(decode,delivered))==tuple(map(decode,codes)))),
                    ("incorrect or unresolved delivery",a,b))
        return dict(box=box,nearest=codes,feasible="POSSIBLE" if possible else "IMPOSSIBLE",
                    ties=midpoint,zeros=zero,negative_zero=negz,threshold_identity=polynomial_identity)
