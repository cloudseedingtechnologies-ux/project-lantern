"""Exact reference for one 128 x 64 BF16 page and a stored 64-coordinate FP32 center.

Returns the least nonnegative finite binary32 upper bound on ||mean(V)-c||_2.
None means this metadata cannot be stored as a finite binary32. Refuse the page.
No archived code executed. The comparison is exact, independent of host sqrt.
"""
from fractions import Fraction as F
import sys,struct,math,random,json

MAX=0x7f7fffff
def need(ok,*why):
    if not ok:raise ValueError(why)
def f32_word(x):return struct.unpack('>I',struct.pack('>f',x))[0]
def real(w):return struct.unpack('>f',struct.pack('>I',w))[0]
def bf16_word(x):
    w=f32_word(x)
    need(w&65535==0 and real(w)==x,'not BF16')
    return w>>16
def scaled(w):
    # Exact in units 2^-149 for every finite FP32 (and widened BF16).
    need(type(w) is int and 0<=w<1<<32 and w&0x7fffffff<=MAX,'invalid FP32')
    e=(w>>23)&255;m=w&0x7fffff
    return (-1 if w>>31 else 1)*((m+(1<<23) if e else m)<<max(e-1,0))
def least_upper(S):
    # (128 * scaled(candidate))^2 >= S. Positive float bit order is monotone.
    need(type(S) is int and 0<=S<1<<576,'range')
    if (128*scaled(MAX))**2<S:return None
    a,b=0,MAX
    while a<b:
        w=(a+b)//2
        if (128*scaled(w))**2>=S:b=w
        else:a=w+1
    return a
def delta_word(page,center):
    need(len(page)==128 and all(len(row)==64 for row in page) and len(center)==64,'shape')
    t=[-128*scaled(c) for c in center]
    for row in page:
        for j,v in enumerate(row):
            need(type(v) is int and 0<=v<65536,'BF16')
            t[j]+=scaled(v<<16)
    return least_upper(sum(x*x for x in t))

def two_sum(a,b):
    c=a+b;t=c-a
    return c,(a-(c-t))+(b-t)
def model_expansion(words):
    vals=[]
    for v in words:
        if v==0:continue
        work=[]
        for u in vals:
            v,loss=two_sum(v,u)
            if loss:work.append(loss)
        if v:work.append(v)
        vals=work
    t=err=0.
    for x in vals:
        t,e=two_sum(t,x);err+=abs(e)
    m=abs(t)+err
    return math.nextafter(m*(1+1e-14),math.inf) if m>0 else 0.
def witness(e):
    xs=[2.**(e+56),-2.**(e+1),-2.**(e+56),2.**(e+7)]+[0.]*124
    page=[[bf16_word(x)]+[0]*63 for x in xs]
    a=0.
    for v in xs:a+=v
    center=[f32_word(a/128)]+[0]*63
    c=real(center[0])
    d=[v-c for v in xs]
    need(sum(map(F,d))==0 and model_expansion(d)==0.,'legacy zero')
    exact=abs(sum(map(F,xs))/128-F(c))
    word=delta_word(page,center)
    need(exact==F(2)**(e-6)==F(real(word)),'test failure')
    return dict(page_scale_pow2=e,stored_center=str(F(c)),old_delta_v_hi=0,exact_radius=str(exact),
                repaired_minimum_upper_FP32=f'{word:08x}')

def controls():
    rng=random.Random(7241)
    def finite_word():
        m=rng.randrange(0x7f80)
        return m|(rng.getrandbits(1)<<15)
    def test(page,c):
        word=delta_word(page,c)
        # Separate Fraction pathway, including the predecessor comparison.
        S=sum((sum(F(real(x<<16)) for x in col)/128-F(real(center)))**2 for col,center in zip(zip(*page),c))
        if word is None:need(F(real(MAX))**2<S,'false overflow')
        else:
            need(F(real(word))**2>=S,'underestimate')
            if word:need(F(real(word-1))**2<S,'nonminimal')
        return word
    page=[[0]*64 for _ in range(128)];center=[0]*64
    need(test(page,center)==0,'zero')
    page[37][63]=1
    need(test(page,center)==512,'last axis')
    need(test([[0x7f7f]*64]*128,center) is None,'overflow')
    for _ in range(16):
        page=[[finite_word() for _ in range(64)] for _ in range(128)]
        center=[f32_word(math.fsum(real(x<<16) for x in col)/128) for col in zip(*page)]
        test(page,center)
    for bad in (0x7f80,0xff80,0x7fc1):
        page[37][63]=bad
        try:delta_word(page,center)
        except ValueError:continue
        raise ValueError('accepted nonfinite')
    return dict(exact_zero=1,min_BF16_last_coordinate=1,out_of_range=1,random_64_coordinate_pages=16,
                nonfinite_refusals=3)

if __name__=='__main__':
    need(sys.float_info.mant_dig==53 and sys.float_info.rounds==1,'requires nearest binary64 for source model')
    print(json.dumps(dict(witnesses=[witness(e) for e in (0,-56)],controls=controls()),
                     sort_keys=True,indent=2))
