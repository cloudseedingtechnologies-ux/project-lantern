"""Independent exact postprocessing of gap.cpp. Standard-library only."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

S = 1 << 112
MOD = 1 << 128
KLIST = (*range(-182, -105), 0, *range(106, 183))
VARS = ('original', 'isolated_change')
OPTS = ('O0', 'O3')


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def exact(k):
    # The dot difference uses two exact products. No floating-point subtraction.
    epsilon = F(0) if not k else (1 if k > 0 else -1)*F(2)**(-abs(k))
    gap = F(65536) - epsilon
    floor = int(gap*S)
    ceil = -((-gap*S)//1)
    wrapped_ceil = ceil % MOD if gap < 65536 else None
    crossing = wrapped_ceil == 0
    check(crossing == (k > 112), 'unexpected transition')
    # If the carry is lost, exp(0)=1 is treated as a lower bound,
    # exp(-floor(gap*S)/S) <= 1/S supplies the upper bound. Thus lo > hi.
    if crossing:
        check(floor == MOD-1 and ceil == MOD, 'lost carry')
        whi = ((S*S) // (2*S), 1)
        wlo = ((S*S)//(S+1),)*2
        check(wlo == (S-1, S-1) and min(wlo) > max(whi), 'inverted bounds')
        mid = tuple((a+b)//2 for a,b in zip(wlo, whi))
        rad = [max(0, b-m, m-a) for a,b,m in zip(wlo,whi,mid)]
        check(rad == [0,0] and sum(mid) == 5*S//4 - 1, 'weighted sum')
    return crossing


def parse(data):
    expected = set(product(KLIST,range(2),range(3),range(2)))
    seen, failed = set(), []
    by_k = {k: exact(k) for k in KLIST}
    for line in data.decode('ascii').splitlines():
        t = line.split()
        check(len(t)==11, 'row length')
        key = tuple(map(int,t[:4]))
        check(key in expected and key not in seen, 'unregistered or duplicate row')
        seen.add(key)
        k,order,mode,shape = key
        check(t[9] in ('0','1') and t[10] in ('0','1'), 'invalid bit')
        h0,h1,z0,z1,b = [F(float.fromhex(x)) for x in t[4:9]]
        goal = (F(-3,4),F(1,2)) if shape else (F(1),F(0))
        norm2 = sum(y*y for y in goal)
        err = lambda a,c: (a-goal[0])**2+(c-goal[1])**2
        bad = t[9]=='1' and 100*err(z0,z1) > norm2
        under = b*b < err(h0,h1)
        check(b>=0 and bad == (t[10]=='1'), 'contradictory evidence')
        ratio = F(5,4) if by_k[k] else F(1)
        check(bad == by_k[k] == under and t[9]=='1', f'wrong classification at {key}')
        check((h0,h1)==(z0,z1)==tuple(y*ratio for y in goal), f'unexpected return at {key}')
        if bad:
            failed.append(key)
    check(seen == expected, 'incomplete grid')
    return {'cases':len(seen),'false_acceptances':len(failed),
            'correct_acceptances':len(seen)-len(failed),'understated_pre_bounds':len(failed),
            'bad_k':sorted(set(x[0] for x in failed)),
            'bad_relative_error':'1/4', 'independent_group_count':None,
            'scope':'deterministic grid, no prevalence inference'}


def run(folder):
    folder = Path(folder)
    receipt = json.loads((folder/'native.json').read_bytes())
    summaries = {}
    for variant in VARS:
        parts = []
        for opt in OPTS:
            name = f'{variant}-{opt}.txt'
            data = (folder/name).read_bytes()
            check(sha256(data).hexdigest() == receipt['transcripts'][name], 'capture hash')
            parts.append(data)
        check(parts[0] == parts[1], 'optimization disagreement')
        summaries[variant] = dict(parse(parts[0]), O0_equals_O3=True)
        check(summaries[variant]['false_acceptances']==840 and
              summaries[variant]['cases']==1860 and
              summaries[variant]['bad_k']==list(range(113,183)), 'control failure')
    check(summaries[VARS[0]] == summaries[VARS[1]], 'different classification')
    return summaries


if __name__ == '__main__':
    if len(sys.argv)!=2:
        raise SystemExit('python3 -IBS check_gap.py CAPTURE_DIRECTORY')
    print(json.dumps(run(sys.argv[1]), sort_keys=True, indent=2))

