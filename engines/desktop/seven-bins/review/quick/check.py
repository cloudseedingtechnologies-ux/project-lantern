"""Independent integer and rational certificates, no reader imports or study data."""
from fractions import Fraction as F
from hashlib import sha256
from math import factorial
from pathlib import Path
import json


def require(condition):
    if not condition:
        raise ArithmeticError("quick review check failed")


ROOT = Path(__file__).resolve().parents[2]
PINS = {
    "branch/quick.py": "4f341661e05d2df400457b82b40c579783c99dac111d5d32bee2d044c1f19bf6",
    "scripts/desktop.py": "c9057303364c7d2cefb254f23a60873502b3eeb29a472eeb84319dd3b1bb7250",
}
for name, hexdigest in PINS.items():
    require(sha256((ROOT / name).read_bytes()).hexdigest() == hexdigest)

A, S, U, M = 1 << 149, 1 << 192, 1 << 133, 1 << 160
B = 2 * A
K = F(11, 4)
# e upper bound through order four plus a geometric tail starting at order five.
require(sum(F(1, factorial(j)) for j in range(5)) +
        F(6, 5 * factorial(5)) < K)
require(K**6 < 433 < F(3, 2)**15 < 438)
# The exponents in the gate's multiplication chain.
powers = [1]
for a, b in ((1, 1), (2, 1), (3, 3), (6, 6), (12, 3)):
    require(a in powers and b in powers)
    powers.append(a + b)
require(powers[-1] == 15 and B**15 == 1 << 2250)

# Independently provision from small to large j by successive Euclidean division.
q = S
remainders = []
for j in range(1, 47):
    q, r = divmod(q, j + 1)
    require(q == S // factorial(j + 1) and 0 <= r <= j)
    remainders.append(r)
require(q == 0 and factorial(47) > 2 * S)
image = b"LQ01" + bytes([192, 46, 18, 6, 149, 64, 7, 15]) + bytes(reversed(remainders))
require(len(image) == 58)
c = image[12]
require(c == S // factorial(46) == 1)
for j in range(46, 1, -1):
    c = c * j + image[59-j]
    require(c == S // factorial(j-1))
tail = F(48 * S, 47 * factorial(47))
require(tail < 1 and 2 * 46 + tail < 93)
errors = [j * 94 * K**(j-1) for j in range(1, 7)]
require(max(errors) == F(22708191, 256) < 1 << 17)
require(2 * U * (1 << 18) * (1 << 40) == S)

# Euclidean rounding and certification, all comparisons exact.
y_min = F(512, 7)
rho = F(11, 200)
eps = F(7, 1 << 50)
require(16 / y_min**2 + F(1, 256**2) == F(197, 65536) < rho**2)
require(F(1 << 151, S) / y_min == eps)
require((rho + 16*eps)/(1 - 8*eps) < F(1, 18) < F(1, 15) < F(1, 10))
require(64 * (1 + 100 * 2**2) == 25664)
center = 1 - 100*rho**2
radius = eps * (2*8 + 400*8*rho + 25664*eps)
require(center == F(279, 400) and radius < F(1, 1 << 39))
require(center - F(1, 1 << 39) > 1 - F(100, 18**2) == F(56, 81))

# Very conservative simultaneous magnitude envelopes. No allowance for sign
# is needed here because the final check is against 2559 magnitude bits.
d, n, E = 433*S*M, 433*S*M*U, M << 151
caps = {
    "gate_power": (3*A)**15,
    "gate_left": U*M*B**15,
    "gate_right": (U*M//2 + 512*M)*(3*A)**15,
    "horner_product": 3*S*A,
    "power_product": 433*S*S,
    "dot_d": d, "dot_n": n, "residual": 2*n,
    "identity": (2*U + U//128)*M,
    "shifted_slack": ((4*U + U//128)*d) << 39,
    "nq": 64*n, "nr": 128*n, "sq": 64*n*n, "sr": 256*n*n,
    "center": 25664*n*n, "E": E, "radius": E*(51328*n + 25664*E),
}
caps["endpoint"] = caps["center"] + caps["radius"]
width = {name: value.bit_length() for name, value in caps.items()}
require(max(width.values()) == 2551 <= 2559)

# All products are charged, except actual shifts. Each identity test compares
# directly, and at most one neighbor per coordinate can be that close.
cost = {
    "gate": (5+1, 1+6+1),
    "horner_and_powers": (45+46+5, 45+46),
    "mass_and_dots": (65*6, 6+65*6),
    "residual_and_accumulation": (64*3, 64*5),
    "guard": (64*(2+7), 64*2*2),
    "endpoints": (1+3, 1+2+2),
}
quick = tuple(map(sum, zip(*cost.values())))
fallback = tuple(x+y for x, y in zip(cost["gate"], (4474, 4509)))
remaining = tuple(x-y for x, y in zip((5158, 4522), fallback))
require(quick == (1264, 1076) and fallback == (4480, 4517) and remaining == (678, 5))


def lower_powers(tick):
    """Factorial coefficients computed directly, no image dependency."""
    h = 0
    for j in range(46, -1, -1):
        h = S // factorial(j) + h*tick//A
    out = [S]
    for _ in range(6):
        out.append(out[-1]*h//S)
    return out


# A second enclosure for spot checks. At order h the Taylor numerator is
# scaled by h! A^h. The tail from 57 onward is below 2/57!.
ticks = (0, 1, 1 << 49, 1 << 100, A//3, A//2-1, A//2, A//2+1, A-1, A)
for t in ticks:
    p = 1
    for h in range(1, 57):
        p = h*A*p + t**h
    q = factorial(56)*A**56
    upper = 57*p + 2*A**56
    for j, w in enumerate(lower_powers(t)):
        require(S <= w and w*q**j <= S*p**j)
        require(S*upper**j < (w + (1 << 17))*(57*q)**j)
        require(w*B**15 <= S*(B+t)**15)

# Independently enumerate the positive BF16 grid including the upper sentinel.
def unit(i):
    a, b = divmod(i, 128)
    return b if not a else (128+b) << (a-1)


require(unit(0x3f80) == U and unit(0x3f81) == U + U//128)
for i in range(0x3f81):
    v, w = unit(i), unit(i+1)
    gap = w - v
    require(gap >= 1 and gap == (1 if v < 128 else 1 << (v.bit_length()-8)))
    require(gap == 1 or 128*gap <= v)

# Three actual tokens using integer masses scaled by 2^144. The pair of
# orientations at coordinate two have opposite true sides of the same tie.
b, tick = 1 << 100, 1 << 49
require(tick*b == A and 1 < b <= 1 << 144)
require(unit(0x0200) == 1024 and unit(1) == 1)
weights = lower_powers(tick)
require(weights[1] == S + S//b)
mass = 2*b+1
require(1024*mass*B**15 > 512*(b+1)*(B+tick)**15)
dd = (b+1)*S + b*weights[1]
for n0, n1, true_index in ((0, b, 1), (b+1, 0, 0)):
    n2 = n0*S + n1*weights[1]
    require(2*n2 == dd and (2*n0 != b+1 or 2*n1 != b))
    # True distance sign from the midpoint, numerator multiplied by 2.
    # In both cases the expression is +/-[b*exp(1/b) - (b+1)].
    sign = 1 if true_index == 1 else -1
    require(2*n0 - (b+1) == -sign*(b+1) and 2*n1 - b == sign*b)
    require(b*(1 + F(1, b) + F(1, 2*b*b)) > b+1)
    n1_proxy = 1024*dd
    estimated = n1_proxy**2 + n2**2 - 100*n2**2
    e = mass << 151
    uncertainty = e*(2*(n1_proxy+n2) + 400*n2 + 25664*e)
    require(estimated > uncertainty > 0)
# Equality at the guard's non-strict certified distance, for a constant ratio.
q, p = 1 << 40, (1 << 39)+1
require((abs(2*p-q) << 39) == q)

print(json.dumps({
    "reviewed_sha256": PINS,
    "assumption": "validated bank, tick and verified ROM",
    "image": {"bytes": len(image), "sha256": sha256(image).hexdigest()},
    "bounds": {
        "weight_deficit_lt": str(max(errors)),
        "coordinate_error_lt": "2^-40",
        "proxy_norm_gt": str(y_min),
        "proxy_relative_lt": str(rho),
        "E_over_n_norm_lt": str(eps),
        "true_relative_lt": "1/18",
        "center_over_n_norm_squared_gt": str(center),
        "radius_over_n_norm_squared_lt": "2^-39",
        "lower_endpoint_over_n_norm_squared_gt": "56/81",
    },
    "magnitude_bits": width,
    "logical_products_then_additions": {
        "breakdown": cost, "quick": quick, "gate_plus_centered": fallback,
        "remaining_under_combined_maximum": remaining,
    },
    "divmods_separate": 64,
    "checks": {
        "independent_taylor_integer_enclosures": len(ticks)*7,
        "nonnegative_adjacent_pairs_including_sentinel": 0x3f81,
        "guard_accepts_exact_distance_2^-40": True,
    },
    "constructed_witness": {
        "tick": tick, "token_mass_exponents": [-44, -144, -44],
        "bins": [0, 0, 1], "coordinate_one_units": [1024]*3,
        "coordinate_two_units": [0, 0, 1], "other_coordinates": 0,
        "proxy_second": "1/2", "proxy_even_word": 0, "true_nearest_word": 1,
        "guard": False, "accuracy": "YES",
        "reversing_coordinate_two_assignments_gives_true_nearest_word": 0,
    },
    "scope": "source pins, constants and synthetic arithmetic only, no candidate execution",
}, indent=2, sort_keys=True))
