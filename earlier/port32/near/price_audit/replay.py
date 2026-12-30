"""Observe actual charged operands and inclusive cap behavior without touching frozen files."""

from collections import Counter
import json
import os
from pathlib import Path
import sys

from records import ROOT, NEAR, PRICE, CAP, FOCUS, check, digest, read_trial


class Observer:
    def __init__(self, meter):
        self.meter = meter
        self.price = meter.PRICE
        check(self.price == PRICE, 'price mismatch')
        self.original = meter.Meter.op
        self.original_tick = meter.Meter.tick
        self.stats = {}
        self.keys = []
        self.active = False
        self.method = ''

    def install(self):
        observer = self

        def charged(obj, op, *xs):
            if not observer.active:
                return observer.original(obj, op, *xs)
            bits = tuple(0 if v is None else v.bit_length() for v in xs)
            top = max(bits)
            stats = observer.stats[observer.method]
            initial = obj.cost
            y = observer.original(obj, op, *xs)
            wide = top > 511 or (op == 'Mult' and sum(bits) > 511)
            tariff = PRICE.get(op, 1) * (len(xs)-1 if op in ('min', 'max') else 1)
            check(obj.cost == initial + tariff + 2*int(wide), ('primitive', op))
            stats['numerical_calls'] += 1
            stats['operand_bits'] = max(stats['operand_bits'], top)
            stats['result_bits'] = max(stats['result_bits'], y.bit_length())
            if op == 'Mult':
                stats['mult_operand_bits'] = max(stats['mult_operand_bits'], top)
                stats['mult_result_bits'] = max(stats['mult_result_bits'], y.bit_length())
                stats['mult_sum_bits'] = max(stats['mult_sum_bits'], sum(bits))
                check(top <= 511, ('mult operand', observer.method, top))
            if wide:
                stats['wide_' + (op if op in PRICE else 'Compare')] += 1
            return y

        def paid(obj, key):
            observer.original_tick(obj, key)
            if observer.active:
                observer.keys.append(key)

        self.meter.Meter.op = charged
        self.meter.Meter.tick = paid

    def begin(self, method):
        self.active = True
        self.method = method
        self.keys = []
        self.stats.setdefault(method, Counter())

    def done(self, expected, call):
        self.active = False
        counts = Counter(self.keys)
        check(counts == Counter(expected['units']), 'tick sequence')
        stats = self.stats[self.method]
        stats['queries'] += 1
        stats['cost'] += expected['credits']
        stats['max_cost'] = max(stats['max_cost'], expected['credits'])
        if self.method not in FOCUS:
            return
        for cap, key in [(0, self.keys[0]), (expected['credits']-1, self.keys[-1])]:
            short = call(cap)
            check(short['outcome'] == 'HOLD' and short['status'] == 'HOLD' and
                  not short['words'] and short['denied'] == key, ('fail closed', key))
            wanted = Counter() if not cap else counts - Counter([key])
            check(Counter(short['units']) == wanted and short['credits'] <= cap,
                  ('partial cost', cap))
            stats['zero_cap' if cap == 0 else 'one_short'] += 1
            if cap:
                stats['short_denied_' + key] += 1


def pin_meter(meter):
    folder = Path(meter.__file__).resolve().parent
    for name in ('meter.py', 'numeric.py', 'regulated.py'):
        check((folder / name).read_bytes() == (ROOT / 'input' / 'old' / name).read_bytes(),
              ('v2.2 source mismatch', name))
    return str(folder.relative_to(ROOT))


def current():
    from recount import table, rom_key
    sys.path.insert(0, str(NEAR / 'paired'))
    import port, beam, swift, finite, lens, device
    meter = finite.meter
    rom = {'Port32': lens.make(), 'Shelf32': lens.make(), 'Swift': swift.make()}
    for m in FOCUS:
        check(rom[m] == table(rom_key(m)), ('ROM binding', m))
    mix = device.tables({'MixU'}, meter.table())
    readers = {
        'Port32': lambda s, q, cap: port.read(s.packets['Port32'], rom['Port32'], q, cap),
        'Shelf32': lambda s, q, cap: beam.read(s.packets['Shelf32'], rom['Shelf32'], q, 'Shelf32', cap),
        'Swift': lambda s, q, cap: swift.read(s.packets['Swift'], rom['Swift'], q, cap),
        'MixU': lambda s, q, cap: device.read('MixU', mix, q, s.info['m'], s.packets['MixU'], cap),
    }
    return meter, readers


def comparator():
    base = NEAR / 'upstream'
    sys.path.insert(0, str(base))
    os.environ['ASTRA_V22_DIR'] = str(base / 'old')
    import abel, local, meter
    import run_v2_3_crosspage as tight
    rom = meter.table()
    readers = {
        'Astra13': lambda s, q, cap: abel.read(s.packets['Astra13'], rom, q, True, cap),
        'Local13': lambda s, q, cap: local.read(s.packets['Local13'], rom, q, True, cap),
        'HTight': lambda s, q, cap: tight.read_tight(rom, s.raw, q, s.info['m'],
                                                    s.packets['HTight'], cap=cap),
    }
    return meter, readers


def run(mode):
    meter, readers = {'new': current, 'comparator': comparator}[mode]()
    folder = pin_meter(meter)
    watch = Observer(meter)
    watch.install()
    for stream in read_trial():
        for q in stream.info['queries']:
            for method, reader in readers.items():
                expected = stream.events[q, method]
                if method == 'HTight' and not expected.get('denied'):
                    continue
                call = lambda cap: reader(stream, q, cap)
                watch.begin(method)
                result = call(expected['credits'] if method in FOCUS else CAP)
                check(json.loads(json.dumps(result)) == expected,
                      ('record replay', method, stream.info['name'], q))
                watch.done(expected, call)
    for m, stats in watch.stats.items():
        check(stats['queries'] == (4 if m == 'HTight' else 256), ('coverage', m))
    return dict(original_meter=folder, observed=watch.stats)


if __name__ == '__main__':
    print(json.dumps(run(sys.argv[1]), indent=2, sort_keys=True))
