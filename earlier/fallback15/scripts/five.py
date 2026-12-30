"""Standalone arithmetic for five pre-scaled BF16 RKV1 files. Integer enclosures only."""
from functools import lru_cache
from fractions import Fraction as F
from pathlib import Path
import struct
from sealed import need, sha

S=1<<133                         # exact BF16 integer units
HEADER=struct.Struct('<4s7I')
V64=struct.Struct('<64H')

def asint(w):
    e=(w>>7)&255
    if e==255: return None
    u=((w&127)+(128 if e else 0)) << max(e-1,0)
    return -u if w&32768 else u

BF=tuple(asint(i) for i in range(65536))

def convert(raw):
    x=[BF[w] for w in raw]
    need(None not in x,'nonfinite BF16')
    return x

def ceildiv(n,d): return -(-n//d)

@lru_cache(maxsize=8192)
def expbox(d,p):
    """Enclose 2**p exp(-d/2**266). Both endpoints are integers."""
    need(d>=0 and p>=32,'range')
    if not d:return 1<<p,1<<p
    if d>=p<<266:return 0,1        # e > 2
    k=max(0,d.bit_length()-266+4) # x = d/2**(266+k) < 1/16
    w=p+32; W=1<<w
    a,b=d<<w,1<<(266+k)
    xl,xu=a//b,ceildiv(a,b)
    need(0<=xl<=xu<=W>>4,'reduction')
    tl=tu=lo=hi=W
    # For x>=0, partial sum through an odd term bounds exp(-x) from
    # below. The preceding even partial sum bounds it from above.
    for i in range(1,w+2):
        tl=(tl*xl)//(W*i)
        tu=ceildiv(tu*xu,W*i)
        if i&1:
            upper=hi
            lo-=tu; hi-=tl
            if tu<=1:
                hi=upper
                break
        else:
            lo+=tl; hi+=tu
    else: raise ArithmeticError('Taylor enclosure incomplete')
    lo=max(lo,0);hi=min(hi,W)
    need(lo<=hi,'Taylor bounds')
    for _ in range(k):
        lo=(lo*lo)>>w
        hi=ceildiv(hi*hi,W)
    return lo>>32,ceildiv(hi,1<<32)

def validate(m,data):
    need(len(data)==m['bytes'] and sha(data)==m['sha256'],'capture digest')
    t,q,g=m['T'],m['H_q'],m['H_kv']
    need(HEADER.unpack_from(data)==(b'RKV1',t,q,g,64,m['layer_idx'],4,m['cold_pages']),'RKV1 header')
    need(t==4+128*m['cold_pages'] and q>=g>0 and q%g==0 and
         len(data)==32+128*(q+2*g*t),'RKV1 geometry')

def collect(folder,selected):
    held={};issues={}
    for n,m in selected.items():
        path=folder/n
        if path.is_symlink(): issues[n]='SYMLINK'
        elif not path.is_file(): issues[n]='MISSING'
        elif path.stat().st_size!=m['bytes']: issues[n]='LENGTH'
        else:
            data=path.read_bytes()
            if sha(data)!=m['sha256']: issues[n]='SHA256'
            else:
                try: validate(m,data)
                except ValueError: issues[n]='HEADER'
                else: held[n]=data
    return held,issues

def split(data,m,h):
    t,q,g=m['T'],m['H_q'],m['H_kv']
    need(0<=h<q,'query range')
    kv=h//(q//g)
    src=memoryview(data)
    a=32+128*h; start=32+128*(q+t*kv); span=t*128
    return kv,src[a:a+128],src[start:start+span],src[start+g*span:start+(g+1)*span]

class Envelope(list):
    """Closed rational box plus a separate strict sign witness when available."""
    def __init__(self,bounds,witness=None):
        super().__init__(bounds)
        self.witness=witness

def enclose(q,k,v,p):
    query=convert(V64.unpack(q))
    scores=[]
    for words in V64.iter_unpack(k):
        key=convert(words)
        scores.append(sum(x*y for x,y in zip(query,key)))
    need(scores and len(scores)*128==len(v),'token alignment')
    peak=max(scores)
    L=[0]*64; U=[0]*64; dl=du=0
    mn=[1<<264]*64; mx=[-(1<<264)]*64
    for score,words in zip(scores,V64.iter_unpack(v),strict=True):
        low,high=expbox(peak-score,p)
        dl+=low; du+=high
        for i,x in enumerate(convert(words)):
            if x<mn[i]:mn[i]=x
            if x>mx[i]:mx[i]=x
            if x>=0: L[i]+=low*x; U[i]+=high*x
            else: L[i]+=high*x; U[i]+=low*x
    need(du>=dl>=1<<p and all(a<=b for a,b in zip(L,U)),'unnormalized order')
    # The exact normalized weights are strictly positive and sum to one.
    # Intersect with the coordinate hull. A constant column is exact. A
    # one-sided, nonzero column has strict sign even when an interval hits 0.
    bounds=[]; witness=None
    for i,(a,b) in enumerate(zip(L,U)):
        lo=max(F(a,S*(du if a>=0 else dl)),F(mn[i],S))
        hi=min(F(b,S*(dl if b>=0 else du)),F(mx[i],S))
        need(lo<=hi,'empty hull intersection')
        bounds.append((lo,hi))
        if witness is None and (0<=mn[i]<=mx[i] and mx[i]>0 or mn[i]<=mx[i]<=0 and mn[i]<0):
            witness=dict(coordinate=i,minimum=str(F(mn[i],S)),maximum=str(F(mx[i],S)))
    return Envelope(bounds,witness)

def square_box(lo,hi):
    need(lo<=hi,'interval order')
    l,h=lo*lo,hi*hi
    return (0 if lo<=0<=hi else min(l,h)),max(l,h)

def norm2(box,base):
    terms=[square_box(a-x,b-x) for (a,b),x in zip(box,base,strict=True)]
    need(len(terms)==64,'vector dimension')
    return sum(t[0] for t in terms),sum(t[1] for t in terms)

def judge(left,right,coefficient=1):
    if coefficient*left[1]<=right[0]:return 'PASS'
    if coefficient*left[0]>right[1]:return 'FAIL'
    return 'HOLD'

def compare(box,h,z,terms):
    t=norm2(box,[0]*64)
    actual=norm2(box,z); nominal=norm2(box,h)
    wa,o=terms
    need(wa>=0 and o>=0,'terms')
    witness=getattr(box,'witness',None)
    nonzero_vs_z=witness is not None and not any(z)
    nonzero_vs_h=witness is not None and not any(h)
    return dict(relative_10_percent='FAIL' if nonzero_vs_z else judge(actual,t,100),
        aggregate_nominal_charge='FAIL' if nonzero_vs_h and not wa else judge(nominal,(wa**2,wa**2)),
        aggregate_final_charge='FAIL' if nonzero_vs_z and not (wa+o) else judge(actual,((wa+o)**2,(wa+o)**2)),
        strict_sign_witness=witness,
        squared_target=list(map(str,t)),squared_output_error=list(map(str,actual)),
        squared_nominal_error=list(map(str,nominal)))

def decode(words):
    need(len(words)==64,'word count')
    return [F(x) for x in struct.unpack('>64d',bytes.fromhex(''.join(words)))]

def adjudicate(data,m,r):
    h=r['head']
    need(r['file']==m['file'] and r['layer']==m['layer_idx'] and r['rkv_sha256']==m['sha256'] and
         r['fmt']=='BF16' and r['T']==m['T'] and r['delivered'] is True,'case binding')
    kv,q,k,v=split(data,m,h)
    z=decode(r['delivered_f64_hex'])
    nominal=decode(r['nominal_f64_hex'])
    b=r['cpu_b5_budget']
    terms=(F(b['b_weight_hi'])+F(b['b_arith_hi']),F(b['b_output_hi']))
    for p in (96,192,384):
        box=enclose(q,k,v,p)
        out=compare(box,nominal,z,terms)
        if 'HOLD' not in out.values():break
    return dict(file=m['file'],file_sha256=m['sha256'],layer=m['layer_idx'],query_head=h,
        kv_head=kv,scale=1,precision=p,query_sha256=sha(q),key_block_sha256=sha(k),value_block_sha256=sha(v),
        delivered_le_sha256=r['delivered_z64le_sha256'],enclosures=[[str(a),str(b)] for a,b in box],**out)

def evaluate(folder,selected,rows):
    # Fail closed before scoring any head on an incomplete, damaged or wrong set.
    held,issues=collect(folder,selected)
    if issues:return dict(state='HOLD',inputs_with_issues=issues,rows=[])
    results=[adjudicate(held[k[0]],selected[k[0]],r) for k,r in sorted(rows.items())]
    states={v[f] for v in results for f in ['relative_10_percent','aggregate_nominal_charge','aggregate_final_charge']}
    need(len(results)==15 and states<=set(['PASS','FAIL','HOLD']),'receipt')
    return dict(state='FAIL' if 'FAIL' in states else 'HOLD' if 'HOLD' in states else 'PASS',
                inputs_with_issues={},rows=results)
