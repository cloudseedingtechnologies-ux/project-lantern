"""Independent deterministic signed-page challenge inputs, no oracle labels.

Use Python 3.12+ with the standard library. One JSON object per line.
Input constants are frozen, including independently calibrated boundary values.
Repeated profiles are paired controls, not independent statistical samples.
"""
import json
from random import Random


def item(code, family, a, base, rows, credits):
    return dict(id="probe_%02d" % code, family=family, a=a, v0=base, u=rows, c=credits)


def dense(n, dim, scale, seed):
    rng = Random(seed)
    return [[rng.randint(-scale, scale) for _ in range(dim)] for _ in range(n)]


def walsh(k):
    return [1 if (k & j).bit_count() % 2 == 0 else -1 for j in range(64)]


def incidence(n, chords):
    # Cycle with antipodal signed chords, varying edge costs when chords are enabled.
    edges = [(i, (i+1) % n, -1, 3 if not chords else 2+(i*7 % 5)) for i in range(n)]
    if chords:
        edges += [(i, i+n//2, 1 if i % 3 else -1, 5+(i % 2)) for i in range(n//2)]
    return [[w*((i == left)+s*(i == right)) for left,right,s,w in edges] for i in range(n)]


def coupled(code, family, base, rows, credits, scale, a, pin=0):
    # First coordinate equals the signed total credit minus one.
    # A final constant coordinate can perturb the squared test by just 1.
    return item(code, family, a, [a-1] + [x*scale for x in base] + [pin],
                [[c]+[x*scale for x in row]+[0] for row,c in zip(rows,credits,strict=True)],
                credits)


def cases():
    yield item(1, "dense64", 173, dense(1,64,6,27101)[0],
               dense(16,64,5,27102), [(13*i+2)%7 for i in range(16)])
    yield item(2, "chord_cycle", 54, [0]*24, incidence(16,True),
               [(7*i+1)%3 for i in range(16)])
    yield item(3, "common_mode", 146, [0,4,-3,1,1],
               [[7]+row for row in dense(16,4,5,27103)], [1+i%3 for i in range(16)])
    # Every sign assignment has a distinct signed credit.
    yield coupled(4,"distinct_credit",[0]*6,
                  [[5*x for x in row] for row in dense(16,6,6,27104)],
                  [1 << ((7*i)%16) for i in range(16)],1,124585)
    yield item(5,"orthogonal_ties",39,
               [x+y for x,y in zip(walsh(0),walsh(15))],
               [walsh(k) for k in range(1,15)], [i%2 for i in range(14)])
    rows=dense(7,3,9,27106)
    yield item(6,"opposite_pairs",58,[1,-1,0],
               [v for row in rows for v in (row,[-x for x in row])],
               [x for i in range(7) for x in (i%3,i%3)])
    # The following triplet shares one assignment geometry at a scale where
    # even the integer change in the active credit is lost in a double.
    m=1 << 48
    coeffs=[(i*5+3)%6 for i in range(12)]
    small=dense(12,5,4,27107)
    anchor=1407*m*m//2
    for key, shift, pin in ((7,1,0),(8,1,1),(9,0,0)):
        yield coupled(key,"precision_triplet",[1,-2,1,0,0],small,
                      [x*m*m for x in coeffs],m,anchor+shift,pin)
    yield item(10,"uniform_cycle",21,[0]*12,incidence(12,False),[1]*12)
    yield item(11,"collinear",99,[2,-4],
               [[x,-2*x] for x in (7,-5,7,-5,3,-3,6,0,0,8)],
               [0,0,0,0,1,1,2,1,0,3])
    yield item(12,"duplicate_pairs",67,[0]*16,
               [row[:] for row in dense(5,16,4,27112) for _ in range(2)],
               [x for i in range(5) for x in (i,4-i)])
    yield item(13,"scalar_ties",18,[18],[[x] for x in (0,1,2,3,4,1,2,4)],
               [0,1,2,3,4,1,2,4])
    yield item(14,"symmetric",28,[0]*4,dense(6,4,7,27114),[0]*6)


if __name__ == "__main__":
    for case in cases():
        print(json.dumps(case, separators=(",",":"), sort_keys=True))
