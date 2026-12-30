"""Evidence Engine v2.1 — 6 Formal Fault Detectors, Unfalsifiability Gate & Evidence.core.

Zero external dependencies (Python stdlib only).
100% backwards-compatible with Astra's Evidence Engine v2.0 (`evaluate_v2_0`), plus
exact operational realization of all 6 formal faults from Cyphrme/factoring-trust:
  1. `circularPart`      — dependency cycles (Tarjan SCC + self-loops)
  2. `shadowed`          — global contradictory evidence across joined closures (`shadowed_join`)
  3. `equivocal`         — global nominal-ID collision with distinct payloads
                           (`collision_not_union_closed`, preserving `alternative_not_fault`)
  4. `unentailedPart`    — scope inflation, missing required external vouch, or live `sorryAx`
  5. `inflatedPart`      — snapshot-anchored multiplicity inflation (`inflated_anti`)
  6. `accommodatedPart`  — permanent non-independent corroboration over intersecting `builtFrom`
                           lineage (`accommodated_mono`)
Plus:
  - `sealedB`            — unfalsifiability gate (`Evidence/Sealed.lean`)
  - `owedCount`          — monotone unresolved obligation & fault counter (`Evidence/Core.lean`)
  - `Evidence.core`      — unique greatest fault-free root subset & surgical claim salvage!
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def need(ok: bool, msg: str) -> None:
    if not ok:
        raise ValueError(msg)


def strict(raw: bytes | str) -> Any:
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        d = dict(pairs)
        need(len(d) == len(pairs), "duplicate field")
        return d

    def illegal(tok: str) -> Any:
        raise ValueError(f"non-finite JSON: {tok}")

    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=illegal)


def pack(x: Any) -> str:
    return json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def dump(x: Any) -> str:
    return json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2)


def _order(s: frozenset[str]) -> tuple[int, list[str]]:
    return len(s), sorted(s)


def minimal(sets: Any) -> list[frozenset[str]]:
    out: list[frozenset[str]] = []
    for s in sorted(set(sets), key=_order):
        if not any(y <= s for y in out):
            out.append(s)
    return out


def cuts(routes: list[frozenset[str]]) -> list[frozenset[str]]:
    out = [frozenset()]
    for route in routes:
        out = minimal(a | {b} for a in out for b in route)
    return out


def members(sets: list[frozenset[str]]) -> list[list[str]]:
    return [sorted(s) for s in sets]


# ============================================================================
# 100% Exact v2.0 Compatibility Layer (matches Astra's engine.py byte-for-byte)
# ============================================================================

def validate_bindings(
    node: dict[str, Any],
    base: Path,
    cache: dict[str, tuple[str, Any]],
    bindings: dict[str, str],
) -> None:
    k = node["id"]
    need(bool(node.get("bind")), f"unbound observation {k}")
    for b in node["bind"]:
        name = b["file"]
        p = (base / name).resolve()
        need(
            p.is_relative_to(base.resolve()) and name == p.relative_to(base.resolve()).as_posix(),
            f"source path {name}",
        )
        if name not in cache:
            blob = p.read_bytes()
            cache[name] = (sha(blob), strict(blob))
        h, v = cache[name]
        need(h == b["sha256"], f"source changed {name}")
        for step in b["path"]:
            if type(v) is list:
                need(type(step) is int and 0 <= step < len(v), "array index")
            else:
                need(type(v) is dict and type(step) is str, "field type")
            v = v[step]
        need(pack(v) == pack(b["value"]), f"evidence mismatch {k}")
        bindings[name] = h


def evaluate_v2_0(doc: dict[str, Any], base: Path, withdraw: tuple[str, ...] | list[str] = ()) -> dict[str, Any]:
    """Exact Astra v2.0 evaluator (reproduces Astra's baseline.json byte-for-byte)."""
    need(set(doc) == {"version", "nodes"} and doc["version"] == "2.0", "schema")
    nodes: dict[str, dict[str, Any]] = {}
    bindings: dict[str, str] = {}
    cache: dict[str, tuple[str, Any]] = {}
    for n in doc["nodes"]:
        k, t = n["id"], n["kind"]
        need(bool(re.fullmatch(r"[a-z][a-z0-9_.-]*", k)) and k not in nodes, "duplicate or bad ID " + k)
        need(t in ("observed", "premise", "missing", "conflict", "claim"), "bad kind")
        need(all(isinstance(n[v], str) and n[v].strip() for v in ("title", "area", "detail")), "empty text")
        keys = {"id", "kind", "title", "area", "detail"}
        if t in ("observed", "conflict"):
            keys.add("bind")
            validate_bindings(n, base, cache, bindings)
        if t == "claim":
            keys |= {"routes", "scope"}
            need(n["scope"] in ("record", "recheck", "interpretation", "stronger"), "scope")
            need(type(n["routes"]) is list and bool(n["routes"]), "empty alternatives")
            for r in n["routes"]:
                need(type(r) is list and bool(r) and len(set(r)) == len(r) and all(type(z) is str for z in r), "bad route")
        need(set(n) == keys, "schema mismatch " + k)
        nodes[k] = n
    need(any(n["kind"] == "claim" for n in nodes.values()), "no claims")

    path: set[str] = set()
    memo: dict[str, list[frozenset[str]]] = {}

    def visit(k: str) -> list[frozenset[str]]:
        need(k in nodes, "missing reference " + k)
        need(k not in path, "cycle at " + k)
        if k in memo:
            return memo[k]
        n = nodes[k]
        if n["kind"] != "claim":
            return [frozenset([k])]
        path.add(k)
        total: list[frozenset[str]] = []
        for route in n["routes"]:
            way = [frozenset()]
            for sub in route:
                opts = visit(sub)
                way = minimal(a | b for a in way for b in opts)
            total.extend(way)
        memo[k] = minimal(total)
        path.remove(k)
        return memo[k]

    for k in nodes:
        visit(k)

    roots = set(nodes) - set(memo)
    lost = set(withdraw)
    need(lost <= roots, "can only withdraw named leaves")
    active = {k for k in roots if nodes[k]["kind"] in ("premise", "observed")} - lost
    conflict = {k for k in roots if nodes[k]["kind"] == "conflict"} - lost
    results: dict[str, Any] = {}
    uses: dict[str, list[str]] = {}
    for k, options in memo.items():
        valid = [a for a in options if a <= active]
        possible = [a for a in options if not a & conflict]
        exhausted = [a - active for a in possible]
        if valid:
            status = "CHECKED" if any(all(nodes[m]["kind"] == "observed" for m in a) for a in valid) else "CONDITIONAL"
        else:
            status = "BLOCKED" if not possible else "OPEN"
        blocks = cuts(valid) if valid else []
        common = [next(iter(x)) for x in blocks if len(x) == 1]
        results[k] = dict(
            status=status,
            available_routes=members(valid),
            minimal_routes=members(options),
            essential=common,
            minimal_cuts=members(blocks),
            needed=members(minimal(exhausted)) if not valid else [],
            conflicts=sorted(set.union(set(), *(set(a & conflict) for a in options))),
        )
        for x in common:
            uses.setdefault(x, []).append(k)
    return dict(
        version=doc["version"],
        model_sha256=sha(pack(doc).encode()),
        withdrawn=sorted(lost),
        bindings=bindings,
        status_counts=dict(Counter(v["status"] for v in results.values())),
        impact={x: sorted(uses.get(x, [])) for x in sorted(active)},
        claims=results,
    )


# ============================================================================
# Evidence Engine v2.1: 6 Formal Faults + sealedB + owedCount + Evidence.core
# ============================================================================

def _find_cycles_tarjan(nodes: dict[str, dict[str, Any]]) -> set[str]:
    """Tarjan SCC to find EVERY node participating in any dependency cycle (including self-loops)."""
    index = 0
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    cyclic: set[str] = set()

    adj: dict[str, list[str]] = {}
    for k, n in nodes.items():
        deps: list[str] = []
        if n["kind"] == "claim":
            for r in n.get("routes", []):
                deps.extend(r)
        deps.extend(n.get("sources", []))
        adj[k] = [d for d in deps if d in nodes]

    def strongconnect(v: str) -> None:
        nonlocal index
        indices[v] = index
        lowlink[v] = index
        index += 1
        stack.append(v)
        on_stack.add(v)
        for w in adj.get(v, []):
            if w not in indices:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], indices[w])
        if lowlink[v] == indices[v]:
            scc: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                scc.append(w)
                if w == v:
                    break
            if len(scc) > 1:
                cyclic.update(scc)
            elif len(scc) == 1 and scc[0] in adj.get(scc[0], []):
                cyclic.add(scc[0])

    for k in sorted(nodes):
        if k not in indices:
            strongconnect(k)
    return cyclic


def _transitive_built_from(nodes: dict[str, dict[str, Any]]) -> dict[str, set[str]]:
    """Computes transitive `builtFrom` lineage closure for every node (including self)."""
    memo: dict[str, set[str]] = {}

    def dfs(k: str, visiting: set[str]) -> set[str]:
        if k in memo:
            return memo[k]
        if k in visiting:
            return set()
        visiting.add(k)
        acc = {k}
        node = nodes.get(k)
        if node:
            for parent in node.get("built_from", []):
                acc.add(parent)
                if parent in nodes:
                    acc |= dfs(parent, visiting)
        visiting.remove(k)
        memo[k] = acc
        return acc

    for k in nodes:
        dfs(k, set())
    return memo


def _expand_acyclic(nodes: dict[str, dict[str, Any]], cyclic: set[str]) -> dict[str, list[frozenset[str]]]:
    """DNF expansion over acyclic claims; cyclic claims yield empty expansion cleanly."""
    memo: dict[str, list[frozenset[str]]] = {}

    def visit(k: str, stack: set[str]) -> list[frozenset[str]]:
        if k in cyclic or k in stack:
            return []
        if k in memo:
            return memo[k]
        n = nodes[k]
        if n["kind"] != "claim":
            return [frozenset([k])]
        stack.add(k)
        total: list[frozenset[str]] = []
        for route in n.get("routes", []):
            if any(sub in cyclic or sub not in nodes for sub in route):
                continue
            way = [frozenset()]
            ok = True
            for sub in route:
                opts = visit(sub, stack)
                if not opts:
                    ok = False
                    break
                way = minimal(a | b for a in way for b in opts)
            if ok:
                total.extend(way)
        memo[k] = minimal(total)
        stack.remove(k)
        return memo[k]

    for k, n in nodes.items():
        if n["kind"] == "claim":
            visit(k, set())
    return memo


def evaluate_v2_1(
    doc: dict[str, Any],
    base: Path | None = None,
    withdraw: tuple[str, ...] | list[str] = (),
    verify_bindings: bool = True,
) -> dict[str, Any]:
    """Full Evidence Engine v2.1 auditor with all 6 formal faults, `sealedB`, `owedCount`,
    and `Evidence.core` surgical salvage.

    Accepts BOTH unmodified Astra v2.0 graphs (`version == "2.0"`) AND v2.1 graphs
    (`version == "2.1"`) carrying optional per-node formal metadata:
      - `kind`: "observed" | "premise" | "missing" | "conflict" | "claim" | "vouch"
      - `built_from`: list[str] (auto-discovered or declared derivation/evaluator lineage)
      - `nominal_id`: str (canonical key for global equivocation checking)
      - `payload_digest`: str (content digest bound to `nominal_id`)
      - `target`: str + `verdict`: "YES" | "NO" (for global cross-item shadowing)
      - `snapshot_appearances`: int + `snapshot_distinct`: int (for `inflatedPart`)
      - `corroboration_arms`: list[list[str]] (arms claimed to be independent corroborators)
      - `requires_vouch`: bool (claim requires an external `vouch` leaf, e.g. Real V72)
      - `evidence_tier`: "record" | "recheck" | "interpretation" | "stronger" (for scope entailment)
      - `lean_sorry_ax`: bool (compiler-verified `sorryAx` flag)
      - `falsifiers`: list[str] (negative controls / challenge paths for `sealedB`)
    """
    ver = doc.get("version")
    need(ver in ("2.0", "2.1"), f"unsupported version: {ver}")
    nodes: dict[str, dict[str, Any]] = {}
    bindings: dict[str, str] = {}
    cache: dict[str, tuple[str, Any]] = {}

    for n in doc["nodes"]:
        k, t = n["id"], n["kind"]
        need(bool(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:/-]*", k)) and k not in nodes, f"duplicate or bad ID {k}")
        need(t in ("observed", "premise", "missing", "conflict", "claim", "vouch"), f"bad kind {t}")
        if verify_bindings and base is not None and n.get("bind"):
            validate_bindings(n, base, cache, bindings)
        nodes[k] = n

    roots = {k for k, n in nodes.items() if n["kind"] != "claim"}
    claims_set = {k for k, n in nodes.items() if n["kind"] == "claim"}
    lost = set(withdraw)
    need(lost <= roots, "can only withdraw named non-claim leaves")

    # ------------------------------------------------------------------
    # Fault 1: `circularPart` (Tarjan SCC + self-loops)
    # ------------------------------------------------------------------
    circular_part = _find_cycles_tarjan(nodes)
    routes_map = _expand_acyclic(nodes, circular_part)

    active = {k for k in roots if nodes[k]["kind"] in ("observed", "premise", "vouch")} - lost
    conflict_leaves = {k for k in roots if nodes[k]["kind"] == "conflict"} - lost
    missing_leaves = {k for k in roots if nodes[k]["kind"] == "missing"} | lost

    # ------------------------------------------------------------------
    # Fault 2: Global `shadowed` (`shadowed_join` — across joined evidence pool)
    # ------------------------------------------------------------------
    # (a) Explicit opposing verdicts on the same `target` across active/conflict leaves
    verdicts_by_target: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for k in active | conflict_leaves:
        n = nodes[k]
        tgt = n.get("target")
        vrd = n.get("verdict")
        if tgt and vrd in ("YES", "NO"):
            verdicts_by_target[tgt][vrd].append(k)
    shadowed_targets: dict[str, dict[str, list[str]]] = {
        tgt: dict(vmap) for tgt, vmap in sorted(verdicts_by_target.items()) if "YES" in vmap and "NO" in vmap
    }
    shadowed_roots: set[str] = set(conflict_leaves)
    for vmap in shadowed_targets.values():
        for ids in vmap.values():
            shadowed_roots.update(ids)

    shadowed_claims: set[str] = set()
    for cid in claims_set:
        opts = routes_map.get(cid, [])
        c_tgt = nodes[cid].get("target")
        if c_tgt and c_tgt in shadowed_targets:
            shadowed_claims.add(cid)
        elif any(r & conflict_leaves for r in opts):
            shadowed_claims.add(cid)
        # Also if a claim has a route traversing a globally shadowed root
        elif opts and all(r & shadowed_roots for r in opts):
            shadowed_claims.add(cid)

    # ------------------------------------------------------------------
    # Fault 3: Global `equivocal` (`collision_not_union_closed`, preserving `alternative_not_fault`)
    # ------------------------------------------------------------------
    by_nominal_id: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for k in active | conflict_leaves:
        n = nodes[k]
        nid = n.get("nominal_id")
        pdig = n.get("payload_digest")
        if nid is not None and pdig is not None:
            by_nominal_id[str(nid)][str(pdig)].append(k)

    equivocal_collisions: dict[str, dict[str, list[str]]] = {
        nid: dict(pmap) for nid, pmap in sorted(by_nominal_id.items()) if len(pmap) >= 2
    }
    equivocal_roots: set[str] = set()
    for pmap in equivocal_collisions.values():
        for ids in pmap.values():
            equivocal_roots.update(ids)
    # Also flag any leaf explicitly marked equivocal (e.g. from external cross-wave audit)
    for k in active | conflict_leaves:
        if nodes[k].get("equivocal_conflict"):
            equivocal_roots.add(k)

    # ------------------------------------------------------------------
    # Fault 4: `inflatedPart` (snapshot-anchored, obeying `inflated_anti`)
    # ------------------------------------------------------------------
    inflated_roots: dict[str, dict[str, Any]] = {}
    for k in active:
        n = nodes[k]
        app = n.get("snapshot_appearances")
        dist = n.get("snapshot_distinct")
        if isinstance(app, int) and isinstance(dist, int) and app > 0 and dist >= 0 and app > dist:
            inflated_roots[k] = {
                "appearances": app,
                "distinct": dist,
                "repeats": app - dist,
                "inflation_ratio": round((app - dist) / app, 6),
            }

    # ------------------------------------------------------------------
    # Fault 5: `accommodatedPart` (permanent, obeying `accommodated_mono`)
    # ------------------------------------------------------------------
    built_from_closure = _transitive_built_from(nodes)
    accommodated_claims: dict[str, list[dict[str, Any]]] = {}
    for cid in claims_set:
        n = nodes[cid]
        arms = n.get("corroboration_arms")
        if arms and len(arms) >= 2:
            # Check pairwise `builtFrom` overlap between arms claimed to be independent
            arm_closures = []
            for arm in arms:
                cl: set[str] = set()
                for item in arm:
                    cl |= built_from_closure.get(item, {item})
                arm_closures.append((arm, cl))
            shared_pairs = []
            for i in range(len(arm_closures)):
                for j in range(i + 1, len(arm_closures)):
                    inter = sorted(arm_closures[i][1] & arm_closures[j][1])
                    if inter:
                        shared_pairs.append({
                            "arm_a": arm_closures[i][0],
                            "arm_b": arm_closures[j][0],
                            "shared_built_from": inter,
                        })
            # Accommodation holds if NO disjoint pair of corroborating arms exists
            # (equivalently, all claimed corroboration pairs intersect in builtFrom!).
            # Even if more reports from the same lineage are appended (`accommodated_mono`),
            # `shared_pairs` remains nonempty and no pair becomes disjoint!
            total_pairs = len(arm_closures) * (len(arm_closures) - 1) // 2
            if shared_pairs and len(shared_pairs) == total_pairs:
                accommodated_claims[cid] = shared_pairs

    # ------------------------------------------------------------------
    # Fault 6: `unentailedPart` (scope gap, missing vouch, or Lean `sorryAx`)
    # ------------------------------------------------------------------
    scope_rank = {"record": 1, "recheck": 2, "interpretation": 3, "stronger": 4}
    sorry_roots = {k for k in active | conflict_leaves if nodes[k].get("lean_sorry_ax") is True}
    unentailed_claims: dict[str, list[str]] = {}
    for cid in claims_set:
        reasons: list[str] = []
        n = nodes[cid]
        opts = routes_map.get(cid, [])
        valid = [r for r in opts if r <= active and not (r & sorry_roots)]

        if cid in circular_part:
            reasons.append("cyclic_dependency")
        elif not valid:
            if any(r & sorry_roots for r in opts):
                reasons.append("lean_sorryAx_in_every_route")
            elif opts:
                reasons.append("missing_or_blocked_premises")
            else:
                reasons.append("no_acyclic_routes")
        else:
            # Check external vouch requirement
            if n.get("requires_vouch"):
                if not any(any(nodes[m]["kind"] == "vouch" for m in r) for r in valid):
                    reasons.append("missing_required_external_vouch")
            # Check explicit evidence_tier vs claim scope when declared on leaves
            c_rank = scope_rank.get(n.get("scope", "record"), 1)
            if any("evidence_tier" in nodes[m] for r in valid for m in r):
                if not any(
                    max(scope_rank.get(nodes[m].get("evidence_tier", "stronger"), 4) for m in r) >= c_rank
                    for r in valid
                ):
                    reasons.append(f"scope_not_entailed_for_{n.get('scope')}")
        if reasons:
            unentailed_claims[cid] = reasons

    # ------------------------------------------------------------------
    # `sealedB` Unfalsifiability Gate (`Evidence/Sealed.lean`)
    # ------------------------------------------------------------------
    sealed_unfalsifiable: list[str] = []
    for cid in sorted(claims_set):
        n = nodes[cid]
        if "falsifiers" in n:
            if len(n["falsifiers"]) == 0:
                sealed_unfalsifiable.append(cid)

    # ------------------------------------------------------------------
    # `Evidence.core` — Unique Greatest Fault-Free Root Subset!
    # ------------------------------------------------------------------
    faulted_roots = (
        (circular_part & roots)
        | shadowed_roots
        | equivocal_roots
        | set(inflated_roots.keys())
        | sorry_roots
    )
    core_roots = sorted(active - faulted_roots)
    core_root_set = set(core_roots)

    claim_reports: dict[str, Any] = {}
    core_certified_claims: list[str] = []
    core_excluded_claims: list[str] = []
    total_owed = 0

    for cid in sorted(claims_set):
        n = nodes[cid]
        opts = routes_map.get(cid, [])
        valid_raw = [r for r in opts if r <= active]
        valid_core = [r for r in opts if r <= core_root_set]

        faults_on_claim: list[str] = []
        if cid in circular_part:
            faults_on_claim.append("circularPart")
        if cid in shadowed_claims:
            faults_on_claim.append("shadowed")
        if opts and all(r & equivocal_roots for r in opts):
            faults_on_claim.append("equivocal")
        elif valid_raw and not any(not (r & equivocal_roots) for r in valid_raw):
            faults_on_claim.append("equivocal")
        if cid in unentailed_claims:
            faults_on_claim.append("unentailedPart")
        if valid_raw and not any(not (r & set(inflated_roots)) for r in valid_raw):
            faults_on_claim.append("inflatedPart")
        if cid in accommodated_claims:
            faults_on_claim.append("accommodatedPart")
        if cid in sealed_unfalsifiable:
            faults_on_claim.append("sealedB_unfalsifiable")

        # Monotone owedCount: missing leaves on best route + distinct fault flags
        missing_min = 0
        if not valid_raw and opts:
            missing_min = min(len(r & missing_leaves) for r in opts)
        owed = missing_min + len(faults_on_claim)
        total_owed += owed

        # Does this claim survive cleanly inside `Evidence.core`?
        survives_in_core = (
            bool(valid_core)
            and cid not in circular_part
            and cid not in shadowed_claims
            and cid not in unentailed_claims
            and cid not in accommodated_claims
            and cid not in sealed_unfalsifiable
        )
        if survives_in_core:
            core_certified_claims.append(cid)
            core_status = (
                "CORE_CHECKED"
                if any(all(nodes[m]["kind"] in ("observed", "vouch") for m in r) for r in valid_core)
                else "CORE_CONDITIONAL"
            )
        else:
            core_excluded_claims.append(cid)
            if cid in circular_part:
                core_status = "QUARANTINED_CIRCULAR"
            elif cid in shadowed_claims:
                core_status = "QUARANTINED_SHADOWED"
            elif cid in accommodated_claims:
                core_status = "QUARANTINED_ACCOMMODATED"
            elif "equivocal" in faults_on_claim:
                core_status = "QUARANTINED_EQUIVOCAL"
            elif "inflatedPart" in faults_on_claim:
                core_status = "QUARANTINED_INFLATED"
            elif cid in sealed_unfalsifiable:
                core_status = "QUARANTINED_SEALED"
            else:
                core_status = "HOLD_OPEN"

        claim_reports[cid] = {
            "scope": n.get("scope", "record"),
            "core_status": core_status,
            "survives_in_core": survives_in_core,
            "faults": faults_on_claim,
            "owed_count": owed,
            "core_routes": members(valid_core),
            "raw_available_routes": members(valid_raw),
            "minimal_cuts_core": members(cuts(valid_core)) if valid_core else [],
            "unentailed_reasons": unentailed_claims.get(cid, []),
            "accommodated_pairs": accommodated_claims.get(cid, []),
        }

    return {
        "engine_version": "2.1",
        "graph_version": ver,
        "model_sha256": sha(pack(doc).encode()),
        "bindings": bindings,
        "fault_summary": {
            "circularPart": sorted(circular_part),
            "shadowed_roots": sorted(shadowed_roots),
            "shadowed_targets": shadowed_targets,
            "shadowed_claims": sorted(shadowed_claims),
            "equivocal_roots": sorted(equivocal_roots),
            "equivocal_collisions": equivocal_collisions,
            "unentailedPart": unentailed_claims,
            "inflatedPart": inflated_roots,
            "accommodatedPart": accommodated_claims,
            "sealedB_unfalsifiable": sealed_unfalsifiable,
        },
        "owed_count_total": total_owed,
        "evidence_core": {
            "core_roots": core_roots,
            "quarantined_roots": sorted(faulted_roots),
            "core_certified_claims": core_certified_claims,
            "core_excluded_claims": core_excluded_claims,
            "core_status_counts": dict(Counter(v["core_status"] for v in claim_reports.values())),
        },
        "claims": claim_reports,
    }
