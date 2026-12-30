"""Astra EE3.2, single draw. Twelve scalar families, no outcome inputs or filtering."""
import random, hashlib, struct, math

Q=tuple(range(-16,0))+tuple(range(1,17))
FAMILIES=('broad','narrow','rim','unique','shared','reversal','tie','null','threshold','underflow','mixed','near_tie')

def gen(seed,tag):
    return random.Random(int.from_bytes(hashlib.sha256(b'EE32/panel/'+tag.encode()+b'/'+seed).digest(),'big'))

def polynomial(gaps):
    a=[1]
    for gap in gaps:
        a=[x-y for x,y in zip([0]*gap+a,a+[0]*gap)]
    return a

def matrix(r,f,i):
    def sign():return r.choice((-1,1))
    def vector():return [r.randint(-128,128)for _ in range(4)]
    pop=range(-128,129)
    if f in ('broad','narrow','rim','unique','shared','reversal'):
        j={'broad':257,'narrow':i+1,'rim':(60,61,62,63,64,65,66,68)[i],
           'unique':245+i,'shared':65+19*i,'reversal':191}[f]
        if f=='narrow' or (f=='rim' and i%2):
            t=r.randint(-128,129-j)
            keys=list(range(t,t+j))
        else:keys=r.sample(pop,j)
        keys+=r.choices(keys,k=2048-j)
        if f in ('broad','narrow','rim'):return [(k,*vector())for k in keys]
        if f=='reversal':
            return [((-k if i%2 else k),k,127 if k%3 else -127,*vector()[:2])for k in keys]
        # Deliberately unique or highly reused signed coefficient vectors.
        counts={k:0 for k in keys}
        for k in keys:counts[k]+=1
        bank=[vector()for _ in range(2+i)]
        out=[]
        for k,n in counts.items():
            if f=='unique':
                # First key tick contributes a different signed total at every key.
                out.append((k,k,*vector()[:3]))
                out.extend((k,0,*vector()[:3])for _ in range(n-1))
            else:
                # Reuse exact signed sums despite different physical multiplicities.
                v=r.choice(bank)
                out.append((k,*v))
                out.extend((k,0,0,0,0)for _ in range(n-1))
        return out
    if f=='tie':
        # Independent signed quarter ticks in the upper BF16 binade, both parities.
        totals=[sign()*(257+2*r.randrange(127)) for _ in range(4)]
        keys=r.sample(pop,17+31*i)
        return [(k,*[x//4+int((l+m)%4<x%4)for m,x in enumerate(totals)])
                for k in keys+r.choices(keys,k=512-len(keys)) for l in range(4)]
    if f=='null':
        out=[]
        keys=r.sample(pop,11+i*29)
        for k in keys+r.choices(keys,k=1024-len(keys)):
            v=vector()
            w=[-x for x in v]
            if i%2:w[3]=v[3]
            out.extend([(k,*v),(k,*w)])
        return out
    if f=='threshold':
        # Move spare denominator mass either side of two subnormal error boundaries.
        gaps=[1]*13
        coeff=[4*x for x in polynomial(gaps)]
        far=(60,62,64,66,-54,-56,-58,-60)[i]
    elif f=='underflow':
        gaps=list(range(1,14+i))
        coeff=polynomial(gaps)
    elif f=='mixed':
        gaps=[1]*(11+i%4)+[2+i%3,3+i%5]
        coeff=polynomial(gaps)
    elif f=='near_tie':
        gaps=list(range(1,11+i))
        coeff=polynomial(gaps)
    else:raise ValueError(f)
    out=[]
    sx=[sign()for _ in range(4)]
    shift=r.randint(-50,50) if f=='threshold' else r.randint(-128,129-len(coeff))
    def emit(k,t):
        if f=='near_tie':
            # Four copies at exactly 257/4 ticks, with an integer perturbation.
            for j in range(4):out.append((k,sx[0]*(64+(j==0)+(t if j==0 else 0)),
                    sx[1]*(64+(j==0)-(t if j==0 else 0)),sx[2]*t,sx[3]*64))
        elif f=='underflow' and i%2:out.append((k,t*sx[0],t*sx[1],0,sx[3]*31))
        else:out.append((k,*[x*t if j<=i%4 else 0 for j,x in enumerate(sx)]))
    for d,a in enumerate(coeff):
        while a:
            t=max(-60,min(60,a)) if f=='near_tie' else max(-128,min(128,a))
            emit(shift+d,t)
            a-=t
    if len(out)>2048:raise ValueError('coefficient cost')
    while len(out)<2048:
        if f=='threshold':k=shift+far
        elif f=='mixed':k=r.choice((shift,shift+len(coeff)-1,r.choice(pop)))
        else:k=r.choice(pop)
        emit(k,0)
    return out

def streams(seed:bytes):
    if type(seed)is not bytes or len(seed)!=32:raise ValueError('32 byte seed')
    for family in FAMILIES:
        for i in range(8):
            name=family+'%02d'%i
            tag=family+'%02d'%(i//2)if family=='reversal'else name
            rows=matrix(gen(seed,'rows/'+tag),family,i)
            if len(rows)!=2048 or any(min(r)<-128 or max(r)>128 for r in rows):raise ValueError(name)
            gen(seed,'order/'+name).shuffle(rows)
            order=list(Q)
            gen(seed,'queries/'+name).shuffle(order)
            yield name,family,b''.join(struct.pack('<5h',*r)for r in rows),tuple(order)
