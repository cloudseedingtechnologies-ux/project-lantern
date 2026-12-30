"""Post-score transformations that retain every physical row after projection."""
from collections import defaultdict
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ridge'))
import pair
def redirect(rows,b,count,flip=False):
    # At query (1,b), the before and after keys have the same projected
    # coordinate. Only the perpendicular contributions of empty rows change.
    groups=defaultdict(lambda:[0,0,0,0,0])
    for x,y,*v in rows:
        point=groups[x];point[0]+=1
        for i,z in enumerate(v,1):point[i]+=z
    out=[];available=[]
    for x,(n,*v) in sorted(groups.items()):
        while any(v):
            part=[max(-128,min(128,j))for j in v]
            out.append((x,0,*part))
            v=[a-z for a,z in zip(v,part)]
            n-=1
        if n<0:raise ArithmeticError('minimal packing')
        available.extend([x]*n)
    # Physical moved rows cycle among legal offsets 1..8 of either sign.
    for i,x in enumerate(available):
        move=0
        if i<count:
            direction=(-1 if x<0 else 1)*(1 if b>0 else -1)
            move=direction*(1+(i*5)%8)
        out.append((x-b*move,move,0,0,0,0))
    if count>len(available)or len(out)!=2048 or any(abs(k)>128 for t in out for k in t):
        raise ArithmeticError((count,len(available)))
    if flip:out=[(-y,x,a,-d,c,-b0)for x,y,a,b0,c,d in out]
    return tuple(out)
def generate():
    for _,side,rows in pair.generate():
        if _[-1]!='1':continue
        for b,n,flip in [(1,5,False),(7,64,False),(-9,256,True),(15,1200,False)]:
            q=(-b,1) if flip else(1,b)
            yield side+str(n),'off_axis',redirect(rows,b,n,flip),q
