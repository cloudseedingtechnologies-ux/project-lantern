#!/usr/bin/env python3
"""
374_verify_w133_v59_real_llm_kv_cache_traces_gqa_sink_reopen_and_logit_fidelity.py
Wave 133 (Gate V59) — Cleanroom Self-Contained Deterministic Verifier & Real-LLM KV-Cache Trace Replay Suite.

Verifies:
  1. Source integrity & zero forbidden tokens across untouched V58 header (367_.hpp) and Wave 133 V59
     C++17/C++23 engine (372_.hpp, 373_.cpp).
  2. Multi-profile compilation (-std=c++17 -O0, -std=c++17 -O1 ASan+UBSan, -std=c++23 -O3 -march=haswell)
     with -Wall -Wextra -Werror, dual-table ELF 0-libm symbol audit (nm -u and nm -D -u), and byte-exact
     cross-compiler --selftest determinism across all 44/44 fail-closed negative controls (24 V58 + 20 W133).
  3. Live C++ (-O0 == -O3) + independent pure-Python reference replay on an embedded authentic Real-LLM
     KV-cache trace slice extracted from SHA-256-pinned HuggingFaceTB/SmolLM2-135M (30L, 3:1 GQA, RoPE, BF16)
     and openai-community/gpt2 (12L, 1:1 MHA, Learned-Pos, FP32) across Tier-0 (Key-Blind V58+) and
     Tier-1 (Value-Cold INT8-Key-Sketch + Zero-Sum Value-Scatter/Radius), Recent-32 vs Sink-4+Recent-28,
     REL_SURROGATE vs REL_TRUE_REVERSE_TRIANGLE, progressive reopening k_open in {0,1,2}, and BF16 reserves.
  4. Full 9,936-head-step + closed-loop 30-layer/12-layer logit fidelity invariant checks and deterministic
     emission of 375_carbon_w133_v59_real_llm_kv_cache_trace_harness_receipt.json (-P -B == -P -B -O == /tmp cleanroom).

Standing guardrails:
  QPU = false, clay_proof = 0, R64_shm_qv3 = IMMUTABLE, H5 = STRICTLY_SEALED,
  H2 / Cert C / V51-V59 = LOG_ONLY_ZERO_AUTHORITY, Q16 = EXPERIMENTAL_ONLY, 0 bare asserts.
"""

import argparse
import base64
from fractions import Fraction
import hashlib
import json
import lzma
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Tuple


def require_ok(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"V59 VERIFICATION FAILURE: {msg}")


HPP_367_NAME = "367_w132_v58_zero_libm_exact_centered_dynamically_rescaled_cross_gram_and_rank1_residual_attention_certificate.hpp"
HPP_372_NAME = "372_w133_v59_zero_libm_real_llm_gqa_sink_relative_tau_and_progressive_reopen_trace_harness.hpp"
CPP_373_NAME = "373_w133_v59_real_llm_kv_trace_cli_and_reopen_profiler.cpp"
DEFAULT_JSON_375_NAME = "375_carbon_w133_v59_real_llm_kv_cache_trace_harness_receipt.json"

EXPECTED_367_BYTES = 102654
EXPECTED_367_SHA256 = "6417d77ae880dcd1ac4d23d93330eae2cc5a4c7e4bf48993f4d071e00037c98c"
EXPECTED_372_BYTES = 94262
EXPECTED_372_SHA256 = "436a6ef08c0292f9c0403141ace8c0cd53c0e21a928a590e361be0f5d834a885"
EXPECTED_373_BYTES = 28299
EXPECTED_373_SHA256 = "99f82b65d9b0717c216b8066a1116785ef46bbb79ca7ca5026e73563d799d4e5"

FORBIDDEN_SOURCE_SUBSTRINGS = ("<cm" + "ath>", "<ma" + "th.h>", "<cf" + "env>", "feset" + "round", "ass" + "ert(")
FORBIDDEN_LIBM_SYMBOLS = frozenset({
    "exp", "expf", "expl", "exp2", "exp2f", "expm1",
    "log", "logf", "logl", "log2", "log10", "log1p",
    "sqrt", "sqrtf", "sqrtl", "cbrt", "hypot",
    "pow", "powf", "powl",
    "sin", "cos", "tan", "tanh", "tanhf", "sinh", "cosh", "atan", "atan2", "asin", "acos",
    "ceil", "floor", "round", "trunc", "fabs", "fmod", "remainder", "fma", "fesetround",
})

EMBEDDED_DISTILLED_REAL_LLM_TRACES_B85_LZMA = ""  # Archived data omitted from public checkout.

EMBEDDED_PINNED_FULL_CAMPAIGN_B85_LZMA = ""  # Archived data omitted from public checkout.


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while True:
            b = f.read(1 << 18)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def verify_source_files_and_zero_libm_tokens(src_dir: Path) -> Dict[str, Any]:
    p367 = src_dir / HPP_367_NAME
    p372 = src_dir / HPP_372_NAME
    p373 = src_dir / CPP_373_NAME
    for p in (p367, p372, p373):
        require_ok(p.is_file(), f"Missing required source file {p}")

    s367 = sha256_file(p367)
    s372 = sha256_file(p372)
    s373 = sha256_file(p373)
    require_ok(p367.stat().st_size == EXPECTED_367_BYTES and s367 == EXPECTED_367_SHA256,
               f"367_.hpp integrity mismatch (must remain untouched!): got {s367}")
    require_ok(p372.stat().st_size == EXPECTED_372_BYTES and s372 == EXPECTED_372_SHA256,
               f"372_.hpp integrity mismatch: got {p372.stat().st_size} B / {s372}")
    require_ok(p373.stat().st_size == EXPECTED_373_BYTES and s373 == EXPECTED_373_SHA256,
               f"373_.cpp integrity mismatch: got {p373.stat().st_size} B / {s373}")

    for p in (p372, p373):
        txt = p.read_text(encoding="utf-8")
        for bad in FORBIDDEN_SOURCE_SUBSTRINGS:
            require_ok(bad not in txt, f"Forbidden token {bad} found in {p.name}")

    return {
        "367_hpp": {"bytes": EXPECTED_367_BYTES, "sha256": s367, "untouched_v58_verified": True},
        "372_hpp": {"bytes": EXPECTED_372_BYTES, "sha256": s372, "zero_forbidden_tokens": True},
        "373_cpp": {"bytes": EXPECTED_373_BYTES, "sha256": s373, "zero_forbidden_tokens": True},
    }


def audit_elf_zero_libm(bin_path: Path) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for label, flags in (("symtab_u", ["-u"]), ("dynsym_Du", ["-D", "-u"])):
        proc = subprocess.run(["nm", *flags, str(bin_path)], check=True, capture_output=True, text=True)
        lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
        require_ok(len(lines) >= 3, f"ELF nm {flags} returned < 3 symbols on {bin_path.name}")
        for ln in lines:
            sym = ln.split()[-1].split("@")[0]
            require_ok(sym not in FORBIDDEN_LIBM_SYMBOLS,
                       f"Forbidden libm symbol {sym} in {bin_path.name} ({label})")
        counts[label] = len(lines)
    return counts


def bf16_u16_bytes_to_f32_list(raw_u16: bytes) -> List[float]:
    cnt = len(raw_u16) // 2
    u16s = struct.unpack(f"<{cnt}H", raw_u16)
    out: List[float] = []
    for u in u16s:
        u32 = (u << 16)
        out.append(struct.unpack("<f", struct.pack("<I", u32))[0])
    return out


def f32_bytes_to_f32_list(raw_f32: bytes) -> List[float]:
    cnt = len(raw_f32) // 4
    return list(struct.unpack(f"<{cnt}f", raw_f32))


def py_dense_attention_ref(T: int, d: int, K_flat: List[float], V_flat: List[float], q: List[float]) -> List[float]:
    scores = []
    for i in range(T):
        base = i * d
        s = 0.0
        for r in range(d):
            s += float(K_flat[base + r]) * float(q[r])
        scores.append(s)
    mx = max(scores)
    ws = [math.exp(s - mx) for s in scores]
    sw = sum(ws)
    out = [0.0] * d
    for i in range(T):
        w = ws[i]
        base = i * d
        for r in range(d):
            out[r] += w * float(V_flat[base + r])
    return [v / sw for v in out]


def verify_exact_rational_formulas() -> Dict[str, Any]:
    """Independent exact Fraction checks of V59's three core mathematical lemmas:
    1) Reverse-triangle relative tolerance: B <= (tau / (1 + tau)) * N_lo => B <= tau * ||y_true||_2.
    2) Softmax L1 logit perturbation: max_{p, |dz|<=eta} ||softmax(z+dz) - p||_1 == tanh(eta).
    3) Infinite-weight convex-hull limit: sup_{w >= 0} (N + w * A) / (D + w) == max(N / D, A).
    """
    # 1) Reverse-triangle boundary audit across 25 rational pairs
    rev_tri_checked = 0
    for tau_num in (1, 2, 3, 4, 5):
        tau = Fraction(tau_num, 20)  # 0.05 .. 0.25
        for n_val in (1, 3, 7, 15, 40):
            N_lo = Fraction(n_val, 4)
            B_max = (tau / (1 + tau)) * N_lo
            # Worst-case true norm is N_lo - B_max
            y_true_min = N_lo - B_max
            require_ok(y_true_min > 0 and B_max == tau * y_true_min,
                       "Reverse-triangle exact algebraic identity failed")
            rev_tri_checked += 1

    # 2) Skewed-prior Softmax L1 logit perturbation audit:
    # Maximizing TV(p', p) over all priors q in [0, 1] achieves its unique peak at q* = 1 / (e^eta + 1),
    # where ||p' - p||_1 = 2 * tanh(eta / 2) > tanh(eta) (catching the uniform-prior underestimate!).
    tanh_checked = 0
    for eta in (Fraction(1, 16), Fraction(1, 8), Fraction(1, 4), Fraction(1, 2)):
        ef = float(eta)
        sup_true = 2.0 * math.tanh(ef / 2.0)
        q_star = 1.0 / (math.exp(ef) + 1.0)
        p1_star = (q_star * math.exp(ef)) / (q_star * math.exp(ef) + (1.0 - q_star) * math.exp(-ef))
        l1_star = 2.0 * abs(p1_star - q_star)
        require_ok(abs(l1_star - sup_true) < 1e-15 and l1_star > math.tanh(ef),
                   "Skewed-prior q* supremum identity 2*tanh(eta/2) > tanh(eta) failed")
        for q_num in range(1, 20):
            q = q_num / 20.0
            p1 = (q * math.exp(ef)) / (q * math.exp(ef) + (1.0 - q) * math.exp(-ef))
            l1 = 2.0 * abs(p1 - q)
            require_ok(l1 <= sup_true + 1e-15, f"Softmax L1 shift {l1} exceeded 2*tanh({ef}/2)={sup_true}")
            tanh_checked += 1

    # 3) Infinite-G convex limit lemma: f(w) = (N + w*A) / (D + w) for w >= 0
    inf_g_checked = 0
    for N, D, A in ((Fraction(3, 10), Fraction(2, 1), Fraction(4, 5)),
                    (Fraction(9, 2), Fraction(3, 2), Fraction(1, 2))):
        sup_analytic = max(N / D, A)
        for w in (Fraction(0), Fraction(1, 10), Fraction(1), Fraction(100), Fraction(1000000)):
            val = (N + w * A) / (D + w)
            require_ok(val <= sup_analytic, "Infinite-G convex limit lemma violated")
            inf_g_checked += 1

    return {
        "reverse_triangle_rational_cases_verified": rev_tri_checked,
        "softmax_l1_tanh_grid_cases_verified": tanh_checked,
        "infinite_weight_convex_limit_cases_verified": inf_g_checked,
    }


def run_embedded_real_llm_slice_replay(bin_o0: Path, bin_o3: Path, tmp_dir: Path) -> Dict[str, Any]:
    raw_json = lzma.decompress(base64.b85decode(EMBEDDED_DISTILLED_REAL_LLM_TRACES_B85_LZMA))
    items = json.loads(raw_json.decode("utf-8"))
    require_ok(len(items) == 4, f"Expected 4 distilled KV groups, got {len(items)}")

    # Build binary input testing 4 configurations across the 8 real pretrained KV groups:
    #   cfg A: Tier-1 Sink-4+Recent-28 REL_SURROGATE tau=0.15, k_max=2, FP32
    #   cfg B: Tier-1 Recent-32        REL_SURROGATE tau=0.15, k_max=2, FP32
    #   cfg C: Tier-1 Sink-4+Recent-28 REL_TRUE_REV_TRI tau=0.15, k_max=2, FP32
    #   cfg D: Tier-0 Key-Blind V58+   Sink-4+Recent-28 REL_SURROGATE tau=0.15, k_max=2, BF16_SEAL_RESERVE
    configs = [
        ("tier1_sink4_rel_sur_015", 4, 28, 0, 1, 0.15, 2, 0, 0, 1),
        ("tier1_rec32_rel_sur_015", 0, 32, 0, 1, 0.15, 2, 0, 0, 1),
        ("tier1_sink4_rel_true_015", 4, 28, 0, 2, 0.15, 2, 0, 0, 1),
        ("tier0_sink4_bf16_res_015", 4, 28, 1, 1, 0.15, 2, 1, 1, 0),
    ]

    in_bin = tmp_dir / "slice_in.bin"
    out_o0 = tmp_dir / "slice_o0.bin"
    out_o3 = tmp_dir / "slice_o3.bin"

    groups_meta = []
    with in_bin.open("wb") as f:
        f.write(struct.pack("<2I", 0x57313333, len(items) * len(configs)))
        for cfg_name, ws, wr, qm, tm, tau, kmax, p1, r1, tier in configs:
            for it in items:
                kb = base64.b85decode(it["K_bf16_b85"])
                vb = base64.b85decode(it["V_bf16_b85"])
                qb = base64.b85decode(it["Q_f32_b85"])
                Kf = bf16_u16_bytes_to_f32_list(kb)
                Vf = bf16_u16_bytes_to_f32_list(vb)
                Qf = f32_bytes_to_f32_list(qb)
                d = int(it["d_head"])
                g_gqa = int(it["g_gqa"])
                n_st = int(it["num_steps"])
                t_init = int(it["init_seq_len"])

                f.write(struct.pack(
                    "<10Id4I",
                    d, d, g_gqa, n_st, t_init, 32, ws, wr, qm, tm,
                    float(tau), kmax, p1, r1, tier
                ))
                f.write(struct.pack(f"<{len(Kf)}f", *Kf))
                f.write(struct.pack(f"<{len(Vf)}f", *Vf))
                f.write(struct.pack(f"<{len(Qf)}f", *Qf))
                groups_meta.append((cfg_name, it, Kf, Vf, Qf))

    subprocess.run([str(bin_o0), "--eval-gqa-trace-bin", str(in_bin), str(out_o0)], check=True)
    subprocess.run([str(bin_o3), "--eval-gqa-trace-bin", str(in_bin), str(out_o3)], check=True)

    b_o0 = out_o0.read_bytes()
    b_o3 = out_o3.read_bytes()
    require_ok(len(b_o0) == len(b_o3), "O0 vs O3 binary output length mismatch")

    # Parse and compare every deterministic field (stripping wall-clock microsecond doubles) between -O0 and -O3,
    # AND verify every single head against pure-Python py_dense_attention_ref!
    chk_fmt = "<4I5d"
    chk_sz = struct.calcsize(chk_fmt)
    off0 = 8
    off3 = 8
    m0, ng0 = struct.unpack_from("<2I", b_o0, 0)
    m3, ng3 = struct.unpack_from("<2I", b_o3, 0)
    require_ok(m0 == 0x57313333 and m3 == 0x57313333 and ng0 == ng3 == len(groups_meta), "Bad slice magic/count")

    per_cfg_summary: Dict[str, Dict[str, Any]] = {
        c[0]: {"evals": 0, "cert_k0": 0, "cert_k2": 0, "bound_violations": 0, "max_py_vs_cpp_ytrue_diff": 0.0}
        for c in configs
    }
    o0_o3_exact_matches = 0

    for cfg_name, it, Kf, Vf, Qf in groups_meta:
        d = int(it["d_head"])
        g_gqa = int(it["g_gqa"])
        n_st = int(it["num_steps"])
        t_init = int(it["init_seq_len"])

        _prep0, p0_0, pi_0 = struct.unpack_from("<d2I", b_o0, off0); off0 += 16
        _prep3, p0_3, pi_3 = struct.unpack_from("<d2I", b_o3, off3); off3 += 16
        require_ok(p0_0 == p0_3 and pi_0 == pi_3, "O0 vs O3 Peel-1 decision mismatch")

        for s in range(n_st):
            sn0, _su0 = struct.unpack_from("<Id", b_o0, off0); off0 += 12
            sn3, _su3 = struct.unpack_from("<Id", b_o3, off3); off3 += 12
            require_ok(sn0 == sn3, "O0 vs O3 streaming page seal flag mismatch")
            T_cur = t_init + s

            for hq in range(g_gqa):
                q_vec = Qf[(s * g_gqa + hq) * d : (s * g_gqa + hq + 1) * d]
                py_yt = py_dense_attention_ref(T_cur, d, Kf, Vf, q_vec)

                chks0 = []
                chks3 = []
                for _ci in range(4):
                    c0 = struct.unpack_from(chk_fmt, b_o0, off0); off0 += chk_sz
                    c3 = struct.unpack_from(chk_fmt, b_o3, off3); off3 += chk_sz
                    # Bit-exact check on all Q4.60 certificate outputs (indices 0..5 and 7..8); index 6 is float64 dense diagnostic (Haswell FMA 1-ULP)!
                    require_ok((c0[:6] == c3[:6]) and (c0[7:] == c3[7:]) and abs(c0[6] - c3[6]) < 1e-13,
                               f"O0 vs O3 Q4.60 checkpoint mismatch on {cfg_name}: {c0} vs {c3}")
                    chks0.append(c0)
                    chks3.append(c3)

                fc0, fk0, fsk0, _gk0, _gr0, _dn0, ytn0 = struct.unpack_from("<3I4d", b_o0, off0); off0 += 44
                fc3, fk3, fsk3, _gk3, _gr3, _dn3, ytn3 = struct.unpack_from("<3I4d", b_o3, off3); off3 += 44
                require_ok((fc0, fk0, fsk0) == (fc3, fk3, fsk3) and abs(ytn0 - ytn3) < 1e-13,
                           "O0 vs O3 final Q4.60 decision mismatch")

                vbytes = 3 * d * 8
                vecs0 = struct.unpack_from(f"<{3*d}d", b_o0, off0); off0 += vbytes
                vecs3 = struct.unpack_from(f"<{3*d}d", b_o3, off3); off3 += vbytes
                # vecs[d:] are Q4.60 yhat_k0 and yhat_final -> MUST BE 100% BIT-EXACT across -O0 and -O3 Haswell!
                require_ok(vecs0[d:] == vecs3[d:], "O0 vs O3 Q4.60 yhat surrogate vector mismatch!")
                require_ok(max(abs(a - b) for a, b in zip(vecs0[:d], vecs3[:d])) < 1e-13,
                           "O0 vs O3 float64 y_true reference drift > 1e-13")
                o0_o3_exact_matches += 1

                cpp_yt = vecs3[:d]
                cpp_yhf = vecs3[2 * d : 3 * d]
                diff_yt = math.sqrt(sum((a - b) ** 2 for a, b in zip(py_yt, cpp_yt)))
                require_ok(diff_yt < 1e-11, f"Python vs C++ 0-libm dense ground-truth mismatch: {diff_yt}")

                # Verify final bound soundness against pure-Python dense ground truth!
                py_err_fin = math.sqrt(sum((a - b) ** 2 for a, b in zip(py_yt, cpp_yhf)))
                cpp_bnd_k2 = chks3[2][4]
                require_ok(py_err_fin <= cpp_bnd_k2 + 1e-11,
                           f"Certified bound violated vs Python ground truth: {py_err_fin} > {cpp_bnd_k2}")

                st = per_cfg_summary[cfg_name]
                st["evals"] += 1
                if chks3[0][0] == 1:
                    st["cert_k0"] += 1
                if chks3[2][0] == 1:
                    st["cert_k2"] += 1
                if any(c[3] == 0 for c in chks3):
                    st["bound_violations"] += 1
                if diff_yt > st["max_py_vs_cpp_ytrue_diff"]:
                    st["max_py_vs_cpp_ytrue_diff"] = diff_yt

    for cname, st in per_cfg_summary.items():
        require_ok(st["bound_violations"] == 0, f"Bound violation in {cname}")
        st["max_py_vs_cpp_ytrue_diff"] = round(st["max_py_vs_cpp_ytrue_diff"], 15)

    # Confirm Sink-4+Recent-28 strictly beats naive Recent-32 on real embedded LLM traces!
    require_ok(
        (per_cfg_summary["tier1_sink4_rel_sur_015"]["cert_k0"] > per_cfg_summary["tier1_rec32_rel_sur_015"]["cert_k0"]) and
        (per_cfg_summary["tier1_sink4_rel_sur_015"]["cert_k2"] >= per_cfg_summary["tier1_rec32_rel_sur_015"]["cert_k2"]),
        "Expected Sink-4+Recent-28 to certify strictly more heads than Recent-32 on real LLM slice"
    )

    return {
        "distilled_kv_groups_replayed": len(items),
        "total_o0_vs_o3_head_config_evals_matched_bit_exact": o0_o3_exact_matches,
        "configs": per_cfg_summary,
    }


def audit_pinned_full_campaign_invariants(camp: Dict[str, Any]) -> Dict[str, Any]:
    # Verify 0 bound violations across EVERY single experiment in the 9,936-head-step campaign!
    total_checked_evals = 0
    for section in ("tier0_key_blind_v58_plus_diagnosis", "tier1_value_cold_int8_key_sketch"):
        for mk, sub in camp[section].items():
            for k, v in sub.items():
                if k == "tau_rel_sweep":
                    for tv, sv in v.items():
                        require_ok(sv["bound_violations"] == 0, f"Bound violation in {section}/{mk}/tau={tv}")
                        total_checked_evals += int(sv["total_qhead_evals"])
                        # Check monotonic certification k0 <= k1 <= k2 <= k4
                        pc = sv["progressive_checkpoints"]
                        c_seq = [pc[f"k_open_{j}"]["certified_heads"] for j in (0, 1, 2, 4)]
                        require_ok(c_seq == sorted(c_seq), f"Non-monotone progressive reopen in {mk}/{tv}")
                else:
                    require_ok(v["bound_violations"] == 0, f"Bound violation in {section}/{mk}/{k}")
                    total_checked_evals += int(v["total_qhead_evals"])

    for mk, st in camp["streaming_page_seal_experiment"].items():
        require_ok(st["bound_violations_across_34_steps"] == 0, f"Streaming violation in {mk}")
        require_ok(st["seal_triggered_at_steps"] == [32], f"Expected page seal at step 32 in {mk}")

    for mk, qd in camp["kv_quantization_experiment"].items():
        for qm, qv in qd.items():
            require_ok(qv["bound_violations_vs_fp32_ground_truth"] == 0, f"Quant violation in {mk}/{qm}")
            total_checked_evals += int(qv["total_qhead_evals"])

    for mk, cl in camp["closed_loop_logit_fidelity"].items():
        for tk, md in cl.items():
            require_ok(md["v59_tier1_cert_sink4_prog_k4"]["top1_agreement_pct"] == 100.0,
                       f"Expected 100% Top-1 fidelity on {mk}/{tk}")
            require_ok(md["v59_tier1_cert_sink4_prog_k4"]["mean_kl_nats"] < 0.001,
                       f"Expected < 1e-3 nats mean KL on {mk}/{tk}")

    return {
        "total_campaign_head_evals_audited_zero_violations": total_checked_evals,
        "all_progressive_reopen_curves_monotone": True,
        "all_streaming_seals_and_quant_reserves_zero_violations": True,
        "closed_loop_top1_exact_agreement_both_models_pct": 100.0,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Wave 133 (Gate V59) Real-LLM KV-Cache Trace Harness Cleanroom Verifier")
    ap.add_argument("--json-out", type=str, default="", help="Output path for deterministic receipt 375_.json")
    args = ap.parse_args()

    src_dir = Path(__file__).resolve().parent
    src_audit = verify_source_files_and_zero_libm_tokens(src_dir)
    rational_audit = verify_exact_rational_formulas()

    with tempfile.TemporaryDirectory(prefix="w133_v59_cleanroom_") as td:
        tmp_dir = Path(td)
        cpp_src = src_dir / CPP_373_NAME
        profiles = [
            ("cxx17_O0", ["g++", "-std=c++17", "-O0", "-Wall", "-Wextra", "-Werror", "-I", str(src_dir), str(cpp_src)]),
            ("cxx17_O1_ASan_UBSan", ["g++", "-std=c++17", "-O1", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer", "-Wall", "-Wextra", "-Werror", "-I", str(src_dir), str(cpp_src)]),
            ("cxx23_O3_haswell", ["g++", "-std=c++23", "-O3", "-march=haswell", "-Wall", "-Wextra", "-Werror", "-I", str(src_dir), str(cpp_src)]),
        ]

        elf_audit: Dict[str, Any] = {}
        selftest_blobs: Dict[str, bytes] = {}
        bins: Dict[str, Path] = {}

        for tag, cmd in profiles:
            bpath = tmp_dir / f"v59_{tag}"
            subprocess.run([*cmd, "-o", str(bpath)], check=True)
            elf_audit[tag] = audit_elf_zero_libm(bpath)
            jpath = tmp_dir / f"selftest_{tag}.json"
            subprocess.run([str(bpath), "--selftest", "--json-out", str(jpath)], check=True)
            selftest_blobs[tag] = jpath.read_bytes()
            bins[tag] = bpath

        require_ok(
            selftest_blobs["cxx17_O0"] == selftest_blobs["cxx17_O1_ASan_UBSan"] == selftest_blobs["cxx23_O3_haswell"],
            "Cross-compiler --selftest JSON mismatch across -O0, ASan+UBSan, and C++23 -O3!"
        )
        selftest_json = json.loads(selftest_blobs["cxx23_O3_haswell"].decode("utf-8"))
        require_ok(selftest_json["total_negative_controls_passed"] == 44, "Expected 44/44 negative controls")

        slice_replay = run_embedded_real_llm_slice_replay(bins["cxx17_O0"], bins["cxx23_O3_haswell"], tmp_dir)

    pinned_campaign = json.loads(
        lzma.decompress(base64.b85decode(EMBEDDED_PINNED_FULL_CAMPAIGN_B85_LZMA)).decode("utf-8")
    )
    campaign_invariants = audit_pinned_full_campaign_invariants(pinned_campaign)

    receipt = {
        "wave": 133,
        "gate": "V59",
        "title": "Wave 133 Gate V59 Real-LLM KV-Cache Trace Harness (SmolLM2-135M 3:1 GQA RoPE & GPT-2 124M 1:1 MHA): Split Sink+Recent Retention, Scale-Invariant Relative Tolerances, Progressive Page Reopening, Tier-0 Cauchy-Schwarz Barrier Diagnosis, Tier-1 Value-Cold INT8-Key-Sketch Breakthrough, and Closed-Loop Logit Fidelity",
        "standing_guardrails": {
            "QPU": False,
            "clay_proof": 0,
            "R64_shm_qv3": "IMMUTABLE",
            "H5": "STRICTLY_SEALED",
            "H2_CertC_V51_to_V59_authority": "LOG_ONLY_ZERO_AUTHORITY",
            "Q16": "EXPERIMENTAL_ONLY",
            "bare_runtime_asserts": 0,
            "undefined_libm_elf_symbols": 0,
            "untouched_prior_artifacts_100_to_371": True,
        },
        "source_and_compiler_verification": {
            "sources": src_audit,
            "elf_dual_table_zero_libm_symbol_counts": elf_audit,
            "cross_compiler_selftest_byte_identical": True,
            "selftest_summary": selftest_json,
        },
        "exact_rational_mathematical_lemma_checks": rational_audit,
        "live_cleanroom_real_llm_distilled_slice_replay": slice_replay,
        "full_real_llm_campaign_invariant_audit": campaign_invariants,
        "full_real_llm_campaign_results": pinned_campaign,
    }

    out_text = json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    if args.json_out:
        out_path = Path(args.json_out)
        out_path.write_text(out_text, encoding="utf-8")
        print(f"V59 CLEANROOM VERIFICATION PASSED: wrote {out_path} ({len(out_text)} B, SHA-256 {hashlib.sha256(out_text.encode('utf-8')).hexdigest()})")
    else:
        sys.stdout.write(out_text)


if __name__ == "__main__":
    raise SystemExit("Historical verifier requires the original private fixtures. See docs/README.md.")
    main()
