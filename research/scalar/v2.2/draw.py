"""Frozen synthetic Lantern v2.2 design. No verifier imports, labels, or seed search."""
from hashlib import sha256
from struct import unpack

FAMILIES = ('parity', 'grid', 'jitter', 'local', 'scatter', 'smooth', 'shuffle', 'broad')
SIZE, PAGE, BLOCKS = 2048, 128, 12


class Draw:
    """Separated streams of unsigned 16-bit digits with rejection to avoid modulo bias."""
    def __init__(self, seed, j, tag):
        self.prefix = (f'lantern-draw-2.2/{j:02}/{tag}/' + seed).encode('utf-8')
        self.pool = []
        self.counter = 0

    def below(self, n):
        if not 1 <= n <= 65536:
            raise ValueError(n)
        while True:
            if not self.pool:
                block = sha256(self.prefix + self.counter.to_bytes(8, 'big')).digest()
                self.pool.extend(unpack('<16H', block))
                self.counter += 1
            x = self.pool.pop()
            if x < 65536 - (65536 % n):
                return x % n

    def near(self, x):
        return self.below(2*x + 1) - x

    def sign(self):
        return 1 - 2*self.below(2)

    def permuted(self, xs):
        ys = list(xs)
        for i in range(len(ys)-1, 0, -1):
            j = self.below(i+1)
            ys[i], ys[j] = ys[j], ys[i]
        return ys


def clip(x):
    return min(128, max(-128, x))


def queries(j):
    # Every magnitude has equal sign counts within each grid degree.
    mask = ((1, 1, -1, -1), (1, -1, 1, -1), (1, -1, -1, 1))[j//4]
    reverse = 1 if (j//2) % 2 == 0 else -1
    return tuple(x*s*reverse for x, s in zip((1, 4, (8, 12, 8)[j//4], 16), mask))


def grid_key(rng, m):
    return 16*(2*rng.below(m+1) - m)


def parity(rng, m):
    # S = +2 + 7 - 8 = 1. The first coordinate is the scalar v2.1 witness.
    directions = (64,) + tuple(rng.sign()*(1+rng.below(64)) for _ in range(3))
    out = []
    for a in [2] + rng.permuted([1]*7 + [-1]*8):
        for i in range(PAGE):
            b = (i % (1 << m)).bit_count()
            f = a * (-1)**(m-b)
            out.append((16*(2*b-m),) + tuple(f*v for v in directions))
    return out


def locality(rng, m, dirty):
    # Change only the keys in a contiguous run of dirty pages.
    start = rng.below(17 - dirty)
    bias = tuple(rng.sign()*(4+rng.below(14)) for _ in range(4))
    out = []
    for i in range(SIZE):
        k = grid_key(rng, m)
        if start <= i//PAGE < start+dirty:
            k += rng.sign()*(5+rng.below(11))
        out.append((k,) + tuple(v+rng.near(96) for v in bias))
    return out


def smooth(rng):
    # Four shuffled regimes, each 512 tokens, with correlated local state.
    out = []
    for center in rng.permuted([-100, -35, 35, 100]):
        center += rng.near(6)
        offset = tuple(rng.near(22) for _ in range(4))
        state = [0]*5
        for _ in range(512):
            state = [(7*x + rng.near(64) + 4)//8 for x in state]
            k = clip(center + state[0] + rng.near(4))
            mean = (k//2, 10-k//4, abs(k)-55, -13)
            v = tuple(clip(a+b+c+rng.near(6))
                      for a,b,c in zip(mean, offset, state[1:]))
            out.append((k,) + v)
    return out


def broad(rng):
    out = []
    for _ in range(SIZE):
        k = clip(sum(rng.near(70) for _ in range(3)))
        mean = (k//3, -k//5, 6 if k > 0 else -6, 0)
        out.append((k,) + tuple(clip(a+rng.near(106)) for a in mean))
    return out


def streams(seed):
    """Yield (name, family, degree, rows, query_ticks) in matched block order."""
    if not isinstance(seed, str):
        raise TypeError('seed must be a string')
    for j in range(BLOCKS):
        m = 6 + j % 2
        qs = queries(j)
        def rand(tag):
            return Draw(seed, j, tag)
        def item(family, rows):
            return (f'{family}_{j:02}', family, m, rows, qs)

        yield item('parity', parity(rand('parity'), m))
        base, shift = rand('grid'), rand('jitter')
        grid = [(grid_key(base, m),) + tuple(base.near(128) for _ in range(4))
                for _ in range(SIZE)]
        jitter = [(k+shift.sign()*(1+shift.below(3)), *vs) for k, *vs in grid]
        yield item('grid', grid)
        yield item('jitter', jitter)
        local = locality(rand('local'), m, 1+j//4)
        scatter = [local[PAGE*(t % 16) + 8*p + t//16]
                   for p in range(16) for t in range(PAGE)]
        yield item('local', local)
        yield item('scatter', scatter)
        ordered = smooth(rand('smooth'))
        mixed = rand('shuffle').permuted(ordered)
        yield item('smooth', ordered)
        yield item('shuffle', mixed)
        yield item('broad', broad(rand('broad')))
