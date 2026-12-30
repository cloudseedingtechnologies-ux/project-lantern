#!/usr/bin/env python3
"""Fail-closed offline static auditor for Project Lantern V72.14 ("HBM-Breaker").

Zero bare Python `assert` statements (0 ast.Assert nodes). Zero GPU execution.
Performs:
  1. Lexer-aware brace/paren/bracket balance across entire file.
  2. Exact baseline preservation audit of ALL 42 prior kernels & ALL 12 prior launchers/profilers.
  3. Complete 49-kernel inventory with __launch_bounds__ and exact static __shared__ bytes
     (all <= 48,128 B AND v714_s0_dp4a_u4_gqa_kernel <= 16,384 B!).
  4. Zero `uint8_t` arrays in __shared__ in any v714_* kernel or V72.14 helper.
  5. Zero __syncthreads() inside non-uniform thread-id branches in any v714_* kernel or V72.14 helper.
  6. Zero large per-thread local arrays (> 8 scalars) in any v714_* kernel or V72.14 helper.
  7. Zero quarantined `407` paths, zero `assert(`, zero `std::` cmath calls in device code.
  8. Full host `g++ -std=c++17 -fsyntax-only -Wall` mock-CUDA type & warning check (0 errors, 0 V72.14 warnings!).
  9. Self-AST check proving 0 ast.Assert nodes in our Python scripts.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

BASELINE_PATH = Path(
    "/opt/lantern/"
    "private-workspace/scratch/"
    "v72_13_slayer_and_qforge_m7_2026-12-28/gpu_v72_13/"
    "lantern_v72_13_d128_gpu.cu"
)
OUT_DIR = Path(
    "/opt/lantern/"
    "private-workspace/scratch/"
    "v72_14_hbm_breaker_and_crew_audit_2026-12-29/gpu_v72_14"
)
TARGET_PATH = OUT_DIR / "lantern_v72_14_d128_gpu.cu"
RECEIPT_PATH = OUT_DIR / "v72_14_static_audit_receipt.json"

MAX_STATIC_SMEM_BYTES = 48128
MAX_S0_DP4A_SMEM_BYTES = 16384

TYPE_SIZES: Dict[str, int] = {
    "bool": 1,
    "char": 1,
    "int8_t": 1,
    "uint8_t": 1,
    "int16_t": 2,
    "uint16_t": 2,
    "int": 4,
    "unsigned": 4,
    "int32_t": 4,
    "uint32_t": 4,
    "float": 4,
    "float2": 8,
    "int2": 8,
    "float4": 16,
    "uint4": 16,
    "double": 8,
    "int64_t": 8,
    "uint64_t": 8,
    "long long": 8,
    "unsigned long long": 8,
    "OgdSharedScratch": 640,
}


def require_ok(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(msg)


def strip_comments_and_strings(code: str) -> str:
    """Replace comments and string/char literals with spaces, preserving newlines."""
    out: List[str] = []
    i = 0
    n = len(code)
    while i < n:
        c = code[i]
        nxt = code[i + 1] if i + 1 < n else ""
        if c == "/" and nxt == "/":
            while i < n and code[i] != "\n":
                out.append(" ")
                i += 1
        elif c == "/" and nxt == "*":
            out.append(" ")
            out.append(" ")
            i += 2
            while i < n:
                if code[i] == "*" and i + 1 < n and code[i + 1] == "/":
                    out.append(" ")
                    out.append(" ")
                    i += 2
                    break
                out.append("\n" if code[i] == "\n" else " ")
                i += 1
        elif c == '"':
            out.append(" ")
            i += 1
            while i < n:
                if code[i] == "\\" and i + 1 < n:
                    out.append(" ")
                    out.append(" ")
                    i += 2
                    continue
                if code[i] == '"':
                    out.append(" ")
                    i += 1
                    break
                out.append("\n" if code[i] == "\n" else " ")
                i += 1
        elif c == "'":
            out.append(" ")
            i += 1
            while i < n:
                if code[i] == "\\" and i + 1 < n:
                    out.append(" ")
                    out.append(" ")
                    i += 2
                    continue
                if code[i] == "'":
                    out.append(" ")
                    i += 1
                    break
                out.append("\n" if code[i] == "\n" else " ")
                i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def check_delimiters(clean_code: str) -> Dict[str, object]:
    stack: List[Tuple[str, int]] = []
    pairs = {"}": "{", ")": "(", "]": "["}
    counts = {"{": 0, "}": 0, "(": 0, ")": 0, "[": 0, "]": 0}
    line = 1
    errors: List[str] = []
    for ch in clean_code:
        if ch == "\n":
            line += 1
            continue
        if ch in "{([":
            counts[ch] += 1
            stack.append((ch, line))
        elif ch in "})]":
            counts[ch] += 1
            if not stack or stack[-1][0] != pairs[ch]:
                errors.append(f"Mismatch '{ch}' at line {line} (top={stack[-1] if stack else None})")
                if len(errors) >= 10:
                    break
            else:
                stack.pop()
    if stack:
        errors.append(f"Unclosed delimiters at EOF: {stack[:5]}")
    return {"balanced": len(errors) == 0, "counts": counts, "errors": errors}


def extract_function_body(clean_code: str, raw_code: str, start_pos: int) -> Tuple[str, str, int]:
    """From start of a function signature, locate opening '{' and matching '}'."""
    brace = clean_code.find("{", start_pos)
    require_ok(brace >= 0, f"Could not find opening brace after offset {start_pos}")
    depth = 0
    i = brace
    n = len(clean_code)
    while i < n:
        ch = clean_code[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return clean_code[brace : i + 1], raw_code[brace : i + 1], i + 1
        i += 1
    raise RuntimeError(f"Unclosed function body starting at offset {brace}")


def extract_all_kernels(raw_code: str, clean_code: str) -> List[Dict[str, object]]:
    pat = re.compile(
        r"__global__\s*(?:__launch_bounds__\s*\(([^)]*)\)\s*)?void\s+(\w+)\s*\(",
        re.S,
    )
    kernels: List[Dict[str, object]] = []
    for m in pat.finditer(clean_code):
        lb = (m.group(1) or "").strip()
        name = m.group(2)
        line_no = clean_code[: m.start()].count("\n") + 1
        body_clean, body_raw, end_pos = extract_function_body(clean_code, raw_code, m.end())
        end_line = clean_code[:end_pos].count("\n") + 1
        kernels.append(
            {
                "name": name,
                "line": line_no,
                "end_line": end_line,
                "launch_bounds": lb if lb else "none",
                "body_clean": body_clean,
                "body_raw": body_raw,
            }
        )
    return kernels


def compute_shared_mem_audit(body_clean: str) -> Dict[str, object]:
    """Parse every `__shared__ <type> <decl1>, <decl2>, ...;` in a kernel body."""
    pat = re.compile(r"\b__shared__\s+([^;]+);")
    total_bytes = 0
    decls: List[Dict[str, object]] = []
    uint8_shared: List[str] = []
    unknown_types: List[str] = []

    for m in pat.finditer(body_clean):
        stmt = " ".join(m.group(1).split())
        tokens = stmt.split()
        idx = 0
        while idx < len(tokens) and tokens[idx] in ("const", "volatile", "struct"):
            idx += 1
        tname = tokens[idx]
        idx += 1
        if tname in ("unsigned", "long") and idx < len(tokens) and tokens[idx] in ("int", "long", "char", "short"):
            tname = tname + " " + tokens[idx]
            idx += 1
            if tname == "unsigned long" and idx < len(tokens) and tokens[idx] == "long":
                tname = "unsigned long long"
                idx += 1
        rest = " ".join(tokens[idx:])
        if tname not in TYPE_SIZES:
            unknown_types.append(f"{tname} in '{stmt}'")
            elem_sz = 8
        else:
            elem_sz = TYPE_SIZES[tname]

        for part in rest.split(","):
            part = part.strip()
            if not part:
                continue
            if "=" in part:
                part = part.split("=", 1)[0].strip()
            nm_m = re.match(r"(\w+)(.*)", part)
            if not nm_m:
                continue
            vname = nm_m.group(1)
            dims_str = nm_m.group(2)
            dims = [int(d) for d in re.findall(r"\[\s*(\d+)\s*\]", dims_str)]
            elems = 1
            for d in dims:
                elems *= d
            nbytes = elems * elem_sz
            align = min(16, elem_sz)
            if total_bytes % align != 0:
                total_bytes += align - (total_bytes % align)
            total_bytes += nbytes
            decls.append({"type": tname, "name": vname, "dims": dims, "bytes": nbytes})
            if tname == "uint8_t" and dims:
                uint8_shared.append(f"{tname} {vname}{dims_str}")

    return {
        "static_smem_bytes": total_bytes,
        "decl_count": len(decls),
        "decls": decls,
        "uint8_shared_arrays": uint8_shared,
        "unknown_types": unknown_types,
    }


def check_nonuniform_syncthreads(body_clean: str) -> List[str]:
    """Detect any `__syncthreads()` nested inside a thread-dependent `if (...)` or `for/while (...)` branch."""
    violations: List[str] = []
    n = len(body_clean)
    i = 0
    block_stack: List[Tuple[bool, str]] = []
    pending_thread_branch: Tuple[bool, str] | None = None

    thread_cond_re = re.compile(r"\b(tid|c|lane|warp|threadIdx\.x)\b")
    while i < n:
        if body_clean.startswith("__syncthreads", i):
            for is_tdep, cond_txt in block_stack:
                if is_tdep:
                    line_off = body_clean[:i].count("\n") + 1
                    violations.append(f"__syncthreads() at body_line {line_off} inside thread-dep branch: ({cond_txt})")
                    break
            i += len("__syncthreads")
            continue

        m_ctrl = re.match(r"\b(if|while)\s*\(", body_clean[i:])
        if m_ctrl:
            p0 = body_clean.find("(", i)
            depth = 0
            j = p0
            while j < n:
                if body_clean[j] == "(":
                    depth += 1
                elif body_clean[j] == ")":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            cond = " ".join(body_clean[p0 + 1 : j].split())
            is_tdep = bool(thread_cond_re.search(cond))
            k = j + 1
            while k < n and body_clean[k].isspace():
                k += 1
            if k < n and body_clean[k] == "{":
                pending_thread_branch = (is_tdep, f"{m_ctrl.group(1)} ({cond})")
                i = k
                continue
            else:
                semi = body_clean.find(";", k)
                if is_tdep and semi > k and "__syncthreads" in body_clean[k:semi]:
                    line_off = body_clean[:k].count("\n") + 1
                    violations.append(f"Single-stmt __syncthreads() at body_line {line_off} inside {m_ctrl.group(1)} ({cond})")
                i = j + 1
                continue

        ch = body_clean[i]
        if ch == "{":
            if pending_thread_branch is not None:
                block_stack.append(pending_thread_branch)
                pending_thread_branch = None
            else:
                block_stack.append((False, ""))
        elif ch == "}":
            if block_stack:
                block_stack.pop()
        i += 1

    return violations


def check_large_local_arrays(body_clean: str) -> List[str]:
    """Flag any non-__shared__, non-constexpr local array with > 8 scalar elements."""
    hits: List[str] = []
    arr_re = re.compile(
        r"(?<!__shared__\s)\b(?:float|double|int|uint32_t|uint16_t|uint8_t|int64_t|uint64_t)\s+(\w+)\s*((?:\[\s*\d+\s*\])+)\s*[;=]"
    )
    for line_idx, line in enumerate(body_clean.splitlines(), 1):
        if "__shared__" in line or "constexpr" in line or "static " in line or "__constant__" in line:
            continue
        for m in arr_re.finditer(line):
            dims = [int(d) for d in re.findall(r"\[\s*(\d+)\s*\]", m.group(2))]
            elems = 1
            for d in dims:
                elems *= d
            if elems > 8:
                hits.append(f"body_line {line_idx}: {m.group(0).strip()} ({elems} scalars)")
    return hits


def find_v714_line_ranges(raw_code: str) -> List[Tuple[int, int]]:
    """Identify all line ranges added for V72.14 so we can assert 0 -Wall warnings in V72.14 code."""
    lines = raw_code.splitlines()
    ranges: List[Tuple[int, int]] = []
    markers = [
        ("struct V714Config {", "static V714Config g_v14_cfg;"),
        ("// V72.14 HBM-Breaker auxiliary buffers", "unsigned long long *d_v14_fold_stats = nullptr;"),
        ('cuda_chk(cudaMalloc(&d_v14_cv_norm_hi,', 'cuda_chk(cudaMalloc(&d_v14_fold_stats,'),
        ("cf(d_v14_cv_norm_hi);", "cf(d_v14_cv_norm_hi);"),
        ("// PROJECT LANTERN V72.14 (\"HBM-BREAKER\")", "// LAUNCHERS + RKV1 LOADER + MODES"),
        ("void launch_v714_seal_aux(", "struct RkvFile { std::string path;"),
        ("// Attack 25 (V72.14 Tail-Fold", "return (total_fa_all == 0 && v13_mask_mismatch == 0"),
        ("int run_paired_v14(", "// MODE 3: V72.5 TRUE CHECKED"),
        ("int main(int argc, char** argv)", "return 2;"),
    ]
    for start_tok, end_tok in markers:
        s_ln = None
        for idx, ln in enumerate(lines, 1):
            if s_ln is None and start_tok in ln:
                s_ln = idx
            elif s_ln is not None and end_tok in ln:
                ranges.append((s_ln, idx))
                break
    return ranges


def run_gpp_syntax_typecheck(raw_code: str) -> Dict[str, object]:
    """Run `g++ -std=c++17 -fsyntax-only -Wall` on a mock-CUDA translation of the ENTIRE file."""
    gpp = shutil.which("g++")
    if not gpp:
        return {"ran": False, "passed": False, "error": "g++ not found"}

    def repl_launch(m: re.Match[str]) -> str:
        name = m.group(1)
        cfg = m.group(2)
        return f"([&](auto&&... _cfg){{ (void)sizeof...(_cfg); }}({cfg}), &{name})("

    transformed = re.sub(r"\b(\w+)\s*<<<([^>]+?)>>>\s*\(", repl_launch, raw_code, flags=re.S)
    transformed = transformed.replace("#include <cuda_bf16.h>", "// mock cuda_bf16.h")
    transformed = transformed.replace("#include <cuda_runtime.h>", "// mock cuda_runtime.h")

    mock_hdr = r"""
#pragma once
#include <cstdint>
#include <cmath>
#include <cstring>
#include <algorithm>
#define __global__
#define __device__
#define __host__
#define __forceinline__ inline
#define __shared__
#define __constant__
#define __restrict__
#define __launch_bounds__(...)

using std::isfinite;
using std::fabs;
using std::fabsf;
using std::fmax;
using std::fmaxf;
using std::fmin;
using std::fminf;
using std::sqrt;
using std::sqrtf;

struct dim3 {
  unsigned x = 1, y = 1, z = 1;
  dim3(unsigned a = 1, unsigned b = 1, unsigned c = 1) : x(a), y(b), z(c) {}
  dim3(int a, int b = 1, int c = 1) : x(unsigned(a)), y(unsigned(b)), z(unsigned(c)) {}
};
struct uint3 { unsigned x, y, z; };
struct int2 { int x, y; };
struct float2 { float x, y; };
struct float4 { float x, y, z, w; };
struct uint4 { unsigned x, y, z, w; };
inline int2 make_int2(int x, int y) { return {x, y}; }
inline float2 make_float2(float x, float y) { return {x, y}; }
inline float4 make_float4(float x, float y, float z, float w) { return {x, y, z, w}; }
inline uint4 make_uint4(unsigned x, unsigned y, unsigned z, unsigned w) { return {x, y, z, w}; }

static uint3 threadIdx{}, blockIdx{}, blockDim{}, gridDim{};

using cudaError_t = int;
using cudaStream_t = void*;
using cudaEvent_t = void*;
constexpr cudaError_t cudaSuccess = 0;
constexpr int cudaMemcpyHostToDevice = 1;
constexpr int cudaMemcpyDeviceToHost = 2;
constexpr int cudaHostAllocDefault = 0;
constexpr int cudaHostAllocMapped = 1;
constexpr int cudaHostRegisterDefault = 0;
constexpr int cudaFuncAttributePreferredSharedMemoryCarveout = 1;
constexpr int cudaSharedmemCarveoutMaxShared = 100;

struct cudaDeviceProp { char name[256]; };
inline const char* cudaGetErrorString(cudaError_t) { return "ok"; }
inline cudaError_t cudaGetDeviceProperties(cudaDeviceProp*, int) { return 0; }
template <typename T> inline cudaError_t cudaMalloc(T**, size_t) { return 0; }
inline cudaError_t cudaFree(void*) { return 0; }
template <typename T> inline cudaError_t cudaHostAlloc(T**, size_t, unsigned) { return 0; }
inline cudaError_t cudaFreeHost(void*) { return 0; }
template <typename T> inline cudaError_t cudaHostGetDevicePointer(T**, void*, unsigned) { return 0; }
inline cudaError_t cudaHostRegister(void*, size_t, unsigned) { return 0; }
inline cudaError_t cudaHostUnregister(void*) { return 0; }
inline cudaError_t cudaMemcpy(void*, const void*, size_t, int) { return 0; }
inline cudaError_t cudaMemcpyAsync(void*, const void*, size_t, int, cudaStream_t = 0) { return 0; }
inline cudaError_t cudaMemcpy2DAsync(void*, size_t, const void*, size_t, size_t, size_t, int, cudaStream_t = 0) { return 0; }
inline cudaError_t cudaMemset(void*, int, size_t) { return 0; }
inline cudaError_t cudaMemsetAsync(void*, int, size_t, cudaStream_t = 0) { return 0; }
inline cudaError_t cudaDeviceSynchronize() { return 0; }
inline cudaError_t cudaMemGetInfo(size_t*, size_t*) { return 0; }
inline cudaError_t cudaEventCreate(cudaEvent_t*) { return 0; }
inline cudaError_t cudaEventDestroy(cudaEvent_t) { return 0; }
inline cudaError_t cudaEventRecord(cudaEvent_t, cudaStream_t = 0) { return 0; }
inline cudaError_t cudaEventSynchronize(cudaEvent_t) { return 0; }
inline cudaError_t cudaEventElapsedTime(float*, cudaEvent_t, cudaEvent_t) { return 0; }
template <typename F> inline cudaError_t cudaFuncSetAttribute(F, int, int) { return 0; }
template <typename T> inline cudaError_t cudaMemcpyToSymbol(const T&, const void*, size_t) { return 0; }

inline void __syncthreads() {}
inline float __uint_as_float(unsigned u) { float f; std::memcpy(&f, &u, 4); return f; }
inline unsigned __float_as_uint(float f) { unsigned u; std::memcpy(&u, &f, 4); return u; }
inline double __longlong_as_double(long long x) { double d; std::memcpy(&d, &x, 8); return d; }
inline long long __double_as_longlong(double d) { long long x; std::memcpy(&x, &d, 8); return x; }

inline float __fadd_rn(float a, float b) { return a + b; }
inline float __fadd_ru(float a, float b) { return a + b; }
inline float __fadd_rd(float a, float b) { return a + b; }
inline float __fsub_rn(float a, float b) { return a - b; }
inline float __fsub_ru(float a, float b) { return a - b; }
inline float __fsub_rd(float a, float b) { return a - b; }
inline float __fmul_rn(float a, float b) { return a * b; }
inline float __fmul_ru(float a, float b) { return a * b; }
inline float __fmul_rd(float a, float b) { return a * b; }
inline float __fdiv_rn(float a, float b) { return a / b; }
inline float __fdiv_ru(float a, float b) { return a / b; }
inline float __fdiv_rd(float a, float b) { return a / b; }
inline float __fsqrt_ru(float a) { return std::sqrt(a); }
inline float __fsqrt_rd(float a) { return std::sqrt(a); }
inline float __fmaf_rn(float a, float b, float c) { return a * b + c; }

inline double __dadd_rn(double a, double b) { return a + b; }
inline double __dadd_ru(double a, double b) { return a + b; }
inline double __dadd_rd(double a, double b) { return a + b; }
inline double __dsub_rn(double a, double b) { return a - b; }
inline double __dsub_ru(double a, double b) { return a - b; }
inline double __dsub_rd(double a, double b) { return a - b; }
inline double __dmul_rn(double a, double b) { return a * b; }
inline double __dmul_ru(double a, double b) { return a * b; }
inline double __dmul_rd(double a, double b) { return a * b; }
inline double __ddiv_rn(double a, double b) { return a / b; }
inline double __ddiv_ru(double a, double b) { return a / b; }
inline double __ddiv_rd(double a, double b) { return a / b; }
inline double __dsqrt_ru(double a) { return std::sqrt(a); }
inline double __dsqrt_rd(double a) { return std::sqrt(a); }
inline float __double2float_rd(double x) { return static_cast<float>(x); }
inline float __double2float_ru(double x) { return static_cast<float>(x); }
inline int __float2int_rn(float x) { return static_cast<int>(x); }
inline uint64_t __umul64hi(uint64_t a, uint64_t b) { return static_cast<uint64_t>((static_cast<__uint128_t>(a) * b) >> 64); }

template <typename T> inline T __shfl_xor_sync(unsigned, T v, int) { return v; }
template <typename T> inline T __shfl_up_sync(unsigned, T v, unsigned) { return v; }
template <typename T> inline T __shfl_down_sync(unsigned, T v, unsigned) { return v; }
inline unsigned __ballot_sync(unsigned, int) { return 0u; }
inline int __any_sync(unsigned, int) { return 0; }
inline int __popc(unsigned x) { return __builtin_popcount(x); }
inline int __ffs(unsigned x) { return __builtin_ffs(static_cast<int>(x)); }
inline int __clzll(long long x) { return __builtin_clzll(static_cast<unsigned long long>(x)); }
inline int __dp4a(int, int, int c) { return c; }
template <typename T> inline T atomicOr(T* p, T v) { T old = *p; *p = old | v; return old; }
template <typename T> inline T atomicAdd(T* p, T v) { T old = *p; *p = old + v; return old; }
inline float atomicMax(float* p, float v) { float old = *p; if (v > old) *p = v; return old; }
inline int atomicMax(int* p, int v) { int old = *p; if (v > old) *p = v; return old; }
"""

    v14_ranges = find_v714_line_ranges(raw_code)
    with tempfile.TemporaryDirectory(prefix="v72_14_synchk_") as td:
        td_path = Path(td)
        hdr_p = td_path / "cuda_mock.hpp"
        cpp_p = td_path / "lantern_v72_14_check.cpp"
        hdr_p.write_text(mock_hdr, encoding="utf-8")
        cpp_p.write_text(transformed, encoding="utf-8")
        cmd = [
            "taskset", "-c", "0", "nice", "-n", "19",
            gpp, "-std=c++17", "-fsyntax-only", "-Wall",
            "-Wno-unknown-pragmas", "-Wno-unused-function",
            "-include", str(hdr_p),
            str(cpp_p),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        v14_warnings: List[str] = []
        all_warnings: List[str] = []
        for ln in res.stderr.splitlines():
            m = re.search(r"lantern_v72_14_check\.cpp:(\d+):\d+:\s+(warning|error):", ln)
            if m:
                lno = int(m.group(1))
                kind = m.group(2)
                if kind == "warning":
                    all_warnings.append(ln)
                    if any(a <= lno <= b for a, b in v14_ranges):
                        v14_warnings.append(ln)
        return {
            "ran": True,
            "passed": res.returncode == 0,
            "returncode": res.returncode,
            "total_wall_warnings": len(all_warnings),
            "v714_wall_warnings_count": len(v14_warnings),
            "v714_wall_warnings": v14_warnings[:20],
            "v714_checked_line_ranges": v14_ranges,
            "stderr_tail": res.stderr[-4000:] if res.stderr else "",
        }


def count_ast_asserts(py_path: Path) -> int:
    tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
    return sum(1 for node in ast.walk(tree) if isinstance(node, ast.Assert))


def main() -> None:
    require_ok(BASELINE_PATH.exists(), f"Missing baseline: {BASELINE_PATH}")
    require_ok(TARGET_PATH.exists(), f"Missing target: {TARGET_PATH}")

    base_raw = BASELINE_PATH.read_text(encoding="utf-8")
    raw = TARGET_PATH.read_text(encoding="utf-8")
    base_clean = strip_comments_and_strings(base_raw)
    clean = strip_comments_and_strings(raw)

    base_sha = hashlib.sha256(base_raw.encode("utf-8")).hexdigest()
    target_sha = hashlib.sha256(raw.encode("utf-8")).hexdigest()

    # 1. Delimiter balance
    delim = check_delimiters(clean)

    # 2. Extract all kernels in V72.13 baseline vs V72.14
    base_kernels = extract_all_kernels(base_raw, base_clean)
    all_kernels = extract_all_kernels(raw, clean)
    base_kmap = {k["name"]: k["body_raw"] for k in base_kernels}

    prior_preserved: List[str] = []
    prior_modified: List[str] = []
    v714_kernels: List[Dict[str, object]] = []
    kernel_table: List[Dict[str, object]] = []
    max_smem_bytes = 0
    max_smem_kernel = ""
    max_v714_smem_bytes = 0
    max_v714_smem_kernel = ""
    s0_dp4a_smem_bytes = -1
    smem_over_limit: List[str] = []
    v714_uint8_smem_violations: List[str] = []
    v714_nonuniform_sync_violations: List[str] = []
    v714_large_local_arr_violations: List[str] = []
    v714_cmath_device_violations: List[str] = []

    cmath_re = re.compile(r"\bstd::(?:sqrt|fabs|fmax|fmin|isfinite|exp|log|pow|floor|ceil)\b")

    for k in all_kernels:
        kname = str(k["name"])
        smem = compute_shared_mem_audit(str(k["body_clean"]))
        sb = int(smem["static_smem_bytes"])
        if sb > max_smem_bytes:
            max_smem_bytes = sb
            max_smem_kernel = kname
        if sb > MAX_STATIC_SMEM_BYTES:
            smem_over_limit.append(f"{kname}: {sb} B > {MAX_STATIC_SMEM_BYTES} B")

        is_prior = kname in base_kmap
        if is_prior:
            if k["body_raw"] == base_kmap[kname]:
                prior_preserved.append(kname)
            else:
                prior_modified.append(kname)

        is_v714 = kname.startswith("v714_")
        sync_v: List[str] = []
        loc_v: List[str] = []
        cm_v: List[str] = []
        if is_v714:
            if sb > max_v714_smem_bytes:
                max_v714_smem_bytes = sb
                max_v714_smem_kernel = kname
            if kname == "v714_s0_dp4a_u4_gqa_kernel":
                s0_dp4a_smem_bytes = sb
            if smem["uint8_shared_arrays"]:
                for u in smem["uint8_shared_arrays"]:
                    v714_uint8_smem_violations.append(f"{kname}: {u}")
            sync_v = check_nonuniform_syncthreads(str(k["body_clean"]))
            for sv in sync_v:
                v714_nonuniform_sync_violations.append(f"{kname}: {sv}")
            loc_v = check_large_local_arrays(str(k["body_clean"]))
            for lv in loc_v:
                v714_large_local_arr_violations.append(f"{kname}: {lv}")
            for cm in cmath_re.findall(str(k["body_clean"])):
                cm_v.append(cm)
                v714_cmath_device_violations.append(f"{kname}: {cm}")
            v714_kernels.append({"name": kname, "line": k["line"], "smem_bytes": sb, "launch_bounds": k["launch_bounds"]})

        kernel_table.append(
            {
                "name": kname,
                "line": k["line"],
                "family": "v714" if is_v714 else "prior",
                "launch_bounds": k["launch_bounds"],
                "static_smem_bytes": sb,
                "smem_ok": sb <= MAX_STATIC_SMEM_BYTES,
                "uint8_shared_arrays": smem["uint8_shared_arrays"],
                "unknown_smem_types": smem["unknown_types"],
                "nonuniform_sync_count": len(sync_v),
                "large_local_array_count": len(loc_v),
            }
        )

    # Also audit V72.14 device helpers `d_dp4a_u32` and `d_ogd_proj_cert_block_soa_v14_f32`!
    for hname in ("d_dp4a_u32", "d_ogd_proj_cert_block_soa_v14_f32"):
        hpos = clean.find(hname)
        require_ok(hpos >= 0, f"Missing V72.14 helper: {hname}")
        hclean, _, _ = extract_function_body(clean, raw, hpos)
        for sv in check_nonuniform_syncthreads(hclean):
            v714_nonuniform_sync_violations.append(f"{hname}: {sv}")
        for lv in check_large_local_arrays(hclean):
            v714_large_local_arr_violations.append(f"{hname}: {lv}")
        for cm in cmath_re.findall(hclean):
            v714_cmath_device_violations.append(f"{hname}: {cm}")

    # Check ALL 12 prior launchers/profilers untouched
    prior_launchers = [
        "launch_v74",
        "launch_dense_fast",
        "launch_dense_gqa",
        "launch_v710",
        "launch_v711",
        "launch_v712_seal_supertree",
        "launch_v712",
        "profile_stages_v710_or_v711",
        "profile_stages_v712",
        "launch_v713_seal_supertree",
        "launch_v713",
        "profile_stages_v713",
    ]
    launcher_preserved: Dict[str, bool] = {}
    for ln in prior_launchers:
        p_b = base_clean.find(f" {ln}(")
        p_t = clean.find(f" {ln}(")
        if p_b < 0 or p_t < 0:
            launcher_preserved[ln] = False
            continue
        _, body_b, _ = extract_function_body(base_clean, base_raw, p_b)
        _, body_t, _ = extract_function_body(clean, raw, p_t)
        launcher_preserved[ln] = (body_b == body_t)

    # Global hygiene checks: zero quarantined 407, zero `assert(`
    q407_hits = re.findall(r"(?:^|[^0-9])407(?:[^0-9]|$)", raw)
    assert_hits = re.findall(r"\bassert\s*\(", clean)

    # Host g++ -std=c++17 -fsyntax-only -Wall mock-CUDA type & warning verification
    gpp_check = run_gpp_syntax_typecheck(raw)

    # Python AST check (0 bare asserts in our scripts!)
    py_scripts = [OUT_DIR / "build_v72_14_cu.py", OUT_DIR / "audit_v72_14_cu_static.py"]
    py_assert_counts = {p.name: count_ast_asserts(p) for p in py_scripts if p.exists()}

    # Overall verdict
    all_checks = {
        "delimiter_balanced": bool(delim["balanced"]),
        "prior_42_kernels_exact_preserved": (
            len(base_kernels) == 42 and len(prior_preserved) == 42 and len(prior_modified) == 0
        ),
        "prior_12_launchers_exact_preserved": all(launcher_preserved.values()),
        "v714_7_kernels_present": len(v714_kernels) == 7,
        "total_49_kernels": len(all_kernels) == 49,
        "all_kernels_smem_le_48128B": len(smem_over_limit) == 0,
        "v714_s0_dp4a_smem_le_16384B": (0 <= s0_dp4a_smem_bytes <= MAX_S0_DP4A_SMEM_BYTES),
        "zero_v714_uint8_shared_arrays": len(v714_uint8_smem_violations) == 0,
        "zero_v714_nonuniform_syncthreads": len(v714_nonuniform_sync_violations) == 0,
        "zero_v714_large_local_arrays": len(v714_large_local_arr_violations) == 0,
        "zero_v714_device_cmath_violations": len(v714_cmath_device_violations) == 0,
        "zero_quarantined_407_refs": len(q407_hits) == 0,
        "zero_c_assert_calls": len(assert_hits) == 0,
        "gpp_fsyntax_only_wall_passed": bool(gpp_check.get("passed", False)),
        "zero_v714_wall_warnings": int(gpp_check.get("v714_wall_warnings_count", 1)) == 0,
        "zero_python_ast_asserts": all(v == 0 for v in py_assert_counts.values()),
    }
    verdict = "PASS" if all(all_checks.values()) else "FAIL"

    receipt = {
        "verdict": verdict,
        "target_file": str(TARGET_PATH),
        "target_bytes": TARGET_PATH.stat().st_size,
        "target_lines": len(raw.splitlines()),
        "target_sha256": target_sha,
        "baseline_file": str(BASELINE_PATH),
        "baseline_sha256": base_sha,
        "checks": all_checks,
        "delimiter_audit": delim,
        "kernel_summary": {
            "prior_kernel_count": len(base_kernels),
            "prior_preserved_count": len(prior_preserved),
            "prior_modified": prior_modified,
            "v714_kernel_count": len(v714_kernels),
            "total_kernel_count": len(all_kernels),
            "max_static_smem_bytes": max_smem_bytes,
            "max_static_smem_kernel": max_smem_kernel,
            "max_v714_static_smem_bytes": max_v714_smem_bytes,
            "max_v714_static_smem_kernel": max_v714_smem_kernel,
            "v714_s0_dp4a_smem_bytes": s0_dp4a_smem_bytes,
            "smem_limit_bytes": MAX_STATIC_SMEM_BYTES,
            "s0_dp4a_smem_limit_bytes": MAX_S0_DP4A_SMEM_BYTES,
            "smem_over_limit": smem_over_limit,
        },
        "v714_kernels": v714_kernels,
        "prior_launchers_preserved": launcher_preserved,
        "v714_violations": {
            "uint8_shared_arrays": v714_uint8_smem_violations,
            "nonuniform_syncthreads": v714_nonuniform_sync_violations,
            "large_local_arrays": v714_large_local_arr_violations,
            "device_cmath": v714_cmath_device_violations,
        },
        "hygiene": {
            "quarantined_407_hits": len(q407_hits),
            "c_assert_hits": len(assert_hits),
            "python_ast_assert_counts": py_assert_counts,
        },
        "gpp_fsyntax_only_check": gpp_check,
        "kernels": kernel_table,
    }
    RECEIPT_PATH.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    print(f"AUDIT VERDICT: {verdict}")
    print(f"Target       : {TARGET_PATH} ({TARGET_PATH.stat().st_size} B, {len(raw.splitlines())} lines)")
    print(f"SHA-256      : {target_sha}")
    print(f"Kernels      : {len(all_kernels)} total ({len(prior_preserved)}/42 prior untouched + {len(v714_kernels)} v714)")
    print(f"Global SMEM  : {max_smem_bytes} B ({max_smem_kernel}) <= {MAX_STATIC_SMEM_BYTES} B")
    print(f"V714 MaxSMEM : {max_v714_smem_bytes} B ({max_v714_smem_kernel}) <= {MAX_STATIC_SMEM_BYTES} B")
    print(f"V714 S0 DP4A : {s0_dp4a_smem_bytes} B <= {MAX_S0_DP4A_SMEM_BYTES} B")
    for k, v in all_checks.items():
        print(f"  [{'PASS' if v else 'FAIL'}] {k}")
    for vk in v714_kernels:
        print(f"  V714 Kernel: {vk['name']:<46s} line={vk['line']:<6d} lb=({vk['launch_bounds']}) smem={vk['smem_bytes']} B")
    if not gpp_check.get("passed", False) or int(gpp_check.get("v714_wall_warnings_count", 0)) > 0:
        print("g++ stderr:\n", gpp_check.get("stderr_tail", ""))
        if gpp_check.get("v714_wall_warnings"):
            print("V72.14 -Wall warnings:\n", "\n".join(gpp_check["v714_wall_warnings"]))
    if verdict != "PASS":
        for k, v in receipt["v714_violations"].items():
            if v:
                print(f"Violation {k}: {v}")
        raise RuntimeError(f"Static audit FAILED: {all_checks}")


if __name__ == "__main__":
    main()
