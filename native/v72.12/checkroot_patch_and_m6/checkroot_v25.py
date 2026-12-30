#!/usr/bin/env python3
"""Standalone hardened verifier for Astra v2.4 (485 B) and v2.5 (500 B) trees.

Closes all four verification gaps identified in the V72.11 Cobalt v2.4 audit:
  - Gap 1 (HIGH standalone): Independently recomputes and bit-verifies ALL 8
    fallback shards (slots 8..15, bytes 3,584..7,679, covering all 257 signed
    keys -128..+128 and their exact counts + 4 signed value sums + shard zero
    padding) directly from raw physical rows, closing the `0x35a1` slot-8
    fallback-shard spoofing exploit against `abel.read(..., detail=True)`.
  - Gap 2 (LOW): Enforces exact tree length (`31 * 512 == 15,872 B`), exact row
    cardinality (`len(rows) == 2,048`), exact integer types (rejecting `bool`),
    and exact physical bounds (`-128 <= k <= 128`, `-128 <= v_c <= 128`), plus
    optional `strict_canonical=True` verification of canonical `p` selection
    (`abel.prefix`).
  - Gap 3 (LOW): Validates ALL 512 bytes of root slot 0 for both `485 B` (v2.4)
    and `500 B` (v2.5) formats, including trailing zero padding (`485..511` or
    `500..511`), canonical zero-column trailing bytes (`anchor/bpow == 0` on
    `p == 255`), valid `-128 <= anchor <= 128` and `0 <= bpow <= 7`, tight
    radius exponent `bpow == (max(1, max(|k - anchor|)) - 1).bit_length()`, and
    optional policy verification (`never-shift`, `always-shift`, `selective-shift`).
  - Gap 4 (Design): Fail-closed explicit `require_ok` checks with zero bare
    `assert`s and zero external non-stdlib dependencies.

Zero external imports (Python stdlib only). Safe to drop into Astra v2.5 or any
downstream verification harness.
"""
from __future__ import annotations

from math import comb
from typing import Iterable, Sequence

NODE_BYTES = 512
TREE_SLOTS = 31
TREE_BYTES = TREE_SLOTS * NODE_BYTES  # 15,872 bytes
ROW_COUNT = 2048
MIN_KEY = -128
MAX_KEY = 128
NUM_KEYS = MAX_KEY - MIN_KEY + 1  # 257
MIN_VAL = -128
MAX_VAL = 128
MAX_LAYERS = 13
MAX_SCALE_EXP = 30
MAX_BPOW = 7
NUM_COLS = 5
NUM_MOMENTS = 19

ROOT_PAYLOAD_V24 = 485  # 5 * 97 bytes
ROOT_PAYLOAD_V25 = 500  # 5 * 100 bytes
COL_BYTES_V24 = 97
COL_BYTES_V25 = 100

FALLBACK_SLOT_START = 8   # 1-indexed slot 8 -> byte offset 7 * 512 = 3,584
FALLBACK_SLOT_COUNT = 8   # slots 8..15 -> bytes 3,584..7,679 (4,096 bytes)

# Exact query-blind worst-case Taylor allowance A_max(b) for degree-18, 1 <= |q| <= 16.
A_MAX = {0: 29, 1: 29, 2: 29, 3: 29, 4: 29, 5: 29, 6: 30, 7: 776446}
VALID_POLICIES = ("never-shift", "always-shift", "selective-shift")


class VerificationError(ValueError):
    """Fail-closed verification rejection for an Astra v2.4 or v2.5 tree."""


def require_ok(cond: bool, reason: str) -> None:
    """Explicit fail-closed check (never stripped by `python -O`)."""
    if not cond:
        raise VerificationError(reason)


def _as_bytes(buf: object, expected_len: int, label: str) -> bytes:
    require_ok(
        isinstance(buf, (bytes, bytearray, memoryview)),
        f"{label}_type:got={type(buf).__name__}",
    )
    raw = bytes(buf)
    require_ok(
        len(raw) == expected_len,
        f"{label}_length:got={len(raw)}:expected={expected_len}",
    )
    return raw


def _validate_layers(layers: object) -> int:
    require_ok(
        type(layers) is int and 0 <= layers <= MAX_LAYERS,
        f"invalid_layers:got={layers!r}",
    )
    return layers  # type: ignore[return-value]


def _aggregate_rows(rows: Iterable[Sequence[int]]) -> list[list[int]]:
    """Validate all 2,048 physical rows and accumulate exact per-key column histograms."""
    require_ok(
        not isinstance(rows, (bytes, bytearray, memoryview, str, dict)),
        f"rows_container_type:got={type(rows).__name__}",
    )
    try:
        iterator = iter(rows)
    except TypeError as exc:
        raise VerificationError(f"rows_not_iterable:got={type(rows).__name__}") from exc

    agg = [[0] * NUM_KEYS for _ in range(NUM_COLS)]
    count = 0
    for row in iterator:
        require_ok(count < ROW_COUNT, f"rows_length_exceeded:expected={ROW_COUNT}")
        require_ok(
            isinstance(row, (tuple, list)) and len(row) == 5,
            f"row_shape:idx={count}",
        )
        k, v0, v1, v2, v3 = row
        require_ok(
            type(k) is int and MIN_KEY <= k <= MAX_KEY,
            f"row_key_range:idx={count}:k={k!r}",
        )
        require_ok(
            type(v0) is int and MIN_VAL <= v0 <= MAX_VAL,
            f"row_val_range:idx={count}:col=1:v={v0!r}",
        )
        require_ok(
            type(v1) is int and MIN_VAL <= v1 <= MAX_VAL,
            f"row_val_range:idx={count}:col=2:v={v1!r}",
        )
        require_ok(
            type(v2) is int and MIN_VAL <= v2 <= MAX_VAL,
            f"row_val_range:idx={count}:col=3:v={v2!r}",
        )
        require_ok(
            type(v3) is int and MIN_VAL <= v3 <= MAX_VAL,
            f"row_val_range:idx={count}:col=4:v={v3!r}",
        )
        idx = k - MIN_KEY
        agg[0][idx] += 1
        agg[1][idx] += v0
        agg[2][idx] += v1
        agg[3][idx] += v2
        agg[4][idx] += v3
        count += 1

    require_ok(
        count == ROW_COUNT,
        f"rows_length:got={count}:expected={ROW_COUNT}",
    )
    return agg


def canonical_prefix(col: Sequence[int], layers: int) -> tuple[int, list[int]]:
    """Canonical query-blind Abel prefix-difference depth selector (matches `abel.prefix`)."""
    layers_i = _validate_layers(layers)
    require_ok(len(col) == NUM_KEYS, f"col_length:got={len(col)}")
    if not any(col):
        return 255, []
    cur = list(col)
    t = 0
    best_t = 0
    best_v = cur
    norm = sum(abs(x) for x in cur)
    while t < layers_i and sum(cur) == 0:
        nxt: list[int] = []
        s = 0
        for x in cur[:-1]:
            s += x
            nxt.append(s)
        t += 1
        cur = nxt
        u = sum(abs(x) for x in cur)
        if u > (1 << MAX_SCALE_EXP):
            break
        if u < norm * (31 ** (t - best_t)):
            best_t = t
            best_v = cur
            norm = u
    return best_t, best_v


def choose_anchor_b(ks: Sequence[int], policy: str) -> tuple[int, int]:
    """Query-blind per-column anchor & radius exponent selector for v2.5 policies."""
    require_ok(policy in VALID_POLICIES, f"unknown_policy:got={policy!r}")
    require_ok(len(ks) > 0, "empty_support_for_policy")
    kmin, kmax = ks[0], ks[-1]
    r0 = max(abs(kmin), abs(kmax))
    b0 = (max(1, r0) - 1).bit_length()
    h = (kmin + kmax) // 2
    rs = max(kmax - h, h - kmin)
    bs = (max(1, rs) - 1).bit_length()
    if policy == "never-shift":
        return 0, b0
    if policy == "always-shift":
        return h, bs
    # selective-shift: translate iff worst-case query-blind allowance drops by >= 2x
    if A_MAX[b0] >= 2 * A_MAX[bs]:
        return h, bs
    return 0, b0


def _inverse_binomial_convolve(col_vec: Sequence[int], p: int, col_idx: int) -> list[int]:
    """Solve `(1 - X)^p u = col_vec` by exact integer forward substitution."""
    if p == 0:
        return list(col_vec)
    coeffs = [((-1) ** m) * comb(p, m) for m in range(1, p + 1)]
    terms = [0] * NUM_KEYS
    for j in range(NUM_KEYS):
        z = col_vec[j]
        lim = p if j >= p else j
        for m in range(1, lim + 1):
            z -= coeffs[m - 1] * terms[j - m]
        terms[j] = z
    require_ok(
        not any(terms[NUM_KEYS - p :]),
        f"boundary_remainder:col={col_idx}:p={p}",
    )
    return terms


def _verify_moments(
    col_idx: int,
    root: bytes,
    moment_offset: int,
    sparse: list[tuple[int, int]],
    scale_exp: int,
    anchor: int,
) -> None:
    """Independently recompute and verify all 19 quantized 5-byte signed moments."""
    shifted = [(k - anchor, val) for k, val in sparse]
    for j in range(NUM_MOMENTS):
        numer = sum(val * (d ** j) for d, val in shifted) << 38
        denom = 1 << (scale_exp + 7 * j)
        q_div, r_div = divmod(numer, denom)
        expected = q_div + int(2 * r_div >= denom)
        got = int.from_bytes(
            root[moment_offset + 5 * j : moment_offset + 5 * j + 5],
            "little",
            signed=True,
        )
        require_ok(
            got == expected,
            f"moment_mismatch:col={col_idx}:j={j}:got={got}:exp={expected}",
        )


def verify_fallback_shards(t: bytes | bytearray | memoryview, agg: list[list[int]]) -> None:
    """Bit-verify ALL 8 fallback shards (slots 8..15, bytes 3,584..7,679) against physical rows.

    Every signed key `k in [-128..+128]` is checked for exact 2-byte unsigned
    count, exact 4 x 3-byte signed value sums, and exact zero trailing padding
    in every 512-byte shard record. Closes Gap 1 completely.
    """
    raw = _as_bytes(t, TREE_BYTES, "tree")
    for s in range(FALLBACK_SLOT_COUNT):
        slot_1idx = FALLBACK_SLOT_START + s  # 8..15
        slot_off = (slot_1idx - 1) * NODE_BYTES  # 7*512 .. 14*512
        shard = raw[slot_off : slot_off + NODE_BYTES]
        k_start = 32 * s - 128
        k_stop = (32 * s - 96) if s < 7 else 129
        off = 0
        for k in range(k_start, k_stop):
            idx = k - MIN_KEY
            exp_n = agg[0][idx]
            got_n = int.from_bytes(shard[off : off + 2], "little", signed=False)
            require_ok(
                got_n == exp_n,
                f"shard_count_mismatch:slot={slot_1idx}:key={k}:got={got_n}:exp={exp_n}",
            )
            for c in range(4):
                exp_v = agg[c + 1][idx]
                got_v = int.from_bytes(
                    shard[off + 2 + 3 * c : off + 5 + 3 * c],
                    "little",
                    signed=True,
                )
                require_ok(
                    got_v == exp_v,
                    f"shard_sum_mismatch:slot={slot_1idx}:key={k}:col={c+1}:got={got_v}:exp={exp_v}",
                )
            off += 14
        require_ok(
            not any(shard[off:NODE_BYTES]),
            f"shard_padding_nonzero:slot={slot_1idx}:pad_start={off}",
        )


def unpack_root_v24(
    root: bytes | bytearray | memoryview,
    layers: int = MAX_LAYERS,
) -> list[tuple[int, int, list[int]]]:
    """Fail-closed unpack of a 512-byte Astra v2.4 (485 B payload) root slot."""
    layers_i = _validate_layers(layers)
    b = _as_bytes(root, NODE_BYTES, "root_v24")
    require_ok(
        not any(b[ROOT_PAYLOAD_V24:NODE_BYTES]),
        f"root_v24_padding_nonzero:bytes_{ROOT_PAYLOAD_V24}_{NODE_BYTES-1}",
    )
    cols: list[tuple[int, int, list[int]]] = []
    for col in range(NUM_COLS):
        pos = COL_BYTES_V24 * col
        p, a = b[pos], b[pos + 1]
        if p == 255:
            require_ok(
                not any(b[pos + 1 : pos + COL_BYTES_V24]),
                f"root_v24_zero_col_dirty:col={col}",
            )
            cols.append((255, 0, [0] * NUM_MOMENTS))
        else:
            require_ok(0 <= p <= layers_i, f"root_v24_p_range:col={col}:p={p}")
            require_ok(0 <= a <= MAX_SCALE_EXP, f"root_v24_a_range:col={col}:a={a}")
            coeffs = [
                int.from_bytes(b[pos + 2 + 5 * j : pos + 7 + 5 * j], "little", signed=True)
                for j in range(NUM_MOMENTS)
            ]
            cols.append((p, a, coeffs))
    return cols


def unpack_root_v25(
    root: bytes | bytearray | memoryview,
    layers: int = MAX_LAYERS,
) -> list[tuple[int, int, list[int], int, int]]:
    """Fail-closed unpack of a 512-byte Astra v2.5 (500 B payload) root slot.

    Closes Gap 3: validates zero padding [500..511], zero-column trailing bytes
    [pos+1..pos+100] (including anchor & bpow == 0), -128 <= anchor <= 128, and
    0 <= bpow <= 7.
    """
    layers_i = _validate_layers(layers)
    b = _as_bytes(root, NODE_BYTES, "root_v25")
    require_ok(
        not any(b[ROOT_PAYLOAD_V25:NODE_BYTES]),
        f"root_v25_padding_nonzero:bytes_{ROOT_PAYLOAD_V25}_{NODE_BYTES-1}",
    )
    cols: list[tuple[int, int, list[int], int, int]] = []
    for col in range(NUM_COLS):
        pos = COL_BYTES_V25 * col
        p, a = b[pos], b[pos + 1]
        if p == 255:
            require_ok(
                not any(b[pos + 1 : pos + COL_BYTES_V25]),
                f"root_v25_zero_col_dirty:col={col}",
            )
            cols.append((255, 0, [0] * NUM_MOMENTS, 0, 0))
        else:
            require_ok(0 <= p <= layers_i, f"root_v25_p_range:col={col}:p={p}")
            require_ok(0 <= a <= MAX_SCALE_EXP, f"root_v25_a_range:col={col}:a={a}")
            anchor = int.from_bytes(b[pos + 97 : pos + 99], "little", signed=True)
            bpow = b[pos + 99]
            require_ok(
                MIN_KEY <= anchor <= MAX_KEY,
                f"root_v25_anchor_range:col={col}:anchor={anchor}",
            )
            require_ok(
                0 <= bpow <= MAX_BPOW,
                f"root_v25_bpow_range:col={col}:bpow={bpow}",
            )
            coeffs = [
                int.from_bytes(b[pos + 2 + 5 * j : pos + 7 + 5 * j], "little", signed=True)
                for j in range(NUM_MOMENTS)
            ]
            cols.append((p, a, coeffs, anchor, bpow))
    return cols


def verify_tree_v24(
    t: bytes | bytearray | memoryview,
    rows: Iterable[Sequence[int]],
    layers: int = MAX_LAYERS,
    *,
    strict_canonical: bool = False,
) -> None:
    """Strictly verify an Astra v2.4 (485 B root + slots 8..15) tree against physical rows.

    Raises `VerificationError` on ANY root, padding, row, or fallback-shard violation.
    """
    layers_i = _validate_layers(layers)
    raw = _as_bytes(t, TREE_BYTES, "tree")
    agg = _aggregate_rows(rows)

    # 1. Verify all 512 bytes of root slot 0
    root = raw[:NODE_BYTES]
    require_ok(
        not any(root[ROOT_PAYLOAD_V24:NODE_BYTES]),
        f"root_v24_padding_nonzero:bytes_{ROOT_PAYLOAD_V24}_{NODE_BYTES-1}",
    )
    for col in range(NUM_COLS):
        pos = COL_BYTES_V24 * col
        p, a = root[pos], root[pos + 1]
        col_vec = agg[col]
        if not any(col_vec):
            require_ok(
                p == 255 and not any(root[pos + 1 : pos + COL_BYTES_V24]),
                f"root_v24_zero_col_mismatch:col={col}:p={p}",
            )
            continue
        require_ok(p != 255, f"root_v24_false_zero_col:col={col}")
        require_ok(0 <= p <= layers_i, f"root_v24_p_range:col={col}:p={p}:layers={layers_i}")
        require_ok(0 <= a <= MAX_SCALE_EXP, f"root_v24_a_range:col={col}:a={a}")

        if strict_canonical:
            canon_p, _ = canonical_prefix(col_vec, layers_i)
            require_ok(
                p == canon_p,
                f"root_v24_non_canonical_p:col={col}:got={p}:canonical={canon_p}",
            )

        terms = _inverse_binomial_convolve(col_vec, p, col)
        norm = sum(abs(x) for x in terms)
        require_ok(
            0 < norm <= (1 << MAX_SCALE_EXP) and a == (norm - 1).bit_length(),
            f"root_v24_scale_mismatch:col={col}:a={a}:norm={norm}",
        )
        sparse = [(idx + MIN_KEY, val) for idx, val in enumerate(terms) if val]
        _verify_moments(col, root, pos + 2, sparse, a, anchor=0)

    # 2. Close Gap 1: verify all 8 fallback shards (slots 8..15, bytes 3,584..7,679)
    verify_fallback_shards(raw, agg)


def verify_tree_v25(
    t: bytes | bytearray | memoryview,
    rows: Iterable[Sequence[int]],
    layers: int = MAX_LAYERS,
    *,
    policy: str | None = None,
    strict_canonical: bool = False,
) -> None:
    """Strictly verify an Astra v2.5 (500 B root + slots 8..15) tree against physical rows.

    When `policy` is None, accepts any mathematically valid `(anchor, bpow)` satisfying
    `-128 <= anchor <= 128`, `0 <= bpow <= 7`, and tight radius exponent
    `bpow == (max(1, max(|k - anchor|)) - 1).bit_length()` (covering `selective-shift`,
    `always-shift`, `never-shift`, and v2.4 exploratory `local.py`).
    When `policy` is set (`'selective-shift'`, `'always-shift'`, or `'never-shift'`),
    also verifies exact policy selection of `(anchor, bpow)`.
    When `strict_canonical=True`, also verifies canonical `p` selection (`abel.prefix`).
    Raises `VerificationError` on ANY root, padding, row, or fallback-shard violation.
    """
    layers_i = _validate_layers(layers)
    if policy is not None:
        require_ok(policy in VALID_POLICIES, f"unknown_policy:got={policy!r}")
    raw = _as_bytes(t, TREE_BYTES, "tree")
    agg = _aggregate_rows(rows)

    # 1. Verify all 512 bytes of root slot 0
    root = raw[:NODE_BYTES]
    require_ok(
        not any(root[ROOT_PAYLOAD_V25:NODE_BYTES]),
        f"root_v25_padding_nonzero:bytes_{ROOT_PAYLOAD_V25}_{NODE_BYTES-1}",
    )
    for col in range(NUM_COLS):
        pos = COL_BYTES_V25 * col
        p, a = root[pos], root[pos + 1]
        col_vec = agg[col]
        if not any(col_vec):
            require_ok(
                p == 255 and not any(root[pos + 1 : pos + COL_BYTES_V25]),
                f"root_v25_zero_col_mismatch:col={col}:p={p}",
            )
            continue
        require_ok(p != 255, f"root_v25_false_zero_col:col={col}")
        require_ok(0 <= p <= layers_i, f"root_v25_p_range:col={col}:p={p}:layers={layers_i}")
        require_ok(0 <= a <= MAX_SCALE_EXP, f"root_v25_a_range:col={col}:a={a}")

        anchor = int.from_bytes(root[pos + 97 : pos + 99], "little", signed=True)
        bpow = root[pos + 99]
        require_ok(
            MIN_KEY <= anchor <= MAX_KEY,
            f"root_v25_anchor_range:col={col}:anchor={anchor}",
        )
        require_ok(
            0 <= bpow <= MAX_BPOW,
            f"root_v25_bpow_range:col={col}:bpow={bpow}",
        )

        if strict_canonical:
            canon_p, _ = canonical_prefix(col_vec, layers_i)
            require_ok(
                p == canon_p,
                f"root_v25_non_canonical_p:col={col}:got={p}:canonical={canon_p}",
            )

        terms = _inverse_binomial_convolve(col_vec, p, col)
        norm = sum(abs(x) for x in terms)
        require_ok(
            0 < norm <= (1 << MAX_SCALE_EXP) and a == (norm - 1).bit_length(),
            f"root_v25_scale_mismatch:col={col}:a={a}:norm={norm}",
        )
        sparse = [(idx + MIN_KEY, val) for idx, val in enumerate(terms) if val]
        ks = [k for k, _ in sparse]
        rad = max(abs(k - anchor) for k in ks)
        exp_bpow = (max(1, rad) - 1).bit_length()
        require_ok(
            bpow == exp_bpow,
            f"root_v25_bpow_mismatch:col={col}:got={bpow}:exp={exp_bpow}:rad={rad}:anchor={anchor}",
        )
        if policy is not None:
            exp_anchor, exp_pol_b = choose_anchor_b(ks, policy)
            require_ok(
                anchor == exp_anchor and bpow == exp_pol_b,
                f"root_v25_policy_mismatch:col={col}:policy={policy}:got=({anchor},{bpow}):exp=({exp_anchor},{exp_pol_b})",
            )
        _verify_moments(col, root, pos + 2, sparse, a, anchor=anchor)

    # 2. Close Gap 1: verify all 8 fallback shards (slots 8..15, bytes 3,584..7,679)
    verify_fallback_shards(raw, agg)


def diagnose_tree_v24(
    t: bytes | bytearray | memoryview,
    rows: Iterable[Sequence[int]],
    layers: int = MAX_LAYERS,
    *,
    strict_canonical: bool = False,
) -> tuple[bool, str]:
    """Return `(True, 'OK')` if valid or `(False, '<reason>')` on rejection."""
    try:
        verify_tree_v24(t, rows, layers=layers, strict_canonical=strict_canonical)
        return True, "OK"
    except VerificationError as exc:
        return False, str(exc)


def diagnose_tree_v25(
    t: bytes | bytearray | memoryview,
    rows: Iterable[Sequence[int]],
    layers: int = MAX_LAYERS,
    *,
    policy: str | None = None,
    strict_canonical: bool = False,
) -> tuple[bool, str]:
    """Return `(True, 'OK')` if valid or `(False, '<reason>')` on rejection."""
    try:
        verify_tree_v25(
            t, rows, layers=layers, policy=policy, strict_canonical=strict_canonical
        )
        return True, "OK"
    except VerificationError as exc:
        return False, str(exc)


def check_tree_v24(
    t: bytes | bytearray | memoryview,
    rows: Iterable[Sequence[int]],
    layers: int = MAX_LAYERS,
    *,
    strict_canonical: bool = False,
    raise_on_error: bool = False,
) -> bool:
    """Boolean verifier for Astra v2.4 (485 B root + slots 8..15) trees.

    Returns `True` iff all root, row, padding, and fallback-shard checks pass;
    returns `False` on any verification failure (or raises `VerificationError`
    when `raise_on_error=True`).
    """
    if raise_on_error:
        verify_tree_v24(t, rows, layers=layers, strict_canonical=strict_canonical)
        return True
    ok, _ = diagnose_tree_v24(t, rows, layers=layers, strict_canonical=strict_canonical)
    return ok


def check_tree_v25(
    t: bytes | bytearray | memoryview,
    rows: Iterable[Sequence[int]],
    layers: int = MAX_LAYERS,
    *,
    policy: str | None = None,
    strict_canonical: bool = False,
    raise_on_error: bool = False,
) -> bool:
    """Boolean verifier for Astra v2.5 (500 B root + slots 8..15) trees.

    Returns `True` iff all root, row, padding, anchor/bpow, and fallback-shard
    checks pass; returns `False` on any verification failure (or raises
    `VerificationError` when `raise_on_error=True`).
    """
    if raise_on_error:
        verify_tree_v25(
            t, rows, layers=layers, policy=policy, strict_canonical=strict_canonical
        )
        return True
    ok, _ = diagnose_tree_v25(
        t, rows, layers=layers, policy=policy, strict_canonical=strict_canonical
    )
    return ok


__all__ = [
    "A_MAX",
    "NODE_BYTES",
    "ROW_COUNT",
    "TREE_BYTES",
    "VALID_POLICIES",
    "VerificationError",
    "canonical_prefix",
    "check_tree_v24",
    "check_tree_v25",
    "choose_anchor_b",
    "diagnose_tree_v24",
    "diagnose_tree_v25",
    "require_ok",
    "unpack_root_v24",
    "unpack_root_v25",
    "verify_fallback_shards",
    "verify_tree_v24",
    "verify_tree_v25",
]
