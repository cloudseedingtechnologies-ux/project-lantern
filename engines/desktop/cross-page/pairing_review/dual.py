"""Exact signed path transport with site penalties, using a sparse transshipment.

cost(s, A, B) returns the minimum integer objective.
certificate(s, A, B) returns (value, h, z) for independent verification.
verify(s, A, B, proof) checks primal/dual equality, without running the solver.
"""
from heapq import heappop, heappush


def _vector(v):
    if isinstance(v, (dict, set, frozenset, str, bytes, bytearray)):
        raise ValueError("expected an ordered vector of integers")
    try:
        values = tuple(v)
    except TypeError as e:
        raise ValueError("expected an ordered vector of integers") from e
    if any(type(x) is not int for x in values):
        raise ValueError("all entries must be integers")
    return values


def _input(s, A, B):
    s, A, B = _vector(s), _vector(A), _vector(B)
    if len(A) != len(s) or len(B) != max(0, len(s) - 1):
        raise ValueError("expected one price per site and one per path edge")
    if any(x < 0 for x in A) or any(x < 0 for x in B):
        raise ValueError("prices must be nonnegative")
    return s, A, B


def _check(s, A, B, value, h, z):
    n = len(s)
    if len(h) != max(0, n - 1) or len(z) != n:
        return False
    if any(abs(x) > a for x, a in zip(z, A)):
        return False
    if any(abs(z[i] - z[i+1]) > b for i, b in enumerate(B)):
        return False
    boundary = (0,) + h + (0,)
    primal = sum(a * abs(si - left + right)
                 for a, si, left, right in zip(A, s, boundary, boundary[1:]))
    primal += sum(b * abs(f) for b, f in zip(B, h))
    dual = sum(si * zi for si, zi in zip(s, z))
    return primal == value == dual


def verify(s, A, B, proof):
    """Independently check the supplied integer flows and dual witness in O(n)."""
    try:
        s, A, B = _input(s, A, B)
        value, h, z = proof
        if type(value) is not int:
            return False
        return _check(s, A, B, value, _vector(h), _vector(z))
    except (ValueError, TypeError):
        return False


def certificate(s, A, B):
    """Return (minimum, h, z) with boundary flows omitted and z in site order."""
    s, A, B = _input(s, A, B)
    n = len(s)
    # A single extra vertex n balances the total supply. A forward path-edge
    # flow i -> i+1 equals -h[i]. The flow i -> n is s[i]-h[i-1]+h[i].
    excess = list(s) + [-sum(s)]
    adj = [[] for _ in excess]
    to, length, flow = [], [], []

    def edge(u, v, price):
        k = len(to)
        adj[u].append(k)
        adj[v].append(k + 1)
        to.extend((v, u))
        length.extend((price, price))
        flow.extend((0, 0))

    for i, b in enumerate(B):
        edge(i, i + 1, b)
    for i, a in enumerate(A):
        edge(i, n, a)

    p = [0] * (n + 1)
    for source in range(n + 1):
        while excess[source] > 0:
            # p[u]-p[v] <= length on every orientation. When flow is
            # nonzero, its own orientation attains equality. Both residual
            # directions therefore have zero reduced cost until cancellation.
            dist = [None] * (n + 1)
            prev = [-1] * (n + 1)
            dist[source] = 0
            queue = [(0, source)]
            settled = []
            while queue:
                d, u = heappop(queue)
                if d != dist[u]:
                    continue
                if excess[u] < 0:
                    target = u
                    break
                settled.append(u)
                base = d - p[u]
                for k in adj[u]:
                    v = to[k]
                    nd = d if flow[k] else base + p[v] + length[k]
                    if dist[v] is None or nd < dist[v]:
                        dist[v] = nd
                        prev[v] = k
                        heappush(queue, (nd, v))
            else:
                raise ArithmeticError("no path to a deficit")

            # Add max(0, d - dist[u]). This keeps all reduced costs
            # nonnegative and tightens each forward step of the chosen path.
            if d:
                for u in settled:
                    p[u] += d - dist[u]

            amount = min(excess[source], -excess[target])
            path = []
            v = target
            while v != source:
                k = prev[v]
                path.append(k)
                if flow[k] < 0:
                    amount = min(amount, -flow[k])
                v = to[k ^ 1]
            for k in path:
                flow[k] += amount
                flow[k ^ 1] -= amount
            excess[source] -= amount
            excess[target] += amount

    h = tuple(-flow[2*i] for i in range(len(B)))
    z = tuple(p[i] - p[n] for i in range(n))
    value = sum(si * zi for si, zi in zip(s, z))
    if not _check(s, A, B, value, h, z):
        raise ArithmeticError("primal/dual equality failed")
    return value, h, z


def cost(s, A, B):
    return certificate(s, A, B)[0]
