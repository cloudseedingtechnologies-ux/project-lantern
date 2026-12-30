"""Independent continuum certificate check with order-1024 mesh and repeated-squaring exponentials."""
from fractions import Fraction as F
import sys,json
from pathlib import Path
from math import isqrt
if len(sys.argv)!=4:raise SystemExit('usage: python3 -IBS affine_v24.py INDEPENDENT SLABS.json NEW.json')
reader,source,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(reader.resolve()))
from check_v24 import need,cf,sha

def audit():
    slabs=json.loads(source.read_bytes())
    S=cf.S
    lo,hi=cf.exp_grid()[1]
    # Take outward roots twice to enclose exp(1/1024).
    for _ in range(2):
        lo=isqrt(lo*S)
        hi=isqrt(hi*S-1)+1
    xp={0:(S,S)}
    J=1024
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
        # Check (2a*w-bH)^2 <= 4a U H c v + H^2 (b^2-U^2)
        # where v/H is t*g and w/H is f-t*g. Convexity of the square
        # permits the two f bounds, both t endpoints, then mesh chords.
        r=4*a*U*H*609
        h=2000*(b*b-U*U)*H*H
        B=b*H
        A=2*a
        for t in (L,R):
            for G,low,high in mesh:
                v=t*G
                z=A*v+B
                margin=h+r*v-2000*max(abs(A*low-z),abs(A*high-z))**2
                need(margin>=0,'slab bound failed')
                if minimum is None or minimum>margin:minimum=margin
    need(last==53248,'missing slab')
    # Lower bounds for all positive affine fits with constant term scaled to 1.
    # The two signed contrast differences are individually monotone in slope.
    pivot=F(95773,125000)
    lower=[]
    for x,y,q in [(-1024,-112,F(109,125)),(1024,-480,F(14,125))]:
        f0=F(xp[x][0],S)
        f1=F(xp[y][1],S)
        g0=1+pivot*F(x,J)
        g1=1+pivot*F(y,J)
        contrast=(f0-f1)/(q*f0+(1-q)*f1)-(g0-g1)/(q*g0+(1-q)*g1)
        v=q*(1-q)*contrast**2
        need(contrast>0 and v>F(30443,100000)**2,'contrast lower')
        lower.append(isqrt((v*10**18)//1))
    initial=F(22,5)
    loss=F(6,5)
    need(F(11,8)-F(2,11)<loss,'variation')
    eta=F(609,2000)/(initial-loss)
    need(F(1,2**131)/((1-loss/initial)*F(1,2**100)) < F(1,2**30),'subnormal floor')
    cap=eta+(1+eta)/256+F(1,2**30)
    need(cap<F(1,10),'tolerance')
    result=dict(slabs_sha256=sha(source.read_bytes()),slabs=len(slabs),checked_vertices=len(slabs)*4*len(mesh),
        H=H,mesh_intervals=2*J,minimum_square_form_margin=minimum,affine_bracket=['30443/100000','609/2000'],
        lower_contrasts_1e9=lower,final_relative_bound=str(cap),slope='38309/50000')
    with out.open('x') as f:f.write(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(result)
if __name__=='__main__':audit()
