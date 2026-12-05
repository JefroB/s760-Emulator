# Stereo playback and sampling candidate — 2026-10-26

S760AUD1 implements task25.1.4.15: simultaneous stereo playback and capture,
independently checked native PCM, guarded scratch restoration and a raw capture
returned on the test floppy. Physical acceptance remains open under25.4.3.

**2026-10-27 return:** the test fails; all512 sample words remain the prefilled
`5AA5` marker. The reported256 frames do not establish captured audio. Preserve
this candidate for evidence; reconcile the shared recording setup before another
identical run. See the [physical report](../hardware/audio-physical-return-2026-10-27.md)
and [original-OS contract](../firmware/os/original-recording-contract.md).

## Hardware procedure

1. Keep the existing GB-6 + CRT, 32 MB sample RAM and Gotek setup. The S-760
   has **four analog output jacks**, arranged as two stereo pairs. Output1 is
   Stereo Out1 L(MONO), output2 is its R; outputs3/4 are Stereo Out2 L/R.
   The user's **output1 → sampling input1/L, output2 → input2/R** wiring is
   the correct intended jack assignment; actual patchbay routing is unverified.
   See the rear-panel drawing on printed page2 of the local
   [service notes](../../manuals/ROLAND_S-760_SERVICE_NOTES.pdf).
2. Set REC LEVEL near its midpoint and output volume low. Select the fresh,
   writable **S760AUD1.IMG**. MIDI and SCSI are not needed for this test.
3. Cold boot. At **S760 STEREO LOOP TEST**, press and release F1 or GB-6 button1.
   F2/button2 cancels before any journal or sample-memory writes. Journal
   preparation may take several minutes. Keep the same Gotek image selected.
4. The program plays two quiet tones while capturing 256 stereo frames. The
   capture is only about5.8ms at the selected rate; hearing a sustained tone is
   not an acceptance criterion. It then stops playback, restores its scratch
   memory, and saves the measured samples even if the signal checks fail.
5. Photograph both final screens. Expected candidate result:
   **AUDIO MEASURED LOG SAVED**, `ERR FRAMES 0000 0100`,
   `BAD RESTORE 0000 0001`. The host must still check the raw PCM.
   Return failed results too, including **STOPPED SAVE UNCONFIRMED**.
6. Wait for Gotek activity to stop, power off and return the used image on K:.
   Keep the pristine package separate from this returned image.

## What changed

The old solo playback and capture APIs both exclusively own slots4/20. The new
public `s760_audio_duplex` operation owns separate playback5/21 and capture4/20
slots. Source routing, envelope setup and clock selection live in the shared
BSP; ordinary callers do not need diagnostic MMIO boilerplate. All four sample
intervals must be disjoint and fit the declared memory extent. Wait/stop/reset/
close stop both directions and restore the previous clock selection.

This is an explicit duplex API with native qualification. It is not promoted as
a physically qualified default until the returned analog test passes. BUG-287
tracks this gate. BUG-286 corrects the earlier documentation that double-counted
the first stereo pair as additional output jacks. No compiler optimizer policy
or native emulator implementation changed in this work.

## Expected measurements and write ownership

The source is signed16-bit planar PCM, peak4096, at the declared44.1kHz profile:
left period32 (**1378.125Hz**) and right period16 (**2756.25Hz**). The source
loops64 frames; each channel records256 frames. Absolute analog level and
oscillator accuracy are not calibrated by this test.

The application saves/restores704 words beginning at sample word0x10000.
Playback offsets are2/82; capture offsets162/434. Gaps and guards must stay
unchanged. Native observations additionally verify four bytes outside each end.
Restoration is read back and cannot be replaced by a cleanup return code.
Disk writes are confined to the reserved diagnostic journal; the first run
changes only sectors2053–2062. There are no SCSI data commands or scratch writes.

Test160 stores a46-byte measurement/error/ownership/restoration summary.
Tests161–164 store all256 interleaved stereo frames in four264-byte payloads.
These four records are explicitly data-only (`automatic=none`, `operator=none`);
the generic decoder labels them Not tested, not four failed audio cases. Each
record is paired with a start record, for ten records per complete run.

The host verifies journal CRC/build identity, complete sequence, sample checksum,
guest statistics and restoration/BUSY checks. An independent mean-removed
spectral check requires at least70% energy in the expected channel's tone and
at most10% in the opposite tone. Both channels need peak-to-peak amplitude≥64,
no samples with magnitude>32000, and plausible zero crossings. Swapped channels,
silence, duplicated channels, wrong tone and clipping must fail.

## Native evidence and physical limits

The [qualification record](../condensed/validation/s760-audio-native-2026-10-26.json)
retains exact image/build hashes, test reports and observations. Native acceptance
checks the actual speaker stream independently against mathematically generated
PCM, routing/gain and sample origins. ADC data enters through the external host
input interface. Read-only snapshots independently check every returned capture
word, untouched guards and original scratch restoration. No guest memory,
register, PC, interrupt or result forcing is used.

Seven workflows use the exact delivery image: stock/panel, patched GB-6,
channel swap, silence, wrong frequency, cancellation and write protection.
A separately compiled one-tick deadline variant verifies partial progress and
timeout cleanup. Fault variants skip restoration or overlap playback/capture
slots; neither can pass the combined checks. The latter deliberately retains
correct injected ADC data to prove that an ADC-only check cannot hide broken
playback. A separate guest contract checks bounds, overlaps, stale handles,
stop/reset/close and restoration of a nondefault clock selection. The35 retained
media/integrated/SDK regressions also pass.

Injected ADC and actual emulator speaker output are separate evidence streams,
not an analog cable loop. Physical routing, initial capture latency, gain,
noise, distortion and common-clock errors remain unqualified. In particular a
short first capture can expose hardware startup transients; preserve its raw
data if it fails. Output3/4, other rates, long recordings, effects, audio/media/
IRQ concurrency, wave DMA and the full task25 matrix remain open.

## Identity and reproduction

Image: `compiler/dist/s760-audio-20261026/S760AUD1.IMG`

Build ID: `10cf242bf7bd54f1efbd44074be00967`

SHA256: `873748df25c6881aebef15cba9d4f29be8d5e481e737de3abc3bbb35d0c32e58`

```powershell
python -m pytest tests/toolchain/test_audio_diagnostic.py tests/toolchain/test_bsp_media.py tests/toolchain/test_integrated_diagnostic.py tests/toolchain/test_sdk_package.py -q
python -c "from compiler.s760_audio_diagnostic import build; build('temp/work/audio-rebuild', 'compiler/dist/s760-audio-20261026/runtime')"
python -m compiler.s760_audio_diagnostic K:/S760AUD1.IMG --build-id 10cf242bf7bd54f1efbd44074be00967
```

Preserve/hash the returned image before extraction. Compare all non-journal
bytes against the pristine delivery and retain every run/attempt; a screen label
or earlier run must not stand in for the returned raw data. The frozen package
contains source, runtime, sysroot/BSP, producer/observer snapshots, map,
independent disassembly, native returns/PCM, screens and test reports. ROMs and
the native executable are identified by hash and are supplied separately.
