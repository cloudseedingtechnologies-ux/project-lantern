"""Public, query-norm adaptive interpolation tables for two small integer key axes."""
from pathlib import Path
import sys,math
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(HERE),str(ROOT/'plane'),str(ROOT/'study')]
import bank
from sources import need,digest
from rom import pad,common,common_read,enc,dec,BIG,floor_exp
from fractions import Fraction
from functools import lru_cache
KNOTS={10:bank.NODES[10],14:bank.NODES[14],
22:(-2043,-2005,-1930,-1818,-1673,-1497,-1292,-1064,-816,-553,-279,0,279,553,816,1064,1292,1497,1673,1818,1930,2005,2043)}
DEGS=tuple(KNOTS)
T=22
NUM=36
DEN=16
def allowance(r,p):return min(7*r,((23*(4**r<<p)-1)//math.factorial(r)).bit_length())
def widths(r,p):return (13 if p==DEN else 20)+allowance(r,p)
def shift(r,p):return 7*r-allowance(r,p)
SPEC={p:[(widths(i,p),shift(i,p))for i in range(T+1)] for p in [DEN,NUM]}
BIN=5676
DIR=BIN+(T+1)*(T+2)//2*3
COEF=DIR+1089
PITCH=sum(d+4 for d in DEGS)*44
END=COEF+16*PITCH
@lru_cache(maxsize=1)
def weights():return [floor_exp(x)for x in range(-2048,2049)]
def rounded(h,d):
    knots=[(k*h+8)//16 for k in KNOTS[d]]
    need(len(set(knots))==d+1,'knots')
    values=[Fraction(weights()[2048+n]) for n in knots]
    coeff=[Fraction(0)]*(d+1)
    z=[1]
    for j,n in enumerate(knots):
        for i,item in enumerate(z):coeff[i]+=values[0]*item
        values=[(v-u)/(knots[i+j+1]-knots[i])for i,(u,v)in enumerate(zip(values,values[1:]))]
        z=[b-n*a for a,b in zip(z+[0],[0]+z)]
    return tuple(map(round,coeff))
def price(c,h):
    err=0
    for t in range(-128*h,128*h+1):
        v=bank.eval_int(c,t)
        e=weights()[2048+t]-v
        err=max(err,-e,e+(t!=0))
    def quant(p):
        return sum(abs(w)*h**r*((1<<shift(r,p))//2)for r,w in enumerate(c))
    need(0<err<BIG//128,'radius')
    return (err,quant(DEN),quant(NUM))
def make():
    out=bytearray(common())
    for i in range(T+1):
        for j in range(i+1):out.extend(enc(math.comb(i,j),3,False))
    need(len(out)==DIR,'offset')
    out.extend(bytes((bank.RAYS.index(bank.ray(a,b)) if (a,b)in bank.ALL else 255)
                     for a in range(-16,17)for b in range(-16,17)))
    need(len(out)==COEF,'offset')
    for h in range(1,17):
        for d in DEGS:
            c=rounded(h,d)
            for x in (*price(c,h),*c):out.extend(enc(x,44))
    need(len(out)==END,'offset')
    return pad(out)
def offset(h,d):
    return COEF+PITCH*(h-1)+44*sum(k+4 for k in DEGS if k<d)
def poly(buf,h,d):
    base=offset(h,d)
    return [dec(buf[i:i+44])for i in range(base,base+44*(d+4),44)]
def certify(buf):
    from truth import _weight
    grid=[_weight(t,416)for t in range(-2048,2049)]
    need(len(buf)==69649 and not any(buf[END:]),'length')
    need(all(bank.RAYS[buf[DIR+(x+16)*33+y+16]]==bank.ray(x,y)for x,y in bank.ALL),'ray addresses')
    for t in range(-2048,2049):
        l,u=grid[t+2048]
        w=common_read(buf,'high',t//64)*common_read(buf,'low',t%64)>>344
        need(w<<72<=l<=u<=(w+58)<<72,'direct')
    for r in range(T+1):
        for i in range(r+1):
            addr=BIN+3*(r*(r+1)//2+i)
            need(math.comb(r,i)==dec(buf[addr:addr+3],False),'binomial')
    study=[]
    for h in range(1,17):
        for d in DEGS:
            e,b0,b1,*w=poly(buf,h,d)
            maximum=0
            for t in range(-128*h,128*h+1):
                y=sum(c*t**r for r,c in enumerate(w))<<72
                l,u=grid[2048+t]
                maximum=max(maximum,y-l,u-y)
            need(0<maximum<=e<<72,'grid bound')
            up=[]
            for p,bound,limit in ((DEN,b0,2048),(NUM,b1,1<<18)):
                n=0;k=0
                for r,c in enumerate(w):
                    sz,offset1=SPEC[p][r]
                    mag=limit*128**r
                    need(mag>>offset1 < (1<<(sz-1)),'field')
                    n+=abs(c)*h**r*mag
                    k+=abs(c)*h**r*(2**offset1//2)
                need(k==bound,'quantization')
                up.append((n+e*limit+k).bit_length())
            need(max(up)<=370 and 2048*e+b0<32*BIG,'width or mass')
            study.append(dict(norm=h,degree=d,logits=256*h+1,site=e,quantD=b0,quantN=b1,
                              numerator_error=e*(1<<18)+b1,mass_error=2048*e+b0,partial_bits=up))
    return dict(sha=digest(buf),used=END,grid=4097,scale=BIG,spec=SPEC,reports=study)
if __name__=='__main__':
    import json
    print(json.dumps(certify(make()),sort_keys=True,indent=2))
