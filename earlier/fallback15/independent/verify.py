"""Independent CPU audit. Read two pinned ZIPs as data, print one JSON receipt."""
import hashlib, io, json, math, re, struct, sys, zipfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

PINS = ("66f3a5f21b064d6cbe625d168780ca2d866acc7fc9ce5328732d0c122c235e90",
        "34ae9ea70d2afa93277e950738d7db57e5f9e8da1815cf52bd36857d3fc8573c")
DEVICES = {"jag": ("NVIDIA GeForce RTX 3090", 16), "cth": ("NVIDIA GeForce RTX 3080 Ti", 8)}

def need(value, why):
    if not value:
        raise ValueError(why)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def verified(path, pin):
    data = Path(path).read_bytes()
    need(sha(data) == pin, "outer SHA-256")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        files = {p: z.read(p) for p in z.namelist()}  # Python verifies each CRC
        need(len(files) == len(z.namelist()), "duplicate ZIP member")
    receipts = {}
    for p in files:
        if not p.endswith("SHA256SUMS"):
            continue
        base = p.removesuffix("SHA256SUMS")
        checks = [line.split("  ") for line in files[p].decode().splitlines()]
        listed = {base + name: digest for digest, name in checks}
        need(len(listed) == len(checks), "duplicate checksum entry")
        need(listed == {n: sha(b) for n, b in files.items() if n.startswith(base) and n != p}, p)
        receipts[p] = len(listed)
    return files, dict(zip_sha256=pin, root_hashes=receipts.pop('SHA256SUMS'),
                       nested_lists=len(receipts), nested_hashes=sum(receipts.values()))

def unique(pairs):
    need(len(dict(pairs)) == len(pairs), "duplicate JSON field")
    return dict(pairs)

def load(data):
    return json.loads(data, object_pairs_hook=unique, parse_constant=lambda x: need(False, x))

def index(rows, key):
    out = {key(row): row for row in rows}
    need(len(rows) == len(out), "duplicate key")
    return out

def word_vector(words):
    need(len(words) == 64 and all(re.fullmatch("[0-9a-f]{16}", w) for w in words), "word shape")
    buf = struct.pack("<64Q", *(int(w, 16) for w in words))
    values = struct.unpack("<64d", buf)
    need(all(map(math.isfinite, values)), "nonfinite word")
    return buf, values

def bf16(x):
    # All samples are ordinary nonzero BF16-range values. Round ties to even.
    m, e = math.frexp(x)
    need(-125 <= e <= 128, "outside checked BF16 normal range")
    return math.ldexp(round(m * 256), e - 8)

def check_vectors(r, enriched):
    data, z = word_vector(r["delivered_f64_hex"])
    _, h = word_vector(r["nominal_f64_hex"])
    need(sha(data) == enriched["delivered_z64le_sha256"], "misbound delivered words")
    need(all(bf16(x) == y for x, y in zip(h, z)), "rounding")
    if r["gpu_certified"]:
        need(h == z, "GPU nominal copy")
        return
    budget = r["cpu_b5_budget"]
    terms = [Fraction(budget[k]) for k in ("b_weight_hi", "b_arith_hi", "b_output_hi")]
    need(min(terms) >= 0 and budget["all_v_zero"] is False, "CPU budget fields")
    gap2 = sum((Fraction(a) - Fraction(b)) ** 2 for a, b in zip(h, z))
    need(gap2 <= terms[-1] ** 2, "reported output budget")
    need((11 * sum(terms))**2 <= sum(Fraction(a)**2 for a in z), "reported budget vs vector")

def key(r):
    return (r["file"], r["layer"], r["head"])

def keyed(rows, expected):
    out = index(rows, key)
    need(out.keys() == expected, "incomplete or substituted query key")
    return out

def bind_identity(r, machine, ref, files):
    need(r["machine"] == machine and r["engine"] == "V72.3-Audit" and r["fmt"] == "BF16", "device/version")
    match = ref[key(r)]
    need(match["rkv_sha256"] == files[r["file"]]["sha256"], "RKV manifest mismatch")
    enriched = {"rkv_sha256", "desktop_exact_referee", "delivered_z64le_sha256"}
    need({**r, "machine": DEVICES["jag"][0]} ==
         {p:v for p,v in match.items() if p not in enriched}, "keyed raw/referee mismatch")

def audit(paths):
    (a, old), (b, later) = (verified(path, pin) for path, pin in zip(paths, PINS, strict=True))
    common = (set(a) & set(b)) - {"SHA256SUMS"}
    need(all(a[n] == b[n] and n.startswith(".astralis/") for n in common), "checkpoint drift")
    need(not any(p.endswith(".rkv") for p in a.keys() | b.keys()), "unexpected RKV data")
    manifest = load(a["real_kv_capture/real_kv_manifest.json"])
    by_name = lambda r: r["file"]
    files = index(manifest["records"], by_name)
    index(manifest["records"], lambda r: r["sha256"])
    expected = set()
    for name, m in files.items():
        h, g, t = m["H_q"], m["H_kv"], m["T"]
        need(re.fullmatch("[0-9a-f]{64}", m["sha256"]) and h % g == 0, name)
        need(m["D"] == 64 and t == 4 + 128 * m["cold_pages"] and m["sink"] == 4, name)
        need(m["bytes"] == 32 + 128 * (h + 2*g*t), "RKV1 layout")
        expected.update((name, m["layer_idx"], i) for i in range(h))
    need(len(files) == manifest["total_files"] == 44 and len(expected) == manifest["total_real_heads"] == 626, "coverage")
    lines = lambda n: [load(x) for x in b["audit_results/" + n].splitlines()]
    ref = keyed(lines("v72_3_exact_referee_626heads.jsonl"), expected)
    for (name, _, _), r in ref.items():
        judge = r["desktop_exact_referee"]
        need(r["machine"] == DEVICES["jag"][0] and r["rkv_sha256"] == files[name]["sha256"], "referee linkage")
        need(judge["status"] == "PASS" and judge["bits"] == 64 and
             re.fullmatch("[0-9a-f]{64}", judge["interval_sha256"]), "stored verdict")
    fb = index(load(b["audit_results/v72_3_fallback_heads_complete.json"]), key)
    need(fb == {k: r for k, r in ref.items() if not r["gpu_certified"]}, "fallback extract")
    src, auditor = a["gpu_v72_3/lantern_v72_3_gpu.cu"], b["audit_src/v72_3_perhead_auditor.cu"]
    need(b"--dump-perhead" not in src and b"--dump-perhead" in auditor, "observer flag")
    need(not any("perhead" in p or p.endswith("feature_e_build5_engine.hpp") for p in a), "unexpected original member")
    out = dict(original=old, replay=later, equal_checkpoint_members=len(common), device_tables={},
               original_source_sha256=sha(src), replay_source_sha256=sha(auditor),
               linked_jag_referee_labels=len(ref), original_per_head_returns_observed=0,
               independent_attention_recalculation=False, rkv_bytes_present=False)
    for d, (device, batch) in DEVICES.items():
        x = load(a[f"results/{d}_real_llm_eval.json"])
        y = load(b[f"audit_results/{d}_v72_3_audit_sum.json"])
        need(x["gpu"] == y["gpu"] == device and x["deliv_fmt"] == y["deliv_fmt"] == 2, d)
        need(x["bench_batch_seqs"] == batch and y["bench_batch_seqs"] == 0, "batch")
        need(x["summary"] == y["summary"] and x["mode"] == y["mode"], "summary")
        orig, rerun = (index(u["files"], by_name) for u in (x, y))
        need(orig.keys() == rerun.keys() == files.keys(), "file coverage")
        log = a[f"results/{d}_real_llm_eval.log"].decode()
        counts = re.findall(r"(\S+\.rkv)\s+T=\s*(\d+) \| S0=\s*(\d+) S1=\s*(\d+) T2=\s*(\d+)", log)
        need(len(counts) == 44 and {n: list(map(int, v)) for n, *v in counts} ==
             {n: [r[k] for k in ("T","s0_instant","s1_cert","t2_esc")] for n,r in orig.items()}, "original log")
        rows = lines(f"{d}_v72_3_perhead_626.jsonl")
        keyed(rows, expected)
        totals, per_file = Counter(), Counter()
        digest = 0xcbf29ce484222325
        for r in rows:
            k = key(r)
            m = files[k[0]]
            bind_identity(r, device, ref, files)
            need(r["T"] == m["T"] and 0 <= r["gpu_active_pages"] <= r["gpu_total_cold_pages"] == m["cold_pages"], "shape")
            gpu = r["gpu_certified"]
            need(type(gpu) is bool and r["gpu_tier"] == 1 and not r["gpu_poisoned"], "GPU flags")
            need(r["cpu_b5_attempted"] is (not gpu) and r["cpu_b5_certified"] is (not gpu), "B5 flags")
            need(r["cpu_kulisch_attempted"] is r["cpu_kulisch_certified"] is False and
                 (gpu or r["cpu_kulisch_ran"] is False), "refinement flags")
            status = "STAGE1_CERT" if gpu else "TIER2_CPU_B5_CERT"
            need(r["final_status"] == status and r["delivered"] is True, "final status")
            check_vectors(r, ref[k])
            totals[status] += 1
            per_file[r["file"]] += int(not gpu)
            # Forward check of the old non-cryptographic summary, in replay order.
            token = (r["gpu_active_pages"] << 8 | r["gpu_tier"]) if gpu else 0xff02
            digest = ((digest ^ token) * 0x100000001b3) % 2**64
        need(format(digest, "016x") == x["summary"]["cross_gpu_digest_hex"], "summary checksum")
        for name, m in files.items():
            orig_row, now = orig[name], rerun[name]
            need(all(m[k] == orig_row[k] for k in ("T","H_q","H_kv","cold_pages")), "dimensions")
            need(orig_row.keys() == now.keys() and {k for k in now if now[k] != orig_row[k]} ==
                 {"B_seq","seal_ms","hbm_dense_fast_bf16_p50_ms","hbm_v72_3_v3_p50_ms","hbm_speedup_vs_fast_dense"}, "table comparison")
            need(orig_row["t2_esc"] == per_file[name] and orig_row["s0_instant"] == orig_row["t3_esc"] == 0
                 and orig_row["s1_cert"] == m["H_q"] - per_file[name], "per-file counts")
        need(totals == {"STAGE1_CERT":611, "TIER2_CPU_B5_CERT":15}, "unexpected distribution")
        need([x["summary"][k] for k in ("total_real_heads", "s0_instant_heads", "s1_active_fp32_heads",
             "t2_fp64_escalated_heads", "t3_cpu_kulisch_heads")] == [len(rows),0,totals["STAGE1_CERT"],
             sum(per_file.values()),0], "totals vs summary")
        out["device_tables"][d] = dict(device=device, batches_original_replay=[batch,0],
             old_summary_forward=format(digest,"016x"), original_t2=sum(per_file.values()),
             replay_counts=totals, replay_refusals=0, replay_refinement_attempts=0,
             linked_output_word_count=len(rows)*64, replay_query_kv={})
        for name, count in sorted(per_file.items()):
            if count:
                stride = files[name]["H_q"] // files[name]["H_kv"]
                out["device_tables"][d]["replay_query_kv"][name] = [[h, h//stride] for n, _, h in sorted(fb) if n == name]
    # In-memory negative controls target key and vector checks after ZIP verification.
    rejected = []
    sample = next(iter(fb.values()))
    corrupted = {**ref, key(rows[0]): dict(ref[key(rows[0])], rkv_sha256="0"*64)}
    for issue, test in [
        ("missing", lambda: keyed(rows[:-1], expected)),
        ("duplicate", lambda: keyed(rows[:-1] + rows[:1], expected)),
        ("layer", lambda: keyed([dict(rows[0], layer=99)] + rows[1:], expected)),
        ("input_sha", lambda: bind_identity(rows[0], device, corrupted, files)),
        ("wrong_device", lambda: bind_identity(rows[0], DEVICES["jag"][0], ref, files)),
        ("false_return", lambda: bind_identity(dict(rows[0], delivered=False), device, ref, files)),
        ("substituted_vector", lambda: check_vectors(dict(sample, delivered_f64_hex=rows[0]["delivered_f64_hex"]), sample)),
    ]:
        try:
            test()
        except ValueError:
            rejected.append(issue)
        else:
            raise ValueError("control undetected " + issue)
    out["negative_controls_rejected"] = rejected
    return out

if __name__ == "__main__":
    print(json.dumps(audit(sys.argv[1:]), sort_keys=True, indent=2))
