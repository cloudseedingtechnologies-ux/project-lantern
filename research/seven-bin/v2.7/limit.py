"""Two valid requests that separate exact feasibility inside the same Q184 cell.
Additional challenge outside all score tables. Print the evidence as JSON.
"""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bounded import *
from finish import finish
from ref import full
from checks import projective
from prior import panel
def pow2(k):
    w=1<<k if k<8 else 128*(k-6)
    need(decode(w)==1<<k,'word')
    return w
def rows(K):
    a=[]
    def group(j,b,w):
        for word,count in [(10,1),(w,1),(0,9)]:
            a.append((j,b,[0]*63+[word],count))
    group(0,1,pow2(56))
    for i in range(K.bit_length()):
        if K>>i&1:group(min(0,i-144),0,32768+pow2(max(0,i-144)))
    return a
def witness():
    f=Front();trip=f.trip(A);l,c,h=refine(A,368)
    k=l>>168
    need(k<<168<l<h<(k+1)<<168,'true floor')
    lo=k>>16;hi=lo+1
    need(lo<<16<k<k+1<hi<<16,'inside')
    res=[]
    for K in [k,k+1]:
        r=rows(K);bank,d,n=data(r,A)
        v=surface(d,n,A,trip)
        w,ok,info=finish(d,n,A,trip,v)
        z,feasible,p=full.solve(r,A)
        _,a,s,b,_=check(d,n,A,trip)
        _,bpass,_=projective.audit(bank,A,trip)
        need(v[0]==w==z==tuple([0]*63+[1]) and ok==feasible==(K==k),'decision')
        need(v[2] is s is None and not a and not bpass,'hold')
        # Verify 11N-10D=11(2^200 X-K), using integer bank, subnormal units.
        need([11*x-10*y for x,y in zip(n[-1],d)]==[-11*K,11<<200]+[0]*5,'identity')
        res.append(dict(K=K,rows=sum(t[3] for t in r),key=hashlib.sha256(panel.canonical(A,r)).hexdigest(),
             fixed='hold',word63=w[63],complete=ok,adaptive_bits=info[0],referee_bits=p))
    return dict(floor184=lo,floor200=k,lo368=l,hi368=h,witnesses=res)
if __name__=='__main__':print(json.dumps(witness(),indent=2))
