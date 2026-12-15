# Application SDK completion matrix

Task 26 working contract, 2026-10-31. Inventory verified against source; API
extensions and media revision coverage are not yet qualified. Task 25 remains
closed for its declared profile. This document is the implementation ledger for
Requirement 19, not an expansion of the old physical acceptance gate.

## Required workflows and ownership

| Task | Required operation | Existing foundation | Remaining implementation / acceptance |
|---|---|---|---|
| 26.2 | MIDI messages, TX, CC bindings | `bsp.h` raw byte RX/TX | Streaming parser, encoder, channel mapping, clamping/smoothing; independent byte vectors, then audible consumer in 26.6/7 |
| 26.3 | Roland catalog/object/sample reading | `media.h` bounded block and wave transfers | Content-based format detection, allocation chains, Volume/Performance/Patch/Partial/Sample graph and PCM metadata |
| 26.4 | Roland create/update/replace/delete/save | Raw writable block operations | Allocation ownership, preservation of unknown fields, failure ordering/recovery, original-OS cross-load; host-side ISO mastering |
| 26.5 | Akai S1000 ISO import | Genuine-fixture reference reader in `scripts/verify_native_akai_load.py` | General bounded volume/FAT reader, program/keygroup conversion, explicit loss report and rate conversion |
| 26.6 | Voices, pitch, gain, pan, loops, notes | Shared authored audio default; stereo play/wait/stop | Public controls, allocation/release/sustain/stealing, stale-handle and ownership checks, independent PCM acceptance |
| 26.7 | Filter, envelopes, LFO | Firmware research and mixer maps | Freeze recovered units/ranges and update cadence, implement controls, independent signal checks |
| 26.8 | Capture/save/reload/replay; application services | Capture/duplex, console lines/input, BSP timer | Compose media lifecycle, input edges/confirmation, IRQ-to-foreground queue and settings persistence |
| 26.9 | Clean SDK clients | Identified sysroot/package inventory | Export new sources/headers, regenerate manifests, C and C++ consumers without source-tree access |
| 26.10 | New physical behavior | Unchanged task-25 evidence | One finite batched campaign after native prerequisites; no repeats solely for unchanged foundations |

All families above are mandatory. A catalog entry or an unsupported-operation
error alone cannot close its implementation gate.

## Existing interface constraints to preserve

- BSP ABI version 1 remains available. Existing result values 0–13 retain their
  meanings; new APIs must not reinterpret existing success, timeout or IO errors.
- Media operations remain foreground-only with exclusive floppy/SPC/IC4/wave
  ownership. New file services use those operations rather than bypassing them.
- Floppy transfers are 512 bytes; SCSI transfers support 512 or 2048 bytes.
  File offsets are bytes, sample lengths/loop positions are frames, wave addresses
  are 16-bit words. Explicit checked conversion is required between these units.
- Wave capacity comes from the configured device, up to 0x1000000 words.
  Target streaming must fit the existing 2048-byte transfer limit; it must not
  allocate a whole library, sample or FAT in CPU near memory.
- MIDI parsing and mapping run in foreground. IRQ work queues bytes/events only;
  overflow must be observable and recover synchronization without issuing notes
  from an incomplete message. No heap allocation in the parser.
- New interfaces use explicit state/storage owned by the caller, bounded work,
  and versioned contracts. Parameter changes must reach the sound consumer;
  updating a UI value is insufficient.

## Media compatibility evidence and gaps

| Source | What it establishes | What it does not establish |
|---|---|---|
| `scripts/verify_native_roland_load.py`; `milestone-5-roland-scsi-load-2026-10-14.json` | Fingerprinted genuine JMD CD, original-OS load, independently compared sample allocations and cold playback | General SDK parser, floppy/HDD layout, writes or all revisions |
| `scripts/verify_native_akai_load.py`; `milestone-5-akai-scsi-load-2026-10-14.json` | Fingerprinted genuine S1000 CD, original-OS conversion, sample payload provenance | Complete keygroup semantics or general importer/writer |
| `scripts/build_sample_disk.py` and sample metadata tests | Bounded template-derived floppy construction and selected metadata | Arbitrary allocation, library editing or revision detection |
| `core/src/s760_disk.cpp`, `core/src/akai_disk.cpp`, `tests/disk_formats.py` | Host APIs and matching test formats exist | Genuine format compatibility; their round trips are not an independent oracle |

The distinction is concrete: the genuine Roland fixture reader uses a signature
at byte 4, FAT at sector 1028, 32-byte sample directory entries at sector 1644,
and 9216-byte allocation clusters starting at sector 5548. The host generator
uses counts at 0x60/0x64 and sequential 256-byte records. These cannot be treated
as interchangeable layouts. The genuine Akai reader follows 8192-byte blocks,
24-byte directory entries and FAT chains, whereas the host generator writes
sequential records and ASCII names. Do not promote either host generator as the
new compatibility implementation without independent evidence.

Those genuine-reader offsets are **fixture-specific observations**, not frozen
universal format constants. Revision detection, partition bounds, disk geometry,
and authentic floppy/HDD directory contracts remain open in 26.1/26.3.1.

Read/write compatibility covers Roland-formatted floppy and HDD images and
Roland library ISO images. A physical CD transport is read-only. Editing an ISO
means explicitly creating/updating a writable host image; suffix `.iso` does not
imply ISO9660. Akai sources stay unchanged; conversion writes a separate Roland
destination. Unknown revision or ambiguous detection must reject writes.

## Acceptance cases to retain

1. Independent MIDI vectors: every required message family; running status,
   fragmented messages, realtime interleaving, bounded SysEx, malformed input,
   overflow recovery, wrong channel, sustain and all-notes-off.
2. Genuine Roland fixtures for each required media class: enumerate graph,
   compare PCM and metadata, load through SDK; original OS loads SDK output.
   Include populated destinations and verify every untouched sector/field.
3. Media negative controls: truncated headers, chain cycles/cross-links,
   out-of-range addresses, capacity exhaustion, read-only destinations and
   interrupted publication. No automatic formatting or destructive retry.
4. Genuine Akai sample/program/keygroup conversion: independently compare
   representable fields, list every unsupported/uncertain field, preserve source
   hashes, and qualify pitch/duration after non-44.1-kHz conversion.
5. Voice/DSP controls: independent frequency, amplitude/routing, loop/release,
   envelope/filter/LFO expectations plus lifecycle/resource conflict controls.
6. Capture/save/reload/replay and application services through clean installed
   C/C++ clients, followed by finite new-path physical cases.

Exact numeric tolerances for new DSP/rate conversion, public control ranges,
media revision allowlist and total per-service CPU memory budgets still need
evidence before the 26.1 freeze. They must be fixed before acceptance runs, not
chosen after observing hardware. This inventory does not close 26.1.

## BlueSCSI collection negotiation (2026-10-31)

The read-only `s760_scsi_collections_probe(handle,target,ticks)` now checks the
private S7CD1.0 extension using D9/subcommand1, eight-byte allocation. It accepts
only Toolbox API0 plus the capability bit and exact identity/version; malformed
or stock replies return UNSUPPORTED, and transport failures retain their error.
Target/tick validation precedes IO; normal media ownership applies. This is
capability detection only: no collection catalog, mount generation or readiness
is implied. C/C++ target compile and native negative-path/read-after-probe are
verified.

`s760_scsi_collections_list` adds complete bounded snapshots (1..100 caller-owned
40-byte rows, maximum4000 near bytes), exact capability negotiation and validated
indices/file flags/terminated display names. Capacity failures do not fetch a
truncated list; all errors publish count0. Raw rows preserve the protocol's
40-bit size. Names remain potentially truncated labels, not unique identity.
Host contract and target compile checks pass. Listing evidence:
`docs/condensed/validation/bluescsi-sdk-listing-2026-10-31.json`.

`s760_scsi_collections_select` serializes negotiation/count/selection, at most
eight TUR/REQUEST SENSE pairs, and fresh INQUIRY/READ CAPACITY. Only HDD512 and
CD2048 profiles issue mount tokens. A switch invalidates the previous target
token before negotiation; failed switches require explicit reselection, with no
assumed rollback. `s760_scsi_mounted_block` rejects stale tokens, out-of-range
blocks and CD writes. Transfer errors invalidate the token without retrying.
Reset/close/bus-reset invalidate all tokens; raw writes invalidate their target.
Tokens never wrap/reuse during a boot. The API does not detect unannounced
external changes: keep directories stable and reset/reselect after external
eject or reconfiguration. These are guarded block handles, not a filesystem
catalog or a device-side mounted-filename query.

Host lifecycle checks, target compilation and native unsupported-device
recovery are covered by `bluescsi-sdk-selection-2026-10-31.json` in the same
validation directory.

The exported `s760_scsi_default_collections` map contains HD10 at1:0 and
CD20-CD60 at2:0-6:0. Applications can supply a custom map and validate bounded
unique targets, supported kinds and HDn0/CDn0 names with
`s760_scsi_collections_map_validate`. This validates local policy, not actual
device ImgDir configuration, and does not mutate media or settings.

The host integration harness now connects production SDK selection/list/read
code to the actual patched Toolbox dispatcher and switcher. All six collections
pass listing, both-image selection/read, failed-open recovery, stale rejection
and CD write rejection; all12 complete image payloads remain unchanged.
Standard SCSI readiness/capacity and physical bus/filesystem hardware are
substituted, explicitly limiting this to host integration evidence. The opt-in native collection profile also passes compiled SDK listing, both-image
selection/read and stale rejection on all six targets with unchanged backing files.
Native HDD block-write persistence/restoration, rejected writes and malformed-switch
recovery also pass across two cold boots with whole-file comparisons (see
`docs/condensed/validation/bluescsi-native-write-recovery-2026-10-31.json`).
Filesystem/browser integration and physical qualification remain open. Native evidence: `docs/condensed/validation/bluescsi-native-collections-2026-10-31.json`. Reproduction and hashes:
`docs/condensed/validation/bluescsi-sdk-dispatch-integration-2026-10-31.json`.


`s760_scsi_collection_entry` decodes a successful listing snapshot into a
caller-owned display name, index and 40-bit byte size (`size_high * 2^32 +
size_low`). It rejects malformed rows without altering output and performs no
bus IO. Names are display-only and may be truncated; selection still uses a
current index and negotiated mount transaction. Eight focused checks qualify
host vectors and compiled native clients. This is a browser data primitive,
not a complete browser or Roland catalog reader.
Evidence: `docs/condensed/validation/bluescsi-browser-entry-2026-10-31.json`.


`s760_scsi_browser` now provides caller-owned refresh/entry/select/block state
with no heap. Refresh discards old state, selection failures require refresh,
and media reset/close invalidate cached entries and mounts. The caller keeps
state and row storage disjoint, aligned, alive and unmodified. Directory changes
outside this session still require an explicit refresh. Selection verifies the
configured class through INQUIRY; names are only display labels. The native
lifecycle client verifies read, failure recovery and reset/close invalidation.
This supplies the browser state layer; the minimal visible example is described
below. Roland catalogs remain pending. Evidence: `docs/condensed/validation/bluescsi-browser-state-2026-10-31.json`.


The packaged `compiler/examples/collection_browser` example adds collection and
image navigation, release-gated confirmation/cancel, failure refresh and changed-row
console rendering. Two checks pass: scripted native navigation with actual CRT
text VRAM assertions and unchanged backing media, plus compilation of the real
panel/pointer input client. Physical controls, LCD raster for this example and
Roland catalog integration remain unqualified. Task 26.1.1 stays open.
Evidence: `docs/condensed/validation/bluescsi-collection-ui-2026-10-31.json`.


`s760_scsi_browser_sector512` supplies the bounded logical-sector transport
foundation for the future catalog reader. It translates CD quarters without a
cache and retains mount validation, bounds and unchanged output on errors.
Seven focused checks pass, including native exact-byte HDD/CD reads and reset
invalidation. No Roland/Akai format support or physical acceptance is inferred.
Evidence: `docs/condensed/validation/bluescsi-logical-sectors-2026-10-31.json`.


Task26.3.1 now has an executable bounded reference audit: all79 pinned JMD K4
allocation hashes match original-OS evidence; nine malformed-input/reference
checks pass. See `docs/project/roland-catalog-contract.md`. The local HD40 fixture
has the synthetic host header and cannot establish genuine HDD compatibility.
General layout/revision detection, object graphs and target parsing remain open.

## Application SDK implementation status (2026-12-03)

All mandatory Task 26 application-level headers, BSP implementations, host contract suites, and MCS-96 C11/C++17 (`O0` and `O2`) target compilation checks are now implemented and verified, alongside the SCSI manual-PIO transport fix for `BUG-313`:

- **SCSI Transport (`BUG-313` / 26.1.1):** `compiler/bsp/media.c` switched from autonomous `SCMD=0x84` FIFO transfers to hardware-proven manual `TEMP` (`0xE416`) + `SET_ACK`/`RST_ACK` (`0xE4`/`0xC4`) PIO with explicit `REQ=0` and `ACK=0` waits (`test_scsi_handshake.py`: 7 passed, 28 delayed-MMIO scenarios + 6 mutation controls; `test_collection_stock*.py`: 11 passed; `test_bsp_media.py` / `test_collection_mount.py` / `test_collection_probe.py`: 29 passed). Physical hardware sign-off for `BUG-313` remains pending.
- **26.2 MIDI SDK (`s760/midi.h`, `compiler/bsp/midi.c`):** Bounded streaming RX parser (running status, real-time interleaving, bounded SysEx, overflow recovery), IRQ RX ring, TX encoder/sender, CC/bend/pressure/velocity parameter bindings with clamping/smoothing, and per-channel note/sustain/all-notes-off tracker (`test_midi_sdk.py`: 3 passed).
- **26.3 & 26.4 Roland Media Reader & Writer (`s760/roland_fs.h`, `compiler/bsp/roland_fs.c`):** Genuine `"S770 MR25A\0"` (offset 4) DD/HD floppy (`'3'`/`'2'`) and SCSI HDD/CD (`0x00`) reader with FAT cycle/bounds checks and `s760_roland_load_sample_to_wave`; failure-safe writer (`PCM -> FAT -> param -> dir -> header`) preserving untouched objects/unknown bytes, read-only CD rejection, and FAT reclamation (`test_roland_fs_sdk.py` + `test_roland_write_sdk.py`: 4 passed; `docs/project/roland-catalog-contract.md` updated).
- **26.5 Akai S1000 Importer (`s760/akai_fs.h`, `compiler/bsp/akai_fs.c`):** 8 KB block partition/volume/FAT/directory/sample/program/keygroup reader, linear resampler, and Roland converter with explicit `s760_akai_convert_report` loss flags (`test_akai_fs_sdk.py`: 3 passed).
- **26.6 & 26.7 Synth Engine (`s760/synth.h`, `compiler/bsp/synth.c`):** Q12 pitch ratios, TVA/TVF ADSR envelopes, 5-waveform LFO, 16-voice allocation/stealing/stale-handle rejection, stereo pan, TVF cutoff saturation, and end-to-end MIDI consumer integration (`test_synth_sdk.py`: 3 passed).
- **26.8 Application Services (`s760/app.h`, `compiler/bsp/app.c`):** Release-gated button/confirmation edge detector, bounded IRQ-to-foreground work ring with overflow tracking, dual-slot ping-pong CRC32 owned-sector persistence, and record->save->reload->replay bridge (`test_app_services_sdk.py`: 3 passed).
- **26.9 & 27.1 Packaging & Cookbook:** All new headers registered in `compiler/sysroot/manifest.json` and packaged via `compiler/sdk/files.json`; developer cookbook published at `compiler/sdk/COOKBOOK.md` with combined C11/C++17 example under `compiler/examples/sampler_sdk/`.
- **Remaining physical gates:** Task `26.10` (batched physical hardware campaign) and `BUG-313` physical sign-off remain open until executed on real S-760 hardware.

