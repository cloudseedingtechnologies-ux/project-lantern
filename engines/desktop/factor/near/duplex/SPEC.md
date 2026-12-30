# Fixed address and sign-partition comparators

These are new tests of the scalar contract. Follow near/refill/SPEC.md for the raw data, ROM (unchanged 69,649 bytes), arithmetic, inclusive 10% and verification conditions. A correct seal and authenticated physical input are preconditions. Treat all earlier observations including newfour as development for these additions.

Both readers use identical Q250 mark flags for the 32 possible queries. The mark criterion uses the largest absolute active pre-rounded component in least BF16 units, in [1/4,16). The zero mask is common to the stream, bit i set iff all keywise sums in lane i vanish. Every masked field is zero. Exactly one vote using the original arithmetic at query. No advance proposal, computed accept decision or hidden future query information at seal.

Every marked address uses exactly the Q656 ratio centered at fraction 498 with active radius 2 from the Refill specification. The ordered weight for address q at key k is W(abs(q),128+sign(q)k). Generate W(m,0)=2^656 and W(m,t+1)=floor(W(m,t) A_m / 2^656) with the 83-byte step A_m. Same recurrence for both signs. Sharing a single 257-entry table just for the current marked magnitude replaces separate cold walks. Width-safe split products, limb accumulation and signed division remain required. The marked center fits 63 signed bytes since the absolute normalized mean is below 17 in least BF16 units. The first, last and all occupied keys count. Position of an empty key never changes the definition.

## Duplex498

Record p=abs(q), starting from one. Each of the first 16 records has two 256-byte slots. Negative first, positive second. Slot data are one zero-mask byte and one mark byte (exactly zero or one), then four signed 63-byte little-endian centers and two zero pad bytes. Marked fields as above. Ordinary fields use the Q250 ratio in least BF16 units, scaled by 2^102 and floored mathematically, the Shelf32 center at F102. Active radius two. Remaining records completely zero. A query accesses exactly one record. Page and field selection is structural.

## Sign498

Root record 1 for negative, 2 for positive. Each has a 4-byte header, then all ordinary fields for the sign, then the first marked address of that sign if present. Order within each class is by increasing absolute query. Header byte 0 is the zero mask, byte 1 is the total number of overflow records used by the negative sign (same in both roots). Bytes 2..3 form the little-endian flags for the sign with bit abs(q)-1 denoting a mark. Ordinary groups use the Port32 per-active-lane 18-bit codes packed little-endian with unused bits zero, stride ceil(18a/8), no extra bitmaps. Zero active lanes use zero bytes. Marked groups use four signed 63-byte little-endian centers even when some lanes are masked.

Pack the remaining marked groups in increasing magnitude order, two per 512-byte record, with start offsets 0 and 252. First the negative overflow run from page 3, then the positive overflow run starting on a fresh page. Order guaranteed by header. Unassigned bytes everywhere must be zero. At most 18 used records including the two roots. Each root needs at most 4+15·9+252=391 bytes when a mark is present, or 148 with none. A query always reads its sign root first and reads one extra record iff it is marked with a smaller magnitude already marked under the same sign. Compare actual addresses and bytes. Each query can choose its root directly from q as a structural index.

## Checks

Count one ordinary Port32 unpack where applicable, no numerical unpack for fixed-format centers, one gate and a negative check only if needed. Charge the original corrected tariff, preserve all prior attempts of comparator methods. Both new methods have one gate, no raw openings or query ROM accesses. Validate whole packet shape, every mark and coordinate, numerical containment and all actual debits. Earlier ordinary and marked witnesses belong to development. Check for losses even where the two new proposals are numerically distinct from each other or from past methods. No claim of general flat inference or real performance.
