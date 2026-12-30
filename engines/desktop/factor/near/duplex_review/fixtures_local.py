"""Bounded physical controls. Finite differences inherited from Lens, Port32 and Trim safety studies."""
import struct

FACTORS = (1,2,3,5,7,4,11,9,13,1,8,12,10,6,2,3,5,7,1,4,3,9,6,2,8,4,5,1,11,7,3,13,5,2,1,8,10,11,9,2,3)
def poly(n):
    p = [1]
    for k in FACTORS[:n]:
        p = [x-y for x,y in zip([0]*k+p,p+[0]*k)]
    return p

def raw(p, mask=0, start=None, base=0, mirror=False, holes=()):
    j = (128-len(p)//2) if start is None else start
    assert 0<=j<=256-len(p)
    counts=[8]*256
    for h in holes:
        counts[128]+=counts[h]
        counts[h]=0
    out=bytearray()
    for k,n in enumerate(counts):
        v = base+(p[k-j] if j<=k<j+len(p) else 0)
        if not n:
            assert not v
            continue
        a,r = divmod(v,n)
        for row in range(n):
            u = a + (row<r)
            assert abs(u)<=128
            out += struct.pack('<5h',128-k if mirror else k-128,
                               *(0 if mask>>i&1 else (-1)**i*u for i in range(4)))
    return bytes(out)

def cases():
    for i in range(16):
        yield 'mixed_'+str(i), raw(poly(30),i)
    p=poly(35)
    five=[4*x-2*y for x,y in zip(p+[0]*24,[0]*24+p)]
    asym=[2*x-y for x,y in zip(p+[0]*22,[0]*22+p)]
    p=poly(27)
    six=[6*(a+c)-13*b for a,b,c in zip(p+[0]*52,[0]*26+p+[0]*26,[0]*52+p)]
    for sign in [False,True]:
        yield 'asym_'+str(int(sign)),raw(asym,0,start=20,mirror=sign)
        yield 'five_'+str(int(sign)),raw(five,12,mirror=sign)
        yield 'six_'+str(int(sign)),raw(six,8,mirror=sign)
        yield 'holes_'+str(int(sign)),raw(poly(30),8,mirror=sign,holes=(0,1,3,244,253,254,255))
    p=poly(36)
    for i,(k,a,b) in enumerate(((10,1,1),(48,5,6))):
        c=[a*u-b*v for u,v in zip([0]*k+p,p+[0]*k)]
        yield 'mid_'+str(i),raw(c,14,0,257)
    yield 'range',struct.pack('<5h',0,128,-128,1,-1)*2048
    yield 'boundary',struct.pack('<5h',128,128,-128,0,1)*1024+struct.pack('<5h',-128,-128,128,0,0)*1024
    yield 'cancel',struct.pack('<10h',0,128,-128,1,1,0,-128,128,-1,-1)*1024
