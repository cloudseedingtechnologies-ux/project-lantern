"""Independent raw-input labeling for the Fold panel. Python standard library."""
from pathlib import Path
from bisect import bisect_left
from collections import Counter,defaultdict
from functools import lru_cache
from hashlib import sha256
from math import factorial
import argparse,json,struct,sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from generate import cases

F=720
L=1<<F
P=896
R=1<<P
TERMS=272
FULL=set(range(-16,17))-{0}
KIND={'random':10,'skew':12,'permuted':8,'rounding':8,'counts':26}


def need(t,why):
    if not t:
        raise ValueError(why)


def canon(obj):
    return json.dumps(obj,separators=(',',':'),sort_keys=True)


def digest(b):
    return sha256(b).hexdigest()


def up(n,d):
    return -(-n//d)


def aggregate(b):
    need(type(b)is bytes and len(b)==20480,'raw length')
    groups=defaultdict(lambda:[0]*5)
    for k,*v in struct.iter_unpack('<5h',b):
        need(-128<=k<=128 and max(map(abs,v))<=128,'raw domain')
        row=groups[k]
        row[0]+=1
        for i,x in enumerate(v,1):
            row[i]+=x
    fixed={}
    for i in range(1,5):
        total=sum(r[i] for r in groups.values())
        if all(r[i]*2048==total*r[0] for r in groups.values()):
            fixed[i]=total<<(F+115)
    return dict(groups),fixed


@lru_cache(None)
def envelope(j):
    # An additive exponent shift of +4 is common to every ratio.
    need(0<=j<=4096,'weighted tick')
    if j==0:
        return R,R
    a=b=R
    for t in range(TERMS,0,-1):
        a=R+a*j//(512*t)
        b=R+up(b*j,512*t)
    return a,b+1


def intervals(g,fixed,q):
    a=[0]*5
    b=[0]*5
    for k,row in g.items():
        u,v=envelope(2048+k*q)
        for i,x in enumerate(row):
            if x>=0:
                a[i]+=u*x
                b[i]+=v*x
            else:
                a[i]+=v*x
                b[i]+=u*x
    need(0<a[0]<=b[0],'denominator')
    out=[]
    for i in range(1,5):
        if i in fixed:
            lo=hi=fixed[i]
        else:
            lo=(a[i]<<(126+F))//(a[0]if a[i]<0 else b[0])
            hi=up(b[i]<<(126+F),a[0]if b[i]>0 else b[0])
            need(hi<0 or lo>0,'unresolved sign')
        need(lo<=hi,'endpoints')
        out.append((lo,hi))
    return out


def decoded(m):
    e,f=divmod(m&32767,128)
    v=(128+f)<<(e-1) if e else f
    return (-v if m&32768 else v)*L


GRID=tuple(decoded(i)for i in range(0x3f82))


def rounded(n):
    i=bisect_left(GRID,abs(n))
    need(i<len(GRID),'overflow')
    tie=False
    if i:
        gap=2*abs(n)-GRID[i-1]-GRID[i]
        tie=not gap
        if gap<0 or (tie and i%2):
            i-=1
    return i+(32768 if n<0 else 0),tie


def score(a,b):
    lo=0 if a<=0<=b else min(abs(a),abs(b))
    return lo*lo,max(a*a,b*b)


def certify(x):
    words=[]
    ties=0
    n0=n1=e0=e1=0
    for a,b in x:
        m,c=rounded(a)
        w,d=rounded(b)
        need(m==w and (a==b or not(c or d)),'ambiguous rounding')
        words.append(m)
        ties+=int(c)
        z=decoded(m)
        u,v=score(a,b)
        n0+=u
        n1+=v
        u,v=score(a-z,b-z)
        e0+=u
        e1+=v
    verdict='YES' if 100*e1<=n0 else 'IMPOSSIBLE' if 100*e0>n1 else 'HOLD'
    need(verdict!='HOLD','ambiguous threshold')
    return dict(words=words,ties=ties,decision=verdict),(n0,n1,e0,e1)


def margin(bounds,outcome,deep):
    # Prove that |relative error - 1/10| lies strictly between two dyadics.
    n0,n1,e0,e1=bounds
    need(0<n0,'nonzero signal')
    if outcome=='YES':
        eps=1<<(128 if deep else 90)
        need(100*eps*eps*e1<(eps-10)**2*n0,'inside distance lower bound')
        eps=1<<(110 if deep else 48)
        need(100*eps*eps*e0>(eps-10)**2*n1,'inside distance upper bound')
    else:
        eps=1<<(128 if deep else 90)
        need(100*eps*eps*e0>(eps+10)**2*n1,'outside distance lower bound')
        eps=1<<(110 if deep else 48)
        need(100*eps*eps*e1<(eps+10)**2*n0,'outside distance upper bound')


def challenge(seed):
    need(2*R*8**(TERMS+1)<factorial(TERMS+1),'Taylor tail')
    bank=list(cases(seed))
    need(len(bank)==64 and Counter(r[1]for r in bank)==KIND,'strata')
    need(len(set(r[2]for r in bank))==64,'duplicate wire')
    need(len(set(r[0]for r in bank))==64,'duplicate name')
    evidence=[]
    counts=defaultdict(Counter)
    proofs={}
    groups={}
    cards=[]
    for name,family,raw,order in bank:
        need(len(order)==32 and set(order)==FULL and all(type(q)is int for q in order),'addresses')
        g,fixed=aggregate(raw)
        groups[name]=g
        cards.append(len(g))
        targets={}
        for q in order:
            x=intervals(g,fixed,q)
            y,z=certify(x)
            targets[str(q)]=y
            proofs[name,q]=z
            counts[family][y['decision']]+=1
            counts[family]['tie_coordinates']+=y['ties']
            counts[family]['negative_zero_nearest']+=y['words'].count(32768)
            counts[family]['zero_vectors']+=int(z[1]==0)
            if family=='rounding' and abs(q)==1:
                need(y['ties']==1 and y['decision']=='YES','signed midpoint controls')
        evidence.append(dict(name=name,family=family,raw=digest(raw),order=order,targets=targets))
    pair_receipts=[]
    def physical(b):
        return sorted(struct.iter_unpack('<5h',b))
    def nonzero(b):
        return [row for row in physical(b) if any(row[1:])]
    for i in range(22,30,2):
        need(physical(bank[i][2])==physical(bank[i+1][2]),'row permutation')
        need(evidence[i]['targets']==evidence[i+1]['targets'],'permutation identities')
    for i in range(38,64,2):
        A,B=evidence[i:i+2]
        g,h=groups[A['name']],groups[B['name']]
        need(nonzero(bank[i][2])==nonzero(bank[i+1][2]),'nonzero rows')
        need(set(g)==set(h)==set(range(-128,129)),'dense support')
        need(all(g[k][1:]==h[k][1:] for k in g),'sums')
        diff={k:g[k][0]-h[k][0]for k in g}
        order=next(d for d in range(257) if sum(x*k**d for k,x in diff.items()))
        need(order==17 if i==38 else order in (6,7),'count moments')
        j=1+(i-38)//2
        contact=[]
        for q in [j,-j]:
            a,b=A['targets'][str(q)],B['targets'][str(q)]
            if a['words']==b['words']and a['decision']!=b['decision']:
                for r,v in [(A,a),(B,b)]:
                    margin(proofs[r['name'],q],v['decision'],j==1)
                contact.append(q)
        need(len(contact)==1,'designated contact')
        pair_receipts.append([A['name'],B['name'],contact[0],order])
    need(counts['permuted']['zero_vectors']>=64,'exact zeros')
    need(min(cards)==1 and max(cards)==257,'occupancy')
    targets=dict(seed=seed.hex(),rows=evidence)
    compact=dict(seed=seed.hex(),streams=64,calls=2048,queries=32,
        power_bits=P,degree=TERMS,coordinate_bits=F,groups=dict(counts),
        pairs=pair_receipts,keys=cards,targets_sha256=digest((canon(targets)+'\n').encode()),
        wires_sha256=digest(b''.join(r[2]for r in bank)))
    return compact,targets


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--seed',default='00'*32)
    parser.add_argument('--targets',action='store_true')
    a=parser.parse_args()
    result=challenge(bytes.fromhex(a.seed))
    print(canon(result[1 if a.targets else 0]))
