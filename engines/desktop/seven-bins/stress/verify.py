"""Independent exact integer certificate for the stress requests.
Runs from this directory alone with the Python standard library.
"""
from pathlib import Path
from math import factorial,comb
from hashlib import sha256
import gzip,json

BASE=Path(__file__).resolve().parent
GRID=1<<4800
ORDER=48

def compact(o):
    return json.dumps(o,separators=(',',':'),sort_keys=True).encode('ascii')

def ensure(b,why):
    if not b:
        raise ValueError(why)

def unpack(t,rows):
    ensure(type(t) is int and 1<=t<1<<149 and t&(t-1)==0,'tick')
    ensure(type(rows) is list and rows,'rows')
    D=[0]*7
    N=[[0]*7 for _ in range(64)]
    seen=set()
    count=0
    for row in rows:
        ensure(type(row) is list and len(row)==4,'row shape')
        a,j,w,c=row
        ensure(type(a) is int and -144<=a<=0 and type(j) is int and 0<=j<=6,'fields')
        ensure(type(c) is int and c>0 and type(w) is list and len(w)==64,'quantity')
        b=(a,j,tuple(w))
        ensure(b not in seen,'duplicate')
        seen.add(b)
        count+=c
        scale=c*(2**(a+144))
        D[j]+=scale
        for i,v in enumerate(w):
            ensure(type(v) is int and 0<=v<65536 and v!=32768 and v%32768<=0x3f80,'word')
            raw=v%32768
            magnitude=raw if raw<256 else (128+raw%128)*2**(raw//128-1)
            N[i][j]+=scale*(magnitude if v<32768 else -magnitude)
    ensure(0<count<=65536 and min(D)>0 and sum(D)<=2**160,'mass')
    return D,N,count

def powers(k):
    # denominator = (n+1)! * 2^(k*(n+1)). The tail ratio is strictly below 1/2.
    n=ORDER+1
    require=12*2<1<<k
    ensure(require,'geometric tail domain')
    den=factorial(n)<<(k*n)
    lo=[sum(((factorial(n)//factorial(i))*j**i)<<(k*(n-i)) for i in range(n)) for j in range(13)]
    hi=[x+2*j**n for j,x in enumerate(lo)]
    return den,lo,hi

def inner(v,a,b):
    return sum(x*(a[j] if x>=0 else b[j]) for j,x in enumerate(v))

def bound(v,a,b):
    return inner(v,a,b),inner(v,b,a)

def squares(x,y):
    ensure(x<=y,'ordered')
    return (0 if x<=0<=y else min(x*x,y*y)),max(x*x,y*y)

def sign(v):
    return int(v>0)-int(v<0)

def floorlog(x,y):
    ensure(x and y>0,'ratio')
    m=abs(x).bit_length()-y.bit_length()
    return m-int((abs(x)<<max(0,-m))<(y<<max(0,m)))

def gap(s,sl,sh,el,eh):
    # Determine the open dyadic bin of the difference from 1/10 by squaring.
    def compare(k):
        u=1<<k
        a=(u-10*s)**2
        b=100*u*u
        if b*eh<a*sl:
            return s
        if b*el>a*sh:
            return -s
        raise ArithmeticError('gap needs more precision')
    i,j=4,5500
    ensure(compare(i)<0 and compare(j)>0,'gap range')
    while i+1<j:
        m=(i+j)//2
        if compare(m)<0:
            i=m
        else:
            j=m
    return [-j,-i]

def coeffs(D,N,z):
    f=[0]*13
    for v in N:
        q=[x-z*d for x,d in zip(v,D)]
        for j in range(7):
            for k in range(7):
                f[j+k]+=v[j]*v[k]-100*q[j]*q[k]
    return f

def mono(f,w,h,bits=4800):
    # Expand GRID^12 f((w+u)/GRID) in integer powers of u.
    powers=[1]
    for _ in range(12):
        powers.append(powers[-1]*w)
    c=[sum(comb(j,i)*(f[j]<<(bits*(12-j)))*powers[j-i] for j in range(i,13)) for i in range(13)]
    a,b=c[0],sum(x*h**i for i,x in enumerate(c))
    derivative=[i*c[i]*h**(i-1) for i in range(1,13)]
    low=derivative[0]+sum(min(0,x) for x in derivative[1:])
    high=derivative[0]+sum(max(0,x) for x in derivative[1:])
    ensure(low>0 or high<0,'derivative enclosure')
    ensure(a and b,'endpoint not root')
    return [sign(a),sign(b)],sign(low)

def verify(row):
    t,rows=row['T'],row['rows']
    D,N,count=unpack(t,rows)
    k=150-t.bit_length()
    ensure(row['k']==k,'dyadic exponent')
    key=sha256(compact([t,sorted(rows)])).hexdigest()
    ensure(key==row['key'],'physical key')
    den,a,b=powers(k)
    dl,dh=bound(D,a,b)
    z=row['probe_word']
    ensure(type(z) is int and z in (1,2,3,4),'word domain')
    sl=sh=el=eh=0
    min_slack=None
    for v in N:
        nl,nh=bound(v,a,b)
        slack=min(2*nl-(2*z-1)*dh,(2*z+1)*dl-2*nh)
        ensure(slack>0,'strict nearest')
        min_slack=slack if min_slack is None else min(slack,min_slack)
        l,h=squares(nl,nh)
        sl+=l
        sh+=h
        l,h=squares(nl-z*dh,nh-z*dl)
        el+=l
        eh+=h
    lower,upper=sl-100*eh,sh-100*el
    s=sign(lower)
    ensure(s!=0 and s==sign(upper),'direct sign')
    f=coeffs(D,N,z)
    ml,mh=bound(f,a,b)
    ensure(s==sign(ml)==sign(mh),'polynomial sign')
    ensure(ml*den<=upper and mh*den>=lower,'overlapping margins')
    ensure(s==row['orientation'],'construction sign')
    w=a[1]*GRID//den
    ensure(w==b[1]*GRID//den,'exact cell')
    hull,der=mono(f,w,1)
    extra={}
    for bits in (5120,5121):
        y=(a[1]<<bits)//den
        ensure(y==(b[1]<<bits)//den,'exact finer cell')
        signs,der2=mono(f,y,1,bits)
        ensure(der==der2,'finer cell derivative sign')
        extra[str(bits)]=signs
    wde=int(row['policy']['power1_hex'],16)
    ensure(wde*den<=a[1]*GRID and (wde+(1<<42))*den>=b[1]*GRID,'policy slab coverage')
    slab,sd=mono(f,wde,1<<42)
    ensure(sd==der,'derivative sign')
    norm=sum(abs(x) for x in f)
    magnitude=floorlog(ml,den*norm)
    ensure(floorlog(mh,den*norm)==magnitude,'normalized bin')
    return {'k':k,'T':t,'orientation':s,'key':key,'tokens':count,'rows':len(rows),
        'unique_nearest_word':z,'lanes':64,'nearest_slack_over_D_floor_log2':floorlog(min_slack,dh),
        'exact':'YES' if s>0 else 'NO','relative_gap_pow2_open':gap(s,sl,sh,el,eh),
        'margin_over_coeff_l1_floor_log2':magnitude,'cell_left_hex':hex(w),
        'exact_cell_signs':hull,'finer_cell_signs':extra,'policy_slab_signs':slab,'derivative_sign':der,
        'at_one_two':[sign(sum(f)),sign(sum(x<<j for j,x in enumerate(f)))],
        'policy':row['policy']['status'],'policy_rule':row['policy']['rule'],
        'policy_sign':row['policy']['sig'],'policy_near':row['policy']['near'],
        'margin_coeff_sha256':sha256(compact(f)).hexdigest()}

def read_requests():
    return [json.loads(b) for b in gzip.decompress((BASE/'requests.jsonl.gz').read_bytes()).splitlines()]

if __name__=='__main__':
    got=[verify(x) for x in read_requests()]
    want=json.loads((BASE/'certificates.json').read_bytes())
    ensure(got==want,'certificate replay')
    print('Independent integer witnesses passed',len(got))
