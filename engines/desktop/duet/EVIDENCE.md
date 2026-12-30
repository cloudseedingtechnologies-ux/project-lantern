# What the paired calculation preserves

## Inputs and acceptance

Each original is exactly 2,048 little-endian signed five-short rows. The first field is a scalar key k and the other four form a vector v. Every entry is an integer in [−128,128]. Each q is an integer with 1 ≤ |q| ≤ 16. Group equal keys across every page to obtain the count c_k and signed sum vector v_k. Compute in real units

    w_k = exp(qk/512)
    D = Σ c_k w_k
    N = Σ v_k w_k
    y = N / (128 D).

The reference in units of the smallest BF16 magnitude is Y = 2^126 N/D. D is strictly positive. For the actual decoded output Z the acceptance condition is exactly 100 ‖Y−Z‖² ≤ ‖Y‖². Equality passes, so a zero target needs a zero answer. The reference takes the Euclidean nearest BF16 vector coordinate by coordinate with ties to even and the sign of a strict negative underflow. Strict failure of this nearest vector excludes **all** BF16 choices. HOLD is separate and carries no delivery. An exact all-zero coordinate is recognized from all its signed sums, since exp(q/512) is transcendental for the available nonzero q. Multiply the finite Laurent polynomial by a monomial before applying that fact. The same argument applies after subtracting a rational multiple of each count. A zero signed sum never justifies removing its denominator.

## Paired arithmetic

Use u and v for the Q250 integer weights at opposite keys of one query magnitude. Changing query sign exchanges the weights. For each of the five lanes, let p and n be the two integer coefficients. The two direct contributions are pu+nv and pv+nu. Their sum is (p+n)(u+v), and their difference is (p−n)(u−v). Parity can therefore accumulate the sum and difference, double the central contribution in the sum, and halve the two final combinations exactly. This operation is legal on negative integers as well. Duet instead keeps direct sums and shares the loads. DuetLocal constructs the two signs from the same set of required powers. Choose computes both schedules and retains the cheaper inner product with a direct tie break. All preparation costs count.

For high precision, write L = 2^656 and I = floor(L exp(|q|/512)). Form W₀ = L and Wᵢ₊₁ = floor(Wᵢ I/L). The relevant index is 128+k or 128−k. The common exponential shift cancels in N/D. Start a prefix only when a high value is required. If the opposite sign reaches farther, append terms of that same recurrence. A reversed index view leaves computed values unchanged. Every omitted higher index has coefficient zero in the requested dot. The new methods therefore recover the same integer high sums as a complete walk. The low grid, local schedule, proportional lanes, signed floor division and marked-mode rules are those of Strand. Verify the finite low grid directly. Associativity of rounded products would be an invalid justification.

This is a conditional equivalence to the signed parent with correctly sealed data. A parent refusal can propagate. For integer widths, scratch placement, pair identities and the limits of the independent accounting see [the separate audit](duet_audit/README.md), [power checks](pair_audit/README.md), [the earlier grouping proof](source8/ARGUMENT.md) and [radius and gate argument](source/Demand-argument.md). The compact scratch construction reaches 47,342 bytes. A native compact allocator remains to be implemented.

## Identity, lock and references

Strand 1.0.0 archive SHA-256

    a8a65a50f6218c44c8cc340d0570718f1503cdba703e80bd17e9c2da3a4ecdfb

Duet local study lock, draw file and OS seed, in order

    efa347748a7f1fffeb5dab0202838f8a33b7091845acbcddc84081fa0e93cdc8
    1bffb0f6aba4d16568b85782024c6041f2f67723eba20df9c3e65ef1480cd47a
    ae42dd5857fa5ca97204f59772bb621ecad23aaaee6b11d9599508c52deb301a

See [the protocol](duet8/PROTOCOL.md), duet8/frozen.json and duet8/draw.json. The separately authored generator and all numerical candidates were committed locally before the draw. Its design was withheld from the reader author until commitment. There was no external timestamp or independent machine custody. The data include pairs and correlated addresses. Frequencies have no population interpretation.

From original rows, demand6/oracle/physical.py builds 1,152-bit weight intervals and tests enclosures for every address. For the new panel the separate [challenge referee](duet_panel/README.md) uses a degree-208 rational Taylor bound on shifted exponents, 640 weight bits and 400 further fractional output bits. Exact constant lanes include ties and zeros. All new decisions, nearest words and tie fields had to agree. This extra precision belongs to offline verification. The small kit gives a receiver example.

Records dnew and dscore contain the draw and results. Records dparent, dbasegrid and dbaselocal contain comparison methods. Records dold0 and dold1 partition earlier inputs. Each candidate is checked against the full 15,872-byte original pattern before sharing an online invoice. Each plain client must also return its own matching result, route and words. Reject any discrepant identity or unproved receipt. Among 1,775 distinct raw streams, 1,533 distinct response packets occur, including 109 classes with more than one original. The largest has 96 originals. Even an exact reseal can match the wrong stream unless the receiver binds the separately pinned raw digest, format, method and packet together. See delivery8/binding.py and controls/binding8.json for 25 negative and two positive controls. Digests cannot establish provenance when their only source is the candidate.

## Costs and limits

Reserve 171,665 logical bytes for original input, summary packet, public constants, scratch and descriptors. Demand's numerical meter charges a comparison, add or shift at one, a multiply at two, a floor division at eight and a wide surcharge at two. Multiplication inputs have at most 511 magnitude bits and arithmetic results at most 1,023. The online maximum is 24,576 credits, 15 records, ten attempts and two raw opens. A precomputed query uses one 512-byte record, at most two attempts, no raw or public reads and at most 110 observed credits. A short numerical budget must lead to HOLD without words. New exact-cap and denial tests are in records/dscore. The independent audit reproduced 95 packets and invoices on 19 other streams, with 3,040 exact-cap repeats and 6,080 denials. Independent repricing begins after inherited setup. The common online gate is shared.

Cold credits add one initial construction, all seals and all requested calls. EagerReuse and DuetLocal use a 1,328-byte step image with 1,316 startup credits. Grid methods use 65,072 bytes and 16,616 credits. Total reads include each 20,480-byte original, seal-time public loads, record reads and query-time public loads. They omit writes, fixed image generation, physical cache behavior, Python objects and system traffic. The stress column additionally charges three credits per grouped radix entry, 18,020 for grid initialization planning and four extra per paired public access. At 32 queries Duet still costs 3,044,606 under this convention, against 4,708,107 for EagerReuse. Swift receives a favorable separate estimate and has 81 zero-sign differences on the fresh panel.

For timing, controls/dtime.out preserves 15 warm serial trials with rotated method order on logical CPU 2 in Codex Cloud, Debian 13, CPython 3.12.14. The exposed CPU was Intel Xeon Platinum 8573C. Other activity included retrospective checks. Process medians include preparation and the requested prefix, with public initialization measured separately. Grid and step setup medians were approximately 0.946 and 0.025 ms. Clock calls and Python bookkeeping are present. Clocks are observations of this implementation on these synthetic rows. Native throughput, accelerator speed, energy use and model accuracy remain unmeasured.

## Negative and exploratory evidence

The paired load and shared prefix saved 149,696 and 79,437 credits versus Solo on the new panel. Solo used 28 walks and 5,958 steps. Duet used 16 walks and 3,813 steps. Duet's seal still lost to EagerReuse on duet02, duet04 and duet06. Choose saved 162,768 inside the dots but only 86,064 after all planning. It beat Duet on 16 streams, tied on four and cost more on 28. Six apparent dot wins reversed when the whole seal was counted.

After the draw, an early zero precheck added work on 1,685 streams. Retain it as a failed general policy in controls/early.json. An alternative, delivery8/fused.py, reuses existing zero tests before constructing other schedules and treats an identically zero lane as already proportional. On active streams it removes 5J operations per such lane at J occupied keys. The fully masked branch costs 31,002 + 4J. The separate calculation checked every packet and setup change. It saved 1,059,695 credits over 1,775 Duet seals with 908 wins, 867 ties and no price increases against Duet. It still lost to EagerReuse on 128, including one in the new 48. The changes need independent fresh testing and timing. Keep them outside the frozen comparison.

The history directory preserves early meter compilation failures, the first report join with a size and identity field collision and the demo before an import was added. These are historical attachments. Run only the top-level replay. The scope excludes real model qualification, accelerators and other runs.
