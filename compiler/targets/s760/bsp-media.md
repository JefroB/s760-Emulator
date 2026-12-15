# Standalone media, DMA and audio BSP

> Status reviewed 2026-10-31: tasks 1–25 are complete within their declared scopes. References below to successor gates being “later” or “pending” are milestone history; they do not reopen those gates. Technical restrictions still apply. See the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) for evidence and task 27 boundaries.

The version1 C/C++ API is `s760/media.h`, implemented in `compiler/bsp/media.c`
with `io.asm` and `wave.asm`. It calls no Roland disk-OS routine.
The declared native profile has an explicit 80-cylinder/two-head floppy geometry
(9 or 18 sectors per track), 512-byte hard-disk blocks, 2048-byte CD blocks,
configured sample-memory extent, and 44.1 kHz stereo PCM16 playback/capture.
The declared-profile physical qualification is complete; see the [current authoring baseline](../../../docs/project/toolchain-authoring-baseline.md) and its final evidence. Historical bring-up paragraphs below retain earlier observations, not current gate status.

## Ownership and error contract

`s760_media_open` grants one exclusive generation handle for the FDC, SPC, IC4
DMA programming registers, wave host cursor, audio clock and voice engine.
The caller supplies installed sample memory in words, up to 0x1000000 (32 MiB).
Solo playback/capture uses slots4/20; duplex playback uses5/21 while capture
keeps4/20. The profile owns the complete voice-enable bitmap,
not just these two bits. It cannot coexist with another voice/DMA/controller
driver. Tokens are never recycled during one runtime initialization; 32767 opens
exhaust the generation space. Invalid/stale tokens fail without device access.

All media calls are foreground-only. An IRQ attempting an operation interrupted
in progress receives BUSY; otherwise an IRQ call receives CONTEXT. Wave
initialization masks IRQs while it changes the bus mapping and during the first
and last register writes. The voice-slot loop and settling delay run with the
caller's IRQ state while the foreground operation retains the wave interface.
PIO transfers mask IRQs for each call, including its bounded ready polls. Use
short calls where MIDI needs service between transfers. Physical worst-case
interrupt latency remains unqualified.
Real timer IRQs and MIDI reception continue during a capture wait. IC4 FDC/SCSI
completion sources are masked while this polling owner exists; their prior mask
bits are restored on close, while unrelated bits are preserved. The caller must
not change the owned mask bits, data mappings or buffers during an operation.

Buffers remain caller-owned, word aligned, in fixed-near RAM0200..BFFF, and must
fit wholly within one 16 KiB data window. The current operand selector translates
the buffer to a physical DMA address. This API does not accept arbitrary device,
code, vector or stack destinations: allocating a valid exclusive data buffer is
the application's obligation. Counts, alignment, window crossing, overflow,
sample extent, geometry and overlapping stereo regions are checked before use.

Timeout arguments are 1..32767 TIMER1 ticks per byte/ACK handshake, with a
finite iteration ceiling. SCSI selection and target processing (CDB-to-data and
data-to-status) allow32 times that interval, accumulated across16-bit timer
wraps with at most1,048,576 polls per wait. Short command-byte, message and ACK
waits remain at the supplied interval. A complete multi-byte operation may
contain multiple waits. INVALID, BAD_HANDLE, BUSY, CONTEXT and CAPACITY retain the basic BSP codes.
Additional results are IO (target/controller error), NO_DEVICE, READ_ONLY (FDD
write protection) and SHORT (premature successful status/incomplete count).
Unsupported block sizes return INVALID. Missing SCSI targets and removed floppy
media return NO_DEVICE. A target check condition is IO; this version does not
interpret REQUEST SENSE into a higher-level filesystem error.

An error can leave a partially filled read buffer or partially written media;
the API never reports that as success or retries a write implicitly. Controller
cleanup aborts an incomplete busy SCSI transaction before a fresh operation. Applications own any
transactional filesystem policy. `s760_media_reset` and close also stop audio.
Successful transfer means controller completion, not durable host-file export.

## Register paths and provenance

All external accesses temporarily select operand window3=0400 and restore its
incoming selector/IRQ state. Register meanings come from the maintained native
driver, identified firmware transactions and the existing board-map evidence.

| Operation | Authored path | Boundary |
| --- | --- | --- |
| Floppy read/write | E000 auxiliary36 reset and rate0B/4B; E002 sense/seek/read/write/result FIFO; IC4 D7/FA with physical RAM/count | Exactly one512-byte sector; explicit CHS, result status and exhausted DMA count |
| SCSI read/write | SPC E400..E41C, host ID7, target0..6, READ/WRITE(10), phase-aware TEMP/ACK command/status and counted DREG FIFO data | One512/2048-byte block; exact phase/count, check condition, timeout and absent target |
| Default sample RAM transfer | Lazy global/32-bank initialization; F000 bit3 low; low-then-high address, settle, C008 word writes or C00A dummy/read; gate restored on return | Even2..2048 bytes; aligned fixed-near buffer; configured word extent; bounded per-word readiness |
| Experimental sample DMA | Explicit `s760_wave_transfer_dma_experimental`; IC4 BC/A7 | Native-only legacy protocol; physical timeout remains unresolved |
| Playback | C200 slot selection, C400 parameter selection, C010/12 control mode4, C014 parameters, enable4/20; D034/36 envelope and DC00/DC06 pan | Planar stereo buffers, unit pitch, forward loop,1..2048 frames |
| Capture | Same slots, mode8, inclusive end comparator, C010..13 position reads | Exact requested frame count; timeout stops both slots and reports the minimum completed count |

SCSI uses the SPC FIFO rather than IC4 mode47. The existing native mode47
completion latch is acknowledged through stock-OS-specific vector arbitration;
using it in a standalone OS leaked a completion event (BUG-253). The FIFO path
needs no stock vector contents. This profile does not offer IC4 completion IRQ
callbacks. Floppy and experimental wave DMA complete synchronously in the current native
model; cycle-level bus arbitration and physical timing remain unqualified.

The2026-10-26 SYS1 physical failure exposed assumptions hidden by immediate
native handshakes (BUG-282). The public SCSI path now uses programmed transfer84,
drains FIFO data even after bus phase changes, waits for REQ to fall before
releasing ACK, and consumes status/message through bus-free. It uses IC15's
10:00:04 selection count and a bounded multi-wrap selection deadline. Incomplete
busy transactions assert bus reset for100 Timer1 ticks before controller cleanup;
no partial write is retried. A chip reset alone cannot release a target holding
BSY. These details are library behavior, not application MMIO boilerplate.

The SYS2 target log then exposed a different latency case: BlueSCSI pauses to
reopen a CD image while BSY stays asserted and REQ stays clear. Its log shows
49ms reopening and our reset31ms after the eject event. The BSP's target phase
wait now shares the32-window selection allowance. This does not retry commands,
hide CHECK status or qualify the source of the unexpected eject events.

The independent delayed-MMIO host regression exercises finite buffering,
delayed ACK, selection absence, short data, CHECK status, timeout recovery and
subsequent commands. It also delays data and read/write status across a full
timer wrap, bounds an excessive delay and a stopped clock, and preserves delayed
CHECK status. Five deliberate mutations (including the old target deadline and
incorrect timer-delta arithmetic) must fail. Native and installed-SDK checks
are separate. The returned SYS3 image now physically qualifies discovery and
stable sector-zero reads on all six attached BlueSCSI targets, plus four
confirmed scratch write/read/restore cycles on ID 5. Independent whole-image
hashes confirm restoration. See the [physical qualification report](../../../docs/hardware/systems3-physical-qualification-2026-10-26.md)
for the tested configuration and limits. Unsolicited BlueSCSI eject events and
the native asynchronous-model gap remain open.
The existing native driver was not changed to mask or emulate this discrepancy.
Register/handshake references: [MB89352 register definitions](https://raw.githubusercontent.com/NetBSD/src/trunk/sys/dev/ic/mb89352reg.h)
and [reference programmed-I/O driver](https://raw.githubusercontent.com/NetBSD/src/trunk/sys/dev/ic/mb89352.c).

`s760_scsi_info(handle,target,inquiry36,capacity8,ticks)` performs standard
read-only INQUIRY followed by READ CAPACITY(10) through that same bounded SPC
path. Both output buffers must be word-aligned fixed-near memory; the raw
36-byte and8-byte replies retain their protocol byte order. Capacity contains
the last logical block followed by bytes per block, each big-endian32-bit.
It neither formats media nor parses Roland/Akai filesystems, retries commands,
or converts a target check condition into success. The2026-10-26 S760SYS1 native
candidate qualifies discovery and subsequent block operations with independent
SPC command/data replay; subsequent SYS3 physical acceptance completes 25.4.2
for the configuration above. Firmware contract
provenance is the existing SPC path above, not a new physical observation.

Audio uses the identified 44.1 kHz native profile with explicit unity envelope
and left/right routing. Native Q15/Q11 gains, /24 monitor headroom, and ADC
consumption are model contracts; they do not establish the ASIC's arithmetic,
analog gain or physical clock accuracy. The selected native invocation enables
WAVE/STEREO/ENVELOPE/LOOP_MONITOR, ADC and IC4_MIDI_EXPERIMENT. Other audio rates,
filters, arbitrary voice scheduling and stock sampler UI are outside this small
BSP interface. Audio and sample storage remain independent of the original OS.

## Audio lifecycle and acceptance

`s760_audio_play` loops two nonoverlapping planar sample regions. Capture starts
asynchronously with `s760_audio_capture`; `s760_audio_wait` polls actual device
positions, then stops on completion or timeout and reports captured frames.
Position reads follow OS0074:6369: read the slot selector, two NOPs, low word,
two NOPs, high word, then strip the mode bits. Each transaction owns its mapping
and IRQ mask throughout. The earlier high/low/high sequence was model-specific
and did not establish physical progress (BUG-287/288).
`s760_audio_stop` is idempotent. Wave transfer returns BUSY during playback or
capture. Floppy/SCSI operations use separate RAM and may run while audio is
active; callers must budget their per-handshake latency. Stop precedes close or
reconfiguration. Capture has no invented guest-visible host-FIFO underrun flag:
the native ADC supplies zeros on starvation, so applications requiring an input
signal must validate content or use their host's input-status facility.

### Simultaneous playback and capture (native candidate)

`s760_audio_duplex(handle, play_left, play_right, play_frames,
record_left, record_right, record_frames)` starts a looping stereo source and
a bounded stereo capture together. Addresses are **sample-RAM word addresses**,
not CPU pointers. Each frame count is 1..2048. All four planar intervals must
be disjoint and fit the declared installed extent. Invalid intervals are rejected
before hardware initialization. A second start or wave transfer returns BUSY
until the active operation stops. The driver initializes the wave engine lazily,
selects the 44.1 kHz profile and supplies the envelope/routing setup internally.
All audio calls own the clock latch and restore the prior selection on stop.
Capture starts must be nonzero: the original recording lower boundary refers
to the preceding word. Capture/duplex implicitly enable C004=3 and E008/0070,
and cleanup restores the SDK's generic profile. These recording corrections
are a native-qualified candidate pending physical acceptance, not established
silicon behavior for every buffer/profile.

```c
/* h already owns the engine; source PCM has been uploaded with wave_transfer. */
unsigned captured = 0;
int error = s760_audio_duplex(h, 0x10002UL, 0x10052UL, 64,
                            0x100a2UL, 0x101b2UL, 256);
if (!error) error = s760_audio_wait(h, 30000, &captured);
/* wait stops both directions, including on timeout. Check error AND content. */
```

Wait, explicit stop, media reset and close disable both playback and recording
and restore the incoming clock-select bits. Wave buffers and their restoration
remain the application's responsibility. No monitor-feedback path is enabled.
The public solo calls remain mutually exclusive; calling play then capture is
not a way to start duplex. This adds no arbitrary voice scheduling, effects,
second-output-pair routing or automatic capacity detection.

S760AUD1 failed physically with unchanged capture markers. S760AUD2 adds the
original-OS transaction contract and five deliberately broken driver variants
to independent speaker PCM, external ADC ingress, guarded sample memory,
cleanup and raw journal checks. Physical analog qualification remains pending
under25.4.3. See `docs/testing/s760-audio2-diagnostic-2026-10-27.md`. The four physical output
jacks are two stereo pairs: outputs1/2 are Stereo Out1 L(MONO)/R; outputs3/4
are Stereo Out2 L/R. The first loopback test uses outputs1/2 to sampling L/R.

The `bsp_media` mixed-language example boots through IC15, accepts an isolated
720 KiB or 1.44 MiB sample floppy through the native media-change interface,
writes and reads isolated disks, moves known bytes across a sample-address carry, plays distinct
left/right patterns, then captures known external PCM while timer/MIDI IRQ work
continues. `bsp_media_errors` exercises protection, removal/reinsert, incomplete
transfer, timeout, invalid buffers, reset/reopen and stale handles.

```powershell
python -m pytest tests/toolchain/test_bsp_media.py -q
```

Independent observers export and compare every media byte, inspect sample RAM
and adjacent guards, compare every steady-state speaker sample against the
declared PCM/gain/rate, verify stream origins, and compare captured channels.
External ADC samples enter only the host peripheral ingress, never guest/wave
RAM. Media changes use the actual host device interface. Wrong disk bytes, DMA
direction, channel routing, capture destinations and a stale SCSI completion
latch must be rejected. No guest PC, result or interrupt is forced. Original
images are hashed and preserved; exports and replay artifacts are private.

## Promoted wave PIO default (task25.3.5)

### Audio board context (AUD3 candidate)

The public playback/capture/duplex APIs acquire the original-OS board context
implicitly. They select internal VCO/44.1kHz, hold RAS_CNT low throughout the
audio interval and pair PORT1 analog output selection with PA2 D/A_INT. Capture
also performs PORT2 bit0 low/high/low calibration, with two bounded settling
loops outside a long interrupt-masked section. Each settling loop takes about
139ms in the native timebase; capture startup is synchronous.

Stop, wait completion/timeout, reset and close disable voices before restoring
clock selection and the owned PORT1 bits4/5, PORT2 bit0 and PA2/3. Other control
bits are preserved. Invalid requests and resource conflicts precede acquisition.
Applications do not need private MMIO setup. This remains a hardware candidate:
native audio/controls pass, while AUD1/AUD2 physical recordings retained markers.
See `docs/firmware/os/original-recording-contract.md` and the AUD2 context audit.

### Wave PIO ownership

`s760_wave_transfer` automatically initializes the wave engine on the first
valid transfer under a media handle. Invalid inputs, stale handles, IRQ context
and active audio are rejected before initialization. A new media owner needs
initialization; media reset within the same owner retains it. Raw out-of-band
wave register programming while the handle exists is unsupported.

Each transfer clears only F000 bit3 (RAS_CNT), preserves the other latch bits,
and restores the incoming bit on success or failure. Word operations retain
one mapped device transaction across low/high address programming, sixteen
settle NOPs, dummy read where needed, ready poll and data. Read-address decrement
is 32-bit, including borrow. There is no automatic write retry. CPU selector,
WSR and interrupt state are restored; ownership is released on every return.
Applications still own their buffers, sample-memory allocation and any recovery
of partially modified content. This API is not an atomic storage transaction.

The ordinary C and C++ `wave-sdk` clients contain no private MMIO or assembly.
S760OV8 physically qualifies lazy initialization and per-transfer gate handling
through these public clients in the same 128-byte low-address range as V7. The
returned image validates 3 C / 2 C++ transfers, 20 rejected requests, zero state
errors, exact data, four correct copy-back calls and target restoration. Higher-address
carry tests and audio rejection are native evidence only. No capacity detection,
16MiB partition, direct execution from wave RAM or concurrent playback claim.
The separately named DMA override retains the old native experiments and does
not inherit the PIO contract. It must not be selected as an implicit fallback.

The later SYS1 physical return adds26 distinct word-address probes across the
installed32MiB, including all address bits and the last word, with original-value
restoration. This extends physical addressing evidence but does not establish
every-cell integrity, automatic capacity detection, multiword carry timing or
concurrent playback. See `docs/hardware/systems-physical-qualification-2026-10-26.md`.

### Shared authored mixer profile (2026-10-31)

`compiler.s760_authored_audio_profile.emit` defaults to the physically exercised consumer-window binding and scalar note lifecycle. Callers supply the explicit mixer control policy; ordinary runtime gain calls use generated logical-channel maps. Do not use private original-OS coefficient tables with an authored program. `generate()` remains a mathematical generator with synthetic identity input by default; target integrations should use the shared emitter. The physical evidence currently covers channels1/13 at44.1kHz, not every channel/rate or full DSP parity. See docs/testing/s760-authored-shared-profile-2026-10-31.md for the standalone integration candidate and status.

### Packaged authored default

The installed `compiler/bsp/media.c` now automatically includes its sibling `audio_default.inc`. Ordinary C/C++ media callers inherit the authored mixer upload, scalar device initialization, logical-channel gain map and note lifecycle. No diagnostic profile generation or original firmware resources are required. Keep the BSP source dependencies together when copying sources; referencing the installed BSP directly preserves them automatically. An explicit `audio_board_profile.h` takes precedence for deliberate board-profile overrides. Stripped historical test fixtures retain the legacy path and are not the supported installed audio configuration.

The generated default is reproducible through `compiler.s760_authored_audio_profile.emit_default_bsp`; its metadata hashes the actual include bytes. The declared physical qualification remains the44.1kHz neutral stereo profile exercised by AUT3. Clean installed C/C++ compilation, four package tests and seven native default cases pass; the emitted program/coefficients match AUT3. This promotion does not require another identical hardware test. See docs/condensed/validation/s760-installed-audio-default-2026-10-31.json.

### Collection logical-sector reads

`s760_scsi_browser_sector512(browser, sector, out, scratch, ticks)` reads one
512-byte logical sector from the selected image. HDD reads use the same block
number; CD reads use block `sector / 4` and copy quarter `sector % 4`.
The caller retains disjoint aligned near buffers: 512 bytes for output and
2048 bytes for scratch, separate from browser state and listing storage.
Output remains unchanged on failure; scratch may contain partial transport data.
Every call validates the current mount and performs a fresh read. There is no
cache, write, automatic retry or inferred filesystem format. Sector numbering
is 32-bit, so this interface addresses at most 2 TiB of logical sectors.
Use it as a bounded transport foundation for catalog readers; it does not yet
recognize Roland or Akai directories or sample metadata.
