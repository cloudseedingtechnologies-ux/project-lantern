"""Evidence Engine v3.6 • Standby. An exploratory addendum, after the release freeze.

Run this file outside the tree, passing the verified extracted Evidence_Engine_v3_6
directory as its argument. Use python3 -IBS. All input is local. The original
archive has SHA-256 b3193bc9f63668600c515a0cb08fa93f2e6e788e4410249f380f67aeda1528a2.
Read clock/README.md and priority_check/README.md there for the lower bound,
historical refusal mask and shift theorem.

Open-ended streams, two contracts
--------------------------------
One-based i is ready at 2i-1. O in {129,131}, Q=736. No gaps, no coalescing.
Each closed batch of at most 384 costs 1+2n. At most one result commits per
two ticks and each address is live through commit. Sink can accept that rate.
Protected means the original v3.5 cold successes with their exact words and flags
by their deadlines. No tuning, lookahead, numeric labels or retries at admission.

Let z be the next ordinary overflow and w the latest v3.5 refusal at or before z.
Without knowing N, irrevocably skipping every w is still within ONE decision
of optimal at every stopping point. The excess is exactly one inside [w,z)
and zero otherwise, because these windows never overlap. In the entire class
of deterministic, immediately binding, guaranteed-timely admission policies this
worst-case gap cannot be improved on panel B. At its first z=413855 the offer
is protected. An algorithm optimal if stopped at z-1 must already have promised
everything through z-1. Accepting z would contradict the capacity bound. This
assumes no end signal in advance of admission and no promise can be withdrawn.

If an offer may instead be provisional, put only w on standby when w<z. Commit
to every other arrival except a simultaneous w=z, which is refused immediately.
At z decline the standby, then admit z. If the source stops early, include w in
its original FIFO position on draining. End of input is signaled immediately
after the final arrival. No committed obligation is revoked. The standby spends
at most 128 ticks provisional (129 from offer). A finite prefix ending before z
therefore matches the known-horizon policy INCLUDING w, while a prefix at or
past z matches its dropped set. This is a counting optimum, not an optimization
over YES versus NO. The deadline and the exact 1/10 numerical test are unchanged.

Why this works
--------------
Ordinary eager service has no spare slot for z, which is ready two ticks after
a full launch S. Within the preceding 64 offers, only S can be a launch. At S
the Q live positions include no more than 64 dating from w onwards. The oldest
384 are therefore unchanged. The provisional address can never have been
dispatched when its status is decided. While provisional it counts against Q.
When the input ends in the window the last i-w addresses are younger and all
unlaunched. One extra address register and the count of younger arrivals suffice
to insert w virtually during drain. No ring copy, no extra symbol decoded and
no extra batch. We reuse the two unused 32-bit timeout stamps of eager dispatch
for a 12-bit address, provisional flag, distance and phase. Other counters
including the rank of the next overflow fit the previous control area on this
experiment. Total logical bytes unchanged. We price ingress and service as in
the report, assuming the small extra tests fit that ingress tick. Their CPU time,
a delayed acknowledgement and a real end signal need separate calibration.
The immediate-only and standby contracts must not be compared as identical APIs.

Replay covers two million signed deliveries or refusals, independent checks of
the fixed-horizon digests, and every possible early stop while provisional over
the first 65 windows in each panel. The latter exhaust all relative phases as
gcd(769,65)=1. These are deterministic diagnostics on known panels, not new
samples. The observer, recomputed truth and alternative drain branches are
outside the simulated server. Real V72 remains HOLD.
"""
import csv,hashlib,struct,sys
from pathlib import Path
from collections import deque
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
from common import D,W,source,quick,need
from server import Ring

def drain_order(q,young,temp,active):
    # Logical slots from the first not-yet-launched entry to the end.
    pivot=q.n-young
    need(active<=pivot<=q.n,'in flight')
    for i in range(active,q.n+1):
        yield temp if i==pivot else q.at(i-int(i>pivot))

def test(name,ref):
    b,g,pin,truth=source(name)
    order=D['order'](name)
    def x(i):return order[(i-1)%len(order)]
    Q=736
    O=3+(len(b)+127)//64
    h=Q+sum(min(384,(k+1)//2) for k in range(O,2*Q-1))
    a=10433-32*O
    def last(z):return z-(z-a)%65
    z=h+1
    w=last(z)
    ring=Ring(Q)
    free=O
    active=0
    temp=None
    # Observer-only state. No future ID port to the online decision.
    pending=deque()
    signatures=hashlib.sha256()
    lost=hashlib.sha256()
    sig=struct.Struct('>IIHIIQ')
    nsend=nref=high=delay=ack=closes=checks=0
    widths=set()
    def drain(t):
        nonlocal active
        left=min(active,max(0,(free-t+1)//2))
        ring.pop(active-left)
        active=left
    def emit(i,j,l):
        nonlocal nsend,delay
        val=quick(b,j)
        need(val==truth[j] and j==x(i),'binding')
        f=l[0]+3+2*l[1]
        delay=max(delay,f-2*i+2)
        need(2*i-1<=l[0] and f<=2*i-2+2048,'time')
        signatures.update(sig.pack(i-1,2*i-2,j,l[0],f,W._slot(*val)))
        nsend+=1
    def launch(t):
        nonlocal active,free
        need(active==0 and free<=t,'closed')
        active=min(384,ring.n)
        if temp is not None:need(ring.n-active>=i-w,'standby too early')
        for j in range(active):emit(pending.popleft(),ring.at(j),(t,j))
        free=t+1+2*active
    def check_stop(i,t):
        # Offline branch at this exact prefix. Drain the ring in FIFO order
        # including the provisional slot. Existing launched work must finish.
        nonlocal closes,checks
        ids=list(pending)
        ids.insert(len(ids)-(i-w),w)
        need(ids==sorted(ids) and len(ids)+active==ring.n+1,'end')
        start=max(t,free)
        offered=0
        for j,(a0,y) in enumerate(zip(ids,drain_order(ring,i-w,temp,active),strict=True)):
            f=start+769*(j//384)+3+2*(j%384)
            need(x(a0)==y and f<=2*a0-2+2048,'suffix')
            if a0==w:need(quick(b,y)==truth[y],'fallback words')
            offered+=1
        need(nsend+nref+offered==i,'missing at stop')
        closes+=1
        checks+=offered
    for i,j in enumerate((order[k%len(order)] for k in range(1_000_000)),1):
        t=2*i-1
        while free<t and ring.n>active:
            drain(free)
            launch(free)
        drain(t)
        insert=True
        if i==z:
            need((w-a)%65==0 and (w==z or temp==x(w)),'prior')
            widths.add(z-w)
            ack=max(ack,t-2*w+2)
            if w==z:insert=False
            temp=None
            lost.update(struct.pack('>I',w))
            nref+=1
            z+=769
            w=last(z)
        elif i==w:
            need(temp is None,'two conditional arrivals')
            temp=j
            insert=False
        if insert:
            need(ring.n<Q,'full')
            ring.append(j)
            pending.append(i)
        high=max(high,ring.n+int(temp is not None))
        need(high<=Q,'occupancy')
        if free<=t and ring.n:launch(t)
        if temp is not None and nref<65:check_stop(i,t)
    need(temp is None,'million should end outside window')
    while ring.n:
        drain(free)
        if ring.n:launch(free)
    need(not pending and nsend+nref==i and nref==763,'totals')
    need(signatures.hexdigest()==ref['outcome'] and lost.hexdigest()==ref['refused_ids'],'fixed horizon')
    need(widths==set(range(65)) and closes==2080 and ack==129,'coverage')
    print(name,'H',h,'first_w',last(h+1),'served',nsend,'refused',nref,
          'peak',high,'max_reply',delay,'max_provisional_from_offer',ack,
          'early_stops',closes,'suffix_addresses',checks,'digest',signatures.hexdigest(),flush=True)
with (root/'results/priority.csv').open() as f:
    targets={r['panel']:r for r in csv.DictReader(f) if int(r['offers'])==1000000}
need(sorted(targets)==['A','B'],'load')
for name in sorted(targets):test(name,targets[name])
print('PASS')
