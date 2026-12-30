"""Synthesise compressed moment exchange templates by a span recurrence."""
from collections import defaultdict
from pathlib import Path
from bisect import bisect_right
from functools import lru_cache
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import generate as G

def shifts(p,t):
    return [x-y for x,y in zip([0]*t+p,p+[0]*t)]

def positives(p):
    return sum(map(abs,p))//2

def structures():
    base={():[1]}
    for j in range(1,22):
        sources=[]
        for steps,p in base.items():
            for t in range(steps[-1] if steps else 1, min(26,257-len(p))+1):
                b=shifts(p,t)
                c=positives(b)
                if c>100:continue
                sources.append((c,steps+(t,),b))
        if not sources:break
        sources.sort()
        base={s:p for c,s,p in sources[:280]}
        for c,s,p in sources[:600]:yield c,s,p

def points(q):
    D=G.weights(q)
    out=defaultdict(dict)
    for c,s,p in structures():
        cap=257-len(p)
        for j in sorted(set([0,cap//4,cap//2,cap*3//4,cap])):
            v=G.mass(p,D[j:j+len(p)])
            if v<=0:continue
            out[c][v]=(s,j)
    return {c:(sorted(a),a)for c,a in out.items()}

def plan(q,source,delta,limit=1500):
    goal=G.weights(q)[-1]-G.weights(q)[-2]
    guard=delta//2048
    layers=[delta-2*guard]
    parent={}
    count=0
    while layers[-1]<goal and count<limit:
        count+=1
        nxt=layers[-1]
        for c,(vs,tags)in source.items():
            if c>count:continue
            f=layers[count-c]
            k=bisect_right(vs,f)-1
            if k<0:continue
            if f+vs[k]>nxt:
                nxt=f+vs[k]
                parent[count]=(count-c,tags[vs[k]])
        layers.append(nxt)
    if layers[-1]<goal:return None
    result=[]
    while count:
        if count in parent:
            count,p=parent[count]
            result.append(p)
        else:count-=1
    return layers,result[::-1]

if __name__=='__main__':
    q=int(sys.argv[1])if len(sys.argv)>1 else 1
    source=points(q)
    winner=None
    for c,(vs,_) in sorted(source.items()):
        for v in vs[:1]:
            h=math.log2(v)-640
            p=plan(q,source,v,1740-c)
            if p and (winner is None or h<winner):
                winner=h
                print(c,round(h,3),len(p[0])-1,len(p[1]),_[v])
