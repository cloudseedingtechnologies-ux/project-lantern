"""Small exact arithmetical controls for the independent verifier only."""
from pathlib import Path
import sys, json, math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as q
from audit import Bag, need, guard, parameters, a, rn, S, E, words, ss, mixed, F

def axis(t):return (t,)+(0,)*63
def rank(t):return [axis(t)]+[axis(0)]*63
def classify(cases,name,condition):
    need(condition,name)
    cases.add(name)

def run():
    cases=set()
    # If an exact contraction has a very small positive target, a zero output
    # is still wrong. The numerator is (exp(1/256)-1)^9 > 0 by the binomial theorem.
    m=[math.comb(9,i) for i in range(10)]
    n=sum(m)
    top=sum(t*(-1)**(9-i)*a.P[i] for i,t in enumerate(m))
    x=Bag(st=Bag(n=n,U=axis(0),L0=n*n),D=sum(t*a.P[i] for i,t in enumerate(m)))
    f=Bag(units=2,hat=axis(2*n*top),Q=[0],rad=0,residual=axis(0))
    zero=axis(0)
    g=Bag(G=[rank(0)],caps=[0])
    B,b,lo,hi,k=parameters(x,f,zero,200)
    classify(cases,'negative margin cannot be squared',
        b>0 and lo<0 and b<lo**2 and guard(x,g,f,zero,200)[0]=='HOLD')
    # Two groups, one near-antipodal pair each. The second pair has zero
    # values but unequal scores. Dropping its residual gives a false pass.
    n=514
    v=[axis(1),axis(-1),zero,zero]
    m=[1,1,256,256]
    st=Bag(n=n,m=m,v=v,U=zero,L0=2*n,paired=True,pairs=[(0,1),(2,3)],G0=rank(2*n),
           w=[a.packet(row,128)*w for row,w in zip(v,m)],key='mass',
           meta=dict(ordered_components={'D64':None,'histogram':None}))
    P=[a.P[t] for t in (0,0,1,0)]
    x=Bag(st=st,P=P,D=q.dot(P,m),fitted=lambda i,v:([p-P[0] for p in P],zero))
    g=q.geometry(st)
    f=q.fit(x,g,[],[])
    proposal=tuple(rn(t,32*n*x.D) for t in f.hat)
    classify(cases,'heavy group prevents a false pass',
        f.Q[0]==0<f.Q[1] and ss(proposal)>0 and guard(x,g,f,proposal,200)[0]=='HOLD')
    malformed=Bag(**dict(vars(f),rad=0,Q=[0]))
    classify(cases,'a forged radius alone would accept',
        guard(x,g,malformed,proposal,200)[0]=='PASS')
    q.expect_reject(cases,'missing second energy',lambda:mixed([0],g.caps,g.cross))
    q.expect_reject(cases,'missing cross term',lambda:mixed(f.Q,g.caps,{}))
    # Aligned error blocks make the cross term strictly necessary.
    classify(cases,'factor two on equal mixed cross terms',
        mixed([16,16],[1,1],{(0,1):1})==8 and q.up(16+16+4*4)<8)
    # Compare a proposal just above a BF16 midpoint with its actual RNE word.
    z=F(251,500)
    out=F(rn(251,500),S)
    classify(cases,'rounding can reverse the 1/200 test',out==F(129,256) and 200*abs(2*z-1)<1<200*abs(2*out-1))
    classify(cases,'nearest even endpoints',rn(257,512)==S//2 and rn(259,512)==130*S//256)
    # p=200 normalization and Taylor allowance are checked separately.
    n=2
    x=Bag(st=Bag(n=n,U=axis(16),L0=0),D=n*a.P[0])
    g=Bag(G=[rank(0)],caps=[0])
    f=Bag(units=2,hat=axis(2*n*16*a.P[0]),Q=[0],rad=0,residual=axis(0))
    classify(cases,'nonzero constant exactly retained',guard(x,g,f,axis(S//2),200)[0]=='PASS')
    classify(cases,'off-by-one BF16 word rejected',guard(x,g,f,axis(S//2+S//256),200)[0]!='PASS')
    classify(cases,'strict miss at 10 percent',guard(x,g,f,axis(0),10)[0]=='MISS')
    # For every grid point check consistency with a second, longer exact series.
    target=F(3**31*32,math.factorial(31)*29)*(1<<85)
    classify(cases,'Taylor tail independently rounded',math.ceil(target)+1==E)
    classify(cases,'all 1537 exponential enclosures nest',all(
        abs((y<<83)-a.DENSE[t])+a.ED<=E<<83 for t,y in a.P.items()))
    return dict(checks=sorted(cases),count=len(cases),zero_example_polynomial_numerator=top,
                forged_radius_first_bf16_word=words(proposal)[:4])
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
