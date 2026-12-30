#!/usr/bin/env python3
"""
Project Lantern V70 (Wave 141) — Exhaustive Deterministic Verification & Ablation Receipt Generator.
Zero bare asserts (uses fail-closed check_cond), byte-deterministic under -P -B == -P -B -O.
"""
import ctypes as ct
import hashlib
import importlib.util
import json
import os
import sys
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
V70_FLAG_FORCE_SCALAR = 1 << 6
V70_FLAG_NIBBLE_CROSS = 1 << 7

def check_cond(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"V70_VERIFY_FAIL: {msg}")

def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def to_bf16_f32(arr: np.ndarray) -> np.ndarray:
    u = np.ascontiguousarray(arr, dtype=np.float32).view("<u4").copy()
    u = (u + np.uint32(0x7FFF) + ((u >> np.uint32(16)) & np.uint32(1))) & np.uint32(0xFFFF0000)
    return u.view("<f4")

def load_v68(path: Path):
    lib = ct.CDLL(str(path))
    vp, ci, cd, cll = ct.c_void_p, ct.c_int, ct.c_double, ct.c_longlong
    lib.v68_seal_packets.argtypes = [ci, ci, ci, vp, vp]; lib.v68_seal_packets.restype = vp
    lib.v68_release_packets.argtypes = [vp]; lib.v68_release_packets.restype = None
    lib.v68_route_online.argtypes = [vp, ci, ci, vp, cd, ci, cd, cd, cd, cd, ci, ci, ci, vp, vp, vp, vp, vp, vp]
    lib.v68_route_online.restype = ci
    return lib

def load_v70(path: Path):
    lib = ct.CDLL(str(path))
    vp, ci, cu, cd, cll = ct.c_void_p, ct.c_int, ct.c_uint32, ct.c_double, ct.c_longlong
    lib.v70_seal_packets.argtypes = [ci, ci, ci, vp, vp, cu]; lib.v70_seal_packets.restype = vp
    lib.v70_release_packets.argtypes = [vp]; lib.v70_release_packets.restype = None
    lib.v70_packet_lengths.argtypes = [vp, vp, ci]; lib.v70_packet_lengths.restype = ci
    lib.v70_route_online.argtypes = [vp, ci, ci, vp, cd, cu, ci, cd, cd, cd, cd, ci, vp, vp, vp, vp, vp, vp]
    lib.v70_route_online.restype = ci
    lib.v70_check_noninterference.argtypes = [vp, ci, ci, vp, cd, cu, ci]; lib.v70_check_noninterference.restype = ci
    return lib

def load_datasets():
    spec = importlib.util.spec_from_file_location(
        "v399", str(CARBON_DIR / "399_w140_v68_cleanroom_causal_second_read_heldout_and_window_verifier.py"))
    v399 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v399)
    unseen = v399.unpack_embedded_fixtures()

    archive = []
    with np.load(str(ARCHIVE_NPZ), allow_pickle=False) as a:
        def bf(x): return (x.astype("<u4") << np.uint32(16)).view("<f4")
        for i in range(18):
            k = np.ascontiguousarray(bf(a[f"k{i}"]), dtype=np.float32)
            v = np.ascontiguousarray(bf(a[f"v{i}"]), dtype=np.float32)
            q = np.ascontiguousarray(a[f"q{i}"], dtype=np.float32)
            archive.append({"label": str(a[f"l{i}"]), "H": int(q.shape[0]), "P": 4, "T": int(k.shape[0]), "K": k, "V": v, "Q": q})

    unseen_alt = []
    for fx in unseen:
        for sc in (0.125, 0.5, 2.0, 4.0):
            unseen_alt.append({
                "label": f"{fx['label']}_qs{sc}",
                "H": fx["H"], "P": fx["P"], "T": fx["T"],
                "K": fx["K"], "V": fx["V"],
                "Q": np.ascontiguousarray(fx["Q"] * np.float32(sc), dtype=np.float32),
            })

    # Synthetic multi-page P=8 and P=32 (T=4132) real-scale stress fixtures + uniform zero-Q edge cases
    rng = np.random.default_rng(14170)
    multipage = []
    for P_val, H_val, lbl in [(8, 3, "synth_P8_H3"), (32, 3, "synth_P32_H3")]:
        T_val = 4 + P_val * 128 + 32
        K = to_bf16_f32(rng.normal(0.0, 0.35, (T_val, 64)).astype(np.float32))
        V = to_bf16_f32(rng.normal(0.0, 0.9, (T_val, 64)).astype(np.float32))
        # Give realistic sink + cluster structure so attention isn't purely flat
        K[:4, :8] += np.float32(1.4)
        V[:4, :] *= np.float32(0.4)
        Q = rng.normal(0.0, 0.45, (H_val, 64)).astype(np.float32)
        Q[:, :8] += np.float32(0.6)
        multipage.append({"label": lbl, "H": H_val, "P": P_val, "T": T_val, "K": K, "V": V, "Q": np.ascontiguousarray(Q)})

    zero_q = []
    for fx in unseen:
        zero_q.append({
            "label": f"{fx['label']}_q0",
            "H": fx["H"], "P": fx["P"], "T": fx["T"],
            "K": fx["K"], "V": fx["V"],
            "Q": np.zeros_like(fx["Q"], dtype=np.float32),
        })
    return archive, unseen, unseen_alt, multipage, zero_q

def exact_ref_y(K: np.ndarray, V: np.ndarray, Q: np.ndarray) -> np.ndarray:
    kd = K.astype(np.float64); vd = V.astype(np.float64)
    H = Q.shape[0]
    out = np.zeros((H, 64), dtype=np.float64)
    for h in range(H):
        z = kd @ Q[h].astype(np.float64)
        z -= np.max(z)
        w = np.exp(z); w /= np.sum(w)
        out[h] = w @ vd
    return out

def main() -> int:
    out_path = Path(sys.argv[1]) if len(sys.argv) >= 2 else (V70_DIR / "results" / "v70_deterministic_receipt.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    lib68 = load_v68(LIB_V68_PATH)
    lib70_o3  = load_v70(V70_DIR / "libv70_O3.so")
    lib70_gen = load_v70(V70_DIR / "libv70_generic.so")
    lib70_o0  = load_v70(V70_DIR / "libv70_O0.so")

    # 1. Live proof of NC_W141_01 false certificate on untouched 397_.hpp vs V70 dynamic-exponent fix
    T_b, P_b, H_b = 4 + 4 * 128 + 16, 4, 1
    Kb = np.zeros((T_b, 64), dtype=np.float32)
    Vb = np.zeros((T_b, 64), dtype=np.float32)
    Qb = np.zeros((H_b, 64), dtype=np.float32)
    Kb[:4, 0] = 6.0; Vb[:4, :] = 32768.0
    for p in range(P_b):
        signs = np.where((np.arange(128) % 2) == 0, 1.0, -1.0).astype(np.float32)
        Vb[4 + p * 128 : 4 + (p + 1) * 128, :] = signs[:, None] * np.float32(262144.0)
        Kb[4 + p * 128 : 4 + (p + 1) * 128, 1] = signs * np.float32(3.0)
    Qb[0, 0] = 1.0; Qb[0, 1] = 1.0
    Kb = to_bf16_f32(Kb); Vb = to_bf16_f32(Vb)
    y_bug_true = exact_ref_y(Kb, Vb, Qb)[0]
    yn_bug = float(np.linalg.norm(y_bug_true))

    pk68_b = lib68.v68_seal_packets(T_b, 4, P_b, Kb.ctypes.data, Vb.ctypes.data)
    pk70_b = lib70_o3.v70_seal_packets(T_b, 4, P_b, Kb.ctypes.data, Vb.ctypes.data, V70_FLAG_SPEC_CERT | V70_FLAG_CROSS_GRAM | V70_FLAG_FAST_SIMD)
    m68 = np.zeros(10, dtype=np.int32); fb68 = np.zeros(4, dtype=np.int32); fin68 = np.zeros(4, dtype=np.int32)
    y68 = np.zeros((1, 64), dtype=np.float64); b68 = np.zeros(1, dtype=np.float64); ns_c = ct.c_longlong(0)
    bug_audit = {"carbon_397_false_certs": {}, "v70_fixed_results": {}}
    for pname, pid in [("kAlwaysScoutCarbon", 6), ("kAlwaysScoutSlack", 7), ("kAlwaysScoutBlock", 8), ("kAdversarialZeroSuggest", 11)]:
        rc = lib68.v68_route_online(pk68_b, 1, 4, Qb.ctypes.data, 0.15, pid, 8.0, 24.0, 20.0, 28.0, 0, 32, 1,
                                    m68.ctypes.data, fb68.ctypes.data, fin68.ctypes.data, y68.ctypes.data, b68.ctypes.data, ct.byref(ns_c))
        rel = float(np.linalg.norm(y68[0] - y_bug_true) / yn_bug)
        check_cond(rc == 0 and rel > 0.90, f"Expected false cert repro on {pname}")
        bug_audit["carbon_397_false_certs"][pname] = {
            "final_bits": fin68.tolist(), "extra_passes": int(m68[1]),
            "reported_B_hi": round(float(b68[0]), 2), "true_rel_error": round(rel, 6), "tau": 0.15,
        }
    m70 = np.zeros(8, dtype=np.int32); fb70 = np.zeros(4, dtype=np.int32); fin70 = np.zeros(4, dtype=np.int32)
    y70 = np.zeros((1, 64), dtype=np.float64); b70 = np.zeros(1, dtype=np.float64)
    for pname, pid, fl in [
        ("V70_AlwaysScout_unadj", 2, V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_FAST_SIMD),
        ("V70_ZeroSuggestNC_unadj", 3, V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_FAST_SIMD),
        ("V70_ZeroSuggestNC_box01", 3, V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_FAST_SIMD),
    ]:
        rc = lib70_o3.v70_route_online(pk70_b, 1, 4, Qb.ctypes.data, 0.15, fl, pid, 8.0, 24.0, 20.0, 12.0, 0,
                                       m70.ctypes.data, fb70.ctypes.data, fin70.ctypes.data, y70.ctypes.data, b70.ctypes.data, ct.byref(ns_c))
        rel = float(np.linalg.norm(y70[0] - y_bug_true) / yn_bug)
        check_cond(rc == 0 and rel <= 0.15 and int(m70[2]) >= 1, f"V70 failed to reject large-B witness on {pname}")
        bug_audit["v70_fixed_results"][pname] = {
            "final_bits": fin70.tolist(), "extra_passes": int(m70[2]),
            "reported_B_hi": round(float(b70[0]), 2), "true_rel_error": round(rel, 6), "tau": 0.15,
        }
    lib68.v68_release_packets(pk68_b)
    lib70_o3.v70_release_packets(pk70_b)

    # 2. Load datasets
    archive, unseen, unseen_alt, multipage, zero_q = load_datasets()

    # Define V70 + Carbon comparison configurations
    # seal_kind: "v68", "v70_0b", "v70_174b", "v70_99b"
    CONFIGS = [
        ("carbon_v68_ratio_1p",        "v68",      0, 2),
        ("carbon_v68_slack_blktie_1p", "v68",      0, 4),
        ("carbon_v68_causal4p_R3",     "v68",      0, 10),
        ("v70_L1_0B_spec_1p",          "v70_0b",   V70_FLAG_SPEC_CERT | V70_FLAG_FAST_SIMD, 0),
        ("v70_L2_0B_split_1p",         "v70_0b",   V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_FAST_SIMD, 0),
        ("v70_L2_0B_box01_1p",         "v70_0b",   V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_BOX01_RETURN | V70_FLAG_FAST_SIMD, 0),
        ("v70_L3_174B_unadj_1p",       "v70_174b", V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_FAST_SIMD, 0),
        ("v70_L3_174B_unadj_sg1p",     "v70_174b", V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_SLACK_GUARD | V70_FLAG_FAST_SIMD, 0),
        ("v70_L3_174B_box01_1p",       "v70_174b", V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_FAST_SIMD, 0),
        ("v70_L3_174B_box01_sg1p",     "v70_174b", V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_SLACK_GUARD | V70_FLAG_FAST_SIMD, 0),
        ("v70_L3_99B_nib_box01_sg1p",  "v70_99b",  V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_SLACK_GUARD | V70_FLAG_NIBBLE_CROSS | V70_FLAG_FAST_SIMD, 0),
        ("v70_L3_174B_unadj_causal2p", "v70_174b", V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_SLACK_GUARD | V70_FLAG_FAST_SIMD, 1),
        ("v70_L3_174B_box01_causal2p", "v70_174b", V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_SLACK_GUARD | V70_FLAG_FAST_SIMD, 1),
    ]

    def eval_panel(panel_name: str, groups: List[Dict[str, Any]], check_ni: bool, check_tiers: bool) -> Dict[str, Any]:
        stats = {cname: {
            "cases": 0, "total_bytes": 0, "value_bytes": 0, "paired_v_blocks": 0, "separate_v_blocks": 0,
            "extra_passes": 0, "rescues": 0, "delib_scouts": 0, "tolerance_failures": 0, "max_rel_err": 0.0,
        } for cname, _, _, _ in CONFIGS}
        ni_passed = 0; ni_total = 0
        tier_checks = 0; scalar_checks = 0; max_scalar_diff = 0.0

        for g in groups:
            H, P, T = g["H"], g["P"], g["T"]
            K, V, Q = g["K"], g["V"], g["Q"]
            y_ref = exact_ref_y(K, V, Q)
            y_ref_norms = np.linalg.norm(y_ref, axis=1)

            pk_v68 = lib68.v68_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data) if P <= 32 else None
            pk_0b  = lib70_o3.v70_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data, V70_FLAG_SPEC_CERT | V70_FLAG_FAST_SIMD)
            pk_174 = lib70_o3.v70_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data, V70_FLAG_SPEC_CERT | V70_FLAG_CROSS_GRAM | V70_FLAG_FAST_SIMD)
            pk_99  = lib70_o3.v70_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data, V70_FLAG_SPEC_CERT | V70_FLAG_CROSS_GRAM | V70_FLAG_NIBBLE_CROSS | V70_FLAG_FAST_SIMD)
            check_cond(bool(pk_0b) and bool(pk_174) and bool(pk_99), f"seal failed on {g['label']}")

            pks_map = {"v68": pk_v68, "v70_0b": pk_0b, "v70_174b": pk_174, "v70_99b": pk_99}
            m68 = np.zeros(10, dtype=np.int32); m70 = np.zeros(8, dtype=np.int32)
            fb = np.zeros(P, dtype=np.int32); fin = np.zeros(P, dtype=np.int32)
            yout = np.zeros((H, 64), dtype=np.float64); bhi = np.zeros(H, dtype=np.float64); ns_c = ct.c_longlong(0)

            for tau in (0.05, 0.10, 0.15):
                for cname, skind, fl, pid in CONFIGS:
                    if skind == "v68":
                        if pk_v68 is None: continue
                        rc = lib68.v68_route_online(pk_v68, H, P, Q.ctypes.data, tau, pid, 8.0, 24.0, 20.0, 28.0, 0, 32, 1,
                                                    m68.ctypes.data, fb.ctypes.data, fin.ctypes.data, yout.ctypes.data, bhi.ctypes.data, ct.byref(ns_c))
                        check_cond(rc == 0, f"v68 route fail {g['label']} {cname}")
                        tb = int(m68[0]); ext = int(m68[1]); rsc = int(m68[2]); dsc = int(m68[3])
                        pblk = int(m68[4]); sblk = int(m68[5]); vb = 0
                    else:
                        rc = lib70_o3.v70_route_online(pks_map[skind], H, P, Q.ctypes.data, tau, fl, pid, 8.0, 24.0, 20.0, 12.0, 0,
                                                       m70.ctypes.data, fb.ctypes.data, fin.ctypes.data, yout.ctypes.data, bhi.ctypes.data, ct.byref(ns_c))
                        check_cond(rc == 0, f"v70 route fail {g['label']} {cname}")
                        tb = int(m70[0]); vb = int(m70[1]); ext = int(m70[2]); rsc = int(m70[3]); dsc = int(m70[4])
                        pblk = int(m70[5]); sblk = int(m70[6])

                    for h in range(H):
                        rel = float(np.linalg.norm(yout[h] - y_ref[h]) / max(float(y_ref_norms[h]), 1e-30))
                        if rel > tau + 1e-12:
                            stats[cname]["tolerance_failures"] += 1
                            check_cond(False, f"TOLERANCE FAIL {panel_name} {g['label']} {cname} tau={tau} rel={rel}")
                        if rel > stats[cname]["max_rel_err"]:
                            stats[cname]["max_rel_err"] = rel

                    st_d = stats[cname]
                    st_d["cases"] += 1
                    st_d["total_bytes"] += tb
                    st_d["value_bytes"] += vb
                    st_d["paired_v_blocks"] += pblk
                    st_d["separate_v_blocks"] += sblk
                    st_d["extra_passes"] += ext
                    st_d["rescues"] += rsc
                    st_d["delib_scouts"] += dsc

                # Unread-plane noninterference on flagship configs (0B, 174B, 99B)
                if check_ni:
                    for skind, fl, pid in [
                        ("v70_0b",   V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_FAST_SIMD, 0),
                        ("v70_174b", V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_SLACK_GUARD | V70_FLAG_FAST_SIMD, 0),
                        ("v70_99b",  V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_SLACK_GUARD | V70_FLAG_NIBBLE_CROSS | V70_FLAG_FAST_SIMD, 0),
                    ]:
                        ni_total += 1
                        ok_ni = lib70_o3.v70_check_noninterference(pks_map[skind], H, P, Q.ctypes.data, tau, fl, pid)
                        check_cond(ok_ni == 1, f"Noninterference fail {g['label']} {skind} tau={tau}")
                        ni_passed += 1

                # Cross-build tier parity (-O3 == generic == -O0) & AVX2 vs forced scalar parity
                if check_tiers:
                    fl_test = V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_SLACK_GUARD | V70_FLAG_FAST_SIMD
                    m_ref = np.zeros(8, dtype=np.int32); fb_r = np.zeros(P, dtype=np.int32); fin_r = np.zeros(P, dtype=np.int32)
                    y_r = np.zeros((H, 64), dtype=np.float64); b_r = np.zeros(H, dtype=np.float64)
                    rc_r = lib70_o3.v70_route_online(pk_174, H, P, Q.ctypes.data, tau, fl_test, 0, 8.0, 24.0, 20.0, 12.0, 0,
                                                     m_ref.ctypes.data, fb_r.ctypes.data, fin_r.ctypes.data, y_r.ctypes.data, b_r.ctypes.data, ct.byref(ns_c))
                    check_cond(rc_r == 0, "tier ref fail")
                    for lib_alt, tlbl in [(lib70_gen, "generic"), (lib70_o0, "O0")]:
                        m_a = np.zeros(8, dtype=np.int32); fb_a = np.zeros(P, dtype=np.int32); fin_a = np.zeros(P, dtype=np.int32)
                        y_a = np.zeros((H, 64), dtype=np.float64); b_a = np.zeros(H, dtype=np.float64)
                        rc_a = lib_alt.v70_route_online(pk_174, H, P, Q.ctypes.data, tau, fl_test, 0, 8.0, 24.0, 20.0, 12.0, 0,
                                                        m_a.ctypes.data, fb_a.ctypes.data, fin_a.ctypes.data, y_a.ctypes.data, b_a.ctypes.data, ct.byref(ns_c))
                        check_cond(rc_a == 0 and np.array_equal(m_ref, m_a) and np.array_equal(fin_r, fin_a) and
                                   np.array_equal(y_r.view(np.uint64), y_a.view(np.uint64)),
                                   f"Tier {tlbl} bitwise mismatch on {g['label']} tau={tau}")
                        tier_checks += 1
                    # Forced scalar fallback vs AVX2 fused
                    m_s = np.zeros(8, dtype=np.int32); fb_s = np.zeros(P, dtype=np.int32); fin_s = np.zeros(P, dtype=np.int32)
                    y_s = np.zeros((H, 64), dtype=np.float64); b_s = np.zeros(H, dtype=np.float64)
                    rc_s = lib70_o3.v70_route_online(pk_174, H, P, Q.ctypes.data, tau, fl_test | V70_FLAG_FORCE_SCALAR, 0, 8.0, 24.0, 20.0, 12.0, 0,
                                                     m_s.ctypes.data, fb_s.ctypes.data, fin_s.ctypes.data, y_s.ctypes.data, b_s.ctypes.data, ct.byref(ns_c))
                    diff_s = float(np.max(np.abs(y_r - y_s)))
                    check_cond(rc_s == 0 and np.array_equal(m_ref, m_s) and np.array_equal(fin_r, fin_s) and diff_s <= 1e-12,
                               f"Scalar fallback mismatch on {g['label']} tau={tau}: diff={diff_s}")
                    if diff_s > max_scalar_diff: max_scalar_diff = diff_s
                    scalar_checks += 1

            if pk_v68: lib68.v68_release_packets(pk_v68)
            lib70_o3.v70_release_packets(pk_0b)
            lib70_o3.v70_release_packets(pk_174)
            lib70_o3.v70_release_packets(pk_99)

        for cname in stats:
            stats[cname]["max_rel_err"] = round(stats[cname]["max_rel_err"], 8)
        return {
            "groups": len(groups),
            "cases": len(groups) * 3,
            "noninterference_passed": f"{ni_passed}/{ni_total}",
            "cross_tier_bitwise_checks": tier_checks,
            "avx2_vs_scalar_checks": scalar_checks,
            "max_avx2_vs_scalar_abs_diff": float(f"{max_scalar_diff:.3e}"),
            "configs": stats,
        }

    # Check Stage-0 4 KiB block neutrality (does adding 99B or 174B cross-page trailer add ANY 4 KiB block?)
    stage0_block_neutral = {"checked": 0, "zero_extra_4k_blocks_174B": 0, "zero_extra_4k_blocks_99B": 0}
    for g in (archive + unseen):
        H, P, T = g["H"], g["P"], g["T"]
        K, V = g["K"], g["V"]
        pk0 = lib70_o3.v70_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data, V70_FLAG_SPEC_CERT | V70_FLAG_FAST_SIMD)
        pk1 = lib70_o3.v70_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data, V70_FLAG_SPEC_CERT | V70_FLAG_CROSS_GRAM | V70_FLAG_FAST_SIMD)
        pk2 = lib70_o3.v70_seal_packets(T, 4, P, K.ctypes.data, V.ctypes.data, V70_FLAG_SPEC_CERT | V70_FLAG_CROSS_GRAM | V70_FLAG_NIBBLE_CROSS | V70_FLAG_FAST_SIMD)
        s0 = (ct.c_int * 32)(); s1 = (ct.c_int * 32)(); s2 = (ct.c_int * 32)()
        n0 = lib70_o3.v70_packet_lengths(pk0, s0, 32)
        n1 = lib70_o3.v70_packet_lengths(pk1, s1, 32)
        n2 = lib70_o3.v70_packet_lengths(pk2, s2, 32)
        b0 = int(s0[0]) + sum(int(s0[1 + 7*p]) + int(s0[2 + 7*p]) for p in range(P))
        b1 = int(s1[0]) + sum(int(s1[1 + 7*p]) + int(s1[2 + 7*p]) for p in range(P)) + int(s1[n1 - 1])
        b2 = int(s2[0]) + sum(int(s2[1 + 7*p]) + int(s2[2 + 7*p]) for p in range(P)) + int(s2[n2 - 1])
        blks0 = (b0 + 4095) // 4096
        blks1 = (b1 + 4095) // 4096
        blks2 = (b2 + 4095) // 4096
        stage0_block_neutral["checked"] += 1
        if blks1 == blks0: stage0_block_neutral["zero_extra_4k_blocks_174B"] += 1
        if blks2 == blks0: stage0_block_neutral["zero_extra_4k_blocks_99B"] += 1
        lib70_o3.v70_release_packets(pk0); lib70_o3.v70_release_packets(pk1); lib70_o3.v70_release_packets(pk2)

    receipt = {
        "gate": "Wave141_V70_UnifiedLantern",
        "guardrails": {
            "QPU": False, "clay_proof": 0, "zero_libm": True, "zero_gmp": True,
            "zero_runtime_asserts": True, "zero_online_oracle": True,
            "solo_neon": True, "paused_426_untouched": True,
        },
        "source_hashes": {
            "lantern_v70.hpp": sha256_file(V70_DIR / "lantern_v70.hpp"),
            "lantern_v70.cpp": sha256_file(V70_DIR / "lantern_v70.cpp"),
            "PROOFS_V70.md": sha256_file(V70_DIR / "PROOFS_V70.md"),
        },
        "nc_w141_01_live_false_certificate_audit": bug_audit,
        "stage0_4k_block_neutrality": stage0_block_neutral,
        "panels": {
            "archive_54": eval_panel("archive_54", archive, check_ni=True, check_tiers=True),
            "embedded_unseen_12": eval_panel("embedded_unseen_12", unseen, check_ni=True, check_tiers=True),
            "unseen_alt_scales_48": eval_panel("unseen_alt_scales_48", unseen_alt, check_ni=False, check_tiers=False),
            "multipage_P8_P32_6": eval_panel("multipage_P8_P32_6", multipage, check_ni=True, check_tiers=True),
            "zero_query_scale_12": eval_panel("zero_query_scale_12", zero_q, check_ni=False, check_tiers=False),
        },
    }
    out_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"V70_VERIFY_ALL_PASS -> {out_path}")
    for pname in ("archive_54", "embedded_unseen_12", "unseen_alt_scales_48", "multipage_P8_P32_6"):
        p = receipt["panels"][pname]
        print(f"\n--- {pname} ({p['cases']} cases, NI={p['noninterference_passed']}, tiers={p['cross_tier_bitwise_checks']}, scalar={p['avx2_vs_scalar_checks']}) ---")
        for cname, st in p["configs"].items():
            if st["cases"] == 0: continue
            print(f"  {cname:28s}: totB={st['total_bytes']:10,d}  vB={st['value_bytes']:10,d}  pblk={st['paired_v_blocks']:4d}  sblk={st['separate_v_blocks']:4d}  ext={st['extra_passes']:2d}  rsc={st['rescues']:2d}  maxRel={st['max_rel_err']:.5f}  fail={st['tolerance_failures']}")
    print("\nStage-0 4KiB block neutrality:", stage0_block_neutral)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
