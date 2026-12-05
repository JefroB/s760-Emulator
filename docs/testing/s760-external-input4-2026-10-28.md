# S760IN4: repeated-capture initialization candidate

The next disk is **S760IN4.IMG**, delivered to K: under a new filename. All15
existing images were hash-checked before and after delivery and preserved.
SHA-256: `015c069422d2286185d59ef92656c662706aba8a594abdfba02acbab05ba496b`.
Build identity: `6ff6d00a91c8c860193b24f8392ecd50`.

Capture cleanup now invalidates the wave-engine and board-profile caches.
The next use reacquires hardware state, including the complete board profile
on every recording round, while the journal stays open. This restores the
initialization lifetime of the earlier working capture test. BUG-293 is now FIXED after the bounded physical quiet/L-only/R-only pass.

This builds ordinary shared capture calls with the recording bounds qualified
by [BND2](../hardware/capture-bounds2-pass-2026-10-28.md). It records256 stereo
frames per round, saves raw data and guard/cursor/control evidence, and restores
scratch memory. It uses the locally provisioned compatibility board profile;
the distributable authored mixer replacement remains separate work.

Use an external synthesizer or other steady source. No S-760 output connection
or listening-answer dialog is needed.

1. Cold boot S760IN4. At **DISCONNECT BOTH INPUTS**, leave both inputs
   disconnected and press/release F1. This is the quiet baseline.
2. At **SYNTH OUTPUT TO INPUT L**, connect one source output to input1/L only.
   Hold a steady note and press/release F1 while holding it.
3. At **SYNTH OUTPUT TO INPUT R**, move that same cable to input2/R, leaving
   input1/L disconnected. Hold the note and press/release F1.
4. After **INPUT TEST LOG SAVED**, wait for Gotek activity to stop, power off
   and return the same image. Preserve it and photograph the codes if saving
   is unconfirmed.

Use moderate source volume and adjust the sampler's record level to avoid
clipping. The source need not produce the exact test sine waveform. Independent
analysis requires active span>=256, active AC RMS>=max(16,10 times baseline),
inactive RMS<=max(16,active RMS/10), no clipping/markers, intact guards and
restoration. Quiet spans must remain<=256. A held note during the quiet round
invalidates that baseline; it is not waived as a pass.

Fast startup reads only the descriptor and first blank journal sector on a
fresh disk. It does not rescan the empty journal before every round. Fresh
prompt read counts remain2,27,52; the complete three-round run uses77 reads.
The PC extractor still validates the whole journal.

Six native workflows pass: panel and GB-6 normal input, swapped-channel and
silent-source rejection, cancellation and protected media. Twelve per-round
bus/board audits pass; three omitted board prerequisites are rejected. All
three memory snapshots restore exactly and capture produces no speaker audio.
Independent disassembly covers217 sections/42,422 instructions. The frozen
private package contains307 verified file hashes at
`compiler/dist/s760-input4-20261028/`; raw runs are under
`temp/work/input4-20261028/`.

Bounded analog acceptance passed. This disk qualifies neither all capture
lengths nor simultaneous S-760 playback/recording. The shared endpoint/native
integration has its own [regression record](s760-recording-integration-2026-10-28.md).

Physical return passes the declared bounded quiet/L-only/R-only capture checks.
BUG-293 is fixed; see [physical evidence](../hardware/external-input4-pass-2026-10-28.md).
The earlier pending statements describe the candidate at delivery.
