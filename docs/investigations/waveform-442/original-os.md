# Original OS waveform: native capture and code status

## Reproduced display

Original S-760 OS 2.24 booted in native MAME with IC15 boot ROM 1.11 and the existing `ROBOFULL.IMG` floppy fixture. The normal UI path was Disk → Load → Sample → Cut & Splice, then W.Graph. The loaded `SINE PING023` sample is reported by the OS as 0.15 s at 44.1 kHz. Input identities are in [original-capture-inputs.json](original-capture-inputs.json).

- [Cut & Splice screenshot](original-cut-splice-mame.png), 640 × 480 native output. Its continuous white waveform occupies approximately x=30–495, y=250–305 (466 × 56 pixels). The lower framed pane has no zoom waveform in this state.
- [W.Graph screenshot](original-wave-graph-mame.png), also 640 × 480. The upper whole-sample graph spans approximately x=30–611, y=124–205 (582 × 82 pixels). The lower framed detail pane spans approximately x=46–592, y=238–365 but is empty because no range was selected. The white outline is contiguous, with no alternating blank columns.

These captures confirm that the original OS draws a substantially wider, solid outline than OS Next's 144 one-pixel columns spaced two pixels apart. The [physical-system photo](../../../screenshots/sample-10.jpeg) independently shows a populated Cut & Splice waveform on a longer sample. The native capture is from emulation, not a physical unit.

## Controlled peak test

The reproducible [fixture builder](make_impulse_fixtures.py) makes two normal OS-loadable floppy images from the preserved Roland `waves760.sdk` template. Both contain 4,096 sample words with single-word impulses at offsets 53, 411, 977, 1501, 2089, 2737, 3359, and 3907; signs alternate. The only PCM difference is amplitude: ±28,000 versus ±1,000. The built image hashes are `410706e10b320c804877db2ba8c57b392b373ee9ffab26de3721651863892e4f` and `e4ac2d2d5723e0830364fdf6642fdc2f7fa804d3a66509427df2b5c7dfa2f29e`. The [loud](original-impulse-inputs.json) and [quiet](original-quiet-impulse-inputs.json) capture identities include these images, the boot ROM, OS image, and MAME executable.

The ±28,000 sample displays **all eight** intended impulses in [Cut & Splice](original-impulse-cut-splice-mame.png) and [W.Graph](original-impulse-wave-graph-mame.png). In W.Graph the impulse columns begin at x=38, 86, 162, 232, 310, 396, 478, and 552. There is an additional terminal spike near x=584, consistent with the fixture's 512-word wrap padding; it is excluded from the eight-position test. With a roughly 582-pixel graph and more than 4,000 source words, ordinary single-point sampling at one word per display column would be very unlikely to retain all eight deliberately offset one-word impulses. The original has a **peak-preserving representation** for this case, consistent with min/max reduction or an equivalent mechanism. This black-box test does not prove the exact reduction code or whether it runs on load or at draw time.

The ±1,000 version displays as a center line with no discernible spikes in [Cut & Splice](original-quiet-cut-splice-mame.png) or [W.Graph](original-quiet-wave-graph-mame.png). The original therefore does **not** normalize every sample to its own peak for these views. The loud W.Graph impulse extends about 28 pixels from the center, broadly consistent with a fixed full-scale-to-height mapping and pixel quantization. The exact integer conversion is not decoded.

To reproduce the controlled images from the project root, run:

```powershell
python -I docs/investigations/waveform-442/make_impulse_fixtures.py
python -I docs/investigations/waveform-442/capture_original.py --floppy temp/work/waveform-442/IMPULSES.IMG --out temp/work/waveform-442/impulse-recheck
python -I docs/investigations/waveform-442/capture_original.py --floppy temp/work/waveform-442/QUIETIMP.IMG --out temp/work/waveform-442/quiet-recheck
```

The same capture helper accepts `--floppy roms/FDD/ROBOFULL.IMG` for the musical sample. A fresh loud-fixture rerun reproduced the same eight impulse columns and terminal wrap spike exactly.

## Firmware evidence and limits

The old subsystem table in `docs/condensed/12-complete-firmware-disassembly-and-subsystems.md` labeled the entire file range `0x05C800–0x0607FF` (coarse page `0x16`) as waveform drawing and claimed 84.7% decoded. The current source layout does **not** support that label: only 5,623 of the range's 16,384 bytes are exported as code (34.3%). Its named routines are `frontier_p166_*`, `transfer_owner`, `scsi_session_service`, and `startup_audio_control` in `firmware_source/os_disk/layout.json`. The table entry has been corrected; this range should not be used as a proven waveform implementation address.

An opt-in native bus observer traced the transition from the Sample menu into Cut & Splice at physical Wave RAM I/O addresses `0x100000–0x10000F`: [original-wave-io-trace.json](original-wave-io-trace.json). It recorded 31 accesses with zero dropped: register setup and status reads, but **no stream of per-column sample-word reads** during that transition. This rules out a visible CPU read loop through those ports during the observed draw. It does not rule out an internal DMA transfer, values prepared during floppy loading, a cache in CPU RAM, or a different memory path. Low-level VDP activity was separately observed at `0x102800–0x1028FF`, but its port-write PCs alone do not identify the higher-level waveform routine.

The exact envelope algorithm remains **unresolved**. The controlled impulses make simple sparse point sampling implausible, but do not distinguish true per-column min/max from a cached or other peak-preserving representation. The fixed rather than per-sample peak scale is observable, although its exact integer formula is not decoded. The mapping from upper overview to lower zoom pane is also not established by this capture; only their visible geometry and the empty unselected lower pane are observed. A bank-qualified trace across floppy loading and display, with waveform table RAM tracked, would locate the implementation. No production firmware was changed.
