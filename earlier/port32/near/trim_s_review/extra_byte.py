"""Standalone proof check for a possible extra Q480 byte. No packet code."""
from functools import cache
import json

A=1<<498
S=1<<480
SIG=470   # 132 signal bits plus F=338
N=192
peaks={}

def need(t,msg):
    if not t:raise ArithmeticError(msg)

def watch(x,key,bits):
    peak=x.bit_length()
    need(peak<=bits,key)
    peaks[key]=max(peak,peaks.get(key,0))
    return x

def mul(a,b):
    watch(a,'operand',511)
    watch(b,'operand',511)
    return watch(a*b,'product',1023)

def ceil(n,d):
    return -(-n//d)

@cache
def exponential(p):
    """Return closed outward integer bounds at scale 2^498, for exp(p/512)."""
    need(0<=p<=4096,'domain')
    if p==0:return A,A
    l=h=A
    for i in range(N,0,-1):
        l=A+mul(p,l)//(i<<9)
        h=A+ceil(mul(p,h),i<<9)
    # Positive Taylor tail strictly below 1 unit by the factorial test in main.
    return l,h+1

def independent(p):
    """Forward sum, scaled differently. Called at the two boundary spans."""
    lo=hi=l=h=1<<500
    for i in range(1,N+1):
        l=mul(l,p)//(i<<9)
        h=ceil(mul(h,p),i<<9)
        lo+=l
        hi+=h
    return lo,hi+1

def classify(w,l,h,shift):
    # True relative loss belongs to [1-w*2^shift/l,1-w*2^shift/h].
    lo=l-(w<<shift)
    hi=h-(w<<shift)
    need(0<=lo<=hi and 0<l<=h,'loss bound')
    left=watch((lo<<SIG)+lo,'comparison',1023)
    right=watch((hi<<SIG)+hi,'comparison',1023)
    if right<h:return True
    if left>=l:return False
    raise ArithmeticError('indecisive loss comparison')

def calc(q,inc):
    step=S
    for _ in range(q):
        step=mul(step,inc)>>480
    w=S
    last=0
    selected={}
    seen_unsafe=False
    for t in range(257):
        if t:w=mul(w,step)>>480
        p=q*t
        l,h=exponential(p)
        safe=classify(w,l,h,18)
        need(not (safe and seen_unsafe),'monotonicity')
        if safe:last=t
        else:seen_unsafe=True
        lo=watch((l-(w<<18))<<480,'scaled_loss',1023)//l
        hi=ceil(watch((h-(w<<18))<<480,'scaled_loss',1023),h)
        need(hi<=max(0,2*p-1),'elementary proof')
        need(hi-lo<2,'loss interval width')
        selected[t]=(w,safe,[lo,hi])
    record={}
    for t in sorted({last,min(256,last+1),256}):
        w,safe,box=selected[t]
        l,h=independent(q*t)
        need(classify(w,l,h,20)==safe,'second direction')
        record[t]=dict(loss_in_units_of_2_neg_480=box,safe=safe)
    return dict(q_abs=q,guaranteed_span=last,samples=record)

def main():
    # e^8 < 2^12, 193! >= 2^1104. Both offline series have <1 unit of tail.
    power=sum(j.bit_length()-1 for j in range(1,N+2))
    need(power==1104 and power>500+12+3*(N+1),'Taylor remainder')
    l,h=exponential(1)
    inc=l>>18
    need(inc==(h>>18),'original floor')
    records=[calc(q,inc) for q in range(1,17)]
    return dict(status="PASS",positive_queries=16,spans_each=257,pairs_checked=16*257,
                scale=498,independent_scale=500,order=N,series_denominator_lower_power=power,
                increment=inc,widths=peaks,rows=records)

if __name__=="__main__":print(json.dumps(main(),sort_keys=True,indent=2))
