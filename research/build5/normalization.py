"""Read-only refinement of the 144 ambiguous center-mass diagnostics.
Usage: python3 -IBS normalization.py /path/to/Lantern-rc2-resume.1
Only reads two pinned ZIPs as data. No external dependencies or producer execution.
"""
import csv, hashlib, io, json, struct, sys, zipfile
from pathlib import Path
from collections import Counter
from fractions import Fraction as F
from math import isqrt
L=2**112
def need(c,msg):
    if not c:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def arc(folder,name,h):
    p=folder/'inputs'/name
    need(sha(p.read_bytes())==h,name)
    return zipfile.ZipFile(p)
def member(z,s):
    match=[p for p in z.namelist() if p.endswith('/'+s) or p==s]
    need(len(match)==1,s)
    return match[0]
def hexbytes(s):return bytes.fromhex(s.decode())
def doubles(b):return tuple(F(x[0]) for x in struct.iter_unpack('<d',b))
def bf(w):
    e=(w>>7)&255
    need(e<255,'finite')
    return ((-1)**(w>>15))*(((w&127)+128*(e!=0))<<max(0,e-1))
def log2(x):
    e=x.numerator.bit_length()-x.denominator.bit_length()
    return e-(x<F(2)**e)
def plus2(x,sqrt=False):
    # 397: nonnegative, round nearest to binary64 then advance by two words.
    if x==0:return F(0)
    e=log2(x)//(2 if sqrt else 1)
    need(-1022<e<1022,'normal arithmetic domain')
    unit=F(2)**(e-52)
    if sqrt:
        y=x/(unit*unit)
        k=isqrt(y.numerator//y.denominator)
        a=4*y-(2*k+1)**2
        sig=k+int(a>0 or (a==0 and k%2))
    else:sig=round(x/unit)
    if sig==2**53:sig=2**52;unit*=2
    return (sig+2)*unit
def arith(radius,c):
    state=plus2(radius**2)
    for _ in range(64-c):state=plus2(state)
    return plus2(state,True)
def weightcharge(peak,c):
    # Fine radius is unchanged by a one-unit rise of an exactly divided endpoint.
    # All V rows have precisely one nonzero coordinate of absolute magnitude 1.
    colnorm=arith(F(1),c)
    term={}
    for rad in (1,66):
        coeff=plus2(plus2(F(rad))/L)
        term[rad]=plus2(coeff*colnorm)
    state=F(0)
    for t in range(132):state=plus2(state+term[66 if t==peak else 1])
    return state
def data(block,c,bits):
    b=hexbytes(block[0].split()[3])
    raw=struct.unpack('<16960H',b)
    q=[(j,bf(w)) for j,w in enumerate(raw[:64]) if w&32767]
    scores=[sum(x*bf(raw[64*(t+1)+j]) for j,x in q) for t in range(132)]
    peak=scores.index(max(scores))
    need(scores.count(scores[peak])==1,'one maximum')
    gaps=[F(scores[peak]-s,1<<266) for s in scores]
    need(all(x==0 or (700<x<=65536 and (x==65536 or -((-x*L)//1)<2**128))for x in gaps),'Q112 safe gap')
    # In this domain the Q112 exponential is [L,L] at peak, [0,1] elsewhere.
    v=[bf(w)//(1<<133) for w in raw[133*64:]]
    need(all(bf(w)==v[j]*(1<<133)and abs(v[j])==int(j%64==c) for j,w in enumerate(raw[133*64:])), 'signed unit vectors')
    hdr=hexbytes(block[2].split()[4])
    mu=doubles(hdr[26:538]);lut=doubles(hdr[538:666])
    need(bits in (0,4),'level')
    if bits:
        pl=hexbytes(block[4].split()[4])
        narrow=[lut[sum(((pl[1024*k+j//8]>>(7-j%8))&1)<<(3-k) for k in range(4))] for j in range(128*64)]
        need(all(narrow[j]==x for j,x in enumerate(v[256:])),'exact 4-bit lookup')
    for j,x in enumerate(mu):
        col=v[256+j::64]
        need(x*128==sum(col) and (bits or all(y==x for y in col)),'exact progressive V')
    a=v[c::64];sign=a[peak]
    kind=sign*a[(peak+1)%132]
    need(all(v==sign*(1 if t==peak else kind) for t,v in enumerate(a)),'two classes')
    basis=sum((doubles(hexbytes(t.split()[4])) for t in block[-3:]),())
    need(len(basis)==192 and all(x==int(i==peak)for i,x in enumerate(basis)),'basis')
    return peak,kind,sign,sha(b)
def profiles(kind):
    rows=[]
    for early in (0,1):
        # Lower endpoint floor(L^2/(L+131)) = L-131, upper L+early.
        lo=L*L//(L+131);hi=L+early
        ct=(lo+hi)//2
        need((lo,ct,max(hi-ct,ct-lo))==(L-131,L-66+early,66),'peak')
        for k in range(132):
            # k nonmaxima with [0,2] center 1, remainder [0,1] center 0.
            mass=ct+k
            z=ct+kind*k
            need(abs(z-L)<2**58,'within binary64 rounding cell for 1')
            err=F(0) if z==L else F(1,2**(54 if z<L else 53))
            rows.append((early,k,mass-L,z-L,err))
    return rows
def main(root):
    z=arc(root,'Lantern-Evidence-Auditor-v1.3.0-rc1.zip','bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279')
    source=arc(root,'418_Lantern_W142_1_Carbon_V72_1_Repair_And_JointCentroid_Package.zip','cd449925d4bb3be646c48155cc1b705ad2bee3db1344d42a999b1d2784381ccc')
    capture=z.read(member(z,'evidence/capture.json'))
    for p in ('397','407'):
        path,=[n for n in source.namelist() if n.startswith(p+'_') and n.endswith('.hpp')]
        h=sha(source.read(path))
        need(h.encode() in capture or h.encode() in z.read(member(z,'input-verification.json')),p+' source')
    rows=list(csv.DictReader(io.StringIO(z.read(member(z,'results/rows.csv')).decode())))
    selected=[r for r in rows if r['fixture_evidence']=='PASS'and r['w_sum_all_orders']=='HOLD']
    need(len(selected)==144 and len({r['proof_id'] for r in selected})==144,'subset')
    ids={int(v['index']) for v in selected}
    checks={};counts=Counter();rates={};cases=[]
    with z.open(member(z,'evidence/raw.txt')) as stream:
        for i in range(618):
            block=[stream.readline() for j in range(19)]
            if i not in ids:continue
            selected_i=[r for r in selected if int(r['index'])==i]
            need(len(selected_i)==3,'formats')
            c=int(selected_i[0]['axis']);bits=int(selected_i[0]['final_bits'])
            p,kind,sig,digest=data(block,c,bits)
            if (p,c) not in rates:rates[p,c]=weightcharge(p,c)
            if (kind,c) not in checks:
                by_e={e:arith(e,c) for e in (F(0),F(1,2**54),F(1,2**53))}
                need(by_e[F(0)]==0 and 0<by_e[F(1,2**54)]<by_e[F(1,2**53)],'separated charges')
                admissible=[v for v in profiles(kind) if by_e[v[-1]]==by_e[F(1,2**54)]]
                masses=sorted({v[2] for v in admissible})
                need(masses==list(range(-66,0 if kind==1 else 67)),'attainability')
                need({v[2] for v in admissible if v[1]==0}=={-66,-65},'basis-conditioned')
                checks[kind,c]=by_e[F(1,2**54)]
            for j,r in enumerate(selected_i):
                b=block[9+2*j];t=b.split()
                need(t[:6]==[b'R',str(i).encode(),str(j).encode(),b'1',b'1',b'2'] and int(t[11])==bits and t[12]==b'0','row')
                need(r['mode']==('FP64','FP32','BF16')[j] and r['fallback']=='1' and r['route']=='tier1b' and r['raw_sha256']==sha(b) and r['stored_sha256']==digest,'identity')
                need(F(r['w_sum'])==F(L-66,L) and F(r['w_sum_upper'])==F(L+66,L),'envelope')
                budget=doubles(hexbytes(t[17]))
                need(budget[:5]==(0,rates[p,c],0,checks[kind,c],0),'budget')
                for col in t[19:21]:
                    need(doubles(hexbytes(col))==tuple(sig*int(j==c)for j in range(64)),'full vector')
                counts['equal_sign' if kind==1 else 'opposite_sign']+=1
            cases.append([i,p,c,kind,digest])
    need(counts=={'equal_sign':72,'opposite_sign':72},'split')
    return dict(scope='Conditional on archived 407 source arithmetic and recorded route. No native recapture. No change to frozen votes.',
        indexed_fixtures=len(cases),unique_tensors=len(set(a[-1] for a in cases)),requests=len(selected),count=counts,
        q112_mass_residual_integer_range_inclusive={'equal_sign':[-66,-1],'opposite_sign':[-66,66]},
        opposite_sign_unit_options_peak_early_and_nonmax_count=[[0,66],[1,65]],
        charge_and_vector_checks=144,excluded_unit_without_basis_sharing=72,unresolved_without_basis_sharing=72,
        if_same_center_choices_as_orthogonal_probes={'excluded_unit':144,'residual_Q112_units':[-66,-65]},
        if_uniform_source_order_per_call={'excluded_unit':144},
        all_324_center_diagnostic_without_basis_sharing={'nonunit':252,'undetermined':72},
        fixture_columns=['index','peak_token','axis','other_sign_relative_to_peak','stored_sha256'],fixtures=cases)
if __name__=='__main__':print(json.dumps(main(Path(sys.argv[1])),indent=2,sort_keys=True))
