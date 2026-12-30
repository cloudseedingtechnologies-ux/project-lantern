"""Two legal streams with identical Port32 packets, opposite nearest words.

Construct the data from prescribed integer coefficients and verify the same
handwritten packet for both. The true signs follow analytically in README.md.
"""
import hashlib
from pathlib import Path
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "lens_audit")]
import port_ref
from lens_edge import FACTORS
from fixture import raw, ROM, WEIGHT, QUERIES


def check(ok, why):
    if not ok:
        raise ArithmeticError(why)


def coefficients(case):
    if case not in (0,1):
        raise ValueError("case must be 0 or 1")
    p = [1]
    for f in FACTORS[:36]:
        p = [x-y for x,y in zip([0]*f+p, p+[0]*f)]
    k,b,c = ((10,1,1), (48,5,6))[case]
    a = [b*x-c*y for x,y in zip([0]*k+p,p+[0]*k)]
    check(len(a) <= 256, "support")
    return a + [0]*(256-len(a))


def stream(case):
    rows = []
    for k, v in enumerate(coefficients(case), -128):
        quotient, rest = divmod(257+v, 8)
        for j in range(8):
            tick = quotient + (j < rest)
            check(-128 <= tick <= 128, "value tick")
            rows.append((k,tick,0,0,0))
    return rows


def packet():
    lower = (125*1024 + 513).to_bytes(3, "little")
    upper = (125*1024 + 515).to_bytes(3, "little")
    return (bytes([0,0,14,0,0,0,0]) + lower*15 + upper*17).ljust(15872, b"\0")


def certify(case, verbose=False):
    port_ref.verify_rom(ROM)
    seq = coefficients(case)
    check((min(seq),max(seq)) == ((-142,142),(-520,613))[case], "coefficient range")
    physical = raw(stream(case))
    boxes = port_ref.layout(physical, packet(), ROM)
    corrections = {}
    for q in QUERIES:
        base = sum(WEIGHT[k*q] for k in range(-128,128))
        correction = sum(WEIGHT[k*q]*v for k,v in enumerate(seq,-128))
        corrections[q] = correction
        # In the h=125 grid the rational coordinate is 514 + 2*correction/base.
        check(0 < 2*abs(correction) < base, "small nonzero perturbation")
        check((correction > 0) == (q >= -1), "side of Q250 midpoint")
        mant = 515 if q >= -1 else 513
        check(boxes[q] == ((mant << 125,0,0,0),3,2 << 125,14), "decoded box")
        word = 0x3E81 if q >= -1 else 0x3E80
        check(port_ref.vote(*boxes[q]) == ((word,0,0,0),"YES"), "vote")
    check((corrections[-1],corrections[1]) == ((119,179),(1345,1263))[case],
          "Q250 perturbations")
    # e^(48/512) < 1/(1-48/512) < 6/5. True side is positive for
    # case 0, negative for case 1. Q250 error < 2^-110 in least units.
    check(5*512 < 6*(512-48), "sign of second true factor")
    # Rational distance from midpoint < 1/16 tick = 2^122 least units.
    # Add the approximation error and remain below 1/8 tick.
    check((1 << 122) + 1 < (1 << 123), "nearest neighbors")
    if verbose:
        print("case",case,"raw sha256",hashlib.sha256(physical).hexdigest())
        print("correction at q=-1,1",corrections[-1],corrections[1])
        print("q=1 delivered 0x3e81, exact nearest",("0x3e81","0x3e80")[case],
              "all 32 votes YES")
    return boxes


if __name__ == "__main__":
    print("Python",sys.version.split()[0],sys.platform,
          "affinity",sorted(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else None,
          "nice",os.nice(0) if hasattr(os,"nice") else None)
    check(certify(0,True)==certify(1,True),"same packet, different boxes")
    print("common verified 15,872-byte packet sha256",hashlib.sha256(packet()).hexdigest())
