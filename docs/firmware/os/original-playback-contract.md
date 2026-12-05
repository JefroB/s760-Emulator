# Original OS playback, amplitude, filter and mixer context

**Qualification correction after AUD4:** See the [careful review](audio-qualification-review-2026-10-27.md). Recording endpoint/completion acceptance is reopened; global TVF/MEQ startup and mixer routing remain incomplete. Historical native passes below do not override these findings.

The unchanged OS2.24 trace establishes playback prerequisites missing from the
AUD3 BSP. This is a software control-sequence comparison, not a complete TVF or
IC30 emulation specification and not a physical audio pass. The AUD3 hardware
return contains constant near-zero data and a timeout; none of the omissions
below has yet been isolated as its individual cause.

## Capture and independent checks

The [read-only observer](observers/trace-audio-controls.py) boots original IC15,
loads the existing ROBO_TVF fixture through ordinary UI operations, and sends
program change, CC10 pan and note-on/off messages. It does not patch firmware,
guest memory or CPU state. Eight note60 cases cover Off left/right, Off at
velocities32/127, LP cutoff64 with resonance0/64, and BP/HP sweep presets.
It observes14,725 physical-aperture writes, including startup and release.

A second run uses the exact frozen S760AUD3 image with the added read-only tap;
the image is not rebuilt. Its normal native qualification still passes and
records2,807 downstream writes. The observer records actual bank mappings,
physical address, full word data/mask, native time and **post-instruction PC**.
Post-instruction addresses below are trace labels, not guessed instruction starts.

The [independent reducer](observers/audit-audio-controls.py) imports no compiler
decoder or BSP. It reconstructs channel selection and mixer low/high/command
transactions, checks ordered controls and note release, verifies finite raw
native PCM, and rejects five omissions: Off command, amplitude start,
amplitude companion, activity bitmap and mixer routing command.
[Compact witnesses, identities and results](../../condensed/validation/s760-original-audio-controls-2026-10-27.json)
retain the evidence. Raw captures remain under
`temp/work/audio-controls-20261027/`. Both source firmware hashes are unchanged.
The actual loaded/completed UI captures were reviewed; final Performance Play
shows ROBO TVF81. Native PCM is not an analog-output measurement.

## Observed controls

All addresses in this table are physical. The selected channel is written at
`101040`; the eight cases allocate channels0..7. These values describe the
bounded fixture rather than a general parameter conversion formula.

| Operation | Ordered original writes / observed values | Trace labels |
| --- | --- | --- |
| Initial channel filter state | 101032=0, 101030=8000, 10100A=0, 101008=0FFF; 101026/101024=0 | 001F:4C51..4C78 |
| Amplitude start | 101036=0, 101034=gain OR 8000; 101026=0, 101024=gain | 002D:951E..9536 |
| Amplitude update | 101036=0, 101034=gain | 001F:46EB/46F0 |
| Filter Off | 10100A=0, 101008=0FFF, 101032=0, 101030=BFFF | 002D:9017/9023/902F/903A |
| LP64, resonance0 | mode0, resonance0FFF, recurring cutoff01AE | 002D:9047/910E; 001F:4806/480B |
| LP64, resonance64 | mode0, resonance0055, recurring cutoff01AE | Same sites |
| BP/HP sweep | mode0400/0200, resonance0FFF, changing cutoff including000B | Same sites |
| Activity bitmap | Selected low bit at101012 followed by upper word101010=0; cleared after note-off | 000F:3650/3655; 001F:4C80/4C85 |

Velocity32 produces amplitude118A; velocity127 produces7C7A. The corresponding
start writes are918A/FC7A. Both are followed by unflagged updates and matching
companion writes. This proves a sequence difference, not the complete chip
meaning of bit15, ramp duration or gain law. Likewise the activity bitmap's
electrical gating/latch semantics remain unproved; the OS sets it and AUD3 does
not. The existing findings on these controls remain subject to their physical
measurement limits.

Pan0/127 selects native left-only/right-only output and coefficient pairs
07FF/0000 or0000/07FF. Pan64 selects0596/0596. Before those coefficient writes,
each original note issues six mixer commands with tags below0200. Channel0,
for example, commits0027,0025,0027,0028,0026,0028 before0225/0226. Channel1 uses
0030,002E,0030,0031,002F,0031 before022E/022F. The compact witnesses retain prior low/high write latches; these are not complete chip read-back values. A later read trace confirms DC04 selection followed by DC02 reads and byte-preserving updates (see the [playback control](../../testing/s760-playback-control-2026-10-27.md)). Native reads returnFFFF, so their derived full-word values must not be copied literally to hardware. These commands must be understood alongside
the startup program, not replaced with pan coefficients alone.

## IC15 does not install the OS mixer program

IC15 commits400 program words at tags0000..018F and400 zero coefficients at
0200..038F. OS startup subsequently commits200 program words at0000..00C7 and
200 coefficients at0200..02C7. Of those first200 program entries,192 differ
from IC15. The compact audit stores stream hashes/counts, not the full Roland
program tables. This confirms the existing
[static startup command-table analysis](os-startup-audio-control.md).

AUD3 inherits IC15 initialization and installs only four pan coefficients. It
does not install an OS-equivalent or independently authored mixer program or
the per-note routing commands. The IC30 instruction semantics and an authored
minimal replacement remain required work. Copying the Roland program tables
into a distributable SDK is not an established solution.

## Exact AUD3 gaps and native limitations

After IC15, AUD3 emits only16 writes in the observed downstream ranges: channel
selection1/13, amplitude7FFF with upper word0, four pan coefficient pairs, and
zeroing the activity bitmap at stop. Across the whole trace there are no writes
to101008/10100A/101024/101026/101030/101032, no amplitude bit15 start, and no
nonzero activity bitmap. IC15 therefore does not supply the missing channel
state on behalf of this standalone application.

The checked native source deliberately approximates these blocks:

- `native_wave_monitor_update` masks amplitude bit15 and ignores companion1024
  for its provisional Q15 gain; it is not an MB87424 envelope implementation.
- `native_filter_activity_w` stores the bitmap without inferred gating. The
  PCM renderer does not consult it.
- `native_pan_w` consumes matching coefficient tags for a Q11 stereo audition;
  it does not execute the IC30 program or qualify main/individual output routing.
- AUD3 enables the wave/envelope/stereo/loop monitors but does not request the
  optional LPF monitor. Its native PCM success cannot validate filter bypass.

These limitations explain the missing rejection in native qualification. They
do not justify inventing silicon behavior in the emulator to force a pass.
BUG-289 tracks shared playback setup and independent acceptance; BUG-288
separately tracks recording-model limitations.

## Required integration and remaining coverage

Task25.3.5.6 must supply a qualified downstream startup/channel/stop lifecycle
implicitly in the public play/duplex API, preserving resource ownership, caller
state and bounded cleanup. Independent bus checks must cover generated ordinary
C/C++ callers and reject omitted prerequisites even when native PCM is audible.
The exact next image needs separate physical playback and capture evidence;
capture timeout remains a failure regardless of flat-buffer contents.

This bounded trace does not complete modulation qualification. Remaining work
includes envelope attack/release and retrigger timing, filter/LFO trajectories,
MIDI CC-to-parameter updates, sustain/pitch/voice stealing, loop/pitch boundaries,
output3/4 routing, other rates, long capture and simultaneous resource use.
Keep these visible under task25/26.1.1; native preset responses do not establish
complete physical support or a public parameter API.

Replay the reduction with the preserved captures:

```powershell
python docs/firmware/os/observers/audit-audio-controls.py --work temp/work/audio-controls-20261027 --output temp/work/audio-controls-audit.json
```

The observer script documents its two capture modes. Its AUD3 mode uses the
preserved exact-image build metadata under `temp/work/audio3-20261027/`; do not
rebuild that image and describe it as the returned hardware build.
