# Scope of the CrossPage Desktop study

This is the desktop cross-page research branch v2.4.0-rc1 based on the Evidence Engine v2.3 exercises. The seven-bin series has independent numbering. Every substantive score concerns synthetic inputs on a Cloud CPU.

## Numerical task

A stream contains 2,048 rows with a scalar key or a pair of keys and four signed integer value ticks. Every tick lies in [−128, 128]. The query is an integer with 1 ≤ |q| ≤ 16 or a pair with 1 ≤ |a|+|b| ≤ 16. Let t be its dot product with the key. Let D = Σ exp(t/512), N = Σ v exp(t/512) and y = N/(128 D). The actual delivered vector z is four finite BF16 words. The acceptance test is exactly 100 ||y−z||² ≤ ||y||². Equality belongs on the passing side. A true zero only accepts zero. The zero signs can differ even when the represented values agree.

We count a YES only when a delivery and a checked enclosure support it. IMPOSSIBLE means that no admissible BF16 vector passes. HOLD provides no delivery and leaves feasibility undecided by that reader. Verified eligibility of a record assumes the correct sealed bytes and matching public tables. A numerical HOLD, a denied operation, an invalid bound, an inaccurate proposal, an untrusted packet and an impossible target describe different events.

## Observations to reproduce

1. Across the fixed 768-call scalar draw, MixU certifies 756 deliveries and proves 12 infeasibilities. Relative to S31 this gains 12 deliveries with zero losses and 45 changed vectors. E31 preserves the 744 earlier successful vectors exactly and achieves the same counts. Both fit the original online limits. Separate preparation and host measurements are disclosed.
2. The four-stream Band evaluation gives 2,052 deliveries and 124 exclusions. All 248 previously unresolved cases are decided. The represented problem has 544 permitted queries per planar stream. Precomputing aggregates is a genuine restriction.
3. Two legal streams yield identical Band packets at every byte. At (1,0) their optimal errors lie on opposite sides of 0.1. A deterministic reader using only that packet, the same public information and q cannot both decide correctly and always provide a final verdict on this pair. The same reasoning applies to a zero-error randomized reader with mandatory decisions. The claim concerns this encoding and information, including the absence of any differentiating side channel.
4. A bounded exception list resolves this example and its one- through four-row variants. The constructed fifth-row pair still collides and the new reader holds on both. The separately drawn six-stream experiment adds one YES and one IMPOSSIBLE over Band with zero losses. These are finite case results.

The code and explanatory notes give conditional proofs of some arithmetic bounds. Neither the numerical implementation nor its correspondence to this statement received formal kernel certification. No claim of general flat inference, universal completeness, independently witnessed discovery, hardware acceleration, effective physical peak allocation, LLM head accuracy or deployment readiness is made. Real V72 stays on HOLD. Archived 407 remains quarantined. #426 remains paused.
