"""Independent packed-tree reconstruction. Only the input generators are shared."""
from pathlib import Path
import ast, csv, json, sys, math
from hashlib import sha256
from functools import lru_cache
from itertools import combinations, groupby
from operator import add

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base))
import draw


def stress_generator():
    # Avoid importing the numerical producer through the stress runner.
    tree = ast.parse((base / 'stress.py').read_text())
    f, = [x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == 'streams']
    scope = {'draw': draw}
    exec(compile(ast.Module([f], []), 'stress-streams-only', 'exec'), scope)
    return scope['streams']


def flatten(seq):
    return [x for row in seq for x in row]


def extrema(columns):
    return [min(c, default=129) for c in columns]+[max(c, default=-129) for c in columns]


def quadratic(rows):
    # Upper triangle of the Gram matrix for the augmented vector [1,k,v].
    cols = list(zip(*rows)) if rows else [()] * 5
    gram = [len(rows), sum(cols[0]), math.sumprod(cols[0], cols[0])]
    for left in ([1]*len(rows), cols[0]):
        gram.extend(math.sumprod(left, v) for v in cols[1:])
    gram.extend(math.sumprod(v, v) for v in cols[1:])
    gram.extend(math.sumprod(v, w) for v, w in combinations(cols[1:], 2))
    return extrema(cols) + gram


@lru_cache(None)
def basis(m, k):
    grid = list(range(-16*m, 16*m+1, 32))
    i = min(range(m+1), key=lambda i: (abs(k-grid[i]), -i))
    return i, k-grid[i], [math.prod(k-t for t in grid[:j]) for j in range(m+2)]


def leaf(rows, m):
    a = quadratic(rows)
    split = quadratic([r for r in rows if r[0]<0])+quadratic([r for r in rows if r[0]>=0])
    bins = [[] for _ in range(m+1)]
    moments = [[0]*5 for _ in range(m+2)]
    magnitude = [0]*5
    for k, rs in groupby(sorted(rows), key=lambda r:r[0]):
        bucket, delta, weights = basis(m, k)
        vectors = [(1, *r[1:]) for r in rs]
        bins[bucket].extend((delta, *v[1:]) for v in vectors)
        for i, col in enumerate(zip(*vectors)):
            total = sum(col)
            for moment, weight in zip(moments, weights):
                moment[i] += weight * total
            magnitude[i] += abs(weights[-1]) * sum(map(abs, col))
    net = moments.pop()
    b = flatten(moments) + [(x+s*y)//2 for s in (1,-1) for x,y in zip(magnitude,net)]
    c = []
    for block in bins:
        cols = list(zip(*block)) if block else [()] * 5
        c.extend([len(block), *map(sum, cols[1:]), sum(cols[0])])
        c.extend(math.sumprod(cols[0], v) for v in [*cols[1:], cols[0]])
        c.extend(extrema(cols[1:]))
    return dict(A=a, A2=split, B=b, C=c)


def layout(m):
    a = [(2,min)]*5 + [(2,max)]*5 + [(8,add)]*21
    b = [(8 if degree<5 else 12,add) for degree in range(m+3) for _ in range(5)]
    c = [(4,add)]*6+[(5,add)]*4+[(4,add)]+[(2,min)]*4+[(2,max)]*4
    return dict(A=a, A2=a*2, B=b, C=c*(m+1))


def encode(values, spec):
    payload = bytearray()
    for v, (w, _) in zip(values, spec, strict=True):
        if not -(1 << (8*w-1)) <= v < (1 << (8*w-1)):
            raise OverflowError(v)
        payload.extend((v % (1 << (8*w))).to_bytes(w, 'little'))
    return bytes(payload) + bytes(512-len(payload))


def audit(panel, source, filename):
    seed = json.loads((base / filename).read_text())['seed']
    with (base / panel / 'streams.csv').open() as f:
        stored = list(csv.DictReader(f))
    if len(stored) != 96:
        raise ValueError('incomplete stream count')
    roll = sha256()
    trees = leaf_count = internal = raw_checks = 0
    for ix, ((name, family, m, rows, qs), obs) in enumerate(zip(source(seed), stored, strict=True)):
        if (name, family, str(m), str(ix//8),len(rows)) != (obs['stream'],obs['family'],obs['m'],obs['block'],2048):
            raise ValueError('identity')
        for field, data in [('raw', rows), ('multiset', sorted(rows))]:
            if sha256(b''.join(t.to_bytes(2,'little',signed=True) for row in data for t in row)).hexdigest()!=obs[field]:
                raise ValueError(field)
            raw_checks += 1
        leaves = [leaf(rows[j:j+128], m) for j in range(0,len(rows),128)]
        for method, spec in layout(m).items():
            level = [x[method] for x in leaves]
            levels = [level]
            while len(level)>1:
                level = [[op(x,y) for x,y,(_,op) in zip(l,r,spec,strict=True)]
                         for l,r in zip(level[::2],level[1::2])]
                levels.append(level)
            raw = b''.join(encode(node, spec) for layer in reversed(levels) for node in layer)
            d = sha256(raw)
            if d.hexdigest()!=obs[method]:
                raise ValueError((panel,name,method))
            roll.update(d.digest())
            trees += 1
            leaf_count += len(levels[0])
            internal += sum(map(len, levels[1:]))
    return dict(streams=len(stored),raw_and_multiset=raw_checks,trees=trees,leaves=leaf_count,internal_nodes=internal,
                aggregate_sha256=roll.hexdigest(),order=['A','A2','B','C'])


if __name__=='__main__':
    out = {'primary':audit('primary', draw.streams, 'draw.json'),
           'stress':audit('stress', stress_generator(), 'stress_draw.json')}
    print(json.dumps(out, sort_keys=True))
