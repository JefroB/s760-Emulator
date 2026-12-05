# S-760 diagnostic disk bring-up

This is the first task25 diagnostic disk, **not the complete hardware test suite**.
It boots authored C/assembly through IC15, writes results to its own reserved
floppy sectors, tests GB-6 movement/buttons, asks about LCD readability, and
tests MIDI OUT-to-IN loopback. The remaining language, memory, interrupt, CRT,
panel-matrix, SCSI, wave/DMA and audio tests remain pending in the spec.

## Build a fresh package

From the repository root, with the pinned compiler and a current C runtime:

```powershell
python -m compiler.s760_diagnostic_build --work temp/work/my-diagnostic --runtime PATH/TO/RUNTIME
```

The output is `S760DIAG.IMG`, with its exact SHA-256, build ID, coverage and
symbols in `package.json`. The source copy, compile records, linker map and
IC15/native identities are retained in the package's `source/` and `fixture/`
directories. The output directory must not exist. Original ROM/OS files are
inputs only and are not included in a distribution image.

## First physical experiment: controls and result persistence

1. Preserve a pristine copy of the generated image and its package manifest.
   Put a **writable copy** on the floppy/Gotek setup you will test. Select it as
   the boot disk; do not overwrite your normal OS disk. This is a 1.44 MB image.
2. Record the machine's IC15 version/hash where available, OP-760 configuration,
   installed RAM, controller and floppy/Gotek model/firmware. GB-6 currently uses
   the BSP's explicit GB-6 profile and requires its OP-760 capability check.
   No claim of physical compatibility has been made yet.
3. Connect **MIDI OUT to MIDI IN** with a standard MIDI cable. Leave THRU unused.
   No audio loopback is needed for this bring-up image.
4. Cold boot. The LCD says `SCANNING RESULT JOURNAL`; scanning may take a while.
   Follow LEFT, RIGHT, UP, DOWN, BUTTON ONE and BUTTON TWO. Release each button.
   Panel **F2** skips the guided controller test if GB-6 is unavailable/faulty.
5. At each observation, move vertically to select Pass, Fail, Retry or Not tested.
   Button one opens a separate confirmation screen, initially on Cancel.
   Release, move to Confirm, then press button one again. Button two cancels.
   Panel **Value dial / F1 / F2** provides movement / select / cancel fallback.
   The LCD observation asks whether the text is clear and readable. At the MIDI
   prompt choose Pass only if the cable is connected; otherwise Not tested.
6. Wait for `BRINGUP COMPLETE` and drive write activity to stop. Follow the drive's
   safe removal procedure, power off, then retrieve the **modified** disk image.
   Preserve it under a new name. Do not replace it with the pristine input image.
7. Extract it on the PC:

```powershell
python -m compiler.s760_diagnostic_disk PATH/TO/RETURNED.IMG --json temp/work/returned-results.json
```

The extractor prints a text summary and creates a new JSON report. Verify the
build ID against the original package. Keep the original manifest, returned
image, report, configuration notes and photographs of the screens together.
Successful extraction after power-off is the first persistence observation;
native emulation and immediate controller readback alone cannot prove this.

To test another boot without erasing evidence, reuse the modified image: the
writer scans existing records and assigns a new run ID. If it reports a logging
error, preserve that image for inspection and use a fresh copy for recovery.
Boot the normal OS disk to return to normal operation. There is no log-reset
button and no in-place erase/reformat function.

## Result format and limits

| Region (512-byte LBA, end exclusive) | Ownership |
| --- | --- |
| 0..2052 | Immutable boot/program/reference bytes |
| 2052..2053 | Immutable descriptor, build ID, program SHA-256, CRC32 |
| 2053..2848 | Append-only result journal, one record per sector |
| 2848..2880 | Reserved scratch; unused by this bring-up image |

The descriptor starts immediately after the current IC15 native load extent.
The builder rejects a section-map overlap or nonzero preexisting tail. Layout
and physical persistence still require validation on the actual machine.

Each record has a sequence, run, test, attempt, START/COMPLETE phase, separate
automatic/manual statuses, payload and CRC32. The writer checks an empty slot,
writes and reads back exact bytes; a failed write disables further appends.
It reserves completion space before starting a test. It never wraps or overwrites
records. A START without COMPLETE is unfinished. Retries retain earlier attempts;
a later pass does not erase an earlier failure. A manual Pass cannot override
an automatic Fail. Invalid/torn/discontinuous records make the report invalid;
do not use any results in an invalid report to close qualification.

Test1 payload: four observed axis accumulations (minimum16 counts each), then
button masks1 and2 after press/release. Test2 records the operator's LCD answer.
Test3 payload: error category, byte index, BSP error, extra byte, six received
bytes. Categories:0 success,1 stale-input drain failure,2 transmit error,
3 missing/failed receive,4 incorrect/reordered byte,5 extra byte/receive error.
Expected bytes are `90 3C 40 80 3C 00`. This tests bidirectional serial transport;
it does not qualify THRU, timing exhaustively, musical behavior or audio.

The LCD font and confirmation state machine are new authored code. The LCD uses the six-pixel, 32-byte-row initialization demonstrated by the
physical stripe probe, with bounded busy-bit waits and authored bitmap text.
The general BSP LCD mode has not been requalified. GB-6 movement also updates
the hardware CRT cursor using the original OS register-write order; the CRT
retains its boot artwork. The old rectangle probe remains unresolved and is
not a pass criterion for this image. This interactive revision still needs
physical testing. There is no CRT menu presentation yet. This image must not be described as an all-subsystem test
or a hardware-qualified SDK.
