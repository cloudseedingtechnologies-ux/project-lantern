"""Separate checks based on exactly representable word boundaries."""
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import struct
import archived32 as a
import order32
from references import choose


def rounding():
    tests=[]
    count=0
    fingerprints=sha256()
    # Check adjacent IEEE encodings, not internal exponent arithmetic.
    positive=[0,1,2,0x3fffff,0x7ffffe,0x7fffff]
    positive.extend((e<<23)+mant for e in range(1,255)
                    for mant in (0,1,0x3fffff,0x7ffffe,0x7fffff) if (e<<23)+mant < 0x7f7fffff)
    def decode(n):
        x=struct.unpack('<f',struct.pack('<I',n))[0]
        units=Q(x)*(1<<149)
        a.require(units.denominator==1,'bad lattice')
        return units.numerator
    for word in positive:
        x,y=decode(word),decode(word+1)
        for sign in (1,-1):
            a.require(a.value(word)==x and a.bits(x)==word and a.bits(y)==word+1,'decoder discrepancy')
            for i in range(5):
                expected=sign*(y if i>2 or (i==2 and word&1) else x)
                got=a.bitround(sign*((4-i)*x+i*y),4)
                a.require(got==expected,'binary32 midpoint discrepancy')
                fingerprints.update(struct.pack('<I',a.bits(got)))
                count+=1
    tests.append(choose('f32.neighbors',12750,count,transcript=fingerprints.hexdigest()))
    for word in [0x7f800000,0xff800000,0x7f800001,0xffc00000]:
        try:
            a.value(word)
        except ValueError:
            ok=True
        else:
            ok=False
        tests.append(choose('f32.nonfinite.'+hex(word),True,ok))
    tests.append(choose('f32.smallest-quantum',[0,2,-2],[a.bitround(1,2),a.bitround(3,2),a.bitround(-3,2)]))
    tests.append(choose('f32.exact-target-tie',0,a.target_label([1,1],[[1,0,0],[0,1,0]])))
    tests.append(choose('f32.first-max',1,a.target_label([0,1],[[0,0,0],[0,1,1]])))
    # Exact unit weights make the polynomial a rational test with no interval width.
    for v,h in ((0,0),(10,9),(10,11),(10,12),(0,1),(-10,-9)):
        row=[h*a.UNIT]*64
        scores=[0,0]
        columns=[[v*64]*64]*2
        lo,hi=a.enclose(a.square_coefficients(scores,columns,row))
        target=(100*(v-h)**2-v*v)*4*64*a.GRID*a.UNIT*a.UNIT
        small=order32.proof(scores,columns,[(x,x) for x in row])
        tests.append(choose(f'f32.integer-equivalence.{v}.{h}',[target,target,target,target],
                            [lo,hi,small[0]//a.GRID,small[1]//a.GRID]))
    return tests


def orders(raw):
    checks=rounding()+order32.independent_checks()
    for name,invalid in (('trailing',raw+b'x'),('truncated',raw[:-1])):
        try:
            order32.evaluate(invalid,False)
        except ValueError:
            refused=True
        else:
            refused=False
        checks.append(choose('order.'+name,True,refused))
    fast=order32.evaluate(raw,False)
    exact=order32.evaluate(raw,True)
    for name,info in (('forward',fast),('tree',exact)):
        for label,expected in (('reported',[60,38,22,[],[],[]]),('all_schedules',[120,45,75,[],[],[]])):
            checks.append(choose('order.'+name+'.'+label,expected,
                [info[label][k] for k in ('cases','passed','failed','held','label_unresolved','concrete_flips')]))
    checks.append(choose('order.fixed-words',[5,9],
                         [exact['reported']['fixed_words'],exact['all_schedules']['fixed_words']]))
    checks.append(choose('order.number-of-splits',3025,sum(len(q) for _,q in order32.partitions(8))))
    for x,y in zip(fast['rows'],exact['rows'],strict=True):
        l,u=map(int,x['margin'])
        a1,b1=map(int,y['margin'])
        a.require(l<=a1<=b1<=u and x['verdict']==y['verdict'],'order enclosure mismatch')
    return checks,dict(cheap=fast,sharp=exact)

