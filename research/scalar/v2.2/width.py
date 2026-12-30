"""Conservative signed widths for the logical v2.2 formulas, independent of scored inputs."""
from math import factorial, prod, isqrt
from fractions import Fraction as F
import json

N = 1 << 20
V = 128
Q = 16
Q128 = 1 << 128
Q160 = 1 << 160
E = 55 * Q128
BF = 1 << 133
DEN2 = 2 * 512**2


def require(ok, why):
    if not ok:
        raise ValueError(why)


def up(a, b):
    return (a + b - 1) // b


def signed(a):
    require(a >= 0, 'absolute envelope')
    return a.bit_length() + 1


def capped(bits, **terms):
    out = {k: signed(v) for k, v in terms.items()}
    for k, width in out.items():
        require(width <= bits, (k, width, bits))
    return out


def exp_rom():
    # e^4 < 55 certified without evaluating exp. Bound all inner majorants by e^4.
    partial = sum(F(4**j, factorial(j)) for j in range(21))
    top = partial + F(4**21, factorial(21)) / (1 - F(4, 22))
    require(top < 55, 'e^4')
    require(55 * 4**81 * Q160 < factorial(81), 'degree 80 tail')
    require(top * Q160 + 55 + 1 <= 55 * Q160, 'Q160 endpoints')
    return capped(512, horner_product=55 * Q160 * Q * V, horner_divisor=512 * 80,
                  horner_sum=56 * Q160, table_endpoint=E)


def chord():
    # Nonnegative secant gap per token <= e^4*q^2*256^2/(4*DEN2).
    span = 256
    cross = span**2 // 4
    cap = up(E * cross * Q**2, DEN2)
    hi = N * cap
    var = N**2 * V**2
    rad = N * cap * hi * var
    require(cap == 8 * E, 'secant cap')
    widths = capped(512,
                    secant_terms=4 * E * span * N * V,
                    secant_correction=E * N * cross * Q**2 * V,
                    covariance_radicand=rad,
                    rounded_root_square=(isqrt(rad)+1)**2,
                    covariance_numerator=N * V * hi + isqrt(rad) + 1,
                    conservative_box_correction=V * hi)
    # Optional symmetric outer products over final scalar K and four V components.
    state = capped(64, count=N, sum_per_axis=N * V, second_sums=N * V**2)
    return dict(state_bits=state, work_bits=widths)


def histogram(grid):
    md = max(min(abs(k - g) for g in grid) for k in range(-128,129))
    require(md <= 32, 'nearest grid')
    state = dict(count=signed(N), value_sum=signed(N * V),
                 delta_sum=signed(N * md), delta_value_sum=signed(N * md * V),
                 square_sum=signed(N * md**2), value_endpoint=signed(V))
    for k, bits in zip(state, (32,32,32,40,32,16)):
        require(state[k] <= bits, k)
    work = capped(512, first_order=E * N * V * (512 + Q * md),
                  second_order=E * Q**2 * N * md**2 * V,
                  combined_before_rounding=4 * DEN2 * E * N * V)
    return dict(max_abs_delta=md, state_bits=state, work_bits=work,
                bytes_per_bin=5*4+4+4*5+4+8*2)


def trial(m):
    grid = [16*(2*j-m) for j in range(m+1)]
    hist = histogram(grid)
    bounds = [max(abs(prod(k - h for h in grid[:j])) for k in range(-128,129))
              for j in range(m+2)]
    r = factorial(m)*32**m
    w = prod(128 - h for h in grid)
    require(abs(prod(-128 - h for h in grid)) == w, 'common endpoint factor')
    coeff = []
    state = []
    bytes_mom = 0
    for j in range(m+2):
        size = 8 if j <= 4 else 12
        state.append(capped(size*8, mass=N*bounds[j], value=N*V*bounds[j]))
        bytes_mom += 5 * size * (2 if j == m+1 else 1)
        if j <= m:
            den = 32**j * factorial(j)
            require(r % den == 0, 'Newton normalization')
            coeff.append((1 << j) * E * (r // den))
    require(bytes_mom <= 512 and (m+1)*hist['bytes_per_bin'] <= 512, 'summary layout')
    b = sum(bounds[j] * coeff[j] for j in range(m+1))
    h = b + r * E
    work = b*w + h*bounds[-1]
    # Includes all partial sums by the triangle inequality. For a disjoint cover
    # charge one outward unit per token. Exact opens and A,C fit the same guard.
    endpoint_per_token = max(16*E, up(work,r*w)+1)
    d = N*endpoint_per_token
    v = V*d
    basic = capped(512, denominator=r*w, forward_differences=(1<<m)*E,
                   scaled_coefficient=max(coeff), endpoint_product=h,
                   before_division=N*V*work + r*w, interval_D=d, interval_N=v,
                   transient_replace_sum=3*v,
                   priority=2*(4*v + V*d),
                   gate_argument=99*v*BF + 100*V*d*(1<<261),
                   midpoint_comparison=8*(BF*v + V*d*(1<<261)))
    gate = {}
    for key, z in [('unit_range',BF),('finite_range',255<<253)]:
        term = 99*v*BF + 100*V*d*z
        gate[key] = capped(1024, squared_left=4*term**2,
                           squared_right=4*(10*V*d*z)**2)
    return dict(degree=m, raw_product_bounds=bounds, moment_state_bits=state,
                moment_data_bytes=bytes_mom, histogram_data_bytes=(m+1)*hist['bytes_per_bin'],
                numerator_scale=r*w, histogram=hist, work_bits=basic, gate_bits=gate)


def check():
    return dict(max_tokens=N, key_and_value_bound=V, max_abs_query=Q,
                rom=exp_rom(), chord=chord(), grids=[trial(6),trial(7)])


if __name__ == '__main__':
    print(json.dumps(check(), sort_keys=True, indent=2))
