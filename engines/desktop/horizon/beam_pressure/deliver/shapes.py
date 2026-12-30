"""Deterministic valid synthetic wires for pressure testing. No source data files."""
from pathlib import Path
from collections import Counter
from functools import lru_cache
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mirror import oldb,check,spec,digest
wave=lru_cache(None)(oldb.wave)
TERMS= [(16, 8, 324, 1), (18, 32, 151, 2), (20, 256, -159, -2), (22, 512, -271, 1), (24, 48, -143, 1), (26, 128, -496, 2), (28, 3, -72, -1), (31, 256, -218, -2)]
REPEAT= (-299, -291, -257, -246, -234, -227, -226, -221, -213, -212, -208, -205, -200, -199, -195, -194, -187, -81, -80, -78, -68, -67, -67, -65, -64, -57, -55, -55, -54, -54, -53, -52, -51, -47, -45, -44, -42, -41, -40, -40, -39, -34, -32, -28, -27, -26, -25, -22, -21, -19, -17, -16, -15, -15, -15, -14, -13, -13, -10, -10, -4, -3, -3, -2, -2, -1, 3, 5, 8, 10, 10, 11, 18, 23, 24, 30, 35, 48, 86, 94, 96, 98, 99, 100, 103, 107, 109, 111, 112, 113, 116, 120, 122, 126, 129, 131, 139, 144, 152, 157, 217, 230, 243, 244, 275, 288, 379, 406, 418, 419, 431)

def extended(n,side,kind):
    count=Counter(range(-512,512));count.update(REPEAT);count[0]+=2048-count.total()
    v=Counter()
    for d,h,k,f in TERMS:
        for j,x in enumerate(wave(d),k):
            w=f*x*(-1)**d
            v[j+h]+=w;v[j]-=w
    columns=[]
    shifts={31:(349,348,346,342),32:(348,347,345,341),33:(338,337,334,331)}
    for col,k in enumerate(shifts[n]):
        if kind=='thin' and col:
            z=Counter()
            # All remain mathematically nonzero. Each occupies <=164 sites.
            for i,t in enumerate(wave(32),-510+250*(col-1)):z[i]=t*(-1)**col
        else:
            z=v.copy()
            for i,t in enumerate(wave(n),k):z[i]+=side*t*(-1)**n
            if col&1:z=Counter({i:-t for i,t in z.items()})
        check(set(z)<=set(count),'column range')
        columns.append(z)
    out=[]
    for i,c in count.items():
        a=(i+7)//15;b=i-a*15
        qr=[divmod(z[i],c)for z in columns]
        for j in range(c):out.append((a,b,*(q+int(j<t)for q,t in qr)))
    return out
def prior_wire(n,side):
    if n!=33:return oldb.wire(n,side)
    v=Counter()
    for (d,h),k,f in oldb.TERMS:
        for j,x in enumerate(wave(d),k):
            w=f*x*(-1)**d
            v[j+h]+=w;v[j]-=w
    for j,x in enumerate(wave(n),267):v[j]-=side*x
    rows=[]
    for i,c in oldb.C.items():
        a=(i+7)//15;b=i-a*15
        q,h=divmod(v[i],c)
        for j in range(c):rows.append((a,b,q+int(j<h),0,0,0))
    return rows
def shapes():
    for n in (32,31,33):
        for side in (-1,1):
            prior=prior_wire(n,side)
            four=[(a,b,v,-v,v,-v)for a,b,v,*_ in prior]
            sparse=prior.copy()
            for j in range(2):
                i=next(k for k,t in enumerate(sparse)if t[:2]==(0,0) and not t[3])
                sparse[i]=(j,-15*j,sparse[i][2],*(3*[1-2*j]))
            for kind,rows in [('one',prior),('four',four),('cancel',sparse),
                  ('thin',extended(n,side,'thin')),('distinct',extended(n,side,'distinct'))]:
                name='%s_%d_%s'%(kind,n,'minus'if side<0 else 'plus')
                check(len(rows)==2048 and all(len(z)==6 and max(map(abs,z))<=128 for z in rows),'wire '+name)
                yield name,rows,(15,1),'YES'if side<0 else 'IMPOSSIBLE'
def raw_shapes():
    for name,rows,q,t in shapes():yield name,spec.old.pack(rows),q,t
if __name__=='__main__':
    print(json.dumps({name:digest(raw)for name,raw,_,_ in raw_shapes()},indent=2,sort_keys=True))
