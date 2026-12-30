"""Extra matched-row experiment AFTER the score. Validated against stored references."""
import sys,math,csv,lzma,json,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture211 import *
import limbs as q
from collections import Counter
from functools import lru_cache
@lru_cache(None)
def test(t):
    W=[];m=q.Meter();coeff=q.table(m);F=math.factorial(52)
    for j in range(13):
        a,b,c=q.weight(j,t,coeff,m);raw=a+(b<<1950)+(c<<3900)
        y=1<<5616
        for i in range(51,-1,-1):
            y=(F//math.factorial(i)<<5616)+((y*j*t)>>149)
        require(y==raw,'carry')
        W.append(y)
    return W
def poly(d,n,w):
    f=[0]*13
    for a,h in zip(n,w):
        z=p.unit(h if h<32768 else 32768-h)
        u=[x-z*b for x,b in zip(a,d)]
        for i in range(7):
            for j in range(7):f[i+j]+=a[i]*a[j]-100*u[i]*u[j]
    return f
def audit(bank,t,img):
    log=Log();p.divmod=log
    try:w,v,b,m,k,f,r=q.choose(bank,t,img)
    finally:del p.divmod
    require(len(log.events)==64,'count')
    if m:
        W=test(abs(t))
        a=bank if t>0 else bank[::-1]
        require(f==poly([d[0]for d in a],list(zip(*(d[1:]for d in a))),w),'poly')
        y=sum(x*h for x,h in zip(f,W))
        require(y==r[0]+(r[1]<<1950)+(r[2]<<3900),'dot')
        s='YES' if y>=1<<602 or not any(f) else 'NO' if y<-(1<<602) else 'HOLD'
        require(v==(s if b else 'HOLD'),'sign')
    return [v,b,pack(w),*log.record()[:3],k,m.adds if m else '',m.prods if m else '',m.bits if m else '']
def go(out):
    img=roms()['wide'];summary=Counter();follow=Counter();peaks=[0]*3
    for t in (1,2**34,2**38-1,2**38):test(t)
    with lzma.open(base/'evidence/input.jsonl.xz','rt')as calls,lzma.open(base/'evidence/details.csv.xz','rt')as det,out.open('x')as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('id family previous truth post nearest word_hex divs num_bits den_bits flips adds products bits'.split())
        for line,v in zip(calls,(x for x in csv.DictReader(det)if x['arm']=='Tangent'),strict=True):
            key,h,fam,label,t,r,*_=json.loads(line)
            require(key==v['key'],'bind')
            bank,d,n=data(r,t)
            a=audit(bank,t,img)
            u,b,w=a[:3];y=int(v['feasible'])
            require((not b or w==v['reference'])and(u=='HOLD'or b and y==(u=='YES')),'proof')
            writer.writerow([key,fam,v['decision'],y,*a])
            summary[v['decision'],u]+=1
            if u=='HOLD':follow[fam,b,y]+=1
            if a[-1]:peaks=list(map(max,peaks,a[-3:]))
    print(summary,follow,peaks)
if __name__=='__main__':go(Path(sys.argv[1]))
