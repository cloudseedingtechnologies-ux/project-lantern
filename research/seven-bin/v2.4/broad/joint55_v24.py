"""Independent continuum certificate check with order-512 mesh and repeated-squaring exponentials."""
from fractions import Fraction as F
import sys,json
from pathlib import Path
from math import isqrt
if len(sys.argv)!=4:raise SystemExit('usage: python3 -IBS joint55_v24.py INDEPENDENT JOINT_SLABS.json NEW.json')
reader,source,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(reader.resolve()))
from check_v24 import need,cf,sha

def audit():
    slabs=json.loads(source.read_bytes())
    S=cf.S
    lo,hi=cf.exp_grid()[1]
    # Take outward roots once to enclose exp(1/512).
    for _ in range(1):
        lo=isqrt(lo*S)
        hi=isqrt(hi*S-1)+1
    xp={0:(S,S)}
    J=512
    for j in range(1,J+1):
        a,b=xp[j-1]
        xp[j]=(a*lo//S,-(-b*hi//S))
        a,b=xp[j]
        xp[-j]=(S*S//b,-(-S*S//a))
    need(xp[J][1]*4<11*S,'exp(1) upper')
    T=1<<15
    U=1<<26
    H=50000<<105
    mesh=[]
    for j in range(-J,J+1):
        a,b=xp[j]
        G=(50000*J+38309*j)*(H//(50000*J*T))
        # The univariate exponential chord on length 1/J lies at most
        # sup(f'')/(8J^2) above f. The two line envelopes use the same x.
        low=a*H//S-3*H//(8*J*J)
        high=-(-b*H//S)
        need(28672*G<=low<=high<=53248*G,'ratio enclosure')
        mesh.append((G,low,high))
    last=28672
    minimum=None
    for L,R,a,b in slabs:
        need(all(type(i)is int for i in (L,R,a,b)) and last==L and R>L and a>0,'partition')
        last=R
        # Prove (2a*w-b)^2 + (2a*f)^2/32 <= 4a U (37973/100000) v + b^2-U^2
        # where w=f-t*g and v=t*g. At fixed t the left side is convex
        # in (x,f), and at fixed x and f it is convex in t.
        r=32*4*a*U*H*37973
        h=32*100000*(b*b-U*U)*H*H
        B=b*H
        A=2*a
        for t in (L,R):
            for G,low,high in mesh:
                v=t*G
                z=A*v+B
                l=A*low
                h2=A*high
                margin=h+r*v-100000*max(32*(l-z)**2+l*l,32*(h2-z)**2+h2*h2)
                need(margin>=0,'slab bound failed')
                if minimum is None or minimum>margin:minimum=margin
    need(last==53248,'missing slab')
    eps=F(191,2000)
    C=F(37973,100000)
    joint=(C*C-F(1,32))*(1/(eps*eps)+32)
    need(joint<16,'strict joint radius')
    need(F(11,8)-F(2,11)<F(6,5),'variation')
    need(F(1,2**131)/((1-F(6,5)/4)*F(1,2**100)) < F(1,2**30),'subnormal floor')
    cap=eps+(1+eps)/256+F(1,2**30)
    need(cap<F(1,10),'rounding')
    result=dict(slabs_sha256=sha(source.read_bytes()),slabs=len(slabs),checked_vertices=len(slabs)*4*len(mesh),
        H=H,mesh_intervals=2*J,minimum_square_form_margin=minimum,weighted_bound=str(C),
        pre_cast_relative_cap=str(eps),joint_radius_squared=str(joint),center_threshold=4,
        final_relative_bound=str(cap),slope='38309/50000')
    with out.open('x') as f:f.write(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(result)
if __name__=='__main__':audit()
