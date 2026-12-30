# Scratch and factor-cache accounting

The certificate uses the pre-existing logical ROM of the selected
reader. It adds no table, does not require both factor banks in one
deployment, and appends to existing packet padding. This leaves separate
questions about working buffers and the actual Python allocator.

## Packed numerical buffers

scratch.py instruments the geometry and recomputes the tariff to check
the observations. The estimates below are for the proof setup, in bytes.
They exclude code, interpreter overhead, stack, scalar temporaries,
diagnostics, the external source, and the second immutable result copy.
They are sizing estimates for an implementation with packed fields.

| Buffer model | Shore | Ripple |
|---|---:|---:|
| Public ROM, one engine | 69,322 | 54,490 |
| Persistent packet | 15,872 | 15,872 |
| Peak duplicate-cache workspace on 27 inputs | 73,676 | 42,798 |
| Peak single-cache workspace on 27 inputs | 46,545 | 35,794 |
| Conservative duplicate-cache workspace envelope | 90,358 | 69,620 |
| Conservative single-cache workspace envelope | 62,239 | 56,333 |
| ROM + one packet + duplicate-cache envelope | 175,552 | 139,982 |
| ROM + one packet + single-cache envelope | 147,433 | 126,695 |

The last two rows are subtotals. A complete hardware allocation must
also budget registers, stack, metadata, input staging and any additional
output storage. The envelopes intentionally allow simultaneous extremes
that may be unattainable. A claim that 32 KiB of scratch suffices is
unsupported by either measured layout.

The model allocates 56 bytes per signed partial limb and 112 bytes
per complete stripe sum. With eight stripes, four lanes and two signs
there are 64 final sums. Shore needs at most two inner blocks per sign
per stripe, or 32 occupied blocks. Ripple can need five, or 80 blocks.
The simultaneous partial and final sums therefore need up to
21,504 or 43,008 bytes before the factor cache. The slope-combination
pass also holds mixed-sign split factors and an accumulator per lane
and sign. A 248-byte state array covers all 62 ticks in four lanes.
The candidate byte stream is bounded by 96 bytes.

For exact identity checks the estimate includes a 4,097-entry 16-bit
direct index, a two-byte key per occupied score and signed 32-bit
coefficients per tested lane. Each check processes one projection at
a time. The Python implementation uses a dictionary. This direct-index
layout sizes its packed analogue without claiming that a hardware
table was initialized or benchmarked.

## Duplicate versus single cache

The original lookup keeps both charged block bytes and decoded pairs
of integer limbs. Up to 273 or 129 factors cost 103 bytes each in the
logical representation. The source bank may have up to 342 or 162
charged blocks. The estimates include occupancy bitmaps. The layout in
views.py keeps the charged blocks and extracts the two limbs whenever
they are referenced. It is a separate tested experiment. The frozen
stripe adapter retains the original lookup.

views.json compares 15 original and 12 split sources for each engine.
All 54 comparisons matched on emitted bytes, per-operation counts,
widths and charged ROM reads. The alternative performs more structural
extractions. No timing or bandwidth benefit has been established.

## Python measurements

With the source plan and bank already prepared, HOST.json records the
peak incremental allocations observed by tracemalloc during a complete
make_relation call on CPython 3.12.14. The maxima were 231,712 bytes
for Shore and 166,256 for Ripple. These include transient Python objects
and packet copies. They exclude memory already live before tracing.

VIEWS_HOST.json compares the same proof loop with and without the
duplicate factor cache on four selected inputs, without the outer
packet copy. Peak allocations among those four fell from 179,372 to
114,140 bytes on Shore and from 114,554 to 93,934 on Ripple. These
kernel peaks have a different measurement scope from HOST.json.

Optional remeasurement from the release root

```sh
taskset -c 1 nice -n 19 python3 -IBS stripe_study/deliver/scratch.py --host
taskset -c 1 nice -n 19 python3 -IBS stripe_study/deliver/views.py --host
```

Allocation measurements vary with runtime and allocator state. They
are not process RSS, device memory or a proof of platform fit.
