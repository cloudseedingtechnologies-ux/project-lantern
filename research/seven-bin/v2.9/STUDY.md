# Protocol • Lantern v2.9

project lead requested a fresh test of fixed-cost exact polynomial signs at the inclusive relative limit 1/10. Freeze both v2.8 implementations before challenge generation. The predecessor archive digest is 28d5a9b62f82896f57f367db64c2e6f476598bc02107e6ad179714a0dfdb87e1. FREEZE28 binds the entire extracted predecessor manifest, key dependency files and both distinct ROMs. The parent has its own untouched version. No changes, external publication, native work, challenge label access or GPU activity. Real V72 HOLD, 407 quarantined, 426 paused.

## Test

Primary comparison on a fresh seeded synthetic panel, every valid unique request in generation order, with all omissions and duplicates reported. No hypothesis of random sampling from real inputs. No post-selection. No panel-specific data in candidate. A separate collaborator designs the generator without access to the new algorithm. Freeze generator and policy independently. Draw a 32-byte seed from the OS once both have been pinned. Archive that seed. Inspect results only after raw outcomes are saved and hashed. The challenge is a same-session separation of roles, not an externally blinded study. No use of any previous private crew challenge. Existing examples test for regression only.

Primary endpoints are (1) certified accurate deliveries per feasible request, (2) false certifications, (3) proven infeasible vs unclassified refusals, (4) sign counts, equality cases and overlap. Compare actual candidate words with a separate integer reference. Score true nearest feasibility separately. The fixed policy must never deliver above 10% or classify a feasible request as NO. No additive slack even at zero. Structural or inconclusive cases stay out of successful counts. Report any errors without adjusting the frozen policy.

## Algorithms

1. Frozen v2.8 Atlas using frozen/engine.py and atlas.bin.
2. Frozen v2.8 polynomial using frozen/predicate.py and final.bin.
3. Primary v2.9 at 1,936 fractional bits, with an exact shift by floor(2^160 x) at x given by the fixed lower exponential estimate. Translate the entire degree-12 candidate margin before a directed integer interval evaluation. NO requires a nearest witness. YES requires the full actual-word margin. HOLD is distinct. Fixed 65 Horner multiplications, 25 squares, 5 powers, 64 proposal divisions, 78 translation steps and 24 interval updates. One numerical proposal. No retry.
4. Prespecified ablations compare the same sign engine without translation and with the v2.8 polynomial's original 963-bit lower weights, translated or not. Those alternatives never supplement a primary decision. The 963-bit ablations use the conservative common error 2^32, or zero at T=0.

Same data model as v2.8 p.2. Logical machine ceilings 16,727 bytes bank, 8,192 bytes policy, 24,576 bytes scratch, 2,560-bit signed registers, one BF16 proposal, at most seven final proof tests, 5,158 dense products and 4,522 adds as reference bounds. Charge all wide weight generation, the coordinate midpoint checks and extra comparisons. Use the wide arithmetic budget like the previous polynomial method. No claim about matching Atlas's 12 narrow slots, memory traffic, division widths, CPU/GPU latency or bit complexity. General flat inference remains open.
