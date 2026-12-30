#!/usr/bin/env python3
"""Comprehensive verification suite for hardened `checkroot_v25.py`.

Run strictly single-core low priority:
  taskset -c 0 nice -n 19 python3 -B verify_checkroot_v25.py

Zero GPU execution, zero SSH, zero bare `assert`s (explicit fail-closed `require_ok`),
writes ONLY `checkroot_v25_receipt.json` inside its own directory.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
SWARM_V72_11 = (
    HERE.parent.parent / "v72_11_convergence_swarm_2026-12-28"
)
INTAKE_V24 = SWARM_V72_11 / "intake_astra_v2_4" / "unpacked"
V25_DIR = SWARM_V72_11 / "v25_selective_translation"

# Import read-only Astra v2.4 + v2.5 reference modules and our standalone checkroot_v25
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(INTAKE_V24))
sys.path.insert(2, str(V25_DIR))
os.environ["ASTRA_V22_DIR"] = str(INTAKE_V24 / "old")

import checkroot_v25 as cr25  # noqa: E402
import abel  # noqa: E402
import checkroot as cr24_orig  # noqa: E402
import compare as cmp24  # noqa: E402
import engine  # noqa: E402
import local as local24  # noqa: E402
import run_v25_frozen_comparison as v25_mod  # noqa: E402
from old import meter, packed, referee  # noqa: E402


def require_ok(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"VERIFICATION_FAILED: {msg}")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def split_rows_exact(
    k_vals: list[tuple[int, tuple[int, int, int, int]]],
    pad_k: int = 0,
) -> list[tuple[int, int, int, int, int]]:
    by_k: dict[int, list[int]] = {}
    for k, vals in k_vals:
        if k not in by_k:
            by_k[k] = [0, 0, 0, 0]
        for j in range(4):
            by_k[k][j] += vals[j]
    rows: list[tuple[int, int, int, int, int]] = []
    for k in sorted(by_k):
        rem = list(by_k[k])
        while any(rem):
            chunk = [max(-128, min(128, x)) for x in rem]
            rows.append((k, chunk[0], chunk[1], chunk[2], chunk[3]))
            rem = [x - y for x, y in zip(rem, chunk)]
    require_ok(len(rows) <= 2048, f"row budget exceeded: {len(rows)}")
    rows.extend([(pad_k, 0, 0, 0, 0)] * (2048 - len(rows)))
    return rows


def test_gap1_exploit(rom: bytes) -> dict[str, Any]:
    """Prove Gap 1 (`0x35a1` slot-8 mutation) bypasses old checkroot.py and is 100% rejected by checkroot_v25."""
    rows_gap = [(-128, 65, 0, 0, 0), (-127, -63, 0, 0, 0)] + [(128, 0, 0, 0, 0)] * 2046
    t_base, _ = engine.build(packed.wire(rows_gap), 7)
    t_v24_clean = abel.seal(t_base, 13)

    # Mutate key -128's signed v0 sum in fallback slot 8 (offset 7*512 + 2 = 3,586) from +65 to +1000
    t_v24_mut_ba = bytearray(t_v24_clean)
    off_slot8_v0 = 7 * 512 + 2
    t_v24_mut_ba[off_slot8_v0 : off_slot8_v0 + 3] = (1000).to_bytes(3, "little", signed=True)
    t_v24_mut = bytes(t_v24_mut_ba)

    # 1. Confirm unmodified checkroot.check ACCEPTS the spoofed tree
    orig_check_accepts = bool(cr24_orig.check(t_v24_mut, rows_gap, 13))
    require_ok(orig_check_accepts is True, "expected unmodified checkroot.check to accept Gap 1 spoof")

    # 2. Confirm abel.read(detail=True) certifies false 0x35a1 vector failing 1/10 referee
    ref = referee.reference(rows_gap, 16)
    z_mut = abel.read(t_v24_mut, rom, 16, detail=True)
    z_clean = abel.read(t_v24_clean, rom, 16, detail=True)
    ver_mut, upp_mut = ref.check(z_mut["words"])
    ver_clean, upp_clean = ref.check(z_clean["words"])
    mut_words_hex = [f"{w:04x}" for w in z_mut["words"]]
    clean_words_hex = [f"{w:04x}" for w in z_clean["words"]]

    require_ok(z_mut["status"] == "YES" and z_mut["reason"] == "detail", "Gap 1 exploit did not hit detail YES")
    require_ok(mut_words_hex == ["35a1", "0000", "0000", "0000"], f"unexpected Gap 1 words: {mut_words_hex}")
    require_ok(ver_mut == "NO", f"expected referee NO on 0x35a1, got {ver_mut}")
    require_ok(clean_words_hex == ["2a6e", "0000", "0000", "0000"] and ver_clean == "YES", "clean read drift")

    # 3. Confirm hardened checkroot_v25 REJECTS the spoofed tree and ACCEPTS the clean tree
    v24_mut_ok = cr25.check_tree_v24(t_v24_mut, rows_gap, 13)
    v24_mut_diag_ok, v24_mut_reason = cr25.diagnose_tree_v24(t_v24_mut, rows_gap, 13)
    v24_clean_ok = cr25.check_tree_v24(t_v24_clean, rows_gap, 13, strict_canonical=True)

    require_ok(v24_mut_ok is False and v24_mut_diag_ok is False, "check_tree_v24 failed to reject Gap 1 exploit")
    require_ok("shard_sum_mismatch:slot=8:key=-128:col=1" in v24_mut_reason, f"unexpected reason: {v24_mut_reason}")
    require_ok(v24_clean_ok is True, "check_tree_v24 rejected clean Gap 1 stream")

    # 4. Also verify the same Gap 1 slot-8 exploit on a v2.5 500 B tree (`never-shift` hits detail fallback at q=16)
    t_v25_clean, _ = v25_mod.seal_v25(t_base, "never-shift", 13)
    t_v25_mut_ba = bytearray(t_v25_clean)
    t_v25_mut_ba[off_slot8_v0 : off_slot8_v0 + 3] = (1000).to_bytes(3, "little", signed=True)
    t_v25_mut = bytes(t_v25_mut_ba)
    z_v25_mut = v25_mod.read_v25(t_v25_mut, rom, 16, detail=True)
    v25_mut_words_hex = [f"{w:04x}" for w in z_v25_mut["words"]]
    ver_v25_mut, _ = ref.check(z_v25_mut["words"])
    v25_mut_ok, v25_mut_reason = cr25.diagnose_tree_v25(t_v25_mut, rows_gap, 13)
    v25_clean_ok = cr25.check_tree_v25(t_v25_clean, rows_gap, 13, policy="never-shift", strict_canonical=True)
    require_ok(v25_mut_words_hex == ["35a1", "0000", "0000", "0000"] and ver_v25_mut == "NO", "v2.5 Gap 1 repro failed")
    require_ok(v25_mut_ok is False and cr25.check_tree_v25(t_v25_mut, rows_gap, 13) is False, "check_tree_v25 missed Gap 1")
    require_ok(v25_clean_ok is True, "check_tree_v25 rejected clean v2.5 tree")

    return dict(
        exploit_offset_byte=off_slot8_v0,
        exploit_slot_1idx=8,
        exploit_key=-128,
        unmodified_checkroot_accepts_spoof=orig_check_accepts,
        spoofed_abel_read_status=z_mut["status"],
        spoofed_abel_read_stage=z_mut["reason"],
        spoofed_words=mut_words_hex,
        clean_words=clean_words_hex,
        spoofed_referee_verdict=ver_mut,
        spoofed_referee_rel_err_upper=round(float(upp_mut), 4),
        clean_referee_verdict=ver_clean,
        clean_referee_rel_err_upper=round(float(upp_clean), 6),
        checkroot_v25_v24_accepts_spoof=v24_mut_ok,
        checkroot_v25_v24_reject_reason=v24_mut_reason,
        checkroot_v25_v24_accepts_clean=v24_clean_ok,
        checkroot_v25_v25_accepts_spoof=v25_mut_ok,
        checkroot_v25_v25_reject_reason=v25_mut_reason,
        checkroot_v25_v25_accepts_clean=v25_clean_ok,
        status="GAP1_CLOSED_100PCT",
    )


def test_all_992_streams() -> dict[str, Any]:
    """Verify all 416 Astra v2.4 + 512 translation + 64 unseen v2.5 = 992 streams PASS cleanly."""
    # Suite 1: 416 Astra v2.4 streams (1,664 requests)
    draw24 = json.loads((INTAKE_V24 / "draw24.json").read_bytes())
    v24_inputs = cmp24.inputs(draw24["seed"])
    require_ok(len(v24_inputs) == 416, f"expected 416 v2.4 streams, got {len(v24_inputs)}")
    v24_requests = sum(len(item[5]) for item in v24_inputs)
    require_ok(v24_requests == 1664, f"expected 1664 v2.4 requests, got {v24_requests}")

    s1_pass = Counter()
    for panel, name, family, m, rows, qs in v24_inputs:
        base_tree, _ = engine.build(packed.wire(rows), m)
        t_a13 = abel.seal(base_tree, 13)
        t_sel, _ = v25_mod.seal_v25(base_tree, "selective-shift", 13)
        t_alw, _ = v25_mod.seal_v25(base_tree, "always-shift", 13)
        t_nev, _ = v25_mod.seal_v25(base_tree, "never-shift", 13)
        t_loc = local24.seal(base_tree, 13)

        require_ok(
            cr25.check_tree_v24(t_a13, rows, 13, strict_canonical=True) is True,
            f"v2.4 A13 failed on {panel}/{name}",
        )
        require_ok(
            cr25.check_tree_v25(t_sel, rows, 13, policy="selective-shift", strict_canonical=True) is True,
            f"v2.5 selective-shift failed on {panel}/{name}",
        )
        require_ok(
            cr25.check_tree_v25(t_sel, rows, 13, policy=None, strict_canonical=True) is True,
            f"v2.5 policy-agnostic failed on {panel}/{name}",
        )
        require_ok(
            cr25.check_tree_v25(t_alw, rows, 13, policy="always-shift", strict_canonical=True) is True,
            f"v2.5 always-shift failed on {panel}/{name}",
        )
        require_ok(
            cr25.check_tree_v25(t_nev, rows, 13, policy="never-shift", strict_canonical=True) is True,
            f"v2.5 never-shift failed on {panel}/{name}",
        )
        require_ok(
            cr25.check_tree_v25(t_loc, rows, 13, policy="always-shift", strict_canonical=True) is True,
            f"v2.4 local.py failed on {panel}/{name}",
        )
        s1_pass["v24_A13"] += 1
        s1_pass["v25_selective"] += 1
        s1_pass["v25_always"] += 1
        s1_pass["v25_never"] += 1
        s1_pass["v24_local"] += 1

    # Suite 2: 512 translation streams (q in (-16, 16), k in range(-128, 128))
    s2_pass = Counter()
    for q in (-16, 16):
        u, v = (65, -63) if q > 0 else (-63, 65)
        for k in range(-128, 128):
            rows = [(k, u, 0, 0, 0), (k + 1, v, 0, 0, 0)] + [(0, 0, 0, 0, 0)] * 2046
            base_tree, _ = engine.build(packed.wire(rows), 7)
            t_a13 = abel.seal(base_tree, 13)
            t_sel, _ = v25_mod.seal_v25(base_tree, "selective-shift", 13)
            require_ok(
                cr25.check_tree_v24(t_a13, rows, 13, strict_canonical=True) is True,
                f"translation v2.4 A13 failed at q={q} k={k}",
            )
            require_ok(
                cr25.check_tree_v25(t_sel, rows, 13, policy="selective-shift", strict_canonical=True) is True,
                f"translation v2.5 selective failed at q={q} k={k}",
            )
            s2_pass["v24_A13"] += 1
            s2_pass["v25_selective"] += 1
    require_ok(s2_pass["v24_A13"] == 512 and s2_pass["v25_selective"] == 512, "translation count mismatch")

    # Suite 3: 64 unseen v2.5 streams (seed = "202612287211")
    unseen_list = list(v25_mod.v25_streams(v25_mod.UNSEEN_SEED))
    require_ok(len(unseen_list) == 64, f"expected 64 unseen v2.5 streams, got {len(unseen_list)}")
    s3_pass = Counter()
    for name, family, m, rows, qs in unseen_list:
        base_tree, _ = engine.build(packed.wire(rows), m)
        t_a13 = abel.seal(base_tree, 13)
        t_sel, _ = v25_mod.seal_v25(base_tree, "selective-shift", 13)
        t_alw, _ = v25_mod.seal_v25(base_tree, "always-shift", 13)
        t_nev, _ = v25_mod.seal_v25(base_tree, "never-shift", 13)
        require_ok(
            cr25.check_tree_v24(t_a13, rows, 13, strict_canonical=True) is True,
            f"unseen v2.4 A13 failed on {name}",
        )
        require_ok(
            cr25.check_tree_v25(t_sel, rows, 13, policy="selective-shift", strict_canonical=True) is True,
            f"unseen v2.5 selective failed on {name}",
        )
        require_ok(
            cr25.check_tree_v25(t_alw, rows, 13, policy="always-shift", strict_canonical=True) is True,
            f"unseen v2.5 always failed on {name}",
        )
        require_ok(
            cr25.check_tree_v25(t_nev, rows, 13, policy="never-shift", strict_canonical=True) is True,
            f"unseen v2.5 never failed on {name}",
        )
        s3_pass["v24_A13"] += 1
        s3_pass["v25_selective"] += 1
        s3_pass["v25_always"] += 1
        s3_pass["v25_never"] += 1

    total_streams = s1_pass["v24_A13"] + s2_pass["v24_A13"] + s3_pass["v24_A13"]
    total_v25_sel = s1_pass["v25_selective"] + s2_pass["v25_selective"] + s3_pass["v25_selective"]
    require_ok(total_streams == 992 and total_v25_sel == 992, f"expected 992/992, got {total_streams}/{total_v25_sel}")

    return dict(
        suite1_astra_v24_streams=dict(streams=416, requests=v24_requests, passed=dict(s1_pass)),
        suite2_translation_streams=dict(streams=512, passed=dict(s2_pass)),
        suite3_unseen_v25_streams=dict(seed=v25_mod.UNSEEN_SEED, streams=64, requests=256, passed=dict(s3_pass)),
        total_streams_verified=total_streams,
        v24_A13_strict_canonical_pass=f"{total_streams}/992",
        v25_selective_strict_canonical_pass=f"{total_v25_sel}/992",
        status="PASS_992_OF_992",
    )


def _build_corruption_test_stream() -> list[tuple[int, int, int, int, int]]:
    """Build a rich legal 2,048-row stream exercising all column types:
    - col 0: broad count across -128..+128 (p=0, anchor=0, bpow=7)
    - col 1: (1-X)^13 off-center binomial at -128..-115 (p=13, selective-shift shifts anchor=-122, bpow=3)
    - col 2: broad nonzero column across -128..+128 (p=0, anchor=0, bpow=7)
    - col 3: exact zero column (p=255)
    - col 4: off-center pair at 120..121 (p=0, selective-shift shifts anchor=120, bpow=0)
    """
    kv: list[tuple[int, tuple[int, int, int, int]]] = []
    for b in range(14):
        kv.append((-128 + b, (((-1) ** (13 - b)) * math.comb(13, b), 0, 0, 0)))
    for k in range(-128, 129, 8):
        kv.append((k, (0, 17 if (k % 16 == 0) else -11, 0, 0)))
    kv.append((120, (0, 0, 0, 65)))
    kv.append((121, (0, 0, 0, -63)))
    rows = split_rows_exact(kv, pad_k=0)
    return rows


def _select_256_positions(is_v25: bool) -> list[tuple[int, int, str]]:
    """Deterministically select 256 (byte_offset, bit_idx, region) single-bit corruptions:
    - 128 positions across root slot 0 (bytes 0..511)
    - 128 positions across all 8 fallback shards (slots 8..15, bytes 3,584..7,679, 16 per shard)
    """
    root_positions: list[tuple[int, str]] = []
    if not is_v25:
        # 5 columns x 97 bytes = 485 bytes + 27 padding bytes (485..511)
        # Take 22 positions per column (110) + 18 padding positions (18) = 128 root positions!
        col_rel = [0, 1, 2, 3, 6, 7, 11, 12, 16, 21, 27, 32, 37, 46, 52, 61, 67, 76, 82, 87, 92, 96]
        require_ok(len(col_rel) == 22, "v24 col_rel len")
        for col in range(5):
            base = 97 * col
            tag = "root_zero_col" if col == 3 else f"root_col{col}"
            for r in col_rel:
                root_positions.append((base + r, tag))
        pad_offsets = list(range(485, 503))  # 18 padding bytes incl. 485..502, swap last to 511
        pad_offsets[-1] = 511
        for off in pad_offsets:
            root_positions.append((off, "root_padding_485_511"))
    else:
        # 5 columns x 100 bytes = 500 bytes + 12 padding bytes (500..511)
        # Take all 12 padding bytes (500..511) + 116 column positions across all 5 cols (24,23,23,23,23) = 128!
        col_rel_23 = [0, 1, 2, 3, 6, 11, 16, 21, 27, 32, 37, 46, 52, 61, 67, 76, 82, 87, 92, 96, 97, 98, 99]
        col_rel_24 = [0, 1, 2, 3, 4, 6, 11, 16, 21, 27, 32, 37, 46, 52, 61, 67, 76, 82, 87, 92, 96, 97, 98, 99]
        require_ok(len(col_rel_23) == 23 and len(col_rel_24) == 24, "v25 col_rel len")
        for col in range(5):
            base = 100 * col
            rels = col_rel_24 if col == 0 else col_rel_23
            for r in rels:
                if col == 3 and r >= 97:
                    tag = "root_zero_col_anchor_bpow"
                elif col == 3:
                    tag = "root_zero_col"
                elif r >= 97:
                    tag = f"root_col{col}_anchor_bpow"
                else:
                    tag = f"root_col{col}"
                root_positions.append((base + r, tag))
        for off in range(500, 512):
            root_positions.append((off, "root_padding_500_511"))

    require_ok(len(root_positions) == 128, f"expected 128 root positions, got {len(root_positions)}")
    require_ok(len({off for off, _ in root_positions}) == 128, "duplicate root byte offsets")

    # 128 fallback-shard positions across slots 8..15 (bytes 3,584..7,679): 16 per shard!
    shard_positions: list[tuple[int, str]] = []
    for s in range(8):
        slot_base = (7 + s) * 512
        # Active/key payload positions (12) covering counts (0,1), v0..v3 (2..13) across early/mid/last keys + 4 padding bytes
        n_keys = 32 if s < 7 else 33
        pad_start = 14 * n_keys  # 448 for s<7, 462 for s==7
        rel_payload = [
            0, 1, 2, 4,          # first key in shard: count lo/hi, v0 lo/hi
            14 * 1 + 5, 14 * 1 + 8, 14 * 1 + 11,  # 2nd key: v1, v2, v3
            14 * 8 + 0, 14 * 8 + 3,               # mid key (multiple of 8, active in col 2!)
            14 * 16 + 2, 14 * 24 + 5,             # other keys
            14 * (n_keys - 1) + 13,               # last key in shard, final byte of v3
        ]
        rel_pad = [pad_start, pad_start + 1, pad_start + 25, 511]
        for r in rel_payload:
            shard_positions.append((slot_base + r, f"shard_slot{8+s}_payload"))
        for r in rel_pad:
            shard_positions.append((slot_base + r, f"shard_slot{8+s}_padding"))

    require_ok(len(shard_positions) == 128, f"expected 128 shard positions, got {len(shard_positions)}")
    require_ok(len({off for off, _ in shard_positions}) == 128, "duplicate shard byte offsets")
    require_ok(min(off for off, _ in shard_positions) == 3584, "shard min offset != 3584")
    require_ok(max(off for off, _ in shard_positions) == 7679, "shard max offset != 7679")

    combined = root_positions + shard_positions
    return [(off, idx % 8, region) for idx, (off, region) in enumerate(combined)]


def test_256_single_bit_corruptions() -> dict[str, Any]:
    """Run 256 single-bit corruptions on v2.4 AND 256 on v2.5 spanning root 0..511 and slots 8..15."""
    rows = _build_corruption_test_stream()
    base_tree, _ = engine.build(packed.wire(rows), 7)
    t_v24 = abel.seal(base_tree, 13)
    t_v25, metas = v25_mod.seal_v25(base_tree, "selective-shift", 13)

    # Sanity-check our test stream exercises expected properties (col 1 p=13 shifted, col 3 zero, col 4 shifted)
    require_ok(metas[0]["e"] == 0 and metas[0]["b"] == 7, f"unexpected col0 meta: {metas[0]}")
    require_ok(metas[1]["e"] == 13 and metas[1]["shifted"] is True, f"unexpected col1 meta: {metas[1]}")
    require_ok(metas[3]["e"] == 255, f"unexpected col3 zero meta: {metas[3]}")
    require_ok(metas[4]["shifted"] is True, f"unexpected col4 meta: {metas[4]}")

    require_ok(cr25.check_tree_v24(t_v24, rows, 13, strict_canonical=True) is True, "clean v24 failed")
    require_ok(
        cr25.check_tree_v25(t_v25, rows, 13, policy="selective-shift", strict_canonical=True) is True,
        "clean v25 failed",
    )

    # Sweep 256 single-bit corruptions on v2.4 (485 B)
    pos_v24 = _select_256_positions(is_v25=False)
    v24_rejected = 0
    v24_root_rejected = 0
    v24_shard_rejected = 0
    orig_v24_root_rejected = 0
    orig_v24_shard_rejected = 0
    v24_reason_buckets: Counter[str] = Counter()

    for off, bit, region in pos_v24:
        mut = bytearray(t_v24)
        mut[off] ^= 1 << bit
        mut_b = bytes(mut)
        ok, reason = cr25.diagnose_tree_v24(mut_b, rows, 13, strict_canonical=False)
        require_ok(ok is False, f"check_tree_v24 MISSED bit flip at off={off} bit={bit} ({region})")
        require_ok(cr25.check_tree_v24(mut_b, rows, 13) is False, "check_tree_v24 boolean drift")
        v24_rejected += 1
        v24_reason_buckets[reason.split(":")[0]] += 1
        if off < 512:
            v24_root_rejected += 1
        else:
            v24_shard_rejected += 1

        # Compare against unmodified v2.4 checkroot.py
        try:
            cr24_orig.check(mut_b, rows, 13)
        except ValueError:
            if off < 512:
                orig_v24_root_rejected += 1
            else:
                orig_v24_shard_rejected += 1

    require_ok(v24_rejected == 256 and v24_root_rejected == 128 and v24_shard_rejected == 128, "v24 sweep count")
    require_ok(orig_v24_root_rejected == 128 and orig_v24_shard_rejected == 0, "orig checkroot behavior drift")

    # Sweep 256 single-bit corruptions on v2.5 (500 B)
    pos_v25 = _select_256_positions(is_v25=True)
    v25_rejected_agnostic = 0
    v25_rejected_strict = 0
    v25_root_rejected = 0
    v25_shard_rejected = 0
    v25_reason_buckets: Counter[str] = Counter()

    for off, bit, region in pos_v25:
        mut = bytearray(t_v25)
        mut[off] ^= 1 << bit
        mut_b = bytes(mut)
        ok_ag, reason_ag = cr25.diagnose_tree_v25(mut_b, rows, 13, policy=None, strict_canonical=False)
        ok_st, _ = cr25.diagnose_tree_v25(mut_b, rows, 13, policy="selective-shift", strict_canonical=True)
        require_ok(ok_ag is False, f"check_tree_v25(policy=None) MISSED bit flip at off={off} bit={bit} ({region})")
        require_ok(ok_st is False, f"check_tree_v25(selective,strict) MISSED bit flip at off={off} bit={bit} ({region})")
        v25_rejected_agnostic += 1
        v25_rejected_strict += 1
        v25_reason_buckets[reason_ag.split(":")[0]] += 1
        if off < 512:
            v25_root_rejected += 1
        else:
            v25_shard_rejected += 1

    require_ok(
        v25_rejected_agnostic == 256
        and v25_rejected_strict == 256
        and v25_root_rejected == 128
        and v25_shard_rejected == 128,
        "v25 sweep count",
    )

    return dict(
        v24_format_485B=dict(
            total_tested=256,
            root_0_511_rejected=f"{v24_root_rejected}/128",
            fallback_shards_3584_7679_rejected=f"{v24_shard_rejected}/128",
            total_rejected=f"{v24_rejected}/256",
            rejection_rate_pct=100.0,
            unmodified_checkroot_root_rejected=f"{orig_v24_root_rejected}/128",
            unmodified_checkroot_shard_rejected=f"{orig_v24_shard_rejected}/128",
            reason_breakdown=dict(v24_reason_buckets),
        ),
        v25_format_500B=dict(
            total_tested=256,
            root_0_511_rejected=f"{v25_root_rejected}/128",
            fallback_shards_3584_7679_rejected=f"{v25_shard_rejected}/128",
            total_rejected_policy_agnostic=f"{v25_rejected_agnostic}/256",
            total_rejected_strict_selective=f"{v25_rejected_strict}/256",
            rejection_rate_pct=100.0,
            reason_breakdown=dict(v25_reason_buckets),
        ),
        combined_single_bit_corruptions_rejected="512/512",
        status="PASS_100PCT_REJECTED",
    )


def test_negative_controls() -> dict[str, Any]:
    """Verify non-canonical p, bad len(rows), k=129, value bounds, zero-col trailing bytes, bpow/anchor & policy controls."""
    rows_base = _build_corruption_test_stream()
    base_tree, _ = engine.build(packed.wire(rows_base), 7)
    t_v24_p13 = abel.seal(base_tree, 13)
    t_v24_p0 = abel.seal(base_tree, 0)
    t_v25_p13, _ = v25_mod.seal_v25(base_tree, "selective-shift", 13)
    t_v25_p0, _ = v25_mod.seal_v25(base_tree, "selective-shift", 0)
    t_v25_alw, _ = v25_mod.seal_v25(base_tree, "always-shift", 13)

    # 1. Non-canonical p control (valid p=0 on a canonical p=13 stream)
    require_ok(t_v24_p0[:512] != t_v24_p13[:512], "p0 and p13 should differ on binomial stream")
    v24_noncanon_sound_ok = cr25.check_tree_v24(t_v24_p0, rows_base, 13, strict_canonical=False)
    v24_noncanon_strict_ok, v24_noncanon_reason = cr25.diagnose_tree_v24(t_v24_p0, rows_base, 13, strict_canonical=True)
    v25_noncanon_sound_ok = cr25.check_tree_v25(t_v25_p0, rows_base, 13, strict_canonical=False)
    v25_noncanon_strict_ok, v25_noncanon_reason = cr25.diagnose_tree_v25(t_v25_p0, rows_base, 13, strict_canonical=True)
    require_ok(v24_noncanon_sound_ok is True and v24_noncanon_strict_ok is False, "v24 non-canonical p control failed")
    require_ok(v25_noncanon_sound_ok is True and v25_noncanon_strict_ok is False, "v25 non-canonical p control failed")

    # 2. Bad len(rows): 2047, 2049, 0
    bad_len_cases = {
        "len_2047": rows_base[:-1],
        "len_2049": rows_base + [(0, 0, 0, 0, 0)],
        "len_0": [],
    }
    bad_len_results = {}
    for label, bad_rows in bad_len_cases.items():
        ok24, r24 = cr25.diagnose_tree_v24(t_v24_p13, bad_rows, 13)
        ok25, r25 = cr25.diagnose_tree_v25(t_v25_p13, bad_rows, 13)
        require_ok(ok24 is False and ok25 is False, f"bad row len {label} not rejected")
        bad_len_results[label] = dict(v24_rejected=True, v24_reason=r24, v25_rejected=True, v25_reason=r25)

    # 3. Out-of-range key k=129 (both Gap 2 2049-row append AND 2048-row in-place), k=-129, v=129, v=-129, bool/float
    rows_goodk = [(0, 1, 0, 0, 0)] + [(0, 0, 0, 0, 0)] * 2047
    t_goodk_base, _ = engine.build(packed.wire(rows_goodk), 7)
    t_goodk_v24 = abel.seal(t_goodk_base, 13)
    t_goodk_v25, _ = v25_mod.seal_v25(t_goodk_base, "selective-shift", 13)
    rows_gap2_append_k129 = rows_goodk + [(129, 50, 0, 0, 0)]
    orig_accepts_k129_append = bool(cr24_orig.check(t_goodk_v24, rows_gap2_append_k129, 13))
    require_ok(orig_accepts_k129_append is True, "expected old checkroot to accept appended k=129 on nz col")

    row_range_cases = {
        "gap2_append_k129": (t_goodk_v24, t_goodk_v25, rows_gap2_append_k129),
        "inplace_k129": (t_goodk_v24, t_goodk_v25, [(129, 1, 0, 0, 0)] + [(0, 0, 0, 0, 0)] * 2047),
        "inplace_k_neg129": (t_goodk_v24, t_goodk_v25, [(-129, 1, 0, 0, 0)] + [(0, 0, 0, 0, 0)] * 2047),
        "inplace_v1_129": (t_goodk_v24, t_goodk_v25, [(0, 129, 0, 0, 0)] + [(0, 0, 0, 0, 0)] * 2047),
        "inplace_v4_neg129": (t_goodk_v24, t_goodk_v25, [(0, 0, 0, 0, -129)] + [(0, 0, 0, 0, 0)] * 2047),
        "bool_key_rejected": (t_goodk_v24, t_goodk_v25, [(True, 1, 0, 0, 0)] + [(0, 0, 0, 0, 0)] * 2047),
        "float_val_rejected": (t_goodk_v24, t_goodk_v25, [(0, 1.0, 0, 0, 0)] + [(0, 0, 0, 0, 0)] * 2047),
    }
    row_range_results = {}
    for label, (t24, t25, bad_rows) in row_range_cases.items():
        ok24, r24 = cr25.diagnose_tree_v24(t24, bad_rows, 13)
        ok25, r25 = cr25.diagnose_tree_v25(t25, bad_rows, 13)
        require_ok(ok24 is False and ok25 is False, f"row range control {label} not rejected")
        row_range_results[label] = dict(v24_rejected=True, v24_reason=r24, v25_rejected=True, v25_reason=r25)

    # 4. Bad tree buffer lengths (15871, 15873, 512)
    bad_tree_len = {}
    for label, buf in [
        ("len_15871", t_v24_p13[:-1]),
        ("len_15873", t_v24_p13 + b"\x00"),
        ("len_512", t_v24_p13[:512]),
    ]:
        ok24, r24 = cr25.diagnose_tree_v24(buf, rows_base, 13)
        ok25, r25 = cr25.diagnose_tree_v25(buf, rows_base, 13)
        require_ok(ok24 is False and ok25 is False, f"bad tree len {label} not rejected")
        bad_tree_len[label] = dict(v24_reason=r24, v25_reason=r25)

    # 5. Zero-column trailing-byte corruption (Gap 3: col 3 is p==255; bytes 397, 398, 399 are anchor/bpow)
    zero_tail_results = {}
    for rel_off, field_name in [(97, "anchor_lo"), (98, "anchor_hi"), (99, "bpow")]:
        byte_off = 300 + rel_off
        bad = bytearray(t_v25_p13)
        bad[byte_off] = 1
        bad_b = bytes(bad)
        # Confirm old local.unpack accepts dirty zero-column tail!
        orig_local_accepts = True
        try:
            list(local24.unpack(bad_b[:512]))
        except Exception:
            orig_local_accepts = False
        require_ok(orig_local_accepts is True, f"expected old local.unpack to accept dirty zero tail {field_name}")
        ok_tree, r_tree = cr25.diagnose_tree_v25(bad_b, rows_base, 13)
        unpack_rejected = False
        try:
            cr25.unpack_root_v25(bad_b[:512])
        except cr25.VerificationError:
            unpack_rejected = True
        require_ok(ok_tree is False and unpack_rejected is True, f"zero-col tail {field_name} not rejected")
        zero_tail_results[field_name] = dict(
            byte_offset=byte_off,
            old_local_unpack_accepted=orig_local_accepts,
            check_tree_v25_rejected=True,
            unpack_root_v25_rejected=True,
            reason=r_tree,
        )

    # 6. Invalid bpow=8 and anchor=129/-129 on nonzero col 0
    invalid_ab_results = {}
    for label, patch_fn in [
        ("bpow_8", lambda b: b.__setitem__(99, 8)),
        ("anchor_129", lambda b: b.__setitem__(slice(97, 99), (129).to_bytes(2, "little", signed=True))),
        ("anchor_neg129", lambda b: b.__setitem__(slice(97, 99), (-129).to_bytes(2, "little", signed=True))),
    ]:
        bad = bytearray(t_v25_p13)
        patch_fn(bad)
        bad_b = bytes(bad)
        ok_tree, r_tree = cr25.diagnose_tree_v25(bad_b, rows_base, 13)
        unpack_rejected = False
        try:
            cr25.unpack_root_v25(bad_b[:512])
        except cr25.VerificationError:
            unpack_rejected = True
        require_ok(ok_tree is False and unpack_rejected is True, f"invalid {label} not rejected")
        invalid_ab_results[label] = dict(check_tree_v25_rejected=True, unpack_root_v25_rejected=True, reason=r_tree)

    # 7. Policy mismatch control on broad-asymmetric stream where always-shift != selective-shift
    rows_asym = [(-128, 65, 0, 0, 0), (-127, -63, 0, 0, 0), (10, 1, 0, 0, 0)] + [(0, 0, 0, 0, 0)] * 2045
    t_asym_base, _ = engine.build(packed.wire(rows_asym), 7)
    t_asym_alw, _ = v25_mod.seal_v25(t_asym_base, "always-shift", 13)
    t_asym_sel, _ = v25_mod.seal_v25(t_asym_base, "selective-shift", 13)
    require_ok(t_asym_alw[:512] != t_asym_sel[:512], "expected always != selective on broad-asym")
    pol_ag_ok = cr25.check_tree_v25(t_asym_alw, rows_asym, 13, policy=None, strict_canonical=True)
    pol_alw_ok = cr25.check_tree_v25(t_asym_alw, rows_asym, 13, policy="always-shift", strict_canonical=True)
    pol_sel_ok, pol_sel_reason = cr25.diagnose_tree_v25(
        t_asym_alw, rows_asym, 13, policy="selective-shift", strict_canonical=True
    )
    require_ok(pol_ag_ok is True and pol_alw_ok is True and pol_sel_ok is False, "policy mismatch control failed")

    return dict(
        non_canonical_p=dict(
            v24_sound_mode_accepts=v24_noncanon_sound_ok,
            v24_strict_canonical_rejects=not v24_noncanon_strict_ok,
            v24_strict_reason=v24_noncanon_reason,
            v25_sound_mode_accepts=v25_noncanon_sound_ok,
            v25_strict_canonical_rejects=not v25_noncanon_strict_ok,
            v25_strict_reason=v25_noncanon_reason,
        ),
        bad_row_lengths=bad_len_results,
        old_checkroot_accepted_gap2_append_k129=orig_accepts_k129_append,
        out_of_range_and_type_rows=row_range_results,
        bad_tree_lengths=bad_tree_len,
        zero_column_trailing_bytes_gap3=zero_tail_results,
        invalid_bpow_and_anchor_gap3=invalid_ab_results,
        policy_mismatch_control=dict(
            always_tree_accepted_by_policy_none=pol_ag_ok,
            always_tree_accepted_by_always_policy=pol_alw_ok,
            always_tree_rejected_by_selective_policy=not pol_sel_ok,
            reject_reason=pol_sel_reason,
        ),
        status="ALL_NEGATIVE_CONTROLS_PASS",
    )


def main() -> int:
    t0 = time.perf_counter()
    rom = meter.table()

    gap1 = test_gap1_exploit(rom)
    streams_992 = test_all_992_streams()
    corrupt_256 = test_256_single_bit_corruptions()
    neg_controls = test_negative_controls()

    elapsed_s = round(time.perf_counter() - t0, 3)

    cr25_path = HERE / "checkroot_v25.py"
    receipt = dict(
        artifact="checkroot_v25_verification_receipt",
        project="Project Lantern V72.12 & Astra v2.5",
        guardrails=dict(
            real_v72_gate="HOLD",
            quarantined_407_paths_touched=0,
            issue_426="PAUSED",
            gpu_executed=False,
            ssh_executed=False,
            bare_asserts_in_verifier=0,
        ),
        host=dict(
            python=platform.python_version(),
            platform=platform.platform(),
            elapsed_seconds=elapsed_s,
        ),
        digests=dict(
            checkroot_v25_py_sha256=sha256_file(cr25_path),
            verify_checkroot_v25_py_sha256=sha256_file(Path(__file__).resolve()),
            unmodified_v24_checkroot_py_sha256=sha256_file(INTAKE_V24 / "checkroot.py"),
        ),
        gap1_exploit_closure=gap1,
        full_992_stream_regression=streams_992,
        single_bit_corruption_sweep=corrupt_256,
        negative_controls=neg_controls,
        overall_verdict="ALL_PASS",
    )

    out_path = HERE / "checkroot_v25_receipt.json"
    out_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    receipt_sha = sha256_file(out_path)
    print(
        json.dumps(
            dict(
                overall_verdict=receipt["overall_verdict"],
                elapsed_seconds=elapsed_s,
                gap1_status=gap1["status"],
                streams_992_status=streams_992["status"],
                corrupt_256_status=corrupt_256["status"],
                neg_controls_status=neg_controls["status"],
                receipt_path=str(out_path),
                receipt_sha256=receipt_sha,
            ),
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
