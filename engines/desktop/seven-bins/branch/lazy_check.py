"""Compare a filtered and an eager implementation to high proxy rounding.
Unblinded on exactly the same inputs as branch/check.py plus deterministic unit probes.
"""
from pathlib import Path
import sys,os,json,math,hashlib,random
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H),str(R/"engineering"),str(R/"post"),str(R/"scripts")]
import check as previous,lazy,quick,fast_center,trial,series_test,judge_final,judge,density
from truth import need,sha,js,ref,dump
from judge2 import dot
from check_center import sources

def shadow(b,t,z):
    # Construct both sets of weights independently from actual factorials.
    w,tag,guard,lo,hi,n=z
    A=1<<149
    S=1<<192
    base=0
    for j in reversed(range(47)):
        base=S//math.factorial(j)+base*abs(t)//A
    low=[S]
    for _ in range(6):low.append(low[-1]*base//S)
    a=abs(t)//math.gcd(abs(t),A)
    high=series_test.shadows(t) if 0<abs(t)<=1<<85 and 6*a<1<<41 else judge_final.weights(t)
    d,*v=zip(*(b if t>=0 else b[::-1]))
    D=dot(d,low)
    B=dot(d,high[:7])
    guard2=True
    visited=0
    target=[]
    nearest=[]
    nums=[]
    for x in v:
        N=dot(x,low)
        nums.append(N)
        i=ref.nearest_index(N,D)
        if t and min(abs((ref.signed_index(i+j)+ref.signed_index(i))*D-2*N) for j in [+1,-1])*(1<<37)<D:visited+=1
        HN=dot(x,high[:7])
        I=ref.nearest_index(HN,B)
        target.append(ref.raw(I))
        val=ref.signed_index(I)
        nearest.append(val)
        for j in [-1,1]:
            mid=val+ref.signed_index(I+j)
            if t and abs(mid*B-2*HN)<=1<<(189+(sum(d)-1).bit_length()):
                guard2 &= not I%2 and all(mid*y==2*r for y,r in zip(d,x))
    need(tuple(target)==w and n==visited and guard==guard2 and tag=="YES","words or guard")
    E=sum(d)<<151 if t else 0
    L=U=0
    for x,u in zip(nums,nearest):
        r=x-D*u
        F=x*x-100*r*r
        p=E*(2*abs(x)+400*abs(r)+401*E)
        L+=F-p
        U+=F+p
    need((lo,hi)==(L,U) and 0<lo<=hi,"actual word bounds")
    oracle=ref.solve(b,t,w)
    need(oracle["feasible"] and oracle["delivered_pass"] and (not guard or list(w)==oracle["words"]),"verdict")
    f=ref.residual_margin(v,d,nearest)
    sign,bits,inside=judge.inspect_margin(f,t,lo,hi,32,{})
    need(sign=="POS" and inside,"sign enclosure")
    return sum(p!=q for p,q in zip(oracle["words"],w)),bits
def tails():
    # 256 deliberate contacts with both signs, both tie parities, and adjacent exponent bins.
    for i in [0,1,2,3,126,127,128,129,254,255,256,257,511,512,4095,16255]:
        for sign in [0,32768]:
            for k in [80,100,132,144]:
                for flip in [-1,1]:
                    # Two heavy equal terms, plus one unit-weight term on the lower side.
                    rows=[[k-144,0,[16256,sign+i]+[0]*62,1],
                          [k-144,1,[16256,sign+i+1]+[0]*62,1],
                          [-144,0,[16256,sign+i]+[0]*62,1]]
                    yield flip*(1<<(149-k)),rows
def run(src,p,legacy,destination):
    out=defaultdict(Counter)
    h=hashlib.sha256()
    controls=[]
    image=fast_center.s.provision()
    rom=quick.provision()
    def apply(group,k,t,rows):
        b=ref.make_bank(rows)
        need(trial.key(t,rows)==k and quick.select(b,t)==previous.predicate(b,t),"identity")
        counts=out[group]
        counts["total"]+=1
        if not quick.select(b,t):
            counts["ordinary"]+=1
            if group=="gate":
                q=lazy.decide(b,t,image,rom)
                need(q==("centered",fast_center.decide(b,t,image)),"ordinary")
            h.update(js([group,k,None])+b"\n")
            return
        name,z=lazy.decide(b,t,image,rom)
        need(name=="filtered" and z==lazy.delivery(b,t,image,rom,True),"eager")
        base=fast_center.decide(b,t,image)
        need(z[:2]==base[:2] and z[2]==base[3],"centered fields")
        before=quick.delivery(b,t,rom)
        diff,bits=shadow(b,t,z)
        counts["filtered"]+=1
        counts["accurate"]+=1
        counts["contained"]+=1
        counts["guard"]+=int(z[2])
        counts["different_true_words"]+=diff
        counts["different_true_vectors"]+=int(diff>0)
        counts["lanes"]+=z[-1]
        counts["high_access"]+=int(z[-1]>0)
        counts["restored_words"]+=sum(u!=v for u,v in zip(z[0],before[0]))
        counts["restored_vectors"]+=int(z[0]!=before[0])
        if group in ("even","adjacent"):
            controls.append([group,k,t,trial.words(before[0]),trial.words(z[0]),z[2],bits,z[-1]])
        h.update(js([group,k,z])+b"\n")
    for name,k,t,rows,*_ in sources(src,p,legacy):apply("recorded",k,t,rows)
    for name,k,t,rows,b in density.dense(p):apply("density",k,t,rows)
    for name,t,rows in previous.experiments():apply(name,trial.key(t,rows),t,rows)
    for t,rows in tails():apply("tails",trial.key(t,rows),t,rows)
    need(out["recorded"]["total"]==16882 and out["tails"]["total"]==256,"counts")
    dump(destination,dict(groups=out,trace=h.hexdigest(),source=sha((H/"lazy.py").read_bytes()),witnesses=controls))
    print(json.dumps(out,sort_keys=True))
if __name__=="__main__":
    os.umask(0o077)
    run(*(Path(x).resolve() for x in sys.argv[1:]))
