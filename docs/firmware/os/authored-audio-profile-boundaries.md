# Audio resource boundaries for the authored SDK profile

> Historical resource audit (2026-10-29). Its private-baseline counts and
> original-resource observations remain provenance, not the current SDK setup.
> The proposed authored replacement was subsequently implemented and physically
> qualified by [AUT3](../../hardware/authored-shared-physical-2026-10-31.md), then
> promoted into the installed default. Use the [current authoring baseline](../../project/toolchain-authoring-baseline.md)
> for task 27; the “next implementation step” below records the earlier state.

Reviewed2026-10-29 for task25.3.5.6. The supported private baseline is2398
initialization transactions and76 per-note transactions. This audit separates
bus/configuration work from resource uploads; it does not implement an authored
mixer, decode its instruction set, or promote native/model behavior to hardware.

| Stage | Observed transactions | Evidence and remaining scope |
|---|---:|---|
| TVF aperture |681| Includes selection/reset of32 software slots. This loop count does not establish physical polyphony. |
| Output aperture |51| Initialization including24 channel mask accesses; register semantics remain bounded to known traces. |
| Mixer aperture |1666|554 low/high/selector commits plus four control writes. |

The mixer stage contains a128-entry zero-clear at selectors0400..047F,
a200-entry32-bit resource at0000..00C7, and a200-entry16-bit resource at
0200..02C7. There are25 later commits plus an initial zero commit. Seven live
per-note reads atDC02 must remain live read/modify/write operations.

Independently decoded original helpers0166:9D14 and9D3D load from logical8008
and8328 respectively. Whole-resource byte matching identifies each exactly once
in the pinned OS2.24 image: file offsets0AE008 and0AE328, corresponding to
data page02A6. These are800 and400 resource bytes respectively.
The independent startup9C1E contract also establishes the caller data selector
02A6. Matching bytes alone did not prove that propagation; neither check
establishes what individual mixer words mean. No original resource words
are exported by this audit; the compact record retains widths/counts/hashes.

The original helper9CF3 clears128 entries with zero stores and settling;
9D14 loads200 paired low/high words and9D3D loads200 low words with zero high
words. Identifying fixed loops is not sufficient to turn the uploaded data into
a project-authored replacement. The next implementation step must establish
actual word fields/execution/routing dependencies, design an independently
authored supported stereo profile, and qualify ordinary C/C++ callers on the
actual hardware. Repackaging the same original tables is not completion.

The current MAME tree's JD-800 machine contains a commented mixer device
configuration; the S-760 native monitor does not establish an independently
implemented execution specification for this mixer resource. The primary
[Roland SP-700 service notes](https://www.synfo.nl/servicemanuals/Roland/ROLAND_SP-700_SERVICE_NOTES.pdf)
identify the same TC24SC220AF-007 suffix and describe mixing/assignment/EQ to
PCM output. That comparison supports component function, not register/program
identity or decoded instruction fields. The targeted public search found no
usable programming manual; this is not proof that none exists.

Reproduce with compiler.s760_audio_profile_contract.analyze/locate_resources
against the identified private baseline and original OS. Nine tests validate
stage/selector/width/order/read contracts and full source matching, including
seven malformed-baseline controls and changed-ROM rejection. No firmware,
resource tables or emulator behavior changed in this boundary audit.
[Compact identities](../../condensed/validation/s760-audio-resource-boundaries-2026-10-29.json).

The [IC30 contract](ic30-mixer-contract.md) records subsequent CPU/MIDI/UI
semantics and keeps the remaining silicon execution/arithmetic gates explicit.
