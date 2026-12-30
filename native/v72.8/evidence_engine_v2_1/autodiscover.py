"""Evidence Engine v2.1 — Automatic Shared-Assumption, Collision & Formal Graph Discovery.

Zero external dependencies (Python stdlib only).
Implements four automatic discovery scanners requested by Astra's v2.1 roadmap and
grounded in Cyphrme/factoring-trust (`Evidence/Faults.lean`, `Log/`, `Checks/`):

  1. Normalized Python AST Function Fingerprinter (exact + alpha-renamed structural hash)
     and shared symbol/import call coupling — discovers shared inner evaluators (e.g.
     Carbon 429/433 `phi_slice_q`, Lantern `trial2.py` `grade` + `cases211.PLAN`) even
     under variable renaming or comment/docstring edits.
  2. Recursive Artifact, Digest & Rolling-Snapshot Overlap Scanner — discovers byte-exact
     duplicate files, shared binary/chart/referee SHA-256 digests across JSON receipts,
     and rolling-snapshot multiplicity inflation (`appearances > distinct`).
  3. Global Cross-Stream Nominal-ID vs Payload Equivocation Scanner & Astralis
     Content-Addressed Checkpoint Chain Auditor — catches cross-wave nominal-ID payload
     collisions (e.g. Atlas Waves 107 vs 108) and positional checkpoint collisions.
  4. Compiler-Verified Lean 4 `formal_checks_graph.json` + Live Lean 4.36 Receipt Ingester
     — zero regex scraping of proofs; clusters theorems by exact kernel-reported axioms.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def strict_json_loads(raw: bytes | str) -> Any:
    def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        d = dict(pairs)
        if len(d) != len(pairs):
            raise ValueError("duplicate JSON object key")
        return d

    def _illegal(token: str) -> Any:
        raise ValueError(f"non-finite JSON constant: {token}")

    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    return json.loads(raw, object_pairs_hook=_unique, parse_constant=_illegal)


# ============================================================================
# Scanner A: Normalized Python AST Fingerprinting & Coupling Discovery
# ============================================================================

def _strip_docstring(body: list[ast.stmt]) -> list[ast.stmt]:
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        return body[1:]
    return body


class _AlphaRenamer(ast.NodeTransformer):
    """Normalizes parameter and locally-bound variable names while preserving
    external calls, attributes, constants, operators, and control flow."""

    def __init__(self, bound_names: set[str]) -> None:
        self.bound_names = bound_names
        self.mapping: dict[str, str] = {}

    def _map(self, name: str) -> str:
        if name not in self.mapping:
            self.mapping[name] = f"v{len(self.mapping)}"
        return self.mapping[name]

    def visit_arg(self, node: ast.arg) -> ast.AST:
        node = ast.arg(arg=self._map(node.arg), annotation=None)
        return node

    def visit_Name(self, node: ast.Name) -> ast.AST:
        if node.id in self.bound_names:
            return ast.Name(id=self._map(node.id), ctx=node.ctx)
        return node


def _collect_local_bound_names(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    names: set[str] = set()
    for a in (
        list(fn.args.posonlyargs)
        + list(fn.args.args)
        + list(fn.args.kwonlyargs)
        + ([fn.args.vararg] if fn.args.vararg else [])
        + ([fn.args.kwarg] if fn.args.kwarg else [])
    ):
        names.add(a.arg)
    for sub in ast.walk(fn):
        if isinstance(sub, ast.Name) and isinstance(sub.ctx, (ast.Store, ast.Del)):
            names.add(sub.id)
        elif isinstance(sub, ast.ExceptHandler) and isinstance(sub.name, str):
            names.add(sub.name)
    return names


def fingerprint_function_ast(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> dict[str, Any]:
    """Computes exact (docstring-stripped) and alpha-renamed structural AST hashes."""
    import copy

    fn_exact = copy.deepcopy(fn)
    fn_exact.body = _strip_docstring(fn_exact.body)
    # Remove function name and decorators for structural comparison
    exact_dump = ast.dump(fn_exact, include_attributes=False)

    fn_norm = copy.deepcopy(fn_exact)
    fn_norm.name = "_FN_"
    fn_norm.decorator_list = []
    fn_norm.returns = None
    bound = _collect_local_bound_names(fn_norm)
    renamer = _AlphaRenamer(bound)
    fn_norm = renamer.visit(fn_norm)
    alpha_dump = ast.dump(fn_norm, include_attributes=False)

    # Count non-trivial AST nodes to ignore 1-line trivial helpers like `def sha(b): ...`
    node_count = sum(1 for _ in ast.walk(fn_norm))
    stmt_count = len(fn_norm.body)

    # Collect external symbol calls inside this function
    calls: set[str] = set()
    for sub in ast.walk(fn_exact):
        if isinstance(sub, ast.Call):
            if isinstance(sub.func, ast.Name):
                calls.add(sub.func.id)
            elif isinstance(sub.func, ast.Attribute):
                calls.add(sub.func.attr)

    return {
        "exact_ast_sha256": sha256_text(exact_dump),
        "alpha_ast_sha256": sha256_text(alpha_dump),
        "node_count": node_count,
        "stmt_count": stmt_count,
        "calls": sorted(calls),
    }


def discover_python_ast_sharing(root: Path, min_nodes: int = 20) -> dict[str, Any]:
    """Automatically scans all Python files under `root` for shared exact/alpha-renamed
    functions and shared multi-caller grading/generator coupling."""
    py_files = sorted(p for p in root.rglob("*.py") if ".lake" not in p.parts and "__pycache__" not in p.parts)
    by_exact: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_alpha: dict[str, list[dict[str, Any]]] = defaultdict(list)
    intra_file_coupling: list[dict[str, Any]] = []
    cross_file_imports: list[dict[str, Any]] = []
    parse_errors: list[dict[str, str]] = []
    total_functions = 0

    for p in py_files:
        rel = p.relative_to(root).as_posix()
        try:
            src = p.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(src, filename=rel)
        except SyntaxError as exc:
            parse_errors.append({"file": rel, "error": str(exc)})
            continue

        top_defs: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                total_functions += 1
                fp = fingerprint_function_ast(node)
                if fp["node_count"] >= min_nodes:
                    rec = {
                        "file": rel,
                        "name": node.name,
                        "lineno": node.lineno,
                        "node_count": fp["node_count"],
                        "exact_ast_sha256": fp["exact_ast_sha256"],
                        "alpha_ast_sha256": fp["alpha_ast_sha256"],
                    }
                    by_exact[fp["exact_ast_sha256"]].append(rec)
                    by_alpha[fp["alpha_ast_sha256"]].append(rec)
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                top_defs[node.name] = node

        # Detect intra-file fan-in: multiple distinct top-level calls sharing a single bank/grade helper
        call_counts: Counter[str] = Counter()
        for sub in ast.walk(tree):
            if isinstance(sub, ast.Call):
                if isinstance(sub.func, ast.Name):
                    call_counts[sub.func.id] += 1
                elif isinstance(sub.func, ast.Attribute):
                    call_counts[sub.func.attr] += 1
        shared_local_helpers = {
            k: v for k, v in sorted(call_counts.items())
            if k in top_defs and v >= 2 and k in ("grade", "data", "eval", "score", "check", "solve", "phi_slice_q")
        }
        # Also detect dynamic file-import coupling (e.g. confirm.py loading cases211.py PLAN)
        referenced_py = sorted(
            {m.group(0) for m in re.finditer(r"\b[A-Za-z0-9_]+\.py\b", src) if m.group(0) != p.name}
        )
        if shared_local_helpers:
            intra_file_coupling.append({"file": rel, "shared_helpers": shared_local_helpers})
        if referenced_py:
            cross_file_imports.append({"file": rel, "referenced_scripts": referenced_py})

    exact_matches = [
        {
            "exact_ast_sha256": h,
            "files": sorted({r["file"] for r in recs}),
            "functions": recs,
        }
        for h, recs in sorted(by_exact.items())
        if len({r["file"] for r in recs}) >= 2
    ]
    alpha_matches = [
        {
            "alpha_ast_sha256": h,
            "files": sorted({r["file"] for r in recs}),
            "distinct_names": sorted({r["name"] for r in recs}),
            "functions": recs,
        }
        for h, recs in sorted(by_alpha.items())
        if len({r["file"] for r in recs}) >= 2
    ]
    alpha_only_renamed = [
        m for m in alpha_matches
        if len({r["exact_ast_sha256"] for r in m["functions"]}) >= 2
    ]

    return {
        "python_files_scanned": len(py_files),
        "total_functions_scanned": total_functions,
        "min_ast_nodes_threshold": min_nodes,
        "cross_file_exact_ast_matches": exact_matches,
        "cross_file_alpha_renamed_matches": alpha_matches,
        "cross_file_renamed_or_edited_matches": alpha_only_renamed,
        "intra_file_shared_helpers": intra_file_coupling,
        "cross_file_script_references": cross_file_imports,
        "parse_errors": parse_errors,
    }


# ============================================================================
# Scanner B: Artifact, Digest & Rolling-Snapshot Overlap Discovery
# ============================================================================

_HEX_DIGEST_RE = re.compile(r"^[0-9a-fA-F]{16}$|^[0-9a-fA-F]{24}$|^[0-9a-fA-F]{32}$|^[0-9a-fA-F]{64}$")
_DIGEST_KEY_HINT = ("sha256", "digest", "cubin", "hash", "commit")


def _extract_digests(obj: Any, path: str = "") -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            nxt = f"{path}.{k}" if path else str(k)
            if isinstance(v, str) and _HEX_DIGEST_RE.match(v):
                kl = str(k).lower()
                if any(h in kl for h in _DIGEST_KEY_HINT):
                    out.append((nxt, v.lower()))
            else:
                out.extend(_extract_digests(v, nxt))
    elif isinstance(obj, list):
        # Cap deep scanning of huge arrays to keep O(N) fast while covering metadata/lists
        for idx, item in enumerate(obj[:500]):
            out.extend(_extract_digests(item, f"{path}[{idx}]"))
    return out


def discover_artifact_and_snapshot_overlaps(root: Path) -> dict[str, Any]:
    """Discovers:
      1. Byte-exact duplicate files across `root`.
      2. Shared cryptographic / binary / chart digests across distinct JSON receipts.
      3. Rolling-snapshot record inflation across JSON array-of-record receipts.
    """
    all_files = sorted(
        p for p in root.rglob("*")
        if p.is_file() and ".lake" not in p.parts and "__pycache__" not in p.parts
    )
    by_sha: dict[str, list[str]] = defaultdict(list)
    digest_owners: dict[str, list[dict[str, str]]] = defaultdict(list)
    snapshot_groups: dict[tuple[str, str, tuple[str, ...]], list[tuple[str, list[dict[str, Any]]]]] = defaultdict(list)
    json_scanned = 0

    for p in all_files:
        rel = p.relative_to(root).as_posix()
        raw = p.read_bytes()
        by_sha[sha256_bytes(raw)].append(rel)

        if p.suffix.lower() == ".json" and len(raw) <= 10 * 1024 * 1024:
            try:
                doc = strict_json_loads(raw)
            except Exception:
                continue
            json_scanned += 1
            for key_path, dig in _extract_digests(doc):
                digest_owners[dig].append({"file": rel, "field": key_path})

            # Detect rolling-snapshot record lists (list of dicts with stable key schema)
            if isinstance(doc, dict):
                for k, v in doc.items():
                    if isinstance(v, list) and len(v) >= 5 and all(isinstance(x, dict) for x in v):
                        schema_keys = tuple(sorted(v[0].keys()))
                        if all(tuple(sorted(x.keys())) == schema_keys for x in v):
                            parent_rel = p.parent.relative_to(root).as_posix()
                            snapshot_groups[(parent_rel, k, schema_keys)].append((rel, v))

    duplicate_files = [
        {"sha256": h, "files": sorted(paths)}
        for h, paths in sorted(by_sha.items())
        if len(paths) >= 2
    ]

    shared_digests = []
    for dig, refs in sorted(digest_owners.items()):
        distinct_files = sorted({r["file"] for r in refs})
        if len(distinct_files) >= 2:
            # Classify field kind
            field_names = sorted({r["field"].split(".")[-1] for r in refs})
            shared_digests.append({
                "digest": dig,
                "bits": len(dig) * 4,
                "file_count": len(distinct_files),
                "fields": field_names,
                "files": distinct_files,
            })

    rolling_snapshots = []
    for (parent_rel, list_key, schema_keys), items in sorted(snapshot_groups.items()):
        if len(items) < 2:
            continue
        appearances = 0
        distinct_set: set[str] = set()
        per_file_counts = {}
        for rel, rows in sorted(items):
            per_file_counts[rel] = len(rows)
            appearances += len(rows)
            for row in rows:
                distinct_set.add(canonical_json(row))
        distinct_n = len(distinct_set)
        repeats = appearances - distinct_n
        if repeats > 0:
            rolling_snapshots.append({
                "directory": parent_rel,
                "field": list_key,
                "schema_keys": list(schema_keys),
                "snapshot_files": sorted(per_file_counts.keys()),
                "per_file_counts": per_file_counts,
                "total_appearances": appearances,
                "distinct_records": distinct_n,
                "repeated_records": repeats,
                "inflation_ratio": round(repeats / appearances, 6),
            })

    return {
        "files_scanned": len(all_files),
        "json_files_scanned": json_scanned,
        "byte_exact_duplicate_files": duplicate_files,
        "shared_receipt_digests": shared_digests,
        "rolling_snapshot_inflations": rolling_snapshots,
    }


# ============================================================================
# Scanner C: Global Cross-Stream Nominal-ID Equivocation & Astralis Chain Audit
# ============================================================================

def detect_global_equivocation(streams: dict[str, dict[tuple[Any, ...], Any]]) -> dict[str, Any]:
    """Generic global nominal-ID vs payload collision detector (`Evidence/Faults.lean`).

    Preserves `alternative_not_fault`: distinct nominal IDs NEVER trigger a fault.
    Detects `collision_not_union_closed`: two clean streams whose union binds the SAME
    nominal_id to DIFFERENT payloads!
    """
    by_id: dict[tuple[Any, ...], dict[str, Any]] = defaultdict(dict)
    for stream_name, mapping in streams.items():
        for nid, payload in mapping.items():
            by_id[nid][stream_name] = payload

    overlapping_ids = 0
    exact_matches = 0
    mismatches: list[dict[str, Any]] = []
    # Also compute per-group permutation upper bound when nominal_id has >= 2 fields (group = nid[:-1])
    group_streams: dict[tuple[Any, ...], dict[str, list[Any]]] = defaultdict(lambda: defaultdict(list))

    for nid, owners in sorted(by_id.items()):
        if len(owners) >= 2:
            overlapping_ids += 1
            vals = list(owners.values())
            if all(v == vals[0] for v in vals[1:]):
                exact_matches += 1
            else:
                mismatches.append({
                    "nominal_id": list(nid),
                    "streams": {k: v for k, v in sorted(owners.items())},
                })
            if len(nid) >= 2:
                grp = nid[:-1]
                for sname, val in owners.items():
                    group_streams[grp][sname].append(canonical_json(val))

    max_perm_match = 0
    for grp, sdict in group_streams.items():
        counters = [Counter(v) for v in sdict.values()]
        inter = counters[0]
        for c in counters[1:]:
            inter = inter & c
        max_perm_match += sum(inter.values())

    incompatible_any_perm = overlapping_ids - max_perm_match if overlapping_ids else 0
    return {
        "streams": sorted(streams.keys()),
        "total_distinct_nominal_ids": len(by_id),
        "overlapping_nominal_ids": overlapping_ids,
        "exact_payload_matches": exact_matches,
        "equivocal_mismatches": len(mismatches),
        "max_matches_under_group_permutation": max_perm_match,
        "incompatible_even_if_permuted": incompatible_any_perm,
        "is_equivocal": len(mismatches) > 0,
        "sample_mismatches": mismatches[:5],
    }


def discover_atlas_wave_equivocation(root: Path) -> list[dict[str, Any]]:
    """Schema-generic scanner for multi-wave shot-level JSON receipts under `root`.
    Automatically finds shot streams carrying `(circuit, basis, seed, shot_id) -> (true_obs, flags)`
    and runs `detect_global_equivocation` across every stream pair."""
    streams: dict[str, dict[tuple[Any, ...], tuple[int, int]]] = {}
    for p in sorted(root.rglob("*.json")):
        if ".lake" in p.parts or p.stat().st_size > 20 * 1024 * 1024:
            continue
        try:
            doc = strict_json_loads(p.read_bytes())
        except Exception:
            continue
        if not isinstance(doc, dict):
            continue
        rel = p.relative_to(root).as_posix()
        # Format 1: cells_4_circuits_p003 (Wave 107 style)
        if "cells_4_circuits_p003" in doc and isinstance(doc["cells_4_circuits_p003"], dict):
            m: dict[tuple[Any, ...], tuple[int, int]] = {}
            for _, cell in doc["cells_4_circuits_p003"].items():
                if not isinstance(cell, dict) or "shots" not in cell:
                    continue
                circuit, basis, seed = cell["circuit"], cell["basis"], cell["seed"]
                for sh in cell["shots"]:
                    m[(circuit, basis, seed, sh["shot_id"])] = (sh["true_obs"], sh["fired_flags"])
            if m:
                streams[f"{rel}::cells_4_circuits_p003"] = m
        # Format 2: datasets dict (Wave 108 style)
        if "datasets" in doc and isinstance(doc["datasets"], dict):
            for ds_name, ds_cells in doc["datasets"].items():
                if not isinstance(ds_cells, dict):
                    continue
                m = {}
                for cell_name, cell in ds_cells.items():
                    if not isinstance(cell, dict) or "shots" not in cell:
                        continue
                    seed = cell["seed"]
                    parts = cell_name.rsplit("_", 2)
                    if len(parts) < 2:
                        continue
                    circuit, basis = parts[0], parts[1]
                    for sh in cell["shots"]:
                        m[(circuit, basis, seed, sh["id"])] = (sh["true"], sh["flags"])
                if m:
                    streams[f"{rel}::{ds_name}"] = m

    findings = []
    names = sorted(streams.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            res = detect_global_equivocation({names[i]: streams[names[i]], names[j]: streams[names[j]]})
            if res["overlapping_nominal_ids"] > 0:
                findings.append(res)
    return findings


def audit_astralis_chain(astralis_project_dir: Path) -> dict[str, Any]:
    """Audits an Astralis `.astralis/<project>/` checkpoint chain:
      - Verifies every checkpoint's `SHA256SUMS` against live bytes on disk.
      - Checks `base:` lineage links in `CHECKPOINT.md` for gaps/branches/positional collisions.
      - Computes content-addressed chain root `sha256(prev_chain || seq || sha256(SHA256SUMS))`.
    """
    seq_dirs = sorted(
        d for d in astralis_project_dir.iterdir()
        if d.is_dir() and re.fullmatch(r"\d{6}", d.name)
    )
    entries = []
    chain_hash = "0" * 64
    base_children: dict[str, list[str]] = defaultdict(list)
    integrity_errors: list[str] = []
    total_files_verified = 0

    for d in seq_dirs:
        seq = d.name
        sums_file = d / "SHA256SUMS"
        cp_md = d / "CHECKPOINT.md"
        base_ref = None
        declared_base_sha = None
        if cp_md.exists():
            head = cp_md.read_text(encoding="utf-8", errors="replace")[:2000]
            m = re.search(r"Base\s+(\d{6})\b", head)
            if not m:
                m = re.search(r"(?m)^(?:-\s*)?(?:\*\*)?(?:base|parent|Base checkpoint|base_checkpoint)(?:\*\*)?:\s*`?(\d{6}|none|null)`?", head, re.I)
            if m:
                base_ref = m.group(1).lower()
                if base_ref in ("none", "null"):
                    base_ref = None
            ms = re.search(r"Base manifest SHA-256\s+`?([0-9a-f]{64})`?", head)
            if ms:
                declared_base_sha = ms.group(1)
        if base_ref is not None:
            base_children[base_ref].append(seq)

        sums_ok = True
        file_count = 0
        sums_sha = None
        if not sums_file.exists():
            sums_ok = False
            integrity_errors.append(f"{seq}: missing SHA256SUMS")
        else:
            sums_bytes = sums_file.read_bytes()
            sums_sha = sha256_bytes(sums_bytes)
            for line in sums_bytes.decode("utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                parts = re.split(r"\s+", line, maxsplit=1)
                if len(parts) != 2:
                    sums_ok = False
                    integrity_errors.append(f"{seq}: malformed SHA256SUMS line: {line}")
                    continue
                expected_h, rel_name = parts
                rel_name = rel_name.lstrip("*")
                target = (d / rel_name).resolve()
                if not target.is_relative_to(d.resolve()) or not target.exists():
                    sums_ok = False
                    integrity_errors.append(f"{seq}: missing hashed file {rel_name}")
                    continue
                actual_h = sha256_bytes(target.read_bytes())
                if actual_h != expected_h:
                    sums_ok = False
                    integrity_errors.append(f"{seq}: hash mismatch on {rel_name}")
                else:
                    file_count += 1
                    total_files_verified += 1

        chain_hash = sha256_text(f"{chain_hash}|{seq}|{sums_sha or 'MISSING'}")
        entries.append({
            "seq": seq,
            "base": base_ref,
            "declared_base_manifest_sha256": declared_base_sha,
            "sha256sums_sha256": sums_sha,
            "files_verified": file_count,
            "sha256sums_ok": sums_ok,
            "content_addressed_chain_digest": chain_hash,
        })

    # Verify declared base manifest SHA-256 links across the entire chain
    sha_by_seq = {e["seq"]: e["sha256sums_sha256"] for e in entries}
    base_links_checked = 0
    base_link_mismatches: list[str] = []
    for e in entries:
        if e["base"] is not None:
            base_links_checked += 1
            actual_base_sha = sha_by_seq.get(e["base"])
            if actual_base_sha is None:
                base_link_mismatches.append(f"{e['seq']}: missing base {e['base']}")
            elif e["declared_base_manifest_sha256"] and e["declared_base_manifest_sha256"] != actual_base_sha:
                base_link_mismatches.append(
                    f"{e['seq']}: base {e['base']} manifest SHA mismatch "
                    f"(declared {e['declared_base_manifest_sha256'][:12]} != actual {actual_base_sha[:12]})"
                )
    integrity_errors.extend(base_link_mismatches)

    branch_forks = {k: v for k, v in sorted(base_children.items()) if len(v) > 1}
    return {
        "project_dir": str(astralis_project_dir),
        "checkpoint_count": len(entries),
        "first_seq": entries[0]["seq"] if entries else None,
        "last_seq": entries[-1]["seq"] if entries else None,
        "total_files_verified": total_files_verified,
        "base_links_verified": base_links_checked,
        "base_link_mismatches": base_link_mismatches,
        "all_sha256sums_ok": len(integrity_errors) == 0 and len(entries) > 0,
        "integrity_errors": integrity_errors,
        "positional_base_forks": branch_forks,
        "content_addressed_chain_head": chain_hash,
        "checkpoints": entries,
    }


# ============================================================================
# Scanner D: Compiler-Verified Lean 4 Formal Graph Ingester
# ============================================================================

def ingest_formal_checks_graph(
    formal_graph_path: Path,
    extra_live_lean_receipt: Path | None = None,
) -> dict[str, Any]:
    """Ingests compiler-verified `formal_checks_graph.json` directly from our Lean v4.36.0
    `Checks/` meta-audit suite (zero regex scraping), plus optional live Lean 4.36 receipts."""
    raw = formal_graph_path.read_bytes()
    doc = strict_json_loads(raw)
    flagships = doc["flagships"]

    by_axiom_sig: dict[tuple[str, ...], list[str]] = defaultdict(list)
    by_module: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "constructive": 0, "classical_choice": 0, "sorryAx": 0})
    shared_binder_heads: dict[str, list[str]] = defaultdict(list)

    for fl in flagships:
        axs = tuple(sorted(fl["axioms"]))
        by_axiom_sig[axs].append(fl["name"])
        m = by_module[fl["module"]]
        m["total"] += 1
        if fl["uses_sorryAx"]:
            m["sorryAx"] += 1
        if fl["uses_classical_choice"]:
            m["classical_choice"] += 1
        else:
            m["constructive"] += 1
        for bh in fl.get("binder_heads_whnfR", []):
            shared_binder_heads[bh].append(fl["name"])

    result: dict[str, Any] = {
        "formal_graph_sha256": sha256_bytes(raw),
        "schema": doc.get("schema"),
        "lean_version": doc.get("lean_version"),
        "gates": doc.get("gates"),
        "flagship_count": len(flagships),
        "constructive_flagships": sum(1 for f in flagships if not f["uses_classical_choice"] and not f["uses_sorryAx"]),
        "classical_choice_flagships": sorted(f["name"] for f in flagships if f["uses_classical_choice"]),
        "sorryAx_flagships": sorted(f["name"] for f in flagships if f["uses_sorryAx"]),
        "axiom_signature_clusters": {",".join(k) or "NONE": sorted(v) for k, v in sorted(by_axiom_sig.items())},
        "by_module": dict(sorted(by_module.items())),
        "shared_whnfR_binder_heads": {k: len(v) for k, v in sorted(shared_binder_heads.items())},
    }

    if extra_live_lean_receipt is not None and extra_live_lean_receipt.exists():
        eraw = extra_live_lean_receipt.read_bytes()
        edoc = strict_json_loads(eraw)
        result["extra_live_lean_receipt"] = {
            "file": extra_live_lean_receipt.name,
            "sha256": sha256_bytes(eraw),
            "lean_version": edoc.get("lean_version"),
            "modules_summary": {
                k: {
                    "exit_code": v["exit_code"],
                    "error_count": v["error_count"],
                    "clean_theorems_no_sorryAx": v["clean_theorems_no_sorryAx"],
                    "failed_theorems_with_sorryAx": v["failed_theorems_with_sorryAx"],
                    "uses_classical_choice_count": v["uses_classical_choice_count"],
                }
                for k, v in sorted(edoc.get("modules", {}).items())
            },
        }
    return result
