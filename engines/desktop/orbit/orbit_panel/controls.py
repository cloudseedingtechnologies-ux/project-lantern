"""Public disposable pilot only. This script never draws a study seed."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from fractions import Fraction
from math import factorial
from itertools import chain
import json
from pathlib import Path
import platform
from runpy import run_path
from struct import pack

HERE = Path(__file__).resolve().parent
G = run_path(str(HERE/"generate.py"))
V = run_path(str(HERE/"verify.py"))
PILOT = bytes(range(32))
EXPECTED = {
    PILOT: "648b790aa2432e59b65681a57ab3f5d36f128dee5a590f3d1ccbca3379c9ec2c",
    bytes(32): "4afe13dce12cb9a3023fdb89a868f063afd444fdc2c548fe3c4261f9974e2c12",
}
ORACLE_HASH = "be3a21709711ca9f2ebd06ea9d5a4dce30d1f8817e2856906d8cd353a17200eb"


def need(ok, label):
    if not ok:
        raise ValueError(label)


def reject(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise ValueError("invalid data accepted")


def rounding():
    # Independent integer decoder via padded IEEE binary32 fields.
    def unit(w):
        raw = w << 16
        exp = raw >> 23
        m = raw % (1 << 23)
        return (((1 << 23)+m) << (exp-1) if exp else m) >> 16
    rnd = V["_nearest"]
    need(rnd(0,1)==(0,False),"true zero")
    for w in range(0x3f80):
        l,h = unit(w),unit(w+1)
        for sign,flag in ((-1,32768),(1,0)):
            for a,b,expected,tie in ((3*l+h,4,w,False),(l+h,2,w+(w&1),True),
                                     (l+3*h,4,w+1,False)):
                need(rnd(sign*a,b)==(flag|expected,tie), "rounding table")
    # Synthetic non-nearest comparison, exactly 10%, and both strict sides.
    gate = V["_gate"]
    k = 9 << 126
    word = V["_U"].index(k)
    def verdict(x):
        return gate([(1,1),(x,x),(0,0),(0,0),(0,0)], [word,0,0,0])
    edge = 10 << 126
    need(verdict(edge)==verdict(edge-1)=="POSSIBLE" and verdict(edge+1)=="IMPOSSIBLE",
         "inclusive gate")
    check = V["_identity"]
    for x in (9,10,11):
        need(check({-2:[1,x,0,0,0],7:[2,2*x,0,0,0]},[word,0,0,0])==(x==10),
             "polynomial identity")
    ordinary = ((0,0,0,0,0,0),)*2048
    for q in ((False,1),(1.0,1),(0,0),(16,1),[1,1]):
        reject(V["reference"],ordinary,q)
    reject(V["inspect"],ordinary[:-1])
    reject(V["inspect"],ordinary[1:]+((0,0,0,True,0,0),))
    reject(V["inspect"],ordinary[1:]+((0,0,0,-129,0,0),))
    for bad in (b"",bytes(31),bytes(33),bytearray(32),None):
        reject(tuple,G["cases"](bad))
        reject(tuple,G["extensions"](bad))


def recipe_proof():
    # Re-evaluate positive products directly, independently of the coefficient
    # expansion and the referee. All powers share a shift by 128.
    B = 1 << 768
    need(2*B < 512**65*factorial(65), "Taylor remainder")
    z = sum(Fraction(1,512**i*factorial(i)) for i in range(65))
    l = (B*z.numerator)//z.denominator
    def times(p,q):
        return p[0]*q[0]//B, -((-p[1]*q[1])//B)
    powers = [(B,B)]
    for _ in range(256):
        powers.append(times(powers[-1],(l,l+2)))
    mass = [sum((4 if i in (0,256) else 8)*p[j] for i,p in enumerate(powers))
            for j in (0,1)]
    R = 10**90
    def evaluate(key):
        low = high = 0
        for sign,base,code in G[key]:
            term = powers[128+base]
            for step,repeat in enumerate(code,1):
                q = tuple(x-B for x in powers[step])
                for _ in range(int(repeat)):
                    term = times(term,q)
            low += sign*term[sign<0]
            high += sign*term[sign>0]
        need(0 < low <= high,"product sum positive")
        return (low*R<<126)//mass[1], -((-high*R<<126)//mass[0])
    a,s,t,e,f,u,v = map(evaluate,("_A","_S","_T","_E","_F","_U","_V"))
    for term,lo,hi,n in ((e,2,3,52),(f,4,5,48),(u,2,3,62),(v,7,8,58)):
        need(lo*R < term[0]*10**n <= term[1]*10**n < hi*R, "perturbation magnitude")
    def shift(x,y,sign):
        return x[0]+sign*y[sign<0], x[1]+sign*y[sign>0]
    for d in (-1,1):
        p,q = shift(a,e,d)
        need(5*R < 2*p <= 2*q < 6*R, "fixed nearest")
        lo = 100*(3*R-q)**2-q*q+198*u[0]**2
        hi = 100*(3*R-p)**2-p*p+198*u[1]**2
        need((lo>0 if d<0 else hi<0) and lo<=hi, "scalar gate sign")
        x,y = shift(s,f,d)
        b,c = shift(t,f,2*d)
        need((0 < 2*x <= 2*y < R if d<0 else R < 2*x <= 2*y < 2*R) and
             12*R < 2*b <= 2*c < 13*R, "changing nearest")
        near,far = (x,y) if d<0 else (R-y,R-x)
        lo = 100*(near*near+(b-6*R)**2)-y*y-c*c+99*u[0]**2
        hi = 100*(far*far+(c-6*R)**2)-x*x-b*b+99*u[1]**2
        need((hi<0 if d<0 else lo>0) and lo<=hi, "corner gate sign")


def projection(rows,q):
    bucket = defaultdict(lambda:[0]*5)
    for row in rows:
        dst = bucket[sum(k*z for k,z in zip(row[:2],q))]
        for j,n in enumerate((1,)+row[2:]):
            dst[j] += n
    return bucket


def masks(rows,q):
    # Rational tests independent of the nearest implementation. A nonzero
    # midpoint here must be normal, since counts at one h are at most 2048.
    groups = projection(rows,q).values()
    zero = ties = 0
    c,*s = next(iter(groups))
    for j,first in enumerate(s):
        if not all(v[0]*first==c*v[j+1] for v in groups):
            continue
        if first==0:
            zero |= 1<<j
        else:
            # 2*target measured in local BF16 steps must be an odd integer.
            num,den = abs(first),128*c
            while num<den:
                num *= 2
            mult,rem = divmod(num*256,den)
            if rem==0 and mult%2:
                ties |= 1<<j
    return ties,zero


def structure(seed):
    data = list(chain(G["cases"](seed),G["extensions"](seed)))
    need(len(data)==36 and data==list(chain(G["cases"](seed),G["extensions"](seed))),
         "deterministic generation")
    need(len({rows for _,_,rows,_ in data})==len({n for n,*_ in data})==36,"unique streams")
    for i,(_,_,rows,queries) in enumerate(data):
        j = V["inspect"](rows)
        need((1<=j<=257 if i<32 else j==[258,513,1024,2048][i-32]),"support")
        need(len(queries)==len(set(queries))==32 and
             all((-a,-b) in queries and 1<=abs(a)+abs(b)<=16 for a,b in queries),"schedule")
    for i in (8,10,12,14,20,22,24,26,28,30):
        l,r = data[i][2],data[i+1][2]
        need(data[i][3]==data[i+1][3],"paired queries")
        if i not in (10,12):
            need(all(a[:2]==b[:2] for a,b in zip(l,r)),"paired sites")
        if i>=20:
            need(V["inspect"](l)==V["inspect"](r)==257,"hard support")
        if i in (8,10,14):
            need(sum(a!=b for a,b in zip(l,r))==1,"one-row edit")
        if i==12:
            need(all(a[2:]==b[2:] and max(map(abs,a[:2]))<=8<max(map(abs,b[:2]))
                     for a,b in zip(l,r)),"crowd transport")
            need(sum(all((a[0]-b[0])*x+(a[1]-b[1])*y==0 for a,b in zip(l,r))
                     for x,y in data[i][3])==2,"same projected rows")
    for i in (8,10):
        rows = data[i][2]
        by_site = defaultdict(int)
        for x,y,v,*_ in rows:
            by_site[x,y] += v
        need(all(by_site.values()),"full-site nonzero")
    return data


def relationships(lines):
    cells = [lines[j:j+32] for j in range(0,len(lines),32)]
    need(all(r["ties"]==7 and r["zero"]==8 for r in cells[6]),"ties")
    need(all(r["zero"]==15 and r["words"]==[0]*4 for r in cells[7]),"key cancellation")
    for i in (8,10):
        need(any(a["zero"]==15 and b["zero"]!=15
                 for a,b in zip(cells[i],cells[i+1])),"projection-only cancellation")
    need(any((a["ties"]&7,b["ties"]&7)==(7,6) for a,b in zip(cells[14],cells[15])),
         "projected midpoint")
    need(any(0x8000 in r["words"] and 0 in r["words"] and
             all((w&32767)==0 for w in r["words"]) and r["verdict"]=="IMPOSSIBLE"
             for r in cells[20]),"signed underflow")
    need(any(all((x&32767)==0 and (y&32767)==1 for x,y in zip(a["words"],b["words"]))
             for a,b in zip(cells[22],cells[23])),"subnormal crossover")
    for i in (24,26,28):
        flips = [(a,b) for a,b in zip(cells[i],cells[i+1]) if a["verdict"]!=b["verdict"]]
        need(len(flips)>=(8 if i==28 else 1),"opposite conclusions")
        need(any((a["words"]==b["words"])==(i==24) for a,b in flips),"nearest change")
    need(any(sum(x!=y for x,y in zip(a["words"],b["words"]))==1 and a["ties"]==b["ties"]
             for a,b in zip(cells[30],cells[31])),"normal crossover")


def certify(seed,oracle):
    data = structure(seed)
    all_rows = []
    for split in (False,True):
        report = V["panel"](seed,split)
        need(report["seed"]==seed.hex() and report["extensions"]==split and
             report["generate_sha256"]==sha256((HERE/"generate.py").read_bytes()).hexdigest(),
             "manifest")
        all_rows.extend(report["rows"])
    need(len(all_rows)==1152,"record count")
    for i,(name,family,rows,queries) in enumerate(data):
        raw = sha256(b"".join(pack("<hhhhhh",*r) for r in rows)).hexdigest()
        for j,q in enumerate(queries):
            item = all_rows[32*i+j]
            need((name,family,raw,*q)==tuple(item[k] for k in ("name","family","raw","a","b")),
                 "binding")
            if oracle:
                independent = oracle(rows,q)
                need(independent.closest==tuple(item["words"]) and
                     independent.feasibility==item["verdict"],"Pade disagreement")
            need(masks(rows,q)==(item["ties"],item["zero"]),"midpoint or zero")
    relationships(all_rows)
    return sha256(json.dumps(all_rows,separators=(",",":")).encode("ascii")).hexdigest()


def main():
    parser = ArgumentParser()
    parser.add_argument("--oracle",type=Path,help="optional reviewed plane_truth/oracle.py")
    args = parser.parse_args()
    oracle = None
    if args.oracle:
        need(sha256(args.oracle.read_bytes()).hexdigest()==ORACLE_HASH,"oracle source")
        prior = run_path(str(args.oracle.resolve()))
        oracle = prior["reference"]
        for h in range(-2048,2049):
            l,r = V["_exp"](h,448)
            x,y = prior["_weight"](h,448)
            need(0 < max(l,x) <= min(r,y) and r-l<=3, "exponential interval")
    rounding()
    recipe_proof()
    for seed,expected in EXPECTED.items():
        digest = certify(seed,oracle)
        need(digest==expected,"ordered pilot records")
        print("pilot",seed.hex(),digest,flush=True)
    print("PASS",platform.system(),platform.machine(),platform.python_version(),
          "prior_oracle",bool(oracle))


if __name__=="__main__":
    main()
