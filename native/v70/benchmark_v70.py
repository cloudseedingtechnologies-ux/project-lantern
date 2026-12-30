#!/usr/bin/env python3
"""
Project Lantern V70 (Wave 141) — Paired Shuffled CPU & Live O_DIRECT NVMe Benchmark.
Measures pinned (cpu0) & unpinned latency (sum_med, p50, p95, p99, max us), physical 4 KiB
blocks read, and pread syscalls across:
  - Track 1: Warm In-Memory CPU (Archive 54 + Embedded Unseen 12)
  - Track 2: Live O_DIRECT NVMe Cold-Start (Paired4KiB + Separate4KiB, Archive 54 + Unseen 12)
  - Track 3: Live O_DIRECT NVMe DRAM-Resident Stage-0 / Offloaded V (Paired4KiB + Separate4KiB)
against untouched Carbon V68 (397_.hpp) AND Dense BF16 full-read O_DIRECT control!
"""
import ctypes as ct
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List
import numpy as np

V70_DIR = Path(__file__).resolve().parent
FUSION_DIR = V70_DIR.parent
CARBON_DIR = FUSION_DIR / "carbon_w140"
ARCHIVE_NPZ = FUSION_DIR / "w140_zip_extract" / "Lantern_W140_Carbon" / "vendor" / "inputs.npz"
LIB_V68_PATH = FUSION_DIR / "probes" / "libv68_orig.so"

V70_FLAG_SPEC_CERT    = 1 << 0
V70_FLAG_NEON_SPLIT   = 1 << 1
V70_FLAG_CROSS_GRAM   = 1 << 2
V70_FLAG_BOX01_RETURN = 1 << 3
V70_FLAG_SLACK_GUARD  = 1 << 4
V70_FLAG_FAST_SIMD    = 1 << 5
V70_FLAG_NIBBLE_CROSS = 1 << 7

def check_cond(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"V70_BENCH_FAIL: {msg}")

def load_libs():
    vp, ci, cu, cd, cll, cs = ct.c_void_p, ct.c_int, ct.c_uint32, ct.c_double, ct.c_longlong, ct.c_char_p
    l68 = ct.CDLL(str(LIB_V68_PATH))
    l68.v68_seal_packets.argtypes = [ci, ci, ci, vp, vp]; l68.v68_seal_packets.restype = vp
    l68.v68_release_packets.argtypes = [vp]; l68.v68_release_packets.restype = None
    l68.v68_route_online.argtypes = [vp, ci, ci, vp, cd, ci, cd, cd, cd, cd, ci, ci, ci, vp, vp, vp, vp, vp, vp]
    l68.v68_route_online.restype = ci
    l68.v68_open_disk_store.argtypes = [cs, vp, ci, ci, ci, vp]; l68.v68_open_disk_store.restype = vp
    l68.v68_close_disk_store.argtypes = [vp]; l68.v68_close_disk_store.restype = None
    l68.v68_timed_disk_route.argtypes = [vp, vp, ci, ci, vp, cd, ci, cd, cd, cd, cd, ci, vp]
    l68.v68_timed_disk_route.restype = cll

    l70 = ct.CDLL(str(V70_DIR / "libv70_O3.so"))
    l70.v70_seal_packets.argtypes = [ci, ci, ci, vp, vp, cu]; l70.v70_seal_packets.restype = vp
    l70.v70_release_packets.argtypes = [vp]; l70.v70_release_packets.restype = None
    l70.v70_route_online.argtypes = [vp, ci, ci, vp, cd, cu, ci, cd, cd, cd, cd, ci, vp, vp, vp, vp, vp, vp]
    l70.v70_route_online.restype = ci
    l70.v70_open_disk_store.argtypes = [cs, vp, ci, ci, ci, cs, ci, vp, vp, vp]; l70.v70_open_disk_store.restype = vp
    l70.v70_close_disk_store.argtypes = [vp]; l70.v70_close_disk_store.restype = None
    l70.v70_timed_disk_route.argtypes = [vp, vp, ci, ci, vp, cd, cu, ci, cd, cd, cd, cd, ci, vp]
    l70.v70_timed_disk_route.restype = cll
    l70.v70_timed_dense_disk.argtypes = [vp, ci, vp, cu, ci, vp, vp]; l70.v70_timed_dense_disk.restype = cll
    return l68, l70

def load_groups():
    spec = importlib.util.spec_from_file_location(
        "v399", str(CARBON_DIR / "399_w140_v68_cleanroom_causal_second_read_heldout_and_window_verifier.py"))
    v399 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v399)
    unseen = v399.unpack_embedded_fixtures()
    archive = []
    with np.load(str(ARCHIVE_NPZ), allow_pickle=False) as a:
        def bf(x): return (x.astype("<u4") << np.uint32(16)).view("<f4")
        for i in range(18):
            archive.append({
                "label": str(a[f"l{i}"]), "H": int(a[f"q{i}"].shape[0]), "P": 4, "T": int(a[f"k{i}"].shape[0]),
                "K": np.ascontiguousarray(bf(a[f"k{i}"]), dtype=np.float32),
                "V": np.ascontiguousarray(bf(a[f"v{i}"]), dtype=np.float32),
                "Q": np.ascontiguousarray(a[f"q{i}"], dtype=np.float32),
            })
    return archive, unseen

def summarize(vals_us: List[float], per_case_meds: List[float]) -> Dict[str, float]:
    a = np.array(vals_us, dtype=np.float64)
    return {
        "n_samples": int(len(vals_us)),
        "sum_case_medians_us": round(float(np.sum(per_case_meds)), 2),
        "avg_case_median_us": round(float(np.mean(per_case_meds)), 2),
        "p50_us": round(float(np.percentile(a, 50)), 2),
        "p95_us": round(float(np.percentile(a, 95)), 2),
        "p99_us": round(float(np.percentile(a, 99)), 2),
        "max_us": round(float(np.max(a)), 2),
    }

def run_cpu_track(l68, l70, groups, reps: int, seed: int) -> Dict[str, Any]:
    methods = [
        ("dense_bf16_avx2",        "dense",    0, 0),
        ("carbon_v68_ratio_1p",    "v68",      0, 2),
        ("carbon_v68_slack_1p",    "v68",      0, 4),
        ("carbon_v68_causal4p_R3", "v68",      0, 10),
        ("v70_L2_0B_unadj_1p",     "v70_0b",   V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_FAST_SIMD, 0),
        ("v70_L3_174B_unadj_1p",   "v70_174b", V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_FAST_SIMD, 0),
        ("v70_L3_99B_box01_sg1p",  "v70_99b",  V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_SLACK_GUARD | V70_FLAG_NIBBLE_CROSS | V70_FLAG_FAST_SIMD, 0),
        ("v70_L3_174B_box01_1p",   "v70_174b", V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_FAST_SIMD, 0),
        ("v70_L3_174B_box01_c2p",  "v70_174b", V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_SLACK_GUARD | V70_FLAG_FAST_SIMD, 1),
    ]
    # Pre-seal all groups (and build tmp dense disk store ONLY to hold dense buffer, skip_disk_io=1)
    rng = np.random.default_rng(seed)
    all_samples = {m[0]: [] for m in methods}
    case_meds   = {m[0]: [] for m in methods}
    bytes_tot   = {m[0]: 0 for m in methods}
    pblk_tot    = {m[0]: 0 for m in methods}

    m68 = np.zeros(10, dtype=np.int32); m70 = np.zeros(8, dtype=np.int32)
    fb = np.zeros(4, dtype=np.int32); fin = np.zeros(4, dtype=np.int32)
    yout = np.zeros((3, 64), dtype=np.float64); bhi = np.zeros(3, dtype=np.float64); ns = ct.c_longlong(0)
    info4 = np.zeros(4, dtype=np.int32); dblks = ct.c_int(0)

    with tempfile.TemporaryDirectory(prefix="v70_cpu_") as tmpd:
        for gi, g in enumerate(groups):
            H, P, T = g["H"], g["P"], g["T"]
            K, V, Q = g["K"], g["V"], g["Q"]
            pk68  = l68.v68_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data)
            pk0   = l70.v70_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data, V70_FLAG_SPEC_CERT | V70_FLAG_FAST_SIMD)
            pk174 = l70.v70_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data, V70_FLAG_SPEC_CERT | V70_FLAG_CROSS_GRAM | V70_FLAG_FAST_SIMD)
            pk99  = l70.v70_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data, V70_FLAG_SPEC_CERT | V70_FLAG_CROSS_GRAM | V70_FLAG_NIBBLE_CROSS | V70_FLAG_FAST_SIMD)
            st_d  = l70.v70_open_disk_store(f"{tmpd}/g{gi}.bin".encode(), pk174, P, 0, 0, f"{tmpd}/d{gi}.bin".encode(), T, K.ctypes.data, V.ctypes.data, info4.ctypes.data)
            pks = {"v68": pk68, "v70_0b": pk0, "v70_174b": pk174, "v70_99b": pk99}

            for tau in (0.05, 0.10, 0.15):
                per_m = {m[0]: [] for m in methods}
                # 1 warmup rep + `reps` paired shuffled reps!
                for rep in range(reps + 1):
                    order = list(range(len(methods)))
                    rng.shuffle(order)
                    for mi in order:
                        mname, kind, fl, pid = methods[mi]
                        if kind == "dense":
                            dt_ns = l70.v70_timed_dense_disk(st_d, H, Q.ctypes.data, V70_FLAG_FAST_SIMD, 1, yout.ctypes.data, ct.byref(dblks))
                            check_cond(dt_ns > 0, "dense cpu fail")
                            us = dt_ns / 1000.0
                            tb = T * 64 * 4; pb = int(dblks.value)
                        elif kind == "v68":
                            rc = l68.v68_route_online(pk68, H, P, Q.ctypes.data, tau, pid, 8.0, 24.0, 20.0, 28.0, 0, 32, 1,
                                                      m68.ctypes.data, fb.ctypes.data, fin.ctypes.data, yout.ctypes.data, bhi.ctypes.data, ct.byref(ns))
                            check_cond(rc == 0, "v68 cpu fail")
                            us = ns.value / 1000.0; tb = int(m68[0]); pb = int(m68[4])
                        else:
                            rc = l70.v70_route_online(pks[kind], H, P, Q.ctypes.data, tau, fl, pid, 8.0, 24.0, 20.0, 12.0, 0,
                                                      m70.ctypes.data, fb.ctypes.data, fin.ctypes.data, yout.ctypes.data, bhi.ctypes.data, ct.byref(ns))
                            check_cond(rc == 0, "v70 cpu fail")
                            us = ns.value / 1000.0; tb = int(m70[0]); pb = int(m70[5])
                        if rep > 0:
                            per_m[mname].append(us)
                            if rep == 1:
                                bytes_tot[mname] += tb; pblk_tot[mname] += pb
                for mname, _, _, _ in methods:
                    all_samples[mname].extend(per_m[mname])
                    case_meds[mname].append(float(np.median(per_m[mname])))

            l70.v70_close_disk_store(st_d)
            l68.v68_release_packets(pk68); l70.v70_release_packets(pk0); l70.v70_release_packets(pk174); l70.v70_release_packets(pk99)

    out = {}
    for mname, _, _, _ in methods:
        s = summarize(all_samples[mname], case_meds[mname])
        s["total_bytes"] = bytes_tot[mname]
        s["paired_v_blocks"] = pblk_tot[mname]
        out[mname] = s
    return out

def run_odirect_track(l68, l70, groups, sep_align: bool, skip_stage0: bool, reps: int, seed: int) -> Dict[str, Any]:
    # Tuple: (name, kind, flags, policy_id, io_uring_bit)
    # CRITICAL: Every single method gets its OWN dedicated NVMe file per group (ZERO shared-file NVMe controller cache bias!)
    methods = [
        ("dense_bf16_odirect",          "dense",    0, 0, 0),
        ("carbon_v68_slack_1p_qd1",     "v68",      0, 4, 0),
        ("carbon_v68_causal4p_qd1",     "v68",      0, 10, 0),
        ("v70_L2_0B_unadj_qd1",         "v70_0b",   V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_FAST_SIMD, 0, 0),
        ("v70_L3_174B_box01_qd1",       "v70_174b", V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_FAST_SIMD, 0, 0),
        ("v70_L3_99B_box01_sg_qd1",     "v70_99b",  V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_SLACK_GUARD | V70_FLAG_NIBBLE_CROSS | V70_FLAG_FAST_SIMD, 0, 0),
        ("v70_L2_0B_unadj_uring",       "v70_0b",   V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_FAST_SIMD, 0, 2),
        ("v70_L3_174B_box01_uring",     "v70_174b", V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_FAST_SIMD, 0, 2),
        ("v70_L3_99B_box01_sg_uring",   "v70_99b",  V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_SLACK_GUARD | V70_FLAG_NIBBLE_CROSS | V70_FLAG_FAST_SIMD, 0, 2),
    ]
    if skip_stage0:
        methods = [m for m in methods if m[1] != "v68"]

    rng = np.random.default_rng(seed)
    all_samples  = {m[0]: [] for m in methods}
    case_meds    = {m[0]: [] for m in methods}
    syscalls_tot = {m[0]: 0 for m in methods}
    s0_blks_tot  = {m[0]: 0 for m in methods}
    v_blks_tot   = {m[0]: 0 for m in methods}
    bytes_tot    = {m[0]: 0 for m in methods}

    io4 = np.zeros(4, dtype=np.int32); io5 = np.zeros(5, dtype=np.int32)
    info4 = np.zeros(4, dtype=np.int32); used_d68 = ct.c_int(0); dblks = ct.c_int(0)
    yout = np.zeros((3, 64), dtype=np.float64)
    o_direct_confirmed = True

    nvme_tmp = V70_DIR / "tmp_nvme_bench"
    nvme_tmp.mkdir(exist_ok=True)
    try:
        # Dedicated file per (method, group) -> ZERO cross-method NVMe cache sharing!
        group_pkts = []
        method_stores = {}  # (mi, gi) -> store_ptr
        for gi, g in enumerate(groups):
            H, P, T = g["H"], g["P"], g["T"]
            K, V, Q = g["K"], g["V"], g["Q"]
            pk68  = l68.v68_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data)
            pk0   = l70.v70_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data, V70_FLAG_SPEC_CERT | V70_FLAG_FAST_SIMD)
            pk174 = l70.v70_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data, V70_FLAG_SPEC_CERT | V70_FLAG_CROSS_GRAM | V70_FLAG_FAST_SIMD)
            pk99  = l70.v70_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data, V70_FLAG_SPEC_CERT | V70_FLAG_CROSS_GRAM | V70_FLAG_NIBBLE_CROSS | V70_FLAG_FAST_SIMD)
            pks = {"v68": pk68, "v70_0b": pk0, "v70_174b": pk174, "v70_99b": pk99}
            group_pkts.append((g, pks))
            for mi, (mname, kind, fl, pid, ub) in enumerate(methods):
                fpath = str(nvme_tmp / f"m{mi}_g{gi}.bin").encode()
                if kind == "dense":
                    dpath = str(nvme_tmp / f"dns_m{mi}_g{gi}.bin").encode()
                    st = l70.v70_open_disk_store(fpath, pk174, P, int(sep_align), 1, dpath, T, K.ctypes.data, V.ctypes.data, info4.ctypes.data)
                    if info4[0] != 1: o_direct_confirmed = False
                elif kind == "v68":
                    st = l68.v68_open_disk_store(fpath, pk68, P, int(sep_align), 1, ct.byref(used_d68))
                    if used_d68.value != 1: o_direct_confirmed = False
                else:
                    st = l70.v70_open_disk_store(fpath, pks[kind], P, int(sep_align), 1, None, 0, None, None, info4.ctypes.data)
                    if info4[0] != 1: o_direct_confirmed = False
                method_stores[(mi, gi)] = st

        check_cond(o_direct_confirmed, "O_DIRECT was not active on NVMe tmp files!")

        cases = [(gi, tau) for gi in range(len(groups)) for tau in (0.05, 0.10, 0.15)]
        per_case = {(m[0], ci): [] for m in methods for ci in range(len(cases))}

        for rep in range(reps + 1):
            c_order = list(range(len(cases)))
            rng.shuffle(c_order)
            for ci in c_order:
                gi, tau = cases[ci]
                g, pks = group_pkts[gi]
                H, P, T, Q = g["H"], g["P"], g["T"], g["Q"]
                m_order = list(range(len(methods)))
                rng.shuffle(m_order)
                for mi in m_order:
                    mname, kind, fl, pid, ub = methods[mi]
                    st_ptr = method_stores[(mi, gi)]
                    if kind == "dense":
                        dt_ns = l70.v70_timed_dense_disk(st_ptr, H, Q.ctypes.data, V70_FLAG_FAST_SIMD, 0, yout.ctypes.data, ct.byref(dblks))
                        check_cond(dt_ns > 0, "dense odirect fail")
                        us = dt_ns / 1000.0; tb = T * 64 * 4; sc = 1; s0b = 0; vb = int(dblks.value)
                    elif kind == "v68":
                        dt_ns = l68.v68_timed_disk_route(st_ptr, pks["v68"], H, P, Q.ctypes.data, tau, pid, 8.0, 24.0, 20.0, 28.0, int(sep_align), io4.ctypes.data)
                        check_cond(dt_ns > 0, "v68 odirect fail")
                        us = dt_ns / 1000.0; tb = int(io4[0]); sc = int(io4[2]); s0b = 0; vb = int(io4[3])
                    else:
                        io_mode = (1 if skip_stage0 else 0) | ub
                        dt_ns = l70.v70_timed_disk_route(st_ptr, pks[kind], H, P, Q.ctypes.data, tau, fl, pid, 8.0, 24.0, 20.0, 12.0, io_mode, io5.ctypes.data)
                        check_cond(dt_ns > 0, "v70 odirect fail")
                        us = dt_ns / 1000.0; tb = int(io5[0]); sc = int(io5[2]); s0b = int(io5[3]); vb = int(io5[4])
                    if rep > 0:
                        per_case[(mname, ci)].append(us)
                        all_samples[mname].append(us)
                        if rep == 1:
                            bytes_tot[mname] += tb; syscalls_tot[mname] += sc
                            s0_blks_tot[mname] += s0b; v_blks_tot[mname] += vb

        for mname, _, _, _, _ in methods:
            for ci in range(len(cases)):
                case_meds[mname].append(float(np.median(per_case[(mname, ci)])))

        for (mi, gi), st_ptr in method_stores.items():
            if methods[mi][1] == "v68": l68.v68_close_disk_store(st_ptr)
            else: l70.v70_close_disk_store(st_ptr)
        for g, pks in group_pkts:
            l68.v68_release_packets(pks["v68"])
            l70.v70_release_packets(pks["v70_0b"])
            l70.v70_release_packets(pks["v70_174b"])
            l70.v70_release_packets(pks["v70_99b"])
    finally:
        for f in nvme_tmp.glob("*.bin"):
            try: f.unlink()
            except OSError: pass
        try: nvme_tmp.rmdir()
        except OSError: pass

    out = {"o_direct_confirmed": o_direct_confirmed, "separate_align": sep_align, "dram_resident_stage0": skip_stage0, "methods": {}}
    for mname, _, _, _, _ in methods:
        s = summarize(all_samples[mname], case_meds[mname])
        s["total_bytes"] = bytes_tot[mname]
        s["pread_syscalls"] = syscalls_tot[mname]
        s["stage0_4k_blocks"] = s0_blks_tot[mname]
        s["v_4k_blocks"] = v_blks_tot[mname]
        out["methods"][mname] = s
    return out

def main() -> int:
    out_path = Path(sys.argv[1]) if len(sys.argv) >= 2 else (V70_DIR / "results" / "v70_benchmark_receipt.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    l68, l70 = load_libs()
    archive, unseen = load_groups()

    orig_aff = os.sched_getaffinity(0)
    # Pinned to P-core cpu0
    os.sched_setaffinity(0, {0})
    cpu_arch_pin   = run_cpu_track(l68, l70, archive, reps=7, seed=14101)
    cpu_unseen_pin = run_cpu_track(l68, l70, unseen,  reps=9, seed=14102)
    nvme_arch_pair_pin   = run_odirect_track(l68, l70, archive, sep_align=False, skip_stage0=False, reps=5, seed=14103)
    nvme_arch_sep_pin    = run_odirect_track(l68, l70, archive, sep_align=True,  skip_stage0=False, reps=5, seed=14104)
    nvme_unseen_pair_pin = run_odirect_track(l68, l70, unseen,  sep_align=False, skip_stage0=False, reps=7, seed=14105)
    nvme_unseen_sep_pin  = run_odirect_track(l68, l70, unseen,  sep_align=True,  skip_stage0=False, reps=7, seed=14106)
    nvme_dram_s0_arch    = run_odirect_track(l68, l70, archive, sep_align=False, skip_stage0=True,  reps=5, seed=14107)
    nvme_dram_s0_unseen  = run_odirect_track(l68, l70, unseen,  sep_align=False, skip_stage0=True,  reps=7, seed=14108)

    # Unpinned OS default scheduling check (hybrid i9-14900K P/E-core tail audit)
    os.sched_setaffinity(0, orig_aff)
    nvme_unseen_pair_unpin = run_odirect_track(l68, l70, unseen, sep_align=False, skip_stage0=False, reps=7, seed=14109)

    receipt = {
        "gate": "Wave141_V70_UnifiedLantern_Bench",
        "host": "node-b_i9_14900K_local_NVMe_O_DIRECT",
        "cpu_pinned_cpu0": {"archive_54": cpu_arch_pin, "unseen_12": cpu_unseen_pin},
        "odirect_cold_start_pinned_cpu0": {
            "archive_54_paired4k": nvme_arch_pair_pin,
            "archive_54_separate4k": nvme_arch_sep_pin,
            "unseen_12_paired4k": nvme_unseen_pair_pin,
            "unseen_12_separate4k": nvme_unseen_sep_pin,
        },
        "odirect_dram_stage0_pinned_cpu0": {
            "archive_54_paired4k": nvme_dram_s0_arch,
            "unseen_12_paired4k": nvme_dram_s0_unseen,
        },
        "odirect_unpinned_tail_audit": {"unseen_12_paired4k": nvme_unseen_pair_unpin},
    }
    out_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def pr_tab(title, d, is_io=False):
        print(f"\n=== {title} ===")
        m = d["methods"] if is_io else d
        for k, v in m.items():
            if is_io:
                print(f"  {k:24s}: sumMed={v['sum_case_medians_us']:8.1f} avg={v['avg_case_median_us']:6.1f} p50={v['p50_us']:6.1f} p95={v['p95_us']:6.1f} max={v['max_us']:7.1f} us | sys={v['pread_syscalls']:3d} s0b={v['stage0_4k_blocks']:3d} vb={v['v_4k_blocks']:3d}")
            else:
                print(f"  {k:24s}: sumMed={v['sum_case_medians_us']:8.1f} avg={v['avg_case_median_us']:6.1f} p50={v['p50_us']:6.1f} p95={v['p95_us']:6.1f} max={v['max_us']:7.1f} us | pblk={v['paired_v_blocks']:4d} totB={v['total_bytes']:10,d}")

    pr_tab("WARM CPU (Pinned cpu0) — Archive 54", cpu_arch_pin)
    pr_tab("WARM CPU (Pinned cpu0) — Unseen 12", cpu_unseen_pin)
    pr_tab("O_DIRECT NVMe Cold-Start Paired4K (Pinned cpu0) — Archive 54", nvme_arch_pair_pin, True)
    pr_tab("O_DIRECT NVMe Cold-Start Separate4K (Pinned cpu0) — Archive 54", nvme_arch_sep_pin, True)
    pr_tab("O_DIRECT NVMe Cold-Start Paired4K (Pinned cpu0) — Unseen 12", nvme_unseen_pair_pin, True)
    pr_tab("O_DIRECT NVMe Cold-Start Separate4K (Pinned cpu0) — Unseen 12", nvme_unseen_sep_pin, True)
    pr_tab("O_DIRECT NVMe DRAM-Resident Stage-0 Paired4K (Pinned cpu0) — Archive 54", nvme_dram_s0_arch, True)
    pr_tab("O_DIRECT NVMe DRAM-Resident Stage-0 Paired4K (Pinned cpu0) — Unseen 12", nvme_dram_s0_unseen, True)
    pr_tab("O_DIRECT NVMe Cold-Start Paired4K (UNPINNED hybrid audit) — Unseen 12", nvme_unseen_pair_unpin, True)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
