# OS Next waveform acceptance, 2026-12-12

The [original OS capture](original-os.md), taken in native MAME, preserves all eight one-word impulses in
the controlled 4,096-word sample. OS Next now captures min/max during Roland,
Akai, and WAV loading and draws 288 adjacent CRT columns. Its 144 LCD columns
combine neighboring extrema. The [OS Next CRT capture](os-next-impulse-crt.png)
shows the eight intended impulses in the same fixture. Two further spikes near
the right edge come from the fixture's 512-word wrap padding, as in the original
OS capture. OS Next's graph geometry differs, so exact x-coordinate equality is
not a parity claim.

## Reproduction and checks

- `python -m pytest tests/test_os_waveform_parity.py -q`: 3 passed on the
  eight-byte SCSI candidate. The host
  reducer test covers every source-to-column boundary for lengths 1-1,000,
  eight isolated peaks, short samples, fixed quiet scale, and 16M-word boundary
  arithmetic. The native test builds the same impulse fixture, loads it through
  panel actions, checks all eight CRT spikes, and verifies that the SCSI PIO
  helper transfers no more than eight consecutive bytes per IRQ-masked call.
  This test failed on the 16-byte build before the eight-byte change. A second
  native test injects 40 CC7 messages during the sample load; all 40 arrive
  with zero ring drops.
- `python -m pytest tests/toolchain/test_systems_diagnostic.py::test_systems_hardware_candidate[mouse] -q`:
  1 passed, including SCSI scratch writes and readback/restoration.
- `python -m pytest tests/test_os_manual_parity.py tests/test_os_next_gap_closure_ui.py tests/test_os_next_unit_coverage.py tests/test_os_ui_text_fit.py tests/test_os_interactive_workflows.py tests/test_os_graphical_lcd.py -q`:
  focused host coverage checks bounded fallback reads, cache invalidation for
  chops, LCD pair extrema, distinct Akai cache slots, cache survival across
  deletion, WAV cache failure without PCM loss, CRT column detail, and existing
  manual/UI behavior.
- `python os/build_os.py --output temp/work/waveform-446-tdd/os-build-hw-scsi8 --runtime temp/work/memory-447/os-build/rt`:
  built a 1,474,560-byte image; the bank/layout ownership contract passed.
  Final hardware image SHA-256 `a0b3de29e7309156a01154a7ecc24cc89360ef45c66ce3b9e9970894e9353ceb`.
  The controlled floppy SHA-256 is
  `410706e10b320c804877db2ba8c57b392b373ee9ffab26de3721651863892e4f`.
  IC15 and original OS hashes remain the baseline values in
  [the original capture record](original-os.md).

## Bounded transfer timing

The final eight-byte SCSI image ran in native MAME with a read-only tap on
`__s760_wave_word_active` and Wave RAM ports `0xC00A` (read) and `0xC008`
(write). The trace is under
`temp/work/waveform-446-tdd/native-hw-scsi8-timing/wave-timing.json` with its
replay manifest. The replay reached boot stage 4, error 0, SAMPLE screen 3, one
loaded sample, and peak 28,000. Source PCM and cache writes are bounded to
four words per transfer. The trace has 1,224 four-word writes with a maximum
of 73.375 microseconds, plus one nine-word write from another path at 160.875
microseconds. The 72 16-word reads took at most 151.125 microseconds, and an
18-word tail read took 169.5 microseconds. PSW was zero during the measured
active intervals, so these are the IRQ-masked windows.
Every observed transfer is below one 320-microsecond MIDI byte time. The native
40-message overlap test passed with zero drops. This is emulator timing and a
bounded concurrency check, not a physical-hardware measurement or a full-rate
MIDI stress result.

A saturated, back-to-back 80-message CC7 burst overflows the OS Next receive
ring both during and after sample loading. That independent idle repro is
tracked as BUG-335. Recorded and destructively edited samples use the bounded
representative fallback and can miss isolated transients outside its sampled
slices.

## Physical hardware check, 2026-12-12

The tested OS Next image is
`temp/work/waveform-446-tdd/os-build-hw-scsi8/S760NEXT.IMG` (SHA-256
`a0b3de29e7309156a01154a7ecc24cc89360ef45c66ce3b9e9970894e9353ceb`).
BlueSCSI DaynaPORT SCSI ID 6 carried the OTA transfer to the ID 0 boot image.
All 2,016 baseline sectors were checked before the 14 changed sectors were
written; all 2,016 final sectors were checked before soft reboot. MOTU MXPXT
Port 7 carried MIDI in and out. CD2 mounted a Roland library with 78 entries;
HD0 and HD1 did not expose a mounted sample filesystem in the read-only
inventory. An earlier FDD selection also found no mounted disk. The final
build echoed 40/40 CC7 messages when idle and
40/40 on each of two consecutive loads of CD2 item 0. Both loads added one
Wave RAM sample, had no late MIDI ISR entries or receive-ring drops, and
reported status OR `0x03` and maximum ISR gap `19 * 16`, about 304 microseconds.
The 16-byte SCSI candidate had loaded the same item but echoed only 31/40,
with a roughly 432-microsecond maximum gap and status OR `0x0B`. The physical
results are in `temp/work/waveform-446-tdd/physical-midi-*.json` and
`physical-media-inventory.json`.

An alternating eight-impulse stimulus was played through MOTU outputs 5/6 to
the S-760 analog inputs and recorded into Wave RAM on the final image. Loaded
sample count rose from two to three, active slot became two, and the unit was
left on its SAMPLE screen. This confirms the recording path and screen state;
the waveform shape was not read back or photographed. The stimulus and probe
report are under `temp/work/waveform-446-tdd/physical-record-impulse-stimulus.wav`
and `physical-impulse-record.json`. No physical Wave RAM transfer duration was
instrumented.

## Visual parity gate (open)

The loud fixture is `temp/work/waveform-442/IMPULSES.IMG` (720 KB, SHA-256
`410706e10b320c804877db2ba8c57b392b373ee9ffab26de3721651863892e4f`);
the quiet control is `temp/work/waveform-442/QUIETIMP.IMG` (SHA-256
`e4ac2d2d5723e0830364fdf6642fdc2f7fa804d3a66509427df2b5c7dfa2f29e`).
Rebuild the fixtures with `python -I
docs/investigations/waveform-442/make_impulse_fixtures.py` if needed, and
verify the hashes before loading them.

The same loud fixture was copied byte for byte to
`temp/work/waveform-446-tdd/hd1-impulse-bluescsi/HD10/01_IMPULSES.IMG`.
Native MAME selected that image through the BlueSCSI HD1 folder, loaded its
sample, and reported boot stage 4, error 0, SAMPLE screen 3, one loaded sample,
and peak 28,000. Its [HD1 CRT capture](os-next-hd1-impulse-crt.png) has the
same waveform pixels as the earlier direct-fixture capture; only the device
heading differs. This proves the emulator route for the exact sample bytes.

For the physical parity run, OS Next added bounded DaynaPORT commands 5/6/7
for 512-byte reads, writes, and short CRC replies on SCSI ID 1, LBAs 0–1439.
The isolated physical build is
`temp/work/waveform-446-tdd/os-build-wifi-sample-isolated/S760NEXT.IMG`
(SHA-256 `fa5dfffa1d52e97ab17f5f41b4b55a1f6bcbbb578dce4ab048e2d7454cc640de`).
All changed boot-image sectors were flashed through the previously verified
ID 0 OTA path and the complete final boot image was verified before reboot.
Before writing HD1, all 1,440 target sectors were backed up to
`temp/work/waveform-446-tdd/physical-hd1-before-impulse.bin` (SHA-256
`23a7532406b2666cde09a089896e4b292731c82ab678f3c98410e2545fc3e50e`).
All fixture sector writes were acknowledged, and all 1,440 short device CRC
replies matched the source fixture bytes. The physical sampler then mounted
HD1 as a Roland volume with 23 sample entries plus a volume batch item,
loaded item 0, increased its loaded count from 0 to 1, selected active sample
0, and reached SAMPLE screen 3. The hardware result is recorded in
`temp/work/waveform-446-tdd/physical-wifi-impulse-load.json`.

The 605-byte full-sector MIDI reply for fixture LBA 0 arrived as 603 bytes,
with two encoded `0x7F` bytes missing; therefore the physical fixture was
verified by per-sector device CRC, not by a full byte-readback SHA-256. This
transfer defect is BUG-337. After the first load, the prior HD1 sectors were
restored and all 1,440 CRC replies matched the backup. The same impulse fixture
was then staged and CRC-verified a second time. It remains on HD1 with sample
0 reported as loaded and SAMPLE screen 3 selected. The verified prior HD1
image is retained at the backup path above for restoration.

Jefro then observed that the sample was not visible on the physical screen.
The remote `DT1 40 09` load path increased `loaded_count` but skipped the
editor waveform build performed by panel F1. The new TDD regression failed
on that path before the fix and passed afterward. The corrected isolated image
is `temp/work/waveform-446-remote-load/os-build/S760NEXT.IMG` (SHA-256
`7c76cccb4237aa6fac1063a492071d13fed235dc1226b0c134ee628a6cef50fe`).
Native MAME again reached stage 4, error 0, SAMPLE screen 3, one loaded sample,
and peak 28,000. On hardware, the WiFi OTA process verified all 2,016 old
boot sectors, wrote 487 changed sectors, verified all 2,016 new sectors,
and acknowledged soft reboot. A fresh remote HD1 load on that image changed
the loaded count from 0 to 1; the active sample is 0, device is HD1,
filesystem is Roland, and SAMPLE screen 3 is selected. The remote handler
now builds the waveform cache. A physical CRT/LCD view remains necessary to
confirm that the eight impulses are visible on the unit. A non-destructive
MIDI note and MOTU analog capture on the fresh load produced a peak 35.16 times
the quiet capture peak (`temp/work/waveform-446-remote-load/physical-impulse-audio.json`),
supporting that the loaded slot is playable. This audio check does not establish
the CRT/LCD pixels.

Jefro then confirmed that the physical waveform looked the same but saw only
one red marker near the end. The physical editor's slice count was 0. Running
the existing remote auto-slice action (`DT1 40 07 01`) on that loaded sample
changed the slice count to 9 without reloading it. The remote load path built
the waveform but had still skipped the auto-slice step used by panel F1.
The regression now uses eight separated impulses and requires at least eight
slice entries after remote load. It failed before the fix and passed after
auto-slice moved into the shared sample-selection helper. The isolated image
`temp/work/waveform-446-auto-slice/os-build/S760NEXT.IMG` has SHA-256
`ba429531092ea8a46522e9315f5454ba44e1460d5beeb221151dee3fa829b108`.
Native MAME again reached stage 4, error 0, SAMPLE screen 3, loaded count 1,
peak 28,000, and slice count 9. Six focused UI/MIDI tests passed.

The physical OTA wrote 46 changed boot sectors after verifying all 2,016
baseline sectors. Its continuous final CRC pass timed out at LBA 801, so that
run did not reboot or qualify the update. A separate bounded verifier recycled
DaynaPORT every 400 sectors, matched all 2,016 sectors of the new image, and
received the soft-reboot acknowledgment. The continuous-session timeout is
tracked as BUG-338. After reboot, a fresh HD1 remote load
reported loaded count 1, active sample 0, SAMPLE screen 3, and slice count 9
without any separate auto-slice command. Jefro compared the live physical
SAMPLE screen with the [emulator CRT capture](os-next-hd1-impulse-crt.png)
and confirmed that the waveform and red markers now look the same.

The same loud sample image was used by emulator and physical OS Next; all
1,440 fixture sectors matched on physical HD1 before loading. The original OS
loud and quiet references were captured in native MAME. The physical
comparison was a direct user observation, with no connected camera and no
physical original OS or quiet-control photograph. Physical Wave RAM timing
was not instrumented; the bounded transfer evidence above is from native
MAME. This establishes BUG-325's loud-waveform and marker acceptance while
keeping those capture limits explicit.

After the comparison, HD1's previous 1,440 sectors were restored from
`temp/work/waveform-446-tdd/physical-hd1-before-impulse.bin` and every sector
matched a CRC readback. The backup SHA-256 is
`23a7532406b2666cde09a089896e4b292731c82ab678f3c98410e2545fc3e50e`.
