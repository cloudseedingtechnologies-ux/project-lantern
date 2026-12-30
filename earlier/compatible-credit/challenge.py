"""Additional falsifiers on tiny exact inputs and a hard symmetric family."""
import runpy,json,copy
from itertools import product
from collections import Counter
G=runpy.run_path('graph.py')
P=runpy.run_path('proof.py')
A=runpy.run_path('bands.py')
def run():
    # Independent scalar signed triangle rule for signs that favor the two fields.
    for x,y,w in product(range(5),repeat=3):
        u=x+y+w-2*min(x,y,w)
        assert u==max(x*i+y*j-w*i*j for i,j in product((-1,1),repeat=2))
    # Arbitrary integer summaries with up to 6 signs and known threshold chosen
    # by enumerating direct corners. Includes ties and zero vectors.
    state=17123
    def draw(t):
        nonlocal state
        state=state*48271%2147483647
        return state%t
    checks=Counter()
    from math import isqrt
    for it in range(240):
        n=1+it%6;d=1+it%4
        v=[draw(7)-3 for _ in range(d)]
        U=[[draw(7)-3 for _ in range(d)] for i in range(n)]
        c=[draw(5)-2 for i in range(n)]
        p=dict(v=v,U=U,c=c,n=n)
        scores=[]
        for signs in product((-1,1),repeat=n):
            q=sum(x*y for x,y in zip(c,signs))
            norm=sum((a+sum(x*y for x,y in zip(col,signs)))**2 for a,col in zip(v,zip(*U)))
            scores.append((q,norm))
        T=max(isqrt(t)+int(isqrt(t)**2<t)-q for q,t in scores)
        for D in (T-1,T):
            true=max(t-(D+q)**2 for q,t in scores)
            for K in ('graph','exact','discrete','gauge','adaptive','rank1'):
                a,_=G['search'](p,D,16) if K=='graph' else A['evaluate'](p,D,32,K)
                if D<sum(map(abs,c)):
                    assert a is None;checks['negative_guard']+=1
                else:
                    if a<true:raise AssertionError((K,p,D,a,true))
                    checks['upper']+=1
                    checks['passes']+=int(a<=0)
    for n in [4,8,16,32]:
        # Independent orthogonal blocks with squared norm 2n; each sign
        # flips a disjoint block. Then Q=-(sum signs)^2.
        l=1 if n in (8,32) else 2
        a=isqrt(2*n//l);d=max(64,l*n)
        v=[a]*(n*l)+[0]*(d-n*l)
        U=[[a if j//l==i else 0 for j in range(d)] for i in range(n)]
        p=dict(v=v,c=[1]*n,U=U,n=n)
        z,s=G['search'](p,2*n,256)
        if z<0:raise AssertionError(n)
        checks['symmetric_'+str(n)]=dict(exact=0,graph=z,nodes=s['generated'],cutoff=s['cutoff'],
                   square_fallback=sum(x*x for x in v)*2-(2*n)**2)
    # Negative tests: check the verifier rejects incomplete or altered certificates.
    case=next(x for x in map(json.loads,open('original-proofs.jsonl')) if x['row']==236)
    p=next(x for x in map(json.loads,open('original.jsonl')) if x['id']==case['id'])
    for test in ('missing','change','swap','trailing','bad_forcing'):
        r=copy.deepcopy(case['nodes'])
        if test=='missing':r.pop()
        if test=='change':r[0]['H']-=1
        if test=='swap':r[1],r[2]=r[2],r[1]
        if test=='trailing':r.append(r[-1])
        if test=='bad_forcing':next(x for x in r if x['forced'])['forced'][0][1]=0
        try:P['verify'](p,case['D'],iter(r))
        except (ValueError,StopIteration):checks['rejected_'+test]+=1
        else:raise AssertionError(test)
    return json.dumps(dict(checks),sort_keys=True,indent=2)+'\n'
if __name__=='__main__':print(run(),end='')
