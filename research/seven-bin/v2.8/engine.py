"""Two separate fixed policies. No dispatch based on the output or on a referee."""
from pathlib import Path
from math import factorial
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from checks import packed,endpoint
from parent.checks import projective
from parent.signed import A,Q,Front,need

class Atlas:
    """Reuses the original five digit settings for every non-anchor.
    The ROM object here is the only online numeric image. Verification and
    synthesis run once, outside the per-query circuit.
    """
    def __init__(self,image=None):
        old=Front()
        data=bytearray()
        for j in range(1,5):
            v=endpoint.compile_anchor(j,4)
            if j==4:need(v==(endpoint.P,endpoint.Q,endpoint.R,endpoint.S),'endpoint')
            data.extend(b''.join(x.to_bytes(21,'big') for x in v))
        # The first 23 bytes include the previous log2 pin, which is unused.
        expected=bytes([28])+old.rom[1:23]+bytes(data)+old.rom[128:]
        need(len(expected)==8183,'ROM')
        if image is not None:need(expected==image,'stale image')
        self.image=expected if image is None else image
        # Decode factors as views in the logical cost model; Python tuples
        # provide the equivalent addressed loads for the original circuit.
        p=23+4*84
        g=[int.from_bytes(self.image[i:i+24],'big')for i in range(p,len(self.image),24)]
        self.co=tuple(g[:6]); self.digits=tuple(tuple(g[i:i+64]) for i in range(6,len(g),64))
    def at(self,T):
        need(type(T)==int and abs(T)<=A,'tick')
        if not T:return ((1,1),)*3,0,0,'zero'
        t=abs(T)
        if t&((1<<147)-1):
            tri=Front.trip(self,T)
            a,b,c,k=projective.project(tri)
            return (a,b,c),12,k,'common'
        i=23+84*((t>>147)-1)
        a,b,c,d=(int.from_bytes(self.image[i+j:i+j+21],'big')for j in (0,21,42,63))
        # Right endpoint also supplies the sole proposal.
        return ((a,b),(c,d),(c,d)),9,0,'pin'+str(t>>147)
    def evaluate(self,bank,T):
        tri,slots,it,route=self.at(T)
        w,ok,m,s=packed.verify(bank,T,*tri)
        need(slots<=12 and it<=699 and s['comparisons']==7 and s['arena_bytes']<=24576,'caps')
        return w,ok,m,s,tri,slots,it,route
# Alternative proof allocation. Lower polynomials are evaluated by exact shifts.
E=1<<963
PAD=6<<34
class Simplex:
    def __init__(self,image=None):
        need(2*E < (factorial(59)<<(12*59)),'remainder')
        expect=bytes((28,12,58,34)).ljust(128,b'\0')+b''.join((E//(factorial(i)<<(12*i))).to_bytes(128,'big') for i in range(59))
        need(len(expect)==7680 and (image is None or expect==image),'image')
        self.image=expect if image is None else image
    def columns(self,T):
        need(type(T)==int and abs(T)<=A,'tick')
        t=abs(T)
        def load(i):return int.from_bytes(self.image[(i+1)*128:(i+2)*128],'big')
        x=load(58)
        for j in range(57,-1,-1):
            v=t*x
            need(v.bit_length()<=1114,'Horner')
            x=load(j)+(v>>149)
        need(E<=x<2*E,'base')
        for j in range(12):
            y=x*x
            need(y.bit_length()<=1928,'square')
            x=y>>963
        need(E<=x<3*E,'reduction')
        m=[E,x]
        for j in range(2,7):
            v=m[-1]*x
            need(v.bit_length()<=1936,'power')
            m.append(v>>963)
        # A fixed rational simplex. The center is its first vertex.
        cols=[tuple(m),tuple(m)]
        for j in range(1,7):
            v=m.copy();v[j]+=PAD if t else 0; cols.append(tuple(v))
        need(max(map(max,cols))<1<<973,'vertex')
        return tuple(cols)
    def evaluate(self,bank,T):
        # The bank is validated by the shared integer parser.
        cols=self.columns(T)
        return dense(bank,T,cols),cols
def dense(bank,T,cols):
    """Physical coefficient and margin slots, 1:1 operation accounting."""
    size=packed.ARENA
    buf=bytearray(size)
    buf[128:147]=T.to_bytes(19,'little',signed=True)
    for j,row in enumerate(cols):
        for i,x in enumerate(row):
            k=packed.COEF+128*(j*7+i)
            buf[k:k+128]=x.to_bytes(128,'little')
    mb=vb=db=sb=0
    for r in range(8):
        off=packed.COEF+896*r
        w=tuple(int.from_bytes(buf[i:i+128],'little')for i in range(off,off+896,128))
        rhs=lhs=0
        b=tuple(bank[6-j if T<0 else j] for j in range(7))
        for i in range(65):
            a=w[0]*b[0][i]+w[1]*b[1][i]+w[2]*b[2][i]+w[3]*b[3][i]+w[4]*b[4][i]+w[5]*b[5][i]+w[6]*b[6][i]
            if not i:
                need(0<a<1<<1134,'mass');mass=a;mb=max(mb,mass.bit_length())
            else:
                vb=max(vb,a.bit_length())
                k=2*(i-1)
                if r==0:buf[k:k+2]=packed._word(a,mass).to_bytes(2,'little')
                else:
                    z=packed._units(int.from_bytes(buf[k:k+2],'little'))
                    v=a-mass*z;db=max(db,v.bit_length())
                    if i==1:rhs=a*a;lhs=v*v
                    else:rhs+=a*a;lhs+=v*v
        if r:
            lhs*=100;sb=max(sb,max(rhs,lhs).bit_length())
            h=packed.WIDE+320*(r-1);buf[h:h+320]=(rhs-lhs).to_bytes(320,'little',signed=True)
    need(len(buf)==size and vb<=1267 and db<=1268 and sb<=2549,'arena')
    margins=tuple(int.from_bytes(buf[h:h+320],'little',signed=True)for h in range(packed.WIDE,packed.WIDE+2240,320))
    words=tuple(int.from_bytes(buf[k:k+2],'little') for k in range(0,128,2))
    return words,min(margins)>=0,margins,dict(arena_bytes=size,products=4991+75,additions=4457+64,divmods=64,
        comparisons=7,max_coefficient_bits=max(map(max,cols)).bit_length(),max_mass_bits=mb,max_value_bits=vb,
        max_residual_bits=db,max_side_bits=sb,max_margin_bits=max(abs(x) for x in margins).bit_length())
