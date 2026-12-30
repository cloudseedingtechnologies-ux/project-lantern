"""Offline proof constants and independent accounting of the 656-bit retry.
Uses direct integer arithmetic, without importing the reader, RTL or the meter.
"""
from collections import Counter
from functools import cache
from math import factorial
from fractions import Fraction

CAP = 24576
B = 1 << 328
UNIT = B * B
PRICE = {k:1 for k in 'Add Sub USub RShift LShift BitAnd abs min max bit_length Compare'.split()}
PRICE.update(Mult=2, FloorDiv=8, isqrt=64, rom=4, wide=2)

def check(ok, message):
    if not ok:
        raise ValueError(message)

def fee(counts):
    return sum(PRICE[k]*v for k,v in counts.items())

def nb(n):
    return n.bit_length()

def large(*xs):
    return int(any(nb(x)>511 for x in xs))

def product(x,y):
    check(max(nb(x),nb(y))<=511, 'multiplication operand')
    return int(nb(x)+nb(y)>511)

def tail_extra(n):
    return ((9+nb(n))//2 if n else 0)+2*int(n>=255)

def caps():
    # One count byte per key precedes this variable part.
    equality=[]
    for count in range(2049):
        slack = 68+count-12*tail_extra(count)
        check(slack>=0,'storage line')
        if not slack:equality.append(count)
        if count:check(128*count < 1<<(7+nb(count)), 'signed width')
    check(equality==[4,16], 'storage cases')
    maximum=257+(257*68+2048)//12
    check(maximum==1884==257+172*tail_extra(4)+85*tail_extra(16) and 172*4+85*16==2048,'attainment')
    positive=fee(Counter(Mult=1,LShift=4,BitAnd=4,Compare=1,wide=1))+4*fee(
        Counter(abs=2,bit_length=1,Sub=4,max=1,RShift=1,LShift=5,Mult=5,Add=7,BitAnd=1,Compare=4,wide=4))
    negative=fee(Counter(LShift=1,Sub=1,Compare=1,wide=1))+4*fee(
        Counter(Sub=2,abs=1,max=1,Mult=3,Add=3,Compare=1,wide=4))
    check([positive,negative]==[189,93],'gates')
    numerical={
        'marked_root_prep':5+3+2*4+3*3,
        'marked_root_gates':3*(positive+negative),
        'unpack':257*4,
        'orientation_and_constant':1+1+4,
        'split_increment':2*(1+2),
        'steps':256*fee(Counter(Mult=4,RShift=3,Add=3,BitAnd=1,wide=11)),
        'weighted_sums':257*5*2*(2+1),
        'merge_sums':5*(1+1+2),
        'split_mass':2*(1+2),
        'ratio':4*fee(Counter(LShift=4,FloorDiv=2,Mult=2,Add=2,Sub=1,wide=9)),
        'final_gate':positive+negative,
    }
    upper=sum(numerical.values())
    check(upper==19581 and upper<CAP,'budget')
    # The reader can use 32-bit slots for unpacked values, 128-byte wide words.
    query_mem=dict(records=5*512,grouped=257*5*4,large_temporaries=160*128,
                   trace=4*1024,stack_and_control=8192)
    setup_mem=dict(grouped=257*6*4,even_odd=128*11*4,survey=32*5*64,
                   mark_fields=128*64,temporaries=96*128,assembly=8192,
                   stack_and_control=8192)
    check(max(sum(query_mem.values()),sum(setup_mem.values()))<65536,'scratch')
    check(69649+15872+20480+65536+128==171665,'logical layout')
    return dict(components=numerical,upper=upper,remaining=CAP-upper,ordinary=21+positive+negative,
                max_tail_bytes=maximum,count_equality=equality,
                query_scratch=query_mem,query_total=sum(query_mem.values()),
                seal_scratch=setup_mem,seal_total=sum(setup_mem.values()))

@cache
def increment(p):
    check(1<=p<=16, 'increment domain')
    # Positive terms and geometric tail at degree 96.
    t=Fraction(p,512)
    v=sum(t**j/factorial(j) for j in range(97))
    u=v+2*t**97/factorial(97)
    floor=v*UNIT//1
    check(floor==u*UNIT//1 and UNIT<floor<2*UNIT,'increment')
    return floor

def cold(keys,q,mask):
    """Predict all cold-prefix charges including actual broad operands.
    keys is a length-257 sequence of count and signed sums, None for empty.
    Returns the center before the last gate, and secondary instruction counts.
    """
    check(len(keys)==257 and sum(x[0]for x in keys if x)==2048,'bins')
    lanes=[0]+[1+i for i in range(4) if not mask>>i&1]
    n=sum(map(bool,keys))
    d=Counter(Compare=2*257+1,bit_length=n,Add=n,rom=1,abs=1)
    # Split the increment and accumulated mass, both known wide.
    d.update(RShift=2,BitAnd=2,wide=4)
    # 256 steps, 257 dense positions, all active lanes for occupied keys.
    d.update(Mult=4*256,Add=3*256,RShift=3*256,BitAnd=256)
    d.update(Mult=2*n*len(lanes),Add=2*n*len(lanes))
    d.update(LShift=len(lanes),Add=len(lanes))
    step=increment(abs(q))
    c,e=divmod(step,B)
    w=UNIT
    sums=[0]*5
    lower=[0]*5
    for idx,row in enumerate(keys if q>0 else keys[::-1]):
        if idx:
            a,b=divmod(w,B)
            cross=a*e+b*c
            mid=cross+b*e//B
            d['wide']+=sum(product(x,y)for x in (a,b)for y in (c,e))
            d['wide']+=large(a*e,b*c)+large(b*e)+large(cross,b*e//B)+large(mid)+large(a*c,mid//B)+2
            # Offline reference allows an unsplit product.
            w=w*step//UNIT
        check(UNIT<=w<1<<668,'power range')
        if row:
            for i in lanes:
                sums[i]+=w*row[i]
                lower[i]+=(w%B)*row[i]
    d['wide']+=sum(large(sums[i]-lower[i],lower[i]) for i in lanes)
    mass=sums[0]
    h,l=divmod(mass,B)
    centered=[0]*4
    for i in lanes[1:]:
        y=sums[i]<<312
        z,r=divmod(y,mass)
        last=(r<<312)//mass
        check(nb(y)<=998 and nb(r<<312)<=991,'split scale')
        centered[i-1]=(sums[i]<<624)//mass
        check(centered[i-1]==(z<<312)+last,'recomposition')
        check(abs(centered[i-1])<17<<498,'requires mark')
        d.update(LShift=4,FloorDiv=2,Mult=2,Add=2,Sub=1)
        d['wide']+=(large(sums[i])+large(y,mass)+product(z,h)+product(z,l)+large(z*h)
                    +large((z*h)<<328,z*l)+large(y,z*mass)+large(r)+large(r<<312,mass)
                    +large(z)+large(z<<312,last))
    check(fee(d)<=18428,'cold prefix')
    return tuple(centered),d

if __name__=='__main__':
    import json
    print(json.dumps(caps(),sort_keys=True,indent=2))
