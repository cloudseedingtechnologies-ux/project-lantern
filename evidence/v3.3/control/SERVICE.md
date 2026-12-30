# Independent Firefly service audit

Run from the root with python3 -IBS control/service_check.py. An ordinary replay reads the stored inputs and compares upstream.csv without writing.

The checker shares only the given service traces and source bytes. It packs the expected output in arrival order, recomputes the body lengths via the independent field law and solves the dispatch rule by finding the longest deadline-admissible arrival prefix. A map of each page's last epoch replaces the two history filters. A separate insertion-ordered dictionary models cache recency. The accounting then reconstructs each paid service, serial completion, deadline, waiting percentile, hash count, byte charge and memory reservation. The 1,344 observed combinations match the source service.csv exactly. No physical hardware clock is implied.

## A boundary outside the reader model

A schedule can dispatch a batch while the server is busy. Events that arrive during service also need a place to wait. The service ledger charges one active window but omits any external queue. For this additional diagnostic count each address as resident from arrival up to, but excluding, the end of the batch containing it. Finish before simultaneous arrival. If outputs are returned as one batch and every request occupies a slot until then, the peak is the greatest number of arrivals strictly before a completion minus all earlier completed requests. Evaluate it with binary search on the original timestamps.

* peak_unfinished includes the batch in service and every later arrival still waiting.
* capacity is the maximum enabled batch size. Direct and trim64 use one active request. The trim64 reserved storage is deliberately disabled by this control.
* excess compares the peak unfinished count to capacity. It is a diagnostic for a single pool. Implementations with upstream buffering, backpressure or separately charged answer storage have different requirements.
* outside_active counts the maximum later arrivals pending at completion, excluding the finishing batch.
* before_dispatch_excess checks excess just before the start of a batch. Use peak_unfinished to include arrivals that occur during service.

Outside overload 616 of 1,120 configurations exceeded one enabled batch under this convention. The maximum excess was 70. For the adaptive, selective slot reader with timer 64, uniform arrivals peaked at 72 outstanding against 65 slots. The overloaded version peaked at 2,471. All 224 overload cases exceeded one batch. These observations apply to the frozen schedules. Reserving another window would change the cache and potentially the completion times, so a finite variant needs its own measurement.
