"""Exact counts by marked positions. Run under offline CPython 3 using -IBS."""
from itertools import combinations_with_replacement, product
import json
from math import comb

K, B, D = 257, 128, 4
SIZES = (1024, 2048)


def require(ok, label):
    if not ok:
        raise ArithmeticError(label)


def layouts(keys, bound, dim):
    """Weights of labelled layouts grouped by their total number of marks."""
    weights = []
    for j in range(dim + 1):
        # 0 means absent. A positive label chooses one occupied position
        # in increasing order, and gives the coordinate 2*bound choices.
        weight = 0
        for labels in product(range(j + 1), repeat=dim):
            if all(r in labels for r in range(1, j + 1)):
                weight += (2 * bound) ** (dim - labels.count(0))
        weights.append(weight)
    total = [1]
    for _ in range(keys):
        nxt = [0] * (len(total) + dim)
        for i, x in enumerate(total):
            for j, w in enumerate(weights):
                nxt[i + j] += x * w
        total = nxt
    return weights, total


def counts(keys, n, total):
    # Marked positions take one slot each. The remaining slots go into
    # K+J gaps for full histograms or J+1 gaps for signed arrays.
    hist = sums = 0
    for j, x in enumerate(total[:n + 1]):
        hist += x * comb(n + keys - 1, n - j)
        sums += x * comb(n, j)
    return hist, sums


def direct_histogram(keys, n):
    """Independent convolution, incorporating one key at a time.

    For local multiplicity c there are f(c)=(256c+1)^4 choices.
    A_d(t) = sum_{i=0}^t prev[i] * (Delta^d f)(t-i).
    A_d(t) = A_d(t-1) + A_{d+1}(t-1) + prev[t] * (Delta^d f)(0).
    The fifth forward difference is identically zero.
    """
    prev = [1] + [0] * n
    values = [(256 * c + 1) ** 4 for c in range(5)]
    diff = []
    while values:
        diff.append(values[0])
        values = [y - x for x, y in zip(values, values[1:])]
    f0, f1, f2, f3, f4 = diff
    for _ in range(keys):
        a = b = c = d = e = 0
        nxt = []
        for x in prev:
            a += b + x * f0
            b += c + x * f1
            c += d + x * f2
            d += e + x * f3
            e += x * f4
            nxt.append(a)
        prev = nxt
    return prev


def canonical_sums(keys, n, hist):
    # Require keys 2..K to use exactly their minimum feasible multiplicities.
    # For j specified keys with excess rows, subtract one row per key.
    return sum((-1)**j * comb(keys - 1, j) * hist[n - j]
               for j in range(min(n, keys - 1) + 1))


def tiny_oracle():
    # Enumerate actual row multisets for two keys, two rows, ticks -1..1.
    # Deduplicate their histograms and signed arrays separately.
    rows = tuple(product(range(2), product((-1, 0, 1), repeat=4)))
    h, s = set(), set()
    for pair in combinations_with_replacement(rows, 2):
        mass, sums = [0, 0], [0] * 8
        for k, v in pair:
            mass[k] += 1
            for i, a in enumerate(v):
                sums[4 * k + i] += a
        h.add(tuple(mass + sums))
        s.add(tuple(sums))
    _, layout = layouts(2, 1, 4)
    require(counts(2, 2, layout) == (len(h), len(s)), "tiny row census")
    return len(h), len(s)


def report(x):
    b = (x - 1).bit_length()
    require((1 << (b - 1)) < x <= (1 << b), "power of two bracket")
    return {"bits": b, "count_hex": hex(x)}


def main():
    tiny = tiny_oracle()
    weights, total = layouts(K, B, D)
    direct = direct_histogram(K, max(SIZES))
    out = {"key_count": K, "coordinate_bound": B, "coordinates": D,
           "tiny_hist_and_sums": tiny, "weights": weights, "rows": {}}
    for n in SIZES:
        hist, sums = counts(K, n, total)
        require(hist == direct[n], "independent histogram convolution")
        require(sums == canonical_sums(K, n, direct), "canonical signed arrays")
        q, r = divmod(n, K)
        fixed = ((2*B*q + 1) ** (D * (K-r)) *
                 (2*B*(q+1) + 1) ** (D * r))
        out["rows"][n] = {"full_histogram": report(hist),
                          "signed_sums": report(sums),
                          "best_fixed_masses": report(fixed)}
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
