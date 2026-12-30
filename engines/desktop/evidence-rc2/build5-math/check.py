"""Independent exact-arithmetic checks of the named CPU-only Build 5 records.
Python standard library, no execution or extraction of submitted source.
"""
import csv, hashlib, io, itertools, json, math, os, re, struct, sys, zipfile
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

BUILD = '8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b'
PINS = {
 'src/feature_e_build5_engine.hpp':'4af53063dd77244cbdbc53d13ae0e073a899ba51360d9556b26a496e90b3d997',
 'src/lantern_v72_2_build5.hpp':'535d304c5a83f5ed38c344e485fb39a0111014b247247ba24a067c665400b044',
 'cpu_verify/b5_eval_batch_v72_cli.cpp':'5fae9286acfdda86a5c7f60f3174936c5f54d53450e3b48bb613645a4ec411dd',
 'cpu_verify/test_b5_unit_and_exact_math.cpp':'5df2d767fa00847d64ab8f5c1e2245fb4119ad3a8c2e6f4de695d2faf431c0a4',
 'cpu_verify/unit_O3.txt':'40f239c79fce1a3c1aab94be71c9f11c145cf33311ad7e4b3b6f9517b5e3f238',
 'cpu_verify/astra_20_cases_decisions.csv':'443960a25799a3c9a1d4e6d81d8ce853cb20e58bc5ff277a932df1eccf4f1083',
 'cpu_verify/astra_short_replay_b5_O3.jsonl':'0cfd1f5983e76d76c0c8ad317c533ecc40f87db9e80ef27507e885f928c149ec',
}
def require(t,label):
    if not t: raise ValueError(label)
def sha(b):return hashlib.sha256(b).hexdigest()
def save(path,b):
    with path.open('xb') as f:f.write(b)
    require(path.read_bytes()==b,'reread')
def savejson(path,v):
    save(path,(json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('ascii'))
def savecsv(path,rs):
    s=io.StringIO()
    w=csv.DictWriter(s,fieldnames=list(rs[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rs)
    save(path,s.getvalue().encode('ascii'))
def files(path):
    data=path.read_bytes()
    require(sha(data)==BUILD,'Build 5 ZIP identity')
    used={}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for k,v in PINS.items():
            require(z.namelist().count(k)==1,'member ambiguity')
            raw=z.read(k)
            require(sha(raw)==v,'CPU pin '+k)
            used[k.split('/')[1]]=raw.decode('utf8')
    return used
def pow2(e):
    return F(1<<e) if e>=0 else F(1,1<<(-e))
def flrlog(x):
    require(x>0,'log nonpositive')
    e=x.numerator.bit_length()-x.denominator.bit_length()
    return e-int(x<pow2(e))
def exact(s):
    require(re.fullmatch('[0-9a-f]{16}',s),'binary64 word')
    u=int(s,16);e=u>>52&2047;f=u&((1<<52)-1)
    require(e!=2047,'nonfinite')
    return (-1 if u>>63 else 1)*(f+((1<<52) if e else 0))*pow2(max(e,1)-1075)
def rne(x,bits=53,mine=-1022):
    if not x:return F(0)
    s=pow2(max(flrlog(abs(x)),mine)-bits+1)
    return round(x/s)*s
def bits64(x):
    u=struct.pack('>d',float(x)).hex()
    require(exact(u)==x,'exact serialization')
    return u
def sent(v):
    x=float(v)
    require(math.isfinite(x),'finite sent scalar')
    return F.from_float(x)
def adjacent(x,d):
    require(x>=0 and d in (-1,1),'adjacent domain')
    if not x and d==-1:return F(0)
    return exact('%016x'%(int(bits64(x),16)+d))
def mt64(seed):
    # Standard MT19937-64 sequence solely to reproduce the published test schedule.
    mask=(1<<64)-1
    a=[seed]
    for i in range(1,312): a.append((6364136223846793005*(a[i-1]^(a[i-1]>>62))+i)&mask)
    while True:
        for i in range(312):
            v=(a[i]&0xffffffff80000000)|(a[(i+1)%312]&0x7fffffff)
            a[i]=a[(i+156)%312]^(v>>1)^(0xb5026f5aa96619e9 if v&1 else 0)
        for x in a:
            x^=(x>>29)&0x5555555555555555
            x^=(x<<17)&0x71d67fffeda60000
            x^=(x<<37)&0xfff7eee000000000
            yield x^(x>>43)
def sched(rng):
    edges=[F(0),F(1),F(-1),F(256),F(-256),pow2(26),-pow2(26)]
    edges.extend(pow2(i) for i in (-56,-64,-450,450,-451,451))
    edges.extend((1+pow2(-52),2-pow2(-52),1-pow2(-53),pow2(-1022),pow2(-1074)))
    for a,b in itertools.product(edges,repeat=2):yield bits64(a),bits64(b)
    for _ in range(2000):
        exps=[next(rng)%801+623 for _ in range(2)]
        mans=[next(rng)%2**52 for _ in range(2)]
        signs=[next(rng)%2 for _ in range(2)]
        yield tuple('%016x'%((s<<63)|(e<<52)|m) for s,e,m in zip(signs,exps,mans))
def gaps(rng):
    for g in [F(0),pow2(-120),pow2(-113),pow2(-53),pow2(-20)]:
        yield bits64(g)
    gs=('1e-9 1e-4 0.1 0.35 0.5 0.6931471805599452 0.6931471805599453 '
        '0.6931471805599454 0.6931471805599455 0.7 1 1.3862943611198906 2 5 10 50 100 '
        '704 708 708.3964185322641 708.5 708.7421875 708.74609375 708.75 709 709.782712893384 '
        '712 720 744 745.1332191019412 752 768 1024 65535.99999999999 65536 100000 1000000 89999999 95000000')
    for s in gs.split():yield bits64(rne(F(s)))
    for _ in range(100):yield bits64(rne((next(rng)%10000000)*rne(F(1,10000))))
def products(lines,rng):
    tally=Counter()
    for line,pair in zip(lines,sched(rng),strict=True):
        tag,ok,*w=line.split()
        require((tag,ok)==('PROD','1') and tuple(w[:2])==pair,'product schedule')
        a,b,p,e,bnd=map(exact,w)
        exact_product=a*b
        require(rne(exact_product)==p,'product RNE')
        z=not a or not b
        safe=all(pow2(-450)<=abs(v)<=pow2(450) for v in (a,b))
        error=abs(exact_product-p-e)
        require(0<=error<=bnd,'product bound')
        if z or safe:
            require(error==bnd==0,'exact product split')
            tally['zero_input' if z else 'safe_nonzero']+=1
        else:
            require(e==0 and bnd>0,'fallback budget')
            tally['outside_band']+=1
            tally['outside_nonzero_residual']+=int(error!=0)
        tally['nonzero_product_rounded_to_zero']+=int(not p and bool(exact_product))
        tally['nonzero_correction']+=int(bool(e))
        tally['total']+=1
    return dict(tally)

# ln(t) = 2 sum(z^(2j+1)/(2j+1)), z=(t-1)/(t+1), 1<=t<=2.
# Each positive term is rounded down and up to integer units 2^-240.
# Bound the remaining tail by its first term divided by (1-z^2).
S=1<<240
N=76
def ceil(a,b):return -(-a//b)
def log12(t):
    require(1<=t<=2,'log range')
    z=F(t-1,t+1)
    a,b=z.numerator,z.denominator
    if not a:return 0,0
    a2,b2=a*a,b*b
    num,den=2*a*S,b
    lo=hi=0
    for j in range(N):
        q,r=divmod(num,den*(2*j+1))
        lo+=q;hi+=q+int(bool(r))
        num*=a2;den*=b2
    hi+=ceil(num*b2,den*(2*N+1)*(b2-a2))
    return lo,hi
LN=log12(F(2))
def logtest(m,e,g):
    j=flrlog(m);k=e+j
    lo,hi=log12(m*pow2(-j))
    scale=g*S
    require(scale.denominator==1,'gap in scale')
    a,b=sorted((k*LN[0],k*LN[1]))
    return lo+a+int(scale),hi+b+int(scale)
def expcheck(g,l,el,u,eu):
    require(g>=0 and l>=0 and u>0,'exp signs')
    a,b=logtest(l,el,g) if l else (None,None)
    c,d=logtest(u,eu,g)
    require((b is None or b<=0) and c>=0,'EXP containment')
    return a,b,c,d
def exps(lines,rng,out):
    rs=[]
    for n,(line,expected) in enumerate(zip(lines,gaps(rng),strict=True)):
        tag,g,l,el,u,eu=line.split()
        require(tag=='EXP' and g==expected,'gap schedule')
        lo,hi=exact(l),exact(u)
        a,b,c,d=expcheck(exact(g),lo,int(el),hi,int(eu))
        rs.append(dict(index=n,gap_hex=g,lower_hex=l,lower_exp2=el,upper_hex=u,upper_exp2=eu,
            lower_log_plus_gap_min=a,lower_log_plus_gap_max=b,upper_log_plus_gap_min=c,upper_log_plus_gap_max=d,
            lower_is_zero=int(not lo)))
    savecsv(out/'exp-proof.csv',rs)
    A,B0,B1=map(exact,('3fe62e42f8000000','3e4be8e7bcd5e4f1','3e4be8e7bcd5e4f2'))
    require((A+B0)*S<LN[0]<=LN[1]<(A+B1)*S,'ln2 split')
    inv=rne(F('1.4426950408889627'))
    require(inv*(1+pow2(-53))*LN[1]<S,'inverse ln2 slack')
    return dict(total=len(rs),zero_lower=sum(r['lower_is_zero'] for r in rs),log_denominator=S,
                log_terms=N,ln2_bracket=LN,ln2_split_verified=True,normal_reciprocal_product_slack=True,
                max_gap=str(max(exact(r['gap_hex']) for r in rs)),
                upper_bounds_below_binary64_min_subnormal=sum(int(r['upper_exp2'])+flrlog(exact(r['upper_hex'])) < -1074 for r in rs))
def check_output(rows,pages,name,sha_out,ledger):
    """Parse saved summary words. Rebuild the small writer format under a zero-complement hypothesis."""
    h=len(rows);base=152+4*pages
    b=bytearray(base+512*h+16+44*h)
    struct.pack_into('<III',b,0,0x5637324f,1,int(all(r[0]!=3 for r in rows)))
    struct.pack_into('<II',b,80,pages,h)
    struct.pack_into('<'+'I'*pages,b,152,*([16]*pages))
    struct.pack_into('<4I',b,base+512*h,*[sum(r[0]==j for r in rows) for j in range(4)])
    for i,(code,z,bd,fmt,signed_z,vector_sha,tgt,in_sha) in enumerate(rows):
        require(len(bd)==5 and all(t>=0 for t in bd),'budget domain')
        require(code in (0,2,3),'CPU code')
        require(len(in_sha)==64,'input digest')
        require(rne(z,{'BF16':8,'FP32':24,'FP64':53}[fmt],-1022 if fmt=='FP64' else -126)==z,'delivery grid')
        v=bytes.fromhex(signed_z)[::-1]+bytes(504)
        d=sha(v)
        require(exact(signed_z)==z,'first coordinate')
        if vector_sha:require(d==vector_sha,'vector reconstruction')
        b[base+512*i:base+512*(i+1)]=v
        pos=base+512*h+16+44*i
        struct.pack_into('<I5d',b,pos,code,*map(float,bd))
        if code==3:
            require(not vector_sha and not z,'refusal payload')
        cost=sum(bd,F())
        # Necessary arithmetic condition alone. No inference that the budgets are valid.
        lhs=11*cost
        accepted=code!=3
        if accepted:require(lhs<=abs(z),'necessary budget check')
        delta=abs(z-tgt)
        ledger.append(dict(case=name,head=i,status=code,fmt=fmt,input_digest_reported=in_sha,
                           output_digest_reconstructed=sha_out,vector_digest_reconstructed=d if accepted else '',
                           vector_digest_seen=int(bool(vector_sha)),z0_word=signed_z if accepted else '',
                           sum_five_exact=str(cost),eleven_times_cost_le_delivered_norm=int(lhs<=abs(z)) if accepted else '',
                           approx_axis_reference_only=str(tgt),within_tenth_of_approx=int(10*delta<=abs(tgt)) if accepted else '',
                           observed_native_inputs='HOLD',historical_proof='HOLD'))
    require(sha(b)==sha_out,'output reconstruction '+name)
    # Preserve a one-bit rejection over the reconstructed last coordinate of the first head.
    b[base+63*8]^=1
    require(sha(b)!=sha_out,'changed final coordinate')
def small(f,out):
    ledger=[]
    text=f['astra_20_cases_decisions.csv']
    tab=list(csv.DictReader(io.StringIO(text)))
    fmtcode=Counter()
    names=set()
    for name,it in itertools.groupby(tab,key=lambda r:r['case']):
        rs=list(it)
        require(name not in names,'duplicate case')
        names.add(name)
        rows=[]
        for i,r in enumerate(rs):
            require(all(v[k]==r[k] for k in ('input_sha256','output_sha256','pages','fmt','case','n') for v in rs),'per-case metadata')
            code=int(r['status']);fmt=r['fmt']
            require(int(r['head'])==i and (r['ok']=='True')==(code!=3),'head identification')
            require(bool(r['hex0'])==bool(r['z0'])==bool(r['vector_sha256'])==(code!=3),'returned cells')
            fmtcode[(fmt,code)]+=1
            z=sent(r['z0']) if code!=3 else F(0)
            zbits=struct.pack('>d',float.fromhex(r['hex0'] or '0x0p0')).hex()
            bd=[sent(r['b_'+k]) for k in ('repr','weight','prog','arith','output')]
            rows.append((code,z,bd,fmt,zbits,r['vector_sha256'],sent(r['target0_approx']),r['input_sha256']))
        check_output(rows,int(rs[0]['pages']),name,rs[0]['output_sha256'],ledger)
    require(len(names)==20 and len(tab)==41,'wide dimensions')
    shorts=f['astra_short_replay_b5_O3.jsonl'].splitlines()
    require(len(shorts)==4,'short dimension')
    for ln in shorts:
        r=json.loads(ln);code=r['code'];z=sent(r['z0'])
        require(r['ok'] and code!=3,'short status')
        bd=list(map(sent,r['budget']))
        fmtcode[('unspecified_as_F64_payload',code)]+=1
        check_output([(code,z,bd,'FP64',bits64(z),None,sent(r['expected_approx']),r['input_sha256'])],
                     r['P'],'short_'+r['case']+'_'+str(r['T']),r['output_sha256'],ledger)
    require(len(ledger)==45 and sum(x['status']==3 for x in ledger)==1,'small rows')
    require(sum(x['vector_digest_seen'] for x in ledger)==40,'wide vector digests')
    savecsv(out/'small-records.csv',ledger)
    return dict(cases=len(names)+len(shorts),heads=len(ledger),output_digests_matched=24,
                stored_vector_digests_matched=sum(x['vector_digest_seen'] for x in ledger),
                format_and_code={str(k):v for k,v in sorted(fmtcode.items())},
                delivered=sum(x['status']!=3 for x in ledger),
                refused=sum(x['status']==3 for x in ledger),
                necessary_budget_condition=sum(x['eleven_times_cost_le_delivered_norm']==1 for x in ledger),
                axis_within_tenth_of_approx_only=sum(x['within_tenth_of_approx']==1 for x in ledger),
                changed_last_coordinates_rejected=24,
                limitation='CLI bytes reconstructed under positive-zero off-axis hypothesis. No native input, nominal, weight, or custody proof. Short outputs use the adapter binary64 payload, requested format unknown.')
def rnd_down(a):
    r=rne(a)
    return adjacent(r,-1) if r>a else r
def modeled_norm(count):
    # Reconstruct only the pinned lower-norm expression for equal minimum-subnormal coordinates.
    # Scaling by 2^537 twice maps 2^-1074 exactly to 1.
    sq=F(0)
    for _ in range(count):sq=rnd_down(sq+adjacent(F(1),-1))
    e=flrlog(sq)
    e2=e-e%2
    v=sq*pow2(-e2)
    r=rne(1+v)/2
    for _ in range(8):r=rne(r+rne(v/r))/2
    r*=pow2(e2//2)
    # In the pinned helper, integer division in the normalization shift truncates toward zero.
    shift=int(F(e,2))
    a=sq*pow2(-2*shift)
    for _ in range(4):
        scaled=r*pow2(-shift)
        if adjacent(rne(scaled*scaled),1)<=a:break
        r=adjacent(r,-1)
    require(r*r<=sq<=count,'pre-restore bound')
    u=pow2(-1074)
    unscaled=rne(rne(r*pow2(-537))*pow2(-537))
    final=max(u,unscaled)
    require(final/u==max(1,round(r)),'last scale')
    return dict(support=count,sq_lo=bits64(sq),pre_restore=bits64(r),
                lower_word=bits64(final),down_directed_word=bits64(max(u,rnd_down(r*u))),
                emitted_units=int(final/u),exact_squared_units=count,
                false_lower=int(final*final>count*u*u))
def controls(engine,out):
    lines=engine.splitlines()
    for j,t in [(376,'double lo = (n_s_lo * r1) * r2;'),(394,'if (exp2 < -134) return 0.0;'),
                (412,'if (q == 0ULL) return 0.0;'),(1112,'const double lhs = mul_up_nonneg_b5(11.0, E_total);'),
                (1636,'} else if (tot_e >= -1075LL) {'),(1645,'p_mag = 0.0;')]:
        require(lines[j-1].strip()==t,'reviewed source context')
    norm=[modeled_norm(n) for n in range(1,65)]
    savecsv(out/'norm-controls.csv',norm)
    require(norm[2]['emitted_units']==2 and norm[2]['false_lower']==1,'subnormal norm')
    require(all(exact(rec['down_directed_word'])**2<=rec['support']*pow2(-2148) for rec in norm),'directed lower')
    # Exhaust the only possible 11E cases here. For E>=one minsub, even one unit gives lhs>=12 minsubs.
    require(max(t['emitted_units'] for t in norm)==8,'support upper')
    gate=adjacent(rne(11*pow2(-1074)),1)
    require(gate==12*pow2(-1074),'unit E gate')
    # Two equal-logit fixtures, BF16 inputs and one exact unity signal in a second component.
    # All 256 first coordinates are one, first count second coordinates are -2^-133, all others zero.
    zeros=[]
    for count in (64,128,129):
        tiny=-count*pow2(-141)
        z=rne(tiny,8,-126)
        expected='8000' if not z else '8001'
        # Negative nonzero underflow is explicitly returned as +0 by both early and tie branches.
        if flrlog(-tiny)<-134:branch='394';actual='0000'
        elif round(-tiny*pow2(133))==0:branch='412';actual='0000'
        else:branch='417';actual='8001'
        require((z==0)==(count<=128),'BF16 underflow')
        zeros.append(dict(negative_entries=count,nominal_second_word=bits64(tiny),sign_preserving_BF16=expected,
                          source_branch_BF16=actual,source_line=branch,word_mismatch=expected!=actual))
    require(sum(x['false_lower'] for x in norm)==28,'norm profile')
    require(sum(x['word_mismatch'] for x in zeros)==2,'zero signs')
    # Positive product 1.5 * 1.5 with external power of two -1076, conservative zero fallback.
    u=pow2(-1074);product=F(9,4)*pow2(-1076)
    require(product/u==F(9,16) and rne(product)==u and 0<product<u,'charged underflow')
    # Test the criterion with a nominal-boundary tie and an entirely dyadic, strict nominal pass.
    examples=[]
    for h,ep in ((F(259,256),F(259,256*11)),(F(275,256),F(199,2048))):
        t=h-ep;z=rne(h,8,-126);out_charge=abs(z-h);total=ep+out_charge
        require(11*ep<=h and 11*total>z and 10*abs(z-t)>t,'nominal-only gate counterexample')
        examples.append(dict(nominal=str(h),target=str(t),pre_radius=str(ep),delivered=str(z),
                             minimum_output_charge=str(out_charge),actual_relative=str(abs(z-t)/t),
                             nominal_only_pass=True,charged_gate_pass=False))
    require(examples[0]['actual_relative']=='27/259','nominal control ratio')
    # Small exact positive and deliberate failure controls for both independent readers.
    require(rne(F(1))==1 and 11*F(1,16)<=1,'positive gate control')
    fails=0
    for l,uhi in [(F(3,2),F(2)),(F(1,2),F(3,4))]:
        try:expcheck(F(0),l,0,uhi,0)
        except ValueError as e:
            require(str(e)=='EXP containment','wrong negative gate');fails+=1
    require(fails==2,'exp negatives')
    return dict(scope='Synthetic predictions conditional on source and binary64 round-to-nearest, ties to even. No native result.',
                norm_controls=len(norm),norm_false_lower=sum(x['false_lower'] for x in norm),
                norm_example=norm[2],norm_positive_E_gate_passes=0,norm_directional_lower_valid=64,
                bf16_signed_underflow=zeros,scaled_product_in_min_subnormals=dict(exact='9/16',direct_rne=1,source=0,charge=1),
                nominal_gate_controls=examples,negative_exp_rejections=fails)
def bracket_exp_minus_two():
    # After the n=80 term of sum 2^n/n!, the later ratios are at most 2/82.
    q=sum((F(2**i,math.factorial(i)) for i in range(81)),F(0))
    tail=F(2**81,math.factorial(81))/(1-F(2,82))
    return F(S//(q+tail),S),F(-(-S//q),S)
def floorroot(x):
    return F(math.isqrt((x*S*S)//1),S)
def ceilroot(x):
    a=floorroot(x)
    return a if a*a==x else a+F(1,S)
def pairnum(p):
    t=10**26
    return [str(p[0]*t//1),str(-(-p[1]*t//1))]
def omission(line):
    fields=line.split()
    require(fields[0]=='DISK_C2_SKIP','disk marker')
    kv=dict(k.split('=') for k in fields[1:])
    require([int(kv[k]) for k in ('ok_skip','ok_full','total_pages','pages_skipped','pages_decoded','bytes_avoided')]==[1,1,8,6,2,98304],'disk counts')
    l,h=bracket_exp_minus_two()
    def terms(t):
        return 256*t**2,128*sum(t**i for i in range(14,20)),4*t**6
    c0,n0,r0=terms(l);c1,n1,r1=terms(h)
    z0=4+c0+n0+r0; z1=4+c1+n1+r1
    # The sink, retained cold, omitted cold, trailer contributions use logits 12, 8,
    # minus 16 through minus 26 and 0. Compare ideal omission of pages 0..5 only.
    a0=(4+c0+n0/2)**2+4+((c0-n1)/4)**2
    a1=(4+c1+n1/2)**2+4+((c1-n0)/4)**2
    require(n1<c0,'third coordinate')
    abs_bound=(floorroot(F(5,16)*(n0/z1)**2),ceilroot(F(5,16)*(n1/z0)**2))
    rel_bound=(floorroot(F(5,16)*n0*n0/a1),ceilroot(F(5,16)*n1*n1/a0))
    # Any other subset of six omitted pages includes at least one retained-score page.
    # Its first-coordinate loss alone is at least half of C.
    other_abs=c0/(2*z1)
    other_rel=c0/(2*ceilroot(a1))
    cost=F(kv['b_prog_hi'])
    require(abs_bound[1]<cost-F(5,10**18) and rel_bound[1]<F(1,10),'ideal error')
    require(other_abs>F(1,10) and other_rel>F(1,10),'other masks')
    return dict(reported=kv,scope='Ideal mathematical full vector vs exact omission over all 28 six-page choices. Actual page IDs and delivered vectors missing.',
                decimal_denominator=10**26,ideal_absolute_pages_0_to_5=pairnum(abs_bound),
                ideal_relative_pages_0_to_5=pairnum(rel_bound),other_27_strictly_over_tenth=True,
                relative_any_other_lower_numerator=other_rel*10**26//1,
                reported_comparison='Rounded skip-vs-full output statistic, distinct from exact omitted contribution.',
                ideal_within_reported_progressive_charge=True)
def main(z,out):
    os.umask(0o077)
    f=files(z)
    out.mkdir(mode=0o700,exist_ok=False)
    u=f['unit_O3.txt'].splitlines()
    require(len(u)==2469,'unit lines')
    rng=mt64(2026122705)
    report=dict(build5_sha256=BUILD,member_pins=PINS,scope='Independent offline CPU arithmetic checks of synthetic records. No producer execution. Real V72 HOLD.',
        unit_seed=2026122705,products=products(u[:2324],rng),exponentials=exps(u[2324:-1],rng,out),omission=omission(u[-1]),
        cli=small(f,out),controls=controls(f['feature_e_build5_engine.hpp'],out))
    report['table_sha256']={p.name:sha(p.read_bytes()) for p in sorted(out.iterdir())}
    savejson(out/'math-review.json',report)
    print('CPU arithmetic checks complete, including flagged source-only controls.',
          sha((out/'math-review.json').read_bytes()))
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: python3 -IBS check.py B5_ZIP NEW_DIRECTORY')
    main(Path(sys.argv[1]),Path(sys.argv[2]))
