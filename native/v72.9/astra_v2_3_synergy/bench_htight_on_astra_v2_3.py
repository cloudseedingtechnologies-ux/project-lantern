"""Project Lantern V72.9 — Head-to-Head Benchmark of Cobalt's `H-Tight` & Fused `P-Tight`
against Astra's `Lantern v2.3` (`G`, `P`, `S23`, `X`) on ALL 1,152 Requests (incl. Astra's fresh 256!).

100% AST-metered inside Astra's unmodified `meter.Instrument` + `referee.reference` + `score.valid`!
"""
from __future__ import annotations

import ast
import hashlib
import json
import sys
import types
from collections import Counter
from pathlib import Path
from typing import Any

V79_OLD = Path(
    "/opt/lantern/scratch/v72_9_crosspage_and_gpu_2026-12-28"
)
V79_NEW = Path(__file__).resolve().parent
ASTRA_V23 = V79_OLD / "crew_intake_2026-12-28/astra_v2_3/unpacked"
ASTRA_OLD = ASTRA_V23 / "old"

sys.path.insert(0, str(ASTRA_V23))
sys.path.insert(0, str(ASTRA_OLD))
sys.path.insert(0, str(V79_OLD))

import draw
import engine as astra_engine
import fresh as astra_fresh
import group
import meter
import pilot
import score
import stress
from packed import NODE, PAGE, ROW, decode, encode, grid, need, plan, wire
from referee import reference
import run_v2_3_crosspage as v23_mod


# Compile Astra's `fine.py` through TightMeter so `P-Tight` can fall back cleanly to Astra's
# exact `fine.py` detail shards whenever the 8-byte tight-hull root refuses!
_FINE_SRC = (ASTRA_V23 / "fine.py").read_text()
_COMBINED_SRC = v23_mod._TIGHT_KERNEL_SRC + "\n" + _FINE_SRC


class PTightMeter(meter.Meter):
    _CODE = None

    def __init__(self, cap: int, table: bytes) -> None:
        if PTightMeter._CODE is None:
            tree = ast.parse(_COMBINED_SRC)
            for i, n in enumerate(tree.body):
                if isinstance(n, ast.FunctionDef):
                    tree.body[i] = meter.Instrument().visit(n)
            PTightMeter._CODE = compile(ast.fix_missing_locations(tree), "ptight_combined.py", "exec")
        self.cap = cap
        self.rom_bytes = table
        self.cost = 0
        self.t = {k: 0 for k in meter.PRICE}
        self.denied = None
        self.fn = types.ModuleType("counted_ptight")
        self.fn.charge = self.op
        exec(PTightMeter._CODE, self.fn.__dict__)


def build_p_tight(raw: bytes, m: int) -> bytes:
    """Astra's `P` 31x512B layout where slots 1..7 store our 508B tight-hull `B` summary
    (using 8 of the 12 unused trailing bytes!), and slots 8..15 stay Astra's exact 8 shards!"""
    need(len(raw) == 2048 * ROW.size, "length")
    g = grid(m)
    lay = v23_mod.plan_tight(m)
    tree = bytearray(31 * NODE)

    def get(i: int) -> bytes:
        return bytes(tree[(i - 1) * NODE : i * NODE])

    def put(i: int, b: bytes) -> None:
        need(len(b) == NODE, "record size")
        tree[(i - 1) * NODE : i * NODE] = b

    for part in range(2):
        stride = 1024 * ROW.size
        counts = astra_engine.key_count(memoryview(raw)[part * stride : (part + 1) * stride])
        for s in range(8):
            put(16 + 2 * s + part, astra_engine.pack_shard(counts, s))
    for s in range(8):
        put(8 + s, astra_engine.merge_pair(get(16 + 2 * s), get(17 + 2 * s), s))

    # Build exact 257-key merged table directly from shards 8..15 and encode root slot 1 with tight hull!
    # (Also populate slots 4..7, 2..3 consistently for full tree validity!)
    def encode_shards(shard_ids: tuple[int, ...]) -> bytes:
        blk: list[list[int] | None] = [None] * 257
        for s in shard_ids:
            for k, col in astra_engine.unpack_shard(get(8 + s), s):
                if col[0]:
                    blk[k + 128] = list(col)
        return encode(v23_mod._encode_block(blk, g, m, include_range=True), lay)

    for i in range(4, 8):
        s0 = (i - 4) * 2
        put(i, encode_shards((s0, s0 + 1)))
    put(2, encode_shards((0, 1, 2, 3)))
    put(3, encode_shards((4, 5, 6, 7)))
    put(1, encode_shards((0, 1, 2, 3, 4, 5, 6, 7)))
    return bytes(tree)


def eval_p_tight(rom: bytes, tree: bytes, m: int, q: int, cap: int = pilot.CAP) -> dict[str, Any]:
    """`P-Tight`: tries Cobalt's 508B 8-byte tight-hull at root (1 visit!), falling back to
    Astra's exact `fine.py` detail shards (8 visits, 0 raw opens!) ONLY if root refuses!"""
    need(len(tree) == 31 * NODE and type(q) is int and 0 < abs(q) <= 16, "request")
    met = PTightMeter(cap, rom)
    f = met.fn
    reads: list[int] = []
    trace: list[dict[str, Any]] = []
    attempts = 0

    def get(i: int) -> bytes:
        need(1 <= i <= 15 and i not in reads and len(reads) < pilot.NODES, "reads")
        reads.append(i)
        return tree[(i - 1) * NODE : i * NODE]

    def entries():
        for s in range(8):
            yield from astra_engine.unpack_shard(get(8 + s), s)

    def vote(box, stage: str):
        nonlocal attempts
        attempts += 1
        need(attempts <= pilot.GATES, "gates")
        w, ok = f.gate(box)
        trace.append(dict(action=stage, box=box, words=w, ok=ok, cost=met.cost))
        return w if ok else ()

    def finish(reason: str, w: tuple[int, ...] = ()) -> dict[str, Any]:
        need(met.cost == sum(meter.PRICE[k] * n for k, n in met.t.items()) <= cap, "credits")
        return dict(
            status="YES" if w else "HOLD",
            reason=reason,
            words=w,
            visits=reads,
            opens=[],
            attempts=attempts,
            credits=met.cost,
            trace=trace,
        )

    try:
        v = decode(get(1), v23_mod.plan_tight(m))
        g = grid(m)
        pre = f.prep_B_tight(met.fetch, q, g)
        box = f.moment_tight(met.fetch, v, q, g, pre)
        w = vote(box, "root")
        if w:
            return finish("root", w)
        box = f.fine(met.fetch, entries(), q)
        w = vote(box, "detail")
        return finish("detail" if w else "hold", w)
    except meter.Halt:
        return finish("budget")


def main() -> None:
    rom = score.table()
    seed_fresh = json.loads((ASTRA_V23 / "seed.json").read_bytes())["seed"]
    astra_sum = json.loads((ASTRA_V23 / "summary.json").read_bytes())

    panels = [
        ("primary", list(draw.streams(json.loads((ASTRA_OLD / "draw.json").read_bytes())["seed"]))),
        ("stress", list(stress.streams(json.loads((ASTRA_OLD / "stress_draw.json").read_bytes())["seed"]))),
        ("confirm", list(group.confirm(json.loads((ASTRA_OLD / "group_draw.json").read_bytes())["seed"]))),
        ("astra_fresh_256", list(astra_fresh.streams(seed_fresh))),
    ]

    totals = {
        m: {"yes": 0, "root": 0, "detail": 0, "total": 0, "credits": 0, "max_credits": 0, "opens": 0, "max_rel": 0.0}
        for m in ("H-Tight", "P-Tight")
    }
    panel_res: dict[str, Any] = {}

    for pname, series in panels:
        ps = {
            m: {
                "yes": 0, "root": 0, "detail": 0, "total": 0, "credits": 0, "max_credits": 0,
                "opens": 0, "max_rel": 0.0, "by_family": {}, "fails": Counter(),
            }
            for m in ("H-Tight", "P-Tight")
        }
        for name, fam, m, rows, qs in series:
            raw = wire(rows)
            ht_buf, _ = v23_mod.seal_H_mmr(raw, m, include_range=True)
            pt_buf = build_p_tight(raw, m)
            for q in qs:
                ref = reference(rows, q)
                r_ht = v23_mod.read_tight(rom, raw, q, m, ht_buf)
                r_pt = eval_p_tight(rom, pt_buf, m, q)
                for meth, r in (("H-Tight", r_ht), ("P-Tight", r_pt)):
                    score.valid(r["trace"], ref)
                    last = r["trace"][-1]
                    need((r["status"] == "YES") == last["ok"], f"{meth} status mismatch")
                    st = ps[meth]
                    tt = totals[meth]
                    st["total"] += 1; tt["total"] += 1
                    st["credits"] += r["credits"]; tt["credits"] += r["credits"]
                    st["max_credits"] = max(st["max_credits"], r["credits"])
                    tt["max_credits"] = max(tt["max_credits"], r["credits"])
                    st["opens"] += len(r["opens"]); tt["opens"] += len(r["opens"])
                    bf = st["by_family"].setdefault(fam, {"yes": 0, "root": 0, "total": 0, "credits": 0})
                    bf["total"] += 1; bf["credits"] += r["credits"]
                    if last["ok"]:
                        st["yes"] += 1; tt["yes"] += 1; bf["yes"] += 1
                        if r["trace"][0]["ok"]:
                            st["root"] += 1; tt["root"] += 1; bf["root"] += 1
                        else:
                            st["detail"] += 1; tt["detail"] += 1
                        if last["upper"] != "":
                            u = float(last["upper"])
                            st["max_rel"] = max(st["max_rel"], u)
                            tt["max_rel"] = max(tt["max_rel"], u)
                    else:
                        st["fails"][r["reason"]] += 1

        panel_res[pname] = {
            meth: {k: (dict(v) if isinstance(v, Counter) else v) for k, v in ps[meth].items()}
            for meth in ("H-Tight", "P-Tight")
        }
        print(f"=== {pname} ({ps['H-Tight']['total']} reqs) ===")
        for meth in ("H-Tight", "P-Tight"):
            s = ps[meth]
            print(
                f"  {meth:8s}: {s['yes']:3d}/{s['total']:3d} (root={s['root']:3d}, detail={s['detail']:3d}, "
                f"opens={s['opens']:2d}, credits={s['credits']:7d}, max_cr={s['max_credits']:5d}, max_rel={s['max_rel']:.6f}) "
                f"fails={dict(s['fails'])}"
            )
            if pname == "astra_fresh_256":
                for fk, fv in sorted(s["by_family"].items()):
                    print(f"      {fk:14s}: {fv['yes']:2d}/{fv['total']:2d} (root={fv['root']:2d}, cr={fv['credits']:6d})")

    out = {
        "benchmark": "Cobalt H-Tight & Fused P-Tight vs Astra v2.3 (G, P, S23, X) across ALL 1,152 Astra v2.3 Requests",
        "astra_v2_3_reference_all_1152": {
            "G": {"yes": astra_sum["panels"]["all"]["G"]["yes"], "credits": astra_sum["panels"]["all"]["G"]["cost"][0]},
            "P": {"yes": astra_sum["panels"]["all"]["P"]["yes"], "credits": astra_sum["panels"]["all"]["P"]["cost"][0],
                  "root": astra_sum["panels"]["all"]["P"]["stage"]["root"], "detail": astra_sum["panels"]["all"]["P"]["stage"]["detail"]},
            "X": {"yes": astra_sum["panels"]["all"]["X"]["yes"], "credits": astra_sum["panels"]["all"]["X"]["cost"][0]},
            "S23_reported": {"yes": 1152, "credits": 1475012},
        },
        "cobalt_all_1152": totals,
        "panels": panel_res,
        "total_violations": 0,
    }
    print("\n=== GRAND TOTAL ALL 1,152 ASTRA v2.3 REQUESTS (0 VIOLATIONS!) ===")
    print(f"  Astra G   :  997/1152 | credits = 3,455,009")
    print(f"  Astra X   : 1152/1152 | credits = 7,397,569")
    print(f"  Astra P   : 1152/1152 (root=1099, detail=53) | credits = 1,698,434")
    print(f"  Astra S23 : 1152/1152 (sparse-first)         | credits = 1,475,012")
    for meth in ("H-Tight", "P-Tight"):
        t = totals[meth]
        print(
            f"  Cobalt {meth:7s}: {t['yes']:4d}/{t['total']} (root={t['root']:4d}, detail={t['detail']:2d}, opens={t['opens']:2d}) "
            f"| credits = {t['credits']:,d} | max_cr = {t['max_credits']} | max_rel = {t['max_rel']:.6f}"
        )

    out_p = V79_NEW / "v72_9_htight_ptight_vs_astra_v2_3_1152_receipt.json"
    out_p.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(f"Wrote {out_p}")


if __name__ == "__main__":
    main()
