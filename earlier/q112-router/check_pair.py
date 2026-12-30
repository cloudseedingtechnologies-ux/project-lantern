"""Independent receipt check for the exact 04_pair request only. Stdlib, no compiler."""
from fractions import Fraction as F
from pathlib import Path
import argparse, gzip, hashlib, math, struct

HERE = Path(__file__).resolve().parent
def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def check(reply):
    # Form all nonzero input bytes, then check the entire public request including flags.
    n, pages, step = 32804, 256, 64 * 4
    inp = bytearray(1136 + (2*n+1)*step)
    struct.pack_into('<2I14i',inp,0,0x57313431,1,n,4,pages,1,4,0,1,1,1,1,1,0,0,0)
    struct.pack_into('<6d',inp,1088,0.1,1,4,0,1.5,0.035)
    for row,value in [(1,-2.0**-40),(n,1),(n+1,-1),(2*n,1)]:
        struct.pack_into('<f',inp,1136+step*row,value)
    require(gzip.decompress((HERE/'04_pair.bin.gz').read_bytes())==inp, 'wrong input')
    print('Reference request SHA-256',hashlib.sha256(inp).hexdigest())
    raw = Path(reply).read_bytes()
    print('Supplied response SHA-256',hashlib.sha256(raw).hexdigest())
    require(len(raw)==1748 and struct.unpack_from('<2I',raw)==(0x5637324f,1), 'bad record')
    require(struct.unpack_from('<2i',raw,80)==(pages,1), 'bad geometry')
    ok, = struct.unpack_from('<i',raw,8)
    fast,uniform,kulisch,refused,head = struct.unpack_from('<5i',raw,1688)
    if ok==0:
        print('WITHHELD. No vector delivered. Exit 3.')
        return 3
    require(ok==1 and head in (0,1,2) and [fast,uniform,kulisch,refused]==[int(i==head) for i in range(4)], 'invalid success status')
    z = struct.unpack_from('<64d',raw,1176)
    require(all(map(math.isfinite,z)), 'nonfinite vector')
    # a = 1-exp(-x), y = a/(n-a). Positive derivative on the interval.
    x = F(1,2**40)
    a,b = x-x*x/2,x
    lo,hi = a/(n-a), b/(n-b)
    first = F(z[0])
    others_sq = sum(F(t)**2 for t in z[1:])
    near = 0 if lo<=first<=hi else min(abs(lo-first),abs(hi-first))
    far = max(abs(lo-first),abs(hi-first))
    print('Success, head status',head,'first coordinate',z[0],'target about',format(float((lo+hi)/2),'.10g'))
    # Check against both 1/10 and the slightly larger binary64 tolerance.
    if near**2 + others_sq > (F(0.1)*hi)**2:
        print('FALSE ACCEPTANCE. The returned vector violates the 10% contract. Exit 2.')
        return 2
    if far**2 + others_sq <= (lo/10)**2:
        print('WITHIN TOLERANCE for this one vector. Exit 0.')
        return 0
    print('INCONCLUSIVE at this precision. Exit 4.')
    return 4

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('reply',type=Path,nargs='?',default=HERE/'observed/original/04_pair.bin')
    raise SystemExit(check(args.parse_args().reply))
