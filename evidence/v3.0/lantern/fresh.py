"""Post-freeze cohort. No output-conditioned selection. One draw, five families."""
import random,struct,math
def panel(seed):
    rng=random.Random(int(seed,16))
    def order(rows):
        if len(rows)!=2048:raise ValueError('row count')
        rng.shuffle(rows)
        return b''.join(struct.pack('<5h',*v) for v in rows)
    def anykey():return rng.randint(-128,128)
    def cancel(rows,numkeys):
        # Add zero-sum pairs at equal keys for exact cancellation.
        while len(rows)+1<2048:
            k=rng.choice(numkeys)
            v=[anykey() for _ in range(4)]
            rows.extend([(k,*v),(k,*[-t for t in v])])
        if len(rows)<2048:rows.append((rng.choice(numkeys),0,0,0,0))
    for kind in ['difference','near_unit','midpoint','null','wide']:
        for n in range(32):
            rows=[]
            if kind in ('difference','near_unit'):
                deg=rng.choice([12,13,14,15]) if kind=='difference' else 13
                keys=[anykey() for _ in range(3)]
                signs=[rng.choice([-1,1]) for _ in range(4)]
                for s in range(4):
                    start=rng.randint(-128,128-deg)
                    mult=rng.randint(1,min(6,500*128//(1<<deg))) if kind=='difference' else 4
                    for j in range(deg+1):
                        val=math.comb(deg,j)*mult
                        while val:
                            t=min(128,val);val-=t
                            v=[0]*4;v[s]=t*signs[s]*(-1)**(deg-j)
                            rows.append((start+j,*v))
                cancel(rows,keys)
            elif kind=='midpoint':
                # One key. Per lane choose a BF16 midpoint in [1/2,1].
                k=anykey()
                total=[rng.choice([-1,1])*(257+2*rng.randrange(128))*512 for _ in range(4)]
                qr=[divmod(t,2048) for t in total]
                rows=[(k,*[a+(i<b) for a,b in qr])for i in range(2048)]
            elif kind=='null':cancel(rows,[anykey() for _ in range(8)])
            else:rows=[tuple(anykey() for _ in range(5)) for _ in range(2048)]
            yield kind,kind+'-%02d'%n,order(rows)
