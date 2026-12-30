"""Standalone check of paired physical rows. No generators, reader code, or witness polynomials."""
from pathlib import Path
from hashlib import sha256
from math import factorial
from collections import Counter
from functools import lru_cache
import gzip,lzma,json,sys
ROOT=Path(__file__).resolve().parent
PIN='26265880745405c40402ff4fca408ef2aeed285c52bd2451984d9dce147676ff'
S=1<<149
WORD='0001'+'0000'*63
def need(ok,why):
    if not ok:raise ArithmeticError(why)
def digest(record):
    return sha256(json.dumps(record,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def wire(rows):
    d=[0]*7
    vec=[[0]*7 for _ in range(64)]
    meta=[]
    for e,j,w,n in rows:
        need(type(e)==type(j)==type(n)==int and -144<=e<=0 and 0<=j<7 and 1<=n<=65536 and
             type(w)==list and len(w)==64,'row')
        m=n*2**(e+144);d[j]+=m;meta.append((e,j,n))
        for i,h in enumerate(w):
            need(type(h)==int and 0<=h<=65535,'word')
            neg,mag=divmod(h,32768)
            need(mag<=0x3f80,'range')
            if mag:
                expo,frac=divmod(mag,128)
                val=frac if not expo else (128+frac)*2**(expo-1)
                vec[i][j]+=(-m if neg else m)*val
    need(sum(x[2]for x in meta)==47264,'tokens')
    return meta,d,vec
@lru_cache(None)
def exp_weights(t,n):
    # D=(n+1)! * S**(n+1), sum through degree n, and twice the first omitted term.
    need(0<t<=1<<17 and 12*t<S and n>=0,'tick')
    D=factorial(n+1)*S**(n+1)
    low=[];delta=[]
    for j in range(7):
        x=t*j
        factor=D
        subtotal=0
        for r in range(n+1):
            if r:
                factor,rem=divmod(factor*x,r*S)
                need(not rem,'exact term')
            subtotal+=factor
        low.append(subtotal)
        delta.append(2*x**(n+1))
    return low,delta
def projection(coef,w):
    low,delta=w
    t=sum(c*x for c,x in zip(coef,low))
    return (t+sum(c*q for c,q in zip(coef,delta)if c<0),
            t+sum(c*q for c,q in zip(coef,delta)if c>0))
def square(x,y):
    need(x<=y,'bounds')
    return (0 if x<=0<=y else min(x*x,y*y), max(x*x,y*y))
def proof(t,d,N,n):
    weights=exp_weights(t,n)
    dm,dp=projection(d,weights)
    need(0<dm<=dp,'positive mass')
    U=V=W=J=0
    for i,coefficients in enumerate(N):
        a,b=projection(coefficients,weights)
        # The strict midpoint test proves the unique Euclidean minimizer.
        if i==0:near=(dp<2*a<=2*b<3*dm)
        else:near=(-dm<2*a<=2*b<dm)
        if not near:return None
        l,h=square(a,b)
        U+=l;V+=h
        if not i:a,b=a-dp,b-dm
        l,h=square(a,b)
        W+=l;J+=h
    need(0<U<=V and W<=J,'norm')
    if 100*J<U:
        label='YES';sign=-1;b=U-100*J
    elif 100*W>V:
        label='NO';sign=1;b=100*W-V
    else:return None
    # Test the squared threshold (1/10 + sign*2^-k)^2 by integer products.
    # A dyadic exponent is reported only when both strict endpoints are proved.
    def compare(k):
        q=1<<k
        rem=(q+10*sign)**2
        den=100*q*q
        return -1 if J*den<U*rem else 1 if W*den>V*rem else 0
    E=U.bit_length()-b.bit_length()+4
    need(E>10,'expected near threshold')
    for k in range(E-3,E+4):
        if compare(k)==-sign and compare(k+1)==sign:return label,k
    return label,None
def rows():
    h=sha256()
    with lzma.open(ROOT/'raw.jsonl.xz','rb')as f:
        for line in f:
            h.update(line)
            t,i,record=json.loads(line)
            need(i in (0,1) and type(t)==int and t>0,'case')
            yield t,i,record
    need(h.hexdigest()==PIN,'raw hash')
def audit():
    claims={}
    with gzip.open(ROOT/'paired.jsonl.gz','rb')as f:
        for line in f:
            row=json.loads(line)
            need(row['raw'] not in claims,'duplicate')
            claims[row['raw']]=row
    ranges={};raw_count=calls=0;comparison=Counter();observed=Counter();meta=None
    for t,i,R in rows():
        data,d,N=wire(R)
        if meta is None:meta=data
        need(data==meta,'weight schedule')
        raw_count+=1
        hit=proof(t,d,N,55)
        need(hit and hit[1],'undecided')
        bounds=next((n for n in range(56) if proof(t,d,N,n)==hit),None)
        need(bounds is not None,'first degree')
        answer,k=hit
        need(answer not in ranges.setdefault(t,{}),'duplicate witness')
        ranges[t][answer]=dict(exponent=k,first_certified_order=bounds)
        for sign in (1,-1):
            raw=R if sign==1 else [[e,6-j,w,n]for e,j,w,n in R]
            ref=claims.pop(digest(raw))
            b=[[d[j],*(v[j]for v in N)]for j in range(7)]
            if sign<0:b.reverse()
            need(ref['bank']==digest(b) and ref['T']==sign*t,'bank and tick')
            need(ref['nearest']==WORD and ref['status']==answer and ref['gap_exponent']==k,'norm and proposal')
            for label,(status,iv,rule,h) in ref['policies'].items():
                need(status in (answer,'HOLD'),'wrong delivered or excluded')
                comparison[label+'_'+status]+=1
                observed[label+'_'+iv]+=1
            calls+=1
    need(len(ranges)==27 and calls==108 and not claims and all(set(v)=={'YES','NO'}for v in ranges.values()),'inventory')
    return dict(status='PASS',positive_streams=raw_count,calls=calls,token_field_digest=digest(meta),
                raw_uncompressed_sha256=PIN,counts=comparison,intervals=observed,
                first_certified_order='First Taylor degree proving both the strict decision and the dyadic exponent with this enclosure only.',
                dyadic_gaps=[dict(T=t,**r)for t,r in sorted(ranges.items())])
if __name__=='__main__':print(json.dumps(audit(),sort_keys=True,indent=2))
