"""Lantern v1.2 synthetic time and resource receiver. All timestamp arithmetic is integer ns."""
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from math import comb, isfinite
from statistics import median

SECOND = 1_000_000_000
MS = 1_000_000
DEADLINES = (1, 2, 5, 10)
PHASES = ("setup", "hot", "cold", "fallback", "proof", "merge")
METERS = ("cpu_ns", "rss_peak_bytes", "app_read_bytes", "app_write_bytes",
          "device_read_bytes", "device_write_bytes", "gpu_ns")
PASS, FAIL, HOLD = "PASS", "FAIL", "HOLD"


def _nat(x):
    return type(x) is int and 0 <= x < 2**63


def _merge(intervals):
    out = []
    for start, end in sorted(intervals):
        if out and start <= out[-1][1]:
            out[-1][1] = max(end, out[-1][1])
        else:
            out.append([start, end])
    return out


def _duration(intervals):
    return sum(b - a for a, b in intervals)


def _phase_stats(rows):
    intervals = [(a, b) for _, _, _, _, a, b in rows]
    union = _merge(intervals)
    wall = _duration(union)
    work = _duration(intervals)
    return dict(span_count=len(rows), worker_ns=work, union_ns=wall,
                overlap_excess_ns=work - wall, union_intervals=union)


def _combine(*states):
    if not states or any(s not in (PASS, FAIL, HOLD) for s in states):
        return FAIL
    return FAIL if FAIL in states else HOLD if HOLD in states else PASS


def _queue(schedule, exits, window):
    # Intersect every interval with each band. Equivalently integrate a sweep
    # of depth changes, including service time for the in-system measure.
    events = defaultdict(int)
    for q, start in schedule.items():
        events[start] += 1
        if exits[q] is not None:
            events[exits[q]] -= 1
    cuts = [i*window//10 for i in range(11)]
    for t in cuts:
        events[t] += 0
    area, snapshot = {}, {}
    depth = peak = total = prev = 0
    for t, delta in sorted(events.items()):
        total += depth*(t-prev)
        depth += delta
        peak = max(depth, peak)
        if t in cuts:
            area[t], snapshot[t] = total, depth
        prev = t
    left, right = area[cuts[4]] - area[cuts[1]], area[cuts[9]] - area[cuts[6]]
    w1, w2 = cuts[4]-cuts[1], cuts[9]-cuts[6]
    return {"mean_by_decile": [(area[b]-area[a])/(b-a) for a,b in zip(cuts,cuts[1:])],
            "snapshots": [snapshot[c] for c in cuts], "at_end": snapshot[window],
            "residual": depth, "peak": peak, "early_mean": left/w1, "late_mean": right/w2,
            "growth": right*w1 - left*w2 > w1*w2,
            "snapshot_rise": median(snapshot[t] for t in cuts[7:10]) >
                             median(snapshot[t] for t in cuts[1:4])}


def _outcomes(plan, obs, correct, result, mark):
    s, w, d = plan["schedule"], plan["window_ns"], plan["deadline_ms"]*MS
    n, end = len(s), obs["end_ns"]
    offers = obs.get("offers_ns", {})
    if not set(s) <= set(offers):
        mark("deadline", HOLD, "incomplete offer witness")
    if any(not _nat(v) or s.get(k) != v for k,v in offers.items()):
        mark("deadline", FAIL, "contradictory offer witness")
    if "outcomes" not in obs:
        mark("deadline", HOLD, "absent terminal rows")
    rows = obs.get("outcomes", {})
    if set(rows)-set(s) or set(correct)-set(s):
        mark("deadline", FAIL, "unscheduled request")
    counts = dict.fromkeys(("correct_on_time", "correct_late", "incorrect", "unknown_result",
                            "unfinished", "dropped", "missing"), 0)
    latencies, exits = [], {}
    pending = complete_in = good_in = 0
    result["known_incorrect_deliveries"] = sorted(q for q in s if correct.get(q)==FAIL)
    for q, arrival in s.items():
        if q not in rows:
            counts["missing"] += 1
            pending += int(correct.get(q) != FAIL)
            if correct.get(q) == FAIL:
                mark("deadline", HOLD, "known incorrect delivery lacks terminal time, cannot earn credit")
            exits[q] = None
            mark("deadline", HOLD, "missing terminal observation")
            continue
        state, t = rows[q]
        exits[q] = t
        if state == "unfinished" and t is None:
            counts[state] += 1
            if arrival + d > end:
                pending += int(correct.get(q) != FAIL)
                mark("deadline", HOLD, "deadline after censoring")
            continue
        if state not in ("done", "dropped") or not _nat(t) or not arrival <= t <= end:
            raise ValueError("invalid terminal time or disposition")
        if state == "dropped":
            counts[state] += 1
            continue
        latencies.append(t-arrival)
        complete_in += t <= w
        verdict = correct.get(q, HOLD)
        if verdict == PASS:
            counts["correct_on_time" if t <= arrival + d else "correct_late"] += 1
            good_in += t <= w
        elif verdict == FAIL:
            counts["incorrect"] += 1
        else:
            counts["unknown_result"] += 1
            pending += t <= arrival + d
            mark("deadline", HOLD, "unresolved numerical decisions")
    good = counts["correct_on_time"]
    if 100*(good+pending) < 99*n:
        mark("deadline", FAIL, "under 99% correct by registered deadline")
    latencies.sort()
    result["counts"] = dict(counts, scheduled=n, completed=len(latencies),
                            possible_on_time_upper=good+pending, completed_by_cut=complete_in,
                            correct_by_cut=good_in)
    result["p99_completed_ns"] = latencies[(99*len(latencies)-1)//100] if latencies else None
    result["correct_by_deadline_fraction"] = good/n
    drained = None if None in exits.values() else max(w, max(exits.values()))
    result["rates_qps"] = dict(offered=n*SECOND/w, completed_in_window=complete_in*SECOND/w,
                                correct_in_window=good_in*SECOND/w,
                                completed_including_drain=len(latencies)*SECOND/drained if drained else None,
                                correct_including_drain=(good+counts["correct_late"])*SECOND/drained
                                if drained else None)
    result["drain_ns"] = None if drained is None else drained-w
    result["outstanding"] = _queue(s, exits, w)
    return exits


def _coverage(parts, end, mark):
    for a, b in parts:
        if not _nat(a) or not _nat(b) or not a < b <= end:
            mark("timing", FAIL, "invalid coverage bounds")
            return
    if _merge(parts) != [[0, end]]:
        mark("timing", HOLD, "gap in independent instrumentation")


def _spans(plan, obs, prod, exits, result, mark):
    activities = plan["activities"]
    schedule = plan["schedule"]
    workers = set(plan["workers"])
    if len(workers) != len(plan["workers"]) or not workers:
        raise ValueError("worker registration")
    for q, phase, worker in activities.values():
        if q not in schedule or phase not in PHASES or worker not in workers:
            raise ValueError("activity registration")
    end = obs["end_ns"]
    coverage = obs.get("coverage", {})
    if set(coverage)-workers:
        mark("timing", FAIL, "unknown worker")
    for worker in workers:
        _coverage(coverage.get(worker, []), end, mark)
    if set(obs)-{"run", "clock", "spans", "phase_counts", "offers_ns", "outcomes",
                 "coverage", "end_ns", "meter_scope", "meter_window_ns", "meters"}:
        mark("timing", FAIL, "observer attempted unregistered fields")
    if set(prod)-{"run", "clock", "deadline_ms", "spans", "phase_counts", "diagnostics"}:
        mark("timing", FAIL, "producer attempted unregistered fields")
    for label, a, b in prod.get("diagnostics", []):
        if not (label.startswith("diag/") and label[5:].isascii() and label[5:].isidentifier()
                and label[5:].lower() not in PHASES + METERS and _nat(a) and _nat(b) and a < b <= end):
            mark("timing", FAIL, "invalid diagnostic namespace or interval")
    result["diagnostic_ns"] = sum(b-a for _,a,b in prod.get("diagnostics", []))
    tables = []
    for source, name in ((obs, "observed"), (prod, "reported")):
        table, grouped, busy = {}, defaultdict(list), defaultdict(list)
        if "spans" not in source or set(source.get("phase_counts", {})) != set(PHASES):
            mark("timing", HOLD, name+" missing instrumentation or explicit phase counts")
        for row in source.get("spans", []):
            activity, q, phase, worker, a, b = row
            if activity in table or activities.get(activity) != [q,phase,worker]:
                mark("timing", FAIL, name+" wrong activity, worker, phase or duplicate")
                continue
            if not _nat(a) or not _nat(b) or not a < b:
                mark("timing", FAIL, name+" invalid span")
                continue
            if a < schedule[q] or b > end or (exits[q] is not None and b > exits[q]):
                # Retain the rejected duration as evidence. Never use it for qualification.
                mark("timing", FAIL, name+" span outside work lifetime")
            table[activity] = row
            grouped[phase].append(row)
            busy[worker].append((a,b))
        if set(table) != set(activities):
            mark("timing", HOLD, name+" incomplete activity inventory")
        for intervals in busy.values():
            if _duration(_merge(intervals)) != _duration(intervals):
                mark("timing", FAIL, name+" exclusive worker overlap")
        for phase, count in source.get("phase_counts", {}).items():
            if phase not in PHASES or not _nat(count) or (
                    "spans" in source and count != len(grouped[phase])):
                mark("timing", FAIL, name+" inconsistent phase count")
        result[name] = {k: dict(_phase_stats(grouped[k]),
                                 declared_count=source.get("phase_counts", {}).get(k),
                                 spans_supplied="spans" in source) for k in PHASES}
        result[name]["all"] = _phase_stats(table.values())
        result[name]["worker_unions"] = {k: _merge(busy[k]) for k in sorted(workers)}
        tables.append(table)
    observed, reported = tables
    if any(observed[k] != reported[k] for k in observed.keys() & reported.keys()):
        mark("timing", FAIL, "reserved span disagreement")
    admission = dict(exits)
    started = set()
    for _, q, _, _, a, _ in observed.values():
        started.add(q)
        if schedule[q] <= a <= end and (admission[q] is None or a < admission[q]):
            admission[q] = a
    for q, (state, _) in obs.get("outcomes", {}).items():
        if state == "done" and q not in started:
            mark("timing", HOLD, "completed request without a service witness")
    result["waiting"] = _queue(schedule, admission, plan["window_ns"])


def _meters(plan, obs, result, mark):
    caps, meters = plan.get("caps", {}), obs.get("meters", {})
    for group in (caps, meters):
        if set(group)-set(METERS):
            mark("resources", FAIL, "unsupported meter")
        if set(METERS)-set(group):
            mark("resources", HOLD, "missing meter or limit")
    if obs.get("meter_window_ns") != [0, obs["end_ns"]] or not all(
            _nat(t) for t in obs.get("meter_window_ns", [])):
        mark("resources", HOLD, "partial counter coverage")
    if not plan.get("meter_scope") or obs.get("meter_scope") != plan["meter_scope"]:
        mark("resources", HOLD, "resource scope unresolved")
    for key in sorted(set(caps) & set(meters)):
        if not _nat(meters[key]) or not _nat(caps[key]) or meters[key] > caps[key]:
            mark("resources", FAIL, "invalid or over budget "+key)
    if meters.get("cpu_ns", 0) > obs["end_ns"] * len(plan["workers"]):
        mark("resources", FAIL, "CPU above worker-time bound")
    if plan["meter_scope"] == "synthetic-process-group" and "cpu_ns" in meters:
        # This simulator has no blocking within an active interval. A real trace
        # with asynchronous I/O would need a different, explicitly registered model.
        witness = result.get("observed", {}).get("all", {})
        if witness.get("span_count") != len(plan["activities"]):
            mark("resources", HOLD, "incomplete synthetic CPU witness")
        elif meters["cpu_ns"] != witness["worker_ns"]:
            mark("resources", FAIL, "synthetic CPU counter disagrees with worker time")
    result["meter_totals"] = meters
    result["limits"] = caps


def evaluate(plan, observer, producer, correct):
    """Receives separately pinned plan, witness and producer plus receiver query decisions."""
    result = dict.fromkeys(("resources", "deadline", "timing", "point_screen"), PASS)
    result["reasons"] = []
    def mark(key, state, reason):
        result[key] = _combine(result[key], state)
        note = f"{key} {state} — {reason}"
        if note not in result["reasons"]:
            result["reasons"].append(note)
    def bad_all(state, reason):
        for key in ("resources", "deadline", "timing"):
            mark(key, state, reason)
    malformed = (TypeError, ValueError, KeyError, IndexError, AttributeError, OverflowError)
    try:
        if None in (plan, observer):
            raise KeyError("absent source")
        if producer is None:
            producer = {}
        w, s, d = plan["window_ns"], plan["schedule"], plan["deadline_ms"]
        if not (_nat(d) and d in DEADLINES and _nat(w) and w >= 10 and s
                and all(_nat(v) and v < w for v in s.values()) and _nat(observer["end_ns"])
                and observer["end_ns"] >= w and plan["purpose"] in ("exploratory", "confirmatory")
                and plan["run"] and plan["clock"]):
            raise ValueError("registration")
        result.update(run=plan["run"], purpose=plan["purpose"], deadline_ms=d, window_ns=w)
        for key in ("run", "clock"):
            if observer.get(key) != plan[key]:
                bad_all(FAIL if key in observer else HOLD, "observer "+key)
            if producer.get(key) != plan[key]:
                mark("timing", FAIL if key in producer else HOLD, "producer "+key)
        if producer.get("deadline_ms") != d or not _nat(producer.get("deadline_ms")):
            mark("deadline", FAIL if "deadline_ms" in producer else HOLD, "deadline registration")
        exits = _outcomes(plan, observer, correct, result, mark)
        try:
            _spans(plan, observer, producer, exits, result, mark)
        except malformed:
            mark("timing", FAIL, "malformed activity trace")
        try:
            _meters(plan, observer, result, mark)
        except malformed:
            mark("resources", FAIL, "malformed counter record")
        c = result["counts"]
        n = len(s)
        if n < 1000 or w < SECOND:
            mark("point_screen", HOLD, "short or small run")
        if result["known_incorrect_deliveries"] or c["dropped"] or c["unfinished"]:
            mark("point_screen", FAIL, "wrong, dropped or unfinished work")
        if 100*(c["correct_by_cut"]+c["unknown_result"]+c["missing"]) < 99*n:
            mark("point_screen", FAIL, "low in-window correct throughput")
        if result["drain_ns"] is not None and 99*(w+result["drain_ns"]) > 100*w:
            mark("point_screen", FAIL, "over 1% throughput lost to drain")
        if result["outstanding"]["growth"] or result.get("waiting", {}).get("growth"):
            mark("point_screen", FAIL, "late time-weighted mean grew by over one request")
    except KeyError:
        bad_all(HOLD, "required evidence missing")
    except malformed:
        bad_all(FAIL, "invalid timing record")
    result["point_screen"] = _combine(*(result[k] for k in ("resources", "deadline", "timing", "point_screen")))
    # A single trace cannot establish independent repetitions.
    result["sustainable"] = FAIL if result["point_screen"] == FAIL else HOLD
    if result["sustainable"] == HOLD:
        result["reasons"].append("sustainable HOLD — single run, requires confirmatory paired series")
    return result


def _caps(window):
    caps = dict.fromkeys(METERS, 0)
    caps.update(cpu_ns=2*window, rss_peak_bytes=64*1024**2, app_read_bytes=2**24)
    return caps


def _fixture(run, schedule, window, deadline, spans, outcomes, purpose="exploratory", extra=0):
    # Simulated counters and timestamps. The replay itself never times real hardware.
    workers = sorted({r[3] for r in spans})
    end = max([window + extra] + [t for _, t in outcomes.values() if t is not None])
    clock = f"simulated-monotonic-ns@{run}:window-open"
    counts = Counter(r[2] for r in spans)
    common = dict(run=run, clock=clock, spans=spans, phase_counts={k:counts[k] for k in PHASES})
    caps = _caps(window)
    meters = dict.fromkeys(METERS, 0)
    meters.update(cpu_ns=sum(r[-1]-r[-2] for r in spans), rss_peak_bytes=2**20,
                  app_read_bytes=512*len(schedule))
    plan = dict(run=run, clock=clock, schedule=schedule, window_ns=window, deadline_ms=deadline,
                purpose=purpose, workers=workers, meter_scope="synthetic-process-group",
                activities={r[0]:r[1:4] for r in spans}, caps=caps)
    obs = dict(common, offers_ns=schedule.copy(), outcomes=outcomes, end_ns=end,
               meter_window_ns=[0,end], meter_scope=plan["meter_scope"], meters=meters,
               coverage={k:[[0,end]] for k in workers})
    prod = dict(deepcopy(common), deadline_ms=deadline, diagnostics=[])
    return plan, obs, prod


def example():
    """Six-query portable simulation. Two simultaneous fallbacks deliver out of order."""
    s = {f"q{i}":a*1000 for i,a in enumerate((0,300,500,1500,2000,2500))}
    spans = [[f"q{i}.a1", f"q{i}", "hot", "cpu0", a*1000, b*1000]
             for i,(a,b) in enumerate(((50,200),(310,420),(510,600),(1510,1660),
                                       (2010,2160),(2510,2660)))]
    spans += [["q1.a1.c0","q1","fallback","cpu1",450000,700000],
              ["q1.a1.c1","q1","fallback","cpu2",460000,660000],
              ["q1.a2","q1","fallback","cpu1",710000,1010000],
              ["q2.a2","q2","fallback","cpu2",720000,870000]]
    done = {f"q{i}":["done",t*1000] for i,t in enumerate((210,1020,880,1670,2170,2670))}
    p,o,r = _fixture("run-A",s,3*MS,2,spans,done)
    # Separate producer-side duration ledger, expressed in microseconds.
    lengths = [(50,150), (310,110), (510,90), (1510,150), (2010,150), (2510,150),
               (450,250), (460,200), (710,300), (720,150)]
    for row, (start, length) in zip(r["spans"],lengths,strict=True):
        row[-2:] = [start*1000,(start+length)*1000]
    return p,o,r


def _series(n=1000, deadline=5, run="series", purpose="exploratory", offset=lambda i:0,
            lag=lambda i:0, duration=lambda i:250000, workers=1, extra=0, fallback=False):
    s, spans, done = {}, [], {}
    for i in range(n):
        q = f"q{i}"
        s[q] = i*MS + offset(i)
        a = s[q] + lag(i)
        b = a + duration(i)
        spans.append([q+".a1",q,"fallback" if fallback and i == 0 else "hot",f"cpu{i%workers}",a,b])
        done[q] = ["done",b]
    return (*_fixture(run,s,n*MS,deadline,spans,done,purpose,extra),dict.fromkeys(s,PASS))


def illustrative_rates():
    """Conditional arithmetic on displayed figures. The historical boundaries are unknown."""
    result = []
    for arm, offered, tenths in (("Dense",550,5410), ("ColdAll",900,9077), ("Shadow",1750,17453)):
        result.append(dict(arm=arm, offered=offered, displayed=tenths/10, evidence=HOLD,
                           fraction_of_offer_pct=round(10*tenths/offered,4),
                           conditional_drain_duration_over_window=round(10*offered/tenths,7),
                           if_same_v1_boundaries="above offer" if tenths>10*offered else
                           "below 99%" if 10*tenths<99*offered else "within band only"))
    return result


def _digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, allow_nan=False,
                             separators=(",",":")).encode("ascii")).hexdigest()


def _median_interval(values):
    """Unadjusted two-sided sign interval for a population median, under IID sampling."""
    data = sorted(values)
    n = len(data)
    tail, k = 0, 0
    for j in range(n//2):
        trial = tail + comb(n,j)
        if 40*trial > 2**n:
            break
        tail, k = trial, j+1
    if not k:
        return None
    return {"n_pairs":n, "median":median(data), "lower":data[k-1], "upper":data[-k],
            "coverage_if_continuous":1 - 2*tail/(2**n), "order_indices":[k,n-k+1]}


def _point(evidence, arm, build):
    """Reduce a run at the receiver. Only the local receiver invokes this step."""
    p, o, r, verdicts = evidence
    result = evaluate(p,o,r,verdicts)
    return dict(run=p["run"], arm=arm, build=build, purpose=p["purpose"],
                scheduled=len(p["schedule"]), schedule=_digest(p["schedule"]),
                limits=_digest([p["workers"], p["caps"], p["meter_scope"]]),
                window_ns=p["window_ns"], deadline_ms=p["deadline_ms"],
                correct_qps=result["rates_qps"]["correct_including_drain"],
                p99_ns=result["p99_completed_ns"], point_screen=result["point_screen"],
                reasons=result["reasons"])


def _qualify(registry, observations):
    """Judge one registered equal-load contrast using receiver-computed summaries only."""
    result = dict(sustainable=HOLD, reasons=[], p99_delta_ns=None, correct_qps_delta=None,
                  scope="Synthetic matched resets only. No claims about hardware or history.")
    def stop(reason, state=HOLD):
        result["sustainable"] = state
        result["reasons"].append(reason)
        return result
    blocks = registry["blocks"]
    n = len(blocks)
    if registry["purpose"] != "confirmatory" or registry.get("held_out") is not True:
        return stop("exploratory series or no independent confirmation")
    if n < 6 or len(observations) != 2*n:
        return stop("insufficient complete independent pairs")
    if len({o["run"] for o in observations}) != len(observations):
        return stop("duplicate run", FAIL)
    for field in ("unit", "seed", "schedule", "reset_receipt", "workload"):
        receipts = [b.get(field) for b in blocks]
        if any(r is None or r == "" for r in receipts) or len(set(receipts)) != n:
            return stop("unsupported independent repetitions for "+field)
    if set(b["order"] for b in blocks) != {"AB","BA"}:
        return stop("both execution orders required")
    expected = ("scheduled", "window_ns", "deadline_ms", "limits", "purpose")
    p99, qps = [], []
    for i, b in enumerate(blocks):
        arms = {}
        for row, arm in zip(observations[2*i:2*i+2], b["order"]):
            if (row["arm"] != arm or row["run"] != b["runs"][arm]
                    or row["build"] != registry["builds"][arm] or row["schedule"] != b["schedule"]
                    or row["workload"] != b["workload"] or row["unit"] != b["unit"]
                    or any(row[k] != registry[k] for k in expected)):
                return stop("unmatched workload, run, order, build, limits or schedule", FAIL)
            if row["point_screen"] not in (PASS, FAIL, HOLD):
                return stop("unrecognized receiver verdict", FAIL)
            if row["point_screen"] == PASS:
                rate = row["correct_qps"]
                if (not _nat(row["p99_ns"]) or row["p99_ns"]>registry["deadline_ms"]*MS or
                        type(rate) not in (float,int) or not (0 <= rate <= registry["scheduled"]*SECOND/registry["window_ns"])
                        or not isfinite(rate)):
                    return stop("infeasible receiver summary", FAIL)
            arms[arm] = row
        if _combine(*(v["point_screen"] for v in arms.values())) == PASS:
            p99.append(arms["B"]["p99_ns"]-arms["A"]["p99_ns"])
            qps.append(arms["B"]["correct_qps"]-arms["A"]["correct_qps"])
    states = _combine(*(row["point_screen"] for row in observations))
    if states != PASS:
        return stop("at least one repetition failed or lacks evidence", states)
    result.update(sustainable=PASS, p99_delta_ns=_median_interval(p99),
                  correct_qps_delta=_median_interval(qps), p99_pair_deltas_ns=p99,
                  correct_qps_pair_deltas=qps)
    return result


def _paired():
    # External synthetic registry. Independent identifiers refer to simulated resets only.
    builds = {k:_digest(["timing-simulator",k]) for k in "AB"}
    registry = dict(purpose="confirmatory", held_out=True, scheduled=2000,
                    window_ns=2*SECOND, deadline_ms=2, builds=builds, blocks=[],
                    limits=_digest([["cpu0"],_caps(2*SECOND),"synthetic-process-group"]))
    records = []
    for j, seed in enumerate((73, 97, 157, 193, 227, 269)):
        unit = f"session-{j}"
        work = _digest(["fresh-synthetic-inputs", seed])
        runs = {k:unit+"-"+k for k in "AB"}
        order = "AB" if j%2 == 0 else "BA"
        def offset(i):
            return (seed*(i+1))%200001
        sched = _digest({f"q{i}":i*MS+offset(i) for i in range(2000)})
        registry["blocks"].append(dict(unit=unit, seed=seed, reset_receipt=_digest(["reset",j]),
                                       workload=work, schedule=sched, order=order, runs=runs))
        for arm in order:
            duration = 560000 + seed*50 - (70000 + j*2000 if arm == "B" else 0)
            data = _series(n=2000,deadline=2,run=runs[arm],purpose="confirmatory",
                           offset=offset,duration=lambda i: duration + (i*seed)%31001)
            row = _point(data,arm,builds[arm])
            row.update(workload=work,unit=unit)
            records.append(row)
    return {"registry":registry, "runs":records, "result":_qualify(registry,records)}


def _boundary_trace(deadline):
    # 975, 10, 8 and 4 verified replies hit the four exact boundaries.
    def duration(i):
        return MS*(1 if i<975 else 2 if i<985 else 5 if i<993 else 10 if i<997 else 1)
    p,o,r,c = _series(deadline=deadline,run=f"boundary-{deadline}",duration=duration,
                      workers=12,extra=10*MS)
    c["q997"] = FAIL
    o["outcomes"]["q998"] = ["unfinished",None]
    o["outcomes"]["q999"] = ["dropped",1000*MS]
    del c["q998"], c["q999"]
    return evaluate(p,o,r,c)


def tests():
    controls = []
    def check(label, expected, actual):
        controls.append(dict(id="time."+label, expected=expected, actual=actual,
                             **{"pass":_digest(expected)==_digest(actual)}))
    def case():
        p,o,r = example()
        return p,o,r,dict.fromkeys(p["schedule"],PASS)
    z = evaluate(*case())
    check("small_trace", [PASS,PASS,PASS,HOLD],
          [z[k] for k in ("timing","resources","deadline","sustainable")])
    check("union", [900000,550000,350000],
          [z["observed"]["fallback"][k] for k in ("worker_ns","union_ns","overlap_excess_ns")])
    p,o,r,c = case()
    r["spans"].reverse()
    check("permutation",PASS,evaluate(p,o,r,c)["timing"])
    o["coverage"]["cpu1"] = [[0,12000],[12001,o["end_ns"]]]
    check("coverage_hole",HOLD,evaluate(p,o,r,c)["timing"])
    p,o,r,c = case()
    o["coverage"]["cpu2"] = [[10000,o["end_ns"]],[0,10000]]
    check("contiguous_coverage",PASS,evaluate(p,o,r,c)["timing"])
    del o["phase_counts"]["cold"]
    check("absent_zero_count",HOLD,evaluate(p,o,r,c)["timing"])
    p,o,r,c = case()
    r["phase_counts"]["cold"] = 1
    check("invented_cold",FAIL,evaluate(p,o,r,c)["timing"])
    p,o,r,c = case()
    del o["meters"]["device_read_bytes"]
    check("missing_device_meter",HOLD,evaluate(p,o,r,c)["resources"])
    p,o,r,c = case()
    o["meters"]["device_read_bytes"] = 1
    check("resource_overrun",FAIL,evaluate(p,o,r,c)["resources"])
    p,o,r,c = case()
    o["meter_window_ns"][0] = 1
    check("short_meter_window",HOLD,evaluate(p,o,r,c)["resources"])
    p,o,r,c = case()
    o["meters"]["cpu_ns"] = 0
    check("zero_cpu_busy_workers",FAIL,evaluate(p,o,r,c)["resources"])
    p,o,r,c = case()
    o["meters"]["cpu_ns"] = False
    check("boolean_counter",FAIL,evaluate(p,o,r,c)["resources"])
    p,o,r,c = case()
    r["clock"] += "-shift"
    check("wrong_origin",FAIL,evaluate(p,o,r,c)["timing"])
    p,o,r,c = case()
    r["deadline_ms"] = 10
    check("changed_deadline",FAIL,evaluate(p,o,r,c)["deadline"])
    p,o,r,c = case()
    r["deadline_ms"] = p["deadline_ms"] = 3
    check("unregistered_endpoint",FAIL,evaluate(p,o,r,c)["deadline"])
    p,o,r,c = case()
    r["spans"][6][3] = "cpu0"
    check("wrong_worker",FAIL,evaluate(p,o,r,c)["timing"])
    p,o,r,c = case()
    o["spans"][0][5] -= 1
    check("one_ns_disagreement",FAIL,evaluate(p,o,r,c)["timing"])
    p,o,r,c = case()
    r["diagnostics"] = [["diag/Fallback",0,42]]
    check("reserved_diagnostic",FAIL,evaluate(p,o,r,c)["timing"])
    p,o,r,c = case()
    del o["outcomes"]["q5"]
    z = evaluate(p,o,r,c)
    check("missing_outcome", [HOLD,6,5,1], [z["deadline"],z["counts"]["scheduled"],
          z["counts"]["correct_on_time"],z["counts"]["missing"]])
    p,o,r,c = case()
    c["q0"] = HOLD
    check("ambiguous_numerics",HOLD,evaluate(p,o,r,c)["deadline"])
    p,o,r,c = case()
    del o["offers_ns"]["q5"]
    check("unobserved_offer",HOLD,evaluate(p,o,r,c)["deadline"])
    p,o,r,c = case()
    o["offers_ns"]["q5"] += 1
    check("shifted_offer",FAIL,evaluate(p,o,r,c)["deadline"])
    p,o,r,c = case()
    del o["spans"]
    check("missing_observer_spans",HOLD,evaluate(p,o,r,c)["timing"])
    p,o,r,c = case()
    r["meters"] = o["meters"]
    check("forbidden_producer_meter",FAIL,evaluate(p,o,r,c)["timing"])
    p,o,r,c = case()
    r["spans"].append(r["spans"][0])
    check("duplicate_span",FAIL,evaluate(p,o,r,c)["timing"])
    p,o,r,c = case()
    o["meters"]["cpu_ns"] -= 1
    check("cpu_trace_disagreement",FAIL,evaluate(p,o,r,c)["resources"])
    p,o,r,c = case()
    o["outcomes"]["q5"] = ["unfinished",None]
    del c["q5"]
    z = evaluate(p,o,r,c)
    check("censoring",[HOLD,None,1],[z["deadline"],z["drain_ns"],z["counts"]["unfinished"]])

    p,o,r,c = _series(2000,fallback=True,duration=lambda i:900000 if i==0 else 250000)
    baseline = evaluate(p,o,r,c)
    r["diagnostics"] = [["diag/instrumentation",0,1550*MS]]
    z = evaluate(p,o,r,c)
    check("diagnostic_exclusion",[0,1550*MS,PASS,True],
          [baseline["diagnostic_ns"],z["diagnostic_ns"],z["timing"],
           baseline["rates_qps"]==z["rates_qps"]])
    r["spans"][0][-1] = 250*MS
    z = evaluate(p,o,r,c)
    phase_probe = dict(observed_fallback_ns=z["observed"]["fallback"]["worker_ns"],
                       reported_fallback_ns=z["reported"]["fallback"]["worker_ns"],
                       timing=z["timing"],reasons=z["reasons"])
    check("false_fallback_250ms",[FAIL,900000,250*MS],
          [z["timing"],phase_probe["observed_fallback_ns"],phase_probe["reported_fallback_ns"]])

    deadlines = []
    for d, n, state in zip(DEADLINES,(975,985,993,997),(FAIL,FAIL,PASS,PASS)):
        z = _boundary_trace(d)
        k = z["counts"]
        deadlines.append(dict(k,deadline_ms=d,deadline=z["deadline"],sustainable=z["sustainable"]))
        check(f"deadline_{d}ms",[n,1000,1,1,1,state,FAIL,PASS],
              [k["correct_on_time"],k["scheduled"],k["incorrect"],k["unfinished"],k["dropped"],
               z["deadline"],z["sustainable"],z["timing"]])
    growth = []
    for seconds in (1,2,4,6,8,12):
        z = evaluate(*_series(n=seconds*1000,lag=lambda i:500*i,duration=lambda i:MS+500))
        q, wait = z["outstanding"], z["waiting"]
        growth.append(dict(seconds=seconds,early_mean=q["early_mean"],late_mean=q["late_mean"],
                           waiting_early=wait["early_mean"],waiting_late=wait["late_mean"],
                           p99_ms=z["p99_completed_ns"]/MS,point_screen=z["point_screen"],
                           deadline=z["deadline"],mean_by_decile=q["mean_by_decile"],
                           drain_ns=z["drain_ns"],rates_qps=z["rates_qps"]))
    check("slow_queue",[PASS,FAIL,PASS,FAIL],
          [growth[0]["point_screen"],growth[3]["point_screen"],growth[3]["deadline"],
           growth[-1]["deadline"]])
    check("drain_accounting",[500000,1000.0,999.0,1000*SECOND/(SECOND+500000)],
          [growth[0]["drain_ns"]] + [growth[0]["rates_qps"][k] for k in (
              "offered","correct_in_window","correct_including_drain")])
    z = evaluate(*_series(offset=lambda i:400000 if i<500 else 0))
    shift = dict(z["outstanding"],point_screen=z["point_screen"])
    check("phase_shift",[True,False,0.25,0.25,PASS],
          [shift[k] for k in ("snapshot_rise","growth","early_mean","late_mean","point_screen")])
    rates = illustrative_rates()
    check("conditional_rates",["below 99%","above offer","within band only"],
          [r["if_same_v1_boundaries"] for r in rates])
    paired = _paired()
    reg, rows, result = paired["registry"], paired["runs"], paired["result"]
    check("registered_pairs",PASS,result["sustainable"])
    check("median_interval",dict(n_pairs=6,median=-75000.0,lower=-80000,upper=-70000,
          coverage_if_continuous=0.96875,order_indices=[1,6]), result["p99_delta_ns"])
    check("too_few_pairs",HOLD,_qualify(dict(reg,blocks=reg["blocks"][:5]),rows[:10])["sustainable"])
    for key in ("unit","seed","reset_receipt","schedule","workload"):
        reg2 = deepcopy(reg)
        reg2["blocks"][1][key] = reg2["blocks"][0][key]
        check("reused_"+key,HOLD,_qualify(reg2,rows)["sustainable"])
    reg2 = deepcopy(reg)
    del reg2["blocks"][0]["reset_receipt"]
    check("missing_reset_evidence",HOLD,_qualify(reg2,rows)["sustainable"])
    check("exploratory_only",HOLD,_qualify(dict(reg,purpose="exploratory"),rows)["sustainable"])
    for key, value in (("schedule","different"),("workload","unpaired"),("deadline_ms",5),
                       ("point_screen",FAIL),("build","changed")):
        altered = [dict(rows[0],**{key:value})] + rows[1:]
        check("pair_change_"+key,FAIL,_qualify(reg,altered)["sustainable"])
    return dict(controls=controls,plots=dict(deadlines=deadlines,growth=growth,shift=shift),
                paired=paired,rates=rates,phase_probe=phase_probe,
                source="Deterministic synthetic event simulations. Displayed QPS are conditional arithmetic only.")
