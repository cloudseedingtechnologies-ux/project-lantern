"""Last 32 cases after the symmetry/compression refinements. No per-row tuning."""
from random import Random
def cases():
    for kind in ['simplex-jitter','irregular','common-jitter','signed-credit']:
        for seed in range(8):
            n=16; rng=Random('frozen/2026/12/27/'+kind+'/'+str(seed))
            c=[0]*16
            if kind=='simplex-jitter':
                u=[[(16*(i==j)-1)*100+rng.randrange(-2,3) for j in range(16)] for i in range(16)]
                v=[rng.randrange(-2,3) for j in range(16)]
                a=6400+(seed%2)*200
            else:
                u=[[rng.randint(-2,2) for _ in range(64)] for _ in range(n)]
                v=[rng.randint(-1,1) for _ in range(64)]
                a=67 if seed%2 else 60
                if kind=='common-jitter':
                    for i in range(n):u[i][0]=(4+seed//2)*rng.choice([-1,1])
                    a=16*(4+seed//2)+(seed%2)*20
                if kind=='signed-credit':
                    c=[rng.choice([-1,1]) for _ in range(16)]
            yield dict(id=f'final-{kind}-{seed}',v0=v,u=u,a=a,c=c,family=kind),None,None
