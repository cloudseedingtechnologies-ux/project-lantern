"""Deterministic post-study spot replay. Compare a stratum sample or all 3,072 shards."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import extended


def sample():
    # One code band for each (generator, variant, route). Explicitly include
    # subnormal, normal, infinity and NaN binary16 ranges, both signs.
    words = (0, 1, 30, 31, 32, 33, 62, 63)
    for s in range(48):
        band = words[s-16] if 16<=s<24 else (27*s+5) % 64
        yield 48 * int(f'{band:06b}'[::-1],2) + s


def utc():
    return datetime.now(timezone.utc).isoformat()


def run(out, every=False):
    if not __debug__ or sys.implementation.name!='cpython' or sys.version_info[:2] not in ((3,12),(3,13)):
        raise ValueError('use CPython 3.12 or 3.13, assertions on')
    if out.resolve().is_relative_to(ROOT):
        raise ValueError('use an absent external output name')
    os.umask(0o077)
    data=HERE/'arithmetic'
    summary=extended.summary(data)
    if not summary['complete'] or summary!=json.loads((HERE/'summary.json').read_bytes()):
        raise ValueError('archived census mismatch')
    plan=list(range(3072) if every else sample())
    with out.open('x',encoding='utf-8',buffering=1) as file:
        def emit(**fields):
            print(json.dumps(fields,sort_keys=True),file=file)
        start=time.monotonic()
        emit(start=utc(),python=sys.version.split()[0],shards=plan,shard_root=summary['shard_root'])
        for n in plan:
            old=extended.load_shard(data/f'shard-{n:04d}.json',n,summary['experiment'])
            new=extended.compute(n)
            h=sha256(extended.canonical(new)).hexdigest()
            if new!=old:
                emit(shard=n,error='different record',observed=new)
                raise ValueError(f'first difference at shard {n}, output preserved')
            emit(shard=n,digest=h,match=True)
        emit(stop=utc(),seconds=round(time.monotonic()-start,3),matches=len(plan),cases=1024*len(plan))
    print(len(plan),'whole records reproduced,',1024*len(plan),'cases')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--all',action='store_true',help='recompute full census, many CPU hours')
    opt=p.parse_args()
    run(opt.out,opt.all)
