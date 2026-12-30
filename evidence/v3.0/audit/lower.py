"""A 60-bit single-slot lower bound on legal scalar-key inputs. No external imports."""
from hashlib import sha256
from math import factorial
import struct, json

K = 20
Q = 1 << 256
rows = 2048
def need(flag, msg):
    if not flag:
        raise ValueError(msg)


def setup():
    # Coefficients have increasing exponent. Every P_j shares keys s-128.
    p = [[1]]
    limits = [0]
    for j in range(1, K+1):
        last = p[-1]
        p.append([u-v for u,v in zip([0]*j+last, last+[0]*j)])
        limits.append((256+j-1)//j)
    degree = len(p[-1])-1
    need(degree == 210, 'support')
    capacity = [0]*(degree+1)
    for d, coeffs in zip(limits, p):
        for s, c in enumerate(coeffs):
            capacity[s] += d*abs(c)
    counts = [(c+127)//128 for c in capacity]
    need(sum(counts)==396, 'reserved rows')
    free = rows - sum(counts)
    counts[0] += free
    limits[0] = free*128
    need(max(s-128 for s in range(len(counts)))<=128 and sum(counts)==rows, 'counts')
    need(all(128*n >= c + (limits[0] if s==0 else 0)
             for s,(n,c) in enumerate(zip(counts,capacity))), 'integer tick capacity')
    # D <= free + 396 * 512 / (512-210). a0 <= 64 D + 1/2.
    need(128*(free*302+396*512)+302 < 2*302*limits[0], 'constant digit')
    need(factorial(K)*(1<<117) < 492**K, 'analytic accuracy')
    return counts, p, limits


def exp_floor(s):
    # Partial sum through degree 64 multiplied by Q. For 0 <= s/512 < 1
    # the scaled remainder is below 2 Q/65! < 1, so floor+2 is a strict upper bound.
    need(0<=s<512 and 2*Q<factorial(65), 'tail')
    if s==0:
        return (Q,Q)
    lo=0
    a=factorial(64)
    for j in range(64,-1,-1):
        lo=lo*s+(a//factorial(j))*(512**(64-j))
    lo=(lo*Q)//(a*512**64)
    return lo,lo+2


def boxes(coef, weights):
    lo=hi=0
    for c,(a,b) in zip(coef,weights):
        lo+=min(c*a,c*b)
        hi+=max(c*a,c*b)
    return lo,hi


def schedule():
    n,p,L=setup()
    w=[exp_floor(s)for s in range(len(n))]
    D=boxes(n,w)
    P=[boxes(c,w) for c in p]
    need(D[0]>=rows*Q and all(a>0 and b>=a for a,b in P),'positive')
    return n,p,L,D,P


def target(w):
    # Positive target in 2^-135 units. Zero is aimed inside its signed half-cell.
    need(0<=w<=0x3f00, 'magnitude')
    if not w:return 1
    if w<128:return 4*w
    return (128+(w&127)) << ((w>>7)+1)


def digits(w, S):
    n,p,L,D,P=S
    t=target(w&0x7fff)
    # Synthesizer uses approximate dyadic digits. Only the checks below
    # decide whether this is a valid construction, including near ties.
    r=t*128*D[0]
    A=[]
    for j,(a,_) in enumerate(P):
        d=a<<135
        z=(2*r+d)//(2*d)
        need(abs(z)<=L[j],'digit')
        r-=z*d
        A.append(z)
    low,high=boxes(A,P)
    need((2*t-1)*128*D[1] < low<<136 and high<<136 < (2*t+1)*128*D[0], 'inside cell')
    if w>>15:return [-x for x in A]
    return A


def physical(words, S=None):
    """Return 2048 x <5h bytes with desired signed nearest words at q=+1."""
    if S is None:S=schedule()
    n,p,L,D,P=S
    need(len(words)==4 and all(0<=w<=65535 for w in words),'four words')
    vals=[]
    for word in words:
        a=digits(word,S)
        coeffs=[0]*len(n)
        for d,row in zip(a,p):
            for s,x in enumerate(row):
                coeffs[s]+=d*x
        vals.append(coeffs)
    data=bytearray()
    for s,m in enumerate(n):
        v=[u[s] for u in vals]
        for _ in range(m):
            xs=[min(128,max(-128,t)) for t in v]
            data.extend(struct.pack('<5h',s-128,*xs))
            v=[x-y for x,y in zip(v,xs)]
        need(v==[0]*4,'rows')
    need(len(data)==20480,'bytes')
    return bytes(data)


def main():
    S=schedule()
    h=sha256()
    for sign in (0,0x8000):
        for w in range(0x3f01):
            a=digits(w|sign,S)
            h.update(struct.pack('<H21i',w|sign,*a))
    # Exclude every tuple with any zero word, and also all tuples with
    # four magnitudes below 11. This subset consists only of strict YES rows.
    count=32256**4-20**4
    need((1<<59)<count<1<<60, 'bit bound')
    examples=[]
    for words in [(0x3f00,0xbf00,0x0001,0x8001), (0x8000,0,0x0080,0x8080),
                  (0x8000,0x8000,0,0), (10,0x800a,11,0x800b)]:
        examples.append(dict(word_hex=['%04x'%w for w in words],raw_sha256=sha256(physical(words,S)).hexdigest()))
    print(json.dumps(dict(query=1,rows=2048,reserved_rows=396,free_rows=1652,
        distinct_keys=sum(v>0 for v in S[0]),max_degree=210,verified_signed_lane_choices=32258,
        digits_sha256=h.hexdigest(),strict_yes_tuples_lower_bound=str(count),min_fixed_bits_at_query_1=60,
        examples=examples),indent=2,sort_keys=True))


if __name__=='__main__':main()
