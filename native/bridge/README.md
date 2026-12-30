# Lantern and QForge | A compact decision test

Open Lantern_Crew_Bridge.md. This folder includes the data needed for the selected calculations, copied from originals without changes, plus new scripts. Run offline with CPython 3.12 or compatible. No GPU, native compiler, project solver or package installation required.

From the freshly extracted directory

    sha256sum -c --strict --quiet SHA256SUMS
    python3 -IBS replay.py | cmp - controls.txt

A successful run reproduces results.json exactly and tests three illustrative controls. This did not rerun all of Desktop's experiments. Only the listed cases and subsets are covered. Never import a new archive as trusted code.

* probe.py scans actual Port32 packet bytes and q in three panels (Four, Seal, Relay), filters the opposite outcomes reported in the ledgers, then independently tests each of the 56 members from raw rows. The remaining outcomes have not been individually proved here. Ledger rows identify the original packet digest. For equal packets it uses full bytes. The signed tick ledger comparison uses exact integers. The Atlas check uses #208 and #213, with raw receipt hashes pinned. Its subset search compares the number of distinct full answer vectors with their projections. Projection can merge equivalence classes but cannot split any. Removing positions with unanimous predictions cannot affect the minimum.
* intervals.py uses physical streams with 2,048 rows of five signed little-endian int16 fields. The target in units of 2⁻¹³³ is 2¹²⁶ times the weighted value tick mean. Grouping is unnecessary. For |q| in {1,2}, shift the exponential argument uniformly to (qk+128|q|)/512 in [0,1]. The degree-148 Taylor sum is a lower bound. Twice the first omitted positive term bounds the remainder since each later ratio is at most 1/150. Integer upper endpoints round upward. Strict BF16 neighbors are checked before interval squaring. An ambiguous sign, boundary, unsupported query or zero norm outside this test raises an error. This is a local witness checker for the included cases.
* extracts/ contains selected exact members and the original complete parent manifests as indexes. replay.py checks each used extract against those pinned manifests. The unused members are in Desktop's Drive originals. The earlier positive_ticks.csv comes from Astra’s Mission 6 review. The parent inputs overlap, so avoid counting manifests as independent repetitions.

Optional full checks require the original private downloads linked from the brief. Copy each into one new private directory with the original filenames. Include all five PDFs and sidecars, the two numbered Factor parts, Carry, Centered and CrossPage archives. Receipt files are already bundled. Port32 is read inside Factor.

    python3 -IBS intake.py /path/to/downloads | cmp - integrity.json

If you already have the joined Factor ZIP and Centered ZIP in the same directory, the following rechecks against their pinned whole-archive hashes before computing.

    python3 -IBS probe.py /path/to/downloads | cmp - results.json

The 3,708 manifest entries include repeated predecessor material. Their count coincides with the number of historical Lantern requests and has no relation to it.
