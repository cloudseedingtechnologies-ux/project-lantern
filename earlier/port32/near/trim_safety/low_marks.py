"""Exact controlled 6-mark example that uses the Q250 extension."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scan import poly, multiply, embed
from fixtures import build, raw, ROM
import trim_ref


def data(h=6, u=26, n=27, multiplier=1, side=41, copies=1):
    a=[multiplier*x for x in embed(multiply(poly(n),h,u))]
    b=embed(poly(side))
    cols=[a]*copies+[b]*(4-copies)
    if not 1<=copies<=4 or max(map(abs,a+b))>1024:
        raise ValueError("outside physical range")
    rows=[]
    for key,values in enumerate(zip(*cols,strict=True),-128):
        shares=[divmod(t,8) for t in values]
        for j in range(8):
            rows.append((key,*[(-1)**i*(s+(j<r)) for i,(s,r) in enumerate(shares)]))
    return raw(rows)


def main():
    import hashlib
    for copies in range(1,5):
        buf=data(copies=copies)
        old,packet=build(buf)
        results=trim_ref.layout(buf,packet,ROM)
        d=packet[2]>>4
        print(copies,hashlib.sha256(buf).hexdigest(),packet[0],packet[1],d)
        print([q for q,r in results.items() if r[0][1]!=3], [r[1] for r in results[8]])
        if d:
            print(list(packet[241:265]))
        print([trim_ref.vote(*r)[1] for r in results[8]])
        print('old packet',hashlib.sha256(old).hexdigest())
        print('new packet',hashlib.sha256(packet).hexdigest())


if __name__=='__main__':main()
