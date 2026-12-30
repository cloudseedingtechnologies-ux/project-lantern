"""Chronology and resource cross-checks for the registered six-query simulator.

This module joins facts by task ID and never computes arithmetic accuracy.
Run it on the same decoded snapshots as timing.evaluate and lineage.evaluate.
See LINKAGE.md for the evidential scope of each returned field.
"""
from itertools import combinations
import json

PASS, HOLD, FAIL = "PASS", "HOLD", "FAIL"
SEVERITY = {PASS: 0, HOLD: 1, FAIL: 2}
SIMULATOR = "synthetic-process-group"


def _worse(*items):
    return max(items, key=SEVERITY.get)


def _object(value):
    return value if type(value) is dict else {}


def _nat(x):
    return type(x) is int and 0 <= x < 2**63


def _join(intervals):
    union = []
    for a, b in sorted(intervals):
        if union and a <= union[-1][1]:
            union[-1] = (union[-1][0], max(b, union[-1][1]))
        else:
            union.append((a, b))
    return union


class _Review:
    """Accumulate independent findings so a missing row cannot erase a contradiction."""

    def __init__(self, plan, observer):
        self.plan = plan
        self.reg = plan["timing"]
        self.obs = _object(observer.get("timing"))
        self.ids = tuple(sorted(self.reg["schedule"]))
        self.tasks = self.reg["activities"]
        self.owners = {key: triple[0] for key, triple in self.tasks.items()}
        self.routes = {r["query_id"]: r["route"] for r in plan["lineage"]["requests"]}
        if (len(self.ids) != 6 or len(self.tasks) != 10 or set(self.ids) != set(self.owners.values())
                or set(self.ids) != set(self.routes) or set(self.ids) != set(plan["heads"])):
            raise ValueError("Unsupported integrated topology")
        self.status = dict.fromkeys(self.ids, PASS)
        self.agreement = self.resources = self.deadline = PASS
        self.notes = set()
        self.facts = {}
        self.observed = {}
        self.coverage = {}
        self.terminal = {}
        self.end = self.obs.get("end_ns")

    def issue(self, status, message, queries=(), *, resources=False, agreement=True):
        selected = sorted(set(queries) & self.status.keys())
        for q in selected:
            self.status[q] = _worse(self.status[q], status)
        if agreement:
            self.agreement = _worse(self.agreement, status)
        if resources:
            self.resources = _worse(self.resources, status)
        where = " ".join(selected) or ("resources" if resources else "agreement")
        self.notes.add(f"{where} {status} — {message}")

    def check(self, value, expected, q, name):
        if value is None:
            self.issue(HOLD, "absent " + name, [q])
        elif type(value) is not type(expected) or value != expected:
            self.issue(FAIL, "contradictory " + name, [q])

    def index(self, rows, kind, label):
        """Read a keyed array. Missing rows hold only their known owner."""
        keyed = {}
        inventory = self.owners if kind != "terminal" else {q:q for q in self.ids}
        if type(rows) is not list:
            self.issue(HOLD if rows is None else FAIL, label+" absent or malformed "+kind+" array", self.ids)
            return keyed
        for row in rows:
            if kind == "span":
                key = row[0] if type(row) is list and row else None
            else:
                key = _object(row).get("task_id" if kind == "work" else "query_id")
            if type(key) is not str or key not in inventory:
                owner = row[1] if type(row) is list and len(row) > 1 else _object(row).get("query_id")
                queries = [owner] if type(owner) is str and owner in self.status else []
                self.issue(FAIL, label+" unexpected or unidentifiable "+kind+" row", queries)
                continue
            q = inventory[key]
            if key in keyed:
                self.issue(FAIL, label+" duplicate "+kind+" "+key, [q])
                continue
            keyed[key] = row
        for key in inventory.keys() - keyed.keys():
            self.issue(HOLD, label+" missing "+kind+" "+key, [inventory[key]])
        return keyed

    def offers(self):
        starts = _object(self.obs.get("offers_ns"))
        outcomes = _object(self.obs.get("outcomes"))
        if not _nat(self.end):
            self.issue(HOLD if self.end is None else FAIL, "missing or invalid observation end",
                       self.ids, resources=True)
        elif self.end < self.reg["window_ns"]:
            self.issue(FAIL, "observation ends before the window", self.ids, resources=True)
        for records in (starts, outcomes):
            if set(records) - set(self.ids):
                self.issue(FAIL, "observation outside scheduled roster")
                self.deadline = FAIL
        for q in self.ids:
            arrival = self.reg["schedule"][q]
            self.check(starts.get(q), arrival, q, "observed offer")
            event = outcomes.get(q)
            if event is None:
                self.issue(HOLD, "missing terminal observation", [q])
                continue
            if type(event) is not list or len(event) != 2:
                self.issue(FAIL, "malformed terminal observation", [q])
                continue
            state, at = event
            # Every entry in this exact topology commits to an eventual delivery.
            if state != "done":
                self.issue(FAIL, "non-delivery in a delivery-only graph", [q])
            if state == "unfinished" and at is None:
                continue
            if not _nat(at) or at < arrival or (_nat(self.end) and at > self.end):
                self.issue(FAIL, "terminal outside observation", [q])
                continue
            self.terminal[q] = at

    def windows(self):
        coverage = _object(self.obs.get("coverage"))
        for worker in self.reg["workers"]:
            rows = coverage.get(worker)
            good = []
            if type(rows) is not list:
                self.issue(HOLD if rows is None else FAIL, "missing or malformed coverage "+worker,
                           resources=True)
            else:
                for row in rows:
                    if (type(row) is not list or len(row) != 2 or not all(map(_nat, row))
                            or row[0] >= row[1] or (_nat(self.end) and row[1] > self.end)):
                        self.issue(FAIL, "invalid coverage interval "+worker, resources=True)
                    else:
                        good.append(row)
            self.coverage[worker] = _join(good)
            if self.coverage[worker] != [(0, self.end)]:
                self.issue(HOLD, "unobserved worker interval "+worker, resources=True)

    def endpoint(self, key, side, name, value, label):
        q = self.owners[key]
        what = f"{key} {side} {name}"
        if value is None:
            self.issue(HOLD, label+" missing "+what, [q])
            return
        if not _nat(value) or (name == "rank" and value >= 2*len(self.tasks)):
            self.issue(FAIL, label+" invalid "+what, [q])
            return
        facts = self.facts.setdefault((key, side), {})
        if facts.setdefault(name, value) != value:
            self.issue(FAIL, "sources disagree on "+what, [q])
        if name == "ns":
            if value < self.reg["schedule"][q] or (_nat(self.end) and value > self.end):
                self.issue(FAIL, label+" task outside observed lifetime "+key, [q])
            if q in self.terminal and value > self.terminal[q]:
                self.issue(FAIL, label+" terminal before work closes "+key, [q])

    def stream(self, source, label):
        tm, led = _object(source.get("timing")), _object(source.get("lineage"))
        for d, key, expected in ((tm, "clock", self.reg["clock"]), (tm, "run", self.reg["run"]),
                                 (led, "run", self.plan["lineage"]["run"]),
                                 (led, "trial", self.plan["lineage"]["trial"])):
            if d.get(key) != expected:
                self.issue(HOLD if d.get(key) is None else FAIL, label+" missing or wrong "+key,
                           self.ids, resources=label == "observer" and d is tm)
        work = self.index(led.get("work"), "work", label)
        terms = self.index(led.get("terminals"), "terminal", label)
        spans = self.index(tm.get("spans"), "span", label)
        for q, row in terms.items():
            spec = self.plan["heads"][q]
            for field, want in (("disposition", "delivered"), ("head", spec["head"]), ("unfinished", 0),
                                ("attempts", spec["attempt"]), ("final", spec["delivery_id"])):
                self.check(row.get(field), want, q, label+" terminal "+field)
        for key, (q, phase, worker) in self.tasks.items():
            if key in work:
                row = work[key]
                spec = self.plan["heads"][q]
                for field, want in (("query_id", q), ("worker", worker), ("head", spec["head"])):
                    self.check(row.get(field), want, q, label+" work "+key+" "+field)
                attempt = spec["attempt"] if key == spec["delivery_id"] else 1
                self.check(row.get("attempt"), attempt, q, label+" work attempt "+key)
                if key == spec["delivery_id"]:
                    self.check(row.get("outcome"), "delivered", q, label+" delivering work")
                elif row.get("outcome") == "delivered":
                    self.issue(FAIL, label+" unregistered delivery "+key, [q])
                role = ("hot" if phase == "hot" else "refine" if key.startswith(q+".a1.c")
                        else "dense" if self.routes[q] == "reroute" else "join")
                self.check(row.get("role"), role, q, label+" role "+key)
                for side in ("begin", "end"):
                    self.endpoint(key, side, "rank", row.get(side), label)
            if key in spans:
                row = spans[key]
                if len(row) != 6:
                    self.issue(FAIL, label+" span shape "+key, [q])
                    continue
                if row[1:4] != [q, phase, worker]:
                    self.issue(FAIL, label+" span ownership "+key, [q])
                a, b = row[4:]
                self.endpoint(key, "begin", "ns", a, label)
                self.endpoint(key, "end", "ns", b, label)
                if _nat(a) and _nat(b) and label == "observer":
                    if not any(x <= a < b <= y for x, y in self.coverage[worker]):
                        self.issue(HOLD, "service lacks complete coverage "+key, [q], resources=True)
                    elif row[1:4] == [q, phase, worker]:
                        self.observed[key] = (worker, a, b)

    def order(self):
        # The profile has ten tasks and twenty strictly ordered endpoints.
        # Compare known pairs without compressing ranks across missing records.
        count = 2 * len(self.tasks)
        known = [item["ns"] for item in self.facts.values() if "ns" in item]
        for (key, side), item in self.facts.items():
            if "ns" not in item or "rank" not in item:
                continue
            t, rank = item["ns"], item["rank"]
            # A missing logical rank consumes a slot. A missing timestamp must
            # still have a distinct integer position inside the observed window.
            earlier = sum(x < t for x in known)
            later = sum(x > t for x in known)
            if earlier > rank or later > count-1-rank:
                self.issue(FAIL, "observed order excludes rank "+key+" "+side, [self.owners[key]])
            if t < rank or (_nat(self.end) and self.end-t < count-1-rank):
                self.issue(FAIL, "timestamp cannot fit rank "+key+" "+side, [self.owners[key]])
        for (x, a), (y, b) in combinations(sorted(self.facts.items()), 2):
            qs = [self.owners[x[0]], self.owners[y[0]]]
            signs = set()
            for field in a.keys() & b.keys():
                if a[field] == b[field]:
                    self.issue(FAIL, "tied "+field+" endpoints "+str(x)+" and "+str(y), qs)
                signs.add(a[field] < b[field])
            if len(signs) > 1:
                self.issue(FAIL, "rank and time disagree "+str(x)+" and "+str(y), qs)
            elif len(a) == len(b) == 2 and abs(a["ns"]-b["ns"]) < abs(a["rank"]-b["rank"]):
                self.issue(FAIL, "insufficient integer timestamps "+str(x)+" to "+str(y), qs)

        def before(x, y):
            a = self.facts.get(x, {})
            b = self.facts.get(y, {})
            for field in a.keys() & b.keys():
                if a[field] >= b[field]:
                    self.issue(FAIL, "causal order violated "+str(x)+" then "+str(y), [self.owners[x[0]]])
        # Service on one registered worker is exclusive, even if logical ranks
        # and times have been made mutually consistent with an overlap.
        for x,y in combinations(sorted(self.tasks), 2):
            if self.tasks[x][2] != self.tasks[y][2]:
                continue
            for field in ("rank","ns"):
                values = [self.facts.get((k, side), {}).get(field)
                          for k in (x,y) for side in ("begin","end")]
                if None not in values and max(values[0::2]) < min(values[1::2]):
                    self.issue(FAIL, "exclusive worker overlap "+x+" and "+y, [self.owners[x],self.owners[y]])
        for key, q in self.owners.items():
            before((key, "begin"), (key, "end"))
            root = q+".a1"
            if key != root:
                before((root, "end"), (key, "begin"))
            if key.startswith(root+".c"):
                before((key, "end"), (self.plan["heads"][q]["delivery_id"], "begin"))

    def meters(self, observer):
        def mark(state, reason):
            self.issue(state, reason, resources=True, agreement=False)
        if (self.reg.get("meter_scope") != SIMULATOR or self.obs.get("meter_scope") != SIMULATOR
                or not _nat(self.end) or self.obs.get("meter_window_ns") != [0, self.end]
                or not all(map(_nat, self.obs["meter_window_ns"]))):
            mark(HOLD, "full synthetic observation scope unavailable")
            return
        # Count one application read per matched 4 x 64 signed-int16 input.
        # No inference about physical reads or resident set size follows.
        captures = _object(observer.get("heads"))
        lower = 0
        for q in self.ids:
            s = self.plan["heads"][q]
            c = _object(_object(captures.get(q)).get("capture"))
            h = s.get("input_sha256")
            # Capture must describe the same run, delivery and input. Canonical
            # JSON distinguishes booleans from integers in embedded fields.
            bound = {k: c.get(k) for k in s}
            same = set(s) <= c.keys() and json.dumps(bound, sort_keys=True) == json.dumps(s, sort_keys=True)
            if (s.get("shape") == [4,64] and s.get("input_format") == "i16le Q8 row-major"
                    and type(h) is str and len(h) == 64 and same):
                lower += 512
            else:
                mark(HOLD, "incomplete input-read witness "+q)
        if len(self.observed) != len(self.tasks):
            mark(HOLD, "incomplete observed CPU activity")
        cpu = 0
        for worker in self.reg["workers"]:
            intervals = [(a,b) for w,a,b in self.observed.values() if w == worker]
            busy = sum(b-a for a,b in _join(intervals))
            if busy != sum(b-a for a,b in intervals):
                mark(FAIL, "overlap on exclusive worker "+worker)
            cpu += busy
        meters = _object(self.obs.get("meters"))
        for field, minimum in (("app_read_bytes", lower), ("cpu_ns", cpu)):
            value = meters.get(field)
            if value is None:
                mark(HOLD, "absent "+field)
            elif not _nat(value) or value < minimum:
                mark(FAIL, f"{field} below observed minimum {minimum} or invalid")

    def result(self):
        return dict(agreement=self.agreement, resources=self.resources,
                    deadline=_worse(self.deadline, *self.status.values()),
                    reasons=sorted(self.notes), per_query=self.status)


def evaluate(plan, observer, producer):
    """Join already registered records. Never use this as the sole evidence gate."""
    try:
        observer, producer = _object(observer), _object(producer)
        review = _Review(plan, observer)
        review.offers()
        review.windows()
        review.stream(observer, "observer")
        review.stream(producer, "producer")
        review.order()
        review.meters(observer)
        return review.result()
    except (KeyError, AttributeError, TypeError, ValueError, IndexError, RecursionError):
        state = HOLD if plan is None else FAIL
        return dict(agreement=state, deadline=state, resources=state, per_query={},
                    reasons=["Registered topology missing or malformed"])


def tests():
    """Small deterministic cross-stream controls with explicit expectations."""
    from copy import deepcopy
    from hashlib import sha256
    import lineage
    import timing

    base = [dict(lineage=lg, timing=tm, heads={})
            for lg, tm in zip(lineage.example(), timing.example(), strict=True)]
    p, o, _ = base
    for q in p["timing"]["schedule"]:
        attempt = 2 if q in ("q1", "q2") else 1
        spec = dict(query_id=q, head=0, attempt=attempt, delivery_id=q+".a"+str(attempt),
                    shape=[4,64], input_format="i16le Q8 row-major",
                    input_sha256=sha256(q.encode()*256).hexdigest())
        p["heads"][q] = spec
        o["heads"][q] = dict(capture=dict(spec))
    rows = []

    def test(name, sample, ag=PASS, deadline=PASS, resources=PASS, failed=(), held=()):
        qs = dict.fromkeys(p["heads"], PASS)
        qs.update(dict.fromkeys(held, HOLD))
        qs.update(dict.fromkeys(failed, FAIL))
        expected = dict(agreement=ag, deadline=deadline, resources=resources, per_query=qs)
        review = evaluate(*sample)
        actual = {k:review[k] for k in expected}
        rows.append(dict(id="link."+name, expected=expected, actual=actual, reasons=review["reasons"],
                         **{"pass":actual == expected}))

    def case():
        return deepcopy(base)

    test("clean", base)
    p1,o1,r1 = case()
    for d in (o1,r1):
        d["timing"]["spans"].reverse()
        d["lineage"]["terminals"].reverse()
        d["lineage"]["work"].reverse()
    test("permuted", (p1,o1,r1))
    for state,t in (("done",1000),("dropped",210000),("unfinished",None)):
        c = case()
        c[1]["timing"]["outcomes"]["q0"] = [state,t]
        test("contradictory_"+state,c,FAIL,FAIL,failed=["q0"])
        del c[1]["timing"]["phase_counts"]["cold"]
        test("zero_absent_and_"+state,c,FAIL,FAIL,failed=["q0"])
    c = case()
    del c[1]["timing"]["outcomes"]["q0"]
    test("missing_outcome",c,HOLD,HOLD,held=["q0"])
    c[1]["timing"]["outcomes"]["q1"] = ["done",800000]
    test("absent_and_impossible",c,FAIL,FAIL,failed=["q1"],held=["q0"])
    c = case()
    del c[1]["timing"]["offers_ns"]["q2"]
    test("offer_missing",c,HOLD,HOLD,held=["q2"])
    c[1]["timing"]["offers_ns"]["q2"] = 720000
    test("wrong_offer",c,FAIL,FAIL,failed=["q2"])
    c = case()
    c[1]["timing"]["outcomes"]["q2"] = ["done",870000]
    test("delivery_at_close",c)
    c[1]["timing"]["outcomes"]["q2"] = ["done",869999]
    test("one_ns_early",c,FAIL,FAIL,failed=["q2"])
    c = case()
    c[2]["lineage"]["terminals"].pop(0)
    test("missing_terminal",c,HOLD,HOLD,held=["q5"])
    c = case()
    c[1]["lineage"]["terminals"][2]["final"] = "q2.a1"
    test("wrong_final",c,FAIL,FAIL,failed=["q2"])
    c = case()
    del c[1]["lineage"]["work"][0]
    test("missing_task_keep_other_ranks",c,HOLD,HOLD,held=["q0"])
    c[1]["lineage"]["terminals"][2]["attempts"] = 1
    test("wrong_attempt_partial",c,FAIL,FAIL,failed=["q2"],held=["q0"])
    c = case()
    c[2]["timing"]["spans"].pop(3)
    test("partial_producer",c,HOLD,HOLD,held=["q3"])
    c = case()
    c[1]["timing"]["spans"].pop(4)
    test("partial_observer",c,HOLD,HOLD,HOLD,held=["q4"])
    c[1]["timing"]["meters"]["cpu_ns"] = 0
    test("cpu_floor_partial",c,HOLD,HOLD,FAIL,held=["q4"])
    c = case()
    c[1]["timing"]["spans"].append(deepcopy(c[1]["timing"]["spans"][0]))
    test("duplicate_activity",c,FAIL,FAIL,failed=["q0"])
    c = case()
    for doc in c[1:]:
        doc["timing"]["spans"][7][4] = 440000
    test("rank_inversion_unreconciled_cpu",c,FAIL,FAIL,FAIL,failed=["q1"])
    c[1]["timing"]["meters"]["cpu_ns"] += 20000
    test("rank_inversion",c,FAIL,FAIL,failed=["q1"])
    c = case()
    for doc in c[1:]:
        doc["timing"]["spans"][7][4] = 450000
    test("coincident_events_unreconciled_cpu",c,FAIL,FAIL,FAIL,failed=["q1"])
    c[1]["timing"]["meters"]["cpu_ns"] += 10000
    test("coincident_events",c,FAIL,FAIL,failed=["q1"])
    c = case()
    for doc in c[1:]:
        doc["timing"]["spans"][7][4] = 410000
        doc["lineage"]["work"] = [row for row in doc["lineage"]["work"]
                                  if row["task_id"] != "q1.a1.c1"]
    test("child_before_decline_missing_rank_unreconciled_cpu",c,FAIL,FAIL,FAIL,failed=["q1"])
    c[1]["timing"]["meters"]["cpu_ns"] += 50000
    test("child_before_decline_missing_rank",c,FAIL,FAIL,failed=["q1"])
    c = case()
    c[1]["timing"]["coverage"]["cpu0"] = [[0,99000],[99001,3000000]]
    test("service_coverage_hole",c,HOLD,HOLD,HOLD,held=["q0"])
    c[1]["timing"]["coverage"]["cpu0"] = [[0,1000],[1001,3000000]]
    test("idle_coverage_hole",c,HOLD,PASS,HOLD)
    c[1]["timing"]["coverage"]["cpu0"] = [[50000,3000000],[0,50000]]
    test("contiguous_reordered_coverage",c)
    c = case()
    c[1]["timing"]["meters"]["app_read_bytes"] = 3071
    test("missing_one_input_byte",c,resources=FAIL)
    del c[1]["heads"]["q0"]
    test("incomplete_input_witness",c,resources=HOLD)
    c[1]["timing"]["meters"]["app_read_bytes"] = 2559
    test("five_witnesses_below_minimum",c,resources=FAIL)
    c[1]["timing"]["meter_window_ns"] = [1,3000000]
    test("partial_meter_window",c,resources=HOLD)
    c = case()
    c[1]["timing"]["meters"]["app_read_bytes"] = 4096
    test("excess_read_not_cap",c)
    c = case()
    c[1]["timing"]["meters"]["app_read_bytes"] = 0
    c[1]["timing"]["meter_scope"] = "other"
    test("unmatched_scope",c,resources=HOLD)
    c = case()
    c[1]["timing"]["meters"]["cpu_ns"] -= 1
    test("one_ns_cpu_deficit",c,resources=FAIL)
    c = case()
    for doc in c[1:]:
        doc["timing"]["spans"][7][4] = 440000
        doc["lineage"]["work"] = [row for row in doc["lineage"]["work"]
                                  if row["task_id"] != "q1.a1.c1"]
    c[1]["timing"]["meters"]["cpu_ns"] += 20000
    test("partial_ranks_impossible",c,FAIL,FAIL,failed=["q1"])
    c = case()
    for doc in c[1:]:
        doc["timing"]["spans"][7][5] = 460001
        doc["timing"]["spans"].pop(2)
    test("insufficient_integer_slots",c,FAIL,FAIL,HOLD,failed=["q1"],held=["q2"])
    c = case()
    c[1]["lineage"]["terminals"][0]["unfinished"] = 1
    test("delivery_also_unfinished",c,FAIL,FAIL,failed=["q0"])
    c = case()
    c[1]["heads"]["q2"]["capture"]["attempt"] = 1
    test("unmatched_read_witness",c,resources=HOLD)
    c = case()
    c[1]["lineage"]["work"][2]["attempt"] = 2
    test("wrong_initial_attempt",c,FAIL,FAIL,failed=["q2"])
    c = case()
    c[2]["timing"]["clock"] += "-wrong"
    test("different_producer_clock",c,FAIL,FAIL,failed=p["heads"])
    c = case()
    c[1]["timing"]["clock"] += "-wrong"
    test("different_observer_clock",c,FAIL,FAIL,FAIL,failed=p["heads"])
    c = case()
    del c[1]["timing"]
    test("absent_observer_timing",c,HOLD,HOLD,HOLD,held=p["heads"])
    c = case()
    c[2]["timing"]["spans"][3][5] -= 1
    test("one_ns_contradiction",c,FAIL,FAIL,failed=["q3"])
    c = case()
    c[1]["lineage"]["work"][0]["begin"] = False
    test("boolean_rank",c,FAIL,FAIL,failed=["q0"])
    c = case()
    c[2]["timing"]["spans"][3][0] = "not-a-scheduled-task"
    test("wrong_task_same_query",c,FAIL,FAIL,failed=["q3"])
    c = case()
    del c[2]["lineage"]["terminals"]
    c[1]["timing"]["outcomes"]["q1"] = ["done",710000]
    test("missing_stream_other_stream_conflict",c,FAIL,FAIL,failed=["q1"],
         held=[q for q in p["heads"] if q != "q1"])
    return rows
