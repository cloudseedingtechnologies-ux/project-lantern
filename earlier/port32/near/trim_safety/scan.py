"""Design low-W physical controls for offline integrity tests. Development search."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fixtures
from lens_edge import FACTORS
from test_verify import WEIGHT
from math import log2


def poly(n):
    p=[1]
    for f in FACTORS[:n]:
        p=[a-b for a,b in zip([0]*f+p,p+[0]*f)]
    return p


def multiply(p,h,u):
    # Multiplication by h*(z**u-1)**2 - z**u.
    return [h*(a+c)-(2*h+1)*b for a,b,c in zip(
        p+[0]*(2*u),[0]*u+p+[0]*u,[0]*(2*u)+p,strict=True)]


def embed(p):
    s=128-len(p)//2
    if s<0 or len(p)+s>256:
        raise ValueError("shape")
    return [0]*s+p+[0]*(256-len(p)-s)


def main():
    qs=fixtures.QUERIES
    masses={q:8*sum(WEIGHT[q*k] for k in range(-128,128)) for q in qs}
    for n in range(27,38):
        p=poly(n)
        for h in range(1,24):
            for u in range(1,(256-len(p))//2+1):
                t=multiply(p,h,u)
                limit=1024//max(map(abs,t))
                if not limit:
                    continue
                values={q:abs((sum(WEIGHT[q*k]*v for k,v in enumerate(embed(t),-128))<<126)/masses[q]) for q in qs}
                for s in range(1,limit+1):
                    marked={q:round(log2(s*x),2) for q,x in values.items() if 0.25<=s*x<16}
                    if len(marked)>=6:
                        print(n,h,u,s,marked)


if __name__=='__main__':main()
