"""Lantern 1.1 • closed, registered synthetic work graphs.

No I/O, clocks, arithmetic acceptance or claims about historical authenticity.
See LINEAGE.md for the boundary between a receipt and a fact about execution.
"""
from collections import Counter, defaultdict
from copy import deepcopy
import json
import re

SCHEMA = "lantern/lineage/1.1"
META = {"schema", "run", "trial"}
ROOT = {"direct": ("delivered",), "refine": ("declined",),
        "reroute": ("interrupted", "failed", "abandoned")}
REASON = {"delivered": "output_recorded", "refined": "slice_complete",
          "declined": "gate_declined", "interrupted": "process_interruption",
          "failed": "read_failure", "abandoned": "budget_cancelled"}
CLOSED = ("failed", "interrupted", "abandoned", "declined")
ACTUAL = {"begin", "end", "actual_units", "outcome", "reason"}


class Invalid(ValueError):
    """Invalid registered graph or execution evidence."""


def _need(condition, message):
    if not condition:
        raise Invalid(message)


def _uint(x):
    return type(x) is int and 0 <= x < 2**63


def _identifier(x):
    return type(x) is str and bool(re.fullmatch(r"[A-Za-z0-9_-]{1,128}", x))


def _fields(obj, names, label):
    _need(type(obj) is dict and set(obj) == names, label + ": missing or extra fields")


def _same(a, b):
    # Do not let Python's 0 == False, 1 == 1.0 admit untyped counters or IDs.
    def canon(x):
        return json.dumps(x, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return canon(a) == canon(b)


def _index(rows, field):
    _need(type(rows) is list, field + ": expected array")
    out = {}
    for row in rows:
        k = row.get(field) if type(row) is dict else None
        _need(type(k) is str and k, "missing or invalid " + field)
        _need(k not in out, f"duplicate {field} {k}")
        out[k] = row
    return out


def _compile(plan):
    """Expand a small preregistered refinement rule without reading actuals."""
    _fields(plan, META | {"requests"}, "plan")
    _need(plan["schema"] == SCHEMA and all(_identifier(plan[k]) for k in ("run", "trial")),
          "invalid plan identity")
    queries = _index(plan["requests"], "query_id")
    _need(queries, "no registered work")
    tasks, allowed = {}, {}
    for q, r in queries.items():
        _fields(r, {"query_id", "head", "units", "hot_worker", "route", "retry_worker",
                    "cuts", "child_workers"}, q)
        n, route, hot, retry = r["units"], r["route"], r["hot_worker"], r["retry_worker"]
        cuts, workers = r["cuts"], r["child_workers"]
        _need(_identifier(q) and _uint(r["head"]) and _uint(n) and n > 0, q + ": key or extent")
        _need(_identifier(route) and route in ROOT and _identifier(hot), q + ": route or worker")
        if route == "direct":
            _need(retry is None, q + ": unexpected retry")
        else:
            _need(_identifier(retry), q + ": missing retry worker")
            _need(route != "reroute" or retry != hot, q + ": reroute must change worker")
        if route == "refine":
            _need(type(cuts) is list and type(workers) is list and len(workers) >= 2
                  and len(cuts) == len(workers) + 1 and all(map(_identifier, workers))
                  and all(map(_uint, cuts)) and cuts[0] == 0 and cuts[-1] == n
                  and all(a < b for a, b in zip(cuts, cuts[1:])), q + ": invalid partition")
        else:
            _need(cuts == [] and workers == [], q + ": unexpected children")

        root = q + ".a1"

        def add(tid, attempt, role, worker, lo, hi, requires, outcomes, child=None):
            tasks[tid] = dict(task_id=tid, query_id=q, head=r["head"], attempt=attempt,
                              parent_id=None if tid == root else root, child=child,
                              role=role, worker=worker, lo=lo, hi=hi, requires=requires)
            allowed[tid] = outcomes

        add(root, 1, "hot", hot, 0, n, [], ROOT[route])
        if route == "refine":
            children = [root + f".c{i}" for i in range(len(workers))]
            for i, tid in enumerate(children):
                add(tid, 1, "refine", workers[i], cuts[i], cuts[i+1], [root], ("refined",), i)
            add(q + ".a2", 2, "join", retry, 0, len(workers), children, ("delivered",))
        elif route == "reroute":
            add(q + ".a2", 2, "dense", retry, 0, n, [root], ("delivered",))
    return queries, tasks, allowed


def _index_actual(record):
    _fields(record, META | {"work", "terminals", "failed_queries"}, "ledger")
    return dict(record, work=_index(record["work"], "task_id"),
                terminals=_index(record["terminals"], "query_id"))


def _inventory(actual, expected, label):
    missing = sorted(expected.keys() - actual.keys())
    extra = sorted(actual.keys() - expected.keys())
    _need(not (missing or extra), f"{label}: missing={missing}, extra={extra}")


def _verify(plan, graph, record):
    queries, jobs, allowed = graph
    work, terminals = record["work"], record["terminals"]
    _need(all(plan[k] == record[k] for k in META), "wrong schema, run or trial")
    _inventory(work, jobs, "work")
    _inventory(terminals, queries, "terminals")
    counts, workers = defaultdict(Counter), defaultdict(list)
    finals, children = {}, dict.fromkeys(queries, 0)
    for tid, expected in jobs.items():
        x = work[tid]
        _fields(x, set(expected) | ACTUAL, tid)
        _need(_same({k: x[k] for k in expected}, expected), tid + ": differs from schedule")
        q, status, done = x["query_id"], x["outcome"], x["actual_units"]
        _need(status in allowed[tid] and x["reason"] == REASON[status],
              tid + ": unjustified disposition")
        size = expected["hi"] - expected["lo"]
        _need(_uint(done) and done <= size, tid + ": invalid actual work")
        if status in ("interrupted", "abandoned"):
            _need(done < size, tid + ": partial work required")
        elif status != "failed":
            _need(done == size, tid + ": incomplete extent")
        _need(_uint(x["begin"]) and _uint(x["end"]) and x["begin"] < x["end"],
              tid + ": invalid causal interval")
        # _compile emits parents and dependencies before dependents.
        for dep in x["requires"]:
            _need(work[dep]["end"] <= x["begin"], tid + ": dependency still active " + dep)
        workers[x["worker"]].append((x["begin"], x["end"], tid))
        counts[q][status] += 1
        if status == "delivered":
            _need(q not in finals, q + ": duplicate delivery")
            finals[q] = tid
        if x["role"] == "refine":
            children[q] += 1

    for worker, spans in workers.items():
        spans.sort()
        for a, b in zip(spans, spans[1:]):
            _need(a[1] <= b[0], f"{worker}: overlapping tasks {a[2]}, {b[2]}")

    _inventory(finals, queries, "deliveries")
    attempts = {q: work[tid]["attempt"] for q, tid in finals.items()}
    for q, r in queries.items():
        terminal = dict(query_id=q, head=r["head"], disposition="delivered", final=finals[q],
                        attempts=attempts[q], children=children[q], unfinished=0,
                        **{k: counts[q][k] for k in CLOSED})
        _need(_same(terminals[q], terminal), q + ": terminal or explicit counts disagree")
    _need(_uint(record["failed_queries"]) and record["failed_queries"] == 0,
          "failed_queries must reconcile with all deliveries")
    return dict(registered=len(jobs), observed=len(work), query_count=len(queries),
                delivered_attempts=attempts, delivery_ids=finals, child_counts=children,
                fallback_ids=sorted(q for q, a in attempts.items() if a > 1),
                closed_attempts={k: sum(c[k] for c in counts.values()) for k in CLOSED},
                failed_queries=record["failed_queries"],
                completion_order=sorted(work, key=lambda t: (work[t]["end"], t)))


def evaluate(plan, observer, producer):
    """Return independent lineage and exact observer agreement decisions.

    A missing whole stream is a HOLD. Contradictions in available evidence
    remain failures. Agreement never establishes a missing schedule.
    """
    graph, reasons, indexed, metrics = None, {}, {}, {}
    errors = (ValueError, TypeError, RecursionError)
    if plan is None:
        reasons["plan"] = "absent"
    else:
        try:
            graph = _compile(plan)
        except errors as e:
            reasons["plan"] = str(e)
    invalid = plan is not None and graph is None
    for name, record in (("observer", observer), ("producer", producer)):
        if record is None:
            reasons[name] = "absent"
            continue
        try:
            indexed[name] = _index_actual(record)
            if graph is not None:
                result = _verify(plan, graph, indexed[name])
                if name == "observer":
                    metrics = result
        except errors as e:
            invalid = True
            reasons[name] = str(e)
    lineage = "FAIL" if invalid else ("HOLD" if reasons else "PASS")
    agreement = "HOLD"
    if observer is not None and producer is not None:
        try:
            if len(indexed) != 2 or not _same(indexed["observer"], indexed["producer"]):
                agreement = "FAIL"
                reasons["agreement"] = "non-unique inventory or different keyed transcripts"
            elif lineage == "PASS":
                agreement = "PASS"
            else:
                reasons["agreement"] = "matching transcripts lack valid registered scope"
        except errors as e:
            agreement = "FAIL"
            reasons["agreement"] = str(e)
    return dict(lineage=lineage, agreement=agreement, reasons=reasons, metrics=metrics)


def example():
    """Synthetic hand-entered histories, deliberately independent of _compile."""
    meta = dict(schema=SCHEMA, run="run-A", trial="trial-1")
    requests = []
    for i in range(6):
        route = {1: "refine", 2: "reroute"}.get(i, "direct")
        requests.append(dict(query_id=f"q{i}", head=0, hot_worker="cpu0", units=8, route=route,
                             retry_worker={1: "cpu1", 2: "cpu2"}.get(i),
                             cuts=[0, 4, 8] if i == 1 else [],
                             child_workers=["cpu1", "cpu2"] if i == 1 else []))
    plan = dict(meta, requests=requests)

    def task(tid, role, worker, lo, hi, begin, end, status, reason, *,
             parent=None, child=None, deps=(), attempt=1, actual=None):
        return dict(task_id=tid, query_id=tid.split(".")[0], head=0, parent_id=parent,
                    child=child, attempt=attempt, role=role, worker=worker, lo=lo, hi=hi,
                    begin=begin, end=end, outcome=status, reason=reason, requires=list(deps),
                    actual_units=hi - lo if actual is None else actual)

    work = [
        task("q0.a1", "hot", "cpu0", 0, 8, 0, 1, "delivered", "output_recorded"),
        task("q1.a1", "hot", "cpu0", 0, 8, 2, 3, "declined", "gate_declined"),
        task("q2.a1", "hot", "cpu0", 0, 8, 6, 7, "interrupted", "process_interruption", actual=2),
        task("q1.a1.c1", "refine", "cpu2", 4, 8, 5, 8, "refined", "slice_complete",
             parent="q1.a1", child=1, deps=["q1.a1"]),
        task("q1.a1.c0", "refine", "cpu1", 0, 4, 4, 9, "refined", "slice_complete",
             parent="q1.a1", child=0, deps=["q1.a1"]),
        task("q2.a2", "dense", "cpu2", 0, 8, 11, 12, "delivered", "output_recorded",
             parent="q2.a1", deps=["q2.a1"], attempt=2),
        task("q1.a2", "join", "cpu1", 0, 2, 10, 13, "delivered", "output_recorded",
             parent="q1.a1", deps=["q1.a1.c0", "q1.a1.c1"], attempt=2),
        task("q3.a1", "hot", "cpu0", 0, 8, 14, 15, "delivered", "output_recorded"),
        task("q4.a1", "hot", "cpu0", 0, 8, 16, 17, "delivered", "output_recorded"),
        task("q5.a1", "hot", "cpu0", 0, 8, 18, 19, "delivered", "output_recorded"),
    ]
    terminals = []
    for i in range(6):
        a = 2 if i in (1, 2) else 1
        terminals.append(dict(query_id=f"q{i}", head=0, disposition="delivered", final=f"q{i}.a{a}",
                              attempts=a, children=2 if i == 1 else 0, unfinished=0,
                              failed=0, interrupted=int(i == 2), abandoned=0, declined=int(i == 1)))
    observer = dict(meta, work=work, terminals=terminals, failed_queries=0)
    producer = deepcopy(observer)
    producer["work"].reverse()
    producer["terminals"].reverse()
    return plan, observer, producer


def tests():
    """Control receipts preserve both decisions, including any surprises."""
    results = []

    def case(label, data, line="FAIL", agree="FAIL"):
        result = evaluate(*data)
        expected = dict(lineage=line, agreement=agree)
        observed = {k: result[k] for k in expected}
        results.append({"case": label, "expected": expected, "observed": observed,
                        "pass": observed == expected, "reasons": result["reasons"]})

    def row(record, tid):
        return _index(record["work"], "task_id")[tid]

    def terminal(record, q):
        return _index(record["terminals"], "query_id")[q]

    case("concurrent children and retries end out of order, logs reversed", example(), "PASS", "PASS")
    for status, why in (("failed", "read_failure"), ("abandoned", "budget_cancelled")):
        p, o, e = example()
        for s in (o, e):
            row(s, "q2.a1").update(outcome=status, reason=why)
            terminal(s, "q2").update(interrupted=0, **{status: 1})
        case(status + " first attempt retained, reroute succeeds", (p, o, e), "PASS", "PASS")

    # A different valid partition and worker placement forces real schedule expansion.
    p, o, e = example()
    p["requests"][1].update(cuts=[0, 4, 6, 8], child_workers=["cpu1", "cpu2", "cpu3"])
    for s in (o, e):
        row(s, "q1.a1.c1").update(hi=6, actual_units=2)
        third = dict(row(s, "q1.a1.c1"), task_id="q1.a1.c2", child=2, lo=6, hi=8, worker="cpu3")
        s["work"].append(third)
        row(s, "q1.a2").update(hi=3, actual_units=3)
        row(s, "q1.a2")["requires"].append("q1.a1.c2")
        terminal(s, "q1").update(children=3)
    case("three-way refinement with concurrent equal end markers", (p, o, e), "PASS", "PASS")

    for name, tid, changes in (
        ("wrong parent despite counts", "q1.a1.c1", dict(parent_id="q2.a1")),
        ("duplicate child ordinal", "q1.a1.c1", dict(child=0)),
        ("partial partition presented as whole", "q1.a1.c1", dict(lo=5, actual_units=3)),
        ("overlap despite two distinct children", "q1.a1.c1", dict(lo=3, actual_units=5)),
        ("join omits a dependency", "q1.a2", dict(requires=["q1.a1.c1"])),
        ("join starts before child closes", "q1.a2", dict(begin=7)),
        ("closed child missing actual work", "q1.a1.c0", dict(actual_units=3)),
        ("unregistered reroute worker", "q2.a2", dict(worker="cpu0")),
        ("retry reuses attempt one", "q2.a2", dict(attempt=1)),
        ("skipped retry attempt", "q2.a2", dict(attempt=3)),
        ("wrong head", "q2.a2", dict(head=1)),
        ("inventory has unfinished task", "q2.a2", dict(outcome="running")),
        ("retry reports abandoned with fabricated delivery", "q2.a2",
         dict(outcome="abandoned", reason="budget_cancelled", actual_units=0)),
        ("interruption erased", "q2.a1", dict(outcome="delivered", reason="output_recorded")),
        ("interrupted attempt carries no reason", "q2.a1", dict(reason="")),
        ("interruption exceeds extent", "q2.a1", dict(actual_units=9)),
        ("floating point integer substitution", "q0.a1", dict(actual_units=8.0)),
        ("boolean child ordinal", "q1.a1.c0", dict(child=False)),
        ("worker activity overlaps", "q4.a1", dict(begin=14)),
    ):
        p, o, e = example()
        row(e, tid).update(changes)
        case(name, (p, o, e))

    for label, tid in (("missing child", "q1.a1.c1"), ("missing retry", "q2.a2"),
                       ("hidden interrupted first attempt", "q2.a1")):
        p, o, e = example()
        e["work"].remove(row(e, tid))
        case(label, (p, o, e))

    p, o, e = example()
    e["work"].remove(row(e, "q1.a1.c0"))
    e["work"].append(deepcopy(row(e, "q1.a1.c1")))
    case("drop and duplicate child at unchanged aggregate count", (p, o, e))
    p, o, e = example()
    e["work"].append(dict(row(e, "q2.a2"), task_id="q2.a3", attempt=3))
    case("unregistered extra work", (p, o, e))
    p, o, e = example()
    e["terminals"].append(deepcopy(terminal(e, "q1")))
    case("duplicate terminal", (p, o, e))
    p, o, e = example()
    e["terminals"].remove(terminal(e, "q3"))
    case("missing all-zero terminal record", (p, o, e))
    p, o, e = example()
    del terminal(e, "q3")["failed"]
    case("missing explicit query zero", (p, o, e))
    p, o, e = example()
    del e["failed_queries"]
    case("missing explicit run zero", (p, o, e))
    p, o, e = example()
    terminal(e, "q3")["failed"] = False
    case("boolean as terminal zero", (p, o, e))
    p, o, e = example()
    terminal(e, "q1")["final"] = "q2.a2"
    case("cross-query delivery", (p, o, e))
    p, o, e = example()
    o["trial"] = "wrong"
    case("observer trial mismatch", (p, o, e))
    p, o, e = example()
    row(e, "q2.a1")["actual_units"] = 3
    case("both transcripts plausible yet disagree on abandoned work", (p, o, e), "PASS", "FAIL")
    p, o, e = example()
    for stream in (o, e):
        stream["work"].remove(row(stream, "q1.a1.c1"))
    case("coincident omissions violate prior schedule", (p, o, e), "FAIL", "HOLD")
    p, o, e = example()
    p["requests"][1]["cuts"] = [0, 4, 4]
    case("invalid preregistered coverage", (p, o, e), "FAIL", "HOLD")
    p, o, e = example()
    p["requests"].append(deepcopy(p["requests"][0]))
    case("duplicate registered query", (p, o, e), "FAIL", "HOLD")

    p, o, e = example()
    case("no observer", (p, None, e), "HOLD", "HOLD")
    case("no registration", (None, o, e), "HOLD", "HOLD")
    case("no producer", (p, o, None), "HOLD", "HOLD")
    e["work"].pop()
    case("contradiction survives missing observer", (p, None, e), "FAIL", "HOLD")
    return results


if __name__ == "__main__":
    receipt = tests()
    print(json.dumps(receipt, sort_keys=True, indent=2))
    raise SystemExit(0 if all(r["pass"] for r in receipt) else 1)
