"""Recheck the joint law proof with rational Taylor bands. Compute bounds on entire query regions."""
from fractions import Fraction as F
import math,json,sys
from pathlib import Path
def need(ok):
    if not ok: raise ArithmeticError('bound failure')
def joint(slabs):
    # f=e^x, g=1+s*x, v=t*g, w=f-v. Verify
    # z/U * (w^2 + f^2/32) + U/(4*z) <= c*v + (p/U)*w
    T=1<<15;U=1<<26;M=1024;H=50000*M*T*(1<<56)
    need(H*32<31*math.factorial(31))
    grid=[]
    for j in range(-M,M+1):
        x=F(j,M)
        y=F(1)
        for k in range(30,0,-1):y=1+y*x/k
        low=math.floor(H*y)-1-math.ceil(F(3*H,8*M*M))
        high=math.ceil(H*y)+1
        g=(50000*M+38309*j)*(1<<56)
        need(28672*g<=low<=high<=53248*g)
        grid.append((g,low,high))
    prev=28672;minimum=None;count=0
    for a,b,z,p in slabs:
        need(a==prev and b>a and z>0 and all(type(v)==int for v in (a,b,z,p)))
        prev=b
        aa=4*z*z*100000
        bb=4*z*p*H*100000*32
        cc=4*z*U*H*37973*32
        dd=H*H*U*U*100000*32
        for t in (a,b):
            for g,L,R in grid:
                v=t*g;w=L-v;r=R-v
                m=cc*v-dd+min(w*(bb-32*aa*w)-aa*L*L,r*(bb-32*aa*r)-aa*R*R)
                need(m>=0)
                if minimum is None or m<minimum:minimum=m
                count+=2
    need(prev==53248)
    return {'slabs':len(slabs),'endpoint_checks':count,'minimum_scaled':minimum}
def cap(K):
    J=F(37973,100000)**2-F(1,32)
    need(K>=4)
    u=J/(K*K-32*J)
    need(u<F(191,2000)**2)
    scale=10**14
    rho=F(math.isqrt(math.floor(u*scale**2))+1,scale)
    sep=F(609,2000)/(K-F(6,5))
    def final(x):return x+(1+x)/256+F(1,2**30)
    need(rho*rho>=u and final(rho)<F(1,10))
    return dict(joint_pre_squared=str(u),joint_percent_upper_1e6=math.ceil(final(rho)*10**8),
                separate_percent_upper_1e6=math.ceil(final(sep)*10**8),
                best_percent_upper_1e6=math.ceil(final(min(sep,rho))*10**8))
def run(out):
    r=joint(json.load(open('broad/joint55_slabs.json')))
    r['threshold_four']=cap(F(4))
    a=json.load(open('linear.json'))
    r['prefix']={}
    for p in a['prefixes']:
        k=F(p['ratio_floor_1e6'],10**6)
        need(p['uniform'] and p['center_sq_units']>=min(p['caps'])*k*k and p['center_sq_units']*2**200 >= (16*p['m'])**2)
        r['prefix'][p['n']]=cap(k)
    with open(out,'x') as f:json.dump(r,f,sort_keys=True,indent=2);f.write('\n')
if __name__=='__main__':run(sys.argv[1])
