"""Reconstruct engineering/frame_test.py's 19 states, using a separate BF16 reducer."""
from pathlib import Path
from hashlib import sha256
from random import Random
import sys
ROOT=Path(__file__).resolve().parents[2]
PINS={'engineering/composition.py':'057d4d23eebe4d154562dc0ffefa470e0f5ed28b197e8a75ab0a74b0035ffafc',
      'engineering/frame_test.py':'3cc889366037130da3e570138da5e1240ea8652b7dfb3dd305e33aae616c36d2',
      'theory/packed_bank.py':'a8dca45948e7a02e1db1760d84826c118bc12c7dfc98e785f793f74f4e354a4b'}
ORIGINAL='8608616aeacd35c5a5740634a82460b3d0cfdfe280a8614d5bc7fa6d64548a84'
for p,h in PINS.items():
    if sha256((ROOT/p).read_bytes()).hexdigest()!=h:raise RuntimeError(p)
sys.path.insert(0,str(ROOT/'engineering'))
import composition as base
import packed_bank
M=1<<144
U=1<<133
Z=(0,)*65

def units(word):
    s=-1 if word&32768 else 1
    k,m=divmod(word&32767,128)
    return s*(m if not k else (128+m)<<(k-1))

def frame19():
    rng=Random(1680177)
    for it,n in enumerate((0,1,2,7,2048,32768,64511,64512,64513,65024,65535,65536)):
        records=[]
        for j in range(7):
            d=(n//7+int(j<n%7))*M
            x=d*U
            special=[0,-x,x,max(0,x-1),min(0,1-x),rng.randint(-x,x)]
            records.append((d,*(rng.randint(-x,x) if i%3 else rng.choice(special) for i in range(64))))
        yield n,it*23,tuple(records)
    for loc in (0,6):
        for s in (-1,1):
            rows=[Z]*7
            rows[loc]=(65536*M,)+64*(s*65536*M*U,)
            yield 65536,255,tuple(rows)
    for _ in range(3):
        records=[]
        count=0
        for _ in range(7):
            v=[0]*65
            for _ in range(4):
                k=144-rng.randrange(145)
                x=[units(rng.randrange(16257)|(rng.getrandbits(1)<<15)) for _ in range(64)]
                c=rng.randrange(1,250)
                count+=c
                d=c<<k
                v=[a+d*b for a,b in zip(v,[1]+x)]
            records.append(tuple(v))
        yield count,0,tuple(records)

def summit(n,t):
    # Reach both maximum ranks at this split with only two legal constant-value rows.
    rows=[Z]*7
    rows[0]=(t*M,)+64*(t*M*U,)
    y=(n-t)*M
    rows[3]=(y,)+32*(-y*U,)+32*(y*U,)
    return n,255,tuple(rows)

def edge():
    for n in (63488,63489,64512,64513,65024,65025,65280,65281,65408,65409,65536):
        yield summit(n,n//2)
    for t in (0,1,28671,28672,32767,36863,36864,65535,65536):yield summit(65536,t)
    yield 448,255,((64*M,*(i*(1<<278)-64*M*U for i in range(64,0,-1))),)*7
    yield 7,255,((M-1,*([U*(M-1),-U*(M-1)]*32)),)*7
    yield 7,0,((M,*(U*M-j-1 for j in range(64))),)*7
    # Stress ordinary algebraic states with nonzero low mass and value digits.
    rng=Random(7676221)
    for n in [9,1023,1024,34101,59999,64512,65535,65536]:
        rows=[]
        for j in range(7):
            t=n//7+int(j<n%7)
            d=rng.randint(t,t*M)
            rows.append((d,-d*U,d*U,*(rng.randint(-d*U,d*U) for _ in range(62))))
        yield n,rng.randrange(256),tuple(rows)
