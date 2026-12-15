# Feature specification: OS Next waveform parity

**Feature:** waveform-parity  
**Date:** 2026-12-10  
**Status:** Implemented in native MAME; physical hardware acceptance pending  
**Related:** BUG-325, task #446, investigation `docs/investigations/waveform-442/original-os.md`

## User outcomes

1. When a user loads a sample and opens SAMPLE P1, the CRT shows a continuous waveform that preserves isolated peaks across the sample duration.
2. The graphical LCD presents the same sample envelope at its 144-column width without losing peaks in horizontal reduction.
3. Loading, selecting, recording, and editing samples remain responsive to MIDI and respect the Wave RAM and CPU RAM bounds.

## Requirements and acceptance

- **FR-001:** For Roland, Akai, and WAV sample loads, OS Next shall build a 288-column min/max envelope from every PCM word already passing through the CPU. An eight-impulse 4,096-word fixture shall retain all eight extrema in their expected columns after loading.
- **FR-002:** The cached envelope shall remain bound to its loaded sample across selection and deletion. Invalid or stale cache data shall never be used after destructive PCM or viewport edits.
- **FR-003:** CRT shall draw 288 adjacent columns in its 288-pixel interior, with no alternating blank columns. LCD shall combine adjacent pairs into 144 columns using min of minima and max of maxima.
- **FR-004:** Both displays shall map signed 8-bit peak values to their available heights once, with fixed full-scale amplitude akin to original OS; no automatic sample-peak normalization. ±28,000 impulse shall be visible and ±1,000 may remain near the center line.
- **FR-005:** A sample without an exact cache (recording, changed PCM, or cache failure) shall display a bounded representative fallback rather than a blank waveform. The fallback shall read no more than 16 words per 144 time bins, in IRQ-safe bursts, spread across each bin. It shall leave the cache marked inexact.
- **FR-006:** Per-sample cache shall live outside user PCM and audition ranges; no sample bytes or original firmware image shall change. CPU static growth and Wave RAM layout shall pass the OS build.
- **FR-007:** Display drawing shall consume existing envelope data only; screen redraws shall not trigger Wave RAM rescans. Transfer errors shall invalidate the attempted waveform and preserve normal error reporting.

## Evidence gates

- **SC-001:** Pure host tests prove bin boundaries, eight one-word impulses, positive/negative extrema, short samples, 32 MB boundary, and cache invalidation.
- **SC-002:** OS Next builds with bank/layout checks and no new missing symbols or RAM overflow.
- **SC-003:** Native MAME capture of OS Next loading a controlled impulse sample shows all eight spikes on CRT without alternating gaps; the graphical LCD render passes its pixel check.
- **SC-004:** Native MIDI/transfer observer shows individual waveform transfer IRQ-off windows remain below one 320 µs MIDI byte time. If this cannot be measured, record it as an outstanding physical/native qualification, not as passed.
- **SC-005:** On one physical S-760, load the controlled impulse fixture in original OS 2.24 and the verified OS Next image. Capture the CRT waveform in both and the OS Next graphical LCD; confirm the eight intended peaks and continuous columns. Exercise MIDI input during the OS Next load and record any missed events. Record the firmware and fixture hashes, media path, and timing method; do not infer physical IRQ masking duration from the MAME trace.

## Scope and assumptions

The original firmware's precise min/max routine is unknown; this feature matches the observed peak-preserving appearance rather than claiming bit-exact firmware equivalence. Loaded samples may be long, so a full Wave RAM rescan on page entry is excluded. Exact envelopes for recordings and destructive edits require a later incremental rebuild path; this change provides the bounded fallback immediately. The sample display remains one overview card; it does not add the original OS's second zoom pane.

The [2026-12-12 acceptance record](../../docs/investigations/waveform-442/os-next-acceptance.md) verifies the native visual outcome, all active Wave RAM transfer windows below 320 microseconds in MAME, and a zero-drop 40-message MIDI burst during loading. The final image also passed two physical 40/40 MIDI bursts during CD2 sample loads and an impulse recording into Wave RAM. SC-005 remains open because the controlled impulse fixture is not mounted on the physical unit and no physical CRT/LCD capture has been made. A separate saturated 80-message receiver overflow reproduces while idle in MAME and is tracked as BUG-335.
