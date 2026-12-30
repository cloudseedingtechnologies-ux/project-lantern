"""Predeclared occupancy scan under EE3.1. Physical values vary even at one key."""
import math,struct,random
JSET=(24,*range(60,69),128)
F=('cluster','scatter','cancel')
def draw(seed):
    rng=random.Random(int(seed,16))
    for j in JSET:
        for family in F:
            rows=[]
            if family=='cluster':
                first=rng.randrange(-128,130-j)
                ks=list(range(first,first+j))
            elif family=='scatter':
                ks=sorted(rng.sample(range(-128,129),j))
            else:
                # Shared 13th difference, all four lanes have independent signs.
                first=rng.randrange(-128,116)
                block=list(range(first,first+14))
                ks=block+rng.sample([k for k in range(-128,129) if k not in block],j-14)
                signs=[rng.choice((-1,1))for _ in range(4)]
                for i,k in enumerate(block):
                    n=4*math.comb(13,i)
                    while n:
                        x=min(n,128)
                        rows.append((k,*[(-1)**(13-i)*x*s for s in signs]))
                        n-=x
                for k in ks[14:]:rows.append((k,0,0,0,0))
                while len(rows)<2047:
                    k=rng.choice(ks)
                    v=[rng.randrange(-128,129)for _ in range(4)]
                    rows.extend([(k,*v),(k,*[-x for x in v])])
                if len(rows)==2047:rows.append((rng.choice(ks),0,0,0,0))
            if family!='cancel':
                for k in ks+rng.choices(ks,k=2048-j):
                    rows.append((k,*[rng.randrange(-128,129)for _ in range(4)]))
            rng.shuffle(rows)
            qs=list(range(-16,0))+list(range(1,17))
            rng.shuffle(qs)
            if len(rows)!=2048 or len(set(t[0]for t in rows))!=j:raise ValueError('support')
            yield j,family,b''.join(struct.pack('<5h',*t)for t in rows),tuple(qs)
