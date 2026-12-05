# Physical combined diagnostic qualification

The returned `S760INT1.IMG` passes all eleven bounded cases in one journal run
on the user's S-760. Task **25.4.1** is complete. The
[physical evidence record](../condensed/validation/s760-integrated-physical-pass-2026-10-26.json)
retains every raw journal payload, independent checks and native comparison.
The [procedure and native qualification](../testing/s760-integrated-diagnostic-2026-10-26.md)
define the delivered candidate. Full tasks 25.1.4, 25.1.5 and 25.4, and parent 25,
remain open for the remaining subsystem matrix.

## Results

| Cases | Physical result |
| --- | --- |
| 130–134: core | All 153 words match separate host calculations: mixed assembly/C/C++, arithmetic, owned CPU RAM and guards/restoration, bounded C++ runtime behavior and nested bank calls |
| 140–142: IRQ/timers | All 80 words satisfy the declared checks: nested IRQ state canaries, one-shot counts/service/pending state and masked/deferred delivery |
| 1: GB-6 | All four signed movement checks and both button press/release checks pass; operator confirms controls matched |
| 2: LCD/CRT | Operator explicitly records Pass for “BOTH SCREENS CLEAR”; no photograph accompanies this return |
| 3: MIDI | Equipment confirmation is Pass; received bytes are exactly `90 3C 40 80 3C 00`, with no extra byte during the final bounded read |

Run 1 contains exactly 22 consecutive start/completion records, one attempt per
case, with no failures, retries, skips or incomplete cases. Each core/IRQ case
restores the eight recorded selectors:
`0000 0010 0090 0000 0000 0010 0020 0400`.

A separate parser, without compiler or decoder imports, verifies geometry,
descriptor, build/program identity, record pairing, CRCs, padding, payload
sizes, raw values, selector restoration and timing arithmetic/bounds. It agrees
with the standard decoder. Thirteen in-memory fault controls reject corrupted
records, CRC-valid false core/IRQ results, selector changes, inconsistent
timestamps, early masked delivery, missing pointer movement, incorrect MIDI,
an unconfirmed display result, wrong build/attempt identities, an out-of-journal
write and a missing completion. The preserved return is never modified.

Only sectors **2053–2074** change: **1,200 bytes** in total. Every byte outside
those used log sectors matches the pristine delivery, including program,
descriptor, unused journal and scratch. All 200 files in the frozen package
still match its checksum manifest.

## Timing comparison

These intervals are raw Timer1 ticks including setup, dispatch and measurement
overhead. References are the exact combined-image native runs, not the older
standalone IRQ disk.

| Measurement | Physical | Native stock ROM | Native GB-6 ROM | Declared range |
| --- | ---: | ---: | ---: | --- |
| 8,000-tick arm | 8,564 | 8,453 | 8,453 | 8,000–28,000 |
| 16,000-tick arm | 16,566 | 16,463 | 16,463 | 16,000–36,000 |
| 24,000-tick arm | 24,599 | 24,459 | 24,452 | 24,000–44,000 |
| Masked 16,000-tick wait and delivery | 16,944 | 16,762 | 16,761 | 16,000–40,000 |

All non-timestamp words, selector snapshots and interactive records match both
native references. The saved one-shot timestamp pairs independently yield their
elapsed values modulo 65,536. Physical elapsed values exceed the GB-6 reference
by 111/103/147/183 ticks; every difference and absolute timestamp is retained.
These satisfy the original bounds and do not establish cycle parity, calibrated
frequency or IRQ latency. No new correctness defect was found.

## Provenance and scope

- Fresh image SHA256: `a9a718f06abdce187a0b005a47cb5e00dd2bc9cf5e359a4ba1d1e10eb9f527e3`
- Returned image SHA256: `416ba2b175a1a7f91e85f8ecfd90624ac83b1a29dad67ca480b4a5bf024bda26`
- Build ID: `72fbb370d8d6e9b656e4ee354b3f0943`
- Immutable program SHA256: `02f977a8e102ad8de52722a8ab8c7331272f187533f7d97bdc4532e28dc5206d`

The user supplied `K:/S760INT1.IMG`. Source hashes before and after preservation
match the saved copy. Configuration follows the existing session: physical
S-760, GB-6-selectable patched IC15, Gotek and S-video through an HDMI converter.
The ROM chip was not independently read. Display readability is a persisted
operator observation; this return adds no photographed startup or pixel evidence.

This is one completed combined run. Two-boot persistence was qualified separately
with S760SAVE; this return does not repeat that experiment. Physical evidence
here is saved measurements and operator answers, not the detailed PC/frame/SP
observation available in native qualification. The nested IRQ3 stimulus is an
authored software assertion; timer cases use the public HSO one-shot API.

Full panel/encoder, floppy scratch, SCSI, wave capacity/aliasing/DMA, audio,
sampling, other configurations and cross-subsystem concurrency remain pending.
Separate CRT pattern/performance and wave-overlay probes are not included in
this disk. No compiler, runtime, BSP or emulator change was required, and the
global optimization default is unchanged.
