"""Exact constants for the mathematical review. Reads but never runs desktop.py."""
from fractions import Fraction as F
from hashlib import sha256
from math import factorial
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "scripts" / "desktop.py"
PIN = "c9057303364c7d2cefb254f23a60873502b3eeb29a472eeb84319dd3b1bb7250"
P, V = 2254, 1 << 136
S = 1 << P


def require(condition):
    if not condition:
        raise ArithmeticError("Review constant or input mismatch")


def build(m, R, e):
    # Coefficient identity and storage, independent of the provisioned image.
    den = factorial(m + 1) << ((m + 1) * R)
    require(den > 2 * S)
    bytes_used = 16
    for i in range(1, m + 1):
        divisor = (i + 1) << R
        bot = factorial(i) << (i * R)
        val = S // bot
        q, rem = divmod(val, divisor)
        require(q == S // (divisor * bot))
        size = (i.bit_length() + R + 7) // 8
        require(0 <= rem < divisor <= 1 << (size * 8))
        bytes_used += size
    require(bytes_used == (411 if R == 0 else 338))
    err = ((2 * m + 2) * (1 << R) - 1) * (3 if R else 1)
    require(err < 1 << e)
    require(6 * 3**5 * (1 << e) + 5 * 3**4 < 1 << (e + 11))
    require(6 * (1 << e) + 5 < 7 * (1 << e))
    require((1 << (e + 11 + 136 + 160)) * 100 < S)
    tau = F(V << e, S)
    require((1 << 20) * tau.denominator <= (1 << 2232) * tau.numerator)
    return dict(m=m, R=R, e=e, rom_bytes=bytes_used,
                upper_exclusive_ticks=err,
                yes_gap_power=136 + e - P + 2, no_gap_power=136 + e - P + 7,
                front_products=2*m-1 + 4*(R+5), front_adds=2*m-1 + 3*(R+5))


def widths():
    # e <= 1+1+1/2+1/6 + (1/24)/(1-1/5) < 11/4.
    require(F(8, 3) + F(5, 96) < F(11, 4))
    require(F(11, 4)**6 < 433)
    require(5 * 433 * (1 << (P + 160 + 133)) < 1 << 2559)
    require(3 * S * (1 << 149) < 1 << 2559)
    require(401 * V**2 < 1 << 281)
    for r in range(161):
        b = 187 - (((r+5)*171) >> 10)
        require(b == 187 - (r+5)//6 and 160 <= b <= 187)
        least_M = (1 << (r-1)) + 1 if r else 1
        require((1 << (12*b)) * least_M**2 >= 1 << 2232)
        for actual_b in {b, 160}:
            require(2*r+12*actual_b <= 2244)
            require((1 << (281+2*r)) * (3 << actual_b)**12 < 1 << 2545)
            k = (P - actual_b + 1)//2
            require(1034 <= k <= 1047)
            require(12*actual_b+146+136+2*(r+9)+39-P < 2559)
            require(actual_b + 39 - P <= -2028)
    require((1 + F(1, 1 << 2028))**12 < 2)
    require(2*(1 << 2545)+24 < 1 << 2547)
    # Split product. The second multiplicand can be up to 433 radix squares.
    for k in [*range(1034,1048), 1127]:
        W = 1 << k
        x = (1 << (2547-k)) + 1
        z = 433*W
        require(x*z < 1 << 2556)
        require(x*W+W*z+W < 1 << 2549)
        require(W**2 < 1 << 2559)
    require(433 * (1 << 2547) + 1 < 1 << 2556)


def margins():
    delta = F(1, 1 << 2215)
    xi = F(1, 1 << 1900)
    ymin = F(49,100)
    eps = F(351,100) * xi
    require(F(7,2)/(1-7*delta) < F(351,100))
    require((1-2*eps)/2 > ymin)
    require(1+2*eps/ymin < F(1001,1000))
    require(F(1,10)+2*eps/F(10,11) < F(101,1000))
    require(F(201,899) < F(224,1000))
    require(200*F(351,100)*F(224,1000) < 160*(1-7*delta)**2)
    q = F(1,1 << 159)
    a = F(1,1 << 18)
    require(6*V*q/ymin < a)
    require((1+q)**10 < 2)
    extra = 401*264*V*q/ymin + F(8190,1 << 20)/ymin
    require(extra < F(1,20))

    def derivative(rho):
        u, v = 1+a, rho+2*a
        return 6*(u+100*v), 6*(u**2+100*v*(1+rho+v))

    p, w = derivative(F(101,1000))
    require(p+extra < 67 and w < 80)
    p, w = derivative(F(1001,1000))
    require(p+w+extra < 2500)
    split = F(9,2)
    require(F(101,1000)*split+eps < F(46,100))
    require(F(67)*F(1101,1000)+F(80,V) < 74)
    require(67/split+F(80,V) < 15)
    require(4-F(702,100)/split > 2)
    require(20-400*xi > 19 and 4*19 > 74 and 2*19 > 15)
    require(15+8192*F(1101,1000)/split < 20*128)
    require((2500+8192*F(2001,1000))/ymin < 40000)
    require(40000*xi < 100*F(101,1000)**2-1)


if __name__ == "__main__":
    require(sha256(SOURCE.read_bytes()).hexdigest() == PIN)
    specs = [build(325,0,10), build(65,30,39)]
    widths()
    margins()
    print(json.dumps(dict(status="PASS", scope="source pin and rational inequalities only",
                          source_sha256=PIN, builds=specs, mass_exponents=161,
                          python=sys.version.split()[0]), sort_keys=True, indent=2))
