# S760IN3: capture with qualified endpoints

The next disk is **S760IN3.IMG**, delivered to K: under a new filename. All14
existing images were hash-checked before and after delivery and preserved.
SHA-256: `e5a05e7f04f3d3b502661b604399614cab56935f3ac7bb4706e1d9322d339212`.
Build identity: `048173554ee11236dce35e722d882620`.

This builds ordinary shared capture calls with the recording bounds qualified
by [BND2](../hardware/capture-bounds2-pass-2026-10-28.md). It records256 stereo
frames per round, saves raw data and guard/cursor/control evidence, and restores
scratch memory. It uses the locally provisioned compatibility board profile;
the distributable authored mixer replacement remains separate work.

Use an external synthesizer or other steady source. No S-760 output connection
or listening-answer dialog is needed.

1. Cold boot S760IN3. At **DISCONNECT BOTH INPUTS**, leave both inputs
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
Independent disassembly covers217 sections/42,418 instructions. The frozen
private package contains306 verified file hashes at
`compiler/dist/s760-input3-20261028/`; raw runs are under
`temp/work/input3-20261028/`.

Physical analog acceptance is pending. This disk qualifies neither all capture
lengths nor simultaneous S-760 playback/recording. The shared endpoint/native
integration has its own [regression record](s760-recording-integration-2026-10-28.md).
