"""Directed integer oracle adapted from the independent Fold verifier. See README."""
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
KIND={k:8 for k in ('coupling','redistributed','carry','pivot','offset','tiny')}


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


def challenge(seed):
    need(2*R*8**(TERMS+1)<factorial(TERMS+1),'Taylor tail')
    cases0=list(cases(seed))
    need(len(cases0)==48 and Counter(r[1]for r in cases0)==KIND,'family balance')
    need(len(set(x[2]for x in cases0))==48 and len(set(x[0]for x in cases0))==48,'identities')
    shape=[]
    labels=[]
    counter=defaultdict(Counter)
    data=[]
    histogram=[]
    grid=[]
    for name,family,b,order in cases0:
        need(len(order)==32 and set(order)==FULL and all(type(i)is int for i in order),'address order')
        groups,fixed=aggregate(b)
        data.append(list(struct.iter_unpack('<5h',b)))
        histogram.append(groups)
        shape.append(len(groups))
        targets={}
        observations={}
        for q in order:
            bounds=intervals(groups,fixed,q)
            record,limits=certify(bounds)
            observations[q]=bounds
            targets[str(q)]=record
            c=counter[family]
            c[record['decision']]+=1
            c['negative_zero_nearest']+=record['words'].count(32768)
            c['exact_ties']+=record['ties']
            c['exact_zero']+=int(limits[1]==0)
            if family=='tiny' and abs(q)==1:
                tiny=[(a,b) for a,b in bounds if 0<max(abs(a),abs(b))<1<<(F-110)]
                need(len(tiny)==2 and sorted(m for m in record['words']if m in(0,32768))==[0,32768],'hidden signs')
                need(record['decision']=='YES','hidden decision')
        labels.append(dict(name=name,family=family,order=order,raw=digest(b),targets=targets))
        grid.append(observations)
    def rec(i,q):
        return labels[i]['targets'][str(q)]
    for i in range(0,8,2):
        a,b=data[i:i+2]
        need([r[0]for r in a]==[r[0]for r in b],'same keys in order')
        need(sorted(r[1:]for r in a)==sorted(r[1:]for r in b),'same vectors')
        for q in FULL:
            need(rec(i,q)['words']!=rec(i+1,q)['words'],'association')
    for i in range(8,16,2):
        need(sorted(data[i])!=sorted(data[i+1]),'different row multisets')
        need(histogram[i]==histogram[i+1],'same sufficient statistics')
        need(grid[i]==grid[i+1]and labels[i]['targets']==labels[i+1]['targets'],'equal answers')
    need(counter['redistributed']['exact_zero']==64,'zero controls')
    need(shape[16:24]==[1,2,3,4,8,16,32,64],'count pattern')
    need(min(x for z in histogram[16].values()for x in z[1:])==-262144,'signed minimum')
    need(max(x for z in histogram[16].values()for x in z[1:])==262144,'signed maximum')
    for i in (16,22,23):
        need(all(rec(i,q)['ties']>=1 for q in FULL),'exact midpoint controls')
    for i in range(24,32,2):
        edits=[(a,b)for a,b in zip(data[i],data[i+1],strict=True)if a!=b]
        need(len(edits)==1,'single row')
        a,b=edits[0]
        need(a[0]==b[0]==0 and sum(x!=y for x,y in zip(a,b))==1,'single field')
        lane=next(k for k in range(4)if a[k+1]!=b[k+1])
        need(abs(a[lane+1]-b[lane+1])==2,'symmetric perturbation')
        for q in FULL:
            u,v=rec(i,q),rec(i+1,q)
            changes=[abs(x-y)for x,y in zip(u['words'],v['words'])]
            need(sum(changes)==changes[lane]==1,'adjacent codes')
            need(u['decision']==v['decision']=='YES','accepted outputs')
    offsets=[]
    for i,q in [(32,1),(34,3),(36,6),(38,7)]:
        for k in (q,-q):
            a,b=rec(i,k),rec(i+1,k)
            need(a['words']==b['words'],'matched nearest')
            need(a['decision']=='YES' and b['decision']=='IMPOSSIBLE','different feasibility')
            offsets.append([i,i+1,k])
    receipt=dict(seed=seed.hex(),rows=labels)
    compact=dict(seed=seed.hex(),streams=48,requests=1536,addresses=32,
         groups=dict(counter),offset_checks=offsets,keys=shape,
         ordered_wire_sha256=digest(b''.join(r[2]for r in cases0)),
         targets_sha256=digest((canon(receipt)+'\n').encode()))
    return compact,receipt


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--seed',default='00'*32)
    args.add_argument('--targets',action='store_true')
    ns=args.parse_args()
    pair=challenge(bytes.fromhex(ns.seed))
    print(canon(pair[int(ns.targets)]))
