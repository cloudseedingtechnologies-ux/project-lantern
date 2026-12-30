from runpy import run_path
from pathlib import Path
from collections import Counter
globals().update({k:v for k,v in run_path(str(Path(__file__).with_name('relative_trials.py'))).items() if not k.startswith('__')})
PITCH=3
def capacity():
    return tuple(2+(0<abs(i)<=14) for i in range(-127,128))
def roots():
    return tuple((a,b) for a in range(1,4) for b in range(-3,4) if sorted(map(abs,(a,b,a+b)))==[1,2,3])
def ghost():
    positions={(3,6):1}
    for a,b in roots():
        nxt=Counter()
        for (x,y),w in positions.items():
            nxt[x+b,y-a]+=w
            nxt[x,y]-=w
        positions=nxt
    return tuple((x,y,w) for (x,y),w in sorted(positions.items()) if w)
def orb(x,y):
    for _ in range(6):
        yield x,y
        yield y,x
        x,y=x-y,x
def axis():
    for i,t in enumerate(capacity(),-127):
        for x,y in ((i,0),(0,i),(i,i)):
            yield x,y,t
    yield 0,0,2
    for x,y in orb(89,23):
        for i,j,w in ghost():
            yield x+i,y+j,1
def denom(q):
    a,b=q
    proj=Counter()
    for x,y,n in axis():
        proj[a*x+b*y]+=n
    radius=max(proj)
    assert radius==-min(proj)
    return measure(tuple(proj[i] for i in range(-radius,radius+1)))
def weight(seq):
    return sum(value(tuple(p*h for h in seq)) for p in (1,2,3))
def adjust(W,r,k):
    # Use the dominant frequency to propose, correct weights before choosing.
    picks=proposals(W,r,k)
    result=[]
    for _,_,recipe in picks[:32]:
        mass=weight(runs(*recipe[:3])+recipe[3:])
        result.append((abs(r-mass),mass,recipe))
    return sorted(result)
def run():
    src=Path(__file__).with_name('relative.py').read_text().split('if __name__')[0]
    src=src.replace('S[h]//Q','S[h*3]//Q').replace('S[u]*S[v]','S[u*3]*S[v*3]').replace('S[lo]','S[3*lo]').replace('S[hi]','S[3*hi]').replace('S[k]','S[3*k]').replace('def nearest','def proposals').replace('bisect_left(S,','bisect_left(S3,').replace('nearest(W,target,kind)','adjust(W,target,kind)')
    scope={'adjust':adjust}
    exec(src,scope)
    scope['S3']=scope['S'][::3]
    globals()['proposals']=scope['proposals']
    D=denom((1,2))
    assert all(denom(q)==D for q in roots())
    for h in ((17,11,7,3,1),(17,10,7,4,3),(16,10,7,3,1),(16,11,6,3,1)):
        p=pad(255,prod(h))
        c=tuple(128*m-abs(a) for m,a in zip(capacity(),p))
        target=820-log2(weight(runs(*h)))
        print('spec',h,sum(h),'target',target,'cap',min(c))
        for d in (9,11):
            f,g,r=scope['fit'](c,(D*10//d)>>126,round(target+7))
            print('symmetric cap',max(abs(x)-m for x,m in zip(g,c)))
if __name__=='__main__':run()
