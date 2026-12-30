"""Open synthetic protocol. Latent coordinates describe an exact 64D Walsh rotation."""
import random
from itertools import product
import json,hashlib

FAMILIES=('coherent','signed','paired')
STOPS=(64,128,256,512)
GAINS=(0,1,2,4,8,16)
SCALES=(1,2)
SEEDS=(22091,22092,22093)
SELECTIONS=6

def rows(f):
    r=random.Random(SEEDS[f])
    out=[]
    for i in range(max(STOPS)):
        a=tuple(r.randint(-8,8) for j in range(3))
        b=[0]*61
        if i<61:b[i]=r.choice((-4,4))
        elif i<64:a=tuple(8*(j==i-61) for j in range(3))
        else:
            for _ in range(r.choice((1,2,3,4))):
                b[r.randrange(61)]+=r.choice((-1,1))
        v=[r.randint(-16,16) for j in range(64)]
        if f==0:v=[r.randint(-9,9)+(-1 if j%2 else 1)*5 for j in range(64)]
        if f==2 and i%2:
            v=[-w for w in out[-1][-1]]
            if i>=64:
                prev=out[-1][0]
                a=tuple(max(-8,min(8,k+r.choice((-1,0,0,1)))) for k in prev)
                # Small value perturbations prevent systematic zero-output ties.
                v[i%64]=max(-16,min(16,v[i%64]+1))
        out.append((a,tuple(b),tuple(v)))
    return out

def queries(f,n):
    r=random.Random(2209400+1000*f+n)
    for draw in range(SELECTIONS):
        p=[1,1,2];r.shuffle(p)
        u=tuple(w*r.choice((-1,1)) for w in p)
        v=tuple(r.randint(-4,4) for j in range(61))
        for T,g in product(SCALES,GAINS):
            yield draw,T,g,tuple(T*k for k in u),v

def walsh(v):
    a=list(v)
    d=1
    while d<64:
        for k in range(0,64,2*d):
            for i in range(k,k+d):a[i],a[i+d]=a[i]+a[i+d],a[i]-a[i+d]
        d*=2
    return tuple(a)

def wire(a,b):
    # Ambient key units 1/128.
    return walsh(tuple(2*j for j in a)+b)

def request(u,v,g):
    # Ambient query units 1/128.
    return walsh(tuple(4*j for j in u)+tuple(g*j for j in v))

def protocol():
    return {'latent_inputs_sha256':hashlib.sha256(json.dumps(
        [(rows(f),[list(queries(f,n)) for n in STOPS]) for f in range(3)],
        separators=(',',':')).encode('ascii')).hexdigest(),
        'stops':STOPS,'gains':GAINS,'radii':SCALES,'seeds':SEEDS,
        'families':FAMILIES,'key_dimensions':64,'value_dimensions':64,
        'draws_per_prefix':SELECTIONS,'queries':len(FAMILIES)*len(STOPS)*len(SCALES)*len(GAINS)*SELECTIONS,
        'tolerance':'1/10','format':'BF16 with gradual underflow'}
if __name__=='__main__':print(json.dumps(protocol(),sort_keys=True,indent=2))
