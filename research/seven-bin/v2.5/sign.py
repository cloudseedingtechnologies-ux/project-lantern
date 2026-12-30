"""A D64 cancellation family with a sharp information requirement at completed blocks.
The auxiliary parser is separate from the five-slice reader and accepts only completed grammar blocks."""
from pathlib import Path
import sys,math,json,random,hashlib
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reader import Stream
from bank import check,encode,cast,need
Q=1<<16
def rn(x):return round(x)
def vector(mask):return [16 if mask>>i&1 else -16 for i in range(64)]
def output(mask,dq):
    # dq is the first residual coordinate rounded to 16 fractional bits.
    need(type(dq)==int and abs(dq)<=1092,'outside')
    t=11*dq
    a=6*Q**3-6*t*Q**2+3*t*t*Q-t**3
    b=6*Q**3*(1<<22)
    need(0<a<1<<52 and 0<b<1<<73,'width')
    z=cast(a,b)
    return encode(z if x>0 else -z for x in vector(mask))
class Parser:
    # 64 mask + 1 known, 7 J+49, 28 signed b indices, 11+11+2 counts, ready and poison.
    def __init__(self):
        self.mask=None;self.key=None;self.c=[0,0,0];self.ok=True;self.ready=False
    def feed(self,k,v):
        try:
            check(k,v);need(self.ok,'poisoned')
            self.ready=False
            code=tuple((j if t>0 else -j) for j,t in enumerate(k[1:],1) if t)
            if self.key is None:
                # The first row in each block is high. Low rows can be in any later position.
                need(-49<=k[0]<=60,'J')
                self.key=(k[0],code)
            J,b=self.key;need(b==code,'key drift')
            if k[0]==J:
                need(all(x==v[0] for x in v) and abs(v[0])==16,'high')
                i=int(v[0]<0)
            else:
                need(k[0]==J-11 and all(abs(x)==16 for x in v),'low')
                h=sum(int(x>0)<<j for j,x in enumerate(v))
                if self.mask is None:self.mask=h
                need(h==self.mask,'direction')
                i=2
            need(self.c[i]<(2047,2047,2)[i],'count')
            self.c[i]+=1
            if self.c==[2047,2047,2]:
                self.key=None;self.c=[0,0,0];self.ready=True
        except (ArithmeticError,TypeError,ValueError):
            self.ok=False;raise
    def ask(self,dq):return output(self.mask,dq) if self.ready and self.ok else None
def block(j,b,mask):
    x=[j]+b;y=[j-11]+b
    yield x,[16]*64
    yield y,vector(mask)
    for _ in range(2046):
        yield x,[-16]*64
        yield x,[16]*64
    yield x,[-16]*64
    yield y,vector(mask)
def verify(dest):
    a=F(3,16)
    need(F(11,60)+F(11,131072)<a and round(F(Q,60))==1092,'domain')
    E=F(1,2048)+F(16,13)**2*(a**4/24+F(11,131072))+F(5,4*(1<<22))
    cap=E+(1+E)/256
    need(cap<F(461,100000) and F(16,13)<F(5,4),'rounding')
    # Every representable grid label, both signs. Enclose unrounded delta around each label.
    # exp(11*dq/Q) over the entire quantization cell with Taylor rational bounds.
    zwords=set();max_ppb=0
    def exp(x):
        s=F(1)
        for i in range(14,0,-1):s=1+x*s/i
        e=2*a**15/math.factorial(15)
        return s-e,s+e
    for dq in range(-1092,1093):
        z=output((1<<64)-1,dq)
        w=int(z[:4],16);d=(w>>7)-134
        exact=F((128+w%128),2**(-d))
        need(0x80<=w<0x3f80 and z==z[:4]*64,'word')
        lo=exp(F(11*(2*dq-1),2*Q))[0]
        hi=exp(F(11*(2*dq+1),2*Q))[1]
        error=max(abs(exact*(2047*2048*g+1)-1) for g in (lo,hi))
        need(error<cap,'continuum');zwords.add(w)
        max_ppb=max(max_ppb,math.ceil(error*10**9))
    r=random.Random(252525);digest=set();out=set();complete=partial=0
    for mask in [0,2**64-1,0xaaaaaaaaaaaaaaaa,1<<63]:
        p=Parser()
        for j in (56,-49,60):
            b=[0]*63
            if j==56:b[:4]=[1,-1,1,-1]
            else:
                for h in r.sample(range(63),4):b[h]=r.choice((-1,1))
            if j==56:s=Stream()
            for k,v in block(j,b,mask):
                p.feed(k,v)
                if j==56:s.append(k,v)
                if not p.ready:need(p.ask(0)==None,'partial');partial+=1
            need(p.ready and p.ask(0)==output(mask,0),'complete')
            complete+=1;out.add(p.ask(0))
            if j==56:
                need(not s.heads and not s.high and s.n==4096,'phase')
                for l in range(-2,3):need(s.batch(l,[(0,)*64])==(None,[]),'zero center')
                digest.add(hashlib.sha256(b''.join(t.export() for t in s.bins)).hexdigest())
        p.feed([56]+b,[16]*64)
        try:p.feed([45]+b,vector(mask^1))
        except ArithmeticError:need(not p.ok and p.ask(0)==None,'invalid')
        else:raise ArithmeticError('mask drift')
    need(len(digest)==1 and len(out)==4,'collision')
    result=dict(blocks=complete,partial=partial,invalid=4,base_digest=digest.pop(),distinct_tested_masks=len(out),
                alphabet=2**64,mask_bits=64,parser_bits=64+1+7+28+11+11+2+2,
                labels=2185,magnitude_words=len(zwords),guarded_analytic_cap=str(cap),
                analytic_upper_ppb=math.ceil(cap*10**9),cell_maximum_upper_ppb=max_ppb)
    with dest.open('x') as f:json.dump(result,f,indent=2,sort_keys=True);f.write('\n')
    print(result)
if __name__=='__main__':verify(Path(sys.argv[1]))
