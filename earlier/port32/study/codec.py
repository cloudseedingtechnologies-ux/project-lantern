"""Lossless three-record encoding of a 257-key histogram, fixed active domain up to 2048 tokens."""
from rom import common,pad,enc,dec,PREFIX,BIG
from device import Bill,Reader,raw_bins,HERE,compile_one
from sources import need,meter
from math import comb
WORD=512
SPAN=3*WORD
LOOKUP=4096
OFF=PREFIX
INV=OFF+4*LOOKUP
USED=INV+40*9
KERNEL=compile_one(HERE/'digits.py')
def codes():
    starts={0:(16,12)}
    base=17
    for n in range(1,41):
        length=41+5*n//6
        starts[n]=(base,length)
        base+=(((256*n+1)**4-1)>>(length-12))+1
    need(base<=4096,'overflow')
    return starts,base
START,END=codes()
def tables_body():
    prefix=[0xffffffff]*LOOKUP
    prefix[:16]=[63]*16
    for n,(i,l) in START.items():
        end=START[n+1][0]if n<40 else END
        prefix[i:end]=[(i<<13)+(l<<6)+n]*(end-i)
    return b''.join(enc(u,4,False) for u in prefix)+b''.join(enc(((1<<72)-1)//(256*n+1)+1,9,False)for n in range(1,41))
def rom3():
    return pad(common()+tables_body())
def emit(n,v):
    z=n<<7
    need(len(v)==4 and 0<=n<=2048 and all(-z<=a<=z for a in v),'bin')
    if n==0:return 16,12
    if n<=40:
        tag,L=START[n]
        b=2*z+1
        x=0
        for a in v:x=x*b+a+z
        return (tag<<(L-12))+x,L
    bits=z.bit_length()+1
    x=n-41
    for a in v:x=(x<<bits)+a+z
    return x,19+4*bits
def histogram(bins):
    bykey=dict(bins)
    need(len(bykey)==len(bins)and all(-128<=k<=128 for k in bykey)and sum(x[0]for x in bykey.values())<=2048,'histogram')
    # At most 106 magnitude bits in the streaming writer.
    out=bytearray(1)
    bits=work=active=0
    for k in range(-128,129):
        n,*v=bykey.get(k,(0,0,0,0,0))
        active|=sum((x!=0)<<j for j,x in enumerate(v))
        symbol,w=emit(n,v)
        need(0<=symbol<(1<<w)and w<=min(99,41+5*n//6),'code')
        work=(work<<w)+symbol;bits+=w
        while bits>=8:
            bits-=8
            out.append(work>>bits)
            work&=(1<<bits)-1
    if bits:out.append(work<<(8-bits))
    need(len(out)<=SPAN,'length')
    out[0]=active
    return bytes(out).ljust(SPAN,b'\0')
def build3(raw):
    return histogram(raw_bins(raw)).ljust(31*WORD,b'\0')
def decode_literal(buf,expected=2048):
    """Slow, strict receiver. Check the entire bitstream, disjoint symbols, constraints and padding."""
    need(len(buf)==SPAN and 0<=buf[0]<16,'header')
    p=8;out=[];total=0;active=0
    def take(n):
        nonlocal p
        need(p+n<=SPAN*8,'length')
        x=0
        for j in range(p,p+n):x=2*x+((buf[j//8]>>(7-j%8))&1)
        p+=n
        return x
    for k in range(-128,129):
        head=take(12)
        if head==16:continue
        if head<16:
            n=(head<<7)+take(7)+41
            need(n<=2048,'count')
            w=n.bit_length()+8
            vs=tuple(take(w)-128*n for _ in range(4))
        else:
            need(head<END,'reserved prefix')
            n=max(n for n,(i,l) in START.items() if i<=head)
            start,w=START[n]
            rank=((head-start)<<(w-12))+take(w-12)
            b=256*n+1
            need(rank<b**4,'illegal rank')
            vs=tuple((rank//(b**j))%b-128*n for j in (3,2,1,0))
        need(all(abs(x)<=n*128 for x in vs),'sum')
        total+=n
        active|=sum((x!=0)<<j for j,x in enumerate(vs))
        out.append((k,(n,*vs)))
    need(total==expected and active==buf[0],'binding')
    while p<8*SPAN:need(take(min(64,8*SPAN-p))==0,'padding')
    return out,p
def bound():
    a=sum((-1)**i*comb(5,i)*(256*(4-i)+1)**4 for i in range(5))
    need(a==255**4,'power')
    top=[sum((-1)**i*comb(5,i)*(256*(j-i)+1)**4 for i in range(j+1))for j in range(5)]
    pol=[1]
    for _ in range(257):
        v=[0]*(len(pol)+4)
        for i,x in enumerate(pol):
            for j,y in enumerate(top):v[i+j]+=x*y
        pol=v
    counts={}
    for n in (1024,2048):
        for extra in [0,1]:
            r=1284+extra
            u=sum(x*comb(n-j+r,r)for j,x in enumerate(pol[:n+1]))
            counts[('upto' if extra else 'exact')+str(n)]=(u-1).bit_length()
    return counts
def footprint():
    sizes=[]
    for n in range(2049):
        for s in (-128,0,128):
            code,l=emit(n,[n*s]*4)
            need(code.bit_length()<=l<=min(99,41+5*n//6),'size')
        sizes.append(l)
        if 1<=n<=40:
            b=256*n+1
            need((b**4-1)*b<1<<72,'reciprocal accuracy')
    # Total maximum is subject to sum n_k <= 2048.
    # Achieve the bound with 84 twelves, one eight and 172 sixes.
    counts=[12]*84+[8]+[6]*172
    need(sum(counts)==2048 and len(counts)==257,'tight counts')
    top=257*41+2048*5//6
    need(sum(sizes[n]for n in counts)==top,'attainment')
    return dict(end=END,prefix_free=4096-END,max_packet_bits=top+8,bytes=(top+15)//8,slots=3,used_rom=USED,
                fields=counts,tight_symbol_bits=top,lossless=bound())

class Meter3(Bill):
    def __init__(self,cap,table):
        super().__init__(cap,table)
        exec(KERNEL,self.fn.__dict__)
    def grab(self,kind,t,m):
        if kind=='prefix':
            self.toll(4)
            at=OFF+4*t
            return dec(self.rom_bytes[at:at+4],False)
        if kind=='inverse':
            self.toll(9)
            at=INV+9*(t-1)
            return dec(self.rom_bytes[at:at+9],False)
        return super().grab(kind,t,m)
def stream(blob):
    data=memoryview(blob)[1:]
    def load(i):
        # Fixed-width packed-field fetch from the three local records. No numerical transformations.
        return int.from_bytes(bytes(data[i:i+16]).ljust(16,b'\0'),'big')
    return load
class Packed(Reader):
    def original(self):
        buf=b''.join(self.get(j)for j in (1,2,3))
        r=self.f.charges3(buf[0])
        box=self.f.high(self.met.grab,self.f.unpack3(stream(buf),self.met.grab),self.q,r)
        if self.vote(box,'packed',BIG):return
        nz=self.f.nonempty(r)
        impossible=self.f.exclude(box,self.trace[-1]['words'],nz)
        self.negative=dict(rule='nearest_midpoint_lower_or_subnormal',nonzero=bool(nz),impossible=impossible,cost=self.met.cost)
        if impossible:self.status='IMPOSSIBLE'
def read3(t,rom,q,m,tree,cap):
    return Packed(t,rom,q,m,tree,cap,Meter3).run()
