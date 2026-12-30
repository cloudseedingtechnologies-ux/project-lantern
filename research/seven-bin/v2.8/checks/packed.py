"""Bounded homogeneous verifier. No exponent calculation or case lookup.

verify(bank,T,lower,center,upper) returns words, pass, margins, resource stats.
Endpoints are numerator-denominator pairs. The caller proves containment.
See PACKED.md for the layout, widths and count model.
"""
from struct import pack_into, unpack_from

A = 1 << 149
Q = 1 << 160
U = 1 << 133
CONTROL, SCALAR, CORE = 1024, 16*48, (56+54)*128
COEF = CONTROL + SCALAR
REG = COEF + CORE
WIDE = REG + 12*160
ARENA = WIDE + 13*320


def _need(b,why):
    if not b:
        raise ValueError(why)


def _contract(bank,T,lo,mid,hi):
    _need(type(T) is int and abs(T) <= A and len(bank)==7,'tick/shape')
    total = 0
    for row in bank:
        _need(len(row)==65 and type(row[0]) is int and 0<=row[0]<=Q,'mass')
        total += row[0]
        bound = row[0] << 133
        for v in row[1:]:
            _need(type(v) is int and -bound<=v<=bound,'coordinate')
    _need(0<total<=Q,'total')
    for p,q in (lo,mid,hi):
        _need(type(p) is type(q) is int and 1<=q<=Q and q<=p<=3*q,'fraction')
    _need(lo[0]*mid[1] <= mid[0]*lo[1] and mid[0]*hi[1] <= hi[0]*mid[1],'order')


def _word(n,d):
    # Units of 2^-133. The spacing is 1 through magnitude 255, then doubles.
    v=abs(n)
    k=max(0,v.bit_length()-d.bit_length()-7)
    k-=int(k>0 and v < d << (7+k))
    m,r=divmod(v,d<<k)
    m+=int(2*r+(m&1)>d<<k)
    return (k<<7)+m+(32768 if n<0 and m else 0)


def _units(code):
    v=code&32767
    return (-1 if code>>15 else 1)*(v if v<256 else (128+(v&127))<<((v>>7)-1))


def _powers(x,y,place,read,base):
    # Store ascending coefficients of (x+y*t)^i, degrees i=1..6.
    place(base,x)
    place(base+1,y)
    products=adds=0
    off=base
    for i in range(2,7):
        dst=off+i
        place(dst,x*read(off))
        for j in range(1,i):
            place(dst+j,x*read(off+j)+y*read(off+j-1))
        place(dst+i,y*read(off+i-1))
        products+=2*i
        adds+=i-1
        off=dst
    return products,adds


def verify(bank,T,lower,center,upper):
    """One BF16 proposal followed by exactly seven full signed margins."""
    _contract(bank,T,lower,center,upper)
    ram=bytearray(ARENA)
    def put(i,x):
        # Strict widths. A Python integer is only the lane emulator.
        _need(0<=i<110 and 0<=x<1<<974,'coefficient')
        k=COEF+128*i
        ram[k:k+128]=x.to_bytes(128,'little')
    def get(i):
        _need(0<=i<110,'index')
        k=COEF+128*i
        return int.from_bytes(ram[k:k+128],'little')
    def start(i):
        return i*(i+1)//2-1
    for i,(x,y) in enumerate((lower,center,upper)):
        k=CONTROL+48*i
        ram[k:k+24]=x.to_bytes(24,'little')
        ram[k+24:k+48]=y.to_bytes(24,'little')
    ram[128:147]=T.to_bytes(19,'little',signed=True)
    # Coordinates are never copied or reordered into another bank.
    # Corner k is placed in row k+1 of 8 by 7 matrix.
    pm,pa=_powers(lower[0],upper[0],put,get,56)
    m,a=_powers(lower[1],upper[1],put,get,83)
    pm+=m
    pa+=a
    for k in range(7):
        put((k+1)*7,get(83+start(6)+k))
        put((k+1)*7+6,get(56+start(6)+k))
    for j in range(1,6):
        l=56+start(j)
        r=83+start(6-j)
        for k in range(7):
            i=max(0,k+j-6)
            term=get(l+i)*get(r+k-i)
            pm+=1
            for h in range(i+1,min(k,j)+1):
                term+=get(l+h)*get(r+k-h)
                pm+=1
                pa+=1
            put((k+1)*7+j,term)
    # Center. Reuse six now-dead power slots for degrees 2 and 4.
    c,d=center
    put(56,d*d)
    put(57,c*d)
    put(58,c*c)
    for i in range(3):
        put(59+i,get(56+i)**2)
    for j in range(7):
        i=min(j//2,2)
        put(j,get(59+i)*get(56+j-2*i))
    _need((pm,pa)==(150,65),'construction count')
    mul=add=scales=squares=divs=0
    maxcoef=max(get(i) for i in range(56)).bit_length()
    maxmass=maxvalue=maxdiff=maxside=0
    out=True
    for row in range(8):
        # Seven coefficient latches, one pair of reductions and one 65-column pass.
        a,b,c,d,e,f,g=(get(row*7+i) for i in range(7))
        q0,q1,q2,q3,q4,q5,q6=(bank[6-j if T<0 else j] for j in range(7))
        for i in range(65):
            v=(a*q0[i]+b*q1[i]+c*q2[i]+d*q3[i]+e*q4[i]+f*q5[i]+g*q6[i])
            mul+=7
            add+=6
            if i==0:
                _need(0<v<1<<1134,'mass width')
                mass=v
                maxmass=max(maxmass,mass.bit_length())
                continue
            maxvalue=max(maxvalue,v.bit_length())
            if row==0:
                pack_into('<H',ram,2*i-2,_word(v,mass))
                divs+=1
            else:
                code=unpack_from('<H',ram,2*i-2)[0]
                diff=v-mass*_units(code)
                maxdiff=max(maxdiff,diff.bit_length())
                scales+=1
                squares+=2
                if i==1:
                    rhs=v*v
                    err=diff*diff
                else:
                    rhs+=v*v
                    err+=diff*diff
                    add+=2
                add+=1
        if row:
            side=100*err
            margin=rhs-side
            add+=1
            out &= margin>=0
            maxside=max(maxside,side.bit_length(),rhs.bit_length())
            pos=WIDE+320*(row-1)
            ram[pos:pos+320]=margin.to_bytes(320,'little',signed=True)
    _need(len(ram)==21952 and maxvalue<=1267 and maxdiff<=1268 and maxside<=2549,'lane')
    _need((mul,scales,squares,divs)==(3640,448,896,64),'cost')
    words=unpack_from('<64H',ram)
    margins=tuple(int.from_bytes(ram[k:k+320],'little',signed=True)
                  for k in range(WIDE,WIDE+7*320,320))
    stats=dict(arena_bytes=ARENA,products=pm+13+mul+scales+squares+7,
               additions=pa+add,divmods=divs,comparisons=7,order_products=4,
               corner_products=pm,corner_additions=pa,center_products=13,
               contraction_products=mul,contraction_additions=3120,
               residual_scales=scales,squares=squares,final_scales=7,
               max_coefficient_bits=maxcoef,max_mass_bits=maxmass,
               max_value_bits=maxvalue,max_residual_bits=maxdiff,
               max_side_bits=maxside,max_margin_bits=max(x.bit_length() for x in margins))
    _need(stats['products']==5154 and stats['additions']==4522,'total')
    return words,out,margins,stats


def selftest():
    """Independent binomial coefficients, midpoint search and expanded ball."""
    from math import comb
    from random import Random
    from bisect import bisect_left
    rng=Random(280146)
    levels=list(range(128))
    for s in range(127):
        levels.extend(m<<s for m in range(128,256))
    levels=levels[:0x3f81]
    checks=0
    for sign in (-1,1):
        for i,v in enumerate(levels):
            code=i+(32768 if sign<0 and i else 0)
            _need(_units(code)==sign*v and _word(sign*v,1)==code,'round trip')
            checks+=1
            if i:
                target=i-(i&1)
                target+=32768 if sign<0 and target else 0
                _need(_word(sign*(v+levels[i-1]),2)==target,'midpoint')
                checks+=1
    peaks={}
    def reference(bank,t,L,C,H):
        words,passed,margins,stats=verify(bank,t,L,C,H)
        for name,value in stats.items():
            if name.startswith('max_'):
                peaks[name]=max(peaks.get(name,0),value)
        p,q=C
        a,b=L
        c,d=H
        def apply(w):
            return [sum(bank[6-j if t<0 else j][i]*w[j] for j in range(7)) for i in range(65)]
        D,*N=apply([p**j*q**(6-j) for j in range(7)])
        z=[]
        for i,n in enumerate(N):
            k=bisect_left(levels,abs(n)//D)
            j=min(range(max(0,k-1),min(len(levels),k+2)),
                  key=lambda x:(abs(abs(n)-levels[x]*D),x%2))
            _need(words[i]==j+(32768 if n<0 and j else 0),'nominal')
            z.append((-1 if n<0 else 1)*levels[j])
        for k in range(7):
            col=[sum(comb(j,i)*comb(6-j,k-i)*a**(j-i)*c**i*b**(6-j-k+i)*d**(k-i)
                     for i in range(max(0,k+j-6),min(k,j)+1)) for j in range(7)]
            D,*N=apply(col)
            excess=sum(100*(D*x)**2-(99*n-100*D*x)**2 for n,x in zip(N,z))
            _need(excess==99*margins[k],'expanded ball')
        _need((min(margins)>=0)==passed,'all corners')
        return words,passed,margins
    count=0
    for i in range(256):
        parts=sorted([0,Q]+[rng.randrange(Q) for _ in range(6)])
        bank=[]
        for lo,hi in zip(parts,parts[1:]):
            m=hi-lo
            bank.append([m]+[rng.randint(-m*U,m*U) for _ in range(64)])
        f=sorted([(rng.randint(k,3*k),k) for k in [rng.randint(1,Q) for _ in range(3)]],
                 key=lambda x:(x[0]<<340)//x[1])
        reference(bank,A if i%2 else -A,*f)
        count+=1
    fixed=(1,1)
    bank=[[0]*65 for _ in range(7)]
    for j,p in enumerate([4,-3,2]):
        bank[j][0],bank[j][64]=1,p
    _,ok,m=reference(bank,A,fixed,fixed,(3,1))
    _need(not ok and m[0]>0 and m[-1]>0,'interior')
    bank=[[0]*65 for _ in range(7)]
    for k in (-1,0,1):
        bank[3][0],bank[3][1]=11*(Q>>4),10*(Q>>4)+k
        _,ok,m=reference(bank,0,fixed,fixed,fixed)
        _need(ok==(k>=0) and (max(m)==min(m)==0)==(k==0),'threshold')
    bank[3]=[0]*65
    bank[6]=[Q]+[Q*U]*64
    _,ok,_=reference(bank,A,*([(3*Q,Q)]*3))
    _need(ok and peaks['max_coefficient_bits']==974,'maximum coefficient')
    bank[6]=[Q]+[0]*64
    w,ok,m=reference(bank,0,fixed,fixed,fixed)
    _need(ok and not any(w) and not any(m),'zero')
    bad=0
    for t,l,c,h in ((A+1,fixed,fixed,fixed),(0,(1,0),fixed,fixed),
                    (0,(Q+1,Q+1),fixed,fixed),(0,fixed,(2,1),fixed),
                    (0,fixed,fixed,(4,1)),(0,(1.0,1),fixed,fixed)):
        try:
            verify(bank,t,l,c,h)
        except ValueError:
            bad+=1
    _need(bad==6,'invalid controls')
    return dict(rounding_checks=checks,independent_dense=count,interior_hold=True,
                exact_boundary_controls=3,invalid_controls=bad,arena_bytes=ARENA,
                peaks=peaks,maximum_coefficient=True,zero=True)


if __name__=='__main__':
    import json
    print(json.dumps(selftest(),sort_keys=True,indent=2))
