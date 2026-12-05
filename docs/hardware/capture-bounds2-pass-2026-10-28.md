# Original-OS recording endpoints: bounded hardware pass

S760BND2 returns24 complete, correctly paired records. The candidate records
all256 words per channel with error0, no retained5AA5 markers, no changed guard
words in the704-word witness, and complete restoration of the original region.
The summary's bad flag is0 and owned board snapshots restore. Both input
channels were disconnected; this qualifies bounds and completion for this
configuration, not analog waveform content or simultaneous playback.

The isolated candidate changes only recording's two upper endpoints to the
identified original OS convention: parameter5/6=`(start+N-1)<<8`, parameter0/1=
`start+N-2`. The previous candidate wrote one word beyond both256-word buffers.
This corrected candidate writes neither adjacent guard and replaces every word
of both requested buffers. That establishes a qualified256-word endpoint shape;
it does not separately identify every register's silicon semantics or validate
all lengths/addresses.

Only journal sectors2053–2076 change. All219 frozen hashes and nine deliberate
corruptions verify independently, including a modified automatic verdict and
CRC-repaired raw/guard/chunk data. Returned SHA-256:
`c6c8caf807449e517163728111bf8cfd8e030e36db356d90b7326904fba6cb91`.
Reproduce:
`python docs/firmware/os/observers/audit-capture-bounds2-return.py`.
Compact evidence: `docs/condensed/validation/s760-capture-bounds2-return-2026-10-28.json`.
Raw preservation: `temp/work/capture-bounds2-return-20261028/`.

Task25.4.3.7 closes this bounded physical gate. Task25.3.5.5 and BUG-287/288
remain open: integrate the qualified endpoints into shared SDK calls, reconcile
the native ADC's obsolete stop rule without fabricating a pass, and run required
regressions. The native result255/error7 on this same image is a demonstrated
model discrepancy. Analog known-content/channel acceptance and duplex remain
separate. The default production BSP was intentionally unchanged during the
candidate test and is not yet fixed by this hardware pass alone.
