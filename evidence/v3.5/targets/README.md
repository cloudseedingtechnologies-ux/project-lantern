# Which v3.4 successes are protected?

Run `python3 -IBS replay.py` from this directory. The protected offer table has SHA-256 `dc2b31191b915b859ea34c38ebadf658e9824bb5303cfa9f562e7d198818f87e`. It comes entirely from the frozen v3.4 cohort and arrival schedules. It uses no v3.5 candidate data. The target table, deadlines and success flags belong only to the scorer.

## Membership

| Original trace | Flat | Mixed | Both | Either | Push union | All 48 | YES ceiling | Beyond all 48 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Regular | 3,036 | 3,036 | 3,036 | 3,036 | 3,036 | 3,036 | 3,036 | 0 |
| Fast | 1,567 | 2,054 | 1,073 | 2,548 | 3,036 | 3,036 | 3,036 | 0 |
| Flood | 833 | 1,094 | 318 | 1,609 | 2,547 | 2,600 | 3,036 | 436 |
| Hot | 2,651 | 3,027 | 2,623 | 3,055 | 3,062 | 3,062 | 3,062 | 0 |

Each count refers to YES answers at original offer time plus at most 2,048 virtual microseconds. Each trace contains 3,072 offers. The hot trace repeats addresses. The schedules reuse an underlying grid, so aggregate counts across traces describe opportunities for service. The first three traces permute the same 3,036 feasible addresses. The all-policy union is a retrospective set of protected identities. No single baseline policy is assumed to have served that union. Statistical independence across traces is not assumed.

The v3.4 fast comparison lost 494 flat identities while gaining 981 others. To recover every flat and mixed YES, a reader must serve at least the exact 2,548-key union. There are 488 remaining feasible fast offers outside that pair. Each was already served by some other original policy. Flood contains the only 436 feasible offers outside all 48 policy variants. Six more flood offers outside that union are IMPOSSIBLE. They cannot supply YES credit.

## Audit

The verifier reads the exact parent draw, its source lock, signed words, compressed frames, layout lengths and bridge receipts from the packaged parent. It checks each input binding, every paired source pin and all 96 archived mixed frames. Frame validation shares the archived codec. The word packing, address generation, scheduling, cache simulation, service charges and binary receipt serialization are independently implemented. All 192 original v3.4 bridge ledgers match exactly, including the 96 paced schedules. The separate retrospective fast-only repricing study cannot enlarge the full fast union.

For every request retain (trace, index, original time, address), with the original release fixed. The stream is the integer quotient of address by 32. The remainder indexes signed queries −16 through −1, then 1 through 16. sources.csv binds stream IDs to the original raw digest, packet digest, method tag and frame pin. targets.csv stores the signed four-lane Word60 result as an unsigned decimal integer. Label IMPOSSIBLE carries diagnostic words only. The flat and mixed bits use the original push, latest-safe, reuse policy with W=64, using the respective flat and unrestricted formats. Each success bit includes correct exclusions as well as deliveries. Count it as an answer only when verdict=YES. The push union has 24 variants. The full union adds 24 paced variants, credited only when completed by the unshifted deadline. A decline or delayed result cannot substitute for an old successful answer. A different signed word or verdict is a disagreement, even if pooled counts match. The replay checks that exact v3.4 decisions remain bound to request identity. The underlying numerical proof is handled separately by the parent paired replay.
