"""Separate final stress tests. Geometry and deck chosen after the simplex diagnosis."""
from random import Random
def cases():
    n=16
    for kind in ['relabeled','tilted','blocks','near-common','near-dense','biased']:
        for seed in (193,197,199,211):
            r=Random(10000*seed+len(kind))
            s=[r.choice((-1,1)) for i in range(n)]
            c=[0]*n
            if kind in ('tilted','relabeled','blocks'):
                u=[[s[i]*(n*(i==j)-1) for j in range(n)] for i in range(n)]
                if kind=='tilted':
                    for i in range(4):u[r.randrange(n)][i]+=r.choice((-1,1))
                if kind=='blocks':
                    u=[[s[i]*(8*(i==j)-1) if i//8==j//8 else 0 for j in range(n)] for i in range(n)]
                v=[r.randint(-1,1) for _ in range(n)];a=64 if kind!='blocks' else 32
            else:
                u=[[r.randint(-6,6) for j in range(64)] for i in range(n)]
                v=[r.randrange(-1,2) for i in range(64)]
                if kind=='near-common':
                    for i in range(n):u[i][0]=s[i]*14
                if kind=='biased':c=[r.randint(-3,3) for i in range(n)]
                a=246 if kind=='near-common' else 180
            yield dict(id=f'last-{kind}-{seed}',family=kind,v0=v,a=a,u=u,c=c),None,None
