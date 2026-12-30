"""Physical ledger bindings and the v2.2 arithmetic contract."""

from collections import Counter
from contextlib import ExitStack
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import csv
import json
import lzma
import struct

PATH = Path(__file__).resolve().parent
NEAR = PATH.parent
ROOT = NEAR.parent
WORK = ROOT / 'work'
RAW, JOINT, LEGACY = (WORK / s for s in ('adTrial', 'jtrial', 'legtrial'))
FIXED = ('HTight', 'P', 'S31', 'Astra13', 'Local13')
PRIOR = ('E31', 'D344', 'MixU', 'Tab32')
NEW = ('Root32', 'Deep32', 'Fold32', 'Lens32', 'Beam32', 'Round32',
       'Shelf32', 'Swift', 'Port32')
FOCUS = ('Port32', 'Shelf32', 'Swift')
ALL = FIXED + PRIOR + NEW
QUERIES = (*range(-16, 0), *range(1, 17))
PRICE = dict(Add=1, Sub=1, USub=1, Mult=2, FloorDiv=8, RShift=1, LShift=1,
             BitAnd=1, abs=1, min=1, max=1, bit_length=1, Compare=1,
             isqrt=64, rom=4, wide=2)
CAP = 24576


def check(ok, why):
    if not ok:
        raise ArithmeticError(why)


def digest(data):
    return sha256(data).hexdigest()


def fee(counts):
    check(not (counts.keys() - PRICE.keys()), 'unknown charge')
    check(all(type(v) is int and v >= 0 for v in counts.values()), 'invalid count')
    return sum(PRICE[k] * v for k, v in counts.items())


@dataclass
class Stream:
    info: dict
    raw: bytes
    groups: dict
    packets: dict
    builds: dict
    events: dict
    records: dict


def read_trial():
    """Enforce file order, byte hashes, coverage and absence of trailing rows."""
    with ExitStack() as stack:
        def compressed(folder, filename):
            return stack.enter_context(lzma.open(folder / filename, 'rb'))
        def plain(filename):
            return stack.enter_context((JOINT / filename).open('r', newline=''))
        raw_file = compressed(RAW, 'streams.xz')
        streams = json.loads((RAW / 'streams.json').read_bytes())
        check(len(streams) == 64 and len({r['name'] for r in streams}) == 64, '64 unique streams')
        events = [compressed(d, 'events.jsonl.xz') for d in (JOINT, LEGACY)]
        packets = [compressed(d, 'packets.xz') for d in (JOINT, LEGACY)]
        setup = plain('setup.jsonl')
        heads = csv.DictReader(plain('builds.csv'))
        ledger = csv.DictReader(plain('ledger.csv'))
        for info in streams:
            raw = raw_file.read(20480)
            name, qs = info['name'], info['queries']
            check(info['panel'] == 'trial' and len(qs) == len(set(qs)) == 4, name)
            check(info['reuse'] == 4 and all(q in QUERIES for q in qs), name)
            check(len(raw) == 20480 and digest(raw) == info['raw'], (name, 'physical input'))
            groups = {}
            for row in struct.iter_unpack('<5h', raw):
                k, *col = row
                check(max(map(abs, row)) <= 128, (name, 'domain'))
                g = groups.setdefault(k, [0] * 5)
                for i, x in enumerate([1, *col]):
                    g[i] += x
            grouped = dict(sorted(groups.items()))
            buf, builds, logs, lines = {}, {}, {}, {}
            for method in ALL:
                p = packets[int(method in FIXED)].read(15872)
                header = next(heads)
                meta = json.loads(next(setup))
                geom = meta['geometry']
                check(len(p) == 15872 and meta['tree'] == digest(p), (name, method, 'packet'))
                for key in ('panel', 'name', 'raw', 'family', 'reuse', 'm'):
                    check(info[key] == meta[key], (name, method, key))
                check(meta['method'] == method and meta['calls'] == 4 and
                      meta['keys'] == len(groups), (name, method, 'setup'))
                for key, val in header.items():
                    check(val == str(meta.get(key, geom.get(key, ''))), (name, method, key, 'build'))
                if geom:
                    check(geom['estimate'] == fee(geom['units']), (name, method, 'estimate'))
                buf[method], builds[method] = p, meta
            for index, q in enumerate(qs, 1):
                for method in ALL:
                    key = name, q, method
                    line = events[int(method in FIXED)].readline()
                    doc = json.loads(line)
                    record = next(ledger)
                    check(record['proof'] == digest(line), (key, 'event binding'))
                    for field in ('panel', 'name', 'raw', 'method', 'tree'):
                        check(doc[field] == record[field] == builds[method][field], (key, field))
                    for field in ('m', 'family', 'keys', 'reuse'):
                        check(record[field] == str(builds[method][field]), (key, field))
                    check(doc['q'] == int(record['q']) == q and int(record['index']) == index, key)
                    logs[q, method] = doc['event']
                    lines[q, method] = record
            yield Stream(info, raw, grouped, buf, builds, logs, lines)
        check(not any(f.read(1) for f in [*events, *packets, raw_file]), 'binary tail')
        check(not next(setup, '') and not next(heads, None) and not next(ledger, None), 'ledger tail')


def check_event(event, row):
    u = event['units']
    check(u.keys() == PRICE.keys(), 'unit schema')
    cost = fee(u)
    check(0 < cost == event['credits'] <= CAP, 'cost bound')
    visits, opens, tr = event['visits'], event['opens'], event['trace']
    check(0 < len(visits) == len(set(visits)) <= 15 and min(visits) >= 1 and max(visits) <= 31,
          'record bound')
    check(len(opens) == len(set(opens)) <= 2 and all(0 <= i < 16 for i in opens), 'open bound')
    check(len(tr) <= event['attempts'] <= min(len(tr) + 1, 10), 'attempt bound')
    check(all(0 < t['cost'] <= cost for t in tr), 'trace bound')
    check(all(a['cost'] < b['cost'] and not a['ok'] for a, b in zip(tr, tr[1:])), 'trace order')
    check(bool(event['words']) == (event['status'] == 'YES') == bool(tr and tr[-1]['ok']),
          'decision')
    if event['words']:
        check(event['words'] == tr[-1]['words'], 'proposal binding')
    result = event.get('outcome', event['status'])
    check(result in ('YES', 'IMPOSSIBLE', 'HOLD') and (result == 'YES') == bool(event['words']),
          'outcome')
    denied = event.get('denied')
    if denied:
        check(not event['words'] and result == 'HOLD' and cost + PRICE[denied] > CAP, 'denial')
    fields = dict(credits=cost, visits=len(visits), opens=len(opens), gates=len(tr),
                  reason=event['reason'], status=event['status'], result=result,
                  attempts=event['attempts'], wide=u['wide'], div=u['FloorDiv'], rom=u['rom'],
                  rom_bytes=event.get('table_bytes', 17*u['rom']), denied=denied or '',
                  read_bytes=512*len(visits)+1280*len(opens),
                  words=' '.join(f'{w:04x}' for w in event['words']))
    for k, v in fields.items():
        check(row[k] == str(v), ('ledger field', k, v, row[k]))


if __name__ == '__main__':
    total = 0
    for s in read_trial():
        for key, z in s.events.items():
            check_event(z, s.records[key])
            total += 1
    print(total, 'bound events')
