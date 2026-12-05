# Corrected recording candidate S760AUD2 — 2026-10-27

This candidate implements task 25.3.5.5 after S760AUD1 returned unchanged capture
markers. Recording setup, clock latching, parameter boundaries and position
reads now follow the [original OS contract](../firmware/os/original-recording-contract.md).
These corrections live in the shared BSP and apply to ordinary SDK callers.
Physical audio acceptance 25.4.3 and BUG-287 remain open until the returned PCM
establishes a successful analog loopback. BUG-288's model fidelity remains open.

## Run on the sampler

1. Keep the existing GB-6 + CRT, 32 MB sample RAM and Gotek setup. Connect
   **output 1 → sampling input 1/L** and **output 2 → sampling input 2/R**. Check
   the patchbay routing if necessary. Outputs 3/4 are the second stereo pair;
   this test uses 1/2. MIDI and SCSI connections are not required.
2. Set REC LEVEL near its midpoint and output volume low. Select the fresh,
   writable **S760AUD2.IMG** and cold boot. The title is **S760 AUD2 LOOP TEST**.
3. Press and release F1 or GB-6 button 1. F2/button 2 cancels before writes.
   Journal preparation can take several minutes. Keep the same image selected.
4. The test plays two quiet tones and records 256 stereo frames (about 5.8 ms).
   It checks the capture, stops both directions, restores its sample-RAM
   scratch area, and saves all raw capture words even when the signal fails.
5. Photograph the final CRT/LCD. A candidate pass displays
   **AUDIO MEASURED LOG SAVED**, `ERR FRAMES 0000 0100`,
   `BAD RESTORE 0000 0001`. The host still needs to check the raw PCM.
   Return failures too; distinguish unchanged `5AA5` markers from recorded zero.
6. Wait for Gotek activity to stop, power off, and return the used image on K:.
   Preserve the pristine package separately. The old S760AUD1 image/results
   remain historical evidence and are not overwritten by this delivery.

## Shared driver corrections

- Capture/duplex select recording controls `C004=3`, `C01C=E008`, `C01E=0070`.
  Solo playback/capture now also inherit lazy engine initialization and clock
  ownership. The 44.1 kHz selection and its restoration pulse PORT2 bit 6 low/high
  with the original bounded delay, preserving unrelated port bits.
- Selector/parameter and selector/position operations remain mapped and IRQ
  protected for their entire transaction, with the original two-NOP spacing.
  Word MMIO writes use single word stores. Recording uses the preceding word
  for its lower parameter boundary; starts at word 0 are explicitly rejected.
- Live position polling reads the selector, then low/high, and removes the
  mode bits using the original shift conversion. It no longer relies on the
  emulator-specific write-selector/high-low-high sequence.
- Stop/wait/reset/close disable both halves, clear recording/monitor controls,
  restore the SDK's generic wave profile and restore the prior clock selection.
  Wave scratch allocation and content restoration remain the caller's job.

The bounded buffer convention is `B=start+frames`: parameters 5/6 hold `B<<8`,
parameters 0/1 hold `B-1`, and recording parameters 3/4 hold `(start-1)<<8`.
This follows the original descriptor relations; it still needs physical
validation for this short independently allocated buffer. Playback owns 5/21,
recording 4/20. All four intervals must be disjoint.

## Verification and limits

The [qualification record](../condensed/validation/s760-audio2-native-2026-10-27.json)
retains exact image/build identities, test reports, bus observations, independently
decoded helper instructions and native PCM checks. Seven workflows use the exact
delivery image: stock/panel, GB-6, swapped channels, silence, wrong frequency,
cancellation and write protection. Timeout uses a separately compiled short
deadline. Restoration and overlapping-slot faults remain separate variants.

Five additional driver faults omit the recording enable, omit the recording
profile, write the polling selector, use the wrong lower boundary, or omit the
clock latch. Each produces a plausible native ADC pass but is rejected by the
independent original-OS contract checker. This exposes the permissive model
instead of changing it to make the corrected driver pass. Clock-latch/NOP
checks are instruction evidence; program bus taps do not measure internal port
writes or electrical timing. Native model sources/executable are unchanged.

Actual speaker PCM, injected input identity, sample guards, scratch restoration,
caller state and disk write ownership remain independently checked. The guest
lifecycle case covers 30 bounds/ownership/stop/reset/close assertions. Retained
media, combined-diagnostic and installed-SDK checks guard shared BSP changes.
All 52 checks passed (17 audio and 35 media/combined/SDK checks).
Native input is now supplied continuously before capture: the initial smoke
test supplied it too late and produced a zero prefix. That failed harness run
is retained separately, not counted as successful evidence. A write-protection
screen was recaptured after allowing its rendering to finish.

Only the first stereo pair, 44.1 kHz and 256 captured frames are covered. Native
speaker output and injected ADC input are independent streams, not a physical
cable loop. Analog gain, startup transients, noise, distortion, other rates,
other outputs, concurrency and wave DMA remain unqualified. No compiler
optimizer policy changed. The overall task 25 remains open.

## Image and returned data

Image: `compiler/dist/s760-audio2-20261027/S760AUD2.IMG`

Build ID: `87e4147bf7daf1923a978c2653fad870`

SHA256: `ea6e3ac7ea19407f5de7e3ffacf9b429740490bc90382fc412333a102913b78e`

The application owns 704 sample words from word `10000`, with guarded playback
and capture intervals. Test 160 stores the 46-byte summary; tests 161–164 store
all 256 stereo frames in four 264-byte data-only records. The first complete run
changes only diagnostic journal sectors 2053–2062. No SCSI data commands occur.
Host checks retain the previous amplitude, clipping and channel-specific
spectral thresholds; a screen Pass cannot replace returned raw-data validation.

```powershell
python -m pytest tests/toolchain/test_audio_diagnostic.py tests/toolchain/test_bsp_media.py tests/toolchain/test_integrated_diagnostic.py tests/toolchain/test_sdk_package.py -q
python -m compiler.s760_audio_diagnostic K:/S760AUD2.IMG --build-id 87e4147bf7daf1923a978c2653fad870
```

Preserve/hash a returned image before extraction and compare all non-journal
bytes with the pristine candidate. The frozen package contains effective sources,
runtime, sysroot/BSP, producers, per-run observers, independent disassembly,
native returns/PCM/screens, fault variants and checksums. Original ROMs and the
native executable are identified by hash and supplied separately.
