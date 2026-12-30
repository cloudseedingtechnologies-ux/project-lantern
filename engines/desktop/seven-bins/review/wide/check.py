"""Review constants and arithmetic identities only. Never imports a reader."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from math import factorial
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'desktop.py':'c9057303364c7d2cefb254f23a60873502b3eeb29a472eeb84319dd3b1bb7250',
    'limbs.py':'78a2175a24437381415c8d88f20fa27e4bd1e249062571c1f799b5b3acc50f73',
    'geometry.py':'25ae6f047209ba224cdae8ae77bbcb73c48f3e4411ede88054ccfd4b23fd4a8a',
    'wide.py':'71a94166a50b99affc44251abbf096d2ab7acde33a2fda35f1de02199e870c99',
    'wide.bin':'325e2362acf35fb863e34a118034660a2c423a140abe5c2fdd64fcd55ee766a0',
}
U, V, S = 1<<133, 1<<136, 1<<4800
B, W, H = 1<<1600, 1<<2400, 1<<1200
delta, tau, xi = F(1<<42,S), F(V<<42,S), F(V*V<<64,S)


def need(ok):
    if not ok:
        raise ArithmeticError('review inequality or pin mismatch')


def image():
    for file,digest in PINS.items():
        need(sha256((ROOT/'scripts'/file).read_bytes()).hexdigest()==digest)
    # Compute forward quotients without invoking the original provisioner.
    a = S
    fields = []
    for i in range(128):
        a, r = divmod(a,(i+1)<<32)
        need(a == S//(factorial(i+1)<<((i+1)*32)))
        if i:
            fields.append(r.to_bytes(5,'little'))
    need(a==0 and (factorial(128)<<4096)>2*S)
    buf = bytes.fromhex('4c57303304b006407f202a0c95400703')+b''.join(reversed(fields))
    need(len(buf)==651 and buf==(ROOT/'scripts'/'wide.bin').read_bytes())
    return len(buf)


def constants():
    need(F(8,3)+F(5,96) < F(11,4))
    need(F(11,4)**6 < 433 and F(11,4)**12 < 1<<18)
    need(3*256*(1<<32) < 1<<42)
    for j in range(1,13):
        need(j*F(11,4)**(j-1)*((1<<42)+1) < 1<<(53 if j<=6 else 62))
        need(j*delta+F(j-1,S) < (7 if j<=6 else 13)*delta)
    need(tau==F(1,1<<4622) and xi==F(1,1<<4464))
    need(8*xi==F(1,1<<4461))
    need(F(7,2)/(1-7*delta) < F(351,100))
    e = F(351,100)*tau
    need(F(U+1,B)+e < F(1,1<<1465))
    need((1-2*e)/2 > F(49,100))
    need(2*e/F(10,11) < xi/1000)
    need(F(201,899)<F(224,1000))
    need(200*e*F(224,1000) < 160*tau*(1-7*delta)**2)
    penalty = 8192*tau*V/F(49,100)**2
    need(penalty < xi/100)
    power = 1+F(13,1<<22)
    def bound(rho):
        return power*(1+rho)**2*(99+F(200,V)+F(100,V*V))
    need(power*401/F(49,100)**2 + F(1,100) < 2000)
    need(2000*xi < 100*F(1001,10000)**2-1)
    need(bound(F(101,1000)) < 137)
    need(F(79,10)*(20-790*xi)>150>138 and 8*20>138)
    need(bound(F(1001,10000)) < F(11982,100))
    a = F(5999,1000)
    need(a*(20-100*a*xi)>F(11997,100)>F(11983,100))
    need(6*20>F(11983,100))


def widths():
    need(W**2==H**4==B**3==S)
    need((W-1)*(128<<32)+(1<<39)<1<<2440)
    need((4*W<<149)+(1<<150)<1<<2552)
    need(4*(H<<18)**2+(1<<1239)<1<<2439)
    need(1<<2439 == H*(1<<1239))
    need(401*V*V*(1<<320)<1<<601)
    need(5*433*U*(1<<160)*B+5 < 1<<1905)
    need((1<<601)*(B<<18)+(1<<605)<1<<2220)
    need((1<<601)*B+(1<<665)+(1<<605)<1<<2202)
    need(64*(U<<160)**2==1<<592)
    need(4*(1<<592) < (1<<600))
    need((42+146+136+2*169)==662)
    for r in range(161):
        m = 1<<r
        need(5*U*m*(1<<53) < 1<<(42+11+136+r) < B)
        need((433*m*B-1).bit_length()-1600 <= r+9)
        need((1 << (42+146+136+2*(r+9))) < B)
    c = 1<<601
    first,second = 2*c*c, 8*c**4
    det = 3*c*first
    end = 4*c*det
    need(first==1<<1203 and second==1<<2407)
    need(det<1<<1806 and end<1<<2409)
    need(max(6*c,5*first,4*second,3*end)<1<<2411)


def identities():
    radix = 1<<600
    vals = [0,1,-1,U,-U,1<<293,-(1<<293)]
    for x,y in product(vals, repeat=2):
        a = x+y*radix
        b = ((a>>600)<<1200)|(a&(radix-1))
        if a&(1<<599):
            b |= (radix-1)<<600
        need(b == x+y*radix**2)
    # Probe exact negative guard boundaries and the negative penalty encoding.
    tests = 0
    for r in range(161):
        g = 1<<(42+11+136+r)
        for val in [0,1,g-1,g,g+1,B-1,B,B*B-1,B*B,B*B+1]:
            for sg in [-1,1]:
                n = sg*val
                h,b = divmod(n,B*B)
                m,l = divmod(b,B)
                weak = (h==0 and m==0 and l<=g) or (h==-1 and m==B-1 and (B-1)^l<g)
                need(weak == (abs(n)<=g))
                tests += 1
    for p in [1,1<<188,1<<662]:
        need((-B+(B-1))*B+(B-p)==-p)
    # Independent integer convolution bounds and carry indexing.
    inputs = [S,S+1,(S<<18)-1, (233*S+79*H**2-1), S+H**3+H-1]
    for x,y in product(inputs,repeat=2):
        def digits(v):
            return [v%H,(v//H)%H,(v//H**2)%H,v//H**3]
        a,b = digits(x),digits(y)
        carry = 0
        out = []
        for j in range(7):
            w = sum(a[i]*b[j-i] for i in range(4) if 0<=j-i<=3)+carry
            need(0<=w<1<<2439)
            carry,d = divmod(w,H)
            out.append(d)
        need((carry*H+out[6])*H**2+out[5]*H+out[4]==x*y//S)
    return dict(guard=tests,packed=len(vals)**2,convolutions=len(inputs)**2)


def cost():
    t = 32+11
    rows = {
        'coefficient_and_horner':(4*126+2,5*126+2),
        'four_digit_products':(16*t,(16-7+6)*t),
        'contract_and_normalize':(65*6*3,65*(1+5*3+2)),
        'midpoint_and_side':(64*4,64*(1+3+2)),
        'symbolic_ties':(64*7,0),
        'gram_pack_and_update':(64*10,64*(4+10)),
        'gram_unpack':(0,10+36),
        'polar_and_bands':(7*3+28*3,7+28*2+28),
        'interval':(12*3,1+11*3+12+2+4),
        'shifted_signs':(0,78),
        'row_sums':(0,42),
        'dominance':(0,sum(s*(s-2) for s in (7,6,5,4))),
        'pivots':(2*(21+15)+18+3+36+40,21+15+9+2+24+30),
        'mass_and_negative_penalty':(0,6+1),
    }
    totals = tuple(map(sum,zip(*rows.values())))
    need(totals==(4018,4226))
    return dict(products=totals[0],adds=totals[1],rounding_divmods=64,
                product_headroom=5158-totals[0],add_headroom=4522-totals[1])


if __name__=='__main__':
    constants()
    widths()
    print(json.dumps(dict(status='PASS',scope='pins, image and arithmetic only',
                          image_bytes=image(),sha256=PINS,probes=identities(),cost=cost(),
                          python=sys.version.split()[0]),indent=2,sort_keys=True))
