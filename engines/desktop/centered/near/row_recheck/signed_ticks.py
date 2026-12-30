#!/usr/bin/env python3
"""Emit the archived sorted signed ticks as compact JSON without a final newline."""
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json
import sys


def source(file, pin):
    data = (Path(sys.argv[1]) / file).read_bytes()
    if sha256(data).hexdigest() != pin:
        raise ValueError('input digest ' + file)
    return json.loads(data)


old = source('desktop_range.json',
             '9a6caadc622b61c879d8bfe94988dc345ca07a5539a2a92ba7796da184ee503f')
new = source('desktop_result.json',
             'f887c51dd87adea71220761b416ff8e9d4a9d8798cbb54bc09ef5b3939530c58')
positive = []
for a, k, *_ in old['proofs']:
    x = Fraction(a * 2**149, 2**k)
    if x.denominator != 1:
        raise ValueError('nonintegral tick')
    positive.append(x.numerator)
for t, a, k, *_ in new['added']:
    if Fraction(a * 2**149, 2**k) != t:
        raise ValueError('inconsistent addition')
    positive.append(t)
positive.sort()
if len(positive) != len(set(positive)) or positive[:126] != list(range(1, 127)) or 127 in positive:
    raise ValueError('repetition or gap')
signed = [-t for t in reversed(positive)] + [0] + positive
data = json.dumps(signed, separators=(',', ':')).encode()
if len(signed) != 3041 or sha256(data).hexdigest() != '4d20a0eaf4de3841cf1db3d69e77e278af2e2a6d9884cf6a917869fd3bd4efc4':
    raise ValueError('signed digest')
sys.stdout.buffer.write(data)
