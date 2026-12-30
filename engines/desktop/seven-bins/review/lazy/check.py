"""Exact checks for the filtered branch, independent of the reader code."""
from fractions import Fraction as F
from hashlib import sha256
from math import factorial
from pathlib import Path
import json


def require(condition):
    if not condition:
        raise ArithmeticError("lazy review check failed")


ROOT = Path(__file__).resolve().parents[2]
pins = {
    "branch/lazy.py": "53821a7fcf27c25098ca235c61c60282a53cb25080984f7a9ce7671818d71a1e",
    "branch/quick.py": "4f341661e05d2df400457b82b40c579783c99dac111d5d32bee2d044c1f19bf6",
    "engineering/lean_cpu.py": "267c4ab8acaeb63e36d0384cb76ae0f824fc4254938bb998c0549388245b7674",
    "engineering/fast_center.py": "688530a599ae48d7771381ca075588b71524e98e4dfee9939d7928f99cf7033f",
    "post/centered.py": "085f0c4ec8e52291e01ce11514787c95c9fa97344fa4c2c327a9522c23783707",
    "scripts/desktop.py": "c9057303364c7d2cefb254f23a60873502b3eeb29a472eeb84319dd3b1bb7250",
    "scripts/series.py": "25fb26fb57f7c69eb67262e1f7d2cdd76b8cfee37a392c16c8f817686905856f",
    "scripts/wide.py": "71a94166a50b99affc44251abbf096d2ab7acde33a2fda35f1de02199e870c99",
}
for name, hexdigest in pins.items():
    require(sha256((ROOT / name).read_bytes()).hexdigest() == hexdigest)

A, U, S, H, B = 1 << 149, 1 << 133, 1 << 192, 1 << 4800, 1 << 1600
K = F(11, 4)
require(factorial(47) > 2*S and 6*94*K**5 < 1 << 18)
require(factorial(73) << (64*73) > 2*H and 2*72+1 < 1 << 42)
require(factorial(128) << (32*128) > 2*H and 3*256 << 32 < 1 << 42)
require(6*K**5*((1 << 42)+1) < 1 << 53)
require(12*K**11*((1 << 42)+1) < 1 << 62)
require(399*(8*U)**2*(1 << 160)**2 < 1 << 601)
require(F(56, 81)*F(512, 7)**2 > 1 and ((1 << 62)+(1 << 64))*(1 << 601) < H)
low, high = F(2*U*(1 << 18), S), F(2*U*(1 << 53), H)
gap = F(1, 1 << 39)
require(low == gap/2 and high == F(1, 1 << 4613) and low+high < gap)
require(F(U+1, B) + 3*gap < F(1, 4))
require(5*U*(1 << 53) < 1 << 189 and F(1 << 189, H) < gap)
rho, eps = F(11, 200), F(7, 1 << 50)
require(0 < rho - 16*gap*F(7, 512))
require(F(197, 65536) < (rho - 16*gap*F(7, 512))**2)
require((rho + 16*eps)/(1-8*eps) < F(1, 18))
require(eps*(16+3200*rho+25664*eps) < gap)
require(1-100*rho**2-gap > F(56, 81))

# Check the signed three-limb representation at every threshold and carry edge.
slack_tests = 0
for r in range(161):
    g = 1 << (189+r)
    for anchor in (0, g, -g, B, -B, B*B, -B*B):
        for value in range(anchor-1, anchor+2):
            hm, l = divmod(value, B)
            h, m = divmod(hm, B)
            weak = ((h == 0 and m == 0 and l <= g) or
                    (h == -1 and m == B-1 and ((B-1)^l) < g))
            require(weak == (abs(value) <= g) and (h >= 0) == (value >= 0))
            slack_tests += 1


def unit(i):
    e, f = divmod(abs(i), 128)
    v = (128+f) << (e-1) if e else f
    return -v if i < 0 else v


# Every signed adjacent pair, on the threshold, just inside, both crossing
# directions, high ties and proxy ties. Perturbations have denominator 2^42.
pairs = ((-16,-9), (-15,-8), (-1,1), (1,-1), (-1,0), (1,0),
         (0,-1), (0,0), (0,1), (15,8), (16,9))
q = 1 << 42
checks = 0
for i in range(-0x3f80, 0x3f80):
    mid = unit(i) + unit(i+1)
    for a,b in pairs:
        require(abs(a-b) < 8)
        n = mid*(q//2) + a
        j = i + int(a > 0 or (a == 0 and i % 2))
        z = unit(j)
        left = 2*n - q*(unit(j-1) + z)
        right = q*(unit(j+1) + z) - 2*n
        require(min(left, right) >= 0)
        side = -1 if left << 37 < q else 1 if right << 37 < q else 0
        require(bool(side) == (abs(a) < 16))
        if side:
            selected = z + unit(j+side)
            require(selected == mid)
            slack = 2*(mid*(q//2)+b) - q*selected
            if ((j & 1) if not slack else ((slack > 0) == (side > 0))):
                j += side
        expected = min((i, i+1), key=lambda v: (abs(unit(v)*q-mid*(q//2)-b), v%2))
        require(j == expected)
        checks += 1


def weights(scale, degree, reductions, tick):
    x = 0
    for j in range(degree, -1, -1):
        x = scale//(factorial(j) << (reductions*j)) + (x*tick)//A
    for _ in range(reductions):
        x = x*x//scale
    out = [scale]
    for j in range(6):
        out.append(out[-1]*x//scale)
    return out


def dot(a, b):
    return sum(x*y for x,y in zip(a,b))


# Repeated coordinate at all 64 positions. Both cases use valid BF16 tokens.
b = 1 << 100
require((unit(512), unit(513)) == (1024, 1032))
cases = {}
for name, tick, d, v, word in (
        ("all_changed", 1 << 49, [b+1, b], [1024*(b+1), 1032*b], 513),
        ("all_identities", 1 << 144, [1 << 145]*7, [1028 << 145]*7, 512)):
    require(sum(v)*(2*A)**15 > 512*max(d)*(2*A+tick)**15)
    L = weights(S, 46, 0, tick)
    W = weights(H, 72, 0, tick) if tick <= 1 << 85 else weights(H, 127, 32, tick)
    n, den = dot(v, L), dot(d, L)
    require(n == 1028*den)
    nh, dh = dot(v, W), dot(d, W)
    delta = 2*nh-2056*dh
    require(0 <= delta < dh and 512+int(delta > 0) == word)
    weak = abs(delta) <= 1 << (189+(sum(d)-1).bit_length())
    require(weak == (word == 512) == all(x == 1028*y for x,y in zip(v,d)))
    r, E = n-unit(word)*den, sum(d) << 151
    require(64*(n*n-100*r*r) > E*(128*n+25600*abs(r)+25664*E))
    cases[name] = {"tick": tick, "resolutions": 64, "low": 512, "final": word,
                   "guard": True, "strict_lower_margin": True}

# Logical product and addition counts. Count mass minus one in the locator.
base = (6+96+390+128+192+4, 8+91+396+1+256+320+5)
require(base == (816, 1077))
ledger = {"no_high_base": base}
for name, terms, squares in (("small",71,1), ("general",126,33)):
    p = 4*terms + 2 + 10*squares + 16*10
    a = 5*terms + 2 + 9*squares + 15*10
    ledger[name+"_powers"] = p, a
    ledger[name+"_all_64"] = base[0]+p+18+28*64, base[1]+a+18+23*64
require(ledger["general_all_64"] == (3622,3646) and ledger["small_all_64"] == (3082,3083))
require(3622 + 448 < 4480 and 3646 + 64 < 4517)
require(4474-6+1+6 <= 4480 and 4509-6+6+8 == 4517)
require(4018+6 < 4480 and 4226+8 < 4517)
ledger["combined_upper"] = 4480,4517
require(7*(32+24+40) + 4*128 + 6*64 <= 2048)
scratch = 39*208 + 9*240 + 20*320 + 1024 + 2048
require(scratch == 19744 < 22896 and 22896+16727+1340+58 == 41021)
print(json.dumps({
    "reviewed_sha256": pins, "scope": "standalone exact arithmetic, no reader execution",
    "centered_margin_positive_given_wide_proof": True,
    "signed_midpoint_tests": checks, "signed_slack_tests": slack_tests,
    "low_to_high_distance_lt": "2^-39", "true_relative_error_lt": "1/18",
    "lower_endpoint_over_low_squared_numerator_norm_gt": "56/81",
    "constructed_cases": cases, "products_then_additions": ledger,
    "maximum_divmods": 64, "filtered_scratch_bytes": scratch, "combined_logical_bytes": 41021,
}, sort_keys=True, indent=2))
