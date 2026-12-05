# IC30 settled program readback

`K:/S760MEQ1.IMG` is ready for a physical observation, build
`0604b6a1bb6c960fe35ebee7ad39e33c`, SHA256
`b2344bb99863e3f20d5ffacfd462857ed7a7bfb2a1600bed2315f56f3dc1312c`.
The new file was created exclusively and hash-verified;19 existing K: images
retain their original hashes. Frozen private package:
`compiler/dist/s760-mixer-readback-20261029/`.

Boot it with the installed GB-6 patched IC15 ROM. Press **F1 or GB-6 button1**
once to start. F2/button2 cancels before writes. No audio/MIDI cables or SCSI
device are needed. Existing audio cables may stay connected: this disk starts
no playback or capture and its baseline input-monitor coefficients remain zero.
There is no several-minute preparation wait.

Wait for **MIXER READBACK LOG SAVED** and for Gotek activity to stop. Power off,
then return the used image to K:. READS should show03E8 (1000decimal), MAP0000.
The repeat-difference count is a measurement; retain it even if nonzero. This
is an observation disk, not a full-mixer Pass verdict. If it stops with a save
error, retain that image and the displayed codes.

## What it measures

The disk selects program tags0..199 throughDC04 and reads the high word atDC02
using the mapped ABI with interrupts saved/masked/restored around each pair.
Call overhead provides more settling than the original three-NOP sequence;
this is not an exact read-latency experiment. It records five200-word sets:

1. Inherited IC15 state after qualified read-only wave-controller initialization.
2. The complete known private OS-compatible mixer startup.
3. Known note/routing setup for channel1.
4. Known note/routing setup for channel13.
5. A repeated read to detect instability or read-side effects.

The journal's writable arm record is saved before mixer/wave access. It reads
one sample-memory word; it does not overwrite samples, EEPROM or SCSI media.
It uploads the previously qualified private mixer baseline, changes routing
through its existing byte-preserving provider, and introduces no guessed DSP
instruction words. Journal data appends on reboot; the decoder retains all runs.
The package contains private firmware resources and is not a distributable
authored SDK mixer implementation.

## Qualification and physical boundary

Thirteen focused checks pass, including stock/GB-6 boots, cancellation and
write protection, seven malformed journal/identity cases, rejection of a
nonzero input-monitor baseline and an actually compiled wrong-selector disk.
During harness development the protection input bit and expected READ_ONLY
code were corrected; the final failed case then passes on the exact image.
The write-ahead arm now ensures protection stops before any mixer access.

The native run records2000 masked full-word bus events and44 journal records.
All1000 stored words independently match the observed reads. The current
emulator returnsFFFF throughout: zero of the200 expected initial/routed high
words match each corresponding model snapshot. That establishes a model gap,
not chip behavior. Native readback must not be substituted for the physical
return or used to design an allegedly working DSP program.

All577 frozen files verify. An independent stdlib auditor checks immutable
nonjournal bytes, CRC/build/sequence/phase/group/count fields, summary and
repeat comparison. It rejects eight corrupted/unrun controls and accepts a
separate synthetic two-run parser fixture. The synthetic fixture is only a
parser test and was never delivered as hardware evidence.
[Compact qualification](../condensed/validation/s760-mixer-readback-native-2026-10-29.json).

## Return processing

Preserve a local copy of the used image first, then run:

```powershell
python docs/firmware/os/observers/audit-mixer-readback-return.py <preserved-image> --kind physical --output <private-report.json>
```

The auditor verifies the frozen package and pinned original OS, publishes only
counts/hashes, and compares the initial/routed high words with the known private
baseline. It reports mismatches as observations rather than pretending the ISA
is recovered. Inspect any discrepancy before changing hardware or emulator
behavior. The [mixer contract](../firmware/os/ic30-mixer-contract.md) tracks the
remaining coefficient arithmetic, program fields, state and timing gates.


Physical return2026-10-29: [IC30 readback result](../hardware/ic30-readback-physical-2026-10-29.md) verifies200/200 expected post-startup high words and stable repeats. Bounded readback/preservation checkpoint complete; DSP instruction/arithmetic gates remain open.
