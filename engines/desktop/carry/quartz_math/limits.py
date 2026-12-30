"""Independent rational arithmetic for the specified Q234 Quartz variant.

No Quartz implementation is loaded. The reference files are the three
frozen Atlas sources and the arithmetic dependencies of its private meter.
"""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from math import factorial,gcd
import json,os
from pathlib import Path
from runpy import run_path
import sys,time

HERE=Path(__file__).resolve().parent
HOME=HERE.parent
old_path=sys.path.copy()
A=run_path(str(HOME/"atlas"/"bench.py"))
Q=1<<344
P=1<<234
M=1<<126
U=1<<133
CUT=124
ROW=56<<110
ED=2048*ROW+1
EN=262144*ROW+1
TICKS=sorted({a*x for x in range(-128,129) for a in range(-16,17)})
ALL=tuple((a,b) for a in range(-16,17) for b in range(-16,17)
          if 0<abs(a)+abs(b)<=16)
cases=Counter()


def check(label,ok):
    if not ok:
        raise ArithmeticError(label)
    cases[label]+=1


def pin():
    return {f:sha256((HOME/f).read_bytes()).hexdigest() for f in (
        "atlas/NOTE.md","atlas/bench.py","atlas/kernel.py","quartz_math/limits.py",*A["PINS"])}


def enclosure(k):
    # Independent fixed integer, directed Horner evaluation. The positive
    # tail after degree 120 is less than one unit of this 330-bit scale.
    W=1<<330
    l=h=W
    for j in range(120,0,-1):
        n=512*j
        l=W+abs(k)*l//n
        h=W-((-abs(k)*h)//n)
    if k:
        h+=1
    if k<0:
        l,h=W*W//h,-((-W*W)//l)
    return l,h


def table():
    tail=F(2*4**121,factorial(121))
    check("tail",tail<F(1,1<<330) and
          sum(F(4**j,factorial(j)) for j in range(121))+tail<55)
    check("domain",len(TICKS)==1913 and TICKS[0]==-2048 and TICKS[-1]==2048)
    words=[]
    for t in TICKS:
        l,h=enclosure(t)
        v=l>>96
        check("axis_floor",v==h>>96==A["_floor"](t)>>110)
        check("unsigned_record",0<v<1<<240 and int.from_bytes(v.to_bytes(30,"little"),"little")==v)
        words.append(v)
    W=dict(zip(TICKS,words))
    check("zero_exponential",W[0]==P)
    check("unsigned_needed",max(words)>=(1<<239))
    # Logical two-byte indexes. A physical byte offset is also <2^16.
    index={t:i for i,t in enumerate(TICKS)}
    check("address_width",30*len(TICKS)<1<<16)
    for a in range(-16,17):
        for x in range(-128,129):
            check("axis_coverage",TICKS[index[a*x]]==a*x)
    check("alphabet",ALL==A["ALL"] and len(ALL)==544)
    rays={(a//gcd(a,b),b//gcd(a,b)) for a,b in ALL if a>0 or (not a and b>0)}
    check("rays",len(rays)==160)
    count=Counter(a for a,b in ALL)
    check("query_multiplicity",len(count)==33 and max(count.values())==32)
    check("layout",max(i//18 for i in range(544))==30 and 18*28==504)
    check("map_not_joint",15*128+1==1921 and (15,1) in ALL and 1921 not in W)
    need=30*len(TICKS)+4097*2+2178+1088
    check("ROM_fit",need==68850<=69649)
    return W,dict(axis_codes=len(TICKS),axis_words_sha256=sha256(b"".join(
           v.to_bytes(30,"little") for v in words)).hexdigest(),max_code_word_bits=max(words).bit_length(),
           words_exceeding_signed_range=sum(v>=(1<<239) for v in words),
           used_rom=need,spare_rom=69649-need,tree_payload=544*28,tree_bytes=15872)


def widths():
    check("fixed_shift",P*P==Q<<CUT)
    d0=2048*Q//55
    d1=2048*55*Q
    n1=128*d1
    check("mass_exponent",310<=(d0-ED).bit_length()-40 and (d1+ED).bit_length()-40<=321)
    check("numerator_exponent",(n1+EN).bit_length()-39<=329)
    for j in range(369):
        top=(1<<j)-1
        r=max(0,j-39)
        check("signed_range",-(1<<39)<=(-top)>>r<=top>>r<(1<<39))
        for x in (top,-top):
            check("negative_floors",((x>>r)<<r)<=x<(((x>>r)+1)<<r))
    # Single axis first pass and whole-sum second pass. Diamond bound on
    # every product gives exp(4), even on signed partial sums.
    bits=dict(weight=(55*P).bit_length(),band_D=(2048*55*P).bit_length(),
              band_N=(262144*55*P).bit_length(),sum_D=(2048*55*P*P).bit_length(),
              sum_N=(262144*55*P*P).bit_length())
    check("ordinary_products",bits["weight"]+bits["band_N"]<=511 and bits["sum_N"]<=511)
    # Endpoints include residue-bin width plus the full directed allowance.
    D=d1+2*ED+(1<<321)
    N=n1+2*EN+(1<<329)
    dwidth=(1<<321)-1+2*ED
    check("endpoints",D<1<<361 and N<1<<368 and dwidth<1<<322)
    G=100*D*U+99*M*N
    C=2*M*N
    penalty=2*C*dwidth
    # Zero is among the BF16 midpoint competitors, so p<=|A|<=C.
    # Clipped proposal exponent shifts are <=126 in the frozen helper.
    check("query_multipliers",max(G,10*C,2*C,2*D*U).bit_length()<=511)
    check("query_outputs",max(4*G*G,400*C*C,penalty).bit_length()<=1023)
    return dict(ED=ED,EN=EN,ED_bits=ED.bit_length(),EN_bits=EN.bit_length(),
        shifts_D=[310,321],shifts_N=[0,329],ordinary_setup_bits=bits,
        rectangle_gap_bits=G.bit_length(),rectangle_sum_bits=(4*G*G).bit_length(),
        strict_square_sum_bits=(400*C*C).bit_length(),strict_penalty_bits=penalty.bit_length(),
        endpoint_bits=[D.bit_length(),N.bit_length()])


def margins(ed,en):
    # Directly use the half-widths of the floor/residue intervals.
    D=F(2048*Q,55)
    N=D/(4*M)
    e=ed/D
    f=en/N
    d=F(1,1<<40)
    a=d*(1+e)+e
    b=4*d*(1+f)+2*f
    check("radius",0<a<1 and 0<b<1 and 1+2*b<2*(1-2*a))
    check("nonzero_top",(N-en)>(1<<180))
    H=F(1,10)
    positive=(2*(1+H)*(a+b)-2*H*a*b)/(1+a)
    negative=(2*(1+H)*(a+b)+4/D)/(1-2*a)
    check("basic_margin",positive<negative<F(1001,10**14)<F(1,10**10))
    for gap in (F(1,10**10),F(1001,10**14)):
        p=(1+a)*(H-gap)+a+b
        r=p+b+a*(1+b+p)/(1-a)
        check("positive_test",r==(p+a+b)/(1-a) and r<H*(1-2*b))
        p=(1-a)*(H+gap)-a-b
        g=a/(1-a)
        r=(1-g)*p-b-g*(1+b)-4/D
        check("strict_test",r==(1-2*a)*(H+gap)-2*(a+b)-4/D and r>H*(1+2*b))
    # Original conservative Atlas constants, recomputed for the new errors.
    alpha=F(1,1<<38)
    beta=F(1,1<<37)
    r=F(1,1<<35)
    check("original_widths",2*a<alpha and b<beta)
    check("original_radius",alpha+2*beta<r and
          (alpha*(1+alpha+2*beta)+2*beta)/(1-alpha)<r)
    old_positive=F(11,5)*r
    old_negative=F(11,10)*(r+2*beta)+2*alpha*(1+r)+8/D
    check("original_certification",max(old_positive,old_negative)<F(1,10**10))
    # Sharpen to exactly 10^-11. At near-threshold eta the top mass and
    # top absolute numerator cannot both start extremely near powers of two.
    low=F(19,200)
    high=F(1,2)
    eps=F(1,64)
    check("far_band",negative<min(H-low,high-H))
    check("dominant_code",N/2-en>(1<<39))
    ratio_min=(1-(eps+e)/4)/(1+e)
    ratio_max=(1+f)/(1-eps-4*f)
    x_min=ratio_min/(1+high)
    x_max=ratio_max/(low-F(1,256))
    check("power_word",F(1,2)<x_min<=x_max<16)
    e2=max((1-ratio_min)**2,(1-ratio_max)**2)+2*ratio_max*((eps+e)/4+f)
    check("geometric_contradiction",e2<low*low)
    total=d*(5-eps)+e+2*f
    sharpened=(2*(1+H)*total+4/D)/(1-2*a)
    check("sharper_margin",sharpened<F(1,10**11)<negative)
    return dict(mass_half_ratio=str(a),numerator_half_ratio=str(b),
        original_positive=float(old_positive),original_negative=float(old_negative),
        positive_cutoff_exact=str(positive),negative_cutoff_exact=str(negative),
        positive_cutoff=float(positive),negative_cutoff=float(negative),
        worst_scalar_word_error_squared=str(e2),sharper_cutoff_exact=str(sharpened),
        sharper_cutoff=float(sharpened),sufficient_gap="1/100000000000")


def tariff():
    old=A["_estimate"](0,0)
    price=A["_METER"].PRICE
    visits=old["x_weights"]+old["y_weights"]
    n=old["query_entries"]
    dot=old["second_pass_products"]
    units=Counter(old["units"])
    # Same split traversal, one signed tick product, one offset, two fetches.
    # The original second-pass products, additions and downshifts no longer
    # need the wide surcharge. No axis-specific shortcut is credited.
    released=Counter(Mult=visits,Add=visits,RShift=2*visits,BitAnd=visits,
                     wide=2*visits+2*dot+5*n)
    units.subtract(released)
    check("cost_nonnegative",min(units.values())==0 and units["wide"]==0)
    paid=sum(price[k]*u for k,u in units.items())
    traffic=visits*(30+2)+2*n
    check("cost_difference",old["credits"]-paid==10*visits+4*dot+10*n)
    check("estimated_cost",paid==4726420 and traffic==4746336)
    check("witness_cost",A["_estimate"](160,544)["credits"]-old["credits"]==160*26632+544)
    check("one_axis_count",sum(a==0 or b==0 for a,b in ALL)==64)
    # Bound the published online AST tariff again. Radius constants are
    # integer globals read by the kernel. Larger literals do not add calls.
    C=Counter(rom=1,Add=11,Sub=10,LShift=14,BitAnd=4)
    C.update(Compare=2,Add=1)
    for _ in range(4):
        C.update(Add=1,Mult=2,abs=1,min=1,Compare=1)
        C.update(bit_length=2,Sub=4,max=2,LShift=2,FloorDiv=1,Mult=3,Add=3,Compare=5,BitAnd=1)
        C.update(Compare=5,Mult=5,BitAnd=2,Add=1,RShift=1,LShift=1,Sub=1,USub=1)
    C.update(Mult=32,Sub=16,max=8,Add=16,Compare=2,wide=34)
    gate=sum(price[k]*v for k,v in C.items())
    C.update(Compare=2,Add=1,Sub=1,wide=1)
    for _ in range(4):
        C.update(abs=4,max=2,LShift=4,Compare=4,Add=5,Sub=5,Mult=5,USub=3,
                 FloorDiv=1,BitAnd=2,RShift=1,wide=7)
    total=sum(price[k]*v for k,v in C.items())
    check("online_price",gate==472 and total==726<24576)
    return dict(shared_schedule_estimate=paid,visits=visits,units=dict(units),
                logical_ROM_bytes=traffic,original_estimate=old["credits"],
                maximum_with_witnesses=paid+160*26632+544,
                upper_online_gate=gate,upper_online_through_exclusion=total)


def vote(d,n,flags,ed,en):
    # In-memory instance of the *old* trusted Atlas numerical kernel with
    # mathematical radius constants substituted. No candidate imports.
    packed=A["_record"](d,n,flags)
    decoded=A["_decode"](packed,0)
    meter=A["_METER"].Meter(24576,b"")
    f=meter.fn
    exec(A["_FAST"],f.__dict__)
    exec(A["_KERNEL"],f.__dict__)
    f.MASS_ERR=ed
    f.VALUE_ERR=en
    meter.tick("rom")
    box=f.unpack_box(*decoded)
    z,ok=f.rectangle_wide(box)
    impossible=False if ok else f.exclude_relative(box,z,flags)
    return box,dict(mask=flags,proposal=z,outcome="YES" if ok else ("IMPOSSIBLE" if impossible else "HOLD"),
                    credits=meter.cost)


def controls(W):
    # Equal total logits do not imply equal products of separately floored
    # axis values. The guard is observable with two keys at one projection.
    rows=[(0,0,128,0,0,0),(1,-1,-128,0,0,0)]*1024
    a,b=W[0]**2,W[1]*W[-1]
    d=(1024*(a+b))>>CUT
    n=(1024*128*(a-b))>>CUT
    check("unequal_split_weights",a>b and A["VALUE_ERR"]<n<=EN)
    check("mass_center_error",0<2048*Q-d<=ED)
    base=A["_witness"](rows,None)
    mask=A["_witness"](rows,(1,1))
    check("nontrivial_projected_witness",base==14 and mask==15)
    stale_box,stale=vote(d,(n,0,0,0),base,ED,EN)
    box,correct=vote(d,(n,0,0,0),mask,ED,EN)
    check("stale_screen_false_exclusion",stale["outcome"]=="IMPOSSIBLE" and
          all(l<=0<=h for l,h in stale_box[1:]))
    check("updated_screen",correct["outcome"]=="YES" and correct["proposal"]==(0,0,0,0)
          and all(t==(0,0) for t in box[1:]) and box[0][0]<=2048*Q<=box[0][1])
    old_box,_=vote(d,(n,0,0,0),base,A["MASS_ERR"],A["VALUE_ERR"])
    check("stale_kernel_misses_truth",old_box[1][0]>0 or old_box[1][1]<0)
    check("signed_final_floor",(-b)>>CUT==-(b>>CUT)-1)
    # The entire one-axis path can skip the other weight and final floor.
    for k,x in ((2048,128),(-2048,-128),(1,1),(-1,-1)):
        mass=(2048*W[k])<<110
        ns=tuple(mass*y for y in (128,-128,1,-1))
        check("one_leg_exact",mass==(2048*W[k]*P)>>124 and
              ns[1]==(-128*2048*W[k]*P)>>124)
        box,r=vote(mass,ns,0,1<<121,1<<128)
        check("one_leg_gate",r["outcome"]=="YES" and
              r["proposal"]==(0x3f80,0xbf80,0x3c00,0xbc00))
    # A formal center bin straddling the scalar 10% boundary. This does
    # not presume a pair of physical 2,048-row inputs realizing the bin.
    d0=2048*Q
    n0=10*d0//(11*M)
    box,ambiguous=vote(d0,(n0,0,0,0),14,ED,EN)
    check("abstract_hold",ambiguous["outcome"]=="HOLD" and box[0][0]<=d0<=box[0][1] and
          11*M*box[1][0]<10*d0<11*M*box[1][1])
    return dict(stale_case=dict(q=[1,1],true_target="zero",mass_center_error=2048*Q-d,
                numerator_center=n,old_threshold=A["VALUE_ERR"],correct=correct,
                old_screen_new_kernel=stale,old_screen_old_kernel_interval=old_box[1]),
                abstract_ambiguity=ambiguous)


def run():
    started=time.process_time()
    sources=pin()
    W,wire=table()
    math=widths()
    full=margins(ED,EN)
    axis=margins(1<<121,1<<128)
    prices=tariff()
    control=controls(W)
    check("source_and_path",pin()==sources and sys.path==old_path)
    print(json.dumps(dict(result="PASS",scope="specified mathematical variant, original Atlas arithmetic only",
          checks=dict(cases),check_count=sum(cases.values()),wire=wire,widths=math,
          full=full,one_axis=axis,prices=prices,controls=control,source_sha256=sources,
          runtime=dict(cpu_affinity=sorted(os.sched_getaffinity(0)),cpu_seconds=round(time.process_time()-started,6),
                       python=sys.version,optimize=sys.flags.optimize,linux=os.uname().release)),
          sort_keys=True,indent=2))


if __name__=="__main__":
    run()
