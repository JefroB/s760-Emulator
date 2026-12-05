# IC15 CRT protocol and authored test candidate

This bounded comparison addresses BUG-264's physical missing rectangle and the
request to draw real CRT dialogs before continuing the language/CPU matrix.
The original v1.11 ROM remains unchanged, SHA256
ef3b095445bbc1213e1b7ab38dc32a12dc2a0cb6aee3a7b845ff648c1941efc6.
Banked MMIO is logicalE800..E81F with operand selector3=0400.

| Original anchors | Observed semantics / authored treatment |
| --- | --- |
| 36F5..371B | ROM foreground0800, background0C00 and readiness before command08. |
| 372E..3754 | Bit1-set readiness; live high/low address polling until font upload reaches0800. Candidate preserves inherited glyph words0000..07FF. |
| 3784..37D2 | Paired graphics words, second high byteFF; stream ends4A80. Candidate's baseline graphics owns0C00..4A7F only. |
| 3824..384A | Ready, command08, address high then low, attribute/data high then low. Candidate follows this order with timer and poll bounds. |
| 37EA..380A | Final F8/FC display control depends on boot work4D2B/4CB5. The authored read-only assembly helper maps data1=03F0 temporarily, reads preserved work RAM, restores selector/flags and computes the same normal value. |

The boot work RAM is beyond the loader's physical0..FBFFF payload. The helper
reads physicalFCD2B/FCCB5; it does not assume write-only mode readback. Native
inherited controlFC agrees with the computedFC and experimental7E/restoreFC bus
writes. F8 remains statically anchored but was not exercised by these profiles.

The failed earlier assembly box cleared the font, used unpaced transfers and a
zero fourth graphics byte; this candidate retains the font, observes readiness
and usesFF. These differences do not prove which caused the physical mismatch.
The local adapter is not promoted to the general BSP until hardware qualification.

The [Ricoh1988 data book](https://archive.decromancer.ca/bitsavers.org/components/ricoh/1988_Ricoh_Electronic_Devices_Data_Book.pdf),
pp6-43..6-47 (PDF290..294), identifies RF5C16A, distinguishes320/640 graphics
modes, gives MODE/AH fields, R/G/B/light-dark planes and a low-byte background-base
latch. The legacy RFSC16A spelling and fourth-byte mask hypothesis should not be
treated as verified chip identification/semantics. MODE01/AH10 is an experimental
encoding inference, with a bounded physical pattern result now recorded separately. The candidate
preserves the normal master/slave/retrace bits and returns to the anchored mode.
The native renderer lacks this mode/light-dark behavior (BUG-269); native frame
scaling is not evidence of greater physical resolution.

The published candidate is `compiler/dist/s760-crt-patterns-20261025/S760CRT.IMG`,
SHA256d9aed65342324b64c19a898875a00662cce07e4866bf14266da7dda3bbdb7aec.
It logs four baseline CRT observations plus a separately opt-in640x200 experiment,
mirrors confirmation dialogs to CRT/LCD and retains an LCD recovery path.
The user reports S-video through a converter to HDMI; captures must distinguish
controller output from that path's displayed sharpness. No clock/sync wiring or
emulator behavior is changed by this work.

[Durable qualification](../../condensed/validation/s760-crt-patterns-native-2026-10-25.json)
records byte-anchor span hashes, original ROM identity, source/tool identities,
exact generated image, stock/patched/opt-out runs and three negative controls.
Original instruction listings, source PDF and raw VRAM are private scratch.
Physical text/colour/geometry, mirrored dialogs and the bounded higher-mode evaluation passed tasks25.2.5/.6; see [physical evidence](../../hardware/crt-physical-qualification-2026-10-25.md). The finest higher-mode detail was attenuated through the reported S-video/HDMI path; no lossless640-dot end-to-end sharpness claim follows.

The local adapter now uses bounded batched transfers with readiness before every word, state restoration and independent verification. [Native throughput qualification](../../testing/s760-crt-performance-2026-10-25.md) and the S760FPS disk measure raw Timer1 upload/readback times. Actual hardware performance remains task25.2.7. This is not complete VDP semantic decoding or overall hardware completion.
