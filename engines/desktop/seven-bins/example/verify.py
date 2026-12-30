"""Independently check an actual Lantern E request. Only Python standard library.
The JSON contains physical rows and the proposed vector. No solver code or results
are needed. We use the negative exponent directly without reflecting the bins.
"""
import hashlib,json,math
from pathlib import Path
PIN="5e930e74c1c34eb876d108164b8d97af93993fa7782874e4608b5d0b3e6f5412"
KEY="fc5864b1b3a2d5befa1b684cacecfb0c563c1fcbb0eae4440e9ba28c4479dbef"
def require(v,err):
    if not v:raise ArithmeticError(err)
def units(w):
    require(type(w) is int and 0<=w<=65535 and (w&32767)<=16256,"BF16 domain")
    exponent=(w>>7)&255
    magnitude=(w&127) if not exponent else ((w&127)+128)<<(exponent-1)
    return -magnitude if w>>15 else magnitude
def square(a,b):
    return (0 if a<=0<=b else min(a*a,b*b),max(a*a,b*b))
def verify():
    data=Path(__file__).with_name("woven40-96.json").read_bytes()
    require(hashlib.sha256(data).hexdigest()==PIN,"example pin")
    record=json.loads(data)
    T,rows=record["tick"],record["rows"]
    key=hashlib.sha256(json.dumps([T,sorted(rows)],separators=(",",":")).encode("ascii")).hexdigest()
    require(T==-130739 and key==KEY,"physical identity")
    code=record["proposal"]
    require(len(code)==256,"dimension")
    words=[int(code[j:j+4],16) for j in range(0,256,4)]
    Z=list(map(units,words))
    # All candidate coordinates are small subnormals or zero. Adjacent spacing is one.
    require(max(map(abs,Z))<=2,"unit spacing")
    # For negative x in (-1,0], Taylor polynomials of degrees 49 and 48
    # bracket exp(x). Use the common denominator K = 49! * (2^149)^49.
    Q=1<<149
    K=math.factorial(49)*Q**49
    weights=[]
    for j in range(7):
        u=T*j
        require(-Q<u<=0,"alternating terms")
        hi=sum((math.factorial(49)//math.factorial(h))*Q**(49-h)*u**h for h in range(49))
        lo=hi+u**49
        require(0<lo<=hi<=K,"power order")
        weights.append((lo,hi))
    # Accumulate directly from the physical rows, including counts.
    D0=D1=n=0
    N0=[0]*64
    N1=[0]*64
    for a,j,row,c in rows:
        require(-144<=a<=0 and 0<=j<=6 and len(row)==64 and 0<c<=65536,"row")
        n+=c
        w=c<<(a+144)
        u,v=weights[j]
        lo,hi=w*u,w*v
        D0+=lo
        D1+=hi
        for r,word in enumerate(row):
            x=units(word)
            N0[r]+=x*(lo if x>=0 else hi)
            N1[r]+=x*(hi if x>=0 else lo)
    require(0<D0<=D1 and 1<=n<=65536,"valid stream")
    target_lo=target_hi=error_lo=error_hi=0
    for x,y,z in zip(N0,N1,Z,strict=True):
        a,b=x-max(z*D0,z*D1),y-min(z*D0,z*D1)
        require(-D0<2*a<=2*b<D0,"not strictly nearest")
        l,h=square(a,b)
        error_lo+=l
        error_hi+=h
        l,h=square(x,y)
        target_lo+=l
        target_hi+=h
    require(0<100*error_hi<target_lo,"strict 10% test")
    # Compare the error ratio directly by squaring two positive rational cutoffs.
    # Relative error < 1/10 - 2^-5187 and > 1/10 - 2^-5186.
    d=1<<5187
    require(100*d*d*error_hi<(d-10)**2*target_lo,"lower gap")
    d=1<<5186
    require(100*d*d*error_lo>(d-10)**2*target_hi,"upper gap")
    return dict(status="PASS",method="alternating Taylor 49/48, signed physical rows and squared integer comparisons",
        terms_denominator="49! * 2^(149*49)",request=key,physical_rows=len(rows),tokens=n,tick=T,
        all_64_strictly_nearest=True,relative_error_gap="2^-5187 < 1/10 - eta < 2^-5186")
if __name__=="__main__":print(json.dumps(verify(),sort_keys=True,indent=2))
