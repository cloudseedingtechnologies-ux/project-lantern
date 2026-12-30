"""Secondary grade check with signed integers and cleared exponential polynomials."""
import json,math,hashlib,sys,struct
from pathlib import Path
from collections import Counter
from decimal import Decimal,localcontext
from fractions import Fraction as F
from functools import lru_cache
D=1<<2148
def must(x):
    if not x:raise ValueError()
@lru_cache(None)
def bits(w):
    e=w>>52&2047
    if e==2047:raise ArithmeticError()
    return (((w&((1<<52)-1))|((1<<52) if e else 0))<<max(0,e-1))*(-1 if w>>63 else 1)
def words(s):
    return [tuple(map(bits,a)) for a in struct.iter_unpack('<64Q',bytes.fromhex(s))]
def dot(a,b):
    return sum(x*y for x,y in zip(a,b) if x and y)
def exact(v,mode):
    if mode=='FP64' or not v:return True
    m=abs(v)
    p=24 if mode=='FP32' else 8
    return m.bit_length()<=1202 and (m&-m).bit_length()-1>=max(1074-126-(p-1),m.bit_length()-p)
@lru_cache(None)
def decay(g):
    if g==0:return F(1),F(1)
    with localcontext() as c:
        c.prec=2300 if g%(1<<1850) else 230
        x=Decimal(-g)/D
        must(F(x)==-F(g,D))
        t=x.exp()
        return F(t.next_minus()),F(t.next_plus())
def check(r):
    try:
        q,=words(r['q']); k=words(r['k']); v=words(r['v'])
        if r['z'] is None:return 'REFUSAL'
        z,=words(r['z'])
    except ArithmeticError:return 'INVALID'
    if not all(exact(a,r['mode']) for a in z):return 'INVALID'
    inputs=Counter((dot(q,kk),t) for kk,t in zip(k,v,strict=True))
    c=Counter()
    for (s,a),n in inputs.items():
        for (t,b),m in inputs.items():
            c[s+t]+=n*m*(100*dot([x-y for x,y in zip(z,a)],[x-y for x,y in zip(z,b)])-dot(a,b))
    c={x:v for x,v in c.items() if v!=0}
    if not c or max(c.values())<0:return 'PASS'
    if min(c.values())>0:return 'FAIL'
    lo=hi=0
    for s,num in c.items():
        a,b=decay(max(c)-s)
        lo+=min(num*a,num*b);hi+=max(num*a,num*b)
    if lo>0:return 'FAIL'
    if hi<=0:return 'PASS'
    return 'HOLD'
raw=Path(sys.argv[1]).read_bytes()
must(hashlib.sha256(raw).hexdigest()=='f1a5631cadcfd206ded2c261873013a8bf90df51995d4cf759f9a7af621bbc95')
count=Counter()
for r in map(json.loads,raw.splitlines()):
    result=check(r);count[result]+=1
    if result!=r['expected']: print('disagreement',r['name'],result,r['expected']);raise ValueError()
print(sum(count.values()),dict(count))
