"""Independent public positive-product pair proof. Standard library, synthetic, offline."""
import collections
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import sys

L = 184
G = 250
H = 656
T = 274
UNIT = 1 << G
Q = range(1,17)
K = range(1,129)
GRID = tuple(sorted({k*m for k in K for m in Q}))
RANK = {x:i for i,x in enumerate(GRID)}

def must(x,*why):
    if not x:
        raise ValueError(why)

def sha(b):
    return hashlib.sha256(b).hexdigest()

@lru_cache(None)
def interval(x):
    """Integer pair bounding exp(x/512), common denominator. No rounded iterations."""
    must(type(x) is int and 0 <= x <= 2048, 'argument')
    n = d = 1
    for j in range(L,0,-1):
        d *= 512*j
        n = d + x*n
    top = 512*(L+1)
    n *= top
    d *= top
    must(2*x < 512*(L+2),'tail ratio')
    return n, n+2*x**(L+1), d

@lru_cache(None)
def exact(x,bits=G):
    a,b,d = interval(abs(x))
    if x < 0:
        lo,hi = (d<<bits)//b, (d<<bits)//a
    else:
        lo,hi = (a<<bits)//d, (b<<bits)//d
    must(lo == hi, 'ambiguous floor', x, bits)
    return lo

def roots(m,g=T):
    plus = exact(m,H) >> (H-g)
    return plus,(1<<(2*g))//(plus+1)

def certificate():
    """Every traceable same-sign additive tree is safe for final x in GRID."""
    edges = [[],[]]
    for x in GRID:
        a,b,d = interval(x)
        # True positive power grows. Bound error by a relative inequality.
        u = exact(x) << (T-G)
        spare = (a*((1<<T)-(2*x-1)) - u*d)//d
        edges[0].append((spare,x))
        # Negative power decays. Bound error by an absolute inequality.
        v = exact(-x) << (T-G)
        spare = ((d<<T) - b*((3*x-1)+v))//b
        edges[1].append((spare,x))
    low = list(map(min,edges))
    must(low == [(17940,520),(5234,1133)],'tree margin',low)
    return low

def blob():
    return b''.join(exact(s*x).to_bytes(32,'little') for x in GRID for s in (1,-1))

def indices():
    stream = bytearray()
    for m in Q:
        for g in range(1,129,4):
            group = sum(RANK[(g+i)*m] << (10*i) for i in range(4))
            stream.extend(group.to_bytes(5,'little'))
    return bytes(stream)

def steps():
    return b''.join(exact(m,H).to_bytes(83,'little') for m in Q)

def power(table,directory,q,k):
    if not k:
        return UNIT
    address = 160*(abs(q)-1)
    a,b = divmod(10*(abs(k)-1),8)
    slot = (int.from_bytes(directory[address+a:address+a+2], 'little') >> b) & 1023
    start = 64*slot+32*((q < 0) != (k < 0))
    return int.from_bytes(table[start:start+32],'little')

def compare(table,directory,inc):
    must(len(table)==61184 and len(directory)==2560 and len(inc)==1328,'length')
    reads = 0
    differing_lower_bits = 0
    max_bits = 0
    for m in Q:
        step = int.from_bytes(inc[83*(m-1):83*m],'little')
        must(step==exact(m,H),'step')
        for sign,z in zip((1,-1),roots(m),strict=True):
            balanced = [1<<T,z]
            direct = z
            for k in K:
                if k>1:
                    direct = direct*z >> T
                    mid = k//2
                    balanced.append((balanced[mid]*balanced[k-mid]) >> T)
                max_bits = max(max_bits,direct.bit_length(),balanced[k].bit_length())
                a = balanced[k]>>(T-G)
                b = direct>>(T-G)
                differing_lower_bits += balanced[k]!=direct
                must(a==b==exact(sign*m*k),'two routes',m,sign,k)
                for q,key in ((m,k*sign),(-m,-k*sign)):
                    must(power(table,directory,q,key)==a,'slot',q,key)
                    reads += 1
        for q in (m,-m):
            must(power(table,directory,q,0)==exact(0),'center',q)
            reads += 1
    must(reads==8224 and max_bits<=280,'coverage')
    return dict(slots=reads, different_Q274_discarded=differing_lower_bits,
                peak_power_bits=max_bits)

def split(x,reverse):
    m = next(q for q in (reversed(Q) if reverse else Q) if x%q==0 and x//q in K)
    k = x//m
    a = m*(k//2) if k>1 else m//2
    return a,x-a

def make(reverse=False):
    """Generate in increasing x order from first or last valid factorization."""
    used=set()
    memo={}
    data=bytearray()
    steps_count=0
    for x in GRID:
        if x==1:
            values = roots(1)
        else:
            a,b=split(x,reverse)
            must(max(a,b)<=1024 and a<b+1 and a+b==x,'product',x)
            used.update((a,b))
            values=tuple(left*right>>T for left,right in zip(memo[a],memo[b],strict=True))
            steps_count+=2
        if x<=1024:
            memo[x]=values
        for w in values:
            data.extend((w>>(T-G)).to_bytes(32,'little'))
    must(max(used)==1024 and len(memo)==687,'parents')
    # A double-width multiplier product and its result shift each pay 2 extra.
    # The public step and all fixed scales are charged by the inherited tariff.
    debit=dict(original=1316,root_rom=4,wide_shift=3,increment=1,wide_div=10,
               transitions=steps_count*7,extract=2*len(GRID))
    must(sum(debit.values())==16616 and bytes(data)==blob(),'startup')
    return dict(parents=len(used),cached=len(memo),bytes=len(memo)*70,
                transitions=steps_count,debit=debit,total=sum(debit.values()))

def exact_min(g):
    """Worst fixed-precision tree, allowing non-product intermediates and every root."""
    out=[]
    for i,sign in enumerate((1,-1)):
        lows = [0]
        root_choices=0
        for x in range(1,2049):
            # Downward rounding is monotone. Two independent minimizing subtrees attain the minimum.
            if x==1:
                v=roots(1,g)[i]
            else:
                v=min(lows[t]*lows[x-t] for t in range(1,x//2+1))>>g
                if x in Q:
                    r=roots(x,g)[i]
                    if r<v:
                        v=r
                        root_choices+=1
            lows.append(v)
        misses = {x:exact(sign*x)-(lows[x]>>(g-G)) for x in range(1,2049)}
        must(min(misses.values())>=0,'minimization')
        out.append(dict(sign=sign,supported=[x for x,n in misses.items() if n and x in RANK],
                 unsupported=[x for x,n in misses.items() if n and x not in RANK],
                 worst=max(misses.values()),nonunit_direct_choices=root_choices))
    return out

def flipped(b,j):
    a=bytearray(b)
    a[j]^=1
    return bytes(a)

def corruptions(table,index,inc):
    rejected=[]
    for label,t,d,h in [('changed +1',flipped(table,0),index,inc),
                         ('changed final negative',flipped(table,-1),index,inc),
                         ('changed middle directory',table,flipped(index,1299),inc),
                         ('changed final directory',table,flipped(index,-1),inc),
                         ('orientation reversed',table[32:64]+table[:32]+table[64:],index,inc),
                         ('truncated directory',table,index[:-1],inc),
                         ('truncated pair',table[:-1],index,inc),
                         ('changed step',table,index,flipped(inc,825))]:
        try:
            compare(t,d,h)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError('accepted mutation',label)
    return rejected

def report():
    must(len(GRID)==956,'grid')
    table,index,inc=blob(),indices(),steps()
    p={k:dict(bytes=len(v),sha256=sha(v)) for k,v in
       [('pairs',table),('directory',index),('steps',inc),
        ('steps_directory_pairs',inc+index+table),('steps_pairs_directory',inc+table+index)]}
    checked=compare(table,index,inc)
    mismatch={g:exact_min(g) for g in (272,273,274)}
    return dict(positive=len(GRID),public=p,proof=certificate(),controls=corruptions(table,index,inc),
               first=make(False),last=make(True),checked=checked,minimum=mismatch)

if __name__=='__main__':
    print(json.dumps(report(),indent=2,sort_keys=True))
