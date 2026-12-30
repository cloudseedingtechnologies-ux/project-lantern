# Mathematical Proofs & Soundness Invariants — Project Lantern V71 (Wave 142)

All proofs below are implemented verbatim in standalone zero-`libm`, zero-GMP, zero-assert C++23 (`lantern_v71_core.hpp`, `lantern_v71_io.hpp`, `lantern_v71.cpp`) under strict IEEE-754 binary64 arithmetic (`-ffp-contract=off`, `#ifdef __FAST_MATH__ #error`).

---

## Theorem 1 — Soundness of Zero-Sort Lazy `SplitPrep` Pre-Screening (`fast_zero_sort_page_v71`)

**Statement.** For any cold page $p$ with nonnegative attention weights $w \in \mathbb{R}_{\ge 0}^{128}$ and residual error matrix $E_l \in \mathbb{R}^{128 \times 64}$ at bitplane level $l \in \{0,\dots,4\}$ with certified outward norms $(\sigma_l, R_l, \lambda_l)$ where $\sigma_l \ge \|E_l\|_2$, $R_l \ge \max_i \|(E_l)_{i,:}\|_2$, and $\lambda_l \ge \|E_l^\top \mathbf{1}\|_2$:
Let $\bar{w} = \frac{1}{128}\sum_{i=0}^{127} w_i$, $o_{\mathrm{hi}} = \operatorname{up}\!\big(\frac{1}{128}\sum^{\uparrow}_i w_i\big)$, $d_i^{\mathrm{hi}} = \operatorname{up}\!\big(|w_i - \bar{w}| + 2u \cdot o_{\mathrm{hi}}\big)$, $L_1^{\mathrm{hi}} = \sum^{\uparrow}_i d_i^{\mathrm{hi}}$, and $L_2^{\mathrm{hi}} = \operatorname{sqrt}^{\uparrow}\!\big(\sum^{\uparrow}_i (d_i^{\mathrm{hi}})^2\big)$. Define:
$$
T_{\mathrm{L2}} = \big(\operatorname{mul}^{\uparrow}(L_2^{\mathrm{hi}}, \sigma_l),\; 0,\; \operatorname{mul}^{\uparrow}(o_{\mathrm{hi}}, \lambda_l)\big), \qquad
T_{\mathrm{L1}} = \big(0,\; \operatorname{mul}^{\uparrow}(L_1^{\mathrm{hi}}, R_l),\; \operatorname{mul}^{\uparrow}(o_{\mathrm{hi}}, \lambda_l)\big).
$$
Then the zero-sort triplet $T_{\mathrm{zs}}(l) = \arg\min_{T \in \{T_{\mathrm{L2}}, T_{\mathrm{L1}}\}} \operatorname{total}^{\uparrow}(T)$ satisfies:
1. **Strict Upper-Bound Soundness:** $\|E_l^\top w\|_2 \le \operatorname{total}^{\uparrow}(T_{\mathrm{zs}}(l))$.
2. **Monotone Dominance Over Exact `SplitPrep`:** $\operatorname{total}^{\uparrow}(T_{\mathrm{zs}}(l)) \ge \operatorname{total}^{\uparrow}(T_{\mathrm{exact}}(l))$, so lazily replacing $T_{\mathrm{zs}}$ by $T_{\mathrm{exact}}$ on any subset of pages can only **tighten** (never invalidate!) the certificate.
3. **Cross-Page Residual Gram Compatibility:** Writing $w = \bar{w}\mathbf{1} + (w - \bar{w}\mathbf{1})$ gives $E_l^\top w = E_l^\top g + E_l^\top h + \bar{w} E_l^\top \mathbf{1}$ with either $(g, h) = (w - \bar{w}\mathbf{1}, 0)$ (for $T_{\mathrm{L2}}$) or $(g, h) = (0, w - \bar{w}\mathbf{1})$ (for $T_{\mathrm{L1}}$). Because $\|E_l^\top g\|_2 \le A$ and $\|E_l^\top h\|_2 \le B$, the triplet $(A, B, J)$ satisfies the exact same quadratic Cross-Page Residual Gram hypothesis as exact `SplitPrep`.

**Proof.** For $T_{\mathrm{L2}}$, $g = w - \bar{w}\mathbf{1}$ satisfies $\|g\|_2 \le L_2^{\mathrm{hi}}$, hence $\|E_l^\top g\|_2 \le \|E_l\|_2 \|g\|_2 \le \operatorname{mul}^{\uparrow}(L_2^{\mathrm{hi}}, \sigma_l) = A$. For $T_{\mathrm{L1}}$, $h = w - \bar{w}\mathbf{1}$ satisfies $\|h\|_1 \le L_1^{\mathrm{hi}}$, hence $\|E_l^\top h\|_2 \le \sum_i |h_i| \|(E_l)_{i,:}\|_2 \le R_l \|h\|_1 \le \operatorname{mul}^{\uparrow}(L_1^{\mathrm{hi}}, R_l) = B$. The constant-offset leak obeys $\|\bar{w} E_l^\top \mathbf{1}\|_2 \le \operatorname{mul}^{\uparrow}(o_{\mathrm{hi}}, \lambda_l) = J$. Finally, `SplitPrepV71::eval` explicitly evaluates both $T_{\mathrm{L2}}$ and $T_{\mathrm{L1}}$ at offset $o = \bar{w}$ and takes the minimum across all primal splits, giving (2). $\blacksquare$

---

## Theorem 2 — Soundness & $O(H \cdot P \log P)$ Complexity of Long-Context Block-Gram Planner (`plan_for_budgets_v71`)

**Statement.** For any $P > 4$ cold pages partitioned into $G = \lfloor P/4 \rfloor$ four-page Cross-Page Residual Gram groups plus $r = P - 4G \in \{0,1,2,3\}$ remainder pages, and any head budgets $b_0,\dots,b_{H-1} \ge 0$:
1. **Bottom-Up Marginal-Gain Heap Termination:** Starting at $s_p = \ell^{\mathrm{lo}}_p$, each heap pop either (a) lazily refines an unsorted page $p$ to exact `SplitPrep` (monotonically decreasing its group bound at $0$ extra KiB) or (b) strictly increases $s_p \to s'_p > s_p$ (at most $5$ upgrades per page). Thus the loop performs at most $6P$ effective state transitions, each costing $O(H)$ for group bound update and $O(\log P)$ for heap maintenance.
2. **$O(G)$ Single-Pass Exact 4-Page Quadratic Polish:** Each active group $g$ with $\sum_{k=0}^3 (s_{4g+k} - \ell^{\mathrm{lo}}_{4g+k}) > 0$ is polished via `solve_four_page_v71` against the strictly outward remaining budget
   $$
   b^{\mathrm{rem}}_{h,g} = \operatorname{down}\!\Big(b_h - \operatorname{add}^{\uparrow}\!\big(\max(0, \text{tot}_h - \text{gb}_{h,g}),\; (G+4)\cdot 2u \cdot \text{tot}_h\big)\Big)
   $$
   and accepted **only if** the recomputed strict outward sum across all $G$ groups stays $\le b_h$ for all $h$.
3. **Fail-Closed Global Certification:** Before returning `true`, `plan_for_budgets_v71` executes `eval_total_bound_v71(h, st) <= b_h` across all $h = 0,\dots,H-1$, and the online router independently verifies the actual decoded output via `certify_head_dynamic_v71` (V70 dynamic-exponent Q48 / Box-01 / Box-03 post-check).

**Proof.** Any heuristic error during heap ordering or group polishing affects only wire-efficiency, never soundness, because (i) every accepted polish step checks exact outward feasibility, (ii) fallback monotonicity upgrades to $s_p = 5$ (zero error) if any deficit remains, and (iii) the final dynamic-exponent Box-03 post-check certifies the actual returned FP64 output vector $z$ against the global outward error bound $B_{\mathrm{hi}}$. $\blacksquare$

---

## Theorem 3 — Zero-Shadow Physical-Disk Soundness & Unread-Plane Noninterference

**Statement.** In `V71DiskStore` + `V71ExecSlot`, **no value bitplane bytes reside in RAM**; every value bitplane slice $(p, s)$ for $1 \le s \le s^{\mathrm{final}}_p$ is read exclusively from the `O_DIRECT` file descriptor `fd` via `io_uring` (`IORING_OP_READ_FIXED` / `IORING_OP_READ`) or `pread`, verified by PCLMULQDQ IEEE CRC32 against `pm.crc[s]` (stored inside the CRC32-verified 832 B page header), unpacked into `codes`, and fused-decoded into `y_cur`. Consequently:
1. **Physical-Disk Unread-Plane Noninterference (`NC_W142_17`):** Arbitrarily mutating any on-disk byte belonging solely to unread slices $s > s^{\mathrm{final}}_p$ (in `Separate4KiB` layout, or outside read block ranges in `Paired4KiB`) leaves `final_bits`, `v_4k_blks`, `output_y`, and `certified_B_hi` **100% bit-for-bit identical**.
2. **Physical-Disk Read-Plane Fail-Closure (`NC_W142_18`):** Any single-bit corruption inside an actively read on-disk value slice triggers CRC32 mismatch and aborts fail-closed (`ok == false`).

---

## Theorem 4 — Bit-Exact Invariance of Asynchronous `io_uring` Pipelining (`NC_W142_20`)

**Statement.** In `run_pipelined_batch_lantern_v71` with pipeline window $W \ge 1$ and batch size $B \ge 1$:
- Each slot $s \in \{0,\dots,W-1\}$ owns an isolated workspace (`z_sc`, `w_cold`, `sp_flat`, `codes`, `y_cur`, `y_prefix`, `z_ret`, `io_buf`), reads strictly read-only shared `V71DiskStore` metadata, and tags every SQE with `(slot_idx << 32) | expected_len`.
- A slot transitions to `process_value_pass_and_certify()` **only when `pending_ops == 0`** (all requested 4 KiB block runs for that pass have completed with `cqe.res == expected_len`), and processes pages in strictly deterministic index order `p = start_p .. P-1` and slices `s = prev_st[p]+1 .. st[p]`.
- Therefore, regardless of NVMe out-of-order CQE completion across slots or threads, every query $b \in \{0,\dots,B-1\}$ produces **bit-for-bit identical** `final_bits`, `output_y`, `certified_B_hi`, and `v_4k_blks` to sequential single-query execution (`W = 1`, `pread`). $\blacksquare$

---

## Theorem 5 — Inherited V70 Four-Layer Guarantees (Closing `NC_W141_01`)

V71 inherits verbatim from V70 (`PROOFS_V70.md`):
1. Certified exact integer-Cholesky + Gershgorin spectral norm $\sigma_{\max}(E_l)$.
2. Exact primal `SplitPrep` cutoff optimization.
3. Exact Cross-Page Residual Gram quadratic coupling (`174 B` `u8` and `99 B` nibble trailers, `0` extra Stage-0 4 KiB blocks).
4. Dynamic common power-of-2 exponent rescaling (`certify_head_dynamic_v71`), closing Carbon `397_.hpp:2175`'s downward `B_hi > 2048.0` clamp bug (`NC_W142_01`) together with V66 Box-01 optimal scaling $z_\tau = (1-\tau^2)y$ and Box-03 rounded-return certification (`NC_W142_02`).
