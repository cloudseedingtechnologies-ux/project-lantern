"""Exact sparse walks over Q656 public steps for the synthetic Demand receiver.

The implementation accepts only validated Demand packets sealed against raw bytes.
The public preparation charge is per table, not per stream. No online memoization.
"""
from dataclasses import dataclass
import operator
import sys
from pathlib import Path
from types import FunctionType

HERE = Path(__file__).resolve().parent
D = HERE.parent / "demand6"
sys.path[:0] = [str(D), str(D / "kit")]
import branch
import bill
import charge_gate as gate


B = 1 << 328
MASK = B - 1
UNIT = (B, 0)
LIMIT = 69649
BASE = (0,) * 16
POLICIES = {
    'Tail': BASE,
    'Uniform6': (6,) * 16,
    'First1': (1,) + BASE[1:],
    'First2': (1,1) + BASE[2:],
    'First3': (1,1,1) + BASE[3:],
    'Mixed': (1,1) + (12,) * 14,
}


def need(test, detail):
    if not test:
        raise ValueError(detail)


def part(op, inc):
    return op('RShift', inc, 328), op('BitAnd', inc, MASK)


def advance(op, current, step):
    h, l = current
    u, v = step
    r = op('RShift', op('Mult', l, v), 328)
    m = op('Add', op('Mult', h, v), op('Mult', l, u))
    z = op('Add', op('Mult', h, u), op('RShift', op('Add', m, r), 328))
    return part(op, z)


def encode(pair):
    return pair[0].to_bytes(43, 'little') + pair[1].to_bytes(41, 'little')


def read(array, index):
    p = 84 * index
    return int.from_bytes(array[p:p+43], 'little'), int.from_bytes(array[p+43:p+84], 'little')


@dataclass(frozen=True)
class Table:
    policy: str
    arrays: tuple
    size: int
    startup: int
    init_bits: int
    init_multiplier: int


def initialize(policy):
    """Build the public constants from the frozen steps. Charge each accessed step."""
    m = gate.Meter(10**8)
    arrays = []
    for inc, stride in zip(branch._STEPS, POLICIES[policy], strict=True):
        buf = bytearray()
        if stride:
            m.debit('rom')
            jump = current = part(m.op, inc)
            for t in range(2, 1 + 256 // stride * stride):
                current = advance(m.op, current, jump)
                if t % stride == 0:
                    buf.extend(encode(current))
        arrays.append(bytes(buf))
    size = branch.PUBLIC_BYTES + sum(map(len, arrays))
    need(size <= LIMIT, 'public budget')
    return Table(policy,tuple(arrays),size,m.credits + branch.INIT_CREDITS,m.width,m.mul_width)


def walk(inc, neg, rows, stride, array, meter):
    """Return exact weights in row order. Addressing and loop traversal are structural."""
    op = meter.op
    step = part(op, inc)
    def fetch(index):
        meter.debit('rom')
        return read(array, index)
    if stride == 1:
        values = []
        for key, row in rows:
            t = op('Sub',256,key) if neg else key
            if op('Lt', t, 2):
                values.append((UNIT, step)[t])
            else:
                values.append(fetch(t-2))
        return values
    powers = [None] * 257
    powers[0], powers[1] = UNIT, step
    if stride == 0:
        end = op('Sub',256,rows[0][0]) if neg else rows[-1][0]
        for t in range(2, end+1):
            powers[t] = advance(op, powers[t-1], step)
    else:
        # One structural occupancy bit per slot. Each probe below is charged.
        occupied = [0] * 257
        for key, row in rows:
            occupied[key] = 1
        if neg:
            occupied.reverse()
        for block, first in enumerate(range(0,257,stride)):
            limit = min(first+stride,257)  # fixed loop end for each block
            start = first if first else 2
            for end in range(limit-1,start-1,-1):
                if op('Eq', occupied[end], 1):
                    break
            else:
                continue
            if first:
                powers[first] = fetch(block-1)
            for t in range(first+1 if first else 2, end+1):
                powers[t] = advance(op, powers[t-1], step)
    if neg:
        powers.reverse()
    return [powers[key] for key, row in rows]


def high(inc, neg, rows, key, table, meter):
    values = walk(inc, neg, rows, POLICIES[table.policy][key], table.arrays[key], meter)
    op = meter.op
    high = [0]*5
    low = [0]*5
    for (h,l), (_,row) in zip(values,rows,strict=True):
        for j,t in enumerate(row):
            high[j] = op('Add',high[j],op('Mult',h,t))
            low[j] = op('Add',low[j],op('Mult',l,t))
    return tuple(op('Add',op('LShift',a,328),b)for a,b in zip(high,low,strict=True))


def charged(packet, q, table, method='Branch102', cap=24576):
    """Run the exact metered Demand code with a private replacement for _high only.

    FunctionType gives a fresh immutable binding per invocation. Nothing is installed.
    The public table must come from initialize and the packet from branch.seal.
    """
    anchors = 0
    def bind(m):
        d = bill.bind(m)
        def apply(inc, neg, rows):
            nonlocal anchors
            before = m.units['rom']
            try:
                return high(inc,neg,rows,abs(q)-1,table,m)
            finally:
                anchors += m.units['rom']-before
        d['_high'] = apply
        return d
    fn = FunctionType(bill.charged.__code__, dict(vars(bill),bind=bind))
    out = fn(packet,q,method,cap)
    # The Demand charge knows only 83-byte steps. Each anchor occupies 84 instead.
    out['rom_bytes'] += anchors
    out['anchor_reads'] = anchors
    return out
