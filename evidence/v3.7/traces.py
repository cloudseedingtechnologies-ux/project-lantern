"""Pre-draw offer generator. The operation count never depends on answer labels."""
from hashlib import sha256
from pathlib import Path
import json,random
R=Path(__file__).resolve().parent
traces=('jitter','waves','surge','rush')
def gen(p,regime):
    seed=bytes.fromhex(json.loads((R/'fresh/draw.json').read_text())['seeds'][p-1])
    r=random.Random(int.from_bytes(sha256(b'EE37\0'+seed+regime.encode()).digest(),'big'))
    rem=0;t=0;fast=False
    order=[]
    for i in range(32768):
        if not order:
            order=list(range(3072));r.shuffle(order)
        if rem==0:
            hot=32*r.randrange(96);fast=not fast
            if regime=='waves':rem=r.randint(1630,2420) if fast else r.randint(700,1250)
            if regime=='surge':rem=r.randint(2600,4300) if fast else r.randint(1600,2600)
            if regime=='rush':rem=r.randint(200,500)
            if regime=='jitter':rem=r.randint(80,240)
        if regime=='jitter':gap=r.choice((1,2,2,3))
        elif regime=='waves':gap=r.choice((1,1,1,2)) if fast else r.choice((2,3,3,4))
        elif regime=='surge':gap=r.choice((1,1,2)) if fast else r.choice((3,4,5,7))
        elif regime=='rush':gap=r.choice((1,1,1,2,2,3))
        else:raise ValueError(regime)
        if i:t+=gap
        yield t, hot+r.randrange(32) if regime in ('waves','rush') and r.randrange(5) else order.pop()
        rem-=1
