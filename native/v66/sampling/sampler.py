"""Lantern V66. Exact distribution over selectable physical blocks, FP64 arithmetic.
Call from this folder with v65/inputs.npz and the V65 pilot dependencies.
"""
from itertools import product,combinations
import os, sys, csv, math, json
from pathlib import Path
from collections import defaultdict
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pilot import samples,seal,key,bound,decode,check,norm
from storage import layout,read

def partitions(rem):
    if not rem:
        yield ()
        return
    for k in range(len(rem)):
        for subset in combinations(rem[1:],k):
            for tail in partitions(tuple(j for j in rem[1:] if j not in subset)):
                yield ((rem[0],*subset),)+tail

def designs():
    out=defaultdict(list)
    for groups in partitions((0,1,2,3)):
        for b in product(*((3,) if len(g)==1 else (0,1,2) for g in groups)):
            # b counts 4 KiB blocks of V per page before one exact reopening per group
            budget=13+sum(3+(len(g)-1)*l for l,g in zip(b,groups))
            levels=tuple(next(l for g,l in zip(groups,b) if j in g) for j in range(4))
            out[budget].append((levels,tuple(g for g in groups if len(g)>1)))
    return out

def law(R,g,rule):
    # R is active heads by group pages. Individual zeros use probability 0
    # only when their true residual is also identically zero.
    r=np.linalg.norm(R,axis=0)
    if rule=='uniform' or sum(r)==0: return np.full(len(g),1/len(g))
    return r/r.sum()
def risk(caps,p):
    d=np.maximum(2*caps.max(1)-caps.sum(1),0)
    check(np.all((p>0)|(np.max(caps,axis=0)==0)))
    return float((np.sum(caps**2,axis=0)/np.where(p>0,p,1.)).sum()-d@d)

def design(budget,options,C,mode):
    best=None
    for lev,groups in options[budget]:
        if mode=='plain' and not all(l==0 for l in lev):continue
        cost=0.;probs=[]
        for g in groups:
            a=C[:,list(g),lev[g[0]]]
            p=law(a,g,'uniform' if mode=='plain' else 'caps')
            cost+=risk(a,p)
            probs.append(p)
        if best is None or cost<best[0]:best=(cost,lev,groups,probs)
    return best

def vals(p):
    m=np.frombuffer(p[0],'<f8',64)
    lut=np.frombuffer(p[0],'<f4',16,768)
    return decode(p[2:],m,lut)

def open_prefix(buff,lev,W,hot,budget):
    pages,n=read(buff,[4*l for l in lev],False)
    check(n==budget)
    return hot+sum(W[:,j]@vals(p) for j,p in enumerate(pages))

def radii(C,lev):
    return C[:,np.arange(4),lev].sum(axis=1)
def stats(y,z):
    e=norm(y-z)
    return np.array([e@e,np.mean((e/norm(y))**2)])
def run():
    grid=designs()
    check(set(grid)=={16,19,20,21,22,23,24,25})
    print('Designs by budget', {i:len(g) for i,g in sorted(grid.items())})
    results=[];err_mean=0;cases=0
    # Preserve scalar accounting of cap-optimal vs uniform designs
    for label,k,v,q in samples():
        buf=layout([seal(k[i:i+128],v[i:i+128]) for i in range(4,516,128)],False)
        pages,n=read(buf,[0]*4,False);check(n==13)
        hk=np.vstack((k[:4],k[516:])).astype(float)
        hv=np.vstack((v[:4],v[516:])).astype(float)
        x=np.vstack([hk,*[key(page[1]) for page in pages]])
        W=q.astype(float)@x.T;W=np.exp(W-W.max(1,keepdims=True));W/=W.sum(1,keepdims=True)
        hot=W[:,:len(hk)]@hv
        W=W[:,len(hk):].reshape(len(q),4,128)
        C=[]
        for j,page in enumerate(pages):
            r=np.array(np.frombuffer(page[0],'<f8',27,512)).reshape(9,3)
            C.append(bound(W[:,j],np.vstack([r[[0,1,5]],np.zeros((1,3))]),True))
        C=np.stack(C,axis=1)
        # Raw data consulted only for offline truth
        y=hot+sum(W[:,j]@v[4+128*j:132+128*j].astype(float) for j in range(4))
        check(np.min(norm(y))>0)
        def record(budget,method,e,cost,bias,bound_pass,mx,layout):
            results.append([label,budget,method,*e,cost,bias,bound_pass,mx,layout])
        for budget in sorted(grid):
            # Deterministic equal-budget control with min stacked cap
            def activity(a):return float(norm(radii(C,a)))
            lev=min((l for l in product(range(4),repeat=4) if sum(l)==budget-13),key=activity)
            z=open_prefix(buf,lev,W,hot,budget)
            B=radii(C,lev)
            check(np.all(norm(z-y)<=B+1e-10))
            ok=bool(np.all(B<=.10*norm(z)))
            record(budget,'fixed',stats(y,z),float(B@B),float(norm((y-z).ravel())),float(ok),float(max(norm(z-y)/norm(y))),str(lev))
            if budget==25:continue
            # Compare against uniform sampling using the same design and
            # against old one-page full residual with uniform prob on the 16-block grid.
            for mode in ('uniform','caps'):
                _,lev,groups,probs=design(budget,grid,C,'caps')
                if mode=='uniform':probs=[np.full(len(g),1/len(g)) for g in groups]
                cost=sum(risk(C[:,list(g),lev[g[0]]],p) for g,p in zip(groups,probs))
                mass=0.;e=np.zeros(2);m=np.zeros_like(y);mx=0.;passed=0.
                for draws in product(*(range(len(g)) for g in groups)):
                    prob=math.prod(p[j] for p,j in zip(probs,draws))
                    if not prob:continue
                    opened=list(lev)
                    for g,j in zip(groups,draws):opened[g[j]]=3
                    # Reconstruct prefixes from the bits of each exact draw.
                    # Each outcome materializes only its unique 4 KiB union.
                    pages,n=read(buf,[4*l for l in opened],False)
                    check(n==budget)
                    base=hot.copy()
                    for i,(p,l) in enumerate(zip(pages,lev)):
                        base+=W[:,i]@vals(p[:2+max(0,4*l-3)])
                    z=base.copy();center=base.copy()
                    for g,j,p in zip(groups,draws,probs):
                        i=g[j];a=pages[i]
                        delta=W[:,i]@(vals(a)-vals(a[:2+max(0,4*lev[i]-3)]))
                        z+=delta/p[j];center+=delta
                        check((norm(delta)<=C[:,i,lev[i]]+1e-10).all())
                    mass+=prob;e+=prob*stats(y,z);m+=prob*z
                    mx=max(mx,float(max(norm(z-y)/norm(y))))
                    B=radii(C,opened)
                    check((norm(y-center)<=B+1e-10).all())
                    # 10% minimax eligibility of deterministic center,
                    # distinct from stochastic output acceptance
                    passed+=prob*float(np.all(B<=.10*norm(center)))
                    cases+=1
                bias=float(norm((m-y).ravel()))
                err_mean=max(err_mean,bias)
                check(abs(mass-1)<1e-12 and bias<1e-10 and e[0]<=cost+1e-10)
                record(budget,mode,e,cost,bias,passed,mx,str((lev,groups)))
    def clean(x):
        return format(x,'.9g') if isinstance(x,(float,np.floating)) else x
    with open('sampling.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('label blocks mode stacked_mse mean_relative_mse stacked_risk_cap norm_bias center_pass10 max_relative layout'.split())
        for row in results:w.writerow(list(map(clean,row)))
    print('Groups',len(set(x[0] for x in results)),'nonzero outcomes',cases,'FP64 max mean error below 1e-10',err_mean<1e-10)
    print('blocks mode, rel_RMSE_pct, MSE, MSE_cap, center_eligibility_10pct, worst_case_seen_relative_pct')
    for budget in sorted(grid):
        for method in ['fixed','uniform','caps']:
            data=np.array([r[3:-1] for r in results if r[1:3]==[budget,method]])
            if len(data)==0:continue
            s=data.mean(0)
            print(budget,method,'%.3f %.8g %.8g %.2f %.3f'%(100*np.sqrt(s[1]),s[0],s[2],100*s[4],100*data[:,5].max()))
if __name__=='__main__':run()
