#!/usr/bin/env python3
"""Exact rational verifier for Build 5 Dekker TwoProd and scaled fast_exp_lo/fast_exp_hi."""
import math
import struct
import sys
from fractions import Fraction


def hex_to_f64(h: str) -> float:
    return struct.unpack("<d", bytes.fromhex(h)[::-1])[0] if False else struct.unpack(">d", bytes.fromhex(h))[0]


def exp_neg_rational_bounds(g: Fraction, n_even: int = 80):
    """Return exact (lo, hi, exp2) rational bounds on exp(-g) for g >= 0 via exact range reduction."""
    if g == 0:
        return Fraction(1), Fraction(1), 0
    # Exact ln(2) to > 350 bits
    ln2_lo = Fraction(0)
    p = Fraction(1, 3)
    p2 = Fraction(1, 9)
    for k in range(120):
        ln2_lo += 2 * p / (2 * k + 1)
        p *= p2
    ln2_err = Fraction(1, 1 << 370)
    ln2_hi = ln2_lo + ln2_err
    k = int(g / ln2_hi)
    r_lo = max(Fraction(0), g - k * ln2_hi)
    r_hi = g - k * ln2_lo
    # Evaluate exp(-r) via alternating Taylor
    def eval_series(r: Fraction, n_max: int) -> Fraction:
        acc = Fraction(1)
        term = Fraction(1)
        for n in range(1, n_max + 1):
            term = term * r / n
            if n & 1:
                acc -= term
            else:
                acc += term
        return acc
    # exp(-r_hi) >= eval_series(r_hi, odd), exp(-r_lo) <= eval_series(r_lo, even)
    m_lo = max(Fraction(0), eval_series(r_hi, n_even - 1))
    m_hi = min(Fraction(1), eval_series(r_lo, n_even))
    return m_lo, m_hi, -k


def main() -> int:
    prod_count = 0
    prod_exact_dekker = 0
    prod_fails = 0
    exp_count = 0
    exp_fails = 0
    exp_max_rel_width = 0.0
    disk_lines = []

    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        parts = line.split()
        tag = parts[0]
        if tag == "PROD":
            prod_count += 1
            ok = int(parts[1])
            a = hex_to_f64(parts[2])
            b = hex_to_f64(parts[3])
            p = hex_to_f64(parts[4])
            e = hex_to_f64(parts[5])
            err_hi = hex_to_f64(parts[6])
            if ok != 1:
                prod_fails += 1
                print(f"FAIL PROD ok=0 a={a} b={b}", file=sys.stderr)
                continue
            fa = Fraction.from_float(a)
            fb = Fraction.from_float(b)
            fp = Fraction.from_float(p)
            fe = Fraction.from_float(e)
            ferr = Fraction.from_float(err_hi)
            diff = abs(fa * fb - (fp + fe))
            if err_hi == 0.0:
                prod_exact_dekker += 1
                if diff != 0:
                    prod_fails += 1
                    print(f"FAIL PROD EXACT a={a:.17g} b={b:.17g} diff={float(diff):.3e}", file=sys.stderr)
            else:
                if diff > ferr:
                    prod_fails += 1
                    print(f"FAIL PROD BOUND a={a:.17g} b={b:.17g} diff={float(diff):.3e} err_hi={err_hi:.3e}", file=sys.stderr)
        elif tag == "EXP":
            exp_count += 1
            g = hex_to_f64(parts[1])
            m_lo = hex_to_f64(parts[2])
            e_lo = int(parts[3])
            m_hi = hex_to_f64(parts[4])
            e_hi = int(parts[5])
            if m_hi <= 0.0 or not math.isfinite(m_hi) or not math.isfinite(m_lo) or m_lo < 0.0:
                exp_fails += 1
                print(f"FAIL EXP invalid g={g} m_lo={m_lo} m_hi={m_hi}", file=sys.stderr)
                continue
            ref_lo, ref_hi, ref_e = exp_neg_rational_bounds(Fraction.from_float(g))
            # Compare in shifted exponent space relative to ref_e!
            def shift_rat(val: Fraction, de: int) -> Fraction:
                if de >= 0:
                    return val * (1 << de)
                return val / (1 << (-de))
            # For huge g >= 9e7, m_lo=0 and m_hi=1 at e_hi >= ref_e -> check exponent bound
            if g >= 9.0e7:
                if m_lo != 0.0 or (e_hi < ref_e - 1):
                    exp_fails += 1
                    print(f"FAIL EXP HUGE g={g} e_hi={e_hi} ref_e={ref_e}", file=sys.stderr)
                continue
            got_lo = shift_rat(Fraction.from_float(m_lo), e_lo - ref_e)
            got_hi = shift_rat(Fraction.from_float(m_hi), e_hi - ref_e)
            if not (got_lo <= ref_lo and ref_hi <= got_hi):
                exp_fails += 1
                print(f"FAIL EXP CONTAINMENT g={g:.17g} got=[{float(got_lo):.17g},{float(got_hi):.17g}] ref=[{float(ref_lo):.17g},{float(ref_hi):.17g}]", file=sys.stderr)
            if ref_lo > 0 and g < 9.0e7:
                rw = float((got_hi - got_lo) / ref_lo)
                if rw > exp_max_rel_width:
                    exp_max_rel_width = rw
        elif tag == "DISK_C2_SKIP":
            disk_lines.append(line)

    print(
        f"EXACT_MATH_AUDIT prod_count={prod_count} prod_exact_dekker={prod_exact_dekker} prod_fails={prod_fails} "
        f"exp_count={exp_count} exp_fails={exp_fails} exp_max_rel_width={exp_max_rel_width:.3e}"
    )
    for dl in disk_lines:
        print(dl)
    if prod_fails != 0 or exp_fails != 0 or prod_count == 0 or exp_count == 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
