#!/usr/bin/env python3
"""
Project Lantern V71 (Wave 142) — Live O_DIRECT NVMe Long-Context & Async Pipelined Serving Benchmark.
SSD-friendly hygiene:
  - Writes dedicated O_DIRECT fixture files ONCE and reuses them 100% READ-ONLY across all tracks!
  - Separate dedicated NVMe files per method (ZERO cross-method NVMe controller-cache bias!)
  - Paired interleaved timing order across methods, pinned cpu0 for Q=1, and multi-thread QPS scaling!
  - Hardware-optimal Dense BF16 control: AVX2 score/softmax/accum + io_uring + Q@K^T overlap behind V read!
"""
import ctypes as ct
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple
import numpy as np

V71_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(V71_DIR))
import verify_v71 as vv  # noqa: E402


def check_cond(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"V71_BENCH_FAIL: {msg}")


def pin_cpu0() -> bool:
    try:
        os.sched_setaffinity(0, {0})
        return True
    except OSError:
        return False


def unpin_all_cpus(orig_mask) -> None:
    try:
        os.sched_setaffinity(0, orig_mask)
    except OSError:
        pass


def main() -> int:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else (V71_DIR / "results" / "v71_benchmark_receipt.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    orig_affinity = os.sched_getaffinity(0)
    lib = vv.load_v71_lib(V71_DIR / "libv71_O3.so")
    ring = lib.v71_create_ring(512, 6 * 1024 * 1024)
    rinfo = np.zeros(3, dtype=np.int32)
    lib.v71_ring_info(ring, rinfo.ctypes.data)
    check_cond(int(rinfo[0]) == 1, "io_uring not ready")

    archive, unseen = vv.load_real_llm_groups()
    seed_pool = unseen + archive[:6]
    total_nvme_bytes_written = 0

    with tempfile.TemporaryDirectory(dir="/tmp", prefix="v71_odirect_nvme_") as nvme_dir:
        nd = Path(nvme_dir)

        def open_dedicated_store(tag: str, g: Dict[str, Any], sep: int = 0) -> Tuple[Any, np.ndarray]:
            nonlocal total_nvme_bytes_written
            H, P, T = g["H"], g["P"], g["T"]
            K, V, Q = g["K"], g["V"], g["Q"]
            pk = lib.v71_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data,
                                      vv.V71_FLAG_SPEC_CERT | vv.V71_FLAG_CROSS_GRAM | vv.V71_FLAG_FAST_SIMD)
            check_cond(pk is not None, f"seal failed {tag}")
            info6 = np.zeros(6, dtype=np.int32)
            lp = str(nd / f"{tag}_lantern.bin")
            dkvp = str(nd / f"{tag}_dense_kv.bin")
            dvp = str(nd / f"{tag}_dense_v.bin")
            ds = lib.v71_open_disk_store(
                lp.encode(), pk, P, sep, 1, dkvp.encode(), dvp.encode(),
                T, K.ctypes.data, V.ctypes.data, vv.V71_FLAG_FAST_SIMD, info6.ctypes.data)
            lib.v71_release_packets(pk)
            check_cond(ds is not None, f"open_disk_store failed {tag}")
            check_cond(int(info6[0]) == 1 and int(info6[1]) == 1, f"O_DIRECT not active on {tag}: {info6.tolist()}")
            total_nvme_bytes_written += (int(info6[3]) + int(info6[4]) + int(info6[5])) * 4096
            return ds, info6

        # =====================================================================
        # TRACK 1: Real-LLM P=4 (Unseen 12) Live O_DIRECT NVMe (Q=1 + Concurrent)
        # =====================================================================
        pin_cpu0()
        unseen_stores = []
        for gi, g in enumerate(unseen):
            ds, info6 = open_dedicated_store(f"u{gi}", g, sep=0)
            unseen_stores.append((g, ds, info6))

        rng = np.random.default_rng(14201)
        p4_methods = [
            ("dense_v_only_uring_overlap", "dense",   1, 1, 1, vv.V71_FLAG_FAST_SIMD),
            ("v71_hotk_uring_fixed",       "lantern", 1, 1, 1, vv.V71_DEFAULT_FLAGS),
            ("v71_hotk_pread_qd1",         "lantern", 1, 0, 0, vv.V71_DEFAULT_FLAGS),
            ("dense_kv_cold_uring",        "dense",   0, 1, 1, vv.V71_FLAG_FAST_SIMD),
            ("v71_cold_uring_fixed",       "lantern", 0, 1, 1, vv.V71_DEFAULT_FLAGS),
        ]
        p4_samples = {m[0]: [] for m in p4_methods}
        p4_meds    = {m[0]: [] for m in p4_methods}
        p4_blks    = {m[0]: 0 for m in p4_methods}
        p4_syss    = {m[0]: 0 for m in p4_methods}
        REPS_P4 = 15

        for gi, (g, ds, info6) in enumerate(unseen_stores):
            H, P, Q = g["H"], g["P"], g["Q"]
            y_buf = np.zeros((H, 64), dtype=np.float64)
            b_buf = np.zeros(H, dtype=np.float64)
            fb_buf = np.zeros(P, dtype=np.int32)
            m10 = np.zeros(10, dtype=np.int32)
            dm2 = np.zeros(2, dtype=np.int32)
            for tau in (0.05, 0.10, 0.15):
                per = {m[0]: [] for m in p4_methods}
                for rep in range(REPS_P4 + 1):
                    order = list(range(len(p4_methods)))
                    rng.shuffle(order)
                    for mi in order:
                        mname, kind, hotk, ur, fx, fl = p4_methods[mi]
                        if kind == "dense":
                            dt = lib.v71_timed_single_dense(ring, ds, H, Q.ctypes.data, fl, hotk, ur, fx,
                                                            y_buf.ctypes.data, dm2.ctypes.data)
                            check_cond(dt > 0, f"p4 dense fail {mname}")
                            bl = int(dm2[0]); sy = int(dm2[1])
                        else:
                            dt = lib.v71_timed_single_disk(ring, ds, H, Q.ctypes.data, tau, fl, 0, hotk, ur, fx,
                                                           m10.ctypes.data, fb_buf.ctypes.data,
                                                           y_buf.ctypes.data, b_buf.ctypes.data)
                            check_cond(dt > 0, f"p4 lantern fail {mname}")
                            bl = int(m10[5]) + int(m10[6]); sy = int(m10[4])
                        if rep > 0:
                            per[mname].append(dt / 1000.0)
                            if rep == 1:
                                p4_blks[mname] += bl; p4_syss[mname] += sy
                for mname, *_ in p4_methods:
                    p4_samples[mname].extend(per[mname])
                    p4_meds[mname].append(float(np.median(per[mname])))

        track1_p4 = {}
        for mname, *_ in p4_methods:
            a = np.array(p4_samples[mname], dtype=np.float64)
            track1_p4[mname] = {
                "avg_case_median_us": round(float(np.mean(p4_meds[mname])), 2),
                "p50_us": round(float(np.percentile(a, 50)), 2),
                "p95_us": round(float(np.percentile(a, 95)), 2),
                "total_4k_blks": int(p4_blks[mname]),
                "total_syscalls": int(p4_syss[mname]),
            }

        for _, ds, _ in unseen_stores:
            lib.v71_close_disk_store(ds)

        # =====================================================================
        # TRACK 2: Long-Context Scaling (P = 32, 64, 128, 256 -> T = 4K..32K)
        # Single-Query Q=1 (Pinned cpu0) across LC_Realistic, LC_Flat, LC_AdvSpiky!
        # =====================================================================
        lc_stores: Dict[Tuple[int, str], Tuple[Dict[str, Any], Any, np.ndarray]] = {}
        for P in (32, 64, 128, 256):
            for ri, regime in enumerate(("LC_Realistic", "LC_Flat", "LC_AdvSpiky")):
                g = vv.build_long_context_fixture(seed_pool, P, regime, seed=14200 + P * 10 + ri)
                ds, info6 = open_dedicated_store(f"lc_{regime}_P{P}", g, sep=0)
                lc_stores[(P, regime)] = (g, ds, info6)

        track2_lc_q1 = []
        REPS_LC = 11
        tau_lc = 0.10

        for P in (32, 64, 128, 256):
            for regime in ("LC_Realistic", "LC_Flat", "LC_AdvSpiky"):
                g, ds, info6 = lc_stores[(P, regime)]
                H, T, Q = g["H"], g["T"], g["Q"]
                lc_m = [
                    ("dense_v_only_uring_overlap", "dense",   1, 1, 1, vv.V71_FLAG_FAST_SIMD),
                    ("v71_hotk_lazy_uring_fixed",  "lantern", 1, 1, 1, vv.V71_DEFAULT_FLAGS),
                    ("v71_hotk_eager_uring_fixed", "lantern", 1, 1, 1, vv.V71_DEFAULT_FLAGS & ~vv.V71_FLAG_LAZY_SPLIT),
                    ("v71_hotk_lazy_pread_qd1",    "lantern", 1, 0, 0, vv.V71_DEFAULT_FLAGS),
                    ("dense_kv_cold_uring",        "dense",   0, 1, 1, vv.V71_FLAG_FAST_SIMD),
                    ("v71_cold_lazy_uring_fixed",  "lantern", 0, 1, 1, vv.V71_DEFAULT_FLAGS),
                ]
                per = {m[0]: [] for m in lc_m}
                meta_rec = {}
                y_dense_ref = np.zeros((H, 64), dtype=np.float64)
                y_tmp = np.zeros((H, 64), dtype=np.float64)
                b_tmp = np.zeros(H, dtype=np.float64)
                fb_tmp = np.zeros(P, dtype=np.int32)
                m10 = np.zeros(10, dtype=np.int32)
                dm2 = np.zeros(2, dtype=np.int32)

                for rep in range(REPS_LC + 1):
                    order = list(range(len(lc_m)))
                    rng.shuffle(order)
                    for mi in order:
                        mname, kind, hotk, ur, fx, fl = lc_m[mi]
                        if kind == "dense":
                            dt = lib.v71_timed_single_dense(ring, ds, H, Q.ctypes.data, fl, hotk, ur, fx,
                                                            y_tmp.ctypes.data, dm2.ctypes.data)
                            check_cond(dt > 0, f"lc dense fail {P} {regime} {mname}")
                            if rep == 0 and mname == "dense_v_only_uring_overlap":
                                y_dense_ref[:] = y_tmp
                            if rep == 1:
                                meta_rec[mname] = {"blks_4k": int(dm2[0]), "syscalls": int(dm2[1])}
                        else:
                            dt = lib.v71_timed_single_disk(ring, ds, H, Q.ctypes.data, tau_lc, fl, 0, hotk, ur, fx,
                                                           m10.ctypes.data, fb_tmp.ctypes.data,
                                                           y_tmp.ctypes.data, b_tmp.ctypes.data)
                            check_cond(dt > 0, f"lc lantern fail {P} {regime} {mname}")
                            if rep == 1:
                                rel = vv.eval_rel_err(y_tmp, y_dense_ref, H)
                                check_cond(rel <= tau_lc + 1e-12, f"LC rel err violation {P} {regime}: {rel}")
                                meta_rec[mname] = {
                                    "stage0_4k_blks": int(m10[5]),
                                    "v_4k_blks": int(m10[6]),
                                    "blks_4k": int(m10[5]) + int(m10[6]),
                                    "syscalls": int(m10[4]),
                                    "sorts_done": int(m10[8]),
                                    "sorts_skipped": int(m10[9]),
                                    "extra_passes": int(m10[2]),
                                    "max_rel_err": round(rel, 6),
                                }
                        if rep > 0:
                            per[mname].append(dt / 1000.0)

                row: Dict[str, Any] = {"P": P, "T": T, "H": H, "regime": regime, "tau": tau_lc, "methods": {}}
                for mname, *_ in lc_m:
                    a = np.array(per[mname], dtype=np.float64)
                    entry = dict(meta_rec[mname])
                    entry["median_us"] = round(float(np.median(a)), 2)
                    entry["p95_us"] = round(float(np.percentile(a, 95)), 2)
                    row["methods"][mname] = entry
                d_hot = row["methods"]["dense_v_only_uring_overlap"]["median_us"]
                v_hot = row["methods"]["v71_hotk_lazy_uring_fixed"]["median_us"]
                d_cld = row["methods"]["dense_kv_cold_uring"]["median_us"]
                v_cld = row["methods"]["v71_cold_lazy_uring_fixed"]["median_us"]
                row["speedup_hotk_vs_dense_v_only"] = round(d_hot / v_hot, 3)
                row["speedup_cold_vs_dense_kv"] = round(d_cld / v_cld, 3)
                row["v_blk_reduction_pct"] = round(
                    100.0 * (1.0 - float(row["methods"]["v71_hotk_lazy_uring_fixed"]["v_4k_blks"]) /
                             float(row["methods"]["dense_v_only_uring_overlap"]["blks_4k"])), 2)
                track2_lc_q1.append(row)

        # =====================================================================
        # TRACK 3: Concurrent Async Pipelined Serving (W_pipe=8, 1/4/8 threads!)
        # Unpin to allow multi-core scaling on i9-14900K + Samsung 9100 PRO 4TB!
        # =====================================================================
        unpin_all_cpus(orig_affinity)
        track3_concurrent = []
        REPS_CONC = 5

        for P in (64, 128, 256):
            for regime in ("LC_Realistic", "LC_Flat", "LC_AdvSpiky"):
                g, ds, info6 = lc_stores[(P, regime)]
                H, T, Q = g["H"], g["T"], g["Q"]
                # Construct B distinct slight query perturbations (so CPU never predicts trivially)
                for (B, W_pipe, n_thr) in [(32, 8, 1), (64, 8, 4), (64, 8, 8)]:
                    if regime != "LC_Realistic" and n_thr == 8:
                        continue
                    q_rng = np.random.default_rng(14299 + P * 100 + B + n_thr)
                    Q_batch = np.zeros((B, H, 64), dtype=np.float32)
                    for bi in range(B):
                        Q_batch[bi] = Q * np.float32(0.95 + 0.10 * (bi / max(1, B - 1))) + q_rng.normal(0, 0.01, size=(H, 64)).astype(np.float32)
                    Q_batch = np.ascontiguousarray(Q_batch, dtype=np.float32)
                    taus_arr = np.full(B, tau_lc, dtype=np.float64)
                    stores_arr = (ct.c_void_p * B)(*([ds] * B))
                    y_d = np.zeros((B, H * 64), dtype=np.float64)
                    y_l = np.zeros((B, H * 64), dtype=np.float64)
                    dm2_b = np.zeros(2, dtype=np.int64)
                    tel7 = np.zeros(7, dtype=np.int64)

                    for hotk, mode_tag in [(1, "HOT_K_COLD_V"), (0, "COLD_NVME_KV")]:
                        if mode_tag == "COLD_NVME_KV" and (regime != "LC_Realistic" or n_thr == 8):
                            continue
                        d_times = []
                        l_times = []
                        for rep in range(REPS_CONC + 1):
                            if (rep & 1) == 0:
                                dt_d = lib.v71_timed_batch_dense(
                                    stores_arr, B, H, Q_batch.ctypes.data, vv.V71_FLAG_FAST_SIMD,
                                    hotk, 1, 1, W_pipe, n_thr, y_d.ctypes.data, H * 64, dm2_b.ctypes.data)
                                dt_l = lib.v71_timed_batch_lantern(
                                    stores_arr, B, H, Q_batch.ctypes.data, taus_arr.ctypes.data,
                                    vv.V71_DEFAULT_FLAGS, 0, hotk, 1, 1, W_pipe, n_thr,
                                    y_l.ctypes.data, H * 64, tel7.ctypes.data)
                            else:
                                dt_l = lib.v71_timed_batch_lantern(
                                    stores_arr, B, H, Q_batch.ctypes.data, taus_arr.ctypes.data,
                                    vv.V71_DEFAULT_FLAGS, 0, hotk, 1, 1, W_pipe, n_thr,
                                    y_l.ctypes.data, H * 64, tel7.ctypes.data)
                                dt_d = lib.v71_timed_batch_dense(
                                    stores_arr, B, H, Q_batch.ctypes.data, vv.V71_FLAG_FAST_SIMD,
                                    hotk, 1, 1, W_pipe, n_thr, y_d.ctypes.data, H * 64, dm2_b.ctypes.data)
                            check_cond(dt_d > 0 and dt_l > 0, f"concurrent batch fail P={P} {regime} {mode_tag}")
                            if rep == 0:
                                worst_b = 0.0
                                for bi in range(B):
                                    r = vv.eval_rel_err(y_l[bi].reshape(H, 64), y_d[bi].reshape(H, 64), H)
                                    if r > worst_b:
                                        worst_b = r
                                check_cond(worst_b <= tau_lc + 1e-12, f"batch rel err fail {worst_b}")
                            else:
                                d_times.append(dt_d / 1e6)  # ms
                                l_times.append(dt_l / 1e6)  # ms

                        d_ms = float(np.median(d_times))
                        l_ms = float(np.median(l_times))
                        d_qps = (B * 1000.0) / d_ms
                        l_qps = (B * 1000.0) / l_ms
                        d_blks = int(dm2_b[0])
                        l_blks = int(tel7[3]) + int(tel7[4])
                        d_gbps = (d_blks * 4096.0) / (d_ms * 1e6)
                        l_gbps = (l_blks * 4096.0) / (l_ms * 1e6)
                        track3_concurrent.append({
                            "P": P, "T": T, "H": H, "regime": regime, "mode": mode_tag,
                            "B": B, "W_pipe": W_pipe, "n_threads": n_thr, "tau": tau_lc,
                            "dense_batch_ms": round(d_ms, 3),
                            "lantern_batch_ms": round(l_ms, 3),
                            "dense_us_per_q": round((d_ms * 1000.0) / B, 2),
                            "lantern_us_per_q": round((l_ms * 1000.0) / B, 2),
                            "dense_qps": round(d_qps, 1),
                            "lantern_qps": round(l_qps, 1),
                            "speedup_vs_dense": round(d_ms / l_ms, 3),
                            "dense_total_4k_blks": d_blks,
                            "lantern_total_4k_blks": l_blks,
                            "blk_reduction_pct": round(100.0 * (1.0 - float(l_blks) / float(d_blks)), 2),
                            "dense_nvme_gbps": round(d_gbps, 2),
                            "lantern_nvme_gbps": round(l_gbps, 2),
                            "lantern_fixed_ops": int(tel7[1]),
                            "lantern_plain_ops": int(tel7[2]),
                            "lantern_enter_syscalls": int(tel7[0]),
                            "max_rel_err": round(worst_b, 6),
                        })

        for _, ds, _ in lc_stores.values():
            lib.v71_close_disk_store(ds)

    lib.v71_destroy_ring(ring)

    receipt = {
        "gate": "Wave142_V71_NVMe_Benchmark",
        "host": "node-b (Intel Core i9-14900K + Samsung SSD 9100 PRO 4TB NVMe O_DIRECT)",
        "ssd_hygiene": {
            "write_once_read_only_reused": True,
            "total_nvme_mb_written_once": round(total_nvme_bytes_written / (1024.0 * 1024.0), 2),
            "pct_of_2400_tbw_rating": round(100.0 * total_nvme_bytes_written / (2400.0 * 1e12), 9),
        },
        "io_uring_caps": {
            "ready": bool(rinfo[0]),
            "fixed_buffers_registered": bool(rinfo[1]),
            "registered_slab_kib": int(rinfo[2]),
        },
        "track1_real_llm_p4_unseen12_odirect": track1_p4,
        "track2_long_context_q1_odirect": track2_lc_q1,
        "track3_concurrent_pipelined_odirect": track3_concurrent,
    }
    out_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(f"=== V71 BENCHMARK COMPLETE (written ONCE: {receipt['ssd_hygiene']['total_nvme_mb_written_once']} MiB, O_DIRECT=100%) ===")
    print("--- TRACK 1: Real-LLM P=4 Unseen 12 (Q=1 pinned cpu0) ---")
    for k, v in track1_p4.items():
        print(f"  {k:28s} avg={v['avg_case_median_us']:6.2f} us  p95={v['p95_us']:6.2f} us  blks={v['total_4k_blks']:4d}  sys={v['total_syscalls']:3d}")
    print("--- TRACK 2: Long-Context Q=1 (Pinned cpu0, tau=0.10) ---")
    for r in track2_lc_q1:
        mh = r["methods"]
        print(f"  P={r['P']:3d} T={r['T']:5d} {r['regime']:12s} | HOT-K: denseV={mh['dense_v_only_uring_overlap']['median_us']:7.1f}us vs v71={mh['v71_hotk_lazy_uring_fixed']['median_us']:7.1f}us ({r['speedup_hotk_vs_dense_v_only']:.2f}x, V-blks {r['v_blk_reduction_pct']:+.1f}%) | COLD: denseKV={mh['dense_kv_cold_uring']['median_us']:7.1f}us vs v71={mh['v71_cold_lazy_uring_fixed']['median_us']:7.1f}us ({r['speedup_cold_vs_dense_kv']:.2f}x)")
    print("--- TRACK 3: Concurrent Pipelined Serving (W_pipe=8, tau=0.10) ---")
    for r in track3_concurrent:
        print(f"  P={r['P']:3d} {r['regime']:12s} {r['mode']:12s} B={r['B']:2d} thr={r['n_threads']} | dense={r['dense_qps']:7.1f} QPS ({r['dense_us_per_q']:6.1f}us/q, {r['dense_nvme_gbps']:4.1f}GB/s) vs v71={r['lantern_qps']:7.1f} QPS ({r['lantern_us_per_q']:6.1f}us/q, {r['lantern_nvme_gbps']:4.1f}GB/s) -> {r['speedup_vs_dense']:.2f}x (blks {r['blk_reduction_pct']:+.1f}%)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
