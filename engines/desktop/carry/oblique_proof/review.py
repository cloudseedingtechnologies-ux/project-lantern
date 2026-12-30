"""Exact rational cross-checks for the oblique arithmetic, with no project imports.
Run with taskset -c 3 python3 -IBS review.py in oblique_proof/.
"""
import ast
from fractions import Fraction as F
from pathlib import Path
from math import factorial, comb, gcd, prod, isqrt
from collections import defaultdict
import os, sys, json, math, hashlib
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
FILES = ('oblique/candidate.py', 'oblique/weights.py','oblique/factors.py',
         'oblique/seal.py','oblique/kernel.py','plane/bank.py','study/rom.py','study/fast.py')
B=344
Q=1<<B
P=448
S=1<<P
U=F(1,1<<133)
H=F(1,10)
u=F(1,256)
m=2048
L=1<<18
DMIN=F(m,55)
DMAX=m*55
def check(v,msg='check failed'):
    if not v: raise ArithmeticError(msg)
def ceildiv(n,d): return -((-n)//d)
def ceilf(x): return ceildiv(x.numerator,x.denominator)
def upper(x,digits=8):
    # Decimal, rounded towards +infinity. Scientific for very small or large values.
    x=F(x)
    if not x: return "0"
    if x<0: raise ValueError
    e=len(str(x.numerator))-len(str(x.denominator))
    while x< F(10)**e: e-=1
    n=ceilf(x*F(10)**(digits-1-e))
    if n==10**digits: n//=10; e+=1
    s=str(n)
    return s[0]+'.'+s[1:]+'e'+str(e)
def bits(x): return ceilf(x).bit_length()
def sources():
    return {name: hashlib.sha256((BASE/name).read_bytes()).hexdigest() for name in FILES}
def load(name,functions=(),assign=(),**ns):
    # Extract only named functions and constants. No project imports or entry points.
    check(name in FILES)
    p=BASE/name
    scope=dict(need=check,math=math,gcd=gcd,Fraction=F,defaultdict=defaultdict)
    scope.update(ns)
    used=[]
    for node in ast.parse(p.read_text()).body:
        if isinstance(node,ast.FunctionDef) and node.name in functions:
            node.decorator_list=[]
            used.append(node.name)
        elif (isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name)
                and node.targets[0].id in assign):
            used.append(node.targets[0].id)
        else: continue
        exec(compile(ast.Module([node],type_ignores=[]), str(p),'exec'),scope)
    check(set(used)==set(functions)|set(assign), ('source changed',name))
    return SimpleNamespace(**scope)

def grid():
    # exp(1/512) by a positive rational Taylor sum and geometric tail.
    a=sum((F(1,(512**k)*factorial(k)) for k in range(49)),F(0))
    b=a+F(2,(512**49)*factorial(49))
    out={0:(S,S)}
    for direction,low,high in ((1,a,b),(-1,1/b,1/a)):
        l=(S*low).__floor__();h=ceilf(S*high)
        x=y=S
        for i in range(1,2049):
            x=x*l//S; y=ceildiv(y*h,S)
            out[direction*i]=(x,y)
    floor={}
    rom=load('study/rom.py',['floor_exp'],['BITS'])
    check(rom.BITS==344)
    for t,(lo,hi) in out.items():
        a=lo>>(P-B)
        check(a==hi>>(P-B))
        check(a==rom.floor_exp(t))
        floor[t]=a
    check(out[-2048][0]*55>S and out[2048][1]<55*S)
    split_max=0
    for t,(lo,hi) in out.items():
        a,b=divmod(t,64)
        p=floor[a*64]*floor[b]//Q
        check(p<<(P-B)<=lo<=hi<=(p+58)<<(P-B))
        split_max=max(split_max,ceildiv(hi,1<<(P-B))-p)
    return out,floor,split_max

def lagrange(nodes,values):
    # G(t) and exact synthetic division into Lagrange cardinal polynomials.
    g=[1]
    for node in nodes:
        new=[0]*(len(g)+1)
        for k,c in enumerate(g):
            new[k]-=node*c
            new[k+1]+=c
        g=new
    poly=[F(0)]*len(nodes)
    for j,x in enumerate(nodes):
        v=[g[-1]]
        for c in reversed(g[1:-1]): v.append(c+x*v[-1])
        check(x*v[-1]+g[0]==0)
        den=prod(x-y for y in nodes if x!=y)
        check(den==sum(c*x**k for k,c in enumerate(reversed(v))))
        for k,c in enumerate(reversed(v)):
            poly[k]+=F(c*values[j],den)
    return tuple(map(round,poly))

def gate(A,R,dmin=DMIN,dmax=DMAX):
    A,R=F(A),F(R)
    gamma=A/(dmin-A)
    rate=max(gamma,u)
    c=rate+(1+rate)*gamma
    check(dmin>2*A and c<H)
    b=128*(dmax+2*A)*U
    coeff=1+(1+H)/(H-c)
    floor=b/(H-c)
    return coeff*R+floor,coeff,floor,c,gamma
def inspect():
    grid448,w,maxloss=grid()
    bank=load('plane/bank.py',['ray','eval_int'],['ALL','RAYS','NODES'])
    rom=load('study/rom.py',['enc','dec','floor_exp','common','common_read','pad'],['BITS','MAX'])
    wt=[w[t] for t in range(-2048,2049)]
    ref=load('oblique/weights.py',['allowance','widths','shift','rounded','price','make','poly','offset'],
             ['KNOTS','T','NUM','DEN','SPEC','DEGS','BIN','DIR','COEF','PITCH','END'],
             bank=bank,BIG=Q,weights=lambda:wt,enc=rom.enc,dec=rom.dec,common=rom.common,pad=rom.pad)
    buf=ref.make()
    check(len(buf)==69649 and not any(buf[ref.END:]))
    def read_int(offset,size,signed=False):
        return int.from_bytes(buf[offset:offset+size],'little',signed=signed)
    pos=0
    for t in [64*x for x in range(-32,33)]+list(range(64)):
        check(read_int(pos,44)==w[t])
        pos+=44
    check(pos==ref.BIN)
    for r in range(23):
        for i in range(r+1):
            check(read_int(pos,3)==comb(r,i))
            pos+=3
    check(pos==ref.DIR)
    for a in range(-16,17):
        for b in range(-16,17):
            good=1<=abs(a)+abs(b)<=16
            check(buf[pos]==(bank.RAYS.index(bank.ray(a,b)) if good else 255))
            pos+=1
    check(pos==ref.COEF)
    check((ref.T,ref.DEN,ref.NUM)==(22,16,36))
    check(len(bank.ALL)==544 and len(bank.RAYS)==160)
    for a,b in bank.ALL:
        r,s=bank.ray(a,b)
        check((r,s) in bank.RAYS and r*b==s*a and gcd(r,s)==1)
    for p,L0 in ((16,m),(36,L)):
        for r in range(23):
            size,shift=ref.SPEC[p][r]
            mag=L0*128**r
            check(0<=shift<=7*r and mag%(1<<shift)==0)
            check((mag>>shift)<(1<<(size-1)))
            check(size+7<=72)
    params={}
    data={}
    maxbits=defaultdict(int)
    def mark(k,x): maxbits[k]=max(maxbits[k],bits(x))
    for h in range(1,17):
        for d,scaled in ref.KNOTS.items():
            nodes=tuple((x*h+8)//16 for x in scaled)
            check(len(set(nodes))==d+1 and all(abs(x)<=h*128 for x in nodes))
            c=lagrange(nodes,[w[x] for x in nodes])
            check(c==ref.rounded(h,d))
            e=0; exact=0
            for t in range(-128*h,128*h+1):
                z=sum(v*t**k for k,v in enumerate(c))
                diff=w[t]-z
                e=max(e,-diff,diff+int(t!=0))
                l,r=grid448[t]
                x=z<<(P-B)
                exact=max(exact,r-x,x-l)
            check(0<exact<=e<<(P-B))
            quant=[]; abs_p=sum(abs(v)*(128*h)**k for k,v in enumerate(c))
            for p,L0,label in ((16,m,'D'),(36,L,'N')):
                radius=sum((1<<ref.SPEC[p][k][1])//2*h**k*abs(v) for k,v in enumerate(c))
                quant.append(radius)
                mark('radius_'+label,L0*e+radius)
                mark('mom_acc_'+label,L0*abs_p+radius)
                mark('mom_box_'+label,L0*(abs_p+e)+2*radius)
            mark('coefficient',max(abs(v)*h**k for k,v in enumerate(c)))
            check((e,*quant)==ref.price(c,h))
            check(pos==ref.offset(h,d))
            check(ref.poly(buf,h,d)==[e,*quant,*c])
            for x in (e,*quant,*c):
                check(read_int(pos,44,True)==x)
                pos+=44
            check(max(e,*quant,*(abs(v) for v in c))<1<<351)
            A=F(m*e+quant[0],Q)
            R=F(2*(L*e+quant[1]),Q)
            thr,k,b,c0,gamma=gate(A,R)
            params[h,d]=(A,R,thr,k,b,c0,gamma,e,quant,c)
            data[f'{h}-{d}']=dict(site=upper(F(e,Q)),quant_D=upper(F(quant[0],Q)),quant_N=upper(F(quant[1],Q)),
                mass_radius=upper(A),vector_radius=upper(R),sufficient_M=upper(thr),
                radius_multiplier=upper(k),bf16_floor=upper(b),rate=upper(c0),mass_fraction=upper(gamma))
    check(pos==ref.END)
    return params,dict(split_loss=maxloss,table=data,partial_magnitude_bits=dict(maxbits),
                       table_used=pos,table_sha256=hashlib.sha256(buf).hexdigest(),
                       tested_logits=sum(256*h+1 for h,d in params),
                       max_field_bits={p:max(sz for sz,k in layout) for p,layout in ref.SPEC.items()}),(grid448,w,bank,ref)

def limits(params,data):
    # Worst-case endpoint and width enclosures. All 'bits' below are magnitude bits.
    A,R,thr,coeff,b,c,gamma=[max(v[i] for (h,d),v in params.items() if d==22) for i in range(7)]
    check(A < F('3.879381e-6') and R < F('5.050002e-10'))
    check(thr < F('6.286e-9') and coeff < F('12.447167') and b < F('1.377903e-32'))
    check(max(v[0] for v in params.values()) < 1 and max(v[1] for v in params.values())<105)
    check(DMIN>32+2 and DMAX+2<131072)
    # Factor endpoint accumulated error in Q units, normalized by exp(sum positive part).
    z=F(0)
    for n in range(18):
        z=z*(1+F(58,Q))+59
    check(z<1063)
    eps=F(1063*55*55,Q)
    check(eps < F(1,1<<322))
    check(55*L+105 < (1<<24))
    extra=2*((1<<24)*eps+F(1,Q))
    small=F(1,1<<296)
    check(extra+55*55*F(2*L*29,Q)<small)
    check(coeff*R<F('6.286e-9') and coeff*small+b<F('1.378e-32'))
    alpha=A/DMIN
    gap=F('2.3e-7')
    # error of the ceil in strict, unscaled
    fine=F(1,Q<<127)
    r=small*(1<<260)
    check(128*DMIN*U/(1+H)>F(1,1<<260))
    check(2*(1+H)*gamma+2*(1+H+gamma)*r<gap)
    check(2*(1+H+gap)*alpha+2*(1+H)*r+2*fine*(1<<260)<gap)
    # Positive and negative threshold inequalities are affine monotone in eta.
    check(2*alpha<1)
    all_degs={}
    for degree in (10,14,22):
        maxima=[max(v[i] for (h,d),v in params.items() if d==degree) for i in range(7)]
        all_degs[degree]=dict(zip(('mass_radius','vector_radius','sufficient_M','multiplier','bf16_floor','rate','mass_fraction'),map(upper,maxima)))
    # Conservative ceilings in all routes. < 2^n, even after arbitrary d-prefix intersections.
    mag=dict(data['partial_magnitude_bits'])
    mag.update({k:bits(v) for k,v in dict(
        q_power=16**22, partial_binomial=17**22, packed_count=m, grouped_value=L,
        grouped_sieve=L*sum(1<<(20*j)for j in range(4)),
        seal_moment=L*128**22, seal_one_extra=L*128**23,
        sieve_evaluation=L*(128*128)**22, binomial=comb(22,11)).items()})
    check(mag['mom_box_D']<=361 and mag['mom_box_N']<=368)
    # F endpoints < 3026Q, and each unscaled factor magnitude < 8.
    check(55**2+eps<3026 and 8**2>55 and F(58,Q)<1)
    # max |1-e^s|+58/Q for |s|<=2 is <8 from e^2<8.
    # D endpoints < 2^17 Q, quotient endpoints and final clipped numerators < 2^24 Q.
    D=(1<<17)*Q-1; n=(1<<24)*Q-1
    Fbound=3026*Q; step=8*Q
    lift=1<<133
    d=D*2; t=D
    A0=(2*n)<<126
    p=A0+d*lift
    diff=10*p
    size=n<<127
    base=10*lift*D
    g=10*base+99*n*(1<<126)
    mag.update({k:bits(v) for k,v in dict(
        split_high=55*Q,split_low=2*Q,split_raw=55*Q*Q,point_acc=55*L*Q+29*L,
        fac_step=step,fac_endpoint=Fbound,fac_raw=step*Fbound,
        quotient_raw=n*Fbound,quotient_before_clip=ceildiv(n*Fbound,Q),
        clipped_n=n,rect_g=g,rect_base=base,rect_gap=4*g*g,rect_bound=4*base*base,
        strict_p=p,strict_loss_operand=p+A0,strict_loss_argument=(p+A0)*t,
        strict_diff=diff,strict_size=size,strict_e=4*diff*diff,strict_u=4*size*size).items()})
    check(max(bits(v) for v in [n,Fbound,step,g,base,p+A0,t,diff,size])<=511)
    check(max(mag.values())<=1023)
    check(mag['rect_g']<=502 and mag['rect_gap']<=1006)
    check(mag['quotient_raw']<=724 and mag['quotient_before_clip']<=380)
    data.update(all_degrees=all_degs,analytical_magnitude_bits=mag,product=dict(
        max_normalized_error_Q=upper(z),max_endpoint_error=upper(eps),
        radius_addition=upper(extra),extra_including_split=upper(extra+55*55*F(2*L*29,Q)),
        plain_threshold='6.286e-9',factor_scale='6.286e-9',factor_floor='1.378e-32',
        split_eta_gap='2.3e-7',split_negative_min_M='2^-260'))

def lift(word):
    k=word&32767
    check(k<=0x3f80)
    e=k>>7
    x=(128+(k&127))<<(e-1) if e else k
    return -x if word&32768 else x
def nearest(num,den):
    check(den>0)
    a=abs(num)
    l=0; r=0x3f80
    while l<r:
        m=(l+r)//2
        if lift(m)*den<a: l=m+1
        else: r=m
    k=min([l,max(0,l-1)],key=lambda j:(abs(a-lift(j)*den),j%2))
    return (k|32768) if num<0 and k else k

def fixtures(ctx,params):
    grid448,w,bank,ref=ctx
    rom=load('study/rom.py',['enc','dec'])
    factors=load('oblique/factors.py',['first','signs','zero','divide','split','check'],['MAX_E','LIM'],T=22,bank=bank)
    def table(rows):
        check(len(rows)==m)
        out=defaultdict(lambda:[0]*5)
        for x,y,*v in rows:
            check(len(v)==4 and all(type(t)is int and -128<=t<=128 for t in (x,y,*v)))
            row=out[x,y]
            row[0]+=1
            for j,z in enumerate(v): row[j+1]+=z
        return dict(out),None
    seal=load('oblique/seal.py',
        ['is_factor','policy','nz','l1','put_signed','from_signed','pack_list','read_list','form','moments',
         'lengths','body','unpack','emit','header','build'],['HEADER','METHODS','ENDPOINTS'],
        SPEC=ref.SPEC,NUM=36,DEN=16,MAX_E=18,signs=factors.signs,split=factors.split,
        enc=rom.enc,dec=rom.dec,reader=SimpleNamespace(table=table))
    arith=load('oblique/kernel.py',['test_zero','power2','exp_val','point_sum','factors_box','product_out','finish_box','shrink','approximate','strict'],
               ['QW'],lift=lift,ceil=ceildiv)
    rect=load('study/fast.py',['rectangle_wide','positive_zero'],['SHIFT'],lift=lift,nearest=nearest)
    def grab(key,a,b):
        if key=='poly':
            _,_,_,_,_,_,_,E,quant,poly=params[a,b]
            return (E,*quant,*poly)
        if key=='ray':return bank.RAYS.index(bank.ray(a,b))
        if key=='binom':return comb(a,b)
        if key=='high':return w[64*a]
        if key=='low':return w[a]
        raise KeyError(key)
    check((seal.lengths(22,4),seal.lengths(22,0))==(7532,876))
    check(seal.HEADER+128*14<=15*512 and seal.lengths(22,0)+128*13<=15*512)
    return factors,seal,arith,rect,grab,table

def gaps(xs):
    a,b=xs
    return 0 if a<=0<=b else min(abs(a),abs(b)),max(abs(a),abs(b))
def e_scale(a,b):
    # Directed decimal interval for the square root of a rational interval.
    def bound(t,up):
        check(t>=0)
        if not t:return '0'
        p=t.numerator; q=t.denominator
        r=isqrt((p<<1056)//q)
        if up and r*r*q<p<<1056:r+=1
        x=F(r,1<<528)
        if up:return upper(x,12)
        if not x:return '0'
        e=len(str(x.numerator))-len(str(x.denominator))
        while x<F(10)**e:e-=1
        n=int(x*F(10)**(11-e))
        return str(n)[0]+'.'+str(n)[1:]+'e'+str(e)
    return [bound(a,False),bound(b,True)]

def projection(group,a,b):
    z=defaultdict(lambda:[0]*5)
    for (x,y),vals in group.items():
        row=z[x*a+y*b]
        for j,v in enumerate(vals): row[j]+=v
    return z
def truth(group,a,b,grid448):
    true=[[0,0]for _ in range(5)]
    for t,vals in projection(group,a,b).items():
        l,h=grid448[t]
        for v,d in zip(vals,true,strict=True):
            d[0]+=min(v*l,v*h)
            d[1]+=max(v*l,v*h)
    dl,dh=true[0]
    n=true[1:]
    words=[]
    for lo,hi in n:
        near={nearest(v<<126,d) for v in (lo,hi) for d in (dl,dh)}
        check(len(near)==1,'ambiguous word')
        words.append(near.pop())
    norm0=sum(gaps(i)[0]**2 for i in n)
    norm1=sum(gaps(i)[1]**2 for i in n)
    def rel(words):
        if norm1==0:return [F(0),F(0)]
        check(norm0>0)
        lower=upper1=0
        for (lo,hi),word in zip(n,words,strict=True):
            r=[(x<<126)-d*lift(word) for x in (lo,hi) for d in (dl,dh)]
            l,h=gaps((min(r),max(r)))
            lower+=l*l;upper1+=h*h
        return [F(lower,norm1<<252),F(upper1,norm0<<252)]
    eta=rel(words)
    check(eta[0]>H**2 or eta[1]<=H**2)
    info=dict(M=e_scale(F(norm0,S*S),F(norm1,S*S)),
              y_in_U=e_scale(F(norm0<<252,dh**2),F(norm1<<252,dl**2)),
              eta=e_scale(*eta),words=words,feasible=eta[1]<=H**2)
    return true,eta,rel,info

def samples(ctx,params,fx):
    grid448,w,bank,ref=ctx
    factors,seal,arith,rect,grab,table=fx
    def run(name,rows,q,methods=('Moment','Factor','Blend'),all_flags=True):
        a,b=q
        group,_=table(rows)
        true,eta,rel,info=truth(group,a,b,grid448)
        active=seal.nz(group)
        flags_true=None
        if all_flags:
            flags_true=0
            for i,(u,v) in enumerate(bank.RAYS):
                if all(not any(r[1:])for r in projection(group,u,v).values()):
                    flags_true|=1<<i
        info.update(name=name,q=q,keys=len(group),active=len(active),routes={})
        for meth in methods:
            packet,meta=seal.build(rows,meth)
            mode,n,flags,mag,K=seal.header(packet)
            if all_flags: check(flags==flags_true,'ray bits')
            check(len(packet)==31*512)
            check(meta['length']<=15*512)
            if K:
                a0,candidates,_,_=factors.signs(active,True)
                qq,dirs,_=factors.split(active,candidates)
                check(tuple(dirs)==K and flags==a0 and factors.check(active,qq,K))
                check(all(abs(x)<=128 and abs(y)<=128 for x,y in qq))
                check(max(mag)<=L and mag==seal.l1(qq))
            zero=bool(arith.test_zero(flags,grab,a,b))
            check(zero==(info['M'][1]=='0'))
            details=dict(mode=mode,factors=len(K),quotient=n,degree=meta['degree'],scans=meta['scans'],
                         ray_zeros=flags.bit_count(),attempts=[])
            info['routes'][meth]=details
            if zero:
                vote=rect.rectangle_wide(rect.positive_zero())
                check(vote==((0,0,0,0),True))
                details['outcome']='ZERO'
                continue
            z=None
            if K:
                fac=arith.factors_box(grab,a,b,K)
                # Independent interval evaluation with finer Q448 arithmetic.
                fl=fh=S
                for x,y in K:
                    l,r=grid448[a*x+b*y]
                    buf=[t*v for t in (fl,fh) for v in (S-r,S-l)]
                    fl=min(buf)//S;fh=ceildiv(max(buf),S)
                check(fac[0]<<(P-B)<=fl<=fh<=fac[1]<<(P-B))
                check(fl*fh>0)
                details['abs_F_upper']=upper(F(max(abs(fl),abs(fh)),S))
            else:fac=None
            off=seal.HEADER
            if mode==1:
                direct=arith.point_sum(grab,a,b,seal.read_list(packet[off:],n,True),(m,*mag))
            elif mode==2:
                sign=arith.point_sum(grab,a,b,seal.read_list(packet[off:],n,False),mag)
                budget=(m,)
                off+=13*n
            else:
                check(mode==3)
                budget=(m,*mag)
            powers=arith.power2(a,b)
            for d in ((0,) if mode==1 else seal.ENDPOINTS.get(meth,(22,))):
                if d:
                    ncols=len(budget)-1
                    end=off+seal.lengths(d,ncols)-seal.HEADER
                    fields=seal.unpack(packet[off:end],d,ncols)
                    approx=arith.approximate(grab,powers,d,fields,budget)
                    curr=arith.finish_box(approx[0],approx[1:] if ncols else sign,fac)
                    z=arith.shrink(z,curr) if z else curr
                else:z=direct
                for (l,h),(lo,hi) in zip(z,true,strict=True):
                    check(l<<(P-B)<=lo<=hi<=h<<(P-B),'box enclosed')
                words,yes=rect.rectangle_wide(z)
                # Direct corner evaluation in BF16 lattice units.
                corners=True
                for dv in z[0]:
                    for mask in range(16):
                        t=[v[mask>>j&1]<<126 for j,v in enumerate(z[1:])]
                        err=sum((v-dv*lift(word))**2 for v,word in zip(t,words,strict=True))
                        if err*100>sum(v*v for v in t): corners=False
                check(corners==yes)
                contains_zero=all(l<=0<=h for l,h in z[1:])
                details['attempts'].append([d,contains_zero,yes])
                if name.startswith('boundary-'):
                    # At fixed true N, inspect both denominator endpoints independently.
                    zwords=info['words']
                    check(zwords==[0x8001,0,0,0] and all(v==[0,0] for v in true[2:]))
                    lowN,highN=true[1]
                    edges=[]
                    for dd in z[0]:
                        D448=dd<<(P-B)
                        # If |N|*2^126/D lies in (1, 3/2), the optimal word has magnitude U.
                        check(D448 < ((-highN)<<126) <= ((-lowN)<<126) and ((-lowN)<<127)<3*D448)
                        edge0=9*((-highN)<<126)-10*D448
                        edge1=9*((-lowN)<<126)-10*D448
                        check(edge0>0 or edge1<=0)
                        edges.append(edge1<=0)
                    details['fixed_N_endpoint_feasible']=edges
                if yes:
                    check(rel(words)[1]<=H**2)
                    details['outcome']='YES'
                    break
            else:
                bad=arith.strict(z,words)
                if bad:check(eta[0]>H**2)
                details['outcome']='IMPOSSIBLE' if bad else 'HOLD'
        return info
    return run

def poly(start,steps):
    p=dict(start)
    for i,j in steps:
        t=defaultdict(int)
        for (x,y),w in p.items():
            t[x,y]+=w;t[x+i,y+j]-=w
        p={k:v for k,v in t.items() if v}
    return p
def rows_of(P,channels=(1,0,0,0)):
    rows=[]
    for (x,y),v in sorted(P.items()):
        while v:
            c=max(-128,min(128,v))
            rows.append((x,y,*(c*w for w in channels)))
            v-=c
    check(len(rows)<=m)
    return rows
def padded(rows,key=(0,0)):
    check(len(rows)<=m)
    return rows+[(*key,0,0,0,0)]*(m-len(rows))

def tuned(ctx):
    # One-dimensional 13th difference with four times the unit coefficients.
    # Choose zero-value rows around the BF16 transition between 0.1 and larger error.
    grid448=ctx[0]
    core=rows_of(poly({(0,0):4},[(1,0)]*13))
    halo=[(x,0,0,0,0,0)for x in range(-65,65)]
    base=core+halo
    w=lambda t:sum(grid448[t])
    X=sum(v*w(x)for x,y,v,*_ in base)
    D=sum(w(x)for x,y,*_ in base)
    # For |z|=1 U, eta=1 - D/(|X|2^126) when |y|>1 U.
    target=F(9,10)*(abs(X)<<126)
    free=m-len(base)
    middle=max(x for x in range(-127,128)if D+free*w(x)<target)
    n=int((target-D-free*w(middle))/(w(middle+1)-w(middle)))
    curvature=w(middle+1)+w(middle-1)-2*w(middle)
    pair=int((target-D-free*w(middle)-n*(w(middle+1)-w(middle)))/curvature)
    def case(delta,count):
        b=n+delta
        c=free-b-2*count
        check(min(b,c,count)>=0)
        rows=base
        for i,j in [(-1,count),(0,c),(1,b+count)]:
            rows=rows+[(middle+i,0,0,0,0,0)]*j
        return rows
    return dict(low=case(-1,0),below=case(0,pair),above=case(0,pair+1),high=case(2,0)),dict(core=len(core),halo=len(halo),middle=middle,free=free,n=n,pair=pair)

def test_cases(ctx,params,fx):
    run=samples(ctx,params,fx)
    q=(1,15)
    four=('Moment','Factor','Blend','Ladder')
    cases=[]
    def add(tag,rows,q,methods,expected):
        res=run(tag,rows,q,methods)
        check(tuple(res['routes'][name]['outcome'] for name in methods)==tuple(expected),
              ('unexpected outcome',tag,res))
        cases.append(res)
        return res
    dense=rows_of(poly({(0,y):1 for y in range(-64,65)},[(1,0)]*10))
    check(len(dense)==1806)
    record=add('dense-tenth',padded(dense),q,four,['HOLD','YES','YES','YES'])
    check(record['routes']['Moment']['attempts']==[[22,True,False]])
    check(record['routes']['Factor']['quotient']==129 and record['routes']['Factor']['factors']==10)
    check(F(record['M'][0])>F('6.286e-9')*F(record['routes']['Factor']['abs_F_upper'])+F('1.378e-32'))
    residual=poly({(-127,0):1},[(i,0)for i in range(1,23)]+[(1,0)])
    sparse=rows_of(residual)
    check(len(sparse)==166 and sum(map(abs,residual.values()))==248)
    # Unconstrained 1-D division tracks why the implemented quotient stops growing.
    volumes=[]
    col={x:w for (x,y),w in residual.items()}
    for degree in range(6):
        volumes.append(sum(abs(w)for w in col.values()))
        qcol={}; cumulative=0
        for x in range(min(col),max(col)+1):
            cumulative+=col.get(x,0)
            if cumulative:qcol[x]=cumulative
        check(cumulative==0)
        col=qcol
    check(volumes==[248,628,2790,12900,61090,294588] and volumes[-2]<L<volumes[-1])
    for k,result in [(0,'ZERO'),(1,'HOLD'),(3,'HOLD'),(16,'YES')]:
        r=add('order23-'+str(k),padded(sparse),(k,16-k),four,
              ['ZERO' if not k else 'HOLD',result,result,result])
        r['unit_step_quotient_volumes']=volumes
        check(r['routes']['Ladder']['degree'] is None and r['routes']['Ladder']['scans']==160)
        check(r['routes']['Ladder']['factors']==4)
        if k in (1,3):
            check(r['feasible']==(k==3))
            check(all(attempt[1] for attempt in r['routes']['Ladder']['attempts']))
    order19=rows_of(poly({(0,0):1,(1,0):1},[(1,0)]*19))
    r=add('extraction-cap',padded(order19),q,four,['HOLD']+['IMPOSSIBLE']*3)
    check(r['routes']['Factor']['factors']==18)
    aligned=rows_of(poly({(-128,-2):1},[(64,1)]*4),channels=(1,-1,1,-1))
    r=add('steep-product',padded(aligned),(16,0),four,['YES']*4)
    check(F(r['routes']['Factor']['abs_F_upper'])>1000 and r['routes']['Factor']['factors']==4)
    mixed=rows_of(poly({(-128,0):1},[(63,1),(63,-1),(1,63),(1,-63)]*2),channels=(1,0,-1,1))
    r=add('two-axes-full-span',padded(mixed),(15,1),four,['YES']*4)
    check(r['routes']['Factor']['factors']==8)
    add('zero-packet',[(128,-128,128,-128,128,-128),(128,-128,-128,128,-128,128)]*1024,
        (-1,0),four,['ZERO']*4)
    add('projected-zero',[(3,4,128,-128,128,-128),(0,0,-128,128,-128,128)]*1024,
        (8,-6),four,['ZERO']*4)
    r=add('misleading-first-column',padded([(0,0,1,1,0,0),(1,0,-1,0,0,0),(0,1,0,-1,0,0)]),
          (0,1),four,['YES']*4)
    check(r['routes']['Factor']['ray_zeros']==0 and r['routes']['Factor']['scans']==1)
    for sign in (-1,1):
        add('saturated-'+str(sign),[(128,128,128,-128,128,-128)]*m,
            (8*sign,8*sign),four,['YES']*4)
    near,meta=tuned(ctx)
    check(meta==dict(core=264,halo=130,middle=-61,free=1654,n=534,pair=475))
    for case,out,feasible in [('low','IMPOSSIBLE',False),('below','HOLD',False),
                              ('above','HOLD',True),('high','YES',True)]:
        r=add('boundary-'+case,near[case],q,four,['HOLD']+[out]*3)
        check(r['feasible']==feasible)
        for method in ('Blend','Ladder'):
            t=r['routes'][method]
            check(t['mode']==2 and t['factors']==13)
            check(t['fixed_N_endpoint_feasible']==([False,True] if out=='HOLD' else [feasible]*2))
    return cases,meta

def rounding_controls(fx):
    # Independently enumerate the positive normal ranges and subnormals.
    keys=list(range(128))
    for unbiased in range(-126,0):
        keys.extend(v<<(126+unbiased) for v in range(128,256))
    keys.append(1<<133)
    check(len(keys)==0x3f81)
    for i,x in enumerate(keys):
        check(lift(i)==x and lift(0x8000+i)==-x)
        if i and x>=128:
            check(128*(x-keys[i-1])<=x)
            if i<len(keys)-1:check(128*(keys[i+1]-x)<=x)
        if i:
            j=i if i%2==0 else i-1
            for sign in (1,-1):
                t=sign*(keys[i-1]+x)
                check(nearest(t,2)==(j|32768 if sign<0 and j else j))
    factors,seal,arith,rect,grab,table=fx
    check(nearest(1<<134,1)==0x3f80)
    # Exact equality on a fabricated physical-unit box, then perturb the numerator one Q tick.
    # D=90, y=(10/9)U, and z=U. The nearest word is still 1.
    D=90*Q; n=100<<(B-126)
    for delta in (-1,0,1):
        box=[(D,D),(n+delta,n+delta)]+[(0,0)]*3
        words,yes=rect.rectangle_wide(box)
        check(words==(1,0,0,0) and yes==(delta<=0))
        check(arith.strict(box,words)==(delta>0))
    return dict(nonnegative_words=len(keys),signed_ties=2*(len(keys)-1),boundary_boxes=3)

def run_review():
    s=sources()
    params,data,ctx=inspect()
    limits(params,data)
    fx=fixtures(ctx,params)
    data['bf16_controls']=rounding_controls(fx)
    data['synthetic_cases'],data['denominator_cases']=test_cases(ctx,params,fx)
    data['summary']=dict(cases=len(data['synthetic_cases']),
        routes=sum(len(x['routes'])for x in data['synthetic_cases']),
        nonzero_rectangles=sum(len(r['attempts']) for x in data['synthetic_cases']for r in x['routes'].values()),
        signed_queries=len(ctx[2].ALL),primitive_rays=len(ctx[2].RAYS),grid_ticks=len(ctx[0]))
    check(sources()==s,'arithmetic sources changed during replay')
    data.update(sources=s,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                environment=dict(platform=sys.platform,python=sys.version.split()[0],
                      cpus=sorted(os.sched_getaffinity(0)),flags='-IBS',requirements='stdlib'))
    return data
if __name__=='__main__':
    print(json.dumps(run_review(),sort_keys=True,indent=2))
