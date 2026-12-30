"""Compare the original 35 post-D attempts. Keep failed physical constructions.
CPU only, no edits to the signed or centered readers. See LIFT.md.
"""
from pathlib import Path
import sys,math,json,random,itertools
from collections import Counter
HERE=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(HERE),str(BASE/'example'),str(BASE/'post'),str(BASE/'scripts')]
import audit,algebra,single,square,directed,centered,followup
from audit import digest,need,js
def ref(f):
    if not any(f):return None
    k=next(i for i,x in enumerate(f) if x)
    s=1 if f[k]>0 else -1
    c=[s*x for x in f[k:]]
    while not c[-1]:c.pop()
    if not len(c)%2:return None
    z=[c[0]]
    for i in range(1,len(c)//2+1):
        q,r=divmod(c[i]*c[0]-sum(z[j]*z[-j] for j in range(1,i)),2*c[0])
        if r:return None
        z.append(q)
    if algebra.product(z,z)!=[u*c[0] for u in c]:return None
    return k,s,tuple(z)

def controls():
    randoms=random.Random(48331014)
    arithmetic=0
    for bits in range(2,603):
        for d in {1<<(bits-1),(1<<bits)-2,2*randoms.randrange(1<<(bits-2),1<<(bits-1))}:
            y=square.inverse(d)
            need(0<d*y<=square.B and (square.B-d*y)<<607<square.B,'inverse bound')
            for w in (0,1,-1,(1<<601)-1,-((1<<601)-1),randoms.randrange(1<<601)):
                for eps in (-1,0,1):
                    x=d*w+eps
                    need(square.quotient(x,d,y)==(None if eps else w),'quotient')
                    arithmetic+=1
    counts=Counter()
    def test(f,label):
        g=f+[0]*(13-len(f))
        z=square.certificate(g)
        need(z==ref(g),'independent exact quotient')
        counts[label+'_'+('certificate' if z else 'absent')]+=1
        return z
    for deg in range(7):
        for _ in range(40):
            w=1+randoms.randrange(292)
            q=[randoms.choice([-1,1])*randoms.randrange(1,1<<w) for _ in range(deg+1)]
            for s in (-1,1):
                p=randoms.randint(0,12-2*deg)
                scale=randoms.choice([1,13,99])
                x=[0]*p+[v*s*scale for v in algebra.product(q,q)]
                z=test(x,'square')
                need(z and z[1]==s,'accepted')
                x[-1]+=s
                test(x,'last_coefficient_change')
    for _ in range(300):
        v=[randoms.randrange(-(1<<596),1<<596) for _ in range(13)]
        test(v,'unstructured')
    need(test([1,2,2],'bad_high') is None and test([0],'zero') is None,'negative controls')
    def make(sign,guard):
        return None,'HOLD',None,guard,None,None,[sign,-2*sign,sign]+[0]*10
    need(square.complete(make(-1,False),1)[0]=='HOLD','nearest required')
    need(square.complete(make(-1,True),0)[0]=='HOLD','zero tick')
    need(square.complete(make(-1,True),1)[0]=='NO','negative control')
    need(square.complete(make(1,False),1)[0]=='YES','positive control')
    return dict(inverse_and_quotient_cases=arithmetic,polynomials=counts)

def oldgrid():
    data=json.loads((BASE/'post/controls.json').read_bytes())['stress']
    known={x['key']:x for x in data['selected']}
    im=single.provision();tables=audit.tables()
    bad=[];results=[];counts=Counter()
    for a,k in itertools.product(followup.sweep,range(132,137)):
        try:t,rows=followup.construct(k,a)
        except ValueError as e:
            bad.append([a,k,str(e)])
            continue
        key=digest(js([t,sorted(rows)]))
        source=known.pop(key)
        need((source['T'],source['a'],source['k'])==(t,a,k) and not source['feasible'],'case identity')
        code,ties,truth,_,_=directed.solve(t,rows)
        need(truth=='impossible_for_vector' and not ties,'directed oracle')
        d,n,idx=audit.unpack(t,rows,code)
        bank=tuple((m,*v) for m,v in zip(d,zip(*n)))
        base=centered.decide(bank,t,im)
        new=single.decide(bank,t,im,tables)
        need(base[0]==new[0] and code==''.join('%04x'%x for x in new[0]),'words')
        need(base[1]=='NO' and new[1] in ('NO','HOLD') and new[3],'primary outcome')
        status,proof=square.complete(new,t)
        need(status=='NO','repair')
        sign=None
        if proof:
            need(proof==ref(new[6]) and proof[1]==-1,'independent division')
            p=list(proof[2])
            sign=audit.certify(p+[0]*(7-len(p)),t)
            need(sign[0] in (1,-1),'independent root nonzero')
        counts['_'.join((base[1],new[1],status))]+=1
        results.append(dict(key=key,tick=t,a=a,k=k,words=code,centered=base[1],single=new[1],
                    vote=None if new[-1] is None else new[-1][1],final=status,proof=proof,
                    polynomial=new[6],root_check=sign))
    need(not known and sorted(bad)==sorted(data['bad_constructions']),'original inventory')
    return dict(transitions=counts,encodings_rejected=bad,rows=results)
if __name__=='__main__':
    result=dict(synthetic=controls(),grid=oldgrid(),source=digest((HERE/'square.py').read_bytes()))
    print(json.dumps(result,sort_keys=True,indent=2))
