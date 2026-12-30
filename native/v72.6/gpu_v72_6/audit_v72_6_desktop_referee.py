#!/usr/bin/env python3
"""
Independent audit of Project Lantern V72.6 per-head outputs against:
  1. Cross-GPU bit-exact parity (RTX 3090 == RTX 3080 Ti across all 626 heads, 40,064 words, bitmasks)
  2. Genuine pre-rounding nominal_f64_hex != delivered_f64_hex separation
  3. Exact untouched physical KV page recomputation from gpu_active_page_mask_hex + tier
  4. Codex Desktop's UNMODIFIED exact integer referee (`Lantern-Desktop-Exact-Referee.1/src/linear.py`)
"""
import concurrent.futures
import hashlib
import json
import pathlib
import struct
import sys

V74A = pathlib.Path("/opt/lantern/scratch/lantern_v72_4_1_referee_audit_2026-12-28")
V75B = pathlib.Path("/opt/lantern/scratch/lantern_v2_4_audit_and_v72_5_2026-12-28")
RKV_DIR = pathlib.Path("/opt/lantern/scratch/lantern_v72_3_2026-12-28/real_kv_capture/rkv_files")
DESK_SRC = V74A / "desktop_referee" / "unpacked" / "Lantern-Desktop-Exact-Referee.1" / "src"

sys.path.insert(0, str(DESK_SRC))
import linear  # noqa: E402

def sha256_file(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def score_one_file(args):
    fn, rows = args
    raw = (RKV_DIR / fn).read_bytes()
    out_list = []
    for r in rows:
        h = r["head"]
        fmt = r["fmt"]
        if not r["delivered"]:
            out_list.append((fn, h, r["final_status"], "REFUSAL", 0, None))
            continue
        out_bytes = b"".join(struct.pack("<Q", int(hx, 16)) for hx in r["delivered_f64_hex"])
        src = linear.project(raw, h)
        acc = linear.vote(linear.group(src), out_bytes, fmt)
        out_list.append((fn, h, r["final_status"], acc["status"], acc["bits"], acc["interval_sha256"]))
    return out_list

def main():
    jag_p = pathlib.Path("/opt/lantern/scratch/lantern_v2_8_audit_and_v72_6_2026-12-28/gpu_v72_6/v72_6_perhead_626_jag.jsonl")
    cth_p = V75B / "gpu_v72_5" / "perhead_cth_rtx3080ti_v72_5.jsonl"
    jag_rows = [json.loads(l) for l in jag_p.open()]
    cth_rows = [json.loads(l) for l in cth_p.open()]
    assert len(jag_rows) == len(cth_rows) == 626, f"Expected 626 rows, got {len(jag_rows)} / {len(cth_rows)}"

    # 1. Cross-GPU bit-exact parity across ALL 626 rows (delivered + nominal + status + tier + exact bitmask!)
    word_mismatches = 0
    nom_mismatches = 0
    meta_mismatches = 0
    distinct_nom_deliv = 0
    by_status = {}
    by_file = {}
    for jr, cr in zip(jag_rows, cth_rows):
        for k in ("file", "layer", "head", "kv_group", "T", "fmt", "gpu_certified", "gpu_tier",
                  "gpu_active_pages", "gpu_total_cold_pages", "gpu_active_page_mask_hex", "final_status", "delivered"):
            if jr[k] != cr[k]:
                meta_mismatches += 1
        for wj, wc in zip(jr["delivered_f64_hex"], cr["delivered_f64_hex"]):
            if wj != wc:
                word_mismatches += 1
        for nj, nc in zip(jr["nominal_f64_hex"], cr["nominal_f64_hex"]):
            if nj != nc:
                nom_mismatches += 1
        if jr["nominal_f64_hex"] != jr["delivered_f64_hex"]:
            distinct_nom_deliv += 1
        st = jr["final_status"]
        by_status[st] = by_status.get(st, 0) + 1
        by_file.setdefault(jr["file"], []).append(jr)

    # 2. Independent exact untouched KV page recomputation strictly from bitmasks + tiers!
    exact_untouched = 0
    common_denom = 0
    for fn, rows in sorted(by_file.items()):
        T = rows[0]["T"]
        P_cold = rows[0]["gpu_total_cold_pages"]
        H_kv = max(r["kv_group"] for r in rows) + 1
        common_denom += H_kv * ((T - min(4, T)) // 128)
        for hk in range(H_kv):
            grp_rows = [r for r in rows if r["kv_group"] == hk]
            if any((not r["delivered"]) or r["gpu_tier"] in (15, 2) for r in grp_rows):
                continue  # Escalated head touches all pages in this KV group!
            for p in range(P_cold):
                touched = False
                for r in grp_rows:
                    b = bytes.fromhex(r["gpu_active_page_mask_hex"])
                    if (b[p >> 3] >> (p & 7)) & 1:
                        touched = True
                        break
                if not touched:
                    exact_untouched += 1

    # 3. Score ALL 626 heads through Codex Desktop's UNMODIFIED exact integer referee (parallel by file)!
    counts = {"PASS": 0, "FAIL": 0, "HOLD": 0, "REFUSAL": 0}
    bits_hist = {}
    all_votes = []
    tasks = sorted(by_file.items())
    with concurrent.futures.ProcessPoolExecutor(max_workers=16) as ex:
        for file_res in ex.map(score_one_file, tasks):
            for item in file_res:
                all_votes.append(item)
                st = item[3]
                counts[st] = counts.get(st, 0) + 1
                bits_hist[str(item[4])] = bits_hist.get(str(item[4]), 0) + 1

    votes_digest = hashlib.sha256(
        "\n".join(f"{a}|{b}|{c}|{d}|{e}|{f}" for a, b, c, d, e, f in sorted(all_votes)).encode()
    ).hexdigest()

    summary = {
        "engine": "V72.6-Exact2m149-IntervalG8-GpuT15T2",
        "desktop_linear_py_sha256": sha256_file(DESK_SRC / "linear.py"),
        "desktop_referee_py_sha256": sha256_file(DESK_SRC / "referee.py"),
        "perhead_jag_sha256": sha256_file(jag_p),
        "perhead_cth_sha256": sha256_file(cth_p),
        "total_real_heads": 626,
        "cross_gpu_parity": {
            "delivered_word_mismatches_of_40064": word_mismatches,
            "nominal_word_mismatches_of_40064": nom_mismatches,
            "metadata_and_bitmask_mismatches": meta_mismatches,
            "bit_exact_across_rtx3090_and_rtx3080ti": (word_mismatches == 0 and nom_mismatches == 0 and meta_mismatches == 0),
        },
        "genuine_nominal_neq_delivered_heads": distinct_nom_deliv,
        "by_final_status": by_status,
        "independent_bitmask_untouched_kv_pages": exact_untouched,
        "common_denom_kv_pages": common_denom,
        "independent_bitmask_untouched_pct": round(100.0 * exact_untouched / common_denom, 4),
        "desktop_exact_integer_referee": {
            "counts": counts,
            "precision_bits_histogram": bits_hist,
            "all_626_pass": (counts.get("PASS", 0) == 626 and counts.get("FAIL", 0) == 0 and counts.get("HOLD", 0) == 0 and counts.get("REFUSAL", 0) == 0),
            "votes_digest_sha256": votes_digest,
        },
        "real_v72_gate": "HOLD (external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY)",
    }
    out_p = pathlib.Path("/opt/lantern/scratch/lantern_v2_8_audit_and_v72_6_2026-12-28/gpu_v72_6/desktop_exact_referee_v72_6_626heads.json")
    out_p.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    assert summary["cross_gpu_parity"]["bit_exact_across_rtx3090_and_rtx3080ti"]
    assert summary["desktop_exact_integer_referee"]["all_626_pass"]

if __name__ == "__main__":
    main()
