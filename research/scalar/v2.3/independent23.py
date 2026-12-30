"""Separate, standard-library-only physical-row and output verifier for v2.3."""
from collections import defaultdict
from functools import lru_cache
from itertools import product
import json

def require(condition, message):
    if not condition:
        raise ValueError(message)

@lru_cache(None)
def monomials(m):
    # Ordinary power-basis expansion of each prefix polynomial.
    polynomials = [(1,)]
    for j in range(m+1):
        a = 16*(m-2*j)
        p = polynomials[-1]
        polynomials.append(tuple(u+a*v for u,v in zip((0,)+p, p+(0,), strict=True)))
    return tuple(polynomials)

@lru_cache(None)
def basis(k, m):
    powers = tuple(k**j for j in range(m+2))
    return tuple(sum(b*powers[j] for j,b in enumerate(p)) for p in monomials(m))

def fit(x, size, signed):
    low = -(1<<(size*8-1)) if signed else 0
    require(low <= x < (1<<(size*8))+low, 'field overflow')
    # Construct LE octets, including two's-complement sign extension.
    return bytes((x>>(8*i)) & 255 for i in range(size))

def pad(payload):
    require(len(payload) <= 512, 'slot overflow')
    return payload + bytes(512-len(payload))

def grouped(rows):
    columns = defaultdict(list)
    for k,*values in rows:
        columns[k].append(values)
    return {k:(len(v),*map(sum,zip(*v,strict=True))) for k,v in columns.items()}

def shard_bounds(i):
    require(0<=i<8,'shard')
    return (32*i-128, 128 if i==7 else 32*i-97)

def field_bytes(kstat):
    n,*v = kstat
    require(0<=n<=2048 and len(v)==4 and all(abs(t)<=128*n for t in v),'physical range')
    return fit(n,2,False) + b''.join(fit(x,3,True) for x in v)

def histogram(stats, i):
    a,b = shard_bounds(i)
    return pad(b''.join(field_bytes(stats.get(k,(0,)*5)) for k in range(a,b+1)))

def upper(stats, j, m):
    # Compute every whole region from the original grouped rows. Do not
    # recurse over serialized children or assume their merges are correct.
    size = 8 // (1 << (j.bit_length()-1))
    first = j*size-8
    lo = shard_bounds(first)[0]
    hi = shard_bounds(first+size-1)[1]
    signed = [[0]*5 for _ in range(m+2)]
    absolute = [0]*5
    for k,col in stats.items():
        if lo<=k<=hi:
            factors=basis(k,m)
            for r,f in enumerate(factors):
                signed[r]=[a+f*x for a,x in zip(signed[r],col,strict=True)]
            absolute=[a+abs(factors[-1]*x) for a,x in zip(absolute,col,strict=True)]
    net = signed.pop()
    for sign in (1,-1):
        raw=[a+sign*b for a,b in zip(absolute,net,strict=True)]
        require(all(x>=0 and x%2==0 for x in raw),'signed buckets')
        signed.append([x//2 for x in raw])
    return pad(b''.join(fit(x, 8 if j<=4 else 12, True) for j,row in enumerate(signed) for x in row))

def expected(rows, m):
    require(type(m) is int and m in (6,7),'degree')
    require(len(rows)==2048,'physical count')
    require(all(len(row)==5 and all(type(x) is int and -128<=x<=128 for x in row)
                for row in rows),'physical domain')
    whole=grouped(rows)
    halves=grouped(rows[:1024]),grouped(rows[1024:])
    yield from (upper(whole,j,m) for j in range(1,8))
    yield from (histogram(whole,i) for i in range(8))
    yield from (histogram(side,i) for i in range(8) for side in halves)

def check(rows, m, buf):
    """Raise on any differing byte, including padding. Return True on success."""
    require(isinstance(buf,(bytes,bytearray,memoryview)) and len(buf)==15872,'tree bytes')
    for i,ref in enumerate(expected(rows,m)):
        got=buf[512*i:512*(i+1)]
        if got!=ref:
            index=next(j for j,(x,y) in enumerate(zip(ref,got,strict=True)) if x!=y)
            raise ValueError(f'node {i+1}, local byte {index}, expected {ref[index]}, saw {got[index]}')
    return True

def unsigned_lift(w):
    e,f=divmod(w,128)
    return f if e==0 else (128+f)*2**(e-1)

def near_word(lo,hi,dl,du,w):
    require(type(w) is int and 0<=w<=65535,'BF16 word')
    code=w%32768
    require(code<=0x3f80 and (w>=32768)==(lo+hi<0 and code!=0),'BF16 range or sign')
    # Test displacement to both neighbors in units of the smallest subnormal.
    den=128*(dl+du)
    num=min(den,abs(lo+hi))<<133
    v=unsigned_lift(code)
    error=abs(den*v-num)
    for other in (code-1,code+1):
        if 0<=other<=0x3f80:
            delta=abs(den*unsigned_lift(other)-num)
            require(error<delta or (error==delta and code%2==0),'BF16 midpoint')
    return -v if w>=32768 else v

def gate_check(box,words,ok):
    """Cross-check v2.2 midpoint and raw exact 10% criterion over all 32 vertices."""
    require(len(box)==5 and all(len(x)==2 and all(type(t) is int for t in x)
            and x[0]<=x[1] for x in box),'box')
    dl,du=box[0]
    if dl<=0:
        require(not words and not ok,'nonpositive mass lower bound')
        return True
    require(len(words)==4,'delivery length')
    z=[near_word(l,h,dl,du,w) for (l,h),w in zip(box[1:],words,strict=True)]
    worst=None
    for d,*n in product(*box):
        # 100 ||N - 128 D z||^2 - ||N||^2, clearing 2^-133 coordinate scaling.
        p=sum(100*((u<<133)-128*d*v)**2-(u<<133)**2 for u,v in zip(n,z,strict=True))
        worst=p if worst is None else max(worst,p)
    require((worst<=0)==ok,'exact threshold')
    return True

def controls():
    runs=0
    for m,k in product((6,7),range(-128,129)):
        require(basis(k,m)[0]==1,'basis constant')
        for j,b in enumerate(basis(k,m)[:-1]):
            require(b*(k+16*m-32*j)==basis(k,m)[j+1],'basis recurrence')
        col=(2048,262144,-262144,0,262143)
        # Exact bounding corner at every key, including the 33rd key in the last slot.
        field_bytes(col)
        h=upper({k:col},1,m)
        require(len(h)==512,'upper slot')
        runs+=1
    rows=[(i%257-128,128,-128,i%117-9,0) for i in range(1024)]
    opposite=[(r[0], *(-x for x in r[1:])) for r in rows]
    data=rows+opposite
    b=b''.join(expected(data,7))
    check(data,7,b)
    alt=[x for pair in zip(rows,opposite,strict=True) for x in pair]
    other=b''.join(expected(alt,7))
    require(b[:15*512]==other[:15*512] and b[15*512:]!=other[15*512:],'permutation')
    mutations=0
    for slot in range(31):
        for off in (0,511):
            f=bytearray(b)
            f[slot*512+off]^=1
            try:
                check(data,7,f)
            except ValueError:
                mutations+=1
            else:
                raise ArithmeticError('missed change')
    edge=[(1,1),(10,12)]+[(0,0)]*3
    gate_check(edge,(0x3db0,0,0,0),True)  # midpoint 11 and lower target 10
    gate_check([(1,1),(9,13)]+[(0,0)]*3,(0x3db0,0,0,0),False)
    gate_check([(1,1)]+[(0,0)]*4,(0,)*4,True)
    gate_check([(0,1)]+[(0,0)]*4,(),False)
    for y in (0x3daf,0x3db1,0xbdb0):
        try:
            gate_check(edge,(y,0,0,0),True)
        except ValueError:
            continue
        raise ArithmeticError('wrong BF16 word')
    # A deterministic no-reread chronological index complete on zero
    # continuations must encode all 256*4 signed sums for the prefix family.
    lower=(1025**1024-1).bit_length()
    require(lower==10242,'prefix counting')
    return dict(key_degree_corners=runs,mutations_detected=mutations,
                disjoint_permutations=1,valid_gate_cases=4,wrong_words_rejected=3,
                prefix_bits=lower,prefix_bytes=(lower+7)//8)

if __name__=='__main__':
    print(json.dumps(controls(),sort_keys=True))
