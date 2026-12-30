"""Small deterministic receipt and input-integrity controls."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from generate import cases
from verify import challenge,canon,digest,aggregate,need


def reject(fn):
    try:fn()
    except ValueError:
        return 1
    raise ValueError('bad input accepted')


def main():
    seed=bytes(32)
    compact,targets=challenge(seed)
    summary=(canon(compact)+'\n').encode()
    need(summary==(ROOT/'zero.json').read_bytes(),'zero receipt')
    rows=list(cases(seed))
    need(rows==list(cases(seed)) and len(rows)==48,'determinism')
    need(len(targets['rows'])==48 and len(rows[0][2])==20480,'shape')
    b=rows[0][2]
    n=sum(reject(lambda v=v:list(cases(v)))for v in [bytes(31),bytes(33),None,'x',bytearray(32)])
    n+=sum(reject(lambda w=w:aggregate(w))for w in [b[1:],b+b'\0',b'\x81\x00'+b[2:],b'\x7f\xff'+b[2:]])
    physical=compact['ordered_wire_sha256']
    changed=digest(b''.join(y[2]for y in rows[::-1]))
    need(physical!=changed,'wire order')
    return dict(status='PASS',rejections=n,profiles=48,addresses=1536,zero_sha256=digest(summary),
                generator=digest((ROOT/'generate.py').read_bytes()),targets=compact['targets_sha256'])


if __name__=='__main__':
    print(canon(main()))
