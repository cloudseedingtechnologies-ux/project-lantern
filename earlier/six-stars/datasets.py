"""Rebuild the earlier Lantern fixtures and a clearly separate new stress suite."""
from pathlib import Path
import csv,random,math,json,sys
D=Path(__file__).resolve().parent/'data'

def centered(ident,pages,kind):
    d=len(pages[0][2])
    v=[0]*d
    a=0; c=[]; u=[]
    for l,h,x,b in pages:
        a+=(l+h)*b
        for j,y in enumerate(x): v[j]+=(l+h)*y
        if h>l:
            u.append([(h-l)*y for y in x])
            c.append((h-l)*b)
    return dict(id=ident,a=a,v0=v,u=u,c=c,family=kind)

def archive():
    with (D/'held.csv').open() as stream:
        for i,row in enumerate(list(csv.reader(stream))[1:]):
            A,k,j,l,m,r,b=map(int,row)
            yield centered('held-%03d'%i,[(2*A,2*A,[-1,0],10),(l,2,[k,0],10-j),(b,2,[0,m],10-r)],'orthogonal'),True,None
    with (D/'many.csv').open() as stream:
        for i,row in enumerate(csv.DictReader(stream)):
            n=int(row['n']); rng=random.Random(int(row['seed'])); kind=row['kind']
            A=int(row['A']); dirs=rng.sample(range(1,64),n)
            pages=[(2*A,2*A,[-1]*64,80)]
            for t in range(n):
                l=rng.randrange(2); k=rng.choice((16,24,32,48,64)); h=8*rng.choice((10,6,-2))
                s=rng.choice((-1,1))
                if kind=='orth':x=[s*k*(-1)**((j&dirs[t]).bit_count()&1) for j in range(64)]
                elif kind=='opposed' and t%2:x=[-v if rng.randrange(12) else v for v in pages[-1][2]]
                elif kind=='cone':x=[s*k*(-1 if rng.randrange(10)==0 else 1) for _ in range(64)]
                else:x=[rng.choice((k,-k)) for _ in range(64)]
                pages.append((l,2,x,h))
            yield centered('many-%04d'%i,pages,kind),bool(int(row['safe'])),None
    for i,r in enumerate(json.loads((D/'stress.json').read_text())['rows']):
        n=r['n']; rng=random.Random(r['seed']); cols=[]
        for j in range(64):
            col=[1]*(n//2)+[-1]*(n//2)
            rng.shuffle(col); cols.append(col)
        pages=[(1,1,[0]*64,r['H'])]+[(0,1,v,0) for v in zip(*cols)]
        exact=4*(r['maxnorm2']-r['H']**2)
        yield centered('stress-%02d'%i,pages,'balanced'),exact<=0,exact

def profiles():
    for family in ('mixed','common'):
      for n in [12,16]:
        for index in range(6):
            rng=random.Random('Astra-256-%s-%s-%s'%(family,n,index))
            c=[rng.randint(-2,2) for i in range(n)]
            v=[rng.randrange(-2,3) for j in range(64)]
            u=[[rng.randint(-4,4) for j in range(64)] for i in range(n)]
            if family=='common':
                for i in range(n):u[i][0]=rng.choice((-1,1))*(6+index*3)
            yield dict(id='probe-%s-%d-%02d'%(family,n,index),family=family,a=0,u=u,c=c,v0=v)

def threshold(x):
    # Offline fixture design only. Find max ceil(||v||) - c.s by direct updates.
    u=x['u'];c=x['c'];n=len(c); v=[z-sum(col) for z,col in zip(x['v0'],zip(*u))]
    shift=-sum(c); m=sum(a*a for a in v); best=0; b=0
    for t in range(1<<n):
        if t:
            f=t&-t; j=f.bit_length()-1; b^=f
            inc=2 if b&f else -2
            shift+=inc*c[j]
            for i,a in enumerate(u[j]):
                old=v[i]; v[i]+=inc*a; m+=v[i]*v[i]-old*old
        best=max(best,math.isqrt(m-1)+1-shift if m else -shift)
    return best

def probes():
    thresholds=json.loads((D/'thresholds.json').read_text())
    for x in profiles():
        for k in [0,-1,1]:
            yield dict(x,id=x['id']+('%+d'%k),a=thresholds[x['id']]+k),k>=0,None

def independent():
    for row in (D.parent/'independent/holdout.jsonl').read_text().splitlines():
        yield json.loads(row),None,None

def examples():
    yield from archive()
    yield from probes()
    yield from independent()

if __name__=='__main__':
    print(json.dumps({x['id']:threshold(x) for x in profiles()},sort_keys=True,indent=1))

def hard():
    n=16
    for eps in (0,1):
        for a in (63,64,65):
            yield dict(id=f'simplex-{eps}-{a}',family='simplex',a=a,c=[0]*n,
                       v0=[eps]+[0]*(n-1),u=[[16*(i==j)-1 for j in range(n)] for i in range(n)]),None,None
