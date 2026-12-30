"""Independent finite A1 reference. No solver, router, observed rows, libm or decimal arithmetic."""
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from pathlib import Path
import hashlib, json, struct, sys

T, D = 132, 64
Q112 = 1 << 112
TAU = F(1, 10)
MODES = ('FP64', 'FP32', 'BF16')
ROUTES = [(m,b) for m in MODES for b in (True,False)]
BASE = ((2,2),(2,1),(1,3),(1,131))
DS = (0,-56,-57,-64)  # 0 means d=0, exponents otherwise
GAPS = (F(712),F(708)+F(190,256),F(708)+F(191,256))
AMPS = (1<<20,0,-(1<<20),1,-1,1<<100,-(1<<100),F(3,2),F(-3,2),
        F(1,1<<38),F(-1,1<<38),F(1,1<<80),F(-1,1<<80))
LAYOUTS = ('original','swap4','split')
def need(ok, msg):
    if not ok: raise ValueError(msg)
def sha(b):
    return hashlib.sha256(b).hexdigest()
def dump(o):
    return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def line(o):
    return (dump(o)+'\n').encode()
def rat(f):
    f=F(f)
    return str(f.numerator)+'/'+str(f.denominator)
def interval(i):
    a,b=i
    need(a<=b,'reference order')
    return [rat(a),rat(b),'point' if a==b else 'open']
def scale(i,k):
    u,v=i
    return (k*u,k*v) if k>=0 else (k*v,k*u)
def pow2(e):
    return F(2)**e
def order(layout):
    # physical row -> original logical ID. Swaps are self-inverse.
    a=list(range(T))
    pairs={'original':(), 'swap4':((0,4),(1,5),(2,6),(3,7)), 'split':((0,131),(2,65))}[layout]
    for i,j in pairs:a[i],a[j]=a[j],a[i]
    need(sorted(a)==list(range(T)),'permutation')
    return a
def specs():
    for sign,layout in product((False,True),LAYOUTS):
        common=dict(layout=layout,signed=sign)
        for (m,b),s,de,v in product(BASE,(0,1<<26),DS,(1,-1)):
            yield dict(common,family='max',m=m,b=b,S=s,d_exp=de,v=v)
        for g,a in product(GAPS,AMPS):
            yield dict(common,family='tail',gap=rat(g),amplitude=rat(a))
def label(s):
    base=s['layout']+('-signed' if s['signed'] else '')
    if s['family']=='max':
        return ('m{m}b{b}-S{S}-d{d_exp}-v{v}-'.format(**s)+base)
    g=F(s['gap'])
    a=F(s['amplitude'])
    tag=('positive_tail' if g==712 and a==1<<20 else 'zero_control' if g==712 and not a
         else f'tail-{g.numerator}_{g.denominator}-{a.numerator}_{a.denominator}')
    return tag+'-'+base
def axis(s):
    return (63,-1) if s['signed'] else (0,1)
def canonical(s):
    if s['family']=='max':
        m,b,S,de,v=(s[k] for k in ('m','b','S','d_exp','v'))
        d=pow2(de) if de else F(0)
        q=(256,pow2(-56),S)
        for t in order(s['layout']):
            k=(256 if t<m else 0,d if m<=t<m+b else 0,S)
            yield q,k,1 if t<m else v,('max' if t<m else 'near' if t<m+b else 'far')
    else:
        gap=F(s['gap'])
        n=int(gap)
        q=(1,int(gap!=n),0)
        for t in order(s['layout']):
            yield q,(-n,n-gap,0) if t==0 else (0,0,0), F(s['amplitude']) if t==0 else 0, ('tail' if t==0 else 'other')
@lru_cache(None)
def word(x):
    # Round-trip equality proves this rational was exactly representable.
    p=struct.pack('>f',float(x))
    need(p[2:]==bytes(2) and F(struct.unpack('>f',p)[0])==x,'not exact BF16')
    return int.from_bytes(p[:2],'big')
@lru_cache(None)
def dense(vec,sgn):
    row=[0]*D
    for j,x in enumerate(vec):
        if x: row[63-j if sgn else j]=word(-x if sgn and j%2==0 else x)
    return struct.pack('<64H',*row)
def tensor(s):
    seq=list(canonical(s))
    sg=s['signed']
    q=dense(seq[0][0],sg)
    k=b''.join(dense(r[1],sg) for r in seq)
    v=b''.join(dense((r[2],),sg) for r in seq)
    return q+k+v
def query32(data):
    return b''.join(b'\0\0'+data[j:j+2] for j in range(0,128,2))
@lru_cache(None)
def exp_neg(g):
    """Strict alternating-series brackets, then directed integer squaring ten times."""
    x=g/1024
    need(0<x<1,'Taylor domain')
    term=F(1); total=F(1)
    for j in range(1,66):
        term *= -x/j
        total+=term
        if j==64: hi=total
    lo=total
    z=1<<1536
    a=(lo*z)//1
    b=-((-hi*z)//1)
    for unused in range(10):
        a=(a*a)//z
        b=(b*b+z-1)//z
    need(0<a<b<z,'Taylor bracket')
    return F(a,z),F(b,z)
@lru_cache(None)
def max_ref(m,v):
    # 0 < r_i < 2^-65535 < 2^-2048 for every nonmaximum. Pad at 2048
    # to keep rational files compact. Strict endpoints are never point estimates.
    n=T-m
    h=1<<2048
    y=(F(1),F(1)) if v==1 else (F(m*h-n,m*h+n),F(1))
    return y,{'max':(F(h,m*h+n),F(1,m)), 'near':(F(0),F(1,m*h)), 'far':(F(0),F(1,m*h))}
@lru_cache(None)
def tail_ref(g,amp):
    l,h=exp_neg(g)
    u=(l/(131+l),h/(131+h))
    return scale(u,amp),{'tail':u,'other':(1/(131+h),1/(131+l))}
def reference(s):
    if s['family']=='max':y,w=max_ref(s['m'],s['v'])
    else:y,w=tail_ref(F(s['gap']),F(s['amplitude']))
    c,d=axis(s)
    return c,scale(y,d),w
def info(s):
    c,y,w=reference(s)
    data=tensor(s)
    spec=dict(id=label(s),parameters=s,stored_sha256=sha(data),query_fp32_sha256=sha(query32(data)),order=order(s['layout']),
              active_coordinate=c,target=interval(y),weights={k:interval(v) for k,v in w.items()})
    if s['family']=='tail':spec['exp_neg_gap']=interval(exp_neg(F(s['gap'])))
    return spec
def freeze():
    return b''.join(line(info(s)) for s in specs())
if __name__=='__main__':
    out=Path(sys.argv[1])
    r=freeze()
    need(len(set(map(label,specs())))==618,'fixture count')
    with out.open('xb') as fp:fp.write(r)
    print('Frozen exact reference',len(r.splitlines()),'fixtures',sha(r))
