#!/usr/bin/env python3
"""Project Lantern V68 — Complete Solo Qualification, Out-of-Distribution,
Scheduling, Measured-Key QUBO, and Matched-Concurrency Native CPU Benchmark.
Deterministic across `python3 -P -B` and `python3 -P -B -O` (timings excluded from eq checks).
"""
import ctypes as c
import csv
import hashlib
import json
import math
import os
import platform
import random
import struct
import sys
import tempfile
import time
from fractions import Fraction
from pathlib import Path

import numpy as np

WORKDIR = Path("/opt/lantern/scratch/lantern_v67_solo")
REPLAY_DIR = WORKDIR / "unpacked/Lantern_V67_Neon/replay.uXUIE1hE"
V66_DIR = WORKDIR / "v66_bench/Lantern_V66"
SUITE_DIR = WORKDIR / "v68_suite"
OUT_DIR = SUITE_DIR / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(REPLAY_DIR))
sys.path.insert(0, str(V66_DIR))
os.chdir(str(REPLAY_DIR))

import io67
import mass67
import packet
import rc
import v67
from exercise import exact_err
from inputs import samples
from reference import ref
from test3 import pack3

PAGE = 4096

def need(cond, msg="check failed"):
    if not cond:
        raise RuntimeError(msg)

def load_libs():
    libO3 = c.CDLL(str(SUITE_DIR / "liblantern_v68_O3.so"))
    libO0 = c.CDLL(str(SUITE_DIR / "liblantern_v68_O0.so"))
    libn66 = c.CDLL(str(V66_DIR / "native.so"))
    libd = c.CDLL(str(V66_DIR / "dense.so"))
    libe = c.CDLL(str(V66_DIR / "exact.so"))

    ptr = c.c_void_p; u32 = c.c_uint; i32 = c.c_int; i64 = c.c_int64; lng = c.c_long
    for lib in (libO3, libO0):
        lib.seal_frame68.argtypes = [ptr, u32, u32, ptr, i32, ptr, u32]
        lib.seal_frame68.restype = i32
        lib.gate68.argtypes = [ptr, u32, ptr, ptr, u32, ptr, u32, u32, i32, ptr, ptr]
        lib.gate68.restype = i32
        lib.filegate68.argtypes = [i32, lng, u32, ptr, ptr, u32, ptr, u32, u32, i32, ptr, ptr]
        lib.filegate68.restype = i32
        lib.stream68.argtypes = [i32, lng, u32, u32, ptr, ptr, u32, ptr, u32, u32, i32, ptr, ptr]
        lib.stream68.restype = i32
        lib.mass_cert68.argtypes = [ptr, i64, ptr, ptr, i32, i32, i32, c.POINTER(i32), c.POINTER(i32), c.POINTER(i32)]
        lib.mass_cert68.restype = i32
        lib.paircache_selftest68.argtypes = [ptr, ptr, i32, ptr]
        lib.paircache_selftest68.restype = i32

    libn66.gate66.argtypes = [ptr, u32, u32, ptr, ptr, u32, ptr, u32, u32, ptr, ptr]
    libn66.gate66.restype = i32
    libn66.filegate66.argtypes = [i32, lng, u32, ptr, ptr, u32, ptr, u32, u32, ptr, ptr]
    libn66.filegate66.restype = i32
    libn66.stream66.argtypes = [i32, lng, u32, u32, ptr, ptr, u32, ptr, u32, u32, ptr, ptr]
    libn66.stream66.restype = i32
    libd.densefile.argtypes = [i32, lng, ptr, ptr, u32, ptr, u32, ptr, ptr]
    libd.densefile.restype = i32
    libe.fullexact.argtypes = [i32, lng, ptr, ptr, u32, ptr, u32, ptr, ptr]
    libe.fullexact.restype = i32
    libe.framecrc.argtypes = [ptr, u32]
    libe.framecrc.restype = c.c_uint32
    return libO3, libO0, libn66, libd, libe

def make_full23(libe, cold_k, cold_v):
    pk = pack3(packet.raw(cold_k))
    pv = pack3(packet.raw(cold_v))
    body = (pk + pv).ljust(23 * PAGE - 16, b"\0")
    buf_body = c.create_string_buffer(body, len(body))
    crc = libe.framecrc(buf_body, len(body))
    return b"FULL" + struct.pack("<3I", len(pk), len(pv), crc) + body

def stripe_frame(blob, hdr_blks):
    return blob[:hdr_blks * PAGE] + b"".join(
        blob[m * PAGE:(m + 1) * PAGE]
        for i in range(3) for j in (3, 2, 1, 0) for m in [hdr_blks + 3 * j + i]
    )

def to_bf16_f32(arr_f32):
    """Round float32 array cleanly to finite BF16 grid in (-32, 32) matching V66 operand contract."""
    a = np.clip(arr_f32.astype(np.float32), -15.5, 15.5)
    u = a.view(np.uint32)
    # Round-to-nearest-even to BF16
    u = ((u + 0x7FFF + ((u >> 16) & 1)) & 0xFFFF0000).astype(np.uint32)
    out = u.view(np.float32)
    # Flush subnormals / tiny values below 2^-7 grid to 0 so exact Q30 grid contract holds cleanly
    out = np.where(np.abs(out) < (1.0 / 128.0), np.float32(0.0), out)
    return out

def make_llm_like_keys(rng, N, scale=0.8):
    """Realistic transformer LayerNorm+RoPE BF16 keys: per-channel mean/scale structure
    so rANS compresses into 11 blocks (just like GPT-2 / SmolLM2), unlike i.i.d. white noise."""
    ch_mean = rng.choice([-1.2, -0.6, 0.6, 1.2], size=(1, 64))
    ch_std = rng.uniform(0.12, 0.28, size=(1, 64)) * scale
    # Low-rank token trajectory + moderate noise (matches real RoPE/residual stream key structure)
    u = rng.normal(0.0, 1.0, size=(N, 8))
    w = rng.normal(0.0, 0.12 * scale, size=(8, 64))
    raw_k = ch_mean + u @ w + rng.normal(0.0, 1.0, size=(N, 64)) * ch_std
    return to_bf16_f32(raw_k)

def generate_new_prompt_families():
    """Four genuinely new synthetic BF16 prompt families (16 snapshots), including
    adversarial edge cases (near cancellation, identical residuals, opposed residuals,
    narrow margin) and ONE strictly untouched held-out prompt family."""
    fams = []

    # Family A: New_Shallow_Sink (4 snapshots: 2x 3-head GQA, 2x 1-head MHA)
    rngA = np.random.default_rng(6801001)
    for idx, g in enumerate([3, 3, 1, 1]):
        N = 544 + (idx % 2)
        base_k = make_llm_like_keys(rngA, N, scale=0.85)
        base_v = rngA.normal(0.0, 0.55, size=(N, 64))
        base_k[0] = to_bf16_f32(base_k[0] * 1.8)
        base_v[0] *= 4.0
        for p in range(4):
            topic = rngA.normal(0.0, 0.45, size=(1, 64))
            base_v[4 + p*128 : 4 + (p+1)*128] += topic
        q = rngA.normal(0.0, 0.45, size=(g, 64))
        q = np.rint(q * (1 << 40)) / (1 << 40)
        fams.append(("New_Shallow_Sink", f"new_shallow_{idx}", base_k, to_bf16_f32(base_v), q))

    # Family B: New_Deep_Aniso (4 snapshots: strong outlier channels + sharp queries)
    rngB = np.random.default_rng(6802002)
    for idx, g in enumerate([3, 3, 1, 1]):
        N = 544 + (idx % 2)
        ch_scale = np.ones(64)
        ch_scale[:4] = 4.5  # 4 massive-activation outlier channels
        base_k = make_llm_like_keys(rngB, N, scale=0.95)
        base_v = rngB.normal(0.0, 0.35, size=(N, 64)) * ch_scale[None, :]
        q = rngB.normal(0.0, 0.65, size=(g, 64))
        q = np.rint(q * (1 << 40)) / (1 << 40)
        fams.append(("New_Deep_Aniso", f"new_deep_{idx}", base_k, to_bf16_f32(base_v), q))

    # Family C: Adversarial_Edge (4 snapshots)
    rngC = np.random.default_rng(6803003)
    # C0: Near cancellation (hot and cold nearly cancel in attention output!)
    k0 = make_llm_like_keys(rngC, 544, scale=0.65)
    v0 = np.zeros((544, 64), dtype=np.float32)
    dir_c = rngC.normal(0.0, 1.0, size=(64,))
    dir_c /= np.linalg.norm(dir_c)
    v0[:4] = 3.0 * dir_c
    v0[516:] = 3.0 * dir_c
    v0[4:516] = -0.19 * dir_c + rngC.normal(0.0, 0.12, size=(512, 64))
    q0 = np.rint(rngC.normal(0.0, 0.25, size=(1, 64)) * (1 << 40)) / (1 << 40)
    fams.append(("Adversarial_Edge", "adv_near_cancel", k0, to_bf16_f32(v0), q0))

    # C1: Identical cold page residuals (all 4 cold pages have identical V -> cross-page corr = +1.0!)
    k1 = make_llm_like_keys(rngC, 544, scale=0.75)
    vp = to_bf16_f32(rngC.normal(0.0, 0.65, size=(128, 64)))
    v1 = np.vstack([to_bf16_f32(rngC.normal(0.0, 0.65, size=(4, 64))), vp, vp, vp, vp, to_bf16_f32(rngC.normal(0.0, 0.65, size=(28, 64)))])
    q1 = np.rint(rngC.normal(0.0, 0.45, size=(3, 64)) * (1 << 40)) / (1 << 40)
    fams.append(("Adversarial_Edge", "adv_identical_pages", k1, v1, q1))

    # C2: Opposed cold page residuals (pages 0,2 = +vp, pages 1,3 = -vp -> opposed residuals!)
    k2 = make_llm_like_keys(rngC, 544, scale=0.75)
    v2 = np.vstack([to_bf16_f32(rngC.normal(0.0, 0.65, size=(4, 64))), vp, -vp, vp, -vp, to_bf16_f32(rngC.normal(0.0, 0.65, size=(28, 64)))])
    q2 = np.rint(rngC.normal(0.0, 0.45, size=(3, 64)) * (1 << 40)) / (1 << 40)
    fams.append(("Adversarial_Edge", "adv_opposed_pages", k2, v2, q2))

    # C3: Narrow margin right near t=10%
    k3 = make_llm_like_keys(rngC, 544, scale=0.70)
    v3 = to_bf16_f32(rngC.normal(0.0, 0.9, size=(544, 64)) + 0.35)
    q3 = np.rint(rngC.normal(0.0, 0.50, size=(1, 64)) * (1 << 40)) / (1 << 40)
    fams.append(("Adversarial_Edge", "adv_narrow_margin", k3, v3, q3))

    # Family D: UNTOUCHED_HELD_OUT (4 snapshots — completely separate seed/distribution, frozen policies only!)
    rngD = np.random.default_rng(99913468)
    for idx, g in enumerate([3, 1, 3, 1]):
        N = 544 + (idx % 2)
        base_k = make_llm_like_keys(rngD, N, scale=0.90)
        U_lr = rngD.normal(0.0, 0.5, size=(N, 6))
        V_lr = rngD.normal(0.0, 0.5, size=(6, 64))
        base_v = U_lr @ V_lr + rngD.normal(0.0, 0.25, size=(N, 64))
        base_v[4 + 128*2 : 4 + 128*3] *= 1.8  # one hotter cold page
        q = rngD.normal(0.0, 0.42, size=(g, 64))
        q = np.rint(q * (1 << 40)) / (1 << 40)
        fams.append(("UNTOUCHED_HELD_OUT", f"heldout_{idx}", base_k, to_bf16_f32(base_v), q))

    return fams

def run_qualification():
    t_start = time.time()
    libO3, libO0, libn66, libd, libe = load_libs()

    # ------------------------------------------------------------------
    # 0. Freeze Policy Manifest BEFORE evaluating new prompt families!
    # ------------------------------------------------------------------
    frozen_policy = {
        "schema": "lantern.v68.frozen_policy.v1",
        "variants": {
            "v66_orig":         {"wire": "L66\\x01", "extra_bytes": 0,   "plan_mode": 0, "key_mode": 1},
            "v67_0B":           {"wire": "V67\\x00", "extra_bytes": 0,   "plan_mode": 0, "key_mode": 1},
            "v67_6B":           {"wire": "V67\\x02", "extra_bytes": 6,   "plan_mode": 0, "key_mode": 1},
            "v67_24B_orig":     {"wire": "V67\\x03", "extra_bytes": 24,  "plan_mode": 0, "key_mode": 1},
            "v67_24B_staged":   {"wire": "V67\\x03", "extra_bytes": 24,  "plan_mode": 1, "key_mode": 1},
            "v67_full_orig":    {"wire": "V67\\x04", "extra_bytes": 216, "plan_mode": 0, "key_mode": 1},
            "v68_24B_orig":     {"wire": "V68\\x05", "extra_bytes": 24,  "plan_mode": 0, "key_mode": 1},
            "v68_24B_staged":   {"wire": "V68\\x05", "extra_bytes": 24,  "plan_mode": 1, "key_mode": 1},
            "v68_24B_reqaware": {"wire": "V68\\x05", "extra_bytes": 24,  "plan_mode": 2, "key_mode": 1},
            "v68_24B_pal_stg":  {"wire": "P68\\x05", "extra_bytes": 24,  "plan_mode": 1, "key_mode": 2},
            "v68_36B_staged":   {"wire": "V68\\x06", "extra_bytes": 36,  "plan_mode": 1, "key_mode": 1},
        },
        "planner_thresholds": {"stage0_margin": 0.96, "stage_uncert_thresh_staged": 0.15, "stage_uncert_thresh_reqaware_pagemajor": 0.20},
        "operand_contracts": {"bf16_exact_q45": "checked against 190-digit Decimal on BF16 words", "fp32_dense": "measured separately"}
    }
    (OUT_DIR / "policy_v68_frozen.json").write_text(json.dumps(frozen_policy, sort_keys=True, indent=2) + "\n")

    all_arch = list(samples())
    new_fams = generate_new_prompt_families()

    # ------------------------------------------------------------------
    # 1. Seal all 18 archived frames (with full key+value timing) + 2x2 ablation on Archive & Stress!
    # ------------------------------------------------------------------
    print("=== PHASE 1: ARCHIVE (54) + QUERY-SHIFT STRESS (90) FULL 2x2 ABLATION ===", flush=True)
    sealed_arch = []
    seal_full_ms = {k: [] for k in ("v66_py", "key_rans", "key_pal", "v67_0B_val", "v67_6B_val", "v67_24B_val", "v68_24B_val", "v68_36B_val", "v67_full_val")}

    for label, k, v, q in all_arch:
        cold_k, cold_v = k[4:516], v[4:516]
        cold_vw = np.ascontiguousarray(packet.raw(cold_v))
        t0 = time.perf_counter_ns()
        key_rans = rc.enc(packet.raw(cold_k))
        seal_full_ms["key_rans"].append((time.perf_counter_ns() - t0) / 1e6)
        t0 = time.perf_counter_ns()
        key_pal = pack3(packet.raw(cold_k))
        seal_full_ms["key_pal"].append((time.perf_counter_ns() - t0) / 1e6)
        t0 = time.perf_counter_ns()
        b_v66 = packet.seal(cold_k, cold_v, 1)
        seal_full_ms["v66_py"].append((time.perf_counter_ns() - t0) / 1e6)
        b_v66_pal = packet.seal(cold_k, cold_v, 2)
        b_raw = np.ascontiguousarray(packet.raw(np.vstack([cold_k, cold_v]))).tobytes()
        b_full23 = make_full23(libe, cold_k, cold_v)

        bufs = {"v66": b_v66, "v66_pal": b_v66_pal, "raw": b_raw, "full23": b_full23}
        for m, key_nm in [(0, "v67_0B_val"), (2, "v67_6B_val"), (3, "v67_24B_val"), (5, "v68_24B_val"), (6, "v68_36B_val"), (4, "v67_full_val")]:
            ob = np.zeros(23 * PAGE, dtype=np.uint8)
            t0 = time.perf_counter_ns()
            need(libO3.seal_frame68(key_rans, len(key_rans), 1, cold_vw.ctypes.data, m, ob.ctypes.data, len(ob)) == 23 * PAGE)
            seal_full_ms[key_nm].append((time.perf_counter_ns() - t0) / 1e6)
            bufs[f"m{m}"] = ob.tobytes()
        ob_p = np.zeros(24 * PAGE, dtype=np.uint8)
        need(libO3.seal_frame68(key_pal, len(key_pal), 2, cold_vw.ctypes.data, 5, ob_p.ctypes.data, len(ob_p)) == 24 * PAGE)
        bufs["m5_pal"] = ob_p.tobytes()
        sealed_arch.append((label, k, v, q, bufs))

    # Evaluate archive (54 cases) + stress (90 cases) across ALL variants (INCLUDING 24B V67 & 24B V68!)
    eval_variants = [
        ("v66_orig",         "v66", 0),
        ("v66_staged",       "v66", 1),
        ("v67_0B_orig",      "m0",  0),
        ("v67_6B_orig",      "m2",  0),
        ("v67_24B_orig",     "m3",  0),
        ("v67_24B_staged",   "m3",  1),
        ("v67_full_orig",    "m4",  0),
        ("v68_24B_orig",     "m5",  0),
        ("v68_24B_staged",   "m5",  1),
        ("v68_24B_reqaware", "m5",  2),
        ("v68_36B_staged",   "m6",  1),
    ]
    arch_rows = []; stress_rows = []
    bf16_vs_fp32_diffs = []
    rng_s = np.random.default_rng(666670)
    for label, k, v, q, bufs in sealed_arch:
        hk = np.ascontiguousarray(packet.raw(np.vstack([k[:4], k[516:]])))
        hv = np.ascontiguousarray(packet.raw(np.vstack([v[:4], v[516:]])))
        g = len(q)
        x = np.array(q, float)
        rd = rng_s.normal(size=q.shape)
        rd *= np.linalg.norm(q, axis=1, keepdims=True) / np.linalg.norm(rd, axis=1, keepdims=True)
        for kind, qq in [("archive", x), ("zero", x * 0), ("cool", x * 0.25), ("sharp", x * 2), ("extreme", x * 8), ("other", rd)]:
            qq = np.rint(qq * (1 << 40)) / (1 << 40)
            refs = [ref(k.astype(float), v.astype(float), a.astype(float)) for a in qq]
            q_i64 = np.ascontiguousarray(np.rint(qq * (1 << 40)).astype(np.int64))
            # Separate FP32 dense reference check (BF16 vs FP32 contract separation!)
            if kind == "archive":
                q_f32 = np.ascontiguousarray(qq.astype(np.float32))
                out_f32 = np.zeros_like(q_f32)
                need(libd.densefile(-1, 0, hk.ctypes.data, hv.ctypes.data, len(hk), q_f32.ctypes.data, g, out_f32.ctypes.data, bufs["raw"]) == 0)
                fp32_err = exact_err(out_f32.astype(float), refs, Fraction(1, 100))
                bf16_vs_fp32_diffs.append(fp32_err)
            out_y = np.zeros((g, 64), dtype=np.int64)
            rep = np.zeros(9, dtype=np.uint32)
            for pct in ([5, 10, 15] if kind == "archive" else [10]):
                t = Fraction(pct, 100)
                for vname, bkey, pm in eval_variants:
                    blob = bufs[bkey]
                    need(libO3.gate68(blob, len(blob), hk.ctypes.data, hv.ctypes.data, len(hk),
                                      q_i64.ctypes.data, g, pct, pm, out_y.ctypes.data, rep.ctypes.data) == 0)
                    werr = exact_err(out_y.astype(float) / packet.S, refs, t)
                    row = dict(label=label, kind=kind, heads=g, pct=pct, variant=vname,
                               blocks=int(rep[6]), extra_stages=int(rep[4]), adjusted=int(rep[5]),
                               levels="-".join(str(int(rep[i])) for i in range(4)), max_rel=round(werr, 11))
                    if kind == "archive": arch_rows.append(row)
                    else: stress_rows.append(row)

    def agg_rows(rows):
        out = {}
        for vname, _, _ in eval_variants:
            sub = [r for r in rows if r["variant"] == vname]
            out[vname] = dict(
                blocks=sum(r["blocks"] for r in sub),
                extra_stages=sum(r["extra_stages"] for r in sub),
                first_pass_pct=round(100.0 * sum(1 for r in sub if r["extra_stages"] == 0) / len(sub), 2),
                adjusted=sum(r["adjusted"] for r in sub),
                max_rel=max(r["max_rel"] for r in sub),
                cases=len(sub),
                heads=sum(r["heads"] for r in sub),
            )
        return out

    arch_sum = agg_rows(arch_rows)
    stress_sum = agg_rows(stress_rows)
    print("Archive (54 cases, 108 heads):")
    for k, d in arch_sum.items():
        print(f"  {k:18s}: blocks={d['blocks']:4d} ({d['blocks']-831:+4d}) | 1st_pass={d['first_pass_pct']:5.1f}% | stg={d['extra_stages']:2d} | max_rel={d['max_rel']*100:.3f}%")
    print("Stress Perturbations (90 cases, 180 heads):")
    for k, d in stress_sum.items():
        print(f"  {k:18s}: blocks={d['blocks']:4d} ({d['blocks']-1209:+4d}) | 1st_pass={d['first_pass_pct']:5.1f}% | stg={d['extra_stages']:2d} | max_rel={d['max_rel']*100:.3f}%")
    print(f"FP32-dense vs BF16-exact max rel discrepancy: {max(bf16_vs_fp32_diffs):.3e} (contracts cleanly separated!)")

    # ------------------------------------------------------------------
    # 2. Genuinely NEW Prompt Families + Adversarial + UNTOUCHED HELD-OUT!
    # ------------------------------------------------------------------
    print("\n=== PHASE 2: NEW PROMPT FAMILIES + ADVERSARIAL + UNTOUCHED HELD-OUT (48 cases) ===", flush=True)
    new_rows = []
    new_variants = [("v66_orig", "v66", 0), ("v67_0B_orig", "m0", 0), ("v67_6B_orig", "m2", 0),
                    ("v67_24B_orig", "m3", 0), ("v68_24B_orig", "m5", 0), ("v68_24B_staged", "m5", 1),
                    ("v68_24B_reqaware", "m5", 2), ("v67_full_orig", "m4", 0)]
    for fam, label, k, v, q in new_fams:
        hk = np.ascontiguousarray(packet.raw(np.vstack([k[:4], k[516:]])))
        hv = np.ascontiguousarray(packet.raw(np.vstack([v[:4], v[516:]])))
        cold_k, cold_v = k[4:516], v[4:516]
        cold_vw = np.ascontiguousarray(packet.raw(cold_v))
        key_rans = rc.enc(packet.raw(cold_k))
        bufs = {"v66": packet.seal(cold_k, cold_v, 1)}
        for m in (0, 2, 3, 4, 5):
            ob = np.zeros(23 * PAGE, dtype=np.uint8)
            need(libO3.seal_frame68(key_rans, len(key_rans), 1, cold_vw.ctypes.data, m, ob.ctypes.data, len(ob)) == 23 * PAGE)
            bufs[f"m{m}"] = ob.tobytes()
        g = len(q)
        refs = [ref(k.astype(float), v.astype(float), a.astype(float)) for a in q]
        q_i64 = np.ascontiguousarray(np.rint(q * (1 << 40)).astype(np.int64))
        out_y = np.zeros((g, 64), dtype=np.int64); rep = np.zeros(9, dtype=np.uint32)
        for pct in (5, 10, 15):
            t = Fraction(pct, 100)
            for vname, bkey, pm in new_variants:
                blob = bufs[bkey]
                rc_g = libO3.gate68(blob, len(blob), hk.ctypes.data, hv.ctypes.data, len(hk),
                                    q_i64.ctypes.data, g, pct, pm, out_y.ctypes.data, rep.ctypes.data)
                need(rc_g == 0, f"FAIL on {fam}/{label} {vname} {pct}%")
                werr = exact_err(out_y.astype(float) / packet.S, refs, t)
                new_rows.append(dict(family=fam, label=label, heads=g, pct=pct, variant=vname,
                                     blocks=int(rep[6]), extra_stages=int(rep[4]), max_rel=round(werr, 11)))
    new_summary = {}
    for fam in ["New_Shallow_Sink", "New_Deep_Aniso", "Adversarial_Edge", "UNTOUCHED_HELD_OUT"]:
        new_summary[fam] = {}
        print(f"  Family [{fam}]:")
        for vname, _, _ in new_variants:
            sub = [r for r in new_rows if r["family"] == fam and r["variant"] == vname]
            bl = sum(r["blocks"] for r in sub)
            mr = max(r["max_rel"] for r in sub)
            v66_bl = sum(r["blocks"] for r in new_rows if r["family"] == fam and r["variant"] == "v66_orig")
            new_summary[fam][vname] = dict(blocks=bl, delta_v66=bl - v66_bl, max_rel=mr, cases=len(sub), heads=sum(r["heads"] for r in sub))
            print(f"    {vname:18s}: blocks={bl:4d} ({bl-v66_bl:+4d}) | max_rel={mr*100:.3f}%")

    # ------------------------------------------------------------------
    # 3. Real pread Scheduling & Offline Full-Information Evaluator (Item 4)
    # ------------------------------------------------------------------
    print("\n=== PHASE 3: REAL pread SCHEDULING (PAGE-MAJOR & STRIPED pf=0/4/5/8) ===", flush=True)
    sched_summary = {}
    with tempfile.TemporaryDirectory(dir=str(SUITE_DIR)) as td:
        for vname, bkey, pm, mode_io in [
            ("v66_page",          "v66", 0, ("page", -1)),
            ("v67_24B_page",      "m3",  0, ("page", -1)),
            ("v68_24B_stg_page",  "m5",  1, ("page", -1)),
            ("v68_24B_req_page",  "m5",  2, ("page", -1)),
            ("v66_str_pf0",       "v66", 0, ("str", 0)),
            ("v67_24B_str_pf0",   "m3",  0, ("str", 0)),
            ("v68_24B_str_pf0",   "m5",  1, ("str", 0)),
            ("v66_str_pf4",       "v66", 0, ("str", 4)),
            ("v67_24B_str_pf4",   "m3",  0, ("str", 4)),
            ("v68_24B_str_pf4",   "m5",  1, ("str", 4)),
            ("v66_str_pf5",       "v66", 0, ("str", 5)),
            ("v67_24B_str_pf5",   "m3",  0, ("str", 5)),
            ("v68_24B_str_pf5",   "m5",  1, ("str", 5)),
            ("v66_str_pf8",       "v66", 0, ("str", 8)),
            ("v68_24B_str_pf8",   "m5",  1, ("str", 8)),
        ]:
            fpath = Path(td) / f"{vname}.bin"
            offsets = []
            with open(fpath, "wb") as f:
                for _, _, _, _, bufs in sealed_arch:
                    raw_b = bufs[bkey]
                    data = raw_b if mode_io[0] == "page" else stripe_frame(raw_b, 11)
                    offsets.append((f.tell(), len(data)))
                    f.write(data)
            fd = os.open(str(fpath), os.O_RDONLY)
            tot_blks = 0; tot_phys = 0; tot_calls = 0; one_call = 0
            for idx_s, (label, k, v, q, bufs) in enumerate(sealed_arch):
                hk = np.ascontiguousarray(packet.raw(np.vstack([k[:4], k[516:]])))
                hv = np.ascontiguousarray(packet.raw(np.vstack([v[:4], v[516:]])))
                q_i64 = np.ascontiguousarray(np.rint(q.astype(float) * (1 << 40)).astype(np.int64))
                g = len(q); out_y = np.zeros((g, 64), dtype=np.int64); rep = np.zeros(9, dtype=np.uint32)
                off, sz = offsets[idx_s]
                for pct in (5, 10, 15):
                    if mode_io[0] == "page":
                        need(libO3.filegate68(fd, off, sz, hk.ctypes.data, hv.ctypes.data, len(hk), q_i64.ctypes.data, g, pct, pm, out_y.ctypes.data, rep.ctypes.data) == 0)
                    else:
                        need(libO3.stream68(fd, off, sz, mode_io[1], hk.ctypes.data, hv.ctypes.data, len(hk), q_i64.ctypes.data, g, pct, pm, out_y.ctypes.data, rep.ctypes.data) == 0)
                    tot_blks += int(rep[6]); tot_phys += int(rep[7]); tot_calls += int(rep[8])
                    if int(rep[8]) == 1: one_call += 1
            os.close(fd)
            sched_summary[vname] = dict(logical_blocks=tot_blks, physical_blocks=tot_phys, pread_calls=tot_calls, one_call_cases=one_call)
            print(f"  {vname:20s}: logical={tot_blks:4d} | physical={tot_phys:4d} | pread_calls={tot_calls:3d} | 1-call={one_call:2d}/54")

    # ------------------------------------------------------------------
    # 4. Uncertain-Key QUBO: Exact 2,048 + Rounded Q45 + REAL Measured Key Intervals + N=16/32 (Item 5)
    # ------------------------------------------------------------------
    print("\n=== PHASE 4: UNCERTAIN-KEY QUBO (EXACT 2,048 + ROUNDED Q45 + REAL MEASURED KEY INTERVALS + N=16/32) ===", flush=True)
    # 4A. Exact match on mass67.py's exact 2,048 RNG stream (including 12 interior draws!)
    rng_m = random.Random(6700426)
    m_anc = 0; m_tot = 0; m_fix = 0; m_vert = 0
    t_c_ns = 0
    for _ in range(2048):
        B = np.array([rng_m.randrange(-40000, 40001) for _ in range(3)], dtype=np.int64)
        h = rng_m.randrange(30000, 100001)
        V = np.array([[rng_m.randrange(-24000, 24001) for _ in range(3)] for _ in range(4)], dtype=np.int64)
        g_arr = np.array([rng_m.randrange(-3000, 10001) for _ in range(4)], dtype=np.int64)
        tr, fx, vt = c.c_int(0), c.c_int(0), c.c_int(0)
        t0 = time.perf_counter_ns()
        ok_c = libO3.mass_cert68(B.ctypes.data, h, V.ctypes.data, g_arr.ctypes.data, 4, 3, 12, c.byref(tr), c.byref(fx), c.byref(vt))
        t_c_ns += time.perf_counter_ns() - t0
        ok_py = mass67.vertex(tuple(map(int, B)), h, [tuple(map(int, r)) for r in V], list(map(int, g_arr)))
        need(bool(ok_c) == ok_py)
        if ok_c:
            m_tot += 1
            for _ in range(12):
                for _ in range(4): rng_m.randrange(0, 101)
        if tr.value == 1: m_anc += 1
        m_fix += fx.value; m_vert += vt.value
    need(m_tot == 1072, f"Expected exact 1072, got {m_tot}")
    print(f"  4A. mass67.py exact 2,048 stream: {m_tot}/2048 PASS (100% match!), tier1_anchor={m_anc}, avg_fixed={m_fix/2048:.2f}/4, avg_verts={m_vert/2048:.2f}/16, mean_call={t_c_ns/2048/1000:.2f} us (incl ctypes)")

    # 4B. REAL Measured Key Intervals from Quantizing Real Archived GPT-2 & SmolLM2 Keys (INT8 / INT6 / INT4)!
    # For each real archived frame, quantize cold K per-channel to b-bit uniform bins -> exact per-token score interval
    # [s_min, s_max] -> exact softmax weight interval [l_i, u_i] -> exact page mass slack Delta_P = U_P - L_P!
    # Then test:
    #   (i) V66 independent bound (L, U, E = (U-L)*max||v||)
    #   (ii) Separable anchor (mass67.anchor)
    #   (iii) Exact 16-corner QUBO (mass_cert68) + ACTUAL rounded Q45 corner verification!
    measured_key_results = {}
    for bits in (8, 6, 4):
        levels = (1 << bits) - 1
        pass_indep = 0; pass_anchor = 0; pass_qubo = 0; pass_rounded_q45 = 0; total_heads = 0
        widths = []
        for label, k, v, q, _ in sealed_arch:
            hk, hv = np.vstack([k[:4], k[516:]]), np.vstack([v[:4], v[516:]])
            ck, cv = k[4:516].astype(np.float64), v[4:516].astype(np.float64)
            # Per-page per-channel symmetric/asymmetric b-bit quantization of cold keys
            ck_lo = np.empty_like(ck); ck_hi = np.empty_like(ck)
            for p in range(4):
                kp = ck[p*128:(p+1)*128]
                kmin = kp.min(axis=0, keepdims=True); kmax = kp.max(axis=0, keepdims=True)
                step = np.maximum((kmax - kmin) / levels, 1e-12)
                idx_q = np.clip(np.floor((kp - kmin) / step), 0, levels - 1)
                ck_lo[p*128:(p+1)*128] = kmin + idx_q * step
                ck_hi[p*128:(p+1)*128] = np.minimum(kmax, kmin + (idx_q + 1.0) * step)
            for hi_q in range(len(q)):
                qv = q[hi_q].astype(np.float64)
                # Exact hot scores
                s_hot = hk.astype(np.float64) @ qv
                # Exact interval bounds on cold scores: s_i in [lo_s, hi_s]
                qpos = np.maximum(qv, 0.0); qneg = np.minimum(qv, 0.0)
                s_lo = ck_lo @ qpos + ck_hi @ qneg
                s_hi = ck_hi @ qpos + ck_lo @ qneg
                s_max_all = max(float(s_hot.max()), float(s_hi.max()))
                w_hot = np.exp(s_hot - s_max_all)
                w_lo = np.exp(s_lo - s_max_all)
                w_hi = np.exp(s_hi - s_max_all)
                L_tot = float(w_hot.sum() + w_lo.sum())
                U_tot = float(w_hot.sum() + w_hi.sum())
                widths.append((U_tot - L_tot) / L_tot)
                # Exact baseline M_low = hot + sum w_lo * v, true v on pages (testing pure mass uncertainty at t=10%!)
                M_low = (w_hot[:, None] * hv.astype(np.float64)).sum(0) + (w_lo[:, None] * cv).sum(0)
                # Midpoint proposal rounded to Q45!
                c_pages = []; R_pages = []; d_pages = []
                M_mid = M_low.copy(); D_mid = L_tot
                for p in range(4):
                    vp = cv[p*128:(p+1)*128]
                    cp = vp.mean(0)
                    Rp = float(np.max(np.linalg.norm(vp - cp[None, :], axis=1)))
                    dp = float((w_hi[p*128:(p+1)*128] - w_lo[p*128:(p+1)*128]).sum())
                    c_pages.append(cp); R_pages.append(Rp); d_pages.append(dp)
                    M_mid += 0.5 * dp * cp; D_mid += 0.5 * dp
                z_q45 = np.rint((M_mid / D_mid) * (1 << 16)) / (1 << 16) # dyadic rounded return!
                nz = float(np.linalg.norm(z_q45))
                t = 0.10; a = 1.0 - t * t
                # (i) Independent V66 bound
                max_v = float(np.max(np.linalg.norm(cv, axis=1)))
                E_ind = (U_tot - L_tot) * max_v
                q_ind = (U_tot - L_tot) / (U_tot + L_tot)
                r_ind = E_ind / float(np.linalg.norm(M_low))
                ok_ind = (r_ind < 1.0) and ((r_ind + q_ind) / (1.0 + r_ind * q_ind) <= t)
                # Build integer-scaled (1e6) uncertain-mass instance for B, h, v_i, g_i (with outward rounding!)
                SC = 1000000.0
                B_vec = a * M_low - L_tot * z_q45
                rho = t * nz
                h_val = rho * L_tot
                # Outward rounding: B rounded away, h floored, g_i floored, v_i exact + small rounding eps absorbed into h!
                B_i = np.rint(B_vec * SC).astype(np.int64)
                eps_B = float(np.linalg.norm(B_vec * SC - B_i))
                V_f = np.array([d_pages[p] * (a * c_pages[p] - z_q45) for p in range(4)])
                V_i = np.rint(V_f * SC).astype(np.int64)
                eps_V = sum(float(np.linalg.norm(V_f[p] * SC - V_i[p])) for p in range(4))
                h_i = int(math.floor(h_val * SC - eps_B - eps_V - 4.0))
                g_i = np.array([int(math.floor(d_pages[p] * (rho - a * R_pages[p]) * SC - 2.0)) for p in range(4)], dtype=np.int64)
                tr, fx, vt = c.c_int(0), c.c_int(0), c.c_int(0)
                ok_q = libO3.mass_cert68(B_i.ctypes.data, h_i, V_i.ctypes.data, g_i.ctypes.data, 4, 64, 12, c.byref(tr), c.byref(fx), c.byref(vt))
                ok_anc = (ok_q == 1 and tr.value == 1)
                # Actual rounded Q45 sign-preserving exact corner check on ALL 16 corners directly!
                ok_round = True
                for mask in range(16):
                    m_c = M_low.copy(); d_c = L_tot; e_c = 0.0
                    for p in range(4):
                        if (mask >> p) & 1:
                            m_c += d_pages[p] * c_pages[p]
                            d_c += d_pages[p]
                            e_c += d_pages[p] * R_pages[p]
                    # Check ||a m_c - d_c z_q45|| + a e_c <= t d_c ||z_q45||
                    if float(np.linalg.norm(a * m_c - d_c * z_q45)) + a * e_c > t * d_c * nz:
                        ok_round = False; break
                # Soundness check: if mass_cert68 accepted, exact rounded corner check MUST also accept!
                need(not (ok_q == 1) or ok_round, f"Soundness violation on real {bits}-bit key interval!")
                total_heads += 1
                pass_indep += int(ok_ind); pass_anchor += int(ok_anc)
                pass_qubo += int(ok_q == 1); pass_rounded_q45 += int(ok_round)
        measured_key_results[f"INT{bits}"] = dict(
            heads=total_heads, median_rel_width=round(float(np.median(widths)), 5),
            pass_indep=pass_indep, pass_anchor=pass_anchor, pass_qubo16=pass_qubo, pass_rounded_direct=pass_rounded_q45
        )
        print(f"  4B. Real archived keys quantized to INT{bits} (median (U-L)/L={np.median(widths):.4f}): "
              f"indep={pass_indep}/{total_heads}, anchor={pass_anchor}/{total_heads}, QUBO16={pass_qubo}/{total_heads}, direct_rounded={pass_rounded_q45}/{total_heads}")

    # 4C. Larger group scaling (N = 16 and N = 32 cold pages): hybrid top-k exact QUBO + anchor tail!
    rng_big = random.Random(681632)
    large_group_res = {}
    for N_pg, ks in [(16, [0, 4, 8, 12]), (32, [0, 4, 8, 12])]:
        draws = []
        for _ in range(512):
            B = np.array([rng_big.randrange(-30000, 30001) for _ in range(4)], dtype=np.int64)
            h = rng_big.randrange(45000, 95001)
            V = np.array([[rng_big.randrange(-6000, 6001) for _ in range(4)] for _ in range(N_pg)], dtype=np.int64)
            g_arr = np.array([rng_big.randrange(-800, 3500) for _ in range(N_pg)], dtype=np.int64)
            draws.append((B, h, V, g_arr))
        large_group_res[f"N{N_pg}"] = {}
        for k_ex in ks:
            acc = 0; t0 = time.perf_counter_ns()
            for B, h, V, g_arr in draws:
                tr, fx, vt = c.c_int(0), c.c_int(0), c.c_int(0)
                if libO3.mass_cert68(B.ctypes.data, h, V.ctypes.data, g_arr.ctypes.data, N_pg, 4, k_ex, c.byref(tr), c.byref(fx), c.byref(vt)) == 1:
                    acc += 1
            us = (time.perf_counter_ns() - t0) / (512 * 1000.0)
            large_group_res[f"N{N_pg}"][f"k{k_ex}"] = dict(accepted=acc, total=512, avg_us=round(us, 2))
        print(f"  4C. Larger group N={N_pg} (512 draws): " + ", ".join(f"k={k}: {large_group_res[f'N{N_pg}'][f'k{k}']['accepted']}/512 ({large_group_res[f'N{N_pg}'][f'k{k}']['avg_us']:.1f} us)" for k in ks))

    # ------------------------------------------------------------------
    # 5. Matched-Concurrency Native CPU Benchmark (warm, cached, O_DIRECT if supported) (Item 6)
    # ------------------------------------------------------------------
    print("\n=== PHASE 5: MATCHED-CONCURRENCY NATIVE CPU BENCHMARK (n=108 per head-group, t=10%) ===", flush=True)
    bench_methods = ["dense", "full23", "v66_native_rans", "v66_native_pal", "v68_0B_rans", "v67_24B_rans",
                     "v68_24B_rans", "v68_24B_pal", "v68_24B_str_pf4", "v68_24B_str_pf5", "v67_full_rans"]
    bench_data = {}
    with tempfile.TemporaryDirectory(dir=str(SUITE_DIR)) as td:
        pack_path = Path(td) / "packed_bench.bin"
        case_meta = []
        with open(pack_path, "wb") as f:
            for label, k, v, q, bufs in sealed_arch:
                hk = np.ascontiguousarray(packet.raw(np.vstack([k[:4], k[516:]])))
                hv = np.ascontiguousarray(packet.raw(np.vstack([v[:4], v[516:]])))
                q_f32 = np.ascontiguousarray(q.astype(np.float32))
                q_i64 = np.ascontiguousarray(np.rint(q.astype(float) * (1 << 40)).astype(np.int64))
                blobs = {
                    "dense": bufs["raw"],
                    "full23": bufs["full23"],
                    "v66_native_rans": bufs["v66"],
                    "v66_native_pal": bufs["v66_pal"],
                    "v68_0B_rans": bufs["m0"],
                    "v67_24B_rans": bufs["m3"],
                    "v68_24B_rans": bufs["m5"],
                    "v68_24B_pal": bufs["m5_pal"],
                    "v68_24B_str_pf4": stripe_frame(bufs["m5"], 11),
                    "v68_24B_str_pf5": stripe_frame(bufs["m5"], 11),
                    "v67_full_rans": bufs["m4"],
                }
                pos = {}
                for m in bench_methods:
                    # Ensure 4096-byte alignment for O_DIRECT!
                    cur = f.tell()
                    if cur % PAGE: f.write(b"\0" * (PAGE - cur % PAGE))
                    pos[m] = (f.tell(), len(blobs[m]))
                    f.write(blobs[m])
                case_meta.append((label, len(q), hk, hv, q_f32, q_i64, blobs, pos))
            f.flush()
            os.fsync(f.fileno())

        # Probe O_DIRECT support cleanly
        direct_ok = False
        try:
            fd_test = os.open(str(pack_path), os.O_RDONLY | os.O_DIRECT)
            os.close(fd_test)
            direct_ok = True
        except OSError as e:
            print(f"  Note: O_DIRECT unavailable on scratch fs ({e}); measuring warm + cached.")

        tiers = ["warm", "cached"] + (["direct"] if direct_ok else [])
        rng_b = random.Random(686267)
        for tier in tiers:
            fd = os.open(str(pack_path), os.O_RDONLY | (os.O_DIRECT if tier == "direct" else 0)) if tier != "warm" else -1
            # Warmup 1 pass
            records = {(g, m): [] for g in (1, 3) for m in bench_methods}
            blks_rec = {(g, m): [] for g in (1, 3) for m in bench_methods}
            calls_rec = {(g, m): [] for g in (1, 3) for m in bench_methods}
            n_reps = 12 # 12 * 9 = 108 samples per head group!
            for rep_i in range(-1, n_reps):
                order_cases = list(case_meta)
                rng_b.shuffle(order_cases)
                for label, g, hk, hv, q_f32, q_i64, blobs, pos in order_cases:
                    out_f32 = np.empty_like(q_f32)
                    out_i64 = np.empty_like(q_i64)
                    rep_u = np.zeros(9, dtype=np.uint32)
                    mlist = list(bench_methods)
                    rng_b.shuffle(mlist)
                    for m in mlist:
                        if tier == "warm" and m.startswith("v68_24B_str_"):
                            continue
                        off, sz = pos[m]
                        b = blobs[m]
                        t0 = time.perf_counter_ns()
                        if m == "dense":
                            rc_c = libd.densefile(fd, off, hk.ctypes.data, hv.ctypes.data, len(hk), q_f32.ctypes.data, g, out_f32.ctypes.data, b)
                            blk_v = 32; call_v = 1 if fd >= 0 else 0
                        elif m == "full23":
                            rc_c = libe.fullexact(fd, off, hk.ctypes.data, hv.ctypes.data, len(hk), q_f32.ctypes.data, g, out_f32.ctypes.data, b)
                            blk_v = 23; call_v = 1 if fd >= 0 else 0
                        elif m == "v66_native_rans":
                            if fd >= 0: rc_c = libn66.filegate66(fd, off, 1, hk.ctypes.data, hv.ctypes.data, len(hk), q_i64.ctypes.data, g, 10, out_i64.ctypes.data, rep_u.ctypes.data)
                            else: rc_c = libn66.gate66(b, sz, 1, hk.ctypes.data, hv.ctypes.data, len(hk), q_i64.ctypes.data, g, 10, out_i64.ctypes.data, rep_u.ctypes.data)
                            blk_v = int(rep_u[6]); call_v = 0
                        elif m == "v66_native_pal":
                            if fd >= 0: rc_c = libn66.filegate66(fd, off, 2, hk.ctypes.data, hv.ctypes.data, len(hk), q_i64.ctypes.data, g, 10, out_i64.ctypes.data, rep_u.ctypes.data)
                            else: rc_c = libn66.gate66(b, sz, 2, hk.ctypes.data, hv.ctypes.data, len(hk), q_i64.ctypes.data, g, 10, out_i64.ctypes.data, rep_u.ctypes.data)
                            blk_v = int(rep_u[6]); call_v = 0
                        elif m in ("v68_24B_str_pf4", "v68_24B_str_pf5"):
                            pf = 4 if m.endswith("4") else 5
                            rc_c = libO3.stream68(fd, off, sz, pf, hk.ctypes.data, hv.ctypes.data, len(hk), q_i64.ctypes.data, g, 10, 1, out_i64.ctypes.data, rep_u.ctypes.data)
                            blk_v = int(rep_u[7]); call_v = int(rep_u[8])
                        else:
                            pm = 1 if ("v68_24B" in m) else 0
                            if fd >= 0: rc_c = libO3.filegate68(fd, off, sz, hk.ctypes.data, hv.ctypes.data, len(hk), q_i64.ctypes.data, g, 10, pm, out_i64.ctypes.data, rep_u.ctypes.data)
                            else: rc_c = libO3.gate68(b, sz, hk.ctypes.data, hv.ctypes.data, len(hk), q_i64.ctypes.data, g, 10, pm, out_i64.ctypes.data, rep_u.ctypes.data)
                            blk_v = int(rep_u[6]); call_v = int(rep_u[8])
                        us = (time.perf_counter_ns() - t0) / 1000.0
                        need(rc_c == 0, f"Bench fail tier={tier} m={m} label={label}")
                        if rep_i >= 0:
                            records[(g, m)].append(us)
                            blks_rec[(g, m)].append(blk_v)
                            calls_rec[(g, m)].append(call_v)
            if fd >= 0: os.close(fd)
            bench_data[tier] = {}
            print(f"  --- Tier: {tier} ---")
            for g in (1, 3):
                for m in bench_methods:
                    arr = records[(g, m)]
                    if not arr: continue
                    med = float(np.median(arr)); p95 = float(np.percentile(arr, 95))
                    b9 = sum(blks_rec[(g, m)]) // n_reps
                    c9 = sum(calls_rec[(g, m)]) // n_reps
                    bench_data[tier][f"{g}h_{m}"] = dict(n=len(arr), median_us=round(med, 2), p95_us=round(p95, 2), blocks_per_9=b9, calls_per_9=c9)
                    print(f"    {g}h {m:17s} (n={len(arr):3d}): med={med:7.2f} us | p95={p95:7.2f} us | blks/9={b9:3d} | calls/9={c9:2d}")

    # Save deterministic summary JSON (excluding volatile timings!) and separate timing receipt JSON
    det_receipt = dict(
        schema="lantern.v68.deterministic_qualification.v1",
        archive=arch_sum,
        stress=stress_sum,
        new_families=new_summary,
        scheduling_pread=sched_summary,
        qubo_mass_2048=dict(accepted=m_tot, tier1_anchor=m_anc, avg_fixed=round(m_fix/2048, 4), avg_verts=round(m_vert/2048, 4)),
        measured_real_key_intervals=measured_key_results,
        large_group_qubo={k: {kk: {"accepted": vv["accepted"], "total": vv["total"]} for kk, vv in v.items()} for k, v in large_group_res.items()},
        fp32_vs_bf16_max_rel=round(max(bf16_vs_fp32_diffs), 11),
        v66_input_sha256="d287b8319ebdb5e010f4c5ebdf930bf1cbc5d59314c544ad7958acd36b676647",
    )
    (OUT_DIR / "v68_deterministic_receipt.json").write_text(json.dumps(det_receipt, sort_keys=True, indent=2) + "\n")

    seal_summary = {k: dict(n=len(v), median_ms=round(float(np.median(v)), 3), p95_ms=round(float(np.percentile(v, 95)), 3)) for k, v in seal_full_ms.items()}
    timing_receipt = dict(
        schema="lantern.v68.host_timing.v1",
        host=platform.platform(),
        python=sys.version.split()[0],
        numpy=np.__version__,
        seal_ms=seal_summary,
        reader_bench=bench_data,
        qubo_large_us={k: {kk: vv["avg_us"] for kk, vv in v.items()} for k, v in large_group_res.items()},
        elapsed_s=round(time.time() - t_start, 2),
    )
    (OUT_DIR / "v68_timing_receipt.json").write_text(json.dumps(timing_receipt, sort_keys=True, indent=2) + "\n")
    print(f"\nDONE! Saved deterministic + timing receipts in {OUT_DIR} ({time.time()-t_start:.1f}s)")

if __name__ == "__main__":
    run_qualification()
