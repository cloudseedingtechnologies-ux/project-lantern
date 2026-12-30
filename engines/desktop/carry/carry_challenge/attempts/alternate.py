exec(open('fit.py').read().split("if __name__=='__main__'")[0])

def fit_ring(ceiling,target,bits,verbose=False,mode=0,lower=None):
 width=len(ceiling)
 residual=target
 current=[0]*width
 steps=[]
 if lower is None:lower=[-x for x in ceiling]
 indices=sorted(range(width//2),key=lambda i:min(ceiling[i],-lower[i]))
 for it in range(65):
    if abs(residual)<Q>>bits:break
    z=1 if residual>0 else -1
    options=search(abs(residual),width)
    rem=current[:width//2]
    if mode==0:options.sort(key=lambda t:(t[0]+1e-10)*(t[-1]**2))
    if mode==1:options.sort(key=lambda t:(t[0]+1e-12)*(t[-1]**3.5))
    if mode==2:options.sort()
    best=None
    for n,(dist,h,k,u,w,norm) in enumerate(options):
        if dist>.75 or n>2200:continue
        if best and n>40:break
        a=assemble(h,k,u,w,width)
        if any(not lower[i]<=rem[i]+z*a[i]<=ceiling[i] for i in indices):continue
        mid=[s+z*r for s,r in zip(rem,a)]
        load=[(s/b if s else 0) for s,b in ((s,ceiling[i] if s>0 else lower[i]) for i,s in enumerate(mid))]
        penalty=max(load)
        weight=sum(u*u for u in load)
        score=log2(dist+1.e-13)+(1.2 if mode!=1 else 2.2)*log2(norm)+penalty*6+weight*.13
        if not best or score<best[0]:
            best=(score,n,mid,h,k,u,w)
    if not best:break
    _,n,mid,h,k,u,w=best
    current=mid+mid[::-1]
    residual-=z*mass(h+tuple(r for r in (k,u) if r),w)
    steps.append((z,tag(h),k,u,w))
    if verbose: print(it,'bits',round(-log2(abs(residual)/Q),3),'peak',max(map(abs,mid)),f'best {n}',steps[-1],flush=True)
 return steps,current,residual

def test_ring(h,coefs,method=3,mode=0,one=False,verbose=False):
    p,counts=budget(h,method=method);D=measure(counts)
    cap=[128*c for c in counts]
    ans=[]; qual=[]
    need=round((depth(h)+115)/2)+7
    a,b,c=coefs
    for j,k in enumerate((a,b,c)):
        target=D*abs(k)//99>>126
        if j==0:
            hi=[w-(max(0,x) if one else abs(x)) for w,x in zip(cap,p)]
            lo=[-w-(min(0,x) if one else -abs(x)) for w,x in zip(cap,p)]
        else:
            hi=[w-max(0,x) for w,x in zip(cap,coeff)]
            lo=[-w-min(0,x) for w,x in zip(cap,coeff)]
        start=time.monotonic()
        if j==1:
            hi=[min(v,w-r+t) for v,w,r,t in zip(hi,cap,coeff,p)]
            lo=[max(v,-w-r+t) for v,w,r,t in zip(lo,cap,coeff,p)]
        steps,coeff,res=fit_ring(hi,target,need,verbose,mode,lo)
        acc=-log2(abs(res)/Q)
        if j==0:coeff=[-x for x in coeff]
        print('summary',len(h),round(depth(h)),coefs,method,mode,one,k,len(steps),round(acc,3),round(time.monotonic()-start,2),flush=True)
        ans.append(steps);qual.append(acc)
        if acc<need-3:break
    return ans,qual
for coefs in ((25,50,325),(325,350,25),(175,350,75),(75,250,175)):
    for method in (3,4):
        for mode in (1,0):
            h=get("slope.txt",102)
            steps,acc=test_ring(h,coefs,method,mode,True)
            if len(acc)==3 and min(acc)>346:print('OK',coefs,method,mode,steps,flush=True);break
