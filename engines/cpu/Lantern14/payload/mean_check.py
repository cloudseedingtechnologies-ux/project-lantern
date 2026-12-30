"""Exact equal-score cancellation witness for 132-by-64 BF16 attention.

verify(raw, row[, proof]) checks an accepted row with zero weight debit.
controls(raw, row) challenges that check on the two cancellation families.
The caller verifies external request binding and individual mass brackets.
This module is independent of the capture program and the fixture generator.
"""
from fractions import Fraction as F
from functools import lru_cache
from math import isfinite
import struct

T, D = 132, 64
FORM = {'BF16': (2, 0x7f7f), 'FP32': (4, 0x7f7fffff), 'FP64': (8, 0x7fefffffffffffff)}


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


@lru_cache(8192)
def _value(word, mode):
    # BF16 has the same exponent field as binary32. Append 16 zero low bits.
    if mode == 'FP64':
        x, = struct.unpack('<d', word.to_bytes(8,'little'))
    else:
        x, = struct.unpack('<f', (word << (16 if mode == 'BF16' else 0)).to_bytes(4,'little'))
    _require(isfinite(x), 'nonfinite word')
    return F.from_float(x)


@lru_cache(24)
def _identity(raw):
    _require(type(raw) is bytes and len(raw) == 2*D*(1+2*T), 'stored shape')
    words = struct.unpack('<16960H', raw)
    q = [_value(w,'BF16') for w in words[:D]]
    scores, vectors, groups = [], [], {}
    for i in range(T):
        k = D*(i+1)
        v = D*(i+1+T)
        score = sum((x*_value(w,'BF16') for x,w in zip(q,words[k:k+D],strict=True)),F())
        scores.append(score)
        vectors.append(tuple(_value(w,'BF16') for w in words[v:v+D]))
        groups.setdefault(score,[]).append(i)
    # Equal logits give equal masses within a group. If each group's mean
    # equals mu, the attention numerator is mu times its positive denominator.
    mu = None
    for ids in groups.values():
        mean = tuple(sum((vectors[i][j] for i in ids),F())/len(ids) for j in range(D))
        if mu is None:
            mu = mean
        _require(mu == mean, 'unequal group means')
    return mu, tuple(scores), tuple(vectors)


def _centers(mu, scores, vectors, proof):
    _require(len(proof) == T,'proof size')
    best = max(scores)
    ties = {}
    nums = []
    for s,(g,lo,hi) in zip(scores,proof,strict=True):
        _require(all(type(x) is int for x in (g,lo,hi)), 'proof integer')
        _require((best-s)*(1<<266) == g, 'inexact gap')
        _require(0 <= lo <= hi <= 1<<1280, 'mass order')
        _require(ties.setdefault(s,(lo,hi)) == (lo,hi), 'mass differs within tie')
        nums.append(lo+hi)
    denom = sum(nums)
    _require(denom > 0, 'center normalization')
    for j in range(D):
        num = sum((n*v[j] for n,v in zip(nums,vectors,strict=True) if v[j]),F())
        _require(num == denom*mu[j], 'weighted center differs from exact mean')


def _words(row, key, mode, n):
    width = FORM[mode][0]
    text = row[key]
    _require(type(text) is str and len(text) == 2*n*width, 'word count')
    b = bytes.fromhex(text)
    _require(len(b) == n*width, 'byte count')
    return tuple(int.from_bytes(b[i:i+width],'little') for i in range(0,len(b),width))


def _nearest(x, word, mode):
    # Bracket the candidate by adjacent encodings. A midpoint belongs to
    # the even significand. No floating-point operation computes a distance.
    width, last = FORM[mode]
    sign = 1 << (width*8-1)
    n = word & (sign-1)
    _require(bool(word & sign) == (x < 0) and n <= last, 'sign or range')
    dist = abs(_value(n,mode)-abs(x))
    for other in (n-1,n+1):
        if 0 <= other <= last:
            d = abs(_value(other,mode)-abs(x))
            _require(dist < d or (dist == d and n%2 == 0), 'not nearest even')
    if n == last:
        _require(2*dist < _value(n,mode)-_value(n-1,mode), 'rounding overflow')


def _sq(seq):
    return sum((v*v for v in seq), F())


def verify(raw, row, proof=None):
    _require(row['ok'] is True and type(row['fallback']) is bool, 'observed delivery')
    mode = row['mode']
    _require(mode in FORM,'return format')
    mu,scores,vectors = _identity(raw)
    if proof is not None:
        _centers(mu,scores,vectors,proof)
    rep,w,p,a,o,e = [_value(t,'FP64') for t in _words(row,'budget','FP64',6)]
    _require(rep == w == p == 0, 'unexpected weight or decoding debit')
    _require(0 <= a <= e and o >= 0,'budget order')
    yw = _words(row,'y','FP64',D)
    zw = _words(row,'z','FP64',D)
    nw = _words(row,'native',mode,D)
    y = [_value(t,'FP64') for t in yw]
    z = [_value(t,'FP64') for t in zw]
    for j in range(D):
        _nearest(mu[j],yw[j],'FP64')
        _nearest(mu[j],nw[j],mode)
        _nearest(y[j],nw[j],mode)
        _require(z[j] == _value(nw[j],mode) and zw[j]>>63 == nw[j]>>(8*FORM[mode][0]-1),
                 'native widening')
    _require(_sq(v-t for v,t in zip(y,mu)) <= a*a <= e*e, 'arithmetic and proxy bound')
    _require(_sq(u-v for u,v in zip(y,z)) <= o*o, 'output debit')
    _require(100*_sq(v-t for v,t in zip(z,mu)) <= _sq(mu), '10 percent')
    if not any(z):
        _require(not any(mu) and not any(y) and e == 0, 'unjustified zero')
    # Squaring sqrt(s)+99e <= 10||z|| requires a nonnegative remainder.
    s = _sq(99*u-100*v for u,v in zip(y,z))
    k = (99*e)**2
    r = 100*_sq(z)-s-k
    _require(r >= 0 and r*r >= 4*s*k, 'Box-03')
    return True


def controls(raw, row):
    verify(raw,row)
    mu,scores,vectors = _identity(raw)
    rejected = []
    def reject(data, rec, reason, label):
        try:
            verify(data,rec)
        except ValueError as exc:
            _require(str(exc) == reason, 'unexpected control failure '+str(exc))
            rejected.append(label)
        else:
            raise ValueError('missed '+label)
    # Change one zero K component with Q=1 to the smallest positive BF16.
    # Large products still cancel, but the changed score is now 2^-133.
    words = struct.unpack('<16960H',raw)
    i,j = next((i,j) for i,s in enumerate(scores) if s == 0 and vectors[i] != mu
               for j in range(D) if words[j] == 0x3f80 and words[D*(i+1)+j] == 0)
    changed = bytearray(raw)
    struct.pack_into('<H',changed,2*(D*(i+1)+j),1)
    reject(bytes(changed),row,'unequal group means','tie split by 2^-133')
    bad = bytearray.fromhex(row['z'])
    bad[63*8] ^= 1
    reject(raw,dict(row,z=bad.hex()),'native widening','last output coordinate')
    debit = bytearray.fromhex(row['budget'])
    struct.pack_into('<d',debit,8,1.0)
    reject(raw,dict(row,budget=debit.hex()),'unexpected weight or decoding debit','false weight debit')
    if any(mu):
        debit = bytearray.fromhex(row['budget'])
        struct.pack_into('<d',debit,24,0.0)
        reject(raw,dict(row,budget=debit.hex()),'arithmetic and proxy bound','missing arithmetic debit')
    return rejected
