#!/usr/bin/env python3
"""
Project Lantern V72.3 — Authentic Multi-Layer Real-LLM KV-Cache Capture Harness
Captures genuine post-RoPE pre-scaled Q (scaled by 1/sqrt(head_dim)), K, and V
tensors in BF16 directly from unmodified open-weight LLMs (Qwen2.5-0.5B-Instruct
at 4K/8K/16K/32K native RoPE context, plus SmolLM2-360M-Instruct at 4K/8K).

Zero synthetic KV tensors! Every captured layer verifies its extracted (Q, K, V)
against the live model's own eager attention output before exporting RKV1 binary
files with SHA-256 digests and model provenance metadata.
"""
import argparse
import hashlib
import json
import math
import os
import struct
import time
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


def build_prompt_tokens(tokenizer, kind: str, target_tokens: int, seed_files: list[Path]) -> torch.Tensor:
    """Build deterministic real-text long-context token sequences matching exact target_tokens."""
    if kind == "needle_haystack":
        # Real technical prose filler + specific deep needle at ~37% depth + retrieval query
        base_text = "\n\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in seed_files if p.is_file())
        if len(base_text) < 2000:
            base_text = ("The atmospheric boundary layer responds to radiative cooling and wind shear across "
                         "mountain ridges, altering cloud droplet nucleation and precipitation spectra. ") * 200
        filler_ids = tokenizer.encode(base_text, add_special_tokens=False)
        needle_str = "\n[ARCHIVED FIELD NOTE 7291]: The secret observatory calibration code for Telescope Horizon-9 is COBALT-NEON-847291.\n"
        query_str = "\nQuestion: According to Archived Field Note 7291 above, what is the exact secret observatory calibration code for Telescope Horizon-9? Answer:"
        needle_ids = tokenizer.encode(needle_str, add_special_tokens=False)
        query_ids = tokenizer.encode(query_str, add_special_tokens=False)
        bos = [tokenizer.bos_token_id] if tokenizer.bos_token_id is not None else []
        need_filler = target_tokens - len(bos) - len(needle_ids) - len(query_ids)
        if need_filler < 16:
            raise RuntimeError("target_tokens too small for needle_haystack")
        # Repeat filler chunks deterministically
        reps = (need_filler // len(filler_ids)) + 2
        full_filler = (filler_ids * reps)[:need_filler]
        split_at = int(need_filler * 0.37)
        ids = bos + full_filler[:split_at] + needle_ids + full_filler[split_at:] + query_ids
    elif kind == "source_code":
        code_text = "\n\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in seed_files if p.is_file())
        ids_raw = tokenizer.encode(code_text, add_special_tokens=False)
        query_ids = tokenizer.encode("\n// Summary of the primary error budget invariant enforced in the code above:\n//", add_special_tokens=False)
        bos = [tokenizer.bos_token_id] if tokenizer.bos_token_id is not None else []
        need = target_tokens - len(bos) - len(query_ids)
        reps = (need // len(ids_raw)) + 2
        ids = bos + (ids_raw * reps)[:need] + query_ids
    else:
        prose_text = "\n\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in seed_files if p.is_file())
        ids_raw = tokenizer.encode(prose_text, add_special_tokens=False)
        query_ids = tokenizer.encode("\n\nConcise executive summary of the verified findings above:\n", add_special_tokens=False)
        bos = [tokenizer.bos_token_id] if tokenizer.bos_token_id is not None else []
        need = target_tokens - len(bos) - len(query_ids)
        reps = (need // len(ids_raw)) + 2
        ids = bos + (ids_raw * reps)[:need] + query_ids

    if len(ids) != target_tokens:
        raise RuntimeError(f"Expected {target_tokens} tokens, got {len(ids)}")
    return torch.tensor([ids], dtype=torch.long)


def rotate_half(x: torch.Tensor) -> torch.Tensor:
    x1 = x[..., : x.shape[-1] // 2]
    x2 = x[..., x.shape[-1] // 2 :]
    return torch.cat((-x2, x1), dim=-1)


def apply_rotary_pos_emb(q: torch.Tensor, k: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor):
    cos = cos.unsqueeze(1)
    sin = sin.unsqueeze(1)
    q_embed = (q * cos) + (rotate_half(q) * sin)
    k_embed = (k * cos) + (rotate_half(k) * sin)
    return q_embed, k_embed


def write_rkv1(path: Path, model_id: str, prompt_kind: str, layer_idx: int,
               q_bf16_u16: np.ndarray, k_bf16_u16: np.ndarray, v_bf16_u16: np.ndarray,
               max_hook_rel_err: float) -> dict:
    """
    Write RKV1 binary file (little-endian):
      Header (32 bytes):
        magic[4] = b"RKV1"
        uint32 T, uint32 H_q, uint32 H_kv, uint32 D (=64), uint32 layer_idx, uint32 sink_toks (=4), uint32 cold_pages
      Payload (all raw IEEE BF16 uint16):
        Q: [H_q, D]         (pre-scaled by 1/sqrt(D), post-RoPE, last query token!)
        K: [H_kv, T, D]     (post-RoPE keys, GQA native layout — zero KV duplication on disk!)
        V: [H_kv, T, D]     (values, GQA native layout)
    """
    H_q, D = q_bf16_u16.shape
    H_kv, T, Dk = k_bf16_u16.shape
    if D != 64 or Dk != 64 or v_bf16_u16.shape != (H_kv, T, 64):
        raise RuntimeError(f"Unexpected shapes Q={q_bf16_u16.shape} K={k_bf16_u16.shape} V={v_bf16_u16.shape}")
    sink = 4
    cold_pages = (T - sink) // 128
    with path.open("wb") as f:
        f.write(struct.pack("<4sIIIIIII", b"RKV1", T, H_q, H_kv, D, layer_idx, sink, cold_pages))
        f.write(np.ascontiguousarray(q_bf16_u16, dtype="<u2").tobytes())
        f.write(np.ascontiguousarray(k_bf16_u16, dtype="<u2").tobytes())
        f.write(np.ascontiguousarray(v_bf16_u16, dtype="<u2").tobytes())
    raw = path.read_bytes()
    return {
        "file": path.name,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "model_id": model_id,
        "prompt_kind": prompt_kind,
        "layer_idx": layer_idx,
        "T": T,
        "H_q": H_q,
        "H_kv": H_kv,
        "D": D,
        "sink": sink,
        "cold_pages": cold_pages,
        "hook_verify_max_rel_err": round(max_hook_rel_err, 6),
    }


def capture_model_run(model_id: str, layers: list[int], prompt_specs: list[tuple[str, int]],
                      seed_files: list[Path], out_dir: Path, device: str) -> list[dict]:
    print(f"\n=== LOADING REAL MODEL: {model_id} (BF16 on {device}) ===", flush=True)
    t0 = time.monotonic()
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
    ).to(device)
    model.eval()
    cfg = model.config
    head_dim = getattr(cfg, "head_dim", cfg.hidden_size // cfg.num_attention_heads)
    n_q = cfg.num_attention_heads
    n_kv = getattr(cfg, "num_key_value_heads", n_q)
    print(f"Loaded in {time.monotonic()-t0:.1f}s: layers={cfg.num_hidden_layers}, H_q={n_q}, H_kv={n_kv}, D={head_dim}, max_pos={cfg.max_position_embeddings}", flush=True)
    if head_dim != 64:
        raise RuntimeError(f"Expected head_dim=64, got {head_dim}")

    records = []
    short_model = model_id.split("/")[-1].lower().replace(".", "_")
    rotary_emb = model.model.rotary_emb

    for pkind, T_req in prompt_specs:
        # Use exact T = 4 + P*128 so every non-sink token packs cleanly into 128-token cold pages!
        P = (T_req - 4) // 128
        T = 4 + P * 128
        input_ids = build_prompt_tokens(tokenizer, pkind, T, seed_files).to(device)
        print(f"  Running forward pass: {short_model} | {pkind} | T={T} (P={P} pages)...", flush=True)

        captured = {}
        hooks = []

        def make_hook(lidx: int, attn_mod):
            def hook_fn(module, args, kwargs, output):
                # Recompute exact Q_last, K_all, V_all from module input hidden_states (zero approximation!)
                hs = args[0] if len(args) > 0 else kwargs["hidden_states"]
                pos_emb = kwargs.get("position_embeddings", None)
                bsz, seq_len, _ = hs.shape
                with torch.no_grad():
                    q_all = attn_mod.q_proj(hs[:, -1:, :]).view(bsz, 1, n_q, head_dim).transpose(1, 2)  # [1, H_q, 1, 64]
                    k_all = attn_mod.k_proj(hs).view(bsz, seq_len, n_kv, head_dim).transpose(1, 2)       # [1, H_kv, T, 64]
                    v_all = attn_mod.v_proj(hs).view(bsz, seq_len, n_kv, head_dim).transpose(1, 2)       # [1, H_kv, T, 64]
                    if pos_emb is not None:
                        cos_full, sin_full = pos_emb
                    else:
                        pos_ids = torch.arange(seq_len, device=hs.device).unsqueeze(0)
                        cos_full, sin_full = rotary_emb(v_all, pos_ids)
                    # Apply exact RoPE to K_all and Q_last
                    q_last_rot = (q_all * cos_full[:, -1:, :].unsqueeze(1)) + (rotate_half(q_all) * sin_full[:, -1:, :].unsqueeze(1))
                    k_rot = (k_all * cos_full.unsqueeze(1)) + (rotate_half(k_all) * sin_full.unsqueeze(1))
                    # Pre-scale Q by 1/sqrt(64) = 1/8 (exact power of 2 in BF16!)
                    q_scaled = (q_last_rot * (1.0 / math.sqrt(head_dim))).to(torch.bfloat16)
                    k_bf16 = k_rot.to(torch.bfloat16)
                    v_bf16 = v_all.to(torch.bfloat16)

                    # Self-check last token attention output vs live model layer output!
                    out_tensor = output[0] if isinstance(output, tuple) else output
                    # Compute live manual attention for last token and pass through o_proj to verify exact match!
                    gqa_rep = n_q // n_kv
                    k_exp = k_bf16.repeat_interleave(gqa_rep, dim=1).float()
                    v_exp = v_bf16.repeat_interleave(gqa_rep, dim=1).float()
                    q_f = q_scaled.float()  # [1, H_q, 1, 64]
                    scores = torch.matmul(q_f, k_exp.transpose(-1, -2))  # [1, H_q, 1, T]
                    probs = torch.softmax(scores, dim=-1)
                    ctx = torch.matmul(probs, v_exp).to(torch.bfloat16)  # [1, H_q, 1, 64]
                    ctx_flat = ctx.transpose(1, 2).contiguous().view(1, 1, n_q * head_dim)
                    o_check = attn_mod.o_proj(ctx_flat).float()
                    o_live = out_tensor[:, -1:, :].float()
                    rel_err = float(torch.linalg.norm(o_check - o_live) / torch.clamp(torch.linalg.norm(o_live), min=1e-12))

                    captured[lidx] = (
                        q_scaled[0, :, 0, :].cpu().view(torch.uint16).numpy(),
                        k_bf16[0].cpu().view(torch.uint16).numpy(),
                        v_bf16[0].cpu().view(torch.uint16).numpy(),
                        rel_err,
                    )
            return hook_fn

        for lidx in layers:
            attn_mod = model.model.layers[lidx].self_attn
            hooks.append(attn_mod.register_forward_hook(make_hook(lidx, attn_mod), with_kwargs=True))

        with torch.no_grad():
            _ = model(input_ids=input_ids, use_cache=False)

        for h in hooks:
            h.remove()

        for lidx in layers:
            q_u16, k_u16, v_u16, rel_err = captured[lidx]
            if rel_err > 0.02:
                raise RuntimeError(f"Hook verification failed on layer {lidx}: rel_err={rel_err:.5f}")
            fn = f"{short_model}_{pkind}_T{T}_L{lidx:02d}.rkv"
            rec = write_rkv1(out_dir / fn, model_id, pkind, lidx, q_u16, k_u16, v_u16, rel_err)
            records.append(rec)
        print(f"    Captured {len(layers)} layers (max hook rel_err={max(captured[l][3] for l in layers):.5f})", flush=True)
        del captured, input_ids
        torch.cuda.empty_cache()

    del model
    torch.cuda.empty_cache()
    return records


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    b5_root = Path("./external/lantern_v72_2_build5_2026-12-27")
    prose_seeds = [
        b5_root / "deliverables" / "01_BUILD5_UNIFIED_CPU_DUAL_GPU_REPORT.md",
        b5_root / "deliverables" / "README_BUILD5.md",
    ]
    code_seeds = [
        b5_root / "src" / "feature_e_build5_engine.hpp",
        b5_root / "gpu_bench" / "lantern_v72_2_build5_gpu_v3.cu",
    ]

    all_records = []
    # Model 1: Qwen2.5-0.5B-Instruct (head_dim=64, 24 layers, 14 Q / 2 KV GQA, native 32K RoPE!)
    qwen_layers = [0, 4, 8, 12, 16, 20, 23]
    all_records.extend(capture_model_run(
        "Qwen/Qwen2.5-0.5B-Instruct",
        qwen_layers,
        [("needle_haystack", 4100), ("needle_haystack", 8196), ("needle_haystack", 16388), ("needle_haystack", 32772)],
        prose_seeds, out_dir, "cuda:0"
    ))
    all_records.extend(capture_model_run(
        "Qwen/Qwen2.5-0.5B-Instruct",
        [0, 12, 23],
        [("source_code", 16388), ("prose_summary", 16388)],
        code_seeds, out_dir, "cuda:0"
    ))

    # Model 2: SmolLM2-360M-Instruct (head_dim=64, 32 layers, 15 Q / 5 KV GQA, native 8K RoPE!)
    smol_layers = [0, 7, 15, 23, 31]
    all_records.extend(capture_model_run(
        "HuggingFaceTB/SmolLM2-360M-Instruct",
        smol_layers,
        [("needle_haystack", 4100), ("needle_haystack", 8196)],
        prose_seeds, out_dir, "cuda:0"
    ))

    manifest = {
        "schema": "lantern_v72_3_real_llm_kv_manifest_v1",
        "device": torch.cuda.get_device_name(0),
        "torch_version": torch.__version__,
        "total_files": len(all_records),
        "total_real_heads": sum(r["H_q"] for r in all_records),
        "records": all_records,
    }
    (out_dir / "real_kv_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"\nCAPTURE COMPLETE: {len(all_records)} RKV1 files, {manifest['total_real_heads']} authentic real-LLM heads!", flush=True)


if __name__ == "__main__":
    main()
