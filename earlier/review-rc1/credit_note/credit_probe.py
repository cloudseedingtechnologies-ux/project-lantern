"""Exact small synthetic tests, independent of Compatible Credit source or output."""
from itertools import combinations, product
import json
from random import Random


def require(c, message):
    if not c:
        raise ValueError(message)


def signs(n):
    return product((-1, 1), repeat=n)


def pair_ids(n):
    return list(combinations(range(n), 2))


def flip(f, g, d):
    return (tuple(x * u for x, u in zip(f, d)),
            tuple(x * d[i] * d[j] for x, (i, j) in zip(g, pair_ids(len(f)))))


def orient(f, g):
    """Tree sign rule. Add vertex n with fixed positive sign for fields."""
    n = len(f)
    edges = list(zip(g, pair_ids(n))) + [(x, (i, n)) for i, x in enumerate(f)]
    # A deterministic maximum spanning forest by Prim with fixed vertex labels.
    d = {n: 1}
    while len(d) <= n:
        cross = [(-abs(w), i, j, w) for w, (i, j) in edges
                 if w and ((i in d) != (j in d))]
        if not cross:
            d[next(i for i in range(n) if i not in d)] = 1
        else:
            _, i, j, w = min(cross)
            if i not in d:
                i, j = j, i
            d[j] = -d[i] if w > 0 else d[i]
    return flip(f, g, tuple(d[i] for i in range(n)))


def exact(f, g, c):
    n = len(f)
    by_k = [None] * (n + 1)
    pairs = pair_ids(n)
    for x in signs(n):
        v = c + 2 * sum(u * xi for u, xi in zip(f, x))
        v += 2 * sum(w * x[i] * x[j] for w, (i, j) in zip(g, pairs))
        k = x.count(1)
        if by_k[k] is None or by_k[k] < v:
            by_k[k] = v
    return by_k


def counts(f, g, c):
    n = len(f)
    if not n:
        return [c]
    rows = [[] for i in f]
    for w, (i, j) in zip(g, pair_ids(n)):
        rows[i].append(w)
        rows[j].append(w)
    rows = [sorted(row) for row in rows]
    bounds = [c - 2 * sum(f) + 2 * sum(g)]
    for k in range(1, n):
        pos = [2 * h + 2 * sum(r[n-k:]) - sum(r) for h, r in zip(f, rows)]
        neg = [-2 * h + sum(r) - 2 * sum(r[:k]) for h, r in zip(f, rows)]
        gains = sorted((p - q for p, q in zip(pos, neg)), reverse=True)
        bounds.append(c + sum(neg) + sum(gains[:k]))
    bounds.append(c + 2 * sum(f) + 2 * sum(g))
    return bounds


def cases():
    for n in range(4):
        for a in product((-1, 0, 1), repeat=n * (n + 1) // 2):
            yield a[:n], a[n:]
    rng = Random(1421)
    for n in range(4, 8):
        for _ in range(8):
            a = tuple(rng.choice((-3, -2, -1, 0, 0, 1, 2, 3))
                      for _ in range(n * (n + 1) // 2))
            yield a[:n], a[n:]


def main():
    totals = dict(generated_inputs=0, sign_representations=0, assignment_checks=0,
                  count_tests=0, raw_upper_varies=0, oriented_upper_varies=0,
                  tighter_after_orientation=0, looser_after_orientation=0,
                  unchanged_after_orientation=0)
    for f, g in cases():
        n = len(f)
        canonical = orient(f, g)
        ref = max(exact(f, g, 0))
        upper = max(counts(*canonical, 0))
        raw, oriented = set(), set()
        totals['generated_inputs'] += 1
        for d in signs(n):
            a, b = flip(f, g, d)
            canon = orient(a, b)
            require(canon == canonical, 'orientation mismatch')
            oriented.add(max(counts(*canon, 0)))
            truth = exact(a, b, 0)
            u = counts(a, b, 0)
            require(max(truth) == ref, 'changed objective')
            require(all(t <= z for t, z in zip(truth, u)), 'invalid upper')
            require(u[0] == truth[0] and u[-1] == truth[-1], 'endpoint mismatch')
            # Exactly charge the extracted common interaction and field at every k.
            gamma, lam = -2, 1
            residual = counts(tuple(h - lam for h in a), tuple(w - gamma for w in b), 0)
            for k, z in enumerate(residual):
                r = 2 * k - n
                require(z + gamma * (r*r - n) + 2 * lam * r == u[k],
                        'shift identity failed')
            raw.add(max(u))
            category = ('tighter' if upper < max(u) else 'looser' if upper > max(u)
                        else 'unchanged')
            totals[category + '_after_orientation'] += 1
            totals['count_tests'] += n + 1
            totals['sign_representations'] += 1
            totals['assignment_checks'] += 2**n
        totals['raw_upper_varies'] += int(len(raw) > 1)
        totals['oriented_upper_varies'] += int(len(oriented) > 1)
    # Raw count bound varies despite an identical maximum under bijective sign maps.
    f, g = (0,) * 4, (-1,) * 6
    a, b = flip(f, g, (-1, -1, -1, 1))
    test = dict(original=counts(f, g, -4), switched=counts(a, b, -4),
                switched_truth=exact(a, b, -4), oriented=counts(*orient(a, b), -4))
    require(max(test['switched']) == 4 and max(test['switched_truth']) == 0 and
            max(test['original']) == max(test['oriented']) == 0, 'regression failed')
    print(json.dumps(dict(totals=totals, four_sign_example=test),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
