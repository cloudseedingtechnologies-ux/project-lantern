"""Conditional arithmetic for two optional 184-byte Quartz refinements.

Only the reviewed Atlas numerical sources are loaded. The check constructs
the 13 public floors independently and never loads any new reader or data.
"""
from collections import Counter
from fractions import Fraction as R
from hashlib import sha256
import json,os,sys,time
from math import comb,factorial
from pathlib import Path
from runpy import run_path

HERE=Path(__file__).resolve().parent
HOME=HERE.parent
before=sys.path.copy()
A=run_path(str(HOME/"atlas"/"bench.py"))
Q=1<<344
U=1<<133
C=1<<126
W=1<<420
Dmin=R(2048*Q,55)
ED=56*2048*(1<<110)+1
EN=56*262144*(1<<110)+1
checks=Counter()


def need(label,ok):
    if not ok:
        raise ArithmeticError(label)
    checks[label]+=1


def directed(t):
    # Taylor to degree 160 with a positive tail below one Q420 unit
    # even for the affine factors with argument up to 8.
    l=h=W
    for j in range(160,0,-1):
        d=512*j
        l=W+abs(t)*l//d
        h=W-((-abs(t)*h)//d)
    if t:
        h+=1
    if t<0:
        l,h=W*W//h,-((-W*W)//l)
    need("unique_floor",l>>76==h>>76)
    return l,h


def reconstruct(t,rom,reverse=False):
    z=rom[-2048] if t<0 else Q
    k=t+2048 if t<0 else t
    for j in (range(11,-1,-1) if reverse else range(12)):
        if k&(1<<j):
            z=z*rom[1<<j]//Q
    return z


def worst(values,ref):
    loss=[]
    for t,z in values.items():
        l,h=ref[t]
        need("one_sided",0<z and (z<<76)<=l)
        loss.append((h-(z<<76),t,l-(z<<76)))
    hi,k,lo=max(loss)
    digits=10**18
    return dict(code=k,floor_deficit=lo>>76,strict_bound=(hi>>76)+1,
                units_per_one=digits,lower=lo*digits>>76,upper=-((-hi*digits)>>76))


def table():
    tail=R(2*8**161,factorial(161))
    need("tail",tail<R(1,W))
    need("exp4",sum(R(4**j,factorial(j)) for j in range(161))+tail<55)
    ref={t:directed(t) for t in range(-4096,4097)}
    rom={t:ref[t][0]>>76 for t in [-2048]+[1<<j for j in range(12)]}
    for t,z in rom.items():
        need("original_floor",A["_floor"](t)==z)
    raw=b"".join(z.to_bytes(44,"little")for z in rom.values())
    need("ROM_size",len(raw)==572 and 68850+len(raw)==69422<=69649)
    need("slot_size",46+4*32==174 and 4*28+2*184==480<=512)
    I=range(-2048,2049)
    values={t:reconstruct(t,rom)for t in I}
    rev={t:reconstruct(t,rom,True)for t in I}
    factors={}
    for t in ref:
        l=t//2
        r=t-l
        need("signed_halves",-2048<=l<=r<=2048 and l+r==t)
        factors[t]=values[l]*values[r]>>344
    w=worst(values,ref)
    h=worst(factors,ref)
    wr=worst(rev,ref)
    need("weight_peak",w["strict_bound"]==447 and w["code"]==2045)
    need("elementary_bound",max((t if t>=0 else t+2048).bit_count() for t in I)==11
         and 55*(2*11+1)<2048)
    need("factor_bound",h["strict_bound"]<=110*447+1<225281)
    return ref,values,factors,dict(rom_sha256=sha256(raw).hexdigest(),
             plus_rom_bytes=len(raw),total_rom_bytes=68850+len(raw),
             reconstruction=w,affine_factor=h,reverse_order_diagnostic=wr,
             weight_bits=max(values.values()).bit_length(),factor_bits=max(factors.values()).bit_length())


def screen():
    # Coarse Atlas proof under the specified Q234 error allowances.
    e=ED/Dmin
    f=EN/(Dmin/(4*C))
    a=R(1,1<<40)*(1+e)+e
    b=R(1,1<<38)*(1+f)+2*f
    B=(R(11,5)*(a+b)+4/Dmin)/(1-2*a)
    need("base_margin",B<R(1,10**10)<R(1,100) and 1+2*b<2*(1-2*a))
    # Necessity of the screen when the base algorithm has no verdict.
    eta_l,eta_h=R(9,100),R(11,100)
    lo=1/(1+2*eta_h)
    hi=1/(eta_l-R(1,256))
    ell=(lo-C*EN/Dmin)/(1+e)
    high=(hi+C*EN/Dmin)/(1-e)
    need("center_in_band",R(1,2)<ell<high<16)
    need("active_shift",(Dmin-ED)/(2*C)>1<<39)
    possible=[]
    for d in range(310,322):
        for p in range(1,330):
            k=p-d+125
            if R(2)**(k-1)<high and R(2)**(k+1)>ell:
                possible.append(k)
    need("screen_covers",min(possible)==-1 and max(possible)==4)
    shifts=[p for d in range(310,322) for p in range(330) if -2<=p-d+125<=5]
    need("range",min(shifts)==183 and max(shifts)==201)
    # A related representative need not itself have passed the screen.
    direct=(1<<(201+39))+EN+2048*262144
    representative=3025*((1<<(201+39))+EN)+2048*262144
    need("stored_N",direct<1<<241 and representative<1<<252<1<<255)
    return dict(coarse_cutoff=str(B),ratio_lower=str(ell),ratio_upper=str(high),
           required_range=[min(possible),max(possible)],proposed_drop=[min(shifts),max(shifts)],
           direct_N_bits=direct.bit_length(),related_N_bits=representative.bit_length())


def shifted_errors(w,bound):
    need("weight_to_factor",bound<=110*w+1)
    unit=w*3025+55*bound
    d=2048*unit+1
    n=262144*unit+1
    need("affine_radii",d<=1<<36 and n<=1<<43)
    return d,n


def widths():
    mass=2048*55*Q
    w=55*Q
    h=3025*Q
    dom=(mass+(2<<36))
    num=128*mass+(2<<43)
    need("unsigned_D",mass<1<<361<1<<(8*46))
    need("power_fields",w<1<<350 and h<1<<356)
    need("products",max(w*w,mass*h,((1<<252)-1)*h).bit_length()<=1023)
    g=100*dom*U+99*num*C
    p=2*C*num
    need("gate_operands",max(g,10*p,2*p,dom*U).bit_length()<=511)
    peak=max(4*g*g,400*p*p,2*p*(1<<37))
    need("gate_sums",peak.bit_length()<=1023)
    return dict(D_bits=mass.bit_length(),factor_product_bits=(w*w).bit_length(),
          D_times_h_bits=(mass*h).bit_length(),N_times_h_bits=(((1<<252)-1)*h).bit_length(),
          gate_largest_gap_bits=g.bit_length(),gate_largest_sum_bits=peak.bit_length())


def margin(radius,actual,m0):
    rd,rn=radius
    cd,cn=actual
    a=rd/Dmin
    a0=cd/Dmin
    b=2*rn*C/(Dmin*m0)
    b0=2*cn*C/(Dmin*m0)
    H=R(1,10)
    need("radius_vs_center",0<a0<=a<R(1,4) and 0<b0<=b<R(1,4))
    if m0==R(1,4):
        need("tiny",(1+b+b0)<2*(1-a-a0))
    g=a/(1-a0)
    # Midpoint proposal discrepancy p, in units of true norm times true D.
    # Endpoint upper bound is p+b+g(1+b0+p), lower exclusion uses -g.
    yes=((1+H)*(a0+b+b0)+g*((1+H)*(1+a0)+2*b0))/((1+a0)*(1+g))
    no=((1+H)*(a+a0+b+b0)+4/Dmin)/(1-a-a0)
    for eta in (H-yes,H+no):
        pmax=(1+a0)*eta+a0+b0
        pmin=(1-a0)*eta-a0-b0
        need("positive_algebra",(pmax+b+g*(1+b0+pmax)==H*(1-b-b0))==(eta==H-yes))
        neg=(1-g)*pmin-b-g*(1+b0)-4/Dmin
        need("negative_algebra",neg==(1-a0-a)*eta-a0-a-b0-b-4/Dmin)
        need("strict_boundary",(neg==H*(1+b+b0))==(eta==H+no))
    k=0
    while R(1,1<<(k+1))>max(yes,no):
        k+=1
    sep=R(1,1<<k)
    p=(1+a0)*(H-sep)+a0+b0
    need("positive_separated",p+b+g*(1+b0+p)<H*(1-b-b0))
    p=(1-a0)*(H+sep)-a0-b0
    need("negative_separated",(1-g)*p-b-g*(1+b0)-4/Dmin>H*(1+b+b0))
    return dict(yes=str(yes),no=str(no),maximum_approx=float(max(yes,no)),power=k)


def margins(h_bound):
    large=shifted_errors(2048,225281)
    small=shifted_errors(447,110*447+1)
    full=shifted_errors(447,h_bound)
    need("coarse_affine",large==(38063421441,4872117944321))
    solutions={}
    for label,rad,real in (
            ("plain_conservative",(1<<22,1<<29),(1<<22,1<<29)),
            ("plain_tight_center",(1<<22,1<<29),(447*2048,447*262144)),
            ("shift_conservative",(1<<36,1<<43),(1<<36,1<<43)),
            ("shift_tight_center",(1<<36,1<<43),small),
            ("shift_enumerated",(1<<36,1<<43),full)):
        broad=margin(rad,real,R(1,4))
        need("bridge",R(1,1<<broad["power"])<R(1,90) and 1/(1+R(1,9))==R(9,10))
        tight=margin(rad,real,R(9,10))
        solutions[label]=dict(stored_radii=rad,center_bounds=real,coarse=broad,final=tight)
    return solutions


def grouped(order,amplitude,y):
    # Each (x,y,count,signed_sum) describes count separate rows with the
    # integer signed_sum distributed across the first column. Other columns
    # vanish. There is no challenge sampler or hidden source.
    g=[]
    for x in range(order+1):
        coeff=(-1)**(order-x)*comb(order,x)*amplitude
        count=(abs(coeff)+127)//128
        g.append((x,y,count,coeff))
    pad=2048-sum(c for x,y,c,z in g)
    need("realizable_group",pad>=0 and all(abs(z)<=128*c for x,y,c,z in g))
    return g+[(0,y,pad,0)]


def vote(d,n,delta):
    ed,en=(1<<36,1<<43) if delta else (1<<22,1<<29)
    box=[(d-ed,d+ed),(n-en,n+en)]+[(0,0)]*3
    # Reuse trusted vote and exclusion functions only. No online price
    # estimate is claimed for the extra selection or affine arithmetic.
    m=A["_METER"].Meter(24576,b"")
    f=m.fn
    exec(A["_FAST"],f.__dict__)
    exec(A["_KERNEL"],f.__dict__)
    words,ok=f.rectangle_wide(box)
    bad=False if ok else f.exclude_relative(box,words,14)
    return box,words,"YES" if ok else ("IMPOSSIBLE" if bad else "HOLD")


def test(ref,values,factors,order,amp,y,q0,q):
    rows=grouped(order,amp,y)
    a,b=q
    u,v=q0
    offsets={(a-u)*x+(b-v)*j for x,j,c,n in rows if c}
    need("affine_guard",len(offsets)==1 and q in A["ALL"] and q0 in A["ALL"])
    delta=next(iter(offsets))
    d=n=dl=dh=nl=nh=d0=n0=0
    for x,j,c,z in rows:
        l,h=ref[a*x+b*j]
        dl+=c*l
        dh+=c*h
        nl+=min(z*l,z*h)
        nh+=max(z*l,z*h)
        product=(ref[a*x][0]>>186)*(ref[b*j][0]>>186)
        d+=c*product
        n+=z*product
        w=values[u*x+v*j]
        d0+=c*w
        n0+=z*w
    d>>=124
    n>>=124
    p=max(abs(n).bit_length()-39,0)
    drop=d.bit_length()-40
    screen=p-drop+125
    values_bytes=d0.to_bytes(46,"little")+n0.to_bytes(32,"little",signed=True)+bytes(3*32)
    need("packed_fields",len(values_bytes)==174)
    outD=d0*factors[delta]>>344
    outN=n0*factors[delta]>>344
    box,words,decision=vote(outD,outN,delta)
    need("mass_contained",box[0][0]<<76<=dl<=dh<=box[0][1]<<76)
    need("numerator_contained",box[1][0]<<76<=nl<=nh<=box[1][1]<<76)
    if delta:
        wrong=d0*factors[-delta]>>344
        need("wrong_direction_detected",wrong+(1<<36)<dl>>76 or wrong-(1<<36)>dh>>76)
    candidates=[R(C*i,j) for i in (nl,nh) for j in (dl,dh)]
    lo,hi=min(candidates),max(candidates)
    need("nonzero_witness",lo*hi>0)
    z=0 if max(abs(lo),abs(hi))<R(1,2) else (1 if lo>0 else -1)
    need("nearest_subnormal",z-R(1,2)<lo<=hi<z+R(1,2))
    need("word",words==(z if z>=0 else 32769,0,0,0))
    gap=lambda t:100*(t-z)**2-t*t
    if decision=="YES":
        need("truth_positive",max(gap(lo),gap(hi))<=0)
    else:
        need("truth_negative",decision=="IMPOSSIBLE" and gap(max(lo,min(hi,R(100*z,99))))>0)
    return dict(order=order,amplitude=amp,y=y,q0=q0,q=q,delta=delta,exponent=screen,
                screened=-2<=screen<=5,decision=decision,words=words,
                record_hash=sha256(values_bytes).hexdigest())


def controls(ref,values,factors):
    tests=[(13,4,128,(1,0),(1,0)),(13,4,128,(-1,0),(-1,0)),
           (13,3,128,(1,-15),(1,15)),(13,4,128,(1,15),(1,-15)),
           (13,4,127,(1,15),(1,-14)),(13,4,-127,(1,15),(1,-14)),
           (13,1,0,(1,0),(1,0)),(17,1,0,(1,0),(1,0))]
    out=[test(ref,values,factors,*cfg) for cfg in tests]
    need("primitive_sign_insufficient",out[0]["screened"] and out[1]["screened"] and
         out[0]["words"]!=out[1]["words"])
    need("screen_is_not_verdict",out[0]["decision"]=="YES" and out[0]["screened"])
    need("outside_screen_can_exclude",not out[-1]["screened"] and out[-1]["decision"]=="IMPOSSIBLE")
    return out


def pins():
    return {path:sha256((HOME/path).read_bytes()).hexdigest() for path in
          ("plus_math/proof.py","quartz_math/REVIEW.md","atlas/bench.py","atlas/kernel.py",*A["PINS"])}


def run():
    cpu=time.process_time()
    p=pins()
    ref,values,factors,s=table()
    results=dict(table=s,screen=screen(),widths=widths(),
           margins=margins(s["affine_factor"]["strict_bound"]),
           synthetic=controls(ref,values,factors))
    need("isolation",sys.path==before and pins()==p)
    print(json.dumps(dict(result="PASS",scope="conditional formulas and synthetic arithmetic only",
          **results,checks=dict(checks),total=sum(checks.values()),source_sha256=p,
          runtime=dict(cpu_seconds=round(time.process_time()-cpu,6),
                       cpu_affinity=sorted(os.sched_getaffinity(0)),python=sys.version,
                       optimize=sys.flags.optimize,machine=os.uname().machine)),
          indent=2,sort_keys=True))


if __name__=="__main__":
    run()
