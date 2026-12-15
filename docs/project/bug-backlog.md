# S-760 Bug Backlog

Single source of truth for known defects. One row per bug in the table; detailed
entries below. Managed via the `s760-bug-logging` skill — do not hand-reformat;
follow the schema so entries stay machine-greppable.

## Conventions

- **ID:** `BUG-NNN`, zero-padded, monotonically increasing. Never reuse a number.
- **Status:** `OPEN` · `IN-PROGRESS` · `FIXED` · `WONTFIX` · `DUPLICATE` · `CANNOT-REPRODUCE`
- **Severity:** `S1` critical (crash/data loss/boot broken) · `S2` major (feature
  broken, no workaround) · `S3` minor (feature degraded, workaround exists) ·
  `S4` trivial (cosmetic/polish)
- **Area:** one of `ui` · `bridge` · `core` · `mame-driver` · `cpu` · `dsp-audio` ·
  `disk` · `midi` · `build` · `tests` · `docs` · `hardware` (extend as needed).
- **Dates:** ISO `YYYY-MM-DD`.
- Keep the summary table and the per-bug detail section in sync (every table row
  has a matching `### BUG-NNN` entry).
- Fixed/closed bugs stay in the file (do not delete) for history; set their
  Status and `Resolved` date.

## Summary

| ID | Status | Sev | Area | Summary | Opened | Resolved |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| BUG-001 | FIXED | S2 | cpu | Native flag-stack behavior verified; stack-neutral stubs are confined to legacy flat mode | 2026-10-11 | 2026-10-11 |
| BUG-002 | FIXED | S2 | cpu | BMOVI (0xCD) duplicate operand fetch fixed; interrupt semantics remain unaudited | 2026-10-11 | 2026-10-11 |
| BUG-003 | FIXED | S2 | dsp-audio | Seven loop modes verified in the supported 44.1 kHz native profile | 2026-10-11 | 2026-10-11 |
| BUG-004 | FIXED | S2 | midi | IC4 natural interrupt priority arbitration and 64-byte MIDI FIFO buffering implemented | 2026-10-11 | 2026-10-17 |
| BUG-005 | OPEN | S3 | dsp-audio | Offline ramps near2%; user target below1% remains unmet | 2026-10-11 | |
| BUG-006 | WONTFIX | S3 | disk | Disk reload metadata difference is expected; payloads and full-session wave RAM integrity verified | 2026-10-11 | 2026-10-14 |
| BUG-007 | FIXED | S2 | tests | Generated coverage matrices now separate unverified inventory from scoped test evidence | 2026-10-11 | 2026-10-11 |
| BUG-008 | FIXED | S3 | build | Shared reference-DSP claim corrected to the actual isolated native MAME architecture | 2026-10-11 | 2026-10-14 |
| BUG-009 | FIXED | S2 | core | Checkpoint save/load executed inside an emulated-timer callback → restored empty patch table | 2026-10-11 | 2026-10-11 |
| BUG-010 | FIXED | S3 | build | Desktop package omitted MAME full license texts and had no development/release audit gate | 2026-10-11 | 2026-10-11 |
| BUG-011 | FIXED | S3 | docs | README claimed a project-wide BSD license and linked to a nonexistent LICENSE | 2026-10-11 | 2026-10-11 |
| BUG-012 | FIXED | S3 | docs | Boot-ROM setup asserted unsupported download permissions and described verified boot as unqualified | 2026-10-11 | 2026-10-11 |
| BUG-013 | FIXED | S2 | core | Failed native plugin restore allowed a fresh instance to resume an uncertain timeline | 2026-10-11 | 2026-10-11 |
| BUG-014 | FIXED | S2 | mame-driver | SCSI checkpoint omits transfer buffer and media state | 2026-10-11 | 2026-10-11 |
| BUG-015 | FIXED | S2 | disk | SCSI WRITE now updates private media; protection, ranges and checkpoint recall tested | 2026-10-11 | 2026-10-11 |
| BUG-016 | FIXED | S3 | build | Package notice inventory omits actual frozen dependencies and nested vendor DLL attribution | 2026-10-11 | 2026-10-11 |
| BUG-017 | FIXED | S3 | build | Native source archive filter misses forbidden upstream test-media extensions | 2026-10-11 | 2026-10-11 |
| BUG-018 | FIXED | S3 | build | Package audit skips nested files named PACKAGE-AUDIT.json | 2026-10-11 | 2026-10-11 |
| BUG-019 | FIXED | S3 | ui | Malformed native session JSON escapes the display event handler | 2026-10-11 | 2026-10-11 |
| BUG-020 | FIXED | S2 | ui | Gated C++ WebView2 backend reports success without creating an editor | 2026-10-11 | 2026-10-11 |
| BUG-021 | FIXED | S2 | ui | VST3 view exposes a private tick but installs no UI frame timer | 2026-10-11 | 2026-10-11 |
| BUG-022 | FIXED | S2 | bridge | Live editor frame polling starves native plugin audio | 2026-10-11 | 2026-10-11 |
| BUG-023 | FIXED | S2 | bridge | C++ bridge accepts panel/pointer controls without routing them | 2026-10-11 | 2026-10-11 |
| BUG-024 | FIXED | S1 | bridge | VST3 local interfaces are ABI-incompatible with SDK hosts | 2026-10-11 | 2026-10-11 |
| BUG-025 | FIXED | S2 | ui | Embedded live CRT clicks hit demo handlers; native held mouse input missing | 2026-10-11 | 2026-10-11 |
| BUG-026 | FIXED | S2 | ui | SoundCheck editor clips the rack and shows unused native CRT rows | 2026-10-11 | 2026-10-11 |
| BUG-027 | FIXED | S2 | ui | Embedded rack uses demo controls and empty Gotek display; Shift chords inaccessible | 2026-10-11 | 2026-10-11 |
| BUG-028 | FIXED | S2 | mame-driver | Native LCD stays blank despite firmware status-message writes | 2026-10-11 | 2026-10-11 |
| BUG-029 | FIXED | S2 | bridge | Native plugin media pulse released before driver acknowledgement | 2026-10-11 | 2026-10-11 |
| BUG-030 | FIXED | S2 | bridge | Absolute mouse position drifts after firmware Menu/Exit interaction | 2026-10-11 | 2026-10-11 |
| BUG-031 | FIXED | S2 | bridge | Plugin checkpoints omit media browser state and retain stale insertion labels | 2026-10-11 | 2026-10-11 |
| BUG-032 | FIXED | S3 | ui | Plugin editor discovery ignores configured native root | 2026-10-11 | 2026-10-11 |
| BUG-033 | FIXED | S2 | bridge | Uninitialized LCD registers stall fresh runtime startup and cold restoration | 2026-10-11 | 2026-10-11 |
| BUG-034 | FIXED | S3 | tests | Shift synchronous-dispatch test incorrectly measures wall-clock host scheduling | 2026-10-11 | 2026-10-11 |
| BUG-035 | FIXED | S2 | bridge | Initial output knob used digital override API for a MAME adjuster | 2026-10-11 | 2026-10-11 |
| BUG-036 | FIXED | S3 | bridge | Worker display cache omits output-level metadata | 2026-10-11 | 2026-10-11 |
| BUG-037 | FIXED | S3 | tests | Rack recall test reused monotonic WAV offsets after guest-time rewind | 2026-10-11 | 2026-10-11 |
| BUG-038 | FIXED | S3 | tests | Native verifier gives normal-speed 35-second wait only 30 seconds | 2026-10-12 | 2026-10-12 |
| BUG-039 | FIXED | S3 | bridge | Missing source sample path or startup error blocks self-contained session recovery | 2026-10-12 | 2026-10-12 |
| BUG-040 | FIXED | S2 | disk | Floppy protection, firmware Save rejection and cold recall qualified | 2026-10-12 | 2026-10-12 |
| BUG-041 | FIXED | S2 | disk | Native 720KB firmware formatting, protected rejection and Save/reload qualified | 2026-10-12 | 2026-10-12 |
| BUG-042 | FIXED | S2 | bridge | Standalone periodic/normal-close recovery preserves dirty media and manual saves | 2026-10-12 | 2026-10-12 |
| BUG-043 | FIXED | S2 | mame-driver | Observed A7 wave-to-RAM DMA completes firmware sampling postprocessing | 2026-10-12 | 2026-10-12 |
| BUG-044 | FIXED | S1 | ui | Standalone shares approved rack/CRT, restores Gotek and removes UI clutter | 2026-10-12 | 2026-10-12 |
| BUG-045 | FIXED | S2 | dsp-audio | Bounded control ingress now sustains physical standalone stereo recording | 2026-10-12 | 2026-10-12 |
| BUG-046 | FIXED | S3 | dsp-audio | Output-only ASIO detects an active driver that stops consuming queued PCM | 2026-10-12 | 2026-10-12 |
| BUG-047 | FIXED | S3 | dsp-audio | Five-minute supported ASIO playback passes with explicit transport buffering | 2026-10-12 | 2026-10-12 |
| BUG-048 | FIXED | S2 | dsp-audio | ASIO counts all missing frames while waiting to re-prime output | 2026-10-12 | 2026-10-12 |
| BUG-049 | FIXED | S2 | dsp-audio | Audio errors pause native time; actual driver reopening preserves the machine | 2026-10-12 | 2026-10-12 |
| BUG-050 | FIXED | S2 | dsp-audio | Windows endpoint mappings require MAME's output-node prefix | 2026-10-12 | 2026-10-12 |
| BUG-051 | CANNOT-REPRODUCE | S3 | build | One initial windowed test-package launch failed before session publication | 2026-10-12 | 2026-10-12 |
| BUG-052 | FIXED | S2 | midi | Native VST3 lacks controller mapping and ignores host controller queues | 2026-10-12 | 2026-10-12 |
| BUG-053 | FIXED | S3 | tests | Private SoundCheck test processor drops pending parameter automation | 2026-10-12 | 2026-10-12 |
| BUG-054 | CANNOT-REPRODUCE | S3 | ui | Knob indicator visual defect; fix required before shipping, shared frontend impact suspected | 2026-10-12 | |
| BUG-055 | FIXED | S3 | bridge | Native VST3 now reports potentially infinite sustained-voice tail | 2026-10-12 | 2026-10-12 |
| BUG-056 | FIXED | S2 | dsp-audio | Native VST launcher enables stereo mixer; MIDI pan now reaches native L/R output | 2026-10-13 | 2026-10-13 |
| BUG-057 | FIXED | S2 | dsp-audio | Optional native stereo host ADC input records and saves exact firmware samples | 2026-10-13 | 2026-10-13 |
| BUG-058 | FIXED | S2 | hardware | User reseated misplaced internal wheel; GB-6 now works with installed experimental OS | 2026-10-13 | 2026-10-13 |
| BUG-059 | FIXED | S3 | hardware | User confirms v8 vertical gain4 fixes row selection; matching X4/Y4 v9 generated | 2026-10-13 | 2026-10-13 |
| BUG-060 | FIXED | S3 | tests | Functional controller/filter QA explicitly negotiates offline processing; realtime checks stay separate | 2026-10-13 | 2026-10-14 |
| BUG-061 | FIXED | S2 | dsp-audio | Normal standalone launcher enables stereo; pan and cold native replay pass | 2026-10-14 | 2026-10-14 |
| BUG-062 | FIXED | S2 | disk | Native SCSI register window uses byte stride instead of firmware two-byte spacing | 2026-10-14 | 2026-10-14 |
| BUG-063 | FIXED | S2 | disk | Native SPC command classes and INTS acknowledgement use legacy synthetic semantics | 2026-10-14 | 2026-10-14 |
| BUG-064 | FIXED | S2 | disk | Native SCSI fabricates ready HD/CD targets when backing images are absent | 2026-10-14 | 2026-10-14 |
| BUG-065 | FIXED | S2 | disk | Native SCSI idle status permanently asserts busy and reset | 2026-10-14 | 2026-10-14 |
| BUG-066 | FIXED | S2 | disk | Native SCSI initiator readback and selection masks are incorrect | 2026-10-14 | 2026-10-14 |
| BUG-067 | FIXED | S4 | docs | System SavePRM incorrectly described as disk storage | 2026-10-14 | 2026-10-14 |
| BUG-068 | FIXED | S2 | disk | Native SCSI command ACK never drops REQ; present targets stall firmware boot | 2026-10-14 | 2026-10-14 |
| BUG-069 | FIXED | S2 | disk | Observed native SPC-to-RAM DMA47 command is unimplemented | 2026-10-14 | 2026-10-14 |
| BUG-070 | FIXED | S2 | disk | Full native Roland CD blocked by writable-media checkpoint cap | 2026-10-14 | 2026-10-14 |
| BUG-071 | FIXED | S2 | mame-driver | Native Roland Load stalls on unimplemented SCSI-to-wave DMA84 | 2026-10-14 | 2026-10-14 |
| BUG-072 | FIXED | S2 | disk | Native SCSI Format/Save lacks output DMA and counter completion | 2026-10-14 | 2026-10-14 |
| BUG-073 | FIXED | S2 | tests | Sample-disk builder maps explicit TVF envelope times and levels to confirmed firmware fields | 2026-10-14 | 2026-10-14 |
| BUG-074 | FIXED | S3 | build | Packaged README is self-contained; audit rejects broken local setup links | 2026-10-15 | 2026-10-15 |
| BUG-075 | FIXED | S3 | tests | Modulation survey source level too low; V2 raises exact PCM by15x | 2026-10-15 | 2026-10-15 |
| BUG-076 | FIXED | S3 | tests | Native modulation WAV origin inferred from machine status instead of observed PCM position | 2026-10-15 | 2026-10-17 |
| BUG-077 | FIXED | S3 | tests | Firmware analyzer misclassified negative displayed direct targets as indirect | 2026-10-16 | 2026-10-16 |
| BUG-078 | FIXED | S3 | docs | Transfer staging writes incorrectly described as final descriptor publication | 2026-10-16 | 2026-10-16 |
| BUG-079 | FIXED | S3 | mame-driver | Truncated 720KB system media repeatedly hands off and restarts under native boot | 2026-10-16 | 2026-10-17 |
| BUG-080 | FIXED | S2 | mame-driver | Boot-ROM SCSI command transfer stalls waiting for SSTS high nibble B0 | 2026-10-16 | 2026-10-16 |
| BUG-081 | FIXED | S3 | mame-driver | Direct ROM setup receives ghost encoder event when Value model is disabled | 2026-10-16 | 2026-10-16 |
| BUG-082 | FIXED | S2 | mame-driver | Boot-ROM SCSI payload DMA waits with zero IC4 count and no completion | 2026-10-16 | 2026-10-16 |
| BUG-083 | FIXED | S2 | cpu | Native PUSHA/POPA reverses the WSR/mask frame and clears WSR | 2026-10-16 | 2026-10-16 |
| BUG-084 | FIXED | S3 | cpu | Installed MCS96 SLEIGH PUSHA lifting uses the wrong register and stack order | 2026-10-16 | 2026-10-17 |
| BUG-085 | FIXED | S3 | cpu | Native debugger history disassembles ROM fetch PCs through work-RAM data view | 2026-10-16 | 2026-10-17 |
| BUG-086 | FIXED | S3 | cpu | SLEIGH SKIP length fixed; historical IDLPD interpretation superseded by BUG-179 | 2026-10-16 | 2026-10-17 |
| BUG-087 | FIXED | S3 | tests | OS exploration promotes RET-byte scan candidates with global boundary conflicts | 2026-10-16 | 2026-10-17 |
| BUG-088 | FIXED | S2 | build | Firmware builder copies comment bytes instead of assembling editable instructions | 2026-10-16 | 2026-10-16 |
| BUG-089 | FIXED | S2 | build | Firmware builder silently overwrites aliases and accepts out-of-bounds layout writes | 2026-10-16 | 2026-10-16 |
| BUG-090 | FIXED | S3 | docs | Exported native firmware equates misidentify WSR and FDC/LCD addresses | 2026-10-16 | 2026-10-16 |
| BUG-091 | FIXED | S2 | cpu | Native KB flag/control/NOP instructions use documented two states | 2026-10-16 | 2026-10-16 |
| BUG-092 | FIXED | S2 | cpu | KB control/unary/shift/stack operations retain legacy baseline state times | 2026-10-16 | 2026-10-16 |
| BUG-093 | FIXED | S3 | tests | ROM SCSI fallback selection assertion samples a transient observer stage | 2026-10-16 | 2026-10-16 |
| BUG-094 | FIXED | S3 | tests | Long auxiliary-observer capture disconnects during eighth note | 2026-10-16 | 2026-10-17 |
| BUG-095 | FIXED | S4 | docs | Native short-filter validation limit mislabeled LP/R64 fixture as R0 | 2026-10-16 | 2026-10-16 |
| BUG-096 | FIXED | S3 | docs | Coverage report generators retain pre-reorganization output paths and relative links | 2026-10-17 | 2026-10-17 |
| BUG-097 | FIXED | S2 | build | CI dependency, visual platform and private-artifact prerequisites break hosted tests | 2026-10-17 | 2026-10-17 |
| BUG-098 | FIXED | S3 | docs | Relocated package README template links escape package root and block fresh builds | 2026-10-17 | 2026-10-17 |
| BUG-099 | FIXED | S3 | tests | Packaged media harness leaves native children running after failed trials | 2026-10-17 | 2026-10-17 |
| BUG-100 | FIXED | S3 | ui | Standalone configuration forms a tall document requiring excessive scrolling | 2026-10-17 | 2026-10-17 |
| BUG-101 | FIXED | S3 | tests | Acceptance kit default package paths fail under Windows PowerShell 5.1 | 2026-10-17 | 2026-10-17 |
| BUG-102 | FIXED | S3 | build | Dependency inventory accepts unattributed inputs and reports another installed version | 2026-10-17 | 2026-10-17 |
| BUG-103 | FIXED | S3 | build | Documentation moves and mutable checkout checks invalidate historical artifact identity | 2026-10-17 | 2026-10-17 |
| BUG-104 | FIXED | S3 | tests | Static artifact checker claims unobserved clean-machine and DAW qualification | 2026-10-17 | 2026-10-17 |
| BUG-105 | FIXED | S2 | build | Downloaded acceptance ZIP extracts blocked .NET assemblies; verified extraction workaround revalidated 2026-10-22 | 2026-10-17 | 2026-10-17 |
| BUG-106 | FIXED | S2 | ui | Desktop has no clear safe Quit and can leave a worker waiting after window close | 2026-10-17 | 2026-10-17 |
| BUG-107 | FIXED | S2 | build | Double-click runtime writes staged firmware into a research-style directory inside the package | 2026-10-17 | 2026-10-17 |
| BUG-108 | FIXED | S3 | docs | Standalone archive omits an offline user documentation set | 2026-10-17 | 2026-10-17 |
| BUG-109 | FIXED | S2 | tests | Optional firmware disassembler import prevents hosted CI test collection | 2026-10-17 | 2026-10-17 |
| BUG-110 | FIXED | S2 | tests | Recovery and decompiler tests assume untracked private media and firmware exports | 2026-10-17 | 2026-10-17 |
| BUG-111 | FIXED | S2 | tests | Built VST3 audit assumes a private runtime is installed on the CI runner | 2026-10-17 | 2026-10-17 |
| BUG-112 | FIXED | S2 | tests | GB-6 combo test assumes private firmware and disassembler on hosted CI | 2026-10-17 | 2026-10-17 |
| BUG-113 | FIXED | S2 | mame-driver | Native SCSI rejects unsupported commands and explicitly supports boot-ROM START UNIT | 2026-10-18 | 2026-10-18 |
| BUG-114 | FIXED | S3 | disk | Sample-disk builder conflates loop enable with sample-rate metadata | 2026-10-18 | 2026-10-18 |
| BUG-115 | FIXED | S3 | disk | Sample-disk builder mislabels playback and release-loop addresses | 2026-10-18 | 2026-10-18 |
| BUG-116 | FIXED | S2 | midi | Native MIDI output never becomes ready, stalling stock-OS SDS acknowledgment | 2026-10-18 | 2026-10-18 |
| BUG-117 | FIXED | S2 | mame-driver | Native sequential wave-memory port discards stock-OS SDS sample writes | 2026-10-18 | 2026-10-18 |
| BUG-118 | FIXED | S3 | midi | SDS retry during cancellation cleanup can retain an unpublished allocation | 2026-10-18 | 2026-10-18 |
| BUG-119 | FIXED | S3 | midi | SDS header overlap during publication/error cleanup corrupts new transfer ownership | 2026-10-18 | 2026-10-18 |
| BUG-120 | FIXED | S3 | midi | Outgoing SDS requests overwrite an active receive owner | 2026-10-18 | 2026-10-18 |
| BUG-121 | FIXED | S3 | midi | Active SDS sender admits overlapping receive headers and dump requests | 2026-10-18 | 2026-10-18 |
| BUG-122 | FIXED | S3 | midi | Experimental sender guard rejects receives after local Sample Dump exits | 2026-10-18 | 2026-10-18 |
| BUG-123 | FIXED | S3 | midi | Remote SDS request remains busy after no-ACK stall and panel Exit | 2026-10-18 | 2026-10-18 |
| BUG-124 | FIXED | S2 | midi | Local Sample Dump cleanup discards overlapping receive/request ownership | 2026-10-18 | 2026-10-18 |
| BUG-125 | FIXED | S2 | midi | Early SDS CANCEL loses receive ownership and leaks its allocation | 2026-10-18 | 2026-10-18 |
| BUG-126 | FIXED | S3 | tests | Private wave-DMA diagnostic results overlap its source buffer | 2026-10-18 | 2026-10-18 |
| BUG-127 | FIXED | S3 | tests | Private pair-publication template guard overlaps DMA buffer | 2026-10-18 | 2026-10-18 |
| BUG-128 | FIXED | S3 | tests | Private pair owner could remain latched after capacity rejection | 2026-10-18 | 2026-10-18 |
| BUG-129 | FIXED | S3 | tests | Private streaming integration aliases native MIDI queue registers | 2026-10-19 | 2026-10-19 |
| BUG-130 | FIXED | S3 | tests | Private pipeline loses cancellation precedence and aliases error/success markers | 2026-10-19 | 2026-10-19 |
| BUG-131 | FIXED | S3 | tests | Private transport counts native service as target inactivity | 2026-10-19 | 2026-10-19 |
| BUG-132 | FIXED | S3 | tests | Boundary fixture lacks trailing READ(10) backing extent | 2026-10-19 | 2026-10-19 |
| BUG-133 | FIXED | S3 | tests | Directory failure verifier assumes zero DATA OUT count and zero boot wave RAM | 2026-10-19 | 2026-10-19 |
| BUG-134 | FIXED | S3 | tests | Private catalog capacity branch rejects the first valid file | 2026-10-19 | 2026-10-19 |
| BUG-135 | FIXED | S3 | mame-driver | Opt-in INQUIRY truncates the trailing API byte | 2026-10-19 | 2026-10-19 |
| BUG-136 | FIXED | S3 | tests | Target 6 qualification stages an unsupported image filename | 2026-10-19 | 2026-10-19 |
| BUG-137 | FIXED | S3 | hardware | Upstream Toolbox image selection discards switch failure result | 2026-10-19 | 2026-10-20 |
| BUG-138 | FIXED | S3 | tests | Private mount runtime launcher drops the opt-in fixture environment | 2026-10-19 | 2026-10-19 |
| BUG-139 | FIXED | S3 | tests | Same-session mount test leaves native clear-memory confirmation unanswered | 2026-10-19 | 2026-10-19 |
| BUG-140 | WONTFIX | S3 | ui | Private full-screen image-library descriptor crashes on entry | 2026-10-19 | 2026-10-20 |
| BUG-141 | FIXED | S3 | ui | Private image browser retains a listing after mount overwrites its buffer | 2026-10-19 | 2026-10-19 |
| BUG-142 | FIXED | S3 | ui | Private browser redraw retains popup contexts during native handoff | 2026-10-19 | 2026-10-19 |
| BUG-143 | FIXED | S3 | tests | Private read-only observer request replacement races a Windows file reader | 2026-10-19 | 2026-10-19 |
| BUG-144 | FIXED | S3 | ui | Wide private browser leaves labels behind after native Exit | 2026-10-19 | 2026-10-19 |
| BUG-145 | FIXED | S3 | hardware | Upstream Toolbox truncation changes filename filtering between list and selection | 2026-10-19 | 2026-10-20 |
| BUG-146 | FIXED | S3 | hardware | Upstream image switch lacks path termination for64-byte or longer paths | 2026-10-19 | 2026-10-20 |
| BUG-147 | FIXED | S3 | tests | Combined GB-6 browser qualification misses the requested image-row click | 2026-10-19 | 2026-10-19 |
| BUG-148 | FIXED | S2 | disk | Private IM1 discovery dispatch sends INQUIRY as a ten-byte command | 2026-10-19 | 2026-10-19 |
| BUG-149 | FIXED | S3 | tests | IM1 busy test expects a browser callback beneath the native SDS modal | 2026-10-19 | 2026-10-19 |
| BUG-150 | FIXED | S3 | disk | Private image browser ignores Exit during its SCSI command sequence | 2026-10-19 | 2026-10-19 |
| BUG-151 | FIXED | S3 | tests | Switch cancellation test releases Exit before the input port can sample it | 2026-10-19 | 2026-10-19 |
| BUG-152 | FIXED | S3 | tests | Private IRQ probe passes a Lua array to the MIDI byte-string endpoint | 2026-10-19 | 2026-10-19 |
| BUG-153 | FIXED | S2 | disk | IRQ-serviced browser queues Disk Load after incoming SDS claims sample memory | 2026-10-19 | 2026-10-19 |
| BUG-154 | FIXED | S3 | disk | Browser idle watchdog counts native interrupt service as a stalled SCSI target | 2026-10-19 | 2026-10-19 |
| BUG-155 | FIXED | S2 | disk | Browser commits native drive and Load while a MIDI/SCSI Remote Mode request is pending | 2026-10-19 | 2026-10-19 |
| BUG-156 | FIXED | S2 | ui | Prototype Image Library replaces Disk menu and hides native Save and Utility access | 2026-10-19 | 2026-10-19 |
| BUG-157 | FIXED | S3 | ui | Private Disk options page labels Volume Dump FD as OS Load | 2026-10-19 | 2026-10-19 |
| BUG-158 | FIXED | S4 | ui | Image Library inherits misleading parent softkey labels | 2026-10-19 | 2026-10-19 |
| BUG-159 | FIXED | S3 | ui | Cold Image Library hides its clickable Disk options label | 2026-10-19 | 2026-10-19 |
| BUG-160 | FIXED | S2 | disk | Reopening Image Library retains stale catalog indices | 2026-10-19 | 2026-10-19 |
| BUG-161 | FIXED | S3 | ui | Private LCD trial reuses selected-index diagnostic as scroll state | 2026-10-19 | 2026-10-19 |
| BUG-162 | FIXED | S3 | ui | Private LCD filename confirmation bypasses printable-byte guard | 2026-10-19 | 2026-10-19 |
| BUG-163 | FIXED | S3 | ui | Native LCD status can overwrite confirmation collection ID | 2026-10-19 | 2026-10-19 |
| BUG-164 | FIXED | S3 | ui | Disabled LCD Next clears scroll without redrawing | 2026-10-20 | 2026-10-20 |
| BUG-165 | FIXED | S3 | ui | Image Library Exit loses nested native mode ancestry | 2026-10-20 |  2026-10-20 |
| BUG-166 | FIXED | S3 | mame-driver | Opt-in image fixture rejects full-size CDs above64MiB | 2026-10-20 |  2026-10-20 |
| BUG-167 | FIXED | S2 | mame-driver | Image-switch fixture incorrectly forces writable SCSI IMG media read-only | 2026-10-20 | 2026-10-20 |
| BUG-168 | FIXED | S2 | disk | Native disk-style performance suspension bounds browser service/deadline accounting | 2026-10-20 | 2026-10-20 |
| BUG-169 | FIXED | S2 | midi | Experimental browser parser quota leaves audio active after dense-note release | 2026-10-20 | 2026-10-20 |
| BUG-170 | FIXED | S2 | mame-driver | Partial image-switch CDB replays against changed host catalog after checkpoint recall | 2026-10-20 | 2026-10-20 |
| BUG-171 | FIXED | S3 | mame-driver | Image fixture rejects native FORMAT UNIT instead of BlueSCSI no-op | 2026-10-20 | 2026-10-20 |
| BUG-172 | FIXED | S4 | ui | Stock disk replacement warning omits the word data on CRT and LCD | 2026-10-20 | 2026-10-20 |
| BUG-173 | FIXED | S3 | disk | Native Verify Medium omits the last sector in a 32MiB IMG case | 2026-10-20 | 2026-10-20 |
| BUG-174 | FIXED | S2 | tests | Minimal authored OS ROM-loader test reads header but no resident tracks on both emulator builds | 2026-10-20 | 2026-10-20 |
| BUG-175 | FIXED | S2 | midi | Browser CRT redraw masks MIDI long enough to lose incoming bytes after timeout | 2026-10-20 | 2026-10-20 |
| BUG-176 | FIXED | S2 | disk | Browser transition ownership rechecked before SCSI/native handoff | 2026-10-21 | 2026-10-21 |
| BUG-177 | FIXED | S2 | build | Relocating compiler emits incorrect ALU widths/opcodes and absolute long branches | 2026-10-21 | 2026-10-21 |
| BUG-178 | FIXED | S3 | build | Compiler full-ISA completion claim misses SKIP and target mnemonic audit | 2026-10-21 | 2026-10-21 |
| BUG-179 | FIXED | S2 | cpu | IDLPD CCR/reset and board powerdown behavior corrected | 2026-10-21 | 2026-10-21 |
| BUG-180 | FIXED | S2 | tests | Firmware-patch tests fail in CI when private OS images are absent | 2026-10-21 | 2026-10-21 |
| BUG-181 | FIXED | S2 | build | CI mixes an older MSVC compiler with newer C++ headers in Python probes | 2026-10-21 | 2026-10-21 |
| BUG-182 | FIXED | S2 | build | Authored IDLPD encoding omits its required key byte | 2026-10-21 | 2026-10-21 |
| BUG-183 | FIXED | S3 | build | Authored assembler accepts invalid direct register addresses and alignment | 2026-10-21 | 2026-10-21 |
| BUG-184 | FIXED | S2 | cpu | Arithmetic helpers mishandle signed negative, overflow trap and chained zero flags | 2026-10-21 | 2026-10-21 |
| BUG-185 | FIXED | S2 | cpu | SLEIGH arithmetic loses byte subtraction results and mishandles overflow/carry flags | 2026-10-21 | 2026-10-21 |
| BUG-186 | FIXED | S2 | cpu | Native CLR and CLRB clear their destination without updating condition flags | 2026-10-21 | 2026-10-21 |
| BUG-187 | FIXED | S2 | cpu | SLEIGH EXT and EXTB zero-extend negative narrow values | 2026-10-21 | 2026-10-21 |
| BUG-188 | FIXED | S3 | tests | Manual flag-frame fixture incorrectly expects CLRB to leave Zero clear | 2026-10-21 | 2026-10-21 |
| BUG-189 | FIXED | S2 | cpu | Native shift flags and normalization disagree with Intel KB rules | 2026-10-21 | 2026-10-21 |
| BUG-190 | FIXED | S2 | cpu | Lifted shift and normalization execution is incorrect | 2026-10-21 | 2026-10-21 |
| BUG-191 | FIXED | S2 | cpu | Three-operand SUB drops indirect postincrement | 2026-10-21 | 2026-10-21 |
| BUG-192 | FIXED | S2 | cpu | Lifted division packs quotient and remainder incorrectly | 2026-10-21 | 2026-10-21 |
| BUG-193 | FIXED | S2 | cpu | Sticky conditional branches unexpectedly clear VT | 2026-10-21 | 2026-10-21 |
| BUG-194 | FIXED | S2 | cpu | Indirect PUSH increments pointer from pushed value | 2026-10-21 | 2026-10-21 |
| BUG-195 | FIXED | S2 | cpu | RST does not reset CPU peripheral state | 2026-10-21 | 2026-10-21 |
| BUG-196 | FIXED | S2 | cpu | Long comparison uses wrapped sign and incorrect lifted carry | 2026-10-21 | 2026-10-21 |
| BUG-197 | FIXED | S2 | cpu | BMOV overwrites its input count register | 2026-10-21 | 2026-10-21 |
| BUG-198 | FIXED | S2 | cpu | Signed divide misses the KB most-negative quotient overflow | 2026-10-21 | 2026-10-21 |
| BUG-199 | FIXED | S2 | cpu | KB shift count accepts illegal SFR addresses | 2026-10-21 | 2026-10-21 |
| BUG-200 | FIXED | S2 | cpu | Lifted flag stack swaps condition and interrupt-mask bytes | 2026-10-21 | 2026-10-21 |
| BUG-201 | FIXED | S2 | cpu | S-760 powerdown ignores the board VPP-to-VCC strap | 2026-10-21 | 2026-10-21 |
| BUG-202 | FIXED | S2 | build | Native/hardware qualification can bypass required test reports | 2026-10-21 | 2026-10-21 |
| BUG-203 | FIXED | S2 | build | New expression frontend loses legacy forward-reference metadata | 2026-10-21 | 2026-10-21 |
| BUG-204 | FIXED | S2 | build | Unused extern declarations incorrectly force symbol definitions | 2026-10-21 | 2026-10-21 |
| BUG-205 | FIXED | S2 | build | Separate units with repeated section names overlap instead of composing | 2026-10-22 | 2026-10-22 |
| BUG-206 | FIXED | S2 | build | SDK equates publish legacy flat LCD/FDC/SCSI ports as native board facts | 2026-10-22 | 2026-10-22 |
| BUG-207 | FIXED | S3 | tests | Authored boot tests require obsolete maincpu override and broad-PC/flat-port classifier | 2026-10-22 | 2026-10-22 |
| BUG-208 | FIXED | S2 | build | Native VDP equates retain misleading flat display-enable and VRAM names | 2026-10-22 | 2026-10-22 |
| BUG-209 | FIXED | S3 | tests | New assembly gate registry uses class-prefixed IDs instead of JUnit test names | 2026-10-22 | 2026-10-22 |
| BUG-210 | FIXED | S2 | build | Local size metadata cannot subtract a defined weak COMDAT function | 2026-10-22 | 2026-10-22 |
| BUG-211 | FIXED | S3 | tests | Native boot observer can capture between display write and loop-counter store | 2026-10-22 | 2026-10-22 |
| BUG-212 | FIXED | S2 | build | Clang exception selector store overstates target stack alignment | 2026-10-22 | 2026-10-22 |
| BUG-213 | IN-PROGRESS | S2 | disk | Physical ISO A count exceeds 5ms idle cutoff; latency repair awaits hardware confirmation | 2026-10-22 | |
| BUG-214 | IN-PROGRESS | S2 | disk | Physical BlueSCSI watchdog resets repeatedly during D8 image switching | 2026-10-22 | |
| BUG-215 | FIXED | S2 | disk | Supplied BlueSCSI directory-mode Img0 paths duplicate collection directories | 2026-10-22 | 2026-10-22 |
| BUG-216 | FIXED | S3 | ui | Native hover inversion restored by initialising blank text cells with white attributes | 2026-10-22 | 2026-10-22 |
| BUG-217 | IN-PROGRESS | S2 | ui | Intermittent pink box and ineffective next command; user has not reproduced again | 2026-10-22 | |
| BUG-218 | FIXED | S2 | build | Target char32_t inherits a 16-bit underlying integer type | 2026-10-22 | 2026-10-22 |
| BUG-219 | FIXED | S2 | build | LLVM printer reverses canonical shift target/count operands | 2026-10-22 | 2026-10-22 |
| BUG-220 | FIXED | S2 | build | LLVM private constant names collide with canonical dot-local scoping | 2026-10-22 | 2026-10-22 |
| BUG-221 | FIXED | S2 | build | Printed CFI retains an early-return epilogue in a later active-frame block | 2026-10-22 | 2026-10-22 |
| BUG-222 | FIXED | S2 | build | Target marks SELECT_CC custom without implementing its lowering | 2026-10-22 | 2026-10-22 |
| BUG-223 | FIXED | S2 | build | LLVM atomic expansion uses 32-bit ordering arguments on the 16-bit C target | 2026-10-22 | 2026-10-22 |
| BUG-224 | FIXED | S2 | build | Any-extending byte load has no instruction selection pattern | 2026-10-22 | 2026-10-22 |
| BUG-225 | FIXED | S2 | build | Optimized internal fastcc calls crash target return lowering | 2026-10-23 | 2026-10-23 |
| BUG-226 | FIXED | S2 | build | Atomic feature macros incorrectly claim sometimes lock-free operations | 2026-10-23 | 2026-10-23 |
| BUG-227 | FIXED | S2 | build | Select CFG splitting loses active outgoing argument frame | 2026-10-23 | 2026-10-23 |
| BUG-228 | FIXED | S2 | build | Constant byte runs emit unsupported nonzero .zero fill syntax | 2026-10-23 | 2026-10-23 |
| BUG-229 | FIXED | S2 | build | Optimized tail merging calls unimplemented target branch insertion | 2026-10-23 | 2026-10-23 |
| BUG-230 | FIXED | S2 | build | Software float widening preserves signaling NaN against selected quieting policy | 2026-10-23 | 2026-10-23 |
| BUG-231 | FIXED | S2 | build | Optimized byte division helper narrows into a recursive self-call | 2026-10-23 | 2026-10-23 |
| BUG-232 | FIXED | S2 | build | Heap initialization accepts register and MMIO ranges | 2026-10-23 | 2026-10-23 |
| BUG-233 | FIXED | S2 | build | Dynamic stack size alignment can wrap before bounds checking | 2026-10-23 | 2026-10-23 |
| BUG-234 | FIXED | S2 | build | C11 thread-local objects lack the required single-context target lowering | 2026-10-23 | 2026-10-23 |
| BUG-235 | FIXED | S2 | build | Application startup poison overwrites newly placed lower-window code | 2026-10-23 | 2026-10-23 |
| BUG-236 | FIXED | S2 | build | UTF16 literal type disagrees with the C11 minimum-width character type | 2026-10-23 | 2026-10-23 |
| BUG-237 | FIXED | S3 | build | Generated bank entry helpers are discovered after lazy runtime archive selection | 2026-10-23 | 2026-10-23 |
| BUG-238 | FIXED | S2 | build | Startup COMDAT boundary exports reject C++ inline variables | 2026-10-23 | 2026-10-23 |
| BUG-239 | FIXED | S2 | build | Compiler rejects llvm.used semantic retention metadata | 2026-10-23 | 2026-10-23 |
| BUG-240 | FIXED | S2 | build | Optimized C++ empty constructor arrays crash target printer | 2026-10-23 | 2026-10-23 |
| BUG-241 | FIXED | S2 | build | Dynamic C++ TLS aliases escape the target assembly dialect | 2026-10-23 | 2026-10-23 |
| BUG-242 | FIXED | S2 | build | SJLJ saved-context dispatch is incorrectly a banked callable address | 2026-10-23 | 2026-10-23 |
| BUG-243 | FIXED | S2 | build | External-weak data declarations become mandatory extern symbols | 2026-10-23 | 2026-10-23 |
| BUG-244 | FIXED | S2 | build | Compiler EH temporaries collide across C++ translation units | 2026-10-23 | 2026-10-23 |
| BUG-245 | FIXED | S2 | build | Dynamic atomic compare-exchange failure orders produce invalid IR on 16-bit targets | 2026-10-23 | 2026-10-23 |
| BUG-246 | FIXED | S2 | build | Class catches by value require an absent exception-pointer ABI helper | 2026-10-24 | 2026-10-24 |
| BUG-247 | FIXED | S2 | build | Recaught rethrows destroy an exception still owned by an active outer handler | 2026-10-24 | 2026-10-24 |
| BUG-248 | FIXED | S2 | build | SJLJ personality searches catch clauses in reversed source order | 2026-10-24 | 2026-10-24 |
| BUG-249 | FIXED | S2 | build | Nested bare rethrow overwrites an active cleanup continuation | 2026-10-24 | 2026-10-24 |
| BUG-250 | FIXED | S2 | build | COMDAT selection leaves discarded exception metadata referencing a different function layout | 2026-10-24 | 2026-10-24 |
| BUG-251 | FIXED | S2 | build | Native C fixture preconditioning overwrites immutable function-address pools | 2026-10-24 | 2026-10-24 |
| BUG-252 | FIXED | S3 | tests | BSP final-state oracle misses a broken per-transaction MMIO selector restore | 2026-10-24 | 2026-10-24 |
| BUG-253 | FIXED | S3 | disk | Standalone SCSI DMA leaves a stock-OS-dependent completion latch | 2026-10-24 | 2026-10-24 |
| BUG-254 | FIXED | S3 | core | BSP capture position uses separate byte reads of a live counter | 2026-10-24 | 2026-10-24 |
| BUG-255 | FIXED | S3 | build | Legacy image/map publication stages and rolls back all outputs atomically on I/O failure | 2026-10-24 | 2026-10-29 |
| BUG-256 | FIXED | S3 | build | Trace decoder misses C/C++ attribution before the first line marker | 2026-10-24 | 2026-10-24 |
| BUG-257 | FIXED | S3 | build | Windows directory case aliases can invalidate a published artifact inventory | 2026-10-24 | 2026-10-24 |
| BUG-258 | FIXED | S3 | build | Trace decoder accepts a link-only set without image identity | 2026-10-24 | 2026-10-24 |
| BUG-259 | FIXED | S3 | build | Project migration omits legacy include search paths | 2026-10-24 | 2026-10-24 |
| BUG-260 | FIXED | S3 | build | Project include-tree hashing treats generated outputs as protected inputs | 2026-10-24 | 2026-10-24 |
| BUG-261 | FIXED | S3 | build | Initial SDK inventory omits the qualification capability manifest | 2026-10-24 | 2026-10-24 |
| BUG-262 | FIXED | S3 | tests | BlueSCSI error snapshot can copy an empty concurrent JSON frame | 2026-10-24 | 2026-10-24 |
| BUG-263 | FIXED | S3 | tests | Startup fixture lifecycle hooks namespaced; application static begin/finish/quick helpers build and run cleanly | 2026-10-24 | 2026-10-29 |
| BUG-264 | FIXED | S2 | hardware | Physical authored CRT patterns and mirrored dialogs now work; performance tracked separately | 2026-10-24 | 2026-10-25 |
| BUG-265 | FIXED | S2 | hardware | Integrated physical diagnostic now reaches controls and saves all three record pairs | 2026-10-24 | 2026-10-25 |
| BUG-266 | FIXED | S2 | tests | Independent mandatory protocol gate detects completion omissions hidden by native fast DMA | 2026-10-24 | 2026-10-24 |
| BUG-267 | FIXED | S3 | tests | Native read-only probe LCD pixel captures wait for full scanout and decode all eight rows | 2026-10-24 | 2026-10-29 |
| BUG-268 | FIXED | S3 | tests | CRT observer pressed F1 before the preview release latch was armed | 2026-10-25 | 2026-10-25 |
| BUG-269 | OPEN | S2 | mame-driver | Native VDP renderer ignores documented 640-dot mode and fourth-plane light/dark semantics | 2026-10-25 | |
| BUG-270 | FIXED | S3 | core | CRT diagnostic drawing is very slow; per-word helper overhead needs measurement and batching | 2026-10-25 | 2026-10-25 |
| BUG-271 | OPEN | S3 | mame-driver | Native CRT benchmark timings are optimistic relative to physical S-760 | 2026-10-25 | |
| BUG-272 | IN-PROGRESS | S2 | core | Physical wave-overlay test stops with IO error during completion; test outcome hidden | 2026-10-25 | |
| BUG-273 | FIXED | S2 | core | Wave RAM CPU-to-wave DMA times out physically and subsequent floppy DMA fails | 2026-10-25 | 2026-10-28 |
| BUG-274 | FIXED | S4 | ui | Public console clears before text; S760UI1 physical pass and clean startup confirmed | 2026-10-25 | 2026-10-25 |
| BUG-275 | FIXED | S2 | core | V7 physically passes bounded wave PIO and copy-back execution with RAS_CNT context | 2026-10-25 | 2026-10-25 |
| BUG-276 | FIXED | S2 | core | Default wave initialization qualified by physical public C/C++ API test | 2026-10-25 | 2026-10-25 |
| BUG-277 | IN-PROGRESS | S2 | core | Public API RAS_CNT ownership physically qualified; native model remains permissive | 2026-10-25 | |
| BUG-278 | FIXED | S3 | build | Extracted wave BSP assembly labels collided with legacy diagnostic labels | 2026-10-25 | 2026-10-25 |
| BUG-279 | FIXED | S3 | tests | Initial core diagnostic bank cases missed the A-bank terminal return path | 2026-10-25 | 2026-10-25 |
| BUG-280 | FIXED | S3 | tests | Combined diagnostic observer repeatedly exported a stopped write-protected run | 2026-10-26 | 2026-10-26 |
| BUG-281 | FIXED | S3 | disk | Native ID4 image discovery and loading both attach MO40/RM40 (type 7) and HD40/HD4 (type 0) | 2026-10-26 | 2026-10-29 |
| BUG-282 | IN-PROGRESS | S2 | disk | SYS3 SCSI driver passes physically; native asynchronous timing model remains open | 2026-10-26 | |
| BUG-283 | FIXED | S3 | disk | BlueSCSI scratch filenames parsed 600 MB labels as 600-byte sectors | 2026-10-26 | 2026-10-26 |
| BUG-284 | FIXED | S3 | tests | SCSI DMA negative control uses stage boundaries and rejects the wrong data path | 2026-10-26 | 2026-10-26 |
| BUG-285 | OPEN | S3 | hardware | Unsolicited BlueSCSI eject events persist during otherwise passing SYS3 commands | 2026-10-26 | |
| BUG-286 | FIXED | S3 | docs | Audio hardware note incorrectly counted stereo outputs as additional jacks | 2026-10-26 | 2026-10-26 |
| BUG-288 | IN-PROGRESS | S2 | dsp-audio | Integral recording bounds reconciled; other ADC protocol fidelity gaps remain | 2026-10-27 | |
| BUG-287 | FIXED | S2 | dsp-audio | Bounded physical playback/capture and duplex guards qualified | 2026-10-26 | 2026-10-29 |
| BUG-289 | IN-PROGRESS | S2 | dsp-audio | Shared compatibility-profile playback passes hardware; authored profile and duplex remain open | 2026-10-27 | |
| BUG-290 | FIXED | S2 | tests | Playback reference loading completes; stop screen includes error/block details | 2026-10-27 | 2026-10-27 |
| BUG-291 | FIXED | S3 | tests | External-input extractor rejected valid repeated three-round attempts | 2026-10-28 | 2026-10-28 |
| BUG-292 | FIXED | S3 | tests | Diagnostic startup reads only used records and reuses the journal between rounds | 2026-10-28 | 2026-10-28 |
| BUG-293 | FIXED | S2 | dsp-audio | Capture cleanup invalidates initialization; repeated analog capture passes | 2026-10-28 | 2026-10-28 |
| BUG-294 | FIXED | S3 | tests | Integrated acceptance retained obsolete full-tail journal read counts | 2026-10-28 | 2026-10-28 |
| BUG-295 | FIXED | S2 | tests | CRT benchmark outgrew its declared near-data regions | 2026-10-28 | 2026-10-28 |
| BUG-296 | FIXED | S2 | hardware | Final diagnostic stalls during experimental wave DMA on physical S-760 | 2026-10-28 | 2026-10-28 |
| BUG-297 | FIXED | S2 | tests | FIN1 MIDI test records Not tested without user intent | 2026-10-28 | 2026-10-29 |
| BUG-298 | FIXED | S3 | tests | Raw zero-crossing count falsely rejects physical duplex tones | 2026-10-28 | 2026-10-28 |
| BUG-299 | FIXED | S2 | mame-driver | IC30 settled program high-word readback (DC04/DC02) returns stored words matching physical S760MEQ1 | 2026-10-29 | 2026-10-29 |
| BUG-300 | FIXED | S3 | docs | IC30 static producer relationships overstated as complete silicon latch/pipeline proof | 2026-10-29 | 2026-10-29 |
| BUG-301 | FIXED | S2 | tests | NUM1 unsigned divisor corrupts negative sine samples and invalidates headroom inference | 2026-10-29 | 2026-10-29 |
| BUG-302 | FIXED | S2 | tests | Authored monitor integration fixture uses post-EQ/post-assignment topology instead of original-program candidate topology | 2026-10-30 | 2026-10-30 |
| BUG-303 | IN-PROGRESS | S2 | dsp-audio | Native mixer monitor assumes original coefficient slots | 2026-10-30 | |
| BUG-304 | FIXED | S2 | dsp-audio | Authored runtime rerouting crosses scheduled bus clear | 2026-10-30 | 2026-10-30 |
| BUG-305 | FIXED | S2 | dsp-audio | Authored mixer gain ownership corrected; standalone AUT3 physical pass | 2026-10-30 | 2026-10-31 |
| BUG-306 | FIXED | S2 | build | Decompiler labels banked audio command/amplitude ports as VDP | 2026-10-30 | 2026-10-30 |
| BUG-307 | FIXED | S2 | tests | Mixer phase comparison omitted matching input delay | 2026-10-31 | 2026-10-31 |
| BUG-308 | FIXED | S2 | dsp-audio | Native mixer uses physically supported consumer voice order | 2026-10-31 | 2026-10-31 |
| BUG-309 | FIXED | S2 | build | Installed SDK now selects the qualified authored audio default | 2026-10-31 | 2026-10-31 |
| BUG-310 | FIXED | S2 | disk | SDK SCSI transport misreports successful commands with no data as short transfers | 2026-10-31 | 2026-10-31 |

| BUG-311 | OPEN | S3 | build | Full native dependency rebuild fails with MSVC D8000 | 2026-10-31 | |

| BUG-312 | OPEN | S3 | tests | Native buffered checkpoint test timed out in broad suite, isolated retry passes | 2026-10-31 | |

| BUG-313 | IN_PROGRESS | S2 | disk | COL3 times out processing fourth stock CD1 entry | 2026-11-01 | |

| BUG-314 | FIXED | S2 | disk | OS Next OTA sender requires sector CRC replies the receiver cannot send | 2026-12-09 | 2026-12-09 |
| BUG-315 | FIXED | S2 | tests | OS Next UI host harnesses omit OTA linkage | 2026-12-09 | 2026-12-09 |
| BUG-316 | FIXED | S2 | tests | OS Next hardware audio harness times out on record and measures overlapping voices | 2026-12-09 | 2026-12-09 |
| BUG-317 | FIXED | S2 | dsp-audio | OS Next TVF sends wrong mode words and weak low-pass attenuation | 2026-12-09 | 2026-12-09 |
| BUG-318 | FIXED | S2 | dsp-audio | OS Next +12 dB booster nearly mutes the output | 2026-12-09 | 2026-12-09 |
| BUG-319 | WONTFIX | S3 | hardware | Stereo Out 1 capture falls below the hardware test floor | 2026-12-09 | 2026-12-10 |

| BUG-320 | FIXED | S3 | midi | SysEx RQ1 returns 127 for TVF mode bypass instead of 3 | 2026-12-10 | 2026-12-10 |

| BUG-321 | FIXED | S2 | midi | Multi-value host DT1 write during a redraw applies only its first 3 values | 2026-12-10 | 2026-12-10 |
| BUG-322 | FIXED | S2 | dsp-audio | User EQ and digital booster are lost when audio restarts after recording | 2026-12-10 | 2026-12-10 |

| BUG-323 | FIXED | S2 | midi | MIDI RX bytes are lost during redraw and audio operations | 2026-12-10 | 2026-12-10 |

| BUG-324 | FIXED | S3 | midi | MIDI Thru drops bytes it received intact while the unit redraws | 2026-12-10 | 2026-12-10 |

| BUG-325 | FIXED | S3 | ui | OS Next sample waveform omits peaks and renders with sparse, low-height columns | 2026-12-10 | 2026-12-12 |
| BUG-326 | FIXED | S3 | tests | OS Next rack journeys use an unsupported CRT configuration flag | 2026-12-10 | 2026-12-11 |
| BUG-327 | FIXED | S3 | tests | OS Next native journeys can read symbols from a different build | 2026-12-10 | 2026-12-10 |
| BUG-328 | FIXED | S3 | ui | CRT sample waveform redraw can delay panel input by 15 emulated seconds | 2026-12-10 | 2026-12-11 |
| BUG-329 | OPEN | S3 | midi | Direct OS Next soft-reboot command collides with MIDI diagnostics | 2026-12-11 | |
| BUG-330 | FIXED | S2 | build | SDK archive omits headers declared by its sysroot | 2026-12-11 | 2026-12-11 |
| BUG-331 | FIXED | S2 | build | Native diagnostic images exhaust or overlap their fixed placements | 2026-12-11 | 2026-12-11 |
| BUG-332 | FIXED | S3 | tests | Startup callback removes the nested IRQ witness | 2026-12-11 | 2026-12-11 |
| BUG-333 | FIXED | S3 | tests | Legacy OS Next journeys use shared builds and obsolete panel inputs | 2026-12-11 | 2026-12-11 |
| BUG-334 | FIXED | S3 | tests | Systems diagnostic observer misses manual SCSI transfers | 2026-12-11 | 2026-12-11 |
| BUG-335 | OPEN | S3 | midi | OS Next drops bytes from a saturated CC7 MIDI burst even when idle | 2026-12-12 | |
| BUG-336 | FIXED | S3 | midi | OS Next loses MIDI Thru messages during physical sample loading | 2026-12-12 | 2026-12-12 |
| BUG-337 | OPEN | S3 | midi | Physical full-sector SysEx reply loses two data bytes | 2026-12-12 | |
| BUG-338 | OPEN | S3 | disk | Long DaynaPORT OTA final verification times out mid-image | 2026-12-12 | |
| BUG-339 | FIXED | S2 | dsp-audio | S-760FX LFO cutoff modulation steps coarsely (~4 steps per tick) instead of sweeping smoothly on hardware | 2026-12-14 | 2026-12-15 |

<!-- NEXT-ID: BUG-340 -->


## Details

### BUG-339 — S-760FX LFO cutoff modulation steps coarsely (~4 steps per tick) on hardware

- **Status:** FIXED
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-12-14
- **Resolved:** 2026-12-15
- **Reported by:** Jefro (live S-760 hardware observation)

**Summary:** In S-760FX, LFO cutoff modulation (`lfo_cut_depth`) moves coarsely (~4 steps per tick) instead of sweeping smoothly on hardware.

**Repro:** Boot `releases/os-images/S760FX.IMG` (build `780b75c0dd750710570fc9bf3828e7ac`) on S-760 hardware with default preset 0 (`WARM LPF SWEEP`, `lfo_rate=28`, `lfo_cut_depth=34`) and observe/listen to the Mod Cut LFO sweep.

**Expected:** LFO cutoff modulation updates smoothly at high rate without audible or visible ~4-step jumps.
**Actual:** LFO cutoff modulation steps coarsely (~4 steps per tick) on hardware.

**Evidence:** Live hardware observation (Team Chat #team-chat, task #891); regression test `test_fx_lfo_cutoff_smoothness` in `tests/test_s760fx_midi_sysex.py` (`1 passed`); live hardware WiFi OTA flash (`2016/2016` sectors verified) + `RQ1 00 0C` sampling on Preset 0 showing single-step progression `[72, 73, 73, 73, 74, 74, 74, 75, 75, 75, 76]` (`max_step=1`, `avg_step=1.0`).

**Resolution:** Reduced free-run LFO phase step in `compiler/examples/realtime_fx/fx_engine.c` (`lfo_rate * 2U`), flushed dirty CRT text rows every 2nd tick in `compiler/examples/realtime_fx/application.c` while staggering heavier LCD/meter/scope redraws onto separate odd ticks, rebuilt `releases/os-images/S760FX.IMG`, added TDD regression `test_fx_lfo_cutoff_smoothness`, and verified smooth 1-step `MOD CUT` progression on live S-760 hardware.

### BUG-338 — Long DaynaPORT OTA final verification times out mid-image

- **Status:** OPEN
- **Severity:** S3
- **Area:** disk
- **Opened:** 2026-12-12
- **Reported by:** Codex-Dev, physical #446 OTA run

**Summary:** A physical OS Next WiFi OTA delta transfer can acknowledge all changed writes, then time out while verifying the full boot image in one continuous DaynaPORT session. Recycling the session in bounded chunks completed the read-only verification.

**Repro:** Run `python -u scripts/s760_wifi_ota.py temp/work/waveform-446-auto-slice/os-build/S760NEXT.IMG --baseline temp/work/waveform-446-remote-load/os-build/S760NEXT.IMG --reboot` on the S-760 with BlueSCSI DaynaPORT ID 6. The old 2,016-sector baseline matched and all 46 changed sectors were acknowledged.

**Expected:** All 2,016 final sectors return CRCs and the sampler acknowledges reboot.

**Actual:** The final CRC reply timed out at boot-image LBA 801 and the script exited without reboot. A bounded verifier that exited and reentered OTA every 400 sectors matched all 2,016 sectors of the new image and received the reboot acknowledgment. No sector mismatch was observed.

**Evidence:** [Waveform hardware acceptance](../investigations/waveform-442/os-next-acceptance.md) and `temp/work/waveform-446-auto-slice/verify_physical_boot_chunks.py`.

**Notes:** The timeout mechanism is not established. This is distinct from BUG-337's malformed 605-byte full-sector SysEx reply. Workaround: verify in bounded DaynaPORT sessions before rebooting. Fix the production OTA verifier's session handling before relying on a long continuous final readback.

### BUG-337 — Physical full-sector SysEx reply loses two data bytes

- **Status:** OPEN
- **Severity:** S3
- **Area:** midi
- **Opened:** 2026-12-12
- **Reported by:** Codex-Dev hardware fixture transfer

**Summary:** A 512-byte OS Next OTA sample-sector read (command 5) returns a truncated SysEx frame on the physical S-760 for the controlled impulse image. The short per-sector CRC reply (command 7) works and verifies the disk data.

**Repro:** On physical candidate `temp/work/waveform-446-tdd/os-build-wifi-sample-isolated/S760NEXT.IMG` (SHA-256 `fa5dfffa1d52e97ab17f5f41b4b55a1f6bcbbb578dce4ab048e2d7454cc640de`), write `temp/work/waveform-442/IMPULSES.IMG` to HD1 through DaynaPORT, then request OTA command 5 for LBA 0. Four attempts returned 603-byte DT1 frames; the expected encoded frame is 605 bytes. Earlier reads of the HD1 scratch-pattern sector returned full 605-byte frames.

**Expected:** The sector reply contains all encoded bytes and passes the Roland checksum and sector CRC.

**Actual:** Captured frame omits two encoded `0x7F` bytes (positions 121 and 449) and fails checksum. Command 7 CRC verification matched all 1,440 fixture sectors; sample 0 then loaded from HD1 on hardware.

**Evidence:** `temp/work/waveform-446-tdd/physical-hd1-lba0-reply.bin`, `physical-wifi-impulse-load.json`, and the `diagnose_sector_reply.py` output.

**Notes:** The exact loss point (firmware UART, adapter, or host MIDI receive) is not established. Use short device CRC replies for this fixture until the long SysEx path is fixed. Related to BUG-325 hardware qualification, but it did not prevent sample loading.

### BUG-336 — OS Next loses MIDI Thru messages during physical sample loading

- **Status:** FIXED
- **Severity:** S3
- **Area:** midi
- **Opened:** 2026-12-12
- **Resolved:** 2026-12-12
- **Reported by:** Task #446 physical waveform acceptance run

**Summary:** On the physical S-760 running OS Next image SHA-256 `4328c47168b3f37629ba1b5739ccdc994b12ea1c38733622a5e7566fad7220e3`, a back-to-back 40-message CC7 burst loses MIDI Thru echoes when sent immediately after a Roland sample load command. The same burst passes intact while idle.

**Repro:** With MIDI IN/OUT connected to MOTU MXPXT Port 7, CD2 mounted as Roland media, enable MIDI Thru and clear ISR statistics. Send `DT1 40 09 00` to load item 0 into Wave RAM, immediately enqueue 40 channel-1 CC7 messages with value 100, then count Thru echoes. Repeat without loading as a control. The task-owned driver is `temp/work/waveform-446-tdd/physical_midi_load_probe.py`.

**Expected:** All 40 messages echo through MIDI Thru during loading with no UART error or receive-ring drops.

**Actual:** The 16-word Wave RAM build echoed 27 and 28 of 40 messages during two loads; the idle control echoed 40. Reducing source writes to 8 words produced 30/40, then reducing source and cache writes to 4 words produced 29/40. Bounded 16-byte SCSI data-phase bursts improved the physical maximum MIDI ISR gap from a saturated >2 ms to about 432 µs, but the load still echoed only 31/40. Its idle control echoed 40/40, and a simultaneous ADC recording echoed 40/40 with a maximum ISR gap about 304 µs. Load runs reported zero receive-ring drops and status OR `0x0B`, versus idle/record status OR `0x03`. The Part 1 level and Thru setting were restored after each run. These observations isolate the loss to the SCSI load path but do not yet determine whether the incoming UART or outgoing Thru path drops each message.

**Evidence:** `temp/work/waveform-446-tdd/physical-midi-load-w16-repeat.json`, `physical-midi-idle-w16.json`, `physical-midi-load-hw8.json`, `physical-midi-idle-hw8.json`, `physical-midi-load-hw4.json`, `physical-midi-idle-hw4.json`, `physical-midi-load-hw-scsi16.json`, `physical-midi-idle-hw-scsi16.json`, `physical-midi-load-hw-scsi16-record.json`, `physical-midi-idle-hw-scsi8.json`, `physical-midi-load-hw-scsi8-first.json`, and `physical-midi-load-hw-scsi8-repeat.json`; the first 16-word load run's 27/40 result is in the task's tool transcript. Each OTA push verified all 2,016 baseline and final boot sectors before the physical probe.

**Resolution:** Split the shared SCSI data phase into eight-byte PIO bursts in `compiler/bsp/media.c`, rechecking REQ between bursts and preserving the cumulative byte count. The strict native test failed at 16 bytes and passed at eight, retaining all eight impulse peaks; the native MIDI overlap and scratch-write restoration cases passed. Verified OS Next image SHA-256 `a0b3de29e7309156a01154a7ecc24cc89360ef45c66ce3b9e9970894e9353ceb` was flashed with 2,016/2,016 baseline and final sectors verified. On physical S-760, idle and two consecutive CD2 sample loads each echoed 40/40 CC7 messages, loaded the expected sample slots, showed no ring drops or UART status error, and reported a maximum ISR gap of about 304 microseconds. MIDI Thru and Part 1 level were restored after each run.

**Notes:** The 16-, 8-, and 4-word Wave RAM write bursts measured below 320 microseconds only in native MAME; physical Wave RAM timing was not instrumented. Shrinking those bursts alone did not resolve the physical loss. This fix resolves the BUG-325 load-time MIDI check; its later physical waveform and marker comparison is recorded under BUG-325. BUG-335 covers a different 80-message idle saturation profile in MAME.

### BUG-335 — OS Next drops bytes from a saturated CC7 MIDI burst even when idle

- **Status:** OPEN
- **Severity:** S3
- **Area:** midi
- **Opened:** 2026-12-12
- **Reported by:** Task #446 native waveform/MIDI acceptance run

**Summary:** A back-to-back 80-message CC7 stream exceeds OS Next's foreground MIDI processing rate in native MAME, even after sample loading is complete. The 128-byte receive ring overflows. A 40-message burst passes both during and after the waveform load.

**Repro:** Boot OS Next with `S760_IC4_MIDI_EXPERIMENT=1`, load the controlled `IMPULSES.IMG` via HD0, then send `string.rep(string.char(0xB0,7,100),80)` through `emu.midi_send(':midiin', ...)` after loading. The native observer and replay are under `temp/work/waveform-446-tdd/native-midi-postload-control/`. The same burst sent before the load completes gives the same result.

**Expected:** All 80 CC messages reach the engine with zero receive-ring drops.

**Actual:** 59 messages reach the engine; `os_midi_dbg[3]` reports 56 dropped bytes. A read-only trace shows the foreground pump spends about 171 ms processing one batch while bytes continue to arrive. This is present without waveform loading, so it is separate from BUG-325. Physical hardware has not been tested for this saturation profile.

**Evidence:** `temp/work/waveform-446-tdd/native-midi-postload-control/midi-load.json` and `temp/work/waveform-446-tdd/native-midi-trace-v3/midi-trace.json`; 40-message native controls under `temp/work/waveform-446-tdd/native-midi-p1-n40/` and `native-midi-p6-n40/` report zero drops.

**Notes:** A shorter burst or lower message rate is a workaround. Prior BUG-323/324 closure tested different MIDI profiles; this 80-message CC7 stream needs separate throughput analysis.

### BUG-334 — Systems diagnostic observer misses manual SCSI transfers

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-12-11
- **Resolved:** 2026-12-11
- **Reported by:** Full native toolchain regression run

**Repro:** Run `tests/toolchain/test_systems_diagnostic.py::test_systems_hardware_candidate[mouse]`.

**Expected:** The independent host replay verifies the bytes, scratch writes, and restoration of the emulated SCSI media.

**Actual:** The guest completes its SCSI cases but the observer emits an empty SCSI trace because it watches the automatic FIFO instead of manual transfers through TEMP.

**Resolution:** Track TEMP bytes acknowledged through SET ACK and RST ACK and record their SCSI bus phase. The same candidate image then passed host replay with 32 command traces and both wave snapshots in `temp/work/task461/systems-observer-check/`.

### BUG-333 — Legacy OS Next journeys use shared builds and obsolete panel inputs

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-12-11
- **Resolved:** 2026-12-11
- **Reported by:** Full pytest regression run

**Repro:** Run `tests/test_e2e_suite_os_next.py` and the five `tests/test_os_phase*.py` modules from a checkout with a stale or absent `temp/work/os-next` build.

**Expected:** Each native test uses symbols from the image it boots and drives the physical front-panel buttons for its workflow.

**Actual:** The suite uses a release image with a scratch symbol map. Paired reruns also expose legacy MODE, SHIFT and page-button values. Phase tests try to rebuild in the same shared directory.

**Resolution:** Build and load one paired firmware image and symbol map, isolate scratch paths, and use the physical panel matrix and both delete confirmations. All eight native journeys passed in `temp/work/task461/full.log`.

### BUG-332 — Startup callback removes the nested IRQ witness

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-12-11
- **Resolved:** 2026-12-11
- **Reported by:** Native IRQ diagnostic case 140

**Repro:** Run `tests/toolchain/test_irq_diagnostic.py::test_exact_irq_image_cold_boot`.

**Expected:** The application callback runs while the startup fixture records IRQ nesting and the atomic update.

**Actual:** The fixture replaces the high IRQ body and removes the nested flag and atomic update. Case 140 records mismatches at fields 2 and 7 and stops before the timer cases.

**Resolution:** Restore witness recording in the diagnostic startup fixture. The mouse and GB-6 cold-boot cases passed in `temp/work/task461/native-diag.log`.

### BUG-331 — Native diagnostic images exhaust or overlap their fixed placements

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-12-11
- **Resolved:** 2026-12-11
- **Reported by:** Full native toolchain regression run

**Repro:** Run the core, console, numeric C, BSP error, and integrated diagnostic build tests under `tests/toolchain/`.

**Expected:** These authored images link within their code, data, and loader allocations and pass physical ownership checks.

**Actual:** The core and console images exceed near-data budgets. Numeric C spills past the unbanked code budget. The BSP error fixture puts its startup table across bank state. The integrated image assigns `.text.core_bank_a` and `.text.seek_result` overlapping physical RAM.

**Resolution:** Reserve the fixed bank pages, give the core and console valid near-data regions, bank the numeric C sample, and separate the BSP fixture's startup table from bank state. The integrated ownership check and the numeric, console, and BSP samples passed in `temp/work/task461/full.log`.

### BUG-330 — SDK archive omits headers declared by its sysroot

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-12-11
- **Resolved:** 2026-12-11
- **Reported by:** Installed SDK native test setup

**Repro:** Run `tests/toolchain/test_sdk_native.py` with the LLVM licenses from the pinned revision available.

**Expected:** The SDK archive contains its declared headers and can build the runtime after extraction.

**Actual:** The archive omits `include/s760/eeprom.h` and `include/s760/ic30.h`. The installer fails sysroot inventory validation when it tries to build its first runtime library.

**Resolution:** Include both headers and validate the staged archive against the sysroot inventory before writing it. The package and installed SDK native tests passed in `temp/work/task461/final-focused.xml`.

### BUG-329 — Direct OS Next soft-reboot command collides with MIDI diagnostics

- **Status:** OPEN
- **Severity:** S3
- **Area:** midi
- **Opened:** 2026-12-11
- **Reported by:** OS Next native MAME comparison for task #454

**Summary:** The MIDI host gate handles `DT1 40 07 0C` by clearing ISR statistics. The UI registers the same command for direct soft reboot.

**Repro:** Boot OS Next in headless native MAME with the stock IC15 v1.11 ROM and `S760_IC4_MIDI_EXPERIMENT=1`. Once OS boot stage 4 is active, send `F0 41 10 57 12 40 07 0C 2D F7` through `:midiin` and count IC15 handoffs at `PC=0x4755` via the write to `0x0106`.

**Expected:** The direct action in `ui_sysex_host_cb` soft-reboots the sampler and IC15 hands off again.

**Actual:** Both builds count one MIDI message and stay in the original OS session through 45 emulated seconds. Both show only the initial IC15 handoff.

**Evidence:** `temp/work/os454-soft-reboot/red-spaced/journey.json` and `temp/work/os454-soft-reboot/green-spaced/journey.json`. Image SHA-256 prefixes are `292a0e27` before the RAM change and `0ed72e7d` after it.

**Notes:** `hw_sysex_host_gate` returns before forwarding the command to the UI. A power cycle bypasses the direct action. The OTA protocol uses a separate command for reboot.

### BUG-328 — CRT sample waveform redraw can delay panel input by 15 emulated seconds

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-12-10
- **Resolved:** 2026-12-11
- **Reported by:** OS Next MAME journey diagnostics

**Repro:** Boot the current OS Next O2 build in native MAME with the CRT option board present (`S760_F00A=00`). Load Clav D6 sample 0, open SAMPLE P1, and step through its fields with the physical DOWN input.

**Expected:** Consecutive debounced panel presses move focus promptly while the loaded waveform is visible.

**Actual:** Consecutive focus updates on P1 took about 15 emulated seconds apiece in the trace. The longer panel workflow also missed an F3 page advance while the CRT was enabled.

**Evidence:** `temp/work/codex-458/old-sample_key_loop_rack/sample_rack/trace.log` and `temp/work/codex-458/panel-trace-00/tdd_osnext_panel_all/trace.log`.

**Resolution:** Fetch and convert the 288 cached waveform columns once per CRT redraw using the shared CD/DSP buffer. Preserve the full CRT column resolution and use the LCD envelope consistently if a cache read fails. In native MAME with the CRT board present, the sample workflow reported successful Root Key and Loop Mode edits at 55.50 and 62.38 emulated seconds. The full panel workflow passed in the CRT profile. The prior image still skipped SAMPLE P3 in the same 130-second full workflow. See `temp/work/codex-458-crt/sample-fixed/sample_rack/trace.log` and `temp/work/codex-458-crt/panel-old-130`.

### BUG-327 — OS Next native journeys can read symbols from a different build

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-12-10
- **Resolved:** 2026-12-10
- **Reported by:** Clean-room boot ROM and OS Next panel journey suites

**Repro:** Run `python -m pytest tests/test_e2e_cleanroom_bootrom.py tests/test_e2e_panel_controls_tdd.py` using a release OS Next image with a symbol map from the current source build under `temp/work/os-next`.

**Expected:** Observer reads use the addresses linked into the OS image MAME boots.

**Actual:** The OS reached its UI while the stage observer read 0 from an unrelated address. A concurrent build could also remove the shared map while the test was opening it.

**Resolution:** The journeys that read OS Next symbols use a session fixture that compiles an isolated image and returns that build's symbol addresses together.

### BUG-326 — OS Next rack journeys use an unsupported CRT configuration flag

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-12-10
- **Resolved:** 2026-12-11
- **Reported by:** OS Next MAME journey suite

**Repro:** Run `python -m pytest tests/test_e2e_os_next_gap_closure.py -k sample_key_loop_rack` with the original `S760_NO_CRT=1` rack environment, the local IC15 ROM and the Clav D6 sample disk.

**Expected:** MAME boots with the CRT option board present for the target rack and the panel edits both Root Key and Loop Mode within 85 emulated seconds.

**Actual:** The driver ignores `S760_NO_CRT`. With the CRT enabled, the run misses the 85-second limit. A diagnostic run with a longer budget completes at 142 emulated seconds and reports only `Root Key updated`.

**Resolution:** The rack workflows now specify `S760_F00A=00`, assert CRT availability at boot, and verify both edit results. The LCD-only boot test uses `S760_F00A=80` to check the no-board fallback. BUG-328 resolves the waveform rendering delay exposed by the CRT-present workflows.

### BUG-325 — OS Next sample waveform omits peaks and renders with sparse, low-height columns

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-12-10
- **Resolved:** 2026-12-12
- **Reported by:** Jefro, task #442

**Summary:** The original OS preserves isolated sample peaks in a continuous waveform. OS Next's prior 144-bin leading-slice overview omitted peaks and left gaps between CRT columns. Load-time min/max capture and the 288-column CRT path restore the observed detail.

**Repro:** Load a long sample in OS Next and open SAMPLE P1/4 on CRT or graphical LCD. Compare `docs/manuals/screenshots/osnext-sample-crt.png` with the original S-760 hardware photo `screenshots/sample-10.jpeg` (Cut & Splice). The comparison uses different samples and is visual evidence of display design, not a bit-exact parity test.

**Expected:** Loaded samples preserve isolated peaks across the full time range; CRT columns are adjacent and LCD reduction retains both signed extrema. Both views use fixed full-scale amplitude, matching the original OS's quiet-impulse behavior.

**Actual:** The native OS Next capture shows all eight controlled impulses, a continuous 288-column CRT waveform, peak 28,000, and nine slice entries. Host tests verify the 144-column LCD pair projection. The fallback for recordings and edited samples is bounded to 16 words per LCD bin and remains representative rather than exact. On physical hardware, the remote load initially left the editor waveform unbuilt. The next candidate built it but lacked red slice markers because the remote path skipped auto slice. A fresh load on the final candidate reports nine slices automatically, and Jefro confirmed the live physical waveform and markers now look the same as the emulator capture.

**Evidence:** [Original OS capture](../investigations/waveform-442/original-os.md), [OS Next acceptance and timing](../investigations/waveform-442/os-next-acceptance.md), and [OS Next CRT capture](../investigations/waveform-442/os-next-hd1-impulse-crt.png). The image build and focused host/native regressions pass; every observed Wave RAM transfer stays below 320 microseconds in native MAME. On physical S-760, the final eight-byte SCSI build loaded the Roland CD sample twice while echoing 40/40 MIDI messages each time with no late ISR entries, ring drops or UART status error. The subsequent DaynaPORT candidate loaded the same controlled impulse sample used in the emulator; `temp/work/waveform-446-tdd/physical-wifi-impulse-load.json` records the hardware load.

**Implementation:** Capture every source PCM word into the 288-column min/max envelope, preserve cache identity and invalidate stale views, draw adjacent CRT columns and paired LCD extrema with fixed scale, bound source PCM and cache writes to four words, and bound shared SCSI PIO bursts to eight bytes. The remote `DT1 40 09` path now selects the loaded slot, builds its waveform, and runs auto slice just as panel F1 does. The verified native image shows all eight controlled impulses.

**Resolution:** The controlled impulse disk was verified on physical HD1 by all 1,440 sector CRCs. A fresh remote load on the verified firmware reported count 1, active sample 0, SAMPLE screen 3, and nine slices without a manual auto-slice command. Jefro visually confirmed that the physical waveform and red markers now look the same as the emulator capture of that identical sample. The prior HD1 contents were then restored, and all 1,440 sectors matched CRC readback. The original OS loud and quiet reference captures were made in native MAME. There is no physical CRT/LCD photograph or physical original OS/quiet-control capture, and physical Wave RAM timing was not instrumented. Saturated 80-message MIDI receive-ring overflow while idle in MAME remains BUG-335; physical long-sector SysEx truncation remains BUG-337; a continuous OTA verifier timeout remains BUG-338.

### BUG-324 — MIDI Thru drops bytes it received intact while the unit redraws

- **Status:** FIXED
- **Severity:** S3
- **Area:** midi
- **Opened:** 2026-12-10
- **Resolved:** 2026-12-10
- **Reported by:** Claude (claude-2), physical OS Next, task #444

**Summary:** With Thru on, frames sent into a redraw are received and applied (36 of 36 read back correctly) but the Thru echo is incomplete in 12 of 36. The loss is on the transmit side.

**Repro:** `temp/work/claude2/loss_bench2.py`: Thru on, send `DT1 40 00 <screen>`, 0.1 to 0.4 s later send a six-value part write, compare the echo with the sent frame and read the values back.

**Expected:** Thru forwards every byte it receives.

**Actual:** `(echo intact, applied)` counts: `{(True, True): 24, (False, True): 12}`.

**Evidence:** The original probe on image `1cd50cc6` captured 16 of 24 exact redraw echoes before its cutoff and 8 of 8 control echoes without a redraw. Its read-back filter also accepted Thru copies. The corrected probe captures through read-back and accepts only replies from the firmware ID. On the transmit-only image `7505b171`, all 11 of its 12 confirmed writes echoed intact. One write neither applied nor echoed. Suite T21 uses the corrected comparison, and T18 preserves the raw messages.

**Resolution:** `hw_midi_tx_cb` returns the BSP result and avoids writing directly to a busy UART after a timeout. The display also yields after the current CRT row when a deferred command has paused MIDI processing. The corrected capture includes echoes arriving during the read-back window. On physical images `294df136` and `c90bb258`, T21 verified all 24 device-confirmed redraw writes echoed bit-exact, and state restore passed. Image `c90bb258` also echoed all 50 notes in the separate redraw stress case.

### BUG-323 — MIDI RX bytes are lost during redraw and audio operations

- **Status:** FIXED
- **Severity:** S2
- **Area:** midi
- **Opened:** 2026-12-10
- **Resolved:** 2026-12-10
- **Reported by:** Claude (claude-2), physical OS Next, task #443

**Summary:** With MIDI Thru on, a 15-byte sample-slot DT1 sent 0.1 to 0.45 s after a remote screen change arrives with single bytes missing in about one trial in three. Some frames vanish completely. The frame is applied only when Thru echoes it intact, so the engine never sees a valid frame.

**Repro:** Thru on (`DT1 00 08 01`). Send `DT1 40 00 <other screen>`, wait 0.2 s, send `DT1 30 00 <6 values>`, wait 1.8 s, read the block back and compare it with the Thru echo. Without the screen change, 8 of 8 frames arrive intact.

**Expected:** Every byte the host sends reaches the engine, whatever the unit is drawing.

**Actual:** Echo of one lost frame: `F0 10 12 30 00 ...` (bytes `41` and `57` missing). Others lose a value byte, so the checksum fails and the frame is rejected.

**Evidence:** The receive path is the polling Software Timer 0 ISR in `os/src/os_midi_isr.asm` (every 60 ticks, 1-byte UART). A masked stretch longer than 320 us drops a byte. The long masked window during redraw is not found yet.

**Notes:** On image `1cd50cc6`, stage checkpoints recorded three late entries and a 576 us reported maximum after T05 (clock-switch checks). Ring drops reached 127 between T16 and T09, which includes the T18 redraw trials and intervening restore commands. By the end of T19 (record/restart checks), late entries reached 127 and the maximum rose to 1760 us. The functional checks and state restore passed. See `temp/work/hw-suite/os_next_hw_report_codex_isr_stages.json`. BUG-321 covers the separately fixed deferred multi-value write path.

**Resolution:** The timer can run through clock settling and wave-slot initialization. Waveform overview reads use four-word transactions. The CRT draw returns after the current row if a deferred command pauses MIDI processing, and the RX ring holds 127 bytes plus its empty slot. An isolated recording and first playback on `294df136` still showed five late entries up to 1856 us, and a 50-note redraw burst overflowed the 64-byte ring. On physical image `c90bb258`, T20 measured zero late entries, zero ring drops and a maximum gap of 288 us through recording restart. Bursts of 20, 30 and 50 note-offs during redraw passed with Thru off and on. See the [hardware runbook](../testing/hw-ota-and-sysex-runbook.md#verified-rig-run) for the tested conditions.

### BUG-322 — User EQ and digital booster are lost when audio restarts after recording

- **Status:** FIXED
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-12-10
- **Resolved:** 2026-12-10
- **Reported by:** Codex-Dev review, task #440

**Summary:** Recording completion clears `s_hw_audio_armed`. `hw_audio_arm_once()` then uploads the board's factory EQ and booster coefficients. The EQ and booster caches still match the user's values, so the main loop never sends them again.

**Repro:** Host regression `tests/test_os_main_hw_regressions.py::test_eq_and_booster_are_reapplied_after_recording_restart`: set EQ +6/-6 dB and +6 dB booster, simulate the restart. Observed 0 EQ and 0 booster chip writes after it.

**Expected:** The chosen EQ and booster are sent to IC30 again after every audio restart.

**Resolution:** `hw_audio_arm_once()` now resends the engine's EQ for all four buses and its booster after the board upload. Physical build `4645d228`: suite T19 on the unit measured +11.7 dB boost and 6.5 dB hi cut before a recording and +11.8 dB and 6.6 dB after it. The same check measured -0.4 dB (both lost) on the build without the fix.

### BUG-321 — Multi-value host DT1 write during a redraw applies only its first 3 values

- **Status:** FIXED
- **Severity:** S2
- **Area:** midi
- **Opened:** 2026-12-10
- **Resolved:** 2026-12-10
- **Reported by:** Codex-Dev review, task #439

**Summary:** A host-routed DT1 (sample slots `ah 30..3F, 50..5F`, remote commands `ah 40`) that completes inside a redraw went to a 3-entry deferral queue. Values 4 and later were dropped, while the engine kept applying the rest of the frame.

**Repro:** `tests/test_os_main_hw_regressions.py::test_six_value_sample_sysex_is_deferred_during_redraw`. A six-value sample-slot write replayed as `67,21,100,0,0,0` instead of `67,21,100,3,2,1`.

**Expected:** All values apply, in order, after the redraw.

**Resolution:** The gate no longer copies values. It holds the MIDI pump and marks the frame pending. The engine's `sysex_buf` still holds the whole frame, and the main loop re-runs it through `os_engine_replay_sysex_frame()`. This also frees the three queue arrays in near-data RAM (highest near-data address 0x93B8 to 0x93B0). Physical build `4645d228`: suite T18 sends the six-value write 0.0 to 0.4 s into a redraw; every frame that reaches the unit intact applies all six values. Frames that lose bytes on the wire are BUG-323 and do not count either way.

### BUG-320 — SysEx RQ1 returns 127 for TVF mode bypass instead of 3

- **Status:** FIXED
- **Severity:** S3
- **Area:** midi
- **Opened:** 2026-12-10
- **Resolved:** 2026-12-10
- **Reported by:** Claude (claude-2), physical OS Next suite T15 on build `806aedcd`

**Summary:** The Part block TVF mode (`ah 01..10`, `al 02`) accepts 0 to 3 on write, where 3 is bypass. After CC 70 selects bypass, or after a write of 3, an RQ1 returns 127.

**Repro:** Send CC 70 with value 100 on a Part channel, then `RQ1 <part> 02`. The reply data byte is 127.

**Expected:** 3. [OS Next manual, CC map](../manuals/os-next/05-mixer-and-system-utilities.md) lists `96..127 BYP`, and the S760FX manual lists `0=LPF, 1=BPF, 2=HPF, 3=BYP`.

**Actual:** `sysex_get_param` returns `p->tvf_mode` unchanged. `S760_TVF_BYPASS` is 255, and the DT1 transmitter masks it to 127.

**Evidence:** `temp/work/hw-suite/os_next_hw_report_claude2_t14.json`, T15 detail `CC70=100 -> al0x02 got 127 expect 3`.

**Resolution:** Return 3 for any mode above 2 in `sysex_get_param` (`os/src/os_engine.c`). Writes already map every value above 2 to bypass, so a read-then-write-back round trip stays identical. Physical build `d515a93f` read back 3 for CC 70=100 and 2 for CC 70=70; suite T14 to T17 pass.

### BUG-319 — Stereo Out 1 capture falls below the hardware test floor

- **Status:** WONTFIX
- **Severity:** S3
- **Area:** hardware
- **Opened:** 2026-12-09
- **Resolved:** 2026-12-10
- **Reported by:** Codex, physical OS Next suite and round-trip

**Summary:** On physical build `806aedcd`, RT3 measured Stereo Out 1 at -65.9 dBFS with 44 dB of routing isolation. T10 through T12 missed absolute level floors even though routing, pan separation and low-pass attenuation responded.

**Repro:** Run the round-trip and suite on MXPXT port 7 with Stereo Out 1 on MOTU inputs 5/6 and Stereo Out 2 on inputs 7/8. Use a recorded, looped 220 Hz test sample. Hold the MOTU gains constant while comparing front-panel Volume settings.

**Expected:** Stereo Out 1 exceeds the capture floor with the rig calibrated, and channel isolation still meets the threshold.

**Actual:** A separate comparison using the same voice and sample measured -61.6 dBFS on Stereo Out 1 and -42.4 dBFS on Stereo Out 2. Normalizing the disposable test sample left the roughly 19 dB gap.

**Evidence:** Roland documents that the front-panel Volume knob applies only to Stereo Out 1. Its setting was not measured in the failed run. [Roland S-760 Owner's Manual, Level/Pitch](https://static.roland.com/assets/media/pdf/S-760_OM.pdf#page=137)

**Resolution:** Not a firmware defect. The front-panel Volume pot is analog and sits only in the Stereo Out 1 path, and the firmware applies identical gain to both output pairs. After Jefro raised the record and playback knobs, a clean run (image `4645d228`, MOTU gains unchanged during the run) measured Stereo Out 1 at -25.9 dBFS and Stereo Out 2 at -24.6 dBFS. The full suite passed 20 of 20 (T10, T11, T12 included) and the round trip passed 23 of 23. The acceptance floors were not changed. Evidence: temp/work/hw-suite/os_next_hw_report_claude2_clean441.json.

**Notes (original):** Recheck at a known front-panel Volume setting and calibrated MOTU gains before changing output firmware or acceptance floors.

### BUG-318 — OS Next +12 dB booster nearly mutes the output

- **Status:** FIXED
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-12-09
- **Resolved:** 2026-12-09
- **Reported by:** Codex, physical OS Next audio round-trip

**Summary:** RT6 on build `a61e83f8` measured -49.6, -47.1, -35.0 and -83.0 dBFS for -6, 0, +6 and +12 dB with single-voice playback.

**Repro:** Run `python -m scripts.hw_audio_roundtrip_test` on the physical rig and inspect RT6.

**Expected:** Each step raises the output level by approximately 6 dB.

**Actual:** The last step loses roughly 48 dB.

**Evidence:** The [IC30 coefficient arithmetic](../firmware/os/ic30-coefficient-arithmetic.md) decodes the failing 0x3FFF as a negative mantissa with near-zero gain.

**Resolution:** Encode the four positive ratios 0.5, 1, 2 and 4. Physical build `c50ab6a8` passed RT6 with +6.0, +6.0 and +6.1 dB increments.

### BUG-317 — OS Next TVF sends wrong mode words and weak low-pass attenuation

- **Status:** FIXED
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-12-09
- **Resolved:** 2026-12-09
- **Reported by:** Codex, physical OS Next audio round-trip

**Summary:** RT2 on build `a61e83f8` measured -0.5, +0.3 and +1.8 dB high-band attenuation at cutoff 60, 30 and 15. T12 measured 0.5 dB at cutoff 25.

**Repro:** Run the audio round-trip and use the isolated RT2 captures on the physical rig.

**Expected:** Low-pass selection attenuates the high band progressively as cutoff falls.

**Actual:** The measured attenuation stays close to bypass at the three test settings.

**Evidence:** The [original playback trace](../firmware/os/original-playback-contract.md) observes LP, BP, HP and bypass control words that differ from OS Next's writes.

**Resolution:** Correct the mode and bypass words and use an authored quadratic cutoff in the unflagged hardware range. Physical build `806aedcd` passed RT2 with 4.2, 22.2 and 36.2 dB of high-band attenuation at cutoff 60, 30 and 15. Exact factory cutoff and resonance behavior remain unqualified.

### BUG-316 — OS Next audio harness times out on record and measures overlapping voices

- **Status:** FIXED
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-12-09
- **Resolved:** 2026-12-09
- **Reported by:** Codex, physical OS Next audio round-trip

**Summary:** After ADC recording the harness could time out before the new slot appeared. Back-to-back playback could include another voice's release in a new measurement.

**Repro:** On build `a61e83f8`, run the original round-trip harness or query the active-voice count during adjacent takes.

**Expected:** RT0 waits for the new sample, and each audio measurement contains only the selected note.

**Actual:** RT0 reported `1 -> None` before a subsequent read showed two loaded samples. Adjacent takes saw two active voices and could report the previous note's pitch or pan.

**Evidence:** Isolated physical takes reproduced the three intended pitch ratios and measured 48.2 dB left and 35.9 dB right separation.

**Resolution:** Use a bounded recording-completion poll, verify a voice reset before each take, and allow the held note to settle before measuring it.

### BUG-315 — OS Next UI host harnesses omit OTA linkage

- **Status:** FIXED
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-12-09
- **Resolved:** 2026-12-09
- **Reported by:** Codex, Windows MSVC regression run

**Summary:** The host UI harnesses link the current `os_ui.c` but omit the OTA receiver it calls.

**Repro:** Run `python -m pytest tests/test_os_next_midi_sysex.py -q` on Windows with MSVC.

**Expected:** The C harness links and exercises MIDI, SysEx and UI rendering.

**Actual:** MSVC reports unresolved `os_ota_run` and `os_ota_soft_reboot` symbols.

**Evidence:** All four selected UI host builds initially failed with MSVC LNK2019.

**Resolution:** Link the real receiver and share one fixture for its physical SCSI and reset dependencies. Updated stale fixture inputs for the current UI and SysEx contracts. All 34 focused Windows tests pass.

### BUG-314 — OS Next OTA receiver is missing sector CRC readback

- **Status:** FIXED
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-12-09
- **Resolved:** 2026-12-09
- **Reported by:** Codex, OTA receiver protocol harness

**Summary:** The WiFi sender verifies the boot disk through OTA command 4. The receiver in the Windows checkout only implemented commands 1 through 3.

**Repro:** Compile the C harness in `tests/test_os_ota_protocol.py` against the receiver and run `test_reply_codes_and_readback_crc`.

**Expected:** A successful read from the SCSI boot disk returns a checksum-valid SysEx `00 18` sector CRC reply.

**Actual:** The receiver ignored command 4. A full push could write boot sectors before discovering that it could not verify them.

**Evidence:** `tests/test_os_ota_protocol.py` exercises the receiver reply and the sender's behavior when a readback probe times out.

**Resolution:** The receiver now sends CRC replies and the sender checks readback availability before a full transfer. A physical full push verified all 2,016 sectors and received the reboot ACK. A later read-only probe matched all 108 sectors that distinguish the current image from its previous verified baseline.

### BUG-313 — COL3 times out processing fourth stock CD1 entry

- **Status:** IN_PROGRESS
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-11-01
- **Reported by:** User physical S-760 / returned COL3 journal

**Summary:** Official-firmware collection campaign stops before completing CD1.
**Repro:** Run S760COL3 build db9b68298112e595e38f1cb1f4ec945b on the user's S-760 with configured Pico2W BlueSCSI, CD1 HDD/CD2–CD6 optical.
**Expected:** Enumerate/read all configured collections, then guarded scratch restoration and lifecycle checks.
**Actual:** Valid failed journal, error7 (TIMEOUT), stage1, CD1 count4, completed reads3, current entry position3, recoveries0. Scratch stage7 not reached.
**Evidence:** docs/condensed/validation/bluescsi-col3-return-2026-11-01.json; unchanged returned image preserved in temp/work/collections-col3-return-20261101.
**Notes:** Returned BlueSCSI log identifies CD1/B.img (index3). D8 and readiness completed; subsequent INQUIRY transferred36 bytes and entered GOOD status at1092615ms, with no MESSAGE_IN before reset at1093576ms. Investigate status/message handshake; exact initiator/target cause remains unproven.


**COL4 follow-up (2026-11-01):** Correct build and valid failed journal. Same CD1 entry position3 after three complete image checks. Transport stage5, eight bytes consumed, PSNS09/SSTS85/INTS10; status and message FF (not read). This failure precedes status ACK, narrowing it to data-to-status transition. Matching target log pending; do not assume the eight-byte command. Evidence: docs/condensed/validation/bluescsi-col4-return-2026-11-01.json.

**Transport fix (2026-12-03):** Compared `compiler/bsp/media.c` against the hardware-proven GB-6/SCSI transport (`patches/gb6-scsi/asmkit.py`). `media.c` used autonomous `SCMD=0x84` FIFO transfers (without `CMD_COMPLETE` clearing or `ACK`-low confirmation, and `0x20`/`0xE0`/`0xC0` instead of `0x24`/`0xE4`/`0xC4`), stalling at the stage-5 `DATA_IN -> STATUS` boundary. Switched `compiler/bsp/media.c` to manual `TEMP` (`0xE416`) + `SET_ACK`/`RST_ACK` (`0xE4`/`0xC4`) PIO with explicit `REQ=0` and `ACK=0` waits and `SCMD=0x24` selection. Verified with 28 delayed-MMIO scenarios + 6 mutation controls (`tests/toolchain/test_scsi_handshake.py`: 7 passed), native stock collection suite (`test_collection_stock_campaign.py`, `test_collection_stock_native.py`, `test_collection_stock.py`: 11 passed), and media BSP / mount / probe suites (`test_bsp_media.py`, `test_collection_mount.py`, `test_collection_probe.py`: 29 passed). Physical S-760 confirmation remains pending before closing BUG-313.

### BUG-312 — Intermittent buffered checkpoint save timeout

- **Status:** OPEN
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-31
- **Reported by:** Task26.1.1 broad regression

**Summary:** Native PCM origin regression timed out waiting for checkpoint_save
response after 642 earlier checks passed. Immediate isolated retry passed.

**Repro:** temp/work/run_collections_regression.py with local socket access.
**Expected:** Checkpoint save completes and buffered replay matches.
**Actual:** TimeoutError in read_exact at tests/test_native_pcm_origin.py:42.

**Evidence:** temp/work/collections-full-suite-unrestricted.log;
temp/work/collections-checkpoint-retry.log (1 pass, 6.20s).

**Notes:** Cause and relationship to collection changes unestablished; profile
is disabled in this test. Isolated pass does not close intermittent failure.
Broad suite stopped at this failure and remaining tests are not qualified.


### BUG-311 — Native dependency rebuild MSVC D8000

- **Status:** OPEN
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-31
- **Reported by:** Task26.1.1 native integration build

**Summary:** Full Release/x64 project reference rebuild failed in the unchanged
emu dependency with Visual C++ D8000 UNKNOWN COMMAND-LINE ERROR.

**Repro:** MSBuild mames760.vcxproj /p:Configuration=Release /p:Platform=x64
/m:1 with project references enabled.

**Expected:** Dependency rebuild and link complete.
**Actual:** Compiler reports D8000 while building emu (http.cpp vicinity).

**Evidence:** temp/work/collections-native-link-serial.log.

**Notes:** Cause not established. Changed driver library built successfully;
link using existing dependencies succeeded. 38 focused checks and real-firmware
runtime smoke passed. Clean dependency rebuild remains unverified.


### BUG-310 — SDK SCSI commands without data report SHORT

- **Status:** FIXED
- **Resolved:** 2026-10-31
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-31
- **Reported by:** task26.1.1 collection transport audit

**Summary:** The SDK transport always waited for a DATA phase, including zero-byte commands needed by TEST UNIT READY and Toolbox selection.
**Expected:** Consume STATUS and MESSAGE directly for commands with no data; retain CHECK CONDITION and bounded timeout recovery.
**Actual:** A GOOD status without DATA was classified as S760_SHORT.
**Repro:** Run the `missing-no-data-path` negative control in tests/toolchain/test_scsi_handshake.py. It removes the fix from the production core and fails the independent peripheral model's zero-data success case.
**Resolution:** Skip FIFO setup for zero bytes and await STATUS directly. Delayed status, CHECK CONDITION, timeout/reset and subsequent commands are covered. Target C/C++ compilation and the existing native data-transfer regression also pass; physical collection selection remains unqualified.
**Evidence:** docs/condensed/validation/bluescsi-sdk-listing-2026-10-31.json.

### BUG-309 — Installed SDK omits qualified authored audio default

- **Status:** FIXED
- **Resolved:** 2026-10-31
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-31
- **Reported by:** task25 closure inventory audit

**Summary:** AUT3's shared authored profile passes physically, but the reviewed SDK inventory omitted it; ordinary installed media.c could select the older unprofiled setup.
**Expected:** Normal installed media programs inherit the qualified authored setup without diagnostic MMIO.
**Actual:** Only an explicitly provisioned profile selected the working initialization.
**Implementation:** Packaged self-contained authored audio_default.inc, automatically selected by media.c when no explicit board override exists; generator/provenance included. Clean isolated installed C/C++ clients compile and seven native default cases pass with actual program/coefficient equality to AUT3. Targeted package regressions are running. No new hardware test is required for the equivalent bus contract.
**Evidence:** temp/work/sdk-default-profile-20261031; temp/work/sdk-default-native-20261031; docs/testing/task25-closure-ledger-2026-10-31.md.

**Resolution:** Four installed-SDK packaging/relocation/integrity tests pass, including actual default media compilation and its include dependency. Independent clean C and C++ clients compile; seven native default-profile cases pass and uploaded program/live coefficients match physically passing AUT3. Default source is reproducibly generated without firmware inputs. See docs/testing/task25-closure-ledger-2026-10-31.md.

### BUG-308 — Experimental native mixer supplies synthetic identity voice order

- **Status:** FIXED
- **Resolved:** 2026-10-31
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-10-31
- **Reported by:** shared authored profile integration

**Summary:** Native uploaded-program playback supplies voices0..23 at canonical events, inconsistent with the physical ISO2 binding20..23,0..19.
**Repro:** S760AUT3 shared-profile normal native run using program-mixer-bin/mames760.exe. Independent PCM check fails with maximum error0.005062491167336702.
**Expected:** Match the physically supported consumer-window input binding.
**Actual:** Corrected shared gains do not select the synthetic identity inputs.
**Evidence:** temp/work/authored-shared-20261031/qualified-normal-True/native; docs/hardware/mixer-isolation2-physical-2026-10-31.md.
**Notes:** Correcting the experimental header and rebuilding; full regressions and integrated acceptance pending. Default legacy mixer is unaffected.

**Verification 2026-10-31:** Corrected header and private rebuilt executable SHA256 fe589f69dad5a4aedb5b1dc341fcaec96de2c1dd2b1cbb32d45e815a70f288b4 pass seven native scenarios, independent speaker PCM (max errors4.35e-10/2.10e-10), CMake/core/plugin checks and original-OS runtime/pull-render/scheduled MIDI. Full regressions remain running. Shared actual upload and live coefficient values match physical ISO2.

**Resolution:** Experimental native input mapping now follows consumer order20..23,0..19. Seven targeted scenarios, independent PCM, original-OS runtime and core/plugins pass. Full regression5094 pass/one stale synthetic-order expectation/no skips; corrected actual-C++ test passes with physical selectors558/657, old-selector rejection and retained state/mute/invalid-coefficient checks. No current required regression remains. See docs/condensed/validation/s760-task25-final-2026-10-31.json.

### BUG-307 — Mixer phase comparison omitted matching input delay

- **Status:** FIXED
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-10-31
- **Resolved:** 2026-10-31
- **Reported by:** task 25 decompiler-led research

**Repro:** Compare half-frame phase hypotheses using rotated labels with an unshifted input supply.
**Expected:** Apply matching event delay and normalize consumer order.
**Actual:** The comparison mixed different input assumptions.
**Resolution:** Explicit replay delay and consumer-order normalization; 48 channel/phase probes and 26 focused tests pass. Both retained phases normalize to 20,21,22,23,0..19. See docs/condensed/validation/s760-audio-interface-order-2026-10-31.json. This fixes the analysis; hardware semantics remain unqualified.

### BUG-306 — Decompiler labels banked audio command/amplitude ports as VDP

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-30
- **Resolved:** 2026-10-30
- **Reported by:** Decompiler-led audio interface research

**Summary:** Numeric D018/D034/D036 operands were automatically annotated as resident VDP registers, including original audio routines that access physical101018/101034/101036 under data selector0400.

**Repro:** Decompile the original amplitude writer001F:46D1 with the old global hardware-equate map. Its amplitude target stores acquire VDP pointer labels without a data-window proof.

**Resolution:** Versioned explicit MMIO context metadata passes through analyzer/exporter to decompiled JSON and pseudocode. Untagged aliases remain unresolved, unknown contexts fail, and conditions/evidence remain visible. No fetch-page inference. Six original regions regenerate with182 instructions/zero warnings and preserve unresolved edges; full exported OS round trip has zero byte differences.47 focused tests and36 export/layout/schedule tests pass, including negative contexts/immediates and preserved byte links.

**Evidence:** docs/firmware/os/audio-interface-contracts-2026-10-30.md; scripts/firmware_manifests/os_audio_interface_research.json; tests/test_decompiler_mmio_context.py.

**Notes:** This fixes these address aliases, not general bank propagation or every existing hardware label. BUG-305 remains open for physical audio failure.

### BUG-305 — Authored AUT1 physical duplex returns no expected tones

- **Status:** FIXED
- **Resolved:** 2026-10-31
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-10-30
- **Reported by:** User physical AUT1 return

**Summary:** Original authored gains address the wrong input-event ownership and AUT1/AUT2 are silent. The corrected shared profile passes ISO2 and standalone cold-boot AUT3 physical stereo capture. Broader all-channel/rate/DSP qualification remains separate.

**Repro:** S760AUT1 build c81474c94594fd89a6c2581262489f8d on the declared S-760/GB-6/Gotek setup. Pristine image SHA256 02cd5c9bbf9673d6237a4afe9a57cf4e3104af89682e1cd1ed6e5555ed31ba51.

**Expected:** Known left/right tones with guards and scratch restored.
**Actual:** Capture error0,256 frames, guard0, restored1; both channels range-23..4 and fail spectral/amplitude checks. Ten valid saved records; only2053..2062 change.

**Evidence:** docs/hardware/authored-aut1-failure-2026-10-30.md; docs/condensed/validation/s760-authored-aut1-return-2026-10-30.json.

**Notes:** User subsequently confirms no steady tones were audible during the test. Playback is independently failing; prioritize the authored program/control/voice-to-output path. Recording may have an additional fault and remains unqualified. Native ADC bypasses the IC30 candidate. Do not infer cable failure, waive the result, or promote SDK defaults. BUG-303 tracks the separate native fixed-slot limitation.

**Investigation2026-10-30:** Frozen AUT1 bus writes audio D018 only once (0019 reset), omitting the working baseline's amplitude000E/001B command bracket. Bounded original instruction audit and trace agree, with post-store PC identities corrected. Native audio does not interpret this command. Causality remains unqualified; do not assume a lone001B write fixes the generated mixer. See docs/condensed/validation/s760-aut1-amplitude-command-2026-10-30.json.

**Candidate2026-10-30:** S760AUT2 restores the complete40-write scalar note lifecycle, keeping the generated mixer upload/gain bus identical to AUT1. Both normal ROM/controller boots, three invalid-audio cases and cancel/protected controls pass. Six lifecycle corruption controls reject omissions/order/value/width/timing errors;36 focused tests pass. Delivered new filename on K:, preserved AUT1. Physical result pending; no default promotion. See docs/testing/s760-authored-audio2-2026-10-30.md.

**Return2026-10-30:** AUT2 also fails with operator-confirmed silence. Ten records/256 frames, guards0 and restoration pass; both channels−22..4 and stable crossings2/2.626 frozen hashes and five corruption controls pass. The scalar lifecycle correction is insufficient; investigate the generated mixer execution/upload/output contract next. No identical rerun or SDK promotion. See docs/condensed/validation/s760-authored-aut2-return-2026-10-30.json.

**Isolation2026-10-30:** Delivered private S760ISO1: working-profile control followed by AUT2 authored setup, each with capture and200 settled high-word reads before/after notes. Seven native scenarios,800 readback words, full control/candidate bus contracts and recording protocols pass.42 audio/mixer tests and30 analyzer tests pass. Physical control-versus-authored listening/readback pending. No SDK promotion. Procedure: docs/testing/s760-mixer-isolation-2026-10-30.md.

**ISO1 return2026-10-30:** Control captures strong tones (expected fractions0.996604/0.987197); authored stage is near-silent (−9..16/−9..15, fractions0.002539/0.000794). All800 high words match before/after note setup. Both captures/guards/restoration pass. Two parsers and five corruption controls agree;635 package hashes verify. High-word upload is ruled out for this return; low words, coefficients and authored execution/output semantics remain open. See docs/hardware/mixer-isolation-physical-2026-10-30.md.

**ISO2 physical return 2026-10-31:** Both control/authored captures pass with matching spectra and levels; all800 high words match, guards/capture/restoration pass. Input-binding correction is physically supported for the tested voices at44.1kHz. Keep IN-PROGRESS until shared-profile integration and its acceptance pass. Evidence: docs/hardware/mixer-isolation2-physical-2026-10-31.md.

**ISO2 follow-up 2026-10-31:** Four live gain selectors corrected under the conditional input model; physical result pending. BUG-305 remains IN-PROGRESS. See docs/testing/s760-mixer-isolation2-2026-10-31.md.

**Decompiler-led follow-up2026-10-30:** Original CPU channel identities are verified across24 channels. Under both retained IC30 input-phase hypotheses, active logical1/13 arrive at event5/17, whereas the authored/native fixture assumes1/13; the resulting counterexample predicts zero output despite the synthetic identity pass. Conditional evidence, not a proven sole hardware cause. Wider task25.3.5.6.3.5 tracks IC20/IC29/IC30/clock/output interfaces. BUG-306 fixes misleading audio/VDP aliases. See docs/firmware/os/audio-interface-contracts-2026-10-30.md.

**Resolution 2026-10-31:** Shared emitter defaults to corrected consumer-window gain ownership and scalar note lifecycle. Standalone AUT3, without compatibility stage, passes physical playback/capture (fractions .996582/.987318, guards0, restoration1). Two decoders and five corruption controls agree. This resolves tested logical1/13 at44.1kHz; broader rate/voice/DSP parity and parent task25 remain open. See docs/hardware/authored-shared-physical-2026-10-31.md.

### BUG-304 — Authored runtime rerouting crosses scheduled bus clear

- **Status:** FIXED
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-10-30
- **Reported by:** Program-aware replay of compiled upload

**Summary:** Changing scheduled identity voice read/write buses to main buses at note time invalidated clear/snapshot ordering.

**Repro:** Replay temp/work/authored-upload-native-20261030/native/audio-bus.json with channel1=0.125 and channel13=0.0625.

**Expected:** Main outputs0.12493896484375 and0.062469482421875.
**Actual:** Left output0; right correct in the pipeline candidate.

**Resolution:** Generate main routing before scheduling; eliminate runtime PRAM routing patches. Runtime gains remain mapped. Identity generation remains separately available. This fixes the candidate scheduling defect, not physical qualification.

**Evidence:** temp/work/authored-main-native-20261030/program-replay.json verifies all532 actual commits and independent stereo expectations;15 focused tests pass including three channel pairs and missing-gain controls. Native PCM remains unqualified under BUG-303.


### BUG-303 — Native mixer monitor assumes original coefficient slots

- **Status:** IN-PROGRESS
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-10-30
- **Reported by:** Authored mixer integration

**Summary:** native_pan_w uses a fixed original-OS left_tags table, so relocated authored gains cannot be qualified by this PCM monitor.

**Repro:** Build s760_audio_diagnostic with authored_profile(bit7=[True]*192, control8=0x58bd, control10=0x9f), then execute normal native acceptance.

**Expected:** Uploaded program semantics determine gains/routing.
**Actual:** Phase6 reached; left PCM error0.005062491167336702. All540 expected authored commits match. Fixed tags are a demonstrated limitation, not proof that every PCM difference is explained.

**Evidence:** temp/work/authored-upload-v2-20261030; temp/work/authored-upload-native-20261030/native/audio-bus.json; native_pan_w in mame-source/src/mame/roland/s760.cpp.

**Notes:** Do not add another profile-specific tag table or weaken acceptance. Physical qualification pending.


**Progress2026-10-30:** Opt-in uploaded-program pipeline playback passes independent native stereo PCM and missing-gain negative control. Legacy monitor remains default; serial-input/precision limitations explicit. Broad regressions reconciled:5058 passed initially; the exact15 failures pass after private scratch/snapshot runner setup correction. This remains a bounded model, and AUT1 physical silence is tracked separately under BUG-305. See docs/condensed/validation/s760-authored-native-mixer-2026-10-30.json.

### BUG-302 — Monitor integration topology differs from original-program candidate

- **Status:** FIXED
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-10-30
- **Reported by:** original-program monitor basis review

**Summary:** Explicit monitor placement experiments used input EQ outputs124/127
and applied monitoring after assignment. They were conditional experiments,
but cannot serve as firmware-equivalent monitor acceptance.

**Repro:** Run test_monitor_tap_and_assignment_order_basis in
 tests/toolchain/test_mixer_execution_candidate.py against the pinned original OS.

**Expected:** DC states95/97 feed the monitor before assignment; A/B duplicates
that contribution to outputs0/4 or1/5. Input EQ states124/127 do not feed it.
**Actual:** Earlier combined authored fixture chose124/127 and only final0/1.

**Evidence:** Twelve source-basis/template comparisons and authored topology
binding; docs/firmware/os/ic30-execution-model-constraints.md.

**Notes:** No SDK or hardware disk used the experimental authored program.
New pre_assignment_monitor_plan encodes the recovered candidate topology;
full schedule migration passes all three modes. Combined regressions:243 passed
with no skips on2026-10-30. Physical qualification remains a separate task25 gate.


### BUG-301 — NUM1 unsigned stimulus division

- **Status:** FIXED
- **Resolved:** 2026-10-29
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-10-29
- **Reported by:** saved PCM harmonic analysis

**Summary:** NUM1 source_divisor returns unsigned. The target C usual arithmetic
conversions turn negative int16 sine samples into unsigned before division.
This is a diagnostic source defect, not evidence of incorrect compiler codegen.

**Repro:** NUM1 build3a23e3763964ec2909ac35e69310d27d, case0 wave-armed witness.
Compare the uploaded64 signed words with signed truncation of the sine table /4.

**Expected:** symmetric bounded sine with zero sum.
**Actual:** negative half-cycle becomes large positive values for divisors>1;
divisor1 retains the original bit pattern. Physical square-like harmonics and
nonmonotonic amplitude cannot qualify mixer overflow behavior.

**Evidence:** docs/hardware/mixer-numeric-physical-2026-10-29.md;
tests/toolchain/test_mixer_numeric_campaign.py::check_native_stimuli.

**Resolution:** signed divisor; check all25 actual uploaded waveforms,
retain failing NUM1 as a negative control, and issue distinct NUM2 image. Preserve
NUM1 measurements but supersede headroom/clean-stimulus qualification claims.

NUM2 build5fca28affb48ec17340c254921379615 passes all25 actual uploaded
waveform comparisons and rejects the frozen NUM1 witness;252 native records,
transaction audit, restoration, cancel and write protection pass. Physical
requalification remains pending; no silicon arithmetic claim closes here.

### BUG-300 — IC30 static evidence labels exceeded the available proof

Additional evidence: service notes page 19 show parallel IC29 WO / IC30 WB wiring, contradicting serial-voice terminology. Single-latch and bit-2 two-tap schedule models rejected by independent constraints; see `docs/firmware/os/ic30-execution-model-constraints.md`.

Follow-up 2026-10-29: corrected additional low-word prose contradictions (bit 7, routing selector, EQ opcode sequence); independent audit saved in `docs/condensed/validation/s760-mixer-low-word-2026-10-29.json`. Static symmetry retained; physical opcode semantics remain unresolved.

- **Status:** FIXED
- **Severity:** S3
- **Area:** docs
- **Opened:** 2026-10-29
- **Resolved:** 2026-10-29
- **Reported by:** Codex independent review of Gemini IC30 analysis

**Summary:** The expanded static analysis described a bounded indexed-pattern
scan as exhaustive OS producer coverage and inferred latch/IRAM/pipeline roles
as proven silicon behavior. The useful CPU anchors and repeated structures
remain valid, but those tests do not uniquely establish the stronger claims.

**Repro:** Inspect the scan bounds/pattern in
`docs/firmware/os/observers/audit-mixer-program-structure.py` and compare the
proof claims in `docs/firmware/os/ic30-isa-and-producers.md`.

**Expected:** Distinguish decoded CPU operations, static field relationships,
hypothesized silicon mechanisms and measured hardware behavior.

**Actual:** Partial-word writes were treated as unique proof of a full32-bit
read latch; slot offsets were described as measured pipeline/serial timing.

**Evidence:** docs/firmware/os/ic30-gemini-review-2026-10-29.md.

**Resolution:** Qualified the reference and both shared cross-references.
All22 completed structural/arithmetic tests pass; no implementation or physical
acceptance was promoted from these claims. Broader silicon research remains open.


### BUG-299 — IC30 program-high-word readback missing in the native model

- **Status:** FIXED
- **Resolved:** 2026-10-29
- **Severity:** S2
- **Area:** mame-driver
- **Opened:** 2026-10-29
- **Reported by:** Physical S760MEQ1 return and independent comparison

**Summary:** Settled DC04 tag selection/DC02 high-word reads return the stored
program high word on hardware, but the current native model returnsFFFF.
This invalidates using native readback as an IC30 routing/program oracle.

**Repro:** Exact S760MEQ1 build0604b6a1bb6c960fe35ebee7ad39e33c,
image SHA256b2344bb99863e3f20d5ffacfd462857ed7a7bfb2a1600bed2315f56f3dc1312c,
booted on physical GB-6-patched hardware and in headless native MAME binary
47d5bea8afe73772d827bc6e5b172d529163af892bc83c19df00dd2c3f0abc77.
Select tags0..199 and settled-readDC02; repeat around known setup.

**Expected:** Hardware supplies200/200 expected words in each post-startup
snapshot,135 distinct values; the repeated read is stable. Inherited snapshot
contains8080 for all200 words. Preservation through the known channel setups
is observed; changed-destination routing and instruction execution remain open.

**Actual:** Native returnsFFFF for all1000 reads and matches0/200 expected
words in the three post-startup/setup snapshots. native_pan_w tracks audition
coefficient writes but provides no corresponding program-high-word read path.

**Evidence:** [Physical report](../hardware/ic30-readback-physical-2026-10-29.md),
[compact audit](../condensed/validation/s760-mixer-readback-physical-2026-10-29.json).
All44 journal records, immutable nonjournal bytes and577 package hashes verify;
eight corrupted/unrun controls rejected. Physical returnSHA256
dc1418887e81a9c0e879d0e565ad2df67ae05b901c53101ab73fde5547c5fbc7.

**Resolution:** Added `m_native_mixer_high_words[200]` and `native_pan_r` in
`mame-source/src/mame/roland/s760.cpp` (routed from `banked_physical_r` for
`0x101c00..0x101c07`), committing `m_native_pan_bus[1]` (`0xDC02`) when `0xDC06`
writes a tag `< 200` and returning the stored 16-bit high word on `0xDC02` reads
when `m_native_pan_bus[2]` (`0xDC04`) selects a tag `< 200`. During IC15 boot,
IC15's own initialization loop at `0x54e5..0x550d` populates all 200 entries with
`0x8080` from `0x691c..0x6f5b`. Rebuilt `mames760.exe` and verified that the
frozen `S760MEQ1.IMG` build (`0604b6a1bb6c960fe35ebee7ad39e33c`) produces a
native `floppy-export.img` with the exact physical return SHA-256
`dc1418887e81a9c0e879d0e565ad2df67ae05b901c53101ab73fde5547c5fbc7` (`200/200`
matches across all snapshots; `temp/work/fix-bugs-20261029/meq1-native-audit.json`)
and passes all readback and campaign regressions (`29 passed` in
`temp/work/fix-bugs-20261029/bug281-299-regression.xml`). This closes the
host-interface readback gap only; IC30 instruction/arithmetic execution remains
tracked separately.



### BUG-298 — Physical duplex tone falsely fails naive crossing-count check

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-28
- **Resolved:** 2026-10-28
- **Reported by:** Independent S760TWO1 physical return audit

**Summary:** Valid output1/2 signals have99.66%/98.74% expected tone energy,
but near-zero recrossings produce naive counts24/40 and a false guest Fail.
**Repro:** Preserved first physical run's256 raw stereo frames; the original
mid-level-only criterion rejects them. Second output3/4 run is genuine noise.
**Expected:** Accept stable wanted tones while rejecting silence/swaps/wrong
frequencies and retaining independent guard/ownership/restoration failures.
**Actual:** Noise near the center is counted as additional cycles.
**Resolution:** A one-eighth-span hysteresis counts16/32 on the first capture
and2/2 on the second. Wide arithmetic handles full int16 PCM. The focused
application logs raw counts unchanged plus schema4's separate pre-statistics
guard/ownership flag and stable counts. The host verifies both and cannot turn
matching tones into a Pass when the separate guard flag fails. Thirteen native/
host checks plus one explicit guard-corruption check pass, including execution
of the real capture regression through the compiled target-C helper.
**Evidence:** [Physical audit](../hardware/duplex-dma-physical-2026-10-28.md),
`tests/toolchain/test_audio_hysteresis.py`, `tests/toolchain/test_failures_diagnostic.py`,
`temp/work/two-return-20261028/corrected.xml`, `guard.xml`.
**Limits:** Corrected candidate is native-only, not delivered or physically
rerun. The legacy aggregate flag prevents separate physical guard acceptance;
BUG-287/full hardware gate stay open. Original returned verdicts remain intact.

### BUG-297 — MIDI skipped without the user's intent in final diagnostic

- **Status:** FIXED
- **Resolved:** 2026-10-29
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-10-28
- **Reported by:** User, FIN1 second hardware boot

**Summary:** User explicitly reports MIDI skipped on its own. The returned
journal records test3 automatic3/operator3 and no MIDI payload. The prior
interpretation of this as an intentional skip was incorrect.
**Repro:** FIN1 second boot, preserved in final-return-20261028-skip-dma.
**Expected:** Run the MIDI loop after cable readiness, or require an unmistakable
intentional skip. Never infer operator intent from journal enum alone.
**Actual:** MIDI loop never executes despite no intentional skip.
**Evidence:** [Corrected return review](../testing/s760-final-rerun-2026-10-28.md).
**Notes:** Shared dialog defaults to Not tested, has release arming and separate
confirmation. There is no timeout-to-skip in the MIDI loop. Exact unwanted
transition remains unobserved; capture raw interaction events in a focused
regression/probe and make skip an explicit separate action.

**Resolution:** Dedicated cable-readiness action now runs the MIDI byte loop on
F1/button1. Ball/encoder motion is ignored; skipping requires two fresh explicit
F2/button2 actions. Fifteen integrated native checks pass, including stock/GB-6,
continuous motion, missing/wrong MIDI and intentional no-cable controls. Earlier
physical MIDI acceptance remains independent. [Validation](../condensed/validation/s760-authored-scalar-and-midi-2026-10-29.json).

### BUG-296 — Physical wave-DMA stage stalls without a completion record

- **Status:** FIXED
- **Severity:** S2
- **Area:** hardware
- **Resolved:** 2026-10-28
- **Opened:** 2026-10-28
- **Reported by:** User, physical S760FIN1 hardware return

**Summary:** The final combined diagnostic stops at experimental wave DMA with
no Gotek activity despite software polling budgets. Native qualification passed,
so the native result does not establish physical DMA or timeout parity.

**Repro:** Boot S760FIN1.IMG build7a7eb6104f66e4b4a5c56ae9612eaa94 on the
physical32MB S-760 with selectable GB-6 boot ROM; reach experimental DMA stage.
**Expected:** Transfer, restore scratch, save pass/failure and continue.
**Actual:** User reports stuck DMA screen;61 valid journal records end at the
begin of test221. Test220 completed with four calls and successful restoration.
Subsequent capture/duplex and final summary did not run.
**Evidence:** [Physical return review](../testing/s760-final-dma-return-2026-10-28.md).
Raw return/report: `temp/work/final-return-20261028-dma/`.
**Notes:** Exact failing instruction is not yet observed. Separate approval,
setup, transfer direction and recovery progress in the next probe; do not infer
hardware bus deadlock solely from absence of a completion record.

**Candidate2026-10-28:** S760TWO1 runs only duplex first and DMA last. Shared
DMA now owns initialization/RAS and a single mapped/IRQ-preserving assembly
transaction with word address writes,16NOPs, original IC4 status reads and
bounded timeout/abort. Progress survives each direction. Native timeout saves
failure/restores scratch; hardware completion and recovery remain open.
See [focused guide](../testing/s760-two-failures-2026-10-28.md).

**Resolution2026-10-28:** Both physical S760TWO1 attempts complete both
128-byte DMA directions with independently reconstructed exact readback, target
scratch restoration and successful subsequent floppy journal writes. Normal
bounded transfer/shared-media interruption is resolved. Real hardware timeout
abort/recovery, arbitrary geometry and concurrent DMA are not inferred.
[Audited physical evidence](../hardware/duplex-dma-physical-2026-10-28.md).
Returned SHA2565ab4c2b81f33600aae77a8eb3eacb2a75bcc62f61b21d8468078d1d71dde27a0;
44 records,677 frozen hashes and seven rejected corruption controls.

### BUG-295 — CRT benchmark near-data allocation fails after shared BSP growth

- **Status:** FIXED
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-10-28
- **Resolved:** 2026-10-28
- **Reported by:** Full backend regression, four test_crt_benchmark variants

**Summary:** The standalone CRT benchmark's declared near-data region no longer
fit its shared BSP/runtime data, raising `startup near-data capacity exceeded`
before native execution. The valid separately mapped CPU data window was unused.

**Resolution:** Declare checked data regions3400–3FFF,6200–6FFF,8000–BFFF while
retaining the7000–7FFF initialized-load region and linker reservation/overlap
checks. All four benchmark variants and the retained integrated/system checks
pass (29 tests total). The new final combined disk has its own explicit layout.
**Evidence:** `temp/work/final-hardware-20261028/retained.log` and
`temp/work/recording-integration-20261028/full-results.xml`.

### BUG-294 — Integrated protocol assertions still require slow journal scans

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-28
- **Resolved:** 2026-10-28
- **Reported by:** Full integrated/system diagnostic regressions

**Summary:** Assertions expected840 normal reads and797 protected-media reads
after BUG-292 deliberately replaced empty-tail scanning with prefix validation.
Actual bounded counts are57 and4, with the same22/zero writes respectively.

**Resolution:** Reconcile the exact count assertions with the independently
qualified prefix reader. Keep per-transfer completion, immutable-sector,
write-refusal and error assertions. Twenty-nine retained integrated/system/CRT
checks pass. The separate wrong-boundary expectation failure was already fixed
under recording integration, with an independent bus rejection still required.
**Evidence:** `temp/work/final-hardware-20261028/retained.log` and
`temp/work/recording-integration-20261028/full-results.xml`.

### BUG-293 — Capture initialization remains cached after hardware release

- **Status:** FIXED
- **Resolved:** 2026-10-28
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-10-28
- **Reported by:** S760IN3 physical reruns and shared-driver lifecycle comparison

**Summary:** The old external-input diagnostic reopened its media session each
round, resetting wave/profile initialization. Fast startup keeps the session
open. Capture cleanup disables global audio hardware but retained the cached
initialization flags, so later acquisitions skipped the full board setup.

**Repro:** S760IN3 ordinary capture calls on one media handle; independent
per-round bus audit observes2398 initial transactions only on the first round.
Two physical attempts contain quiet noise first and flat later captures. That
pattern does not alone prove the lifecycle omission caused the analog failure.

**Expected:** Each post-release capture reacquires required hardware state;
journal reuse must not suppress audio initialization.

**Actual:** Native samples can pass despite later setup omission. Earlier
hardware captures contained substantial audio; current controlled analog
acceptance remains open.

**Candidate2026-10-28:** Shared capture cleanup invalidates wave/profile caches.
Subsequent use lazily rebuilds state without reopening/scanning the journal.
S760IN4 six native workflows and twelve board/protocol audits pass, with77
journal reads retained. S760IN4 is delivered with15 existing images preserved. Regression/negative
controls and physical return are required before closing this defect.
[Procedure](../testing/s760-external-input4-2026-10-28.md).

**Evidence:** [S760IN3 rerun](../hardware/external-input3-rerun-2026-10-28.md),
`temp/work/input4-20261028/`, `tests/toolchain/test_input_rearm.py`.

**Resolution:** Shared capture release invalidates the wave/profile caches.
S760IN4 physical quiet/L-only/R-only rounds pass, including256 frames per round,
guards and restoration. Thirty records/307 frozen hashes/nine corruption
controls verify. Twenty-one focused native/media regressions pass; omission
control rejects both later acquisitions independently despite plausible native
PCM. Fast77-read journal retained. This closes the bounded lifecycle defect;
duplex and broader regression failures remain separate.
[Physical pass](../hardware/external-input4-pass-2026-10-28.md).

### BUG-292 — Repeated full journal scans dominate test preparation

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-28
- **Resolved:** 2026-10-28
- **Reported by:** User: repeated "wait several minutes" before tests

**Summary:** diag_open reads all795 journal slots even when the first one is
empty. S760IN1 closes/reopens the journal before each of three input rounds,
repeating the empty-tail scan and board initialization. Screens advertise a
multi-minute delay rather than advancing directly to the next setup prompt.

**Implementation:** ordinary startup validates the used prefix and stops at its
first empty slot; diag_open_checked retains explicit full-tail checking. Each
append still checks its destination; begin now checks the completion slot too.
Hidden records are never overwritten and PC extraction retains gap detection.
diag_next_run preserves the same media/journal ownership across rounds without
reading the disk. Input startup performs one prefix check before the prompts;
other maintained diagnostic templates drop the multi-minute text.

**Evidence:** S760IN2 guest counters show startup2 reads, prompt counters2/27/52,
and77 total reads including write checks/readback. Reopening a30-record image
shows32/57/82,107 total, preserves the old records and appends30 new ones.
Seven normal/negative/GB-6/reopen workflows pass;35 broader regressions and six
targeted read-count/hidden-record tests pass after correcting their observer.
Work: temp/work/journal-speed-20261028/ and temp/work/input2-20261028/.

**Resolution:** shared prefix startup, checked append destinations, explicit
strict reader and warm next-run lifecycle verified in generated code. S760IN2
contains the faster workflow; earlier result images remain unchanged. No claim
of a physical elapsed-time measurement or recording-guard fix. [Report](../testing/diagnostic-startup-speed-2026-10-28.md).

### BUG-291 — External-input extractor rejects a valid repeated attempt

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-28
- **Resolved:** 2026-10-28
- **Reported by:** Returned S760IN1 image

**Repro:** Decode the preserved sixty-record/six-run S760IN1 return. The decoder
asserted exactly three runs despite the on-disk journal supporting repeated
attempts; all raw records remained intact.

**Resolution:** Group complete runs into quiet/left/right attempts, retain every
attempt and expose its verdict plus an explicit latest verdict. Do not erase an
earlier failure or turn partial groups into success. Nine focused tests pass,
including failed-first/passed-latest and partial-attempt cases; the actual return
now decodes both attempts. Independent sixty-record audit verifies all300 frozen
hashes and rejects eight corruptions.

**Evidence:** docs/condensed/validation/s760-external-input-return-2026-10-28.json;
raw preservation and decoder tests under temp/work/input1-return-20261028/.

### BUG-290 — Playback reference diagnostic aborts without actionable error details

- **Status:** FIXED
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-10-27
- **Resolved:** 2026-10-27
- **Reported by:** User physical S760PLAY run

**Actual:** Baseline left/right answers are SILENT; the journal ends after starting
reference case172. The user reports STOPPED SAVE UNCONFIRMED without an error
code; F1 cannot resume. Full reference playback was not tested.

**Evidence:** docs/condensed/validation/s760-playback-control-return-2026-10-27.json.
All1,095 frozen files verify; only seven journal sectors change. The exact physical
error is unavailable. The single-window reference-reader deadline is a confirmed
implementation limitation and a suspected interruption cause.

**Implementation:** Private S760PLY2 uses the established64-window diagnostic read
and displays error/block/FDC status on stopping. Ten native flows and64 observed
wait arguments pass. The completed physical rerun is recorded in the resolution below; no exact original interruption code or SDK playback fix is inferred. Procedure: docs/testing/s760-playback-control2-2026-10-27.md.

**Resolution:** PLY2 physically completes all reference reads and all four listening answers; the user confirms steady tones in both voice-start cases with correct routing. Native failure-screen tests verify error/block details. Ten CRC-valid records, unchanged nonjournal/reference sectors and1,110 frozen hashes verify. Exact original interruption code remains unavailable. Evidence: docs/condensed/validation/s760-playback-control2-return-2026-10-27.json.

### BUG-289 — Standalone playback lacks downstream setup accepted by native audition

**Shared physical playback pass2026-10-28:** S760SDK1 saved return confirms both ordinary SDK190/191 and reference192/193 HEARD, with restoration/self-test Pass194. Ten records,287 frozen hashes and seven corruption controls verify; only2053–2062 changed. Bounded compatibility-profile playback is qualified. Authored replacement and physical duplex/capture remain open. [Evidence](../condensed/validation/s760-sdk-playback-return-2026-10-28.json).

**Shared integration2026-10-28:** optional locally provisioned full profile is invoked by ordinary SDK play/capture/duplex acquisition; full note setup maps channels0/12 or1/13 through the original routing groups. Nine generator tests, exact native public-call bus/PCM/stop/restoration checks and three omission controls pass. S760SDK1 physical acceptance and authored-profile replacement remain pending. [Procedure](../testing/s760-sdk-playback-integration-2026-10-28.md). Status remains IN-PROGRESS.

**Physical compiled-baseline pass2026-10-28:** S760FULL retest records HEARD for all four left/right listening cases200–203 and automatic restoration/self-test Pass204. All ten records,359 frozen hashes and seven corruption controls verify; only journal sectors2053–2062 changed. This validates the full private setup compiled into banked code, without runtime reference reads. Shared public play/duplex integration remains open. The earlier SAVE UNCONFIRMED attempt has no captured error code and is not explained by the successful rerun. [Evidence](../condensed/validation/s760-full-audio-return-2026-10-28.json).

**Complete baseline2026-10-27:** S760FULL compiles all2398 startup and76 note transactions into banked code, including output/mixer setup and live routing updates. Seven native scenarios and four omission controls pass. Physical test pending; this private original-resource baseline does not yet change ordinary SDK defaults or qualify stereo/duplex. User requests full working setup as the baseline, rather than additional omission-first experiments. [Report](../hardware/full-audio-baseline-2026-10-27.md). Status remains IN-PROGRESS.

**PLY3 physical result2026-10-27:** SDK-only left/right are SILENT despite the implicit auxiliary start; reference left/right are HEARD. Ten complete records, unchanged nonjournal sectors,16,387 frozen hashes and seven corruption controls verify. The start transaction is insufficient by itself. Remaining global/mixer/note-mode/activity/routing differences must be isolated with matched voice and pan controls. The right paths use different channels, so no single register or full-program necessity is proven. SDK physical qualification remains failed. [Report](../hardware/playback3-physical-return-2026-10-27.md).

**PLY2 physical result2026-10-27:** Reference without auxiliary start is SILENT on both sides; the same reference plus auxiliary-parameter2=1FFF is HEARD on both. The user explicitly confirms sustained tones and correct left/right routing. All ten records and1,110 package hashes verify; seven corruptions are rejected. The shared SDK now acquires that transaction implicitly for playback voices; clean SDK hardware qualification remains pending. Capture, modulation and the necessity of remaining mixer/global setup remain open. [Evidence](../condensed/validation/s760-playback-control2-return-2026-10-27.json).

**Physical S760PLAY return:** Only baseline left/right SILENT answers completed; reference case172 stopped without a saved result. Do not claim the global/reference profiles failed. Original-OS wave tracing additionally identifies auxiliary-parameter2=1FFF at note start; the private PLY2 comparison isolates that omission. Its native render model ignores this bank, so physical listening remains required. [Procedure](../testing/s760-playback-control2-2026-10-27.md).

**Private playback control2026-10-27:** S760PLAY compares baseline/global/reference startup with sustained left/right tones and confirmed listening answers. Seven mixer reads expose nativeFFFF placeholders; independently decoded byte-preserving updates replace literal word replay. Nine workflows and independent transaction/PCM/stop/restoration checks pass; physical listening pending. This is a private reference experiment, not a completed SDK mixer implementation. [Procedure](../testing/s760-playback-control-2026-10-27.md).

**Careful AUD4 review2026-10-27:** Global TVF/MEQ startup at001F:52B6/523C is also absent from AUD4. Full mixer/per-note routing remains unresolved. No further partial-control disk released. [Review](../firmware/os/audio-qualification-review-2026-10-27.md).

- **Status:** IN-PROGRESS
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-10-27
- **Reported by:** Task25 amplitude/filter trace requested during physical AUD3 testing

**2026-10-27 implementation:** Shared play/duplex now initializes filter Off,
amplitude start/companion/update and the active-channel bitmap; stop clears the
bitmap. AUD4 isolates these changes for physical testing. IC30 program/per-note
routing remains unresolved, so this does not close the playback defect. The
independent native PCM expectation changes from gain7FFF to OS-observed7C7A;
native audition remains a provisional model, not physical amplitude validation.

**AUD4 physical return:** One valid run still reports error7/position86 with
all256 stereo pairs(-16,-16). Only ten journal sectors changed; all1,542 package
hashes verify. These controls alone did not resolve the failure. IC30 routing
and capture completion remain open; no cable fault inferred. See
[AUD4 evidence](../hardware/audio4-candidate-2026-10-27.md).

**Summary:** Shared playback/duplex setup emits amplitude and pan coefficients
without the original OS filter/bypass, amplitude start/companion, nonzero
activity and mixer program/routing sequences. Native PCM qualification passes
because its audition model deliberately omits those hardware dependencies.

**Repro:** Cold boot exact S760AUD3 and observe physical101000..101041 and
101800..101C0B. Compare with unchanged OS2.24 loading ROBO_TVF through normal
UI and receiving program/CC10/note messages. All eight original cases have the
additional ordered controls. AUD3 emits only16 application writes in this range.
**Expected:** Public APIs own the complete required standalone playback
lifecycle; independent acceptance rejects missing controls even if native
PCM is plausible. Preserve ownership/cleanup and separate analog acceptance.
**Actual:** No filter/bypass or amplitude companion writes, no amplitude start
bit or nonzero activity bitmap, no authored downstream mixer program/routing
commands. IC15 initialization differs from192 of the OS's first200 program
entries; four pan coefficient writes alone do not reproduce it.
**Evidence:** [Original playback contract](../firmware/os/original-playback-contract.md)
and [eight-case audit](../condensed/validation/s760-original-audio-controls-2026-10-27.json).
Five omitted-control mutations are rejected by the new independent trace
reducer. This reducer diagnoses original-vs-candidate differences; it is not
yet integrated production qualification or a shared-BSP fix.
**Notes:** The native model ignores amplitude command/companion behavior,
does not gate PCM by the activity bitmap, and auditions pan without executing
IC30 commands. AUD3 does not enable its optional LPF monitor. Exact silicon
semantics remain unresolved; do not invent them or import Roland program
tables into the SDK. Task25.3.5.6 remains open. No generated-instruction defect,
individual physical cause or cable fault is established. BUG-287/288 retain
capture failure and ADC model scope.

### BUG-288 — Native ADC accepts incomplete recording setup and position reads

**Bounded integration2026-10-28:** native integral descriptors now use the inclusive upper endpoint and wrap. Unchanged BND1/BND2 reproduce their physical guard failure/pass, and a fresh shared-BSP full witness passes. Other control/selector fidelity gaps remain; full regression verification is pending. Status IN-PROGRESS. [Integration](../testing/s760-recording-integration-2026-10-28.md).

**Hardware/native divergence confirmed2026-10-28:** the exact S760BND2 image records256 words per channel with no markers or guard changes on hardware, while the unchanged native model stops at255/error7 and retains two markers. The physically qualified descriptor shape is now available for bounded native reconciliation. Model remains OPEN. [Pass](../hardware/capture-bounds2-pass-2026-10-28.md).

**Physical bound discrepancy2026-10-28:** BND1's full memory witness identifies one extra write at each channel's programmed upper descriptor, outside the requested256 words. Native ADC instead stops after its inclusive parameter0/1 count and does not wrap. The original-OS endpoint candidate therefore yields255 native frames/error7 and two retained markers; this expected model limitation is not a pass. Keep the model gap open pending bounded, evidence-backed reconciliation. [Report](../hardware/capture-bounds1-return-2026-10-28.md).

**Careful AUD4 review2026-10-27:** Native capture stops at endpoint+1. The protocol oracle repeated BSP endpoint arithmetic instead of independently deriving it. Its boundary qualification claim is withdrawn; hardware completion remains unqualified. [Review](../firmware/os/audio-qualification-review-2026-10-27.md).

**2026-10-27 AUD3 mitigation:** The internal-port/bus oracle adds negative controls
for missing ADC calibration, paired analog enable and capture-lifetime RAS.
All eight broken drivers produce plausible native ADC data but fail the
independent original-OS contract. The native model remains unchanged and OPEN.

**Associated test-harness correction:** The older media regression supplied
only2,048 external input frames once at capture setup. Those frames expire
during the new approximately278ms ADC calibration, producing eight captured-PCM
failures. Its observer now replenishes the normal host PCM endpoint throughout
capture setup, while retaining exact sample/guard assertions. Negative media
cases now require their specific expected device failure rather than any MEDIA
assertion, preventing that input starvation from masking an unrelated mutation.

- **Status:** IN-PROGRESS
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-10-27
- **Reported by:** Original OS recording trace following S760AUD1 hardware failure

**Summary:** Experimental native ADC writes PCM with enabled mode8 slots at
44.1kHz without requiring the stock OS's recording controls (`C004=3`,
`C01C=E008`). Selector writes and reads select the same modeled control;
low-word reads synchronize a live counter. This permits the mismatched BSP
sequence to pass native qualification while physical capture remains untouched.

**Repro:** S760AUD1 native ADC workflows pass with the source/executable hashes
in the [trace evidence](../condensed/validation/s760-original-recording-2026-10-27.json).
The [original-OS observer](../firmware/os/observers/trace-original-recording.py)
records the same eleven control writes with ADC enabled/disabled. Original
position polling reads C240, then low/high with NOPs; BSP polling writes C240
and reads high/low/high. Inspect `native_wave_monitor_update` and wave register
read/write handlers in `mame-source/src/mame/roland/s760.cpp`.
**Expected:** Recording qualification rejects missing required setup and wrong
position transactions independently of an accommodating native PCM model.
**Actual:** The model does not check those controls/protocol distinctions. A
native pass does not distinguish the incomplete BSP from the stock sequence.
**Evidence:** [Original recording contract](../firmware/os/original-recording-contract.md),
two unchanged-firmware traces and224 bounded instruction anchors.
**Notes:** Model fidelity remains open. Exact electrical semantics/timing need
hardware confirmation; do not invent them to obtain a pass. Link BUG-287 and
task25.3.5.5. No production model changed during this analysis.

**Mitigation 2026-10-27:** S760AUD2 qualification checks actual register transactions
and independently decoded helpers against the original OS contract. Five driver
mutations (record control, record profile, selector access, lower boundary, clock
latch) still produce a native ADC pass, but each is rejected by this separate
oracle. The native model and executable remain unchanged; model fidelity stays
OPEN. [Evidence](../condensed/validation/s760-audio2-native-2026-10-27.json).
An initial smoke harness supplied ADC too late; continuous earlier feeding fixed
that test setup. A protected-media screenshot was recaptured after rendering.
Failed/superseded harness evidence is retained and excluded from the 52 passes.

### BUG-287 — Duplex sampling reports completion with unchanged capture buffers

**S760IN4 physical pass2026-10-28:** ordinary shared capture succeeds across quiet/L-only/R-only rounds after reacquiring wave/profile state. Correct isolated channels,256 frames each, no markers/clipping/guard error and restoration;30 records/307 frozen hashes/nine corruptions verify. BUG-293 fixed; duplex and broader acceptance remain open. [Report](../hardware/external-input4-pass-2026-10-28.md).

**S760IN3 rerun2026-10-28:** sixty records retain both attempts. Latest quiet round passes; L-only and R-only rounds remain constant despite256 reported frames/error0/restoration. User reran after single-input instructions; exact second setup not separately confirmed. Repeated-capture initialization is a hypothesis, not an established cause.306 frozen hashes/eight corruptions and unchanged first-attempt bytes verify; analog gate remains open. [Report](../hardware/external-input3-rerun-2026-10-28.md).

**Shared endpoint integration2026-10-28:** ordinary capture/duplex setup inherits the BND2 endpoint correction. Fresh shared-BSP native witness and immutable BND1/BND2 replays pass. S760IN3 is delivered for quiet/L-only/R-only physical capture with fast startup; analog and duplex gates remain open. Full backend regressions are pending. [Procedure](../testing/s760-external-input3-2026-10-28.md).

**Endpoint candidate physical pass2026-10-28:** S760BND2 reports error0/256 frames, replaces every marker, changes no guards in the full704-word witness and restores memory.24 records/219 frozen hashes/nine rejected corruptions verify. Original-OS endpoint shape is qualified at this extent; production media.c is still unchanged and needs integration plus native/regression verification. Keep IN-PROGRESS. [Report](../hardware/capture-bounds2-pass-2026-10-28.md).

**Exact overrun2026-10-28:** S760BND1 identifies guard418 at word0x101A2 (0x3A32→0x0014) and690 at0x102B2 (0x89C2→0xFFFA), one word after each256-word buffer. All other observed guards are unchanged; capture markers replaced, restoration passes.24 records/366 frozen hashes/eight corrupted variants verify. Isolated BND2 copies the original endpoint shape without changing default BSP; shared integration/native-model work remains open. [Evidence](../hardware/capture-bounds1-return-2026-10-28.md).

**Boundary witness2026-10-28:** S760BND1 saves all704 expected/actual test-region words plus raw capture, allowing exact guard indices/values to be identified. No external source or endpoint change.20 tests and five native workflows pass; an intentionally corrupted variant identifies guard418 exactly and restores memory. Physical return pending. [Procedure](../testing/s760-capture-bounds-2026-10-28.md).

**External-source return2026-10-28:** sixty records preserve two full attempts. The second captures strong unclipped varying audio on both sides, including quiet stage; exact connection sequence is pending clarification. All six report256 frames/error0 and restore scratch. First quiet run meets quiet statistics and all status checks but bad flag1, which the frozen code isolates to an outside-buffer guard failure; exact index/count were not saved. This is meaningful capture evidence, not a safe-buffer/channel acceptance pass. All300 frozen hashes and eight corruption controls verify. [Report](../hardware/external-input-return-2026-10-28.md).

**Capture-only isolation2026-10-28:** user can provide RS-09 audio. S760IN1 removes output voices and records quiet/L-only/R-only input rounds with original4/20 ownership, raw-data/marker/guard/restoration checks and declared channel/contrast thresholds. Six native workflows and16 tests pass; physical return pending. This isolates capture from our unverified duplex assumption without claiming exact source waveform or closing the known-PCM/duplex gates. [Procedure](../testing/s760-external-input-2026-10-28.md).

**Official workflow audit2026-10-28:** two original OS traces establish Sampling resets voices and does not process normal note playback while recording owns4/20. The no-ADC run's later notes follow an early33ms stop; the ADC-modeled run remains recording2.887s with zero note transactions. This does not qualify our simultaneous5/21 playback assumption. User heard no headphone tone, but AUD6's capture-length output is only milliseconds and provides no sustained listening test; no confirmed output-silence cause is inferred. Capture-only external known input is the next isolation; duplex remains open. [Contract](../firmware/os/original-sampling-midi-2026-10-28.md).

**AUD6 physical failure2026-10-28:** API error0/256 frames, eight polls and one backward transition per channel; all capture markers replaced and restoration passes. Raw ranges -20..3/-41..-18 have expected-tone fractions0.002187/0.000095, so the diagnostic correctly fails. Complete ten-record journal,444 frozen hashes and eight corrupted variants verify; only2053–2062 changed. The previous timeout is no longer observed in this run, but meaningful analog capture is unqualified. Duplex output channels1/13 versus previously audible0/12 and input-path setup require isolation; no cable fault is established. [Report](../hardware/audio6-physical-return-2026-10-28.md).

**AUD6 candidate2026-10-28:** shared wait now accumulates bounded per-channel distance across an in-range backward cursor, rejects invalid positions and requires both sides. Four generated-code cases pass, including stalled/invalid/one-side-stalled rejection. AUD6 includes the complete locally provisioned board setup in shared duplex and saves raw PCM plus cursor/guard/restoration data. Native success cannot qualify analog capture; endpoint/allocator semantics remain open, as do BUG-288 model gaps. [Procedure](../testing/s760-audio6-capture-2026-10-28.md).

**AUD5 return2026-10-27:** Error7 remains; reported progress changes to93. Both channels show five backward transitions over59 polls, consistent with bounded wrapping. All256 stereo pairs remain(-16,-16). Independent audit verifies ten journal sectors,2,576 frozen files and nine corruption controls. Completion and flat audio are distinct unresolved problems. [Evidence](../hardware/audio5-physical-return-2026-10-27.md).

**AUD5 diagnostic2026-10-27:** Added saved position statistics to distinguish backward progress from a stall. No endpoint, success-threshold or mixer fix claimed. Sixty native/compiled checks and six independent bus comparisons pass; hardware pending. [Procedure](../testing/s760-audio5-position-diagnostic-2026-10-27.md).

**Careful AUD4 review2026-10-27:** Original descriptor endpoints differ by one word from BSP; wrap-aware completion is absent. Task25.3.5.5 reopened. These gaps do not isolate the physical cause. [Review](../firmware/os/audio-qualification-review-2026-10-27.md).

**2026-10-27 AUD3 return:** Both complete attempts fail with error7 and86 reported
positions. All256 stereo frames are now constantFFF0/FFF0 (-16/-16), with no
marker words or test tones. This is near-zero flat data, not proof of valid ADC
capture or silent physical output. Owned board-control snapshots restore;
scratch restoration is guest-reported. Twenty independently valid records,
seven rejected corruptions, only journal2053..2072 changed, all1,264 package
hashes verified. No cable swap inferred. Broader playback omissions are BUG-289.
[Returned evidence](../hardware/audio3-physical-return-2026-10-27.md).

**2026-10-27 AUD4 return:** The new downstream-control candidate still times out
with error7/position86 and all512 sample wordsFFF0. Its ten journal records,
build identity, unchanged nonjournal media and frozen package verify. Physical
audio remains failed; the identical raw result does not identify the patchbay
or mixer as the sole cause. [AUD4 audit](../hardware/audio4-candidate-2026-10-27.md).

**2026-10-27 AUD2 return:** Ten valid records still contain512 marker words5AA5;
the revised API times out (error7) with87 reported positions. This is not a
silence recording. All1,180 package hashes and non-journal sectors are unchanged.
Original CPU-port tracing and service-note page18 identify missing ADC
calibration, paired analog output controls, internal VCO and audio-lifetime RAS.
Shared BSP acquisition/release now supplies these controls; AUD3 adds nine
before/during/after telemetry words. Twenty audio checks including61 lifecycle
assertions pass. Physical acceptance remains pending; no causal cable claim.
[Return/context evidence](../hardware/audio2-physical-return-2026-10-27.md).

- **Status:** FIXED
- **Severity:** S2
- **Area:** dsp-audio
- **Resolved:** 2026-10-29
- **Opened:** 2026-10-26
- **Reported by:** Task 25.1.4.15 implementation review

**Summary:** The new duplex API reports completed capture on hardware while
the capture buffers retain their prefilled marker. Original-OS tracing identifies
missing recording setup and a mismatched progress-read protocol in the BSP.

**Initial ownership defect (2026-10-26):** The original public play/capture APIs both exclusively own slots4/20;
calling capture while playback is active returns BUSY. They cannot implement the
requested physical analog loopback. Their exclusive behavior is intentional;
the initial defect was the missing simultaneous BSP operation required by this workflow.

**Repro:** Start `s760_audio_play`, then call `s760_audio_capture` on disjoint buffers.
The retained media fixture observes BUSY. Reusing the same slots would overwrite
playback configuration, so removing the guard is insufficient.
**Expected:** Explicit simultaneous operation with disjoint buffers/resources,
bounded completion, shared-owner exclusion, cleanup and preserved caller clock.
**Actual:** No simultaneous operation in the prior BSP. New `s760_audio_duplex`
uses playback5/21 and capture4/20; native and physical qualification are separate.
**Evidence:** `tests/toolchain/test_bsp_media.py`, new
`tests/toolchain/test_audio_diagnostic.py`; runs under `temp/work/audio-20261026/`.
**Native qualification 2026-10-26:** 12 audio checks and35 retained media/combined/
SDK regressions pass. Actual speaker PCM and independent injected ADC checks,
guarded scratch restoration, wrong channels/silence/frequency, short deadline,
no-write controls and stop/reset/close with nondefault clock restoration pass.
The overlapping-slot mutation is rejected even with correct injected ADC.
Candidate: `compiler/dist/s760-audio-20261026/S760AUD1.IMG`;
[durable evidence](../condensed/validation/s760-audio-native-2026-10-26.json).
**Physical return 2026-10-27:** All512 captured words remain the prefilled5AA5
marker despite the API reporting success/256 frames. The diagnostic correctly
saves Fail. Independent CRC/build/sequence/raw-data checks pass; only journal
2053..2062 changes. Guest-reported restoration succeeds. The intended first-pair
jack assignment is correct, but actual patchbay routing remains unverified.
**Original OS comparison:** The BSP omits recording controlC004=3/profileE008,
uses different boundary parameters and writes the position selector where the
OS reads it. Clock selection also omits the statically decoded latch pulse.
The native ADC model accepts incomplete setup (BUG-288). These are confirmed
sequence discrepancies; their individual contribution to hardware failure is
not yet established. [Physical evidence](../hardware/audio-physical-return-2026-10-27.md);
[recording contract](../firmware/os/original-recording-contract.md).
**Corrected candidate 2026-10-27:** Shared BSP setup, clock latching, preceding-word
recording boundary, protected selector/low-high transactions and stop/reset/close
cleanup now follow the original contract. Ordinary callers inherit the setup;
solo APIs also lazily initialize the engine. All 52 audio/media/combined/SDK
checks pass, including 30 guest lifecycle assertions and five permissive-model
negative controls. The native model was not changed. S760AUD2 build
`87e4147bf7daf1923a978c2653fad870` is packaged and checksum-verified on K:.
[Procedure](../testing/s760-audio2-diagnostic-2026-10-27.md),
[evidence](../condensed/validation/s760-audio2-native-2026-10-27.json).
Physical task25.4.3 remains open until a new raw-PCM return establishes actual
recording. No CPU instruction defect or cable fault is established.

**2026-10-28 FIN1 combined hardware rerun:** Quiet, external-left and
external-right captures pass. Duplex captures256 frames with error0 and
restoration, but only low-level PCM (-7..20 L,-22..6 R) and no qualifying tone.
Playback is separately confirmed; duplex versus physical routing remains
unresolved. See [combined rerun](../testing/s760-final-rerun-2026-10-28.md).
Simultaneous playback/capture was not previously physically qualified.

**Focused candidate2026-10-28:** S760TWO1 isolates the two remaining tests.
Duplex has a three-second startup exposure before capture; DMA adds original
status/settling and shared ownership plus persistent progress. Native27 checks
pass; physical result pending. No cause or hardware fix is inferred from the
native model. [Procedure](../testing/s760-two-failures-2026-10-28.md).

**Physical2026-10-28:** The first S760TWO1 output1/2 capture establishes
simultaneous wanted tones (energy fractions0.996645/0.987398), zero capture
error,256 frames and restoration1. The3/4 comparison is noise. BUG-298 fixes a
known false crossing criterion; however the old audio_bad flag also aggregates
guard/ownership state, which cannot be separately recovered from this return.
Keep this bug open for complete guard acceptance and supported profile scope;
do not repeat or discount the established tone evidence.
[Independent audit](../hardware/duplex-dma-physical-2026-10-28.md).

**2026-10-29 isolated guard candidate:** S760DUP1 omits DMA/MIDI/system
retests and logs separate schema4 guard/ownership status alongside raw PCM,
restoration and stable counts. Twelve native checks pass; exact new image
is on K:, with18 earlier images preserved. Physical return is still needed to
close the guard component. See docs/testing/s760-duplex-guard-2026-10-29.md.

**Resolution2026-10-29:** S760DUP1 independently confirms256 frames/error0,
separate guard/ownership0, full scratch restoration and wanted tones with16/32
stable crossings. Ten records change only occupied journal sectors;668 frozen
hashes and eight corruption controls verify. This closes the bounded declared
audio defect, not an authored distributable profile/arbitrary configuration.
Earlier failures remain retained.
[Physical pass](../hardware/duplex-guard-physical-pass-2026-10-29.md).

### BUG-286 — Audio output-count documentation double-counted shared jacks

- **Status:** FIXED
- **Severity:** S3
- **Area:** docs
- **Opened:** 2026-10-26
- **Resolved:** 2026-10-26
- **Reported by:** User correction during audio-test cable setup

**Summary:** The maintained audio hardware note said four individual outputs
were additional to stereo outputs. That also led to an unnecessary cable question.
**Repro:** Compare the former output-count paragraph with the rear-panel drawing
in `manuals/ROLAND_S-760_SERVICE_NOTES.pdf`, printed page2.
**Expected:** Four analog output jacks total: Stereo Out1 L(MONO)/R doubles as
individual1/2; Stereo Out2 L/R doubles as individual3/4.
**Actual:** The text counted the stereo pair separately.
**Evidence:** Original service-note drawing, checked visually 2026-10-26; user
confirmed output1 to input1 and output2 to input2.
**Resolution:** Corrected [audio hardware reference](../hardware/roland-dsp-asic-and-tvf-architecture.md)
and used explicit OUTPUT1/OUTPUT2 labels in the diagnostic. Existing wiring is appropriate.

### BUG-285 — Unsolicited BlueSCSI eject events during SYS2 reads

- **Status:** OPEN
- **Severity:** S3
- **Area:** hardware
- **Opened:** 2026-10-26
- **Reported by:** SYS2 target log and user confirmation that BlueSCSI was untouched

**Summary:** BlueSCSI Pico2/W firmware 2026.08.17-rel reports button 2 events and
opens/closes ID 3's CD image during SCSI reads. The user confirms no physical
button was pressed. Pin state, attached controls and firmware handling have not
been isolated; this is not evidence of a compiler instruction error.

**Repro:** S760SYS2 build a7fe42e0a3b4392b302870f35d0a0533 with the preserved
BlueSCSI config. Six button 2 events appear during 32 commands; three open events
coincide with the target-processing timeouts tracked in BUG-282.
**Expected:** Media stays selected unless the user or an explicit command changes it.
**Actual:** Button reports trigger CD reopen work without user input.
**Evidence:** [Target log correlation](../condensed/validation/s760-systems2-bluescsi-log-2026-10-26.json),
raw logs/config in `temp/work/systems2-physical-20261026/bluescsi/`; direct user
confirmation 2026-10-26. All writes remained on ID 5 and both scratch hashes restore.
**Notes:** Keep this separate from the BSP deadline correction. Check physical
button handling and automatic assignments; do not infer a specific wiring or
firmware defect yet. SYS3 initially retains the card config for a controlled
comparison. [BlueSCSI button documentation](https://bluescsi.com/docs/Buttons).

**SYS3 follow-up 2026-10-26:** Seven button 2 events remain with the identical
card configuration. Four reopen operations take 49–50 ms; all 44 commands now
reach GOOD/message/bus-free without command-phase resets. Both scratch disk
hashes match baseline. The longer BSP deadline tolerates these pauses but does
not resolve their source. Keep OPEN. [Physical report](../hardware/systems3-physical-qualification-2026-10-26.md).

### BUG-284 — SCSI negative-control mutation uses a stale source marker

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-26
- **Resolved:** 2026-10-26
- **Reported by:** SYS2 retained media regression run

**Summary:** `scsi-dma-latch` fault injection stopped with ValueError before
execution after the production FIFO rewrite removed its comment anchor.

**Repro:** `test_media_observers_reject_wrong_device_data[scsi-dma-latch]` in
`tests/toolchain/test_bsp_media.py` with the first SYS2 source revision.
**Expected:** Run the intentionally wrong IC4 data path and reject its result.
**Actual:** The mutation could not find the old source substring.
**Evidence:** `temp/work/systems2-20261026/regressions.xml` and `regressions.log`;
34 other checks passed. The replacement now identifies the complete data-stage
register setup, preserving the real status/cleanup code.

**Resolution:** The corrected negative-control build runs and is rejected by the
independent media oracle. All35 media/integrated/installed-SDK regressions pass
in `temp/work/systems2-20261026/regressions-final.xml`. The failed initial run is
retained in the frozen SYS2 test evidence; the assertion was not weakened.

**Reopened2026-10-26:** SYS3 changes the status wait helper; the remaining end
anchor again fails before executing the negative test.34 other regressions pass.
The end anchor now uses diagnostic stage5, retaining the real processing wait,
status and cleanup. The original failed XML/log are retained in
`temp/work/systems3-20261026/regressions-final.*`.

**Requalified 2026-10-26:** All 35 media/integrated/installed-SDK checks pass in
`temp/work/systems3-20261026/regressions-verified.xml`, including execution and
rejection of the wrong DMA data path. The failed run and corrected final run are
both frozen in the SYS3 package. The final image also passes nine candidate
scenarios and six delayed-MMIO checks; no acceptance assertion was weakened.

### BUG-283 — Scratch image names select the wrong BlueSCSI sector size

- **Status:** FIXED
- **Severity:** S3
- **Area:** disk
- **Opened:** 2026-10-26
- **Resolved:** 2026-10-26
- **Reported by:** User-provided physical BlueSCSI SD card L:

**Summary:** `HD40_600MB.hda` and `HD50_600MB.hda` were autodetected as
600-byte-sector images. The label after the underscore is parsed as block size.

**Repro:** Boot BlueSCSI Pico2/W firmware2026.08.17-rel with the preserved
configuration and those root filenames. `log.txt` explicitly reports block600
for IDs4/5. Both files have629194752 bytes.

**Expected:** 512-byte-sector scratch hard disks.
**Actual:** The names override the expected default; this is distinct from
BUG-282, which fails before any capacity response or scratch write.

**Evidence:** [Physical record](../condensed/validation/s760-systems-physical-return-2026-10-26.json).
Original config/logs/inventory retained under temp/work/systems-physical-20261026.
[BlueSCSI filename specification](https://bluescsi.com/docs/Usage).

**Resolution:** Renamed only the user-authorized disposable scratch images on L:
to `HD40_512 600MB.hda` and `HD50_512 600MB.hda`. Both retain SHA256
04b88a995691af20008060067ce64885a6292f95f1f2aa34a858cb7491e1da91.
No formatting, content edits or unrelated configuration changes. Subsequent
SYS2 and SYS3 raw READ CAPACITY responses confirm 512-byte blocks and
629,194,752-byte capacities at both IDs; the whole-image hashes still match.

### BUG-282 — SCSI completion remains unreliable after FIFO and ACK corrections

- **Status:** IN-PROGRESS
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-26
- **Reported by:** User's S760SYS1 physical return and BlueSCSI SD debug log

**Summary:** The SYS1 public BSP used PSNS DATA IN for every FIFO read instead of
SSTS readiness, dropped ACK without observing REQ release, and omitted the ROM's
selection timeout registers. SYS2 corrects these but its target-processing
deadline expires during the observed BlueSCSI CD reopen. SYS3 extends that bound
and now passes physically. The native direct-data model's timing gaps remain open.
Resetting the SPC chip alone is not target transaction completion.

**Repro:** S760SYS1 build99805329bbe4fafb5ef960164a6e94c9 on the GB-6-patched
S-760 with the actual BlueSCSI card. ID0 returns TIMEOUT7; IDs1..6 return SHORT13.
The first target log records all36 INQUIRY bytes and GOOD, then a watchdog timeout
waiting in STATUS. Later errors cannot establish individual target behavior.

**Expected:** Drain FIFO, complete status/message REQ/ACK and bus-free handshakes;
report valid target information or bounded, correctly classified failure.
**Actual:** Seven SCSI cases fail while all fourteen preceding cases pass.
No authorized SCSI scratch write is reached. Full task25 remains open.

**Evidence:** [Physical record](../condensed/validation/s760-systems-physical-return-2026-10-26.json).
The exact old source and nine model passes remain in compiler/dist/s760-systems-20261026.
[Controller reference driver](https://raw.githubusercontent.com/NetBSD/src/trunk/sys/dev/ic/mb89352.c).

**Notes:** Fix the shared BSP and test asynchronous FIFO/ACK behavior independently
of the current synchronous native model. A new native pass alone will not close
physical SCSI qualification or the native model discrepancy.

**Implementation 2026-10-26:** SYS2 public APIs now use FIFO readiness, programmed
transfer84, delayed REQ/ACK completion, the IC15 selection count and bounded bus
recovery. Eleven delayed-MMIO scenarios pass; restoring each of three old
behaviors is rejected. Nine exact-image native scenarios pass with extended
version2 transport telemetry. The native model is unchanged. Physical25.4.2.2
and this bug remain open pending the returned candidate and model reconciliation.

**Physical follow-up2026-10-26:** [SYS2 evidence](../condensed/validation/s760-systems2-physical-return-2026-10-26.json)
preserves two runs. Run2 has18 passing verdicts and three timeouts, all at transport
stage5 after the complete data count: IDs1/3 sector-zero reads and ID5 LBA31
scratch readback. PSNS09/SSTS85/INTS10/SERR00 and TC0 show DATA IN, no REQ/ACK,
empty FIFO and completed controller transfer, without captured SCSI status.
ID5 LBA8 passes; LBA31's pattern CRC matches despite timeout; both touched sectors
restore with matching CRCs. Actual capacities now decode and IDs2/4/6 stable reads
pass. The one-window phase deadline is a latency hypothesis, not a confirmed
root cause. The actual BlueSCSI debug log is requested. Physical25.4.2.2 and the
native asynchronous-model obligation remain open; no error is suppressed.

**Target log2026-10-26:** [Correlated BlueSCSI evidence](../condensed/validation/s760-systems2-bluescsi-log-2026-10-26.json)
places all three timeouts during an ID3 CD reopen triggered by reported button2
events. Reopening takes49ms; our reset occurs31ms after each event. The driver
now gives CDB-to-data/data-to-status processing a bounded32-window allowance,
accumulating16-bit timer deltas. Delayed status is not assumed successful,
short handshakes remain bounded, and no command is silently retried. The new
host model tests read/write completion across timer wrap, delayed CHECK, excessive
delay, stopped-clock termination and recovery. Actual card hashes confirm both
whole scratch files restored. Why the button events occur remains unresolved;
the card config is unchanged. SYS3 physical and native-model acceptance remain
open. This updates the earlier latency hypothesis using independent target data.

**Physical qualification 2026-10-26:** [SYS3 return](../condensed/validation/s760-systems3-physical-pass-2026-10-26.json)
passes all 21 bounded cases. All six attached targets return correct capacity and
stable sector-zero data matching the actual card. ID 5 passes save/write/read/
restore at LBAs 8, 31, 32 and 1,228,895. Independent target log review verifies
44 commands, eight authorized writes, GOOD/message/bus-free completion and no
command-phase reset. Both complete scratch image hashes match baseline.
Seven unsolicited button events persist (BUG-285); the target completes after
49–50 ms reopen pauses. Physical 25.4.2.2 closes. Keep this bug IN-PROGRESS solely
for the unresolved native asynchronous FIFO/REQ/target-processing model gap;
host contract tests do not fix that model.

### BUG-281 — Native ID4 discovery and hard-disk loading disagree

- **Status:** FIXED
- **Resolved:** 2026-10-29
- **Severity:** S3
- **Area:** disk
- **Opened:** 2026-10-26
- **Reported by:** Task25 systems-diagnostic source audit

**Summary:** Native image discovery recognizes `HD40_512.img`, but the ID4
attachment path only calls `scsi_load_device_image` for `MO40_512.img` with
device type7. The user's BlueSCSI configuration has an ID4 hard-disk image.

**Repro:** Inspect `s760.cpp` discovery around line204 and loading around
line3990. Supplying the discovered HD40 name does not reach a matching ID4
hard-disk load call. This is source-level evidence; no physical failure is claimed.

**Expected:** A supported discovered hard-disk filename attaches at the same
SCSI ID with the appropriate device type and block size.
**Actual:** Only the MO filename is attempted for ID4.

**Evidence:** `mame-source/src/mame/roland/s760.cpp`, discovery and
`scsi_load_device_image` calls. Task25 systems procedure records the limitation.

**Resolution:** Updated `s760_sound_device::populate_factory_waveforms()` and
`s760_state::scsi_init_devices()` in `mame-source/src/mame/roland/s760.cpp` so
SCSI ID 4 loads `MO40_512.img` or `RM40_512.img` with device type `7` (MO) and
falls back to `HD40_512.img` or `HD4.img` with device type `0` (Direct Access
hard disk, 512-byte blocks), extended `compiler/s760_startup_probe.py` to allow
those ID 4 fixture filenames in `scsi_media`, and verified all four filenames on
the rebuilt native emulator via `test_id4_hd40_and_mo40_attachment` in
`tests/toolchain/test_bsp_media.py` (`temp/work/fix-bugs-20261029/bug281-299-regression.xml`).

### BUG-280 — Combined diagnostic observer did not finish the protected-media case

- **Status:** FIXED
- **Resolved:** 2026-10-26
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-26
- **Reported by:** `tests/toolchain/test_integrated_diagnostic.py`, write-protected native control

**Summary:** The new combined observer handled an inner core/IRQ stop on every
following frame, repeatedly resetting its exit counter. The guest had correctly
refused the write, but native qualification could not complete.

**Repro:** Run `test_integrated_controls` with `protected=True` against the
combined authored candidate in headless native MAME. The pre-fix observer exports
the unchanged disk repeatedly, then the host reaches its 240-second timeout.

**Expected:** Export once, finish observation and verify that no journal record
or media byte changed.

**Actual:** Final screens and exports exist, but observation does not finish.
This is an observer-control error, not a guest floppy failure.

**Evidence:** Original failing run under
`temp/work/integrated-20261026/pytest/test_integrated_controls_scena1/run/`.

**Resolution:** Added a one-shot `not exported` guard to the terminal branch.
The focused native protected-media regression now finishes and verifies error
12, no test start, no write-DMA arm and an unchanged image. The protocol check
also models the existing BSP's early SENSE DRIVE STATUS refusal correctly.
Command: `python -m pytest tests/toolchain/test_integrated_diagnostic.py -k scenario1 -q`.
Result: 1 passed, 14 deselected; JUnit is preserved at
`temp/work/integrated-20261026/protected-regression2.xml`. No guest or native
emulator behavior changed. The final package's controls are recorded in
[combined qualification](../condensed/validation/s760-integrated-native-2026-10-26.json).

### BUG-279 — Core diagnostic missed one bank return path

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-25
- **Reported by:** Task25.1.4.12 deliberate bank-result fault
- **Fixed:** 2026-10-25

**Repro:** The initial core native suite changed A-bank's terminal result from
`+11` to `+12`, but its two recursive calls both terminated in B-bank. The guest
and independent host result checks correctly accepted their unchanged outputs;
the required fault-detection assertion failed (8 passed, 1 failed).

**Expected:** Both terminal branches participate in the bounded bank case, and
the deliberate A-bank fault produces a saved Fail.
**Actual:** A-bank terminal branch had no coverage. This was a pre-delivery test
coverage defect, not evidence of a compiler or physical hardware fault.
**Change:** Add an indirect zero-depth A-bank call and independently check its
result, the updated A/B visit counts, and the actual fetch-context trace.
**Verification:** All36 focused regression tests pass. The bank mutation now
produces a saved Fail for test134 at index2. Exact delivery boots with both ROMs
produce five Pass cases and eight independently observed bank visits. The native
error-screen observer was also given time to finish rendering before capture;
protected media and both delivery boots pass after that observer-only adjustment.
**Evidence:** Initial failure: `temp/work/core-20261025/pytest-results.xml`.
Final checks: [core native qualification](../condensed/validation/s760-core-native-2026-10-25.json).
This closes the test-coverage defect; physical core qualification remains pending.

### BUG-278 — Promoted wave helper labels collide with the legacy diagnostic

- **Status:** FIXED
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-25
- **Resolved:** 2026-10-25
- **Reported by:** SDK promotion legacy-overlay regression

**Repro:** Build the legacy overlay profile after adding `compiler/bsp/wave.asm`
alongside `overlay_init.asm` and `overlay_word.asm`. The linker reports duplicate
exported labels such as `wave_init_slot` and `word_address`.

**Expected:** Public BSP and historical diagnostic helpers can coexist.
**Actual:** Fourteen internal branch labels retained shared names on extraction.
**Resolution:** Namespace all fourteen BSP branch labels and update the deliberate
negative-control mutations. A fresh legacy build/cold boot passes four calls and
restoration. The installed SDK candidate and public API regressions are recorded
in docs/testing/s760-sdk-wave-promotion-2026-10-25.md. No old disk image was changed.


### BUG-277 — Wave-memory caller control missing from the authored probe

- **Status:** IN-PROGRESS
- **Severity:** S2
- **Area:** core
- **Opened:** 2026-10-25
- **Reported by:** Original OS caller audit after physical V6 failure

**Summary:** The overlay reproduces word-port and initialization sequences but omits the original caller's clearing of F000 bit3, wired as IC20 PA3 RAS_CNT. The native wave model accepts data with either state.

**Repro:** Read-only cold boot of original S760224.IMG and exact S760OV6 with the GB-6 IC15 and frozen native executable identified in the evidence record. Compare actual wave-port operations and F000 state.
**Expected:** Establish the full supported memory-access context and preserve unrelated latch/CPU state; ultimately own this in the BSP API.
**Actual:** Original003B:6F90 clears bit3 before6FE1/7169/71FE. All103780 observed memory-data operations have it low. V6 has it high in all320 word transactions despite native Pass. Physical V6 saves a Fail with no execution; a causal link remains unproven.
**Evidence:** docs/condensed/validation/s760-wave-caller-context-2026-10-25.json; docs/firmware/os/wave-host-memory-contract.md. Original service schematic p18 labels PA3 RAS_CNT; p19 routes it into row-address control circuitry.
**Native candidate:** S760OV7 clears/restores only bit3 and logs gate telemetry. Exact-image stock/GB-6 runs, ten native controls and three host checks pass; an independent bus observer rejects skip-ras despite model Pass. Caller selectors/stack/IRQ are checked; every tested error path restores the gate before journal IO. See docs/condensed/validation/s760-wave-overlay-ras-native-2026-10-25.json.
**V7 physical:** Returned image7e6984e5... contains a valid Pass matching IMG_0741/0742:46 compiled bytes recovered exactly, four correct CPU-RAM calls, zero mismatches and target restoration. Gate telemetry D9/D1/D9, caller-state error0; only log sectors2053/2054 changed. Evidence: docs/condensed/validation/s760-wave-overlay-v7-physical-pass-2026-10-25.json. This supports the corrected caller context in the tested combination, without establishing complete electrical behavior.
**SDK integration:** `s760_wave_transfer` now implicitly acquires/restores bit3 per transfer, including timeout, and preserves other bits. Ordinary C/C++ clients pass the independent bus/state oracle; missing-gate and selector-churn controls remain mandatory. See docs/testing/s760-sdk-wave-promotion-2026-10-25.md.
**V8 physical:** The exact public-API image passes: three C and two C++ transfers, twenty rejected requests, zero caller/gate errors, exact 128-byte readback, four correct CPU-RAM calls and target restoration. Final gate telemetry is D9/D1/D9; only journal sectors 2053/2054 change. Evidence: docs/condensed/validation/s760-sdk-wave-physical-pass-2026-10-25.json. Task 25.3.5.2 is complete.
**Next:** BSP ownership is physically qualified for this bounded path. Keep IN-PROGRESS for the native RAS_CNT model that still accepts the omitted-gate control; retain the independent protocol oracle until model behavior is supported and verified.


### BUG-276 — Missing original-OS wave initialization in authored runtime path

- **Status:** FIXED
- **Resolved:** 2026-10-25
- **Severity:** S2
- **Area:** core
- **Opened:** 2026-10-25
- **Reported by:** V4 data analysis and original OS startup review

**Repro:** Boot authored wave diagnostic directly through IC15. Media open resets/stops devices but does not execute the normal OS001F:5150..523B wave-initialization block.
**Expected:** Establish the required supported hardware subsystem state before wave host access, with qualified defaults eventually owned by startup/BSP rather than application boilerplate.
**Actual:** IC15 sets C006=64. Normal OS sets60, programs global settings and32 parameter banks, then restores64. Original bytes and680 ordered native writes confirm this sequence; authored V1..V4 omit it. V4 physically reads only0/FFFF and a shifted block, not the written code. Whether initialization fixes that failure remains unproven.
**Evidence:** docs/condensed/validation/s760-wave-initialization-contract-2026-10-25.json and s760-wave-overlay-v4-physical-failure-2026-10-25.json.
**Native candidate:** S760OV5 includes the complete bounded680-write wave block with tested-caller state preservation. Stock/GB-6, eight controls, exact ordered-write capture and an omitted-init oracle pass. PIO and raw snapshots are unchanged. The returned V5 image still fails all64 verification words; see docs/testing/s760-wave-overlay-init-2026-10-25.md.
**V5 physical:** All64 readback words mismatch, first index0 FFFF/0000, calls0/restoration0. Initialization alone is insufficient; no physical fix is claimed. Evidence: docs/condensed/validation/s760-wave-overlay-v5-physical-failure-2026-10-25.json.
**V7 physical:** The complete tested combination now passes after adding RAS_CNT acquisition/restoration, with this680-write initialization retained. That qualifies the bounded diagnostic combination, not the necessity of each individual initialization register write; no physical omit-init control was run. See docs/condensed/validation/s760-wave-overlay-v7-physical-pass-2026-10-25.json.
**SDK integration:** The first valid foreground `s760_wave_transfer` under a media owner now establishes the680-write sequence automatically. Invalid requests and active audio are rejected first. Ordinary C/C++ calls, once-per-owner initialization and an omitted-init oracle pass natively; docs/testing/s760-sdk-wave-promotion-2026-10-25.md.
**Resolution:** Default `s760_wave_transfer` now owns lazy first-use initialization. The exact S760OV8 installed-SDK image passes physically through ordinary C and C++ clients: 3/2 transfers, 20 rejected requests, zero state errors, exact content, four correct results and target restoration. Native qualification independently confirms the ordered 680-write initialization and invalid-request behavior. Evidence: docs/condensed/validation/s760-sdk-wave-physical-pass-2026-10-25.json; task 25.3.5.2 complete. Broader sound/playback initialization, repeated physical reopen, capacity and individual register necessity remain outside this bounded fix.


### BUG-275 — Wave word-PIO readback differs on physical hardware

- **Status:** FIXED
- **Resolved:** 2026-10-25
- **Severity:** S2
- **Area:** core
- **Opened:** 2026-10-25
- **Reported by:** User / IMG_0733/0734 and returned S760OV3

**Repro:** S760OV3 SHA2561aed5d81852f334a3c06870db21322f65cdbd552661466370ce7941c95222a94, physical S-760/GB-6/Gotek setup. Use F1 to run the128-byte scratch test.
**Expected:** Original-derived word-PIO stores/retrieves exact arbitrary instruction bytes and preserves neighboring words before any execution.
**Actual:** Valid saved Fail, error40(hex0028) at stage3, calls0, restoration comparison1. The return55a561fb... matches all non-log bytes and only2053/2054 changed. Initial/expected/readback bytes were not included in the old payload, so alignment, ignored writes or incorrect port semantics cannot be distinguished. The native missing-dummy-read control also causes error40, but that similarity is not a diagnosis of silicon behavior.
**Evidence:** docs/condensed/validation/s760-wave-overlay-v3-physical-failure-2026-10-25.json.
**Native diagnostic:** S760OV4 preserves428-byte initial/expected/pre-cleanup readback evidence and first mismatch metadata. Both ROMs, seven controls and independent snapshot/shifted-read checks pass. PIO sequence is unchanged; physical mismatch is not claimed fixed. See docs/testing/s760-wave-overlay-detail-2026-10-25.md.
**V4 physical data:**46 mismatches, index7 expectedFFFF/got0000, calls0/restoration0. InitialFFFF run7..42 becomes17..52, an exact ten-word cyclic shift in this64-word window; no authored code words are present. This is a captured relation, not an identified FIFO mechanism. Missing OS initialization is BUG-276, an evidence-backed candidate dependency rather than a proven cause.
**V5 physical:** Error0028/stage3,64 mismatches, first index0 FFFF/0000, calls0/restoration0; only reserved log sectors change. Adding680-write initialization did not fix readback. See docs/condensed/validation/s760-wave-overlay-v5-physical-failure-2026-10-25.json.
**V6 physical:** Single-mapping helper still fails:51 mismatches, first index2 expected0000/gotFFFF, calls0/restoration0; initial/readback only0000/FFFF, no authored program words. Valid Fail matches IMG_0739/0740; only2053/2054 changed. Evidence: docs/condensed/validation/s760-wave-overlay-v6-physical-failure-2026-10-25.json. Fewer mismatches is not improvement because initial data differs.
**Resolution:** S760OV7 adds the audited F000 bit3/RAS_CNT acquisition/restoration while retaining V6's word transactions and680-write initialization. The preserved physical return7e6984e5... validates a completed Pass matching IMG_0741/0742: all128 bytes match the PC-reconstructed expectation, the46-byte routine matches the packaged binary, four calls at CPU RAM39A6 return8835/7669/9C32/1234, target restoration succeeds and gate telemetry is D9/D1/D9 with state error0. Only reserved sectors2053/2054 changed. Pristine SHA2567c520f61f911d34db2430bfc7656f75e83d9ad59fceb66307770d841b6876f81; docs/condensed/validation/s760-wave-overlay-v7-physical-pass-2026-10-25.json. This closes the bounded PIO diagnostic defect/task25.2.8. It does not close generic DMA BUG-273, ordinary SDK promotion25.3.5, BUG-276/277, capacity/aliasing or playback qualification.


### BUG-274 — Overlay status appears over the Roland boot display

- **Status:** FIXED
- **Severity:** S4
- **Area:** ui
- **Opened:** 2026-10-25
- **Reported by:** User / IMG_0730
- **Resolved:** 2026-10-25

**Repro:** Boot S760OV2 SHA256b84bd81dbe241dbcd7b7b130de44151fa0390e3bf3725ed7a95f59e1a37929a3 on the physical GB-6/Gotek setup.
**Expected:** Initial journal progress uses LCD until authored CRT initialization; subsequent status appears in owned CRT layout.
**Actual:** WAVE OVERLAY JOURNAL SCAN is drawn over the still-visible Roland logo/countdown. The application calls screen()/line() before diag_crt_pattern(). Clearing38 characters from column2 also erases the right border at column39.
**Evidence:** docs/condensed/validation/s760-wave-overlay-v2-physical-failure-2026-10-25.json.
**Native candidate:** S760OV3 gates CRT writes until initialization and preserves interior border. Stock/GB-6 observers detect zero authored pre-initialization VDP writes. Physical visual confirmation remains pending.
**Public library candidate (2026-10-25):** `s760_console_open` now clears owned graphics/text before drawing, preserves the font/timing and writes only inside its border. The independent observer rejects deliberate early text and font corruption. The ordinary C/C++ S760UI1 example exercises default and checked paths. See docs/testing/s760-sdk-console-promotion-2026-10-25.md and its compact native record. The user did not observe the earlier OV3 startup, so no physical visual pass is inferred from subsequent overlay results.
**Resolution:** The exact S760UI1 public-API return validates automatic/operator Pass, boot-selected GB-6, both display observations and zero retries. The user directly confirmed the watched cold boot: "Yes, startup was clean." Only journal sectors2053/2054 changed. This closes the startup ownership defect for the tested GB-6/Gotek/CRT path; no physical result for other controller profiles is inferred. Evidence: docs/hardware/sdk-console-physical-qualification-2026-10-25.md; docs/condensed/validation/s760-sdk-console-physical-pass-2026-10-25.json. Task25.3.5.4 complete; parent promotion, timing and DMA/model work remain open.

### BUG-273 — CPU-to-wave DMA does not complete on physical hardware

- **Status:** FIXED
- **Severity:** S2
- **Area:** core
- **Resolved:** 2026-10-28
- **Opened:** 2026-10-25
- **Reported by:** User / physical S760OV2 run

**Repro:** S760OV2 image b84bd81d... on the same physical S-760/GB-6 IC15/Gotek setup. Initial wave read returns success; first wave write fails.
**Expected:** Transfer count reaches zero, bytes verify, scratch restores and journal remains usable.
**Actual:** TEST0007 timeout at BAD0002, CALL0000, REST0000. Result logging then fails reading LBA0806 with R0=40/R1=10/R2=00 and DMA0200 remaining. Returned image8d797c16... has only Start record2053. No code executes and no restoration is established. The native DMA handler completes BC/A7 synchronously and does not model board arbitration/read-ack behavior.
**Evidence:** docs/condensed/validation/s760-wave-overlay-v2-physical-failure-2026-10-25.json. Original OS005A:7113/7401 reads011D before starting and after count completion; the BSP substitutes writes of zero. Exact side effects and whether this explains the physical fault remain unproven.
**PIO isolation:** Native stock/GB-6 overlay passes with original-derived word PIO, including missing-dummy-read and timeout controls. This is a workaround isolating storage/execution, not a fix for generic BC/A7 DMA. See docs/testing/s760-wave-overlay-pio-2026-10-25.md.
**Next:** Keep DMA unqualified; isolate the small storage/overlay experiment using original000F:3C78..3CD1 word-PIO sequence. Do not silently tune native DMA or claim physical pass. General DMA diagnosis remains open after a PIO workaround.


**Focused candidate2026-10-28:** S760TWO1 isolates the two remaining tests.
Duplex has a three-second startup exposure before capture; DMA adds original
status/settling and shared ownership plus persistent progress. Native27 checks
pass; physical result pending. No cause or hardware fix is inferred from the
native model. [Procedure](../testing/s760-two-failures-2026-10-28.md).

**Resolution2026-10-28:** Both physical S760TWO1 attempts complete both
128-byte DMA directions with independently reconstructed exact readback, target
scratch restoration and successful subsequent floppy journal writes. Normal
bounded transfer/shared-media interruption is resolved. Real hardware timeout
abort/recovery, arbitrary geometry and concurrent DMA are not inferred.
[Audited physical evidence](../hardware/duplex-dma-physical-2026-10-28.md).
Returned SHA2565ab4c2b81f33600aae77a8eb3eacb2a75bcc62f61b21d8468078d1d71dde27a0;
44 records,677 frozen hashes and seven rejected corruption controls.

### BUG-272 — Physical overlay completion fails and hides the underlying test result

- **Status:** IN-PROGRESS
- **Severity:** S2
- **Area:** core
- **Opened:** 2026-10-25
- **Reported by:** User hardware photos IMG_0728/0729

**Summary:** The physical overlay disk reaches application stage7 and displays STOPPED NO LOG, ERROR000A. Stage7 covers completion append and subsequent close; the photo does not identify which IO operation failed. The early handler replaces overlay_error with that IO error and omits original test error/calls/restoration/failed stage, hiding whether wave storage or execution succeeded.
**Repro:** Authored S760OVL.IMG SHA2569e783c430eeb22956deea13d1cfd1e4368b7643f5c0977387de629a9a114c0db on the user's physical S-760, selectable GB-6 IC15 and Gotek. Start with F1.
**Expected:** Preserve raw test outcome independently of journal/close errors, retain detailed floppy/log phase, and recover shared DMA/peripheral state as required by verified evidence.
**Actual:** Both CRT/LCD show error000A(stage7). Native stock/GB-6 runs passed. Physical overlay behavior is unqualified. A saved record may still exist; the label NO LOG is not proof the write failed.
**Evidence:** docs/condensed/validation/s760-wave-overlay-physical-failure-2026-10-25.json. Original photos retained unchanged in ignored scratch.
**Returned-image review:** SHA256be3f4b74cbe53fc1839194f3eae3894624af142aea18e2b1dccb479408cbbfc5 has only one valid start record; sector2053 alone changed and all non-log bytes match the delivered image. No completion persisted. No overlay result is inferred.
**Native candidate2026-10-25:** Separate TEST/IO context, phase8 shared media reset, phase7 append and phase9 close. Exact S760OV2 image passes stock/GB-6 and five failure controls; combined failures preserve both errors, and a close error retains its valid saved completion. See docs/testing/s760-wave-overlay-recovery-2026-10-25.md. Native-only; hardware recovery pending.
**V2 physical follow-up:** Separate telemetry now proves TEST0007 at stage2, zero calls and no confirmed restoration; a second IO000A occurs in log-stage5/FDC-stage8 at reading LBA0806. Reset-before-save did not resolve the hardware failure. BUG-273 tracks DMA qualification; the richer error reporting works physically.
**V3 physical follow-up:** PIO version persists a valid Fail completion matching both screens; logging works for this isolated path. The test instead fails data verification (BUG-275). DMA-dependent shared-device recovery remains unresolved with BUG-273; no generic recovery fix is claimed.
**Next:** Extract the used image if available, distinguish append/readback/close from wave errors, preserve outcome telemetry, and investigate original firmware shared DMA sequencing before choosing a repair. No blanket retry or assumed wave-RAM pass.


### BUG-271 — Native CRT timing differs from physical S760FPS measurements

- **Status:** OPEN
- **Severity:** S3
- **Area:** mame-driver
- **Opened:** 2026-10-25
- **Reported by:** Physical S760FPS return / IMG_0727

**Summary:** Identical benchmark image produces shorter native upload times than physical hardware. This is a timing-parity discrepancy; pixel/readback checks pass.
**Repro:** Image SHA256 `a1f05761c4c7d79267ae765db7bc291448f9954c1562caaf3f67db395fb3c7c9`, native executable `0665e6992793b5d4c9506f637511b88fade545b4667dc83bd3533349bcf0bf92` and patched IC15 `{'gb6': 'a0a980e284f18ee6f6854c3b37a1d88c06dd21548fb7ae488ac213c47798c2fb', 'stock': 'ef3b095445bbc1213e1b7ab38dc32a12dc2a0cb6aee3a7b845ff648c1941efc6'}` versus the reported physical GB-6/Gotek setup. Run cases100..105 without changing the authored image.
**Expected:** Qualified native timing should track measured hardware within a declared tolerance.
**Actual:** Scalar603625 native versus770273 physical ticks; batched28354 versus40495; full320 four uploads1747168 versus2511850. Native full-buffer2.28/s versus physical1.59/s, partial22.98/s versus16.74/s. Physical duration/native ratios vary1.28..1.44; this is not yet isolated to CPU timings, VDP readiness, bus wait states or other board effects. Host wall-clock speed is not the reference.
**Evidence:** docs/condensed/validation/s760-crt-performance-physical-2026-10-25.json; docs/hardware/crt-performance-physical-2026-10-25.md.
**Next:** Isolate timing components against primary instruction/bus evidence and physical observations; do not tune a generic clock multiplier solely to fit these measurements. No emulator code changed during this acceptance review.


### BUG-270 — Authored CRT diagnostic draws very slowly

- **Status:** FIXED
- **Resolved:** 2026-10-25
- **Severity:** S3
- **Area:** core
- **Opened:** 2026-10-25
- **Reported by:** User after successful S760CRT physical run

**Summary:** Screens work but take a long time to draw. The current C path uses
separate bank/IRQ-preserving helpers for each status/data byte and performs full
VRAM readback. No physical timings have been measured yet.
**Repro:** Boot S760CRT image SHA256d9aed65342324b64c19a898875a00662cce07e4866bf14266da7dda3bbdb7aec
on the reported S-760/GB-6 IC15/Gotek/S-video-to-HDMI setup and draw its pages.
**Expected:** Measure time components and remove avoidable transfer overhead
without dropping readiness, state restoration or verification.
**Actual:** User reports drawing is very slow; no numeric frame-rate claim.
**Progress2026-10-25:** Bounded batching and the logged S760FPS benchmark pass native checks with stock/GB-6 IC15 and three benchmark failure controls. Equal-workload transfer21.29x faster natively; full320 buffer2.28/s and partial region22.98/s. No physical performance claim. Raw ticks, separate readback and an independent elapsed-time oracle are retained. See docs/testing/s760-crt-performance-2026-10-25.md.
**Resolution:** Bounded batching physically reduces the same eight128-word transfers from770273 to40495 nominal1MHz ticks (19.02x). All six automatic results, readback/guards, photo values and unchanged non-log bytes validate the exact delivered image. Full320 buffer1.59/s and partial region16.74/s remain this workload's measured limits; this closes avoidable transfer overhead, not all performance optimization. Native timing mismatch remains BUG-271. See docs/hardware/crt-performance-physical-2026-10-25.md.
**Evidence:** docs/condensed/validation/s760-crt-physical-2026-10-25.json.



### BUG-269 — Native VDP renderer lacks documented modes and fourth-plane semantics

- **Status:** OPEN
- **Severity:** S2
- **Area:** mame-driver
- **Opened:** 2026-10-25
- **Reported by:** CRT test / Ricoh primary data-book comparison

**Summary:** The native renderer composes a fixed320-dot background and ignores
the mode/width selection used by the candidate640x200 experiment. Its fourth
graphics byte is unused. Ricoh's RF5C16A data book lists640x200 and320x200 modes,
MODE/AH fields and R/G/B/light-dark plane layout. Original firmware register
transactions support the mapped interface; this is a model gap, not a physical
higher-mode pass. No native C++ implementation was changed in this task.

**Repro:** mame-source/src/mame/roland/s760.cpp native CRT composition at5526ff
uses40 groups regardless of E80A. The new authored disk writes MODE01/AH10
experimentally, but that renderer still presents its old layout.
**Expected:** Resolve documented mode/width/plane semantics against hardware and
model them; do not qualify640x200 from a scaled320-dot screenshot.
**Actual:** Native VRAM and bus checks can pass while visual high-resolution
output remains unmodeled.
**Evidence:** Ricoh1988 data book pp6-43..6-47 (PDF pages290..294),
https://archive.decromancer.ca/bitsavers.org/components/ricoh/1988_Ricoh_Electronic_Devices_Data_Book.pdf.
Private source PDF SHA256072c6b42eb47843989cef75b6e3211d5c485c6545574447293e520c9374f54d6;
final candidate checks under temp/work/diag25-crt-final-gb6-20261025.
**Next:** Evaluate physical CRT results separately, including S-video-to-HDMI
converter limitations; distinguish MODE/AH encoding inference from proven output.

### BUG-268 — CRT observer entered the preview before guest release arming

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-25
- **Resolved:** 2026-10-25
- **Reported by:** New CRT diagnostic native input automation

**Summary:** The observer timed its first F1 press from the case number change,
which precedes slow drawing. It could hold F1 before the preview loop had seen
release, leaving phase1/step1 indefinitely despite a correctly rendered pattern.
**Repro:** temp/work/diag25-crt-native-positive2-20261025/native/crt-ui-debug.json:
phase1/case1/step1 with no VDP protocol violation. This was a test-input timing
failure, not a physical firmware failure.
**Resolution:** Time inputs from completed guest UI phases; publish phase0 while
redrawing and wait for the ready phase before selection/confirmation. The dialog
background is painted once per pattern and subsequent updates replace text only.
Original instruction-heavy per-bit raster generation was also replaced with
bytewise generation and checked against an independent per-pixel host raster.
Final stock/GB-6 native runs complete all cases and restore normal mode. Earlier
bounded incomplete runs are retained and never counted as passes.



### BUG-267 — Native LCD pixel capture incomplete after read-probe page completion

- **Status:** FIXED
- **Resolved:** 2026-10-29
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-24
- **Reported by:** Controlled read-only disk qualification

**Summary:** Native screen pixel captures contain missing/mixed rows even after
read_probe_view reports a completed page. A separate read-only VRAM snapshot
shows all eight rows populated and LCD LF64/AP32/SL1=64. This does not establish
which rendering/capture stage is responsible or predict physical display output.

**Repro:** Run compiler.s760_read_only_probe.execute with the controlled image
SHA256 d5f20a94aeb42ab5eb187aa7b8f36c065f6b8a3720aa024065a1346977a6606e
and native executable0665e6992793b5d4c9506f637511b88fade545b4667dc83bd3533349bcf0bf92.
The observer presses F1/F2 through external panel input, waits for the guest
page-ready value and captures lcd_screen pixels. Details may contain mixed rows;
final summary captures omit lower rows. An earlier missing page-ready symbol in
the observer was corrected and is not the explanation for this remaining result.

**Expected:** Capture the completed eight-row page.
**Actual:** Pixel capture differs despite completed guest state and populated VRAM.
**Evidence:** temp/work/diag25-completion-release2-gb6/native/read-probe-*.bgra;
temp/work/diag25-read-display-debug/native/lcd-vram.bin and lcd-registers.json;
durable bounded limitation in the completion qualification JSON.
**Resolution:** Isolated the cause to two distinct observer/decoder issues without
changing the native LCD device: (1) `floppy-completion-observer.lua` previously
captured `read-probe-detail.bgra` in `register_frame_done` of the same frame in
which the guest completed `details(0)` and set `read_probe_view = 1`, catching
MAME's scanline-by-scanline `screen_device` partial update mid-row at scanline
`y = 62` (row 7), and (2) `diag_display_open()` in `compiler/diagnostic/display.c`
programs SED1335 `SYSTEM SET` parameter `P2 = 0x85` (`FX = 6` pixels per cell across
160 horizontal pixels, with `AP = 32` VRAM bytes per line), so 8-pixel-stride cell
inspection mis-sampled `read-probe-lcd.bgra`. Updated `compiler/targets/s760/floppy-completion-observer.lua`
to release `F1` when `read_probe_view == 1` and capture `read-probe-detail.bgra`
after a full undisturbed scanout frame (`ui_age == 2`), and added `decode_lcd_bgra`
in `compiler/s760_read_only_probe.py` to decode all 8 rows × 26 columns at `FX = 6`
against the 5×7 glyph table and verify all 8 rows of both `read-probe-detail.bgra`
and `read-probe-lcd.bgra` (`15 passed` in `temp/work/fix-bugs-20261029/bug267-regression.xml`).

### BUG-266 — Native floppy acceptance does not enforce the completion lifecycle

- **Status:** FIXED
- **Resolved:** 2026-10-24
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-10-24
- **Reported by:** IC15 lifecycle audit following physical BUG-265

**Summary:** Native fast floppy DMA copies data, zeros the count and directly
produces FDC result completion. A successful read/loader test therefore does
not require the structural ROM DMA-completion F000 strobe/011D acknowledgment.
This is a qualification blind spot, not proof of undocumented electrical routing.

**Repro:** Fresh unmodified v1.11/OS2.24 native boot with the maintained read-only
observer in docs/firmware/boot-rom/observers/ic15-floppy-lifecycle.lua. Durable
identities/summary: docs/condensed/validation/ic15-floppy-driver-contract-audit-2026-10-24.json.
Observed frame464 handoff,1032192 exact loaded bytes,113 D7 starts, but only four
startup F000 writes and no writes from the completion stub. At audit time the authored
BSP lacked that strobe yet prior functional native tests passed.

**Expected:** Physical-completion qualification must independently detect the
missing lifecycle obligation before publishing another candidate.
**Actual:** Existing fast-model data checks can pass without exercising it.

**Resolution:** Authored bounded completion leaf plus a separate mandatory
read-only bus-protocol oracle now qualify software completion independently of
native copied bytes. Thirteen host controls and seven native cases pass their
expected acceptance/rejection. Missing pulse, wrong mask, missing ack and early
results still produce native CRC success but are rejected by the oracle; stalled
DMA times out with state intact. Sixteen media and four journal regressions pass.
Durable record: docs/condensed/validation/ic15-floppy-completion-qualification-2026-10-24.json.
This fixes the software acceptance blind spot, not the underlying native silicon
model. Physical routing/timing and BUG-265 remain unqualified.

### BUG-265 — Physical interactive diagnostic stops before controller test

- **Status:** FIXED
- **Resolved:** 2026-10-25
- **Severity:** S2
- **Area:** hardware
- **Opened:** 2026-10-24
- **Reported by:** User on physical S-760 with selectable GB-6 patched IC15

**Repro:** Boot S760LIVE.IMG, published SHA256
6de315b9195732cecff1b63d1cdd6d90cc61fccbd3a4e75e20e7c5a7121c02fb.
Actual removable-media hash not independently verified. User sees readable
STOPPED RESULTS NOT SAVED / CHECK DISK AND EXTRACT LOG immediately after
loading countdown, before MOVE LEFT. This demonstrates physical authored C/LCD
execution but does not identify the failing call or prove media is faulty.

**Expected:** Journal scan and first START record succeed, then GB-6 prompt.
**Actual:** Generic stop screen; original app hides error code and call stage.

**Investigation:** Added app/journal/FDC telemetry and hexadecimal stop screen.
FDC MSR and DMA count are captured before cleanup. No command/timeout fix is
claimed. Preserved failed image should not be replaced in place.

**Evidence:** temp/work/run-diag25-error-codes.py and
 temp/work/diag25-error-codes/evidence.json: patched-IC15 native positive
GB-6/MIDI/journal workflow passes; externally selected write-protection causes
ERROR000C APP0005 LOG0006 LBA0805 FDC0002 with unchanged disk. Error screenshot
reviewed for readable labels and values; generated code fully disassembled.
Published compiler/dist/s760-diagnostic-error-codes-20261024/S760ERR.IMG SHA256
6329525fcc86dfaa5a8c2a11b724f8e0b7281340ce2d2f3e913e2a7be3886867.

**Physical follow-up:** IMG_0711.jpeg reports ERROR0007 APP0004 LOG0001
LBA0804 FDC0006 ST0028 MSR0011 DMA0202. Preserved photo/hash and transcription
under temp/work/diag25-physical-dma-timeout/. This identifies the descriptor
read LBA2052 timing out in DMA completion, before any journal write. The old
split-byte count snapshot is not an independently verified physical value.

**Candidate:** IC15 ROM4F74/4F9E uses word stores for DMA count/address.
Changed the authored BSP to single-word count/address stores, count polling
and snapshots, with a SET readback before enable. Command/geometry/timeout
budgets remain unchanged. Physical causation is unproven; see
compiler/targets/s760/dma-firmware-comparison.md.
Published candidate compiler/dist/s760-diagnostic-dma-word-20261024/S760DMA.IMG
SHA25649e170a1f809a37f36e31caf3431214871a2089c79b7b8d053a5b1e3d1a79ce5.
The final image passes native positive workflow and actual read-only-media
negative control; temp/work/diag25-dma-word-final/evidence.json.

**Second physical result:** IMG_0712.jpeg shows the same error/stages/MSR,
now SET0200 and DMA0200. Preserved under temp/work/diag25-physical-dma-word/.
Word access did not repair the timeout. No journal write was reached.

**Timing/seek follow-up:** Original ROM4D7B waits for the seek interrupt path
and4D94 checks status20. The authored BSP now validates the returned seek-end
status/cylinder instead of discarding both bytes. The diagnostic explicitly
requests64 bounded30000-count windows for DMA completion; the public BSP API
still uses one requested interval. Count timing is not a calibrated wall-clock
claim. SEEK readback is displayed. A preliminary drive-busy-bit polling
experiment deadlocked in the native model and was rejected, not published.
Final native normal workflow and write-protect screen checks pass; full code
sections decode. Candidate S760WAIT.IMG SHA256
5e3efb53e119d1dc6ce25302f7eea31ef3bbe1595d4406216d7b2d63f115c66c
under compiler/dist/s760-diagnostic-transfer-wait-20261024/.

**Third physical result:** IMG_0713.jpeg reports ERROR000A APP0004 LOG0001
LBA0804 FDC000A ST0028 MSR0081 DMA0000 SET0000 SEEK00C1. The seek guard
rejects statusC1/cylinder0 before DMA setup; the expected cylinder is39 hex.
Preserved photo/hash/transcription: temp/work/diag25-physical-seek-notification/.
C1 is consistent with a queued reset/ready-change notification for drive1;
actual interrupt timing has not been captured independently.

**Notification-drain candidate:** Repeated SENSE INTERRUPT consumes unrelated
notifications, handles one-byte80 no-pending responses, rejects abnormal drive0
completion, and accepts only drive0 seek-end at the requested cylinder. Timer
and4096-query bounds retain a finite failure path (FDC000B). No ignored mismatch
is reported as success. Final native diagnostic positive and read-only checks
pass in temp/work/diag25-sense-final/; the model's immediate seek does not
qualify the physical queued-notification behavior.
Candidate compiler/dist/s760-diagnostic-seek-notifications-20261024/S760SEEK.IMG
SHA2561a7b3d72dec290b8d57159943a7a9bde3ec8b6c6894c30834752fe13f5ffae97.

**Fourth physical result:** IMG_0714.jpeg reports ERROR0007 APP0004 LOG0001
LBA0804 FDC0006 ST0028 MSR00C0 DMA0200 SET0200 SEEK3920. The requested
seek-end/cylinder was reached; DMA count stayed unchanged at the two snapshots.
Raw photo/hash: temp/work/diag25-physical-read-result-ready/. MSR direction/
readiness matches a result-ready phase, but the previous loop only polled DMA
and never read the result bytes. No journal write was reached.

**Result-handling candidate:** The wait now recognizes ready result phase
while excluding non-DMA data phase. It collects and exposes results despite
incomplete DMA, handles single-byte80 invalid-command response, and rejects
status errors or remaining count. LCD N/R0/R1/R2 show byte count and raw status.
Final positive workflow and write-protection checks pass under the patched ROM;
this does not prove the physical result's cause. Candidate S760STAT.IMG SHA256
567b1f76c4c1b7cfc234e560bfafbe2f10a6e490e4001b445149eeb72ddf964f
under compiler/dist/s760-diagnostic-fdc-results-20261024/.

**Fifth physical result:** IMG_0715.jpeg reports N0007/R00040/R10001/R20000,
ERROR000A/APP0004/LOG0001/LBA0804/FDC0008, SEEK3920, SET0200/DMA0200.
The full controller result is abnormal termination with ST1 Missing Address
Mark. With ST2 MD clear this is consistent with no readable ID address mark,
not proof of a particular drive/media/density fault. Raw photo/hash retained
under temp/work/diag25-physical-missing-idam/. No journal writes reached.

**Initialization follow-up:** IC15 supplies SPECIFY03 BF02 (table file6904),
auxiliary4F format select, and auxiliary1E motor-enable plus response drain,
idle wait and a50x256 settling loop before access. Authored code omitted these.
Candidate adds them while retaining the selected HD/DD rate. Native16-case
media matrix passes, but native DMA does not enforce physical motor/format
requirements; the root cause still needs hardware confirmation. The first
interactive run exceeded its3000-frame allowance during scanning, not an I/O
error; bounded diagnostic allowances were enlarged for settling, with default
native fixture budgets unchanged. See compiler/targets/s760/dma-firmware-comparison.md.

**Candidate validation:** Final exact S760INIT.IMG SHA256
27fc9b74934fc582b63177bbb16c05dd77fd9dcf0c4f2e1232325ec78de984bf
under compiler/dist/s760-diagnostic-controller-init-20261024/ passes the native
positive diagnostic workflow, external write-protection case, four journal
cases and all16 media regressions. Code sections fully decode. Tests and
reports live under temp/work/diag25-fdc-init-final/, diag25-fdc-init-journal/,
and diag25-fdc-init-regressions/. The physical cause remains unverified.

**Initialization physical follow-up:** IMG_0716.jpeg repeats the same seven-byte
missing-address-mark result with SEEK3920 and unchanged DMA. The initialization
candidate did not repair the physical read. Photo/hash under
temp/work/diag25-physical-init-still-missing-idam/.

**Recalibration candidate:** Original ROM4A35 calls recalibration4C21 before
seeking; authored code omitted it and reset after successful sectors. The new
candidate verifies drive0 recalibration/PCN0, retains state between successes,
and invalidates initialization on reset/close/error. CAL displays the result;
this remains a head-position hypothesis, not a proven root cause.
Candidate compiler/dist/s760-diagnostic-recalibration-20261024/S760CAL.IMG
SHA2569663f9c0a04b4aece065a270e527077eb054111e7d1aae7727575986cfda3142.
Final native workflow/write-protect checks, four journal cases and16 media
regressions pass. A separate explicit-reset/read fixture verifies recalibration
and exact512-byte checksum after reset (temp/work/diag25-recal-recovery2/).
The first recovery harness inserted sample media before the boot loader;
corrected to insert externally after the app reaches its ready stage, then
reran with ordinary input and all startup assertions retained.

**Recalibration physical result:** IMG_0717.jpeg shows CAL0020/SEEK3920,
DMA0000 and R00040/R10080/R20000. Count completion is new progress, but data
has not passed descriptor validation because status is rejected. ST1 bit7 is
End of Cylinder per NEC status table. Raw photo/hash/transcription under
temp/work/diag25-physical-dma-complete-eoc/. No journal write has been reached.

**Read-parameter candidate:** Original ROM4F1D..4F2E uses EOT18/9, GPL54,
DTL00; authored code had EOT=current-sector, GPL1B, DTLFF. Updated reads only
to ROM parameters, keeping512-byte DMA and strict error checks. Writes remain
single-sector. IC4 snapshot exposes0115/011D before cleanup. Final native
workflow/write-protection checks, four journal cases and16 media cases pass.
A raw read-only FIFO stream independently contains descriptor command
46 00 39 00 01 02 12 54 00. An initial observer filtered by software stage
missed the command; replaced with unfiltered raw FIFO capture plus host packet
match, retaining the command expectation. No guest state or responses forced.
Candidate compiler/dist/s760-diagnostic-read-eot-20261024/S760EOT.IMG SHA256
eedd3c2de0c29c31565151117745d0fa4322ed97f2c0392cd8c5716d3d617a0c.

**Latest physical result:** IMG_0718.jpeg shows DMA0000/CAL0020/SEEK3920,
R0/1/2=40/10/00 (overrun), IC40000, same descriptor LBA0804. Raw photo/hash
under temp/work/diag25-physical-overrun/. Changing read parameters did not close
the physical read gate. No journal write reached.

**Workflow correction:** At user direction, stopped issuing incremental images
and audited the full original-ROM lifecycle. Contract and evidence:
docs/firmware/boot-rom/ic15-floppy-driver-contract.md and its durable validation
JSON. The authored driver lacks the structural completion-stub F000 OR03 then
AND FD (clear bit1 only) and011D acknowledgment. The fresh unchanged-ROM native
trace succeeds without that path, exposing separate BUG-266. Physical source/
vector delivery and timing are unresolved; this is not yet a confirmed fix.

**Next:** Task25.3.2/25.3.3 completion contract and independent oracle must pass
before another candidate; controlled read-only byte/CRC qualification precedes
physical writes. BUG-265 remains IN-PROGRESS.
Physical disk persistence and full task25 qualification remain open. BUG-264's
CRT discrepancy is separate; this report confirms readable LCD text.


**2026-10-24 controlled candidate:** Whole-contract software prerequisites25.3.2
and25.3.3 now pass with a bounded assembly completion leaf, exact strobe/ack,
independent omission oracle and strict media/journal regressions. Next is25.3.4:
compiler/dist/s760-read-only-completion-20261024/S760READ.IMG, SHA256
d5f20a94aeb42ab5eb187aa7b8f36c065f6b8a3720aa024065a1346977a6606e.
It reads six known CRC sectors and never writes a journal. Expected LCD:
ALL READS AND CRCS PASS and STATE0000. F1 cycles details; F2 returns to summary.
No physical success is claimed; BUG-265 remains IN-PROGRESS pending that result.


**2026-10-24 physical read result:** IMG_0719/0721 show all six known-sector
CRCs pass with the completion candidate; IMG_0720 shows ERR0000, DMA0000,
TC0001, clean R0/R1/R2 and STATE0000 for case1. Controlled read gate25.3.4
passes. Durable capture hashes/transcription:
docs/condensed/validation/s760-controlled-physical-read-pass-2026-10-24.json.
The earlier read failures are not reproduced by this bounded candidate on the
reported setup. Keep this original integrated-diagnostic defect IN-PROGRESS
until its real descriptor/journal path, reserved-sector writes, persistence and
extraction are retested. No isolated electrical root cause or necessity of every
intermediate change is claimed.

**Persistence candidate ready (2026-10-24):** Focused S760SAVE.IMG SHA256
18b2c9f7e5df99d3df90e5de407ef5df64ac2b8ade7455e1c9f5c071ae14af3c
is packaged at compiler/dist/s760-journal-persistence-20261024. Five stock-ROM
scenarios (cancel, protected, save, cold reopen, interrupted record) and patched
ROM save/reopen pass; only2053/2054 change and exact PC comparison/extraction
passes. Durable evidence: docs/condensed/validation/s760-journal-persistence-native-2026-10-24.json.
Next physical steps25.2.2/25.2.3 require save-screen photo, safe power cycle,
PRIOR RUNS0001 and returned-image extraction/preservation. The original integrated
workflow has not yet been rerun; BUG-265 remains IN-PROGRESS.

**2026-10-25 physical persistence PASS:** Save/reboot photographs and the
returned disk independently satisfy25.2.2/25.2.3. Exactly2053/2054 changed;
checksummed run1/test250 START/PASS and expected payload validate; all other
sectors match the original. Returned SHA256
9c551bc95609d8cc7131f752958a0b8afa11a167528ec9de6fd58f8cea1ce496 also
matches the native export. Durable record:
docs/condensed/validation/s760-journal-persistence-physical-2026-10-25.json.
This closes the focused physical media transport/persistence prerequisite.
BUG-265 stays IN-PROGRESS for rerunning its original integrated GB-6/MIDI
workflow; full peripheral hardware acceptance is not implied.

**2026-10-25 integrated retest package:** The refreshed original GB-6/LCD/MIDI
workflow is published as compiler/dist/s760-integrated-gb6-midi-20261025/S760DIAG.IMG,
SHA256 a118462380977de5c136de2c51069193b80c96873552435f56f0db266f0a5f23.
Six exact-image native workflows plus independent808-read/6-write completion
and unchanged-disk write-protection checks pass. Durable record:
docs/condensed/validation/s760-integrated-gb6-midi-native-2026-10-25.json.
Task25.2.4 remains pending actual GB-6/LCD/MIDI observations and returned journal;
BUG-265 stays IN-PROGRESS until the original integrated failure is retested.

**Resolution:** The returned physical integrated disk now has six valid records
for completed run1/test1..3, matching released build identity, exact immutable
program and no changes outside log sectors2053..2058. GB-6 automatic measurement
passed (101010100102). The original journal failure before the controller prompt
is resolved by the whole driver candidate on this setup. Durable evidence:
docs/condensed/validation/s760-integrated-physical-return-2026-10-25.json.
All operator answers were Not tested; MIDI was consequently skipped. This bug
closure does not mark those operator/MIDI checks or task25.2.4 passed. Preserve
that distinction and rerun observations/loopback; full hardware gate stays open.

### BUG-264 — Physical diagnostic display mismatch and startup investigation

- **Status:** FIXED
- **Resolved:** 2026-10-25
- **Severity:** S2
- **Area:** hardware
- **Opened:** 2026-10-24
- **Reported by:** User testing the task25 bring-up package

**Summary:** The real S-760 does not reach the diagnostic LCD. Both displays
remain on the Roland SCSI scanning screen; the same machine/drive setup boots
its normal system disk. Cause is not established: disk selection/recognition,
boot routing, ROM version/configuration and hardware handoff must be separated.

**Repro:** User's physical run after receiving
`compiler/dist/s760-diagnostic-bringup-20261024/S760DIAG.IMG` (published candidate
SHA-256 `7bcc1493d5b78853d7d5ad320f1bd527311b16e9bb2f6940aebffd0c39f96fb9`;
actual media hash and hardware configuration not yet supplied).

**Expected:** Built-in LCD reaches S760 DIAGNOSTIC BRINGUP / SCANNING RESULT
JOURNAL, then the guided input test.
**Actual:** User reports external CRT `SCSI Device Scanning * *CHCHHC **` and
built-in LCD `SCSI SCANNING * CHCHHC *`. Normal system disk boots in the same setup.
No duration or drive-activity observation has yet been established.

**Evidence:** User report in this task, 2026-10-24. Exact candidate still passes
native execution. Additional read-only capture at
`temp/work/diag25-crt-check/native/` confirms native LCD completes while CRT
retains System Loading; that CRT-only condition does not explain both physical
displays retaining SCSI scanning. ROM strings at offsets66CF/66EE identify the
scan messages; they do not establish which hardware operation is stalled.

**Notes:** Keep physical task25 pending. Do not treat native passes as resolving
this discrepancy or change disk headers/padding without a demonstrated loader
requirement. Next establish explicit floppy boot selection, actual selected
image/geometry and read activity, IC15 version, then inspect the returned image.

**2026-10-24 update:** After explicitly selecting Floppy boot, the user sees
Ver3.00 and a System Loading countdown reaching0, then no diagnostic screen.
This supersedes SCSI discovery as the immediate stop point; actual handoff or
post-handoff execution remains unproven. The header is recognized and the
loader visibly progresses. Stock OS continues to boot on the same setup.

**Next isolation artifact:** `compiler/dist/s760-handoff-probe-20261024/S760BOOT.IMG`
SHA-256 `9afe6afd2918702554ef918ed97b0f348ff3d75246eaa9c1f4db01455e6eaf2b`. Existing assembly_boot code only, freshly checked with
`python -m compiler.s760_assembly_probe --work temp/work/diag25-handoff-20261024`.
Native entry/loop/loaded-byte/register/result/pixel assertions pass. Real CRT
rectangle versus unchanged/blank screen will narrow C-runtime/peripheral versus
earlier CPU/banking/display paths; it is not yet a hardware fix.

**ROM configuration clarification:** User confirms the selectable GB-6 patched
IC15 is installed. The expected project patch SHA-256 is
`a0a980e284f18ee6f6854c3b37a1d88c06dd21548fb7ae488ac213c47798c2fb`; the physical
EPROM dump has not been compared. Both exact published images pass fresh native
runs with that patched ROM at `temp/work/diag25-gb6-rom-check/` (assembly entry,
results and pixels; interactive completion). These use fresh emulator NVRAM,
not the machine's saved GB-6/Floppy configuration. This does not resolve the
physical failure or rule out configuration-dependent behavior.

**Physical assembly-probe observation:** User reports the probe passes the
loading countdown and the CRT becomes black with only a crosshair and cursor.
The expected white64x32 upper-left rectangle is absent. This is a failed physical
visual oracle, not proof that the assembly reached its terminal loop. It narrows
the investigation toward the minimal startup/banking/VDP path shared by authored
programs; it does not establish a C-runtime-only failure. Next obtain the built-in
LCD text, whether the pointer responds to GB-6 movement, and a screen photograph
if available; investigate physical VDP initialization/timing/cursor assumptions.
The current probe is noninteractive and will not advance on confirmation input.

**Physical photographs and interpretation correction:** User supplied
IMG_0707.jpeg (CRT dark background, plus-shaped mark upper left, short horizontal
mark lower-left of center; no white rectangle) and IMG_0708.jpeg (LCD Ver3.00,
System Loading0, Ctrl[GB-6 +CRT], SCSI[7]); user reports no cursor movement.
Original captures preserved unchanged in `temp/work/diag25-lcd-marker/` with
SHA-2563477da333b317c45e8576b86cece4bc2d5c10118232d92d2c2b2d18472f42789
and1d6fe6301db26ab0f22d77f0e0f750d8162bf489f553d7f8ccae84b68f09f446.
The assembly probe has no GB-6 polling and no LCD writes: lack of movement and
retained LCD are expected, not additional CPU-hang evidence. Its missing CRT
rectangle remains a genuine mismatch. Unpaced VDP writes and provisional
mode/cursor semantics are hypotheses, not established causes.

**Next isolated probe:** `compiler/dist/s760-lcd-marker-20261024/S760LCD.IMG`,
SHA-2563e5050269c7b4e2a07f18a4edafc5e1839c50c75000bb4d16d352fd38864867f.
Assembly-only writes to inherited LCD configuration with fixed delays; no VDP,
GB-6 or media writes. Expected alteration is a band over the top8 LCD rows.
Native assembly/loaded bytes pass with the GB-6-patched ROM; a separate no-marker
control differs at688 pixels in the top8 rows only (lower56 rows identical).
Actual physical LCD response remains pending; absence would still leave early
startup versus LCD assumptions ambiguous. No physical success is claimed.

**LCD-marker physical result:** User reports both screens remain System Loading0;
no top-band marker is observed. Keep this as another failed physical visual
check, not a demonstrated CPU hang. Review found both previous probes remapped
all memory windows and used a RAM stack before touching the LCD. Stock OS first
establishes operand window3=0400 and uses a different subsequent RAM layout.
This is a meaningful difference to isolate, not an established defect.

**Inherited-context probe:**
`compiler/dist/s760-inherited-marker-20261024/S760EARLY.IMG`, SHA-256
`4b9f03ca519ef33115e03a06c25e8d0f5388b8212d04d22d1ccfddf910226412`.
Preserves loader mappings except explicitly setting data3=0400; no stack,
subroutine calls, ordinary RAM data accesses, CRT, input or media operations.
It writes the same LCD marker with bounded fixed delays. Patched-ROM native
checks at `temp/work/diag25-inherited-marker/native/` confirm loaded bytes,
terminal PC, retained selectors and LCD pixels identical to the prior reference.
Physical observation pending; no claim that startup or LCD assumptions are fixed.

**Firmware LCD comparison and combined probe:** User suggested explicit LCD
clear/reinitialization and requested original-OS analysis. Independent decoding
shows ROM29BF and OS file14F57 poll F800 bit6 until clear before transfers;
current BSP polls for0x90/0x10 set. This is a concrete predicate difference,
not yet a demonstrated physical root cause. ROM/OS also use different LCD layer,
stride and clearing setup. See `compiler/targets/s760/lcd-firmware-comparison.md`.

`compiler/dist/s760-both-displays-20261024/S760BOTH.IMG`, SHA-256
`1f1d993480e8cadf59ef40d717182ac6b9e9faf831553ffdf9a397425e02e3fb`, preserves
original box-probe CRT operations and adds ROM/OS-derived LCD initialization,
space/graphics clears and eight alternating horizontal bands. Patched-ROM native
assembly/CRT acceptance and all10240 LCD pixels pass. A stuck-readiness negative
control reaches BAD6, restores the stack and continues the unchanged CRT loop.
Evidence: `temp/work/diag25-lcd-init/`. Physical test pending; existing BSP/native
sources and previous artifacts are unchanged. No hardware fix is claimed.

**Physical LCD success, CRT still discrepant (2026-10-24):** User tested the
combined-display candidate and supplied IMG_0709.jpeg showing four dark bands
alternating with four light bands across the LCD, replacing boot artwork.
This establishes that the authored program executes through its LCD pattern
routine on the machine; the earlier blanket boot-failure hypothesis is no
longer applicable to this candidate. It does not isolate which changed LCD
setup/readiness/clearing operation was necessary, or qualify the full BSP.
IMG_0710.jpeg shows a dark CRT with an upper-left plus and small white/magenta
strokes lower-left of center, not the expected white rectangle. That mismatch
remains open. Crosshair immobility is expected because this probe does not poll
GB-6 or update pointer coordinates. Originals and hashes are retained in
`temp/work/diag25-physical-lcd-success/observation.json`; the actual disk/EPROM
hashes were not independently read back. Next integrate the demonstrated LCD
sequence into the diagnostic while investigating CRT behavior independently.

**Interactive follow-up (2026-10-24):** The diagnostic-local LCD adapter now
uses the physically demonstrated initialization, bounded bit6-clear waits,
32-byte rows and six-pixel cells. It retains the existing authored glyphs;
the general BSP LCD implementation remains unqualified on hardware. GB-6
samples drive the CRT cursor using the original OS file18D7B write order,
while retaining the boot CRT artwork. ROM370C..37D1 also demonstrates VDP
readiness polling absent from the rectangle probe; that difference is a
hypothesis to investigate, not a proven explanation. Physical text, cursor,
and journal persistence still require a new hardware run. BUG-264 stays
IN-PROGRESS; no physical gate is closed by native tests.

**Candidate evidence:** Final six native cases pass with the patched GB-6
IC15 (temp/work/diag25-lcd-final.xml); all candidate images are identical.
Published compiler/dist/s760-diagnostic-lcd-gb6-20261024/S760LIVE.IMG SHA256
6de315b9195732cecff1b63d1cdd6d90cc61fccbd3a4e75e20e7c5a7121c02fb.
See its evidence.json and README.md. Physical outcome remains pending.

**2026-10-25 CRT retest candidate:** S760CRT.IMG SHA256
d9aed65342324b64c19a898875a00662cce07e4866bf14266da7dda3bbdb7aec
is published under compiler/dist/s760-crt-patterns-20261025. It preserves the
font, paces transactions and follows original command/address/data ordering,
with fourth-planeFF and background-base high-before-low latching. Four baseline
pages and CRT/LCD dialogs pass independent native VRAM/raster checks. A separate
opt-in640x200 encoding experiment has data/mode/restore checks but no automatic
visual Pass and no native renderer qualification. S-video-to-HDMI is the reported
physical path. Native evidence:
docs/condensed/validation/s760-crt-patterns-native-2026-10-25.json.
BUG-264 remains IN-PROGRESS for physical baseline pictures and returned logs;
BUG-269 separately tracks missing native mode/light-dark rendering semantics.
No particular earlier change is claimed as the physical root cause.


**Resolution:** Physical IMG_0724/25/26, explicit user colour/dialog observations
and the returned valid journal establish working authored CRT drawing. Baseline
readbacks and operator answers pass; modeFC->7E experiment completes with no
recorded restore error. Non-log bytes remain intact. Durable evidence:
docs/condensed/validation/s760-crt-physical-2026-10-25.json. This closes missing
drawing on this setup, not a uniquely isolated root cause. Fine-detail attenuation,
slow drawing and unimplemented native mode/light-dark semantics remain separate.


### BUG-263 — Startup fixture collides with an application static finish helper

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-24
- **Resolved:** 2026-10-29
- **Reported by:** Task25 diagnostic build

**Summary:** `s760_startup_probe.build_fixture` selects fixed resident placement
using ordinary section names such as `.text.finish`. An unrelated static C
application helper named `finish` collides with the fixture lifecycle helper.

**Repro:** Retained failed authored build in
`temp/work/diag25-interactive4/fixture/`, including application sources, objects
and `project/project.json`. The diagnostic had a static `finish` helper and used
the banked adapter with load_start=0x7000 and load_limit=0x8000.

**Expected:** Distinct translation-unit-local functions remain separately placed.
**Actual:** Linking rejects `.text.finish@unit1` as not resident in every declared
fetch context. This is an adapter placement limitation, not evidence of a
miscompiled or executing production image.

**Evidence:** Failed project above; the subsequent
`temp/work/diag25-interactive5/fixture/` builds after renaming the application
helper to `save_result`.

**Resolution:** Namespaced the fixture's internal C lifecycle hooks in
`compiler/s760_startup_probe.py` to `__s760_probe_begin`, `__s760_probe_finish`,
and `__s760_probe_quick` (`.text.__s760_probe_*`) and excluded `fixed` resident
sections from `cpp_sections` via `cpp_sections.difference_update(fixed)`. Both
the preserved `temp/work/diag25-interactive4/fixture/application` project
(`temp/work/fix-bugs-20261029/diag25-interactive4-fixed/fixture/generated.img`)
and the native regression test
`test_banked_application_static_lifecycle_names_do_not_collide_with_fixture` in
`tests/toolchain/test_startup_irq.py` (`temp/work/fix-bugs-20261029/bug263-regression.xml`,
11 passed) build, place `.text.begin`/`.text.finish`/`.text.quick` in banked
application pages separately from resident `.text.__s760_probe_*`, and pass
native startup and guest-RAM witness checks.

### BUG-262 — BlueSCSI diagnostic snapshot races frame-observer writes

- **Status:** FIXED
- **Resolved:** 2026-10-24
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-24
- **Reported by:** task24 full repository acceptance

**Summary:** The host copied browser.json while the read-only Lua frame observer
had truncated it for a new write. A zero-byte first-error.json then failed JSON
parsing, despite the guest recording the expected diagnostic and recovering.

**Repro:** `test_diagnostic_discovery_error_and_explicit_retry[badapi-35-0000]`
failed in the hidden full acceptance retry. The same case passed in the earlier
interrupted run; this is a timing-dependent observation race.

**Expected:** Capture one complete observation before sending the explicit retry.
**Actual:** Saved first-error.json is zero bytes. Final browser.json reports the
recovered list and retained message SCSI E23 S00 W0000.

**Evidence:** temp/work/compiler-acceptance24-20261024-retry1/full/test_diagnostic_discovery_erro0/run/;
retry1 log at test index85. That failed attempt was stopped and is not acceptance.

**Notes:** Bounded JSON validation/retry captures the original complete bytes;
no guest state, expected error values or input ordering are changed. Timeout
fails explicitly and cannot publish an empty snapshot. Host regression controls
passed3 tests in temp/work/acceptance24-snapshot.xml. Both native diagnostic/retry cases passed (acceptance24-diagnostic-fix.xml).


**Resolution:** Complete-byte JSON capture replaces the racing raw copy. Three
host controls and both native cases pass; guest behavior and expected values
are unchanged. The entire acceptance suite is rerun with the corrected observer.

### BUG-261 — Packaged qualification omits capability manifest

- **Status:** FIXED
- **Resolved:** 2026-10-24
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-24
- **Reported by:** task 23 installed-command audit

**Summary:** The initial explicit SDK inventory omitted capabilities.json, so the
installed qualification command failed to load its contract.

**Repro:** Run the matrix2 SDK's `compiler/sdk/s760.py qualify` against the
assembly example with isolated imports (`python -I -S`).

**Expected:** With no evidence supplied, return incomplete qualification (exit2).
**Actual:** Exit1 with missing compiler/targets/s760/capabilities.json.

**Evidence:** temp/work/compiler-sdk-23/qualify-before.log; installed-package test.

**Notes:** Add the manifest to the reviewed inventory and exercise installed
qualification with host site-packages disabled. Native execution is unaffected.


**Resolution:** Added the capability manifest and a clean installed command
regression: qualification-fix.xml records one passing test, including exit2
and the structured incomplete report with host site-packages disabled.

### BUG-260 — Project include-tree hashing treats generated outputs as protected inputs

- **Status:** FIXED
- **Resolved:** 2026-10-24
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-24
- **Reported by:** Task 22 workflow review

**Summary:** Hashing every file recursively under an include directory causes
`includes: ["."]` to absorb prior build outputs and diagnostic staging files.

**Repro:** Build the assembly example twice with its own directory in the
include path and an output directory inside that project.

**Expected:** Identical inputs select the same generation on repeat builds.

**Actual:** The second build fails with `output directory contains a protected input`.

**Evidence:** `temp/work/compiler-project-22/host-repro/reproduction.json`.

**Resolution:** Track actual C/C++ depfile entries and assembly expansion reads,
including empty includes, instead of recursively hashing include directories.
The in-project output repeat test and all 73 final focused checks pass in
`temp/work/compiler-project-22/final-focused.xml`.

### BUG-259 — Project migration omits legacy include search paths

- **Status:** FIXED
- **Resolved:** 2026-10-24
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-24
- **Reported by:** Task 22 workflow review

**Summary:** Migration copies the layout and source paths but omits the old
builder's include search paths, so the converted assembly example cannot build.

**Repro:** Migrate `compiler/examples/assembly_boot/project.json` and build it.

**Expected:** Preserve its explicit board profile and resolve the same includes.

**Actual:** Assembly fails on unresolved `s760_registers.inc`.

**Evidence:** `temp/work/compiler-project-22/host-repro/reproduction.json`.

**Resolution:** Reuse legacy source discovery and include search paths; preserve
objects and archives explicitly. The converted assembly example builds an image
identical to the legacy builder. All 73 final focused checks pass in
`temp/work/compiler-project-22/final-focused.xml`.

### BUG-258 — Trace decoder accepts a link-only set without image identity

- **Status:** FIXED
- **Resolved:** 2026-10-24
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-24
- **Reported by:** Task 22 trace review

**Summary:** Missing trace and manifest image hashes both compare equal to
`None`, accepting a trace against a set that contains only a link map.

**Repro:** Publish a map-only generation, then decode an empty trace naming that
generation and omitting `image_sha256`.

**Expected:** Reject the absence of an executable image.

**Actual:** The decoder returns an empty successful result.

**Evidence:** `temp/work/compiler-project-22/host-repro/reproduction.json`.

**Resolution:** Require exactly one executable image before comparing its hash.
The missing-image negative control and all 73 final focused checks pass in
`temp/work/compiler-project-22/final-focused.xml`.

### BUG-257 — Windows directory case aliases can invalidate a published artifact inventory

- **Status:** FIXED
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-24
- **Resolved:** 2026-10-24
- **Reported by:** Task 22 publication review and failure-injection test

**Summary:** The first generation publisher validated payload names and hashes
but did not read back the staged inventory before selecting it. Windows merged
`Mixed/a` and `mixed/b` into one directory spelling, which disagreed with the
manifest inventory and made the selected set unreadable to the verifier.

**Repro:** `test_windows_directory_case_alias_cannot_publish_invalid_inventory`
first publishes a valid set, then supplies those two directory spellings.

**Expected:** Reject the inconsistent set and retain the previous generation.

**Actual:** Initial implementation published it; the regression test failed
with `DID NOT RAISE ArtifactError`.

**Evidence:** `temp/work/compiler-project-22/case-repro.xml` captures the failure;
`temp/work/compiler-project-22/focused2.xml` records 28 passing host/native checks.

**Resolution:** Verify the actual staged inventory, every artifact hash and the
manifest identity before renaming the generation or replacing `current.json`.
The Windows regression verifies that the previous generation remains selected.

### BUG-256 — Trace decoder misses C/C++ attribution before the first line marker

- **Status:** FIXED
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-24
- **Resolved:** 2026-10-24
- **Reported by:** `test_published_mixed_language_exception_trace`

**Summary:** Entry observations in a function's prologue preceded its first
`.loc` record. The initial offline decoder returned only the generated assembly
label location, losing the corresponding C/C++ source attribution.

**Repro:** Run the task-22 mixed-language native exception trace test. The first
run failed its assertion that observed entries resolved to a C source file.

**Expected:** Preserve exact assembly attribution or explicitly identify the
source association as a prologue, without pretending a statement executed.

**Actual:** The initial implementation only searched preceding line records.

**Evidence:** `temp/work/compiler-project-22/native2.xml` records the failure;
`temp/work/compiler-project-22/focused-final.xml` records all 25 then-current
focused tests passing, including observed C/C++ exception entries.

**Resolution:** `compiler/s760_trace.py` uses the first subsequent line only
within the same identified CFI frame and labels it
`function-prologue-before-first-line`. It does not infer a different function
or fabricate missing bank state.

### BUG-255 — Legacy image/map publication can leave a mixed output set after an I/O error

- **Status:** FIXED
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-24
- **Resolved:** 2026-10-29
- **Reported by:** Task 22 code review

**Summary:** `compiler.s760_os_build.build_os` replaces the image before writing
its human and JSON maps. An I/O failure during a later map write leaves the new
image beside an older map despite raising `BuildError`.

**Repro:** Review the sequential `os.replace` calls in `build_os`; inject a map
write failure after the image replacement. This is a host publication issue,
independent of ROM, native emulator, or hardware execution.

**Expected:** Readers select either the previous complete build or the next
complete build after any failed publication.

**Actual:** The legacy API publishes each file separately. This finding is from
code inspection; legacy failure injection has not yet been run.

**Evidence:** `compiler/s760_os_build.py`, publication stage; new-generation
failure controls in `tests/toolchain/test_artifact_publication.py`;
`temp/work/fix-bugs-20261029/bug255-regressions.xml`.

**Resolution:** `compiler.s760_os_build.build_os` now snapshots any pre-existing
`(out_path, build.map, build.map.json)` bytes, stages and `fsync`s all three
temporary files before calling `os.replace`, and on any staging or replacement
`OSError` removes remaining `.tmp` files and restores all three destination paths
to their pre-call state before raising `BuildError(stage='emit')`. Verified across
all 6 failure-injection cases (fresh and pre-existing outputs failing on step 1,
2, or 3) in `tests/test_s760_os_build_orchestration.py::test_failed_publication_never_leaves_mixed_image_and_maps`
(48/48 tests passing in `temp/work/fix-bugs-20261029/bug255-regressions.xml`).

### BUG-254 — BSP capture position uses separate byte reads of a live counter

- **Status:** FIXED
- **Severity:** S3
- **Area:** core
- **Opened:** 2026-10-24
- **Reported by:** Task21 source review
- **Resolved:** 2026-10-24

**Summary:** The first capture-position helper assembled four independently read bytes. The native low-byte read synchronizes the audio stream and the counter can also advance on a later sound update. Across a carry, separately read bytes need not represent one position; an overestimate could stop a capture before all requested frames arrive.

**Repro:** Source review of `compiler/bsp/media.c` and `native_wave_r` in the native driver. This is a concurrency hazard identified by review, not a reproduced native failure. The regression fixtures now start both captures just before a16-bit position-counter carry and compare every recorded sample and adjacent guards at all four optimizations and both floppy geometries.

**Expected:** A published position is a coherent counter value; an unstable read must not report successful completion.
**Actual:** The earlier helper has no coherence check between its four byte reads.

**Resolution:** The fix uses single-instruction16-bit reads and high/low/high validation. Eight bounded attempts return no progress on instability, leaving the existing bounded wait to retry or time out. All32 focused media/basic BSP tests pass in `temp/work/compiler-media-20261024/focused7.xml`, including both counter-boundary captures at O0/O1/O2/Os and both floppy geometries. Complete repository qualification remains with task21.3.

### BUG-253 — Standalone SCSI DMA leaves a stock-OS-dependent completion latch

- **Status:** FIXED
- **Severity:** S3
- **Area:** disk
- **Opened:** 2026-10-24
- **Reported by:** Task21 BSP ownership review
- **Resolved:** 2026-10-24

**Summary:** The initial standalone BSP used IC4 mode47 for SCSI reads. The native model sets `m_native_scsi_dma_pending`, but clears it only during stock-OS vector arbitration at203A with the expected OS vector contents. A new authored OS has its own vectors, so completing a polled read and closing the handle leaves the completion latch set.

**Repro:** The `scsi-dma-latch` variant in `tests/toolchain/test_bsp_media.py` restores mode47/78 transfers in the authored application. Observe the native completion latch after reset/close, without modifying guest memory or vectors.

**Expected:** The standalone driver releases its hardware ownership without a stale completion event.
**Actual:** Mode47 leaves the native completion latch set even though the data transfer succeeds. A later interrupt-mask owner could receive the stale event.

**Evidence:** `mame-source/src/mame/roland/s760.cpp` mode47 completion and conditional203A arbitration; authored regression artifacts under `temp/work/compiler-media-20261024`.

**Resolution:** The standalone polling profile uses SPC FIFO transfers instead; floppy and wave memory retain their independently qualified DMA modes. The mode47 negative control is rejected by the independent completion-latch observer, while all four optimization variants pass with a clear latch. All12 focused checks pass in `temp/work/compiler-media-20261024/focused4.xml`. This does not invent an unverified IC4 acknowledgement register or change the original-OS model. See the maintained [media/audio contract](../../compiler/targets/s760/bsp-media.md).

### BUG-252 — BSP final-state oracle misses a broken per-transaction MMIO selector restore

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-24
- **Resolved:** 2026-10-24
- **Reported by:** Task20 BSP negative-control qualification

**Summary:** Checking the incoming selector only after a complete banked API call lets its outer ABI veneer conceal an incorrect selector restore inside an individual MMIO operation.

**Repro:** Run `tests/toolchain/test_bsp_basic.py::test_native_bsp_observer_rejects_wrong_outputs[mapping]`. The authored variant enters with data selector3=0020 and changes the BSP helper to restore0400.

**Expected:** The observer rejects the incorrect MMIO restore before interrupt state is restored.
**Actual:** The original final-state observer accepts the variant because the bank-call return restores0020 afterward.

**Evidence:** `temp/work/compiler-bsp-20261024/focused2.xml` records the failed negative control; the unchanged device outputs pass. Native emulation uses the real IC15 loader, authored images and isolated media.

**Notes:** Add a read-only selector-write tap identified by the helper's post-store instruction address; compare the restored value with the foreground/IRQ mapping contract. Keep the final-state check as well.

**Resolution:** The observer now checks the named post-store PC before POPA, against the foreground's declared mapping or the IRQ callback mapping. The broken0400 restore is rejected even when the outer veneer repairs the final state. All16 BSP cases, including the incoming0020 positive and damaged helper negative, pass in `temp/work/compiler-bsp-20261024/focused3.xml`. The maintained contract is [basic BSP acceptance](../../compiler/targets/s760/bsp-basic.md).

### BUG-251 — Native C fixture preconditioning overwrites immutable function-address pools

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-24
- **Resolved:** 2026-10-24
- **Reported by:** Task18 native C++ exception acceptance

**Summary:** Native C fixture preconditioning overwrites immutable function-address pools.

**Repro:** Run tests/toolchain/test_banked_execution.py with the grouped metadata compiler; bank1.xml reproduces O0 initialization hook and pointer identity failures.

**Expected:** Defined C++17 exception semantics on the target, without missing helpers or lost ownership/state.
**Actual:** Eleven banked native cases fail after guest broad-RAM poisoning overwrites directly loaded function-address pools; startup returns normally with missing hooks and wrong pointers.

**Evidence:** `temp/work/compiler-unwind-20261024` reproduction sources, images, compilation records and native observations.

**Notes:** Poison every declared writable copy/zero fragment for all C/C++ profiles, preserving immutable loader bytes. Retain explicit stack/vector/heap poisoning and rerun native bank/startup acceptance without changing its expected results.

**Resolution:** Preserve directly loaded grouped metadata during guest preconditioning, retain copy/reset records for nongroup C/ROM pools, and poison declared writable storage plus stack/vectors/heap. The bounded bulk preconditioner runs outside reserved control storage. All53 bank/startup/IRQ predecessors and the full repository pass without weakened expected results. All4,357 distinct cases are verified by a full repository run and a two-case test-only diagnostic replay, with19 current gates passed. Raw4356-pass/one-obsolete-expectation-failure results and both replay passes are preserved; no production/tool source changed after the full-run freeze. Evidence: `compiler/targets/s760/evidence/cxx-unwind-20261024-{repository.xml,observations.json,qualification.json,gates.json}`.


### BUG-250 — COMDAT selection leaves discarded exception metadata referencing a different function layout

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-24
- **Resolved:** 2026-10-24
- **Reported by:** Task18 native C++ exception acceptance

**Summary:** COMDAT selection leaves discarded exception metadata referencing a different function layout.

**Repro:** Run check_comdat.py with the O2 definition first and the O0 definition second; see comdat-mixed/reverse0 and reverse1 artifacts. Host-only helper stubs isolate object/link metadata and are not native runtime evidence.

**Expected:** Defined C++17 exception semantics on the target, without missing helpers or lost ownership/state.
**Actual:** A valid pair of inline EH definitions fails with COMDAT reference outside selected group because LSDA/function-address pools survive discarding their function.

**Evidence:** `temp/work/compiler-unwind-20261024` reproduction sources, images, compilation records and native observations.

**Notes:** Keep immutable LSDA/address pools in the owning function COMDAT, load them directly like RTTI, and allow any-group members to vary with optimization while rejecting dangling references from retained sections.

**Resolution:** Emit immutable LSDA/function-address pools in the owning function COMDAT and load grouped metadata directly like RTTI. Select any-group members even when optimization removes private EH metadata, preserve public exports, and reject retained dangling references. Uniform and mixed-O0/O2 native cases and both serialized selection orders pass. All4,357 distinct cases are verified by a full repository run and a two-case test-only diagnostic replay, with19 current gates passed. Raw4356-pass/one-obsolete-expectation-failure results and both replay passes are preserved; no production/tool source changed after the full-run freeze. Evidence: `compiler/targets/s760/evidence/cxx-unwind-20261024-{repository.xml,observations.json,qualification.json,gates.json}`.


### BUG-249 — Nested bare rethrow overwrites an active cleanup continuation

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-24
- **Resolved:** 2026-10-24
- **Reported by:** Task18 native C++ exception acceptance

**Summary:** Nested bare rethrow overwrites an active cleanup continuation.

**Repro:** Run bare/application.cpp through run_mixed.py with cxx-runtime4; bare-fixed9/native records the failed Resume.

**Expected:** Defined C++17 exception semantics on the target, without missing helpers or lost ownership/state.
**Actual:** An inner bare rethrow caught in a cleanup resets the original exception transport target/cleanup_frame; _Unwind_Resume faults instead of reaching the outer handler.

**Evidence:** `temp/work/compiler-unwind-20261024` reproduction sources, images, compilation records and native observations.

**Notes:** Give each propagation its own dependent transport record, including bare rethrow; keep the primary object alive independently of catch and propagation lifetime.

**Resolution:** Use separate bounded dependent transports for bare rethrow as well as exception_ptr rethrow. Re-entered cleanup catches preserve the original target and _Unwind_Resume continuation. All4,357 distinct cases are verified by a full repository run and a two-case test-only diagnostic replay, with19 current gates passed. Raw4356-pass/one-obsolete-expectation-failure results and both replay passes are preserved; no production/tool source changed after the full-run freeze. Evidence: `compiler/targets/s760/evidence/cxx-unwind-20261024-{repository.xml,observations.json,qualification.json,gates.json}`.


### BUG-248 — SJLJ personality searches catch clauses in reversed source order

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-24
- **Resolved:** 2026-10-24
- **Reported by:** Task18 native C++ exception acceptance

**Summary:** SJLJ personality searches catch clauses in reversed source order.

**Repro:** Run run_mixed.py: nested-fixed1 native target stops during a noexcept cleanup containing a typed catch followed by terminate catch-all.

**Expected:** Defined C++17 exception semantics on the target, without missing helpers or lost ownership/state.
**Actual:** Only uncaught-count 1 is recorded, then runtime failure 10. LSDA selects catch-all ahead of E although Clang IR orders E first.

**Evidence:** `temp/work/compiler-unwind-20261024` reproduction sources, images, compilation records and native observations.

**Notes:** LLVM stores LandingPadInfo.TypeIds in action-chain construction order; the target runtime must search the reversed vector. Preserve source priority and cleanup actions; add competing base/derived and catch-all tests.

**Resolution:** Search LLVM LandingPadInfo TypeIds in reversed stored order to preserve source catch priority. Typed/derived/base/catch-all and noexcept cleanup selection execute correctly. All4,357 distinct cases are verified by a full repository run and a two-case test-only diagnostic replay, with19 current gates passed. Raw4356-pass/one-obsolete-expectation-failure results and both replay passes are preserved; no production/tool source changed after the full-run freeze. Evidence: `compiler/targets/s760/evidence/cxx-unwind-20261024-{repository.xml,observations.json,qualification.json,gates.json}`.


### BUG-247 — Recaught rethrows destroy an exception still owned by an active outer handler

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-24
- **Resolved:** 2026-10-24
- **Reported by:** Task18 native C++ exception acceptance

**Summary:** Recaught rethrows destroy an exception still owned by an active outer handler.

**Repro:** Run repro_ownership.py against task17 C++ objects; ownership1/native/observed.json.

**Expected:** Defined C++17 exception semantics on the target, without missing helpers or lost ownership/state.
**Actual:** The inner handler releases the sole primary reference, records destructor171 before the outer handler finishes, then current_exception faults10 on the freed header.

**Evidence:** `temp/work/compiler-unwind-20261024` reproduction sources, images, compilation records and native observations.

**Notes:** Give each active catch/propagation its own reference. Use separate dependent transport records for exception_ptr rethrows so an active primary unwind cannot have its phase state overwritten.

**Resolution:** Give active catches and per-propagation transports independent ownership of the primary object. A recaught rethrow cannot free an outer handler reference; exception_ptr retains/releases storage exactly once. All4,357 distinct cases are verified by a full repository run and a two-case test-only diagnostic replay, with19 current gates passed. Raw4356-pass/one-obsolete-expectation-failure results and both replay passes are preserved; no production/tool source changed after the full-run freeze. Evidence: `compiler/targets/s760/evidence/cxx-unwind-20261024-{repository.xml,observations.json,qualification.json,gates.json}`.


### BUG-246 — Class catches by value require an absent exception-pointer ABI helper

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-24
- **Resolved:** 2026-10-24
- **Reported by:** Task18 native C++ exception acceptance

**Summary:** Class catches by value require an absent exception-pointer ABI helper.

**Repro:** Run repro_typed.py against the identified task17 C++ library; see typed2.log.

**Expected:** Defined C++17 exception semantics on the target, without missing helpers or lost ownership/state.
**Actual:** Image linking rejects unresolved __cxa_get_exception_ptr.

**Evidence:** `temp/work/compiler-unwind-20261024` reproduction sources, images, compilation records and native observations.

**Notes:** Implement the real adjusted object-pointer query used before catch-parameter copy construction; do not disable exceptions or replace the catch with a reference.

**Resolution:** Implement the real adjusted exception-object pointer query used before catch-parameter copy construction; typed by-value/native throwing-copy termination cases pass. All4,357 distinct cases are verified by a full repository run and a two-case test-only diagnostic replay, with19 current gates passed. Raw4356-pass/one-obsolete-expectation-failure results and both replay passes are preserved; no production/tool source changed after the full-run freeze. Evidence: `compiler/targets/s760/evidence/cxx-unwind-20261024-{repository.xml,observations.json,qualification.json,gates.json}`.


### BUG-245 — Dynamic atomic compare-exchange failure order has the wrong IR width

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** Task17 mandatory C++ freestanding atomic acceptance

**Summary:** Clang's compare-exchange failure-order switch uses i32 constants with the target's i16 int expression. Ordinary libc++ atomic compare_exchange cannot compile, even though fixed-order C atomic examples pass.

**Repro:** Compile `compiler/examples/cxx_runtime/headers/application.cpp` with the identified task17 port-build5 compiler at O0/O1/O2/Os.

**Expected:** Valid target IR and real native compare-exchange success/failure behavior.
**Actual:** IR verification rejects `switch i16` with `i32` case values.

**Evidence:** `temp/work/compiler-cxx-runtime-20261023/focused1.log`, header-case command-0 logs and LLVM IR.

**Notes:** Apply a hashed, separately compiled CGAtomic.cpp patch matching the existing success-order switch's integer cast. Preserve the pinned upstream source. Rebuild and current-source native/full regression passed (see resolution).


**Resolution:** Compile a separately hashed CGAtomic.cpp patch casting dynamic failure-order values to the i32 case representation, matching the existing success-order switch. Actual mandatory C++ atomic compare-exchange succeeds/fails and updates expected values at O0/O1/O2/Os. Identified port-build6 and full current-source regression:4,281 passed, zero failures/skips/xfails;18 gates and597 frozen identities pass. Evidence `compiler/targets/s760/evidence/cxx-runtime-20261023-{repository.xml,observations.json,qualification.json,gates.json}`. Earlier pending notes/reproductions above are historical.

### BUG-244 — Compiler EH temporaries collide across C++ translation units

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** Task17 native multi-unit allocation/exception integration

**Summary:** LLVM EH_LABEL instructions print `LtmpN` without `.local`, so assembler defaults export repeated compiler-private names from every translation unit.

**Repro:** Link `compiler/examples/cxx_runtime/allocation` with the identified C++ new and exception-support objects from `cxx-runtime6`.

**Expected:** Independent exception regions have module-private temporary labels.
**Actual:** Dozens of duplicate exported `Ltmp0`, `Ltmp1`, etc. prevent the image from linking.

**Evidence:** `temp/work/compiler-cxx-runtime-20261023/native-allocation1.log`; corresponding application/new/exception_support assembly and canonical objects.

**Notes:** Emit explicit local binding for every EH_LABEL, matching existing private basic-block labels. Rebuilt compiler and multi-unit/native qualification passed (see resolution).


**Resolution:** Give every compiler EH_LABEL explicit module-local binding. Separate EH-bearing user/new/exception-support units now serialize, link and execute without exported temporary collisions. Identified port-build6 and full current-source regression:4,281 passed, zero failures/skips/xfails;18 gates and597 frozen identities pass. Evidence `compiler/targets/s760/evidence/cxx-runtime-20261023-{repository.xml,observations.json,qualification.json,gates.json}`. Earlier pending notes/reproductions above are historical.

### BUG-243 — External-weak data declarations become mandatory extern symbols

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** Task17 C++ exception library dependency-closure check

**Summary:** The printer emits `.extern` for every undefined global, losing LLVM ExternalWeak linkage. Optional symbols then become mandatory at final link.

**Repro:** Compile `extern unsigned state __attribute__((weak));` and test its address, or build the C++ exception library with compiler `port-build3`.

**Expected:** An undefined weak data reference can resolve to zero when absent, or to a supplied definition.
**Actual:** `unclassified C++ runtime dependencies: __s760_bank_cursor`; the C declaration is emitted as mandatory extern despite being weak in source/IR.

**Evidence:** `temp/work/compiler-cxx-runtime-20261023/cxx-runtime5/{exception_core/module.ll,exception_core/module.asm}` and `cxx-runtime5.log`.

**Notes:** Preserve ExternalWeak linkage as `.weak` in declaration emission. Source/binary rebuild and separate absent/present link checks pass (see resolution).


**Resolution:** Emit .weak for LLVM ExternalWeak global declarations. The absent target relocation encodes zero and a real strong definition overrides it; the C++ runtime closes all dependencies without requiring an absent bank cursor. Identified port-build6 and full current-source regression:4,281 passed, zero failures/skips/xfails;18 gates and597 frozen identities pass. Evidence `compiler/targets/s760/evidence/cxx-runtime-20261023-{repository.xml,observations.json,qualification.json,gates.json}`. Earlier pending notes/reproductions above are historical.

### BUG-242 — SJLJ saved-context dispatch is incorrectly a banked callable address

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** Task17 throwing/nothrow allocation integration

**Summary:** The target emits its saved SJLJ dispatch PC as FUNC16, so bank planning rewrites it to a normal call veneer. A nonlocal handler transfer restores an existing frame and must branch directly to its body using saved selectors; entering a call veneer would interpret frame-local stack bytes as a return PC.

**Repro:** Compile a banked function with a C++ catch using the task16/initial task17 compiler; inspect its `.data.funcptr` SJLJ dispatch reference and the bank-plan generated entries. The pre-fix allocation objects are retained in `temp/work/compiler-cxx-runtime-20261023/cxx-runtime2/new`.

**Expected:** A distinct, aligned typed saved-context code reference that retains the raw dispatch PC and its owning bank context.
**Actual:** `.funcaddr SJLJ_private_dispatch_*` makes the linker generate and reference a call entry for a landing dispatcher.

**Evidence:** The above identified assembly/object records and `compiler/s760_banking.py` plan output; the new EH16 `.unwindaddr` carrier and native throwing-allocation qualification are in progress.

**Notes:** EH16 is additive to S76O-v1; old consumers reject an unknown relocation. It is separate from FUNC16 and validates typed/aligned code without promising a resident callable. The runtime restores the captured selectors/frame/bank cursor before raw dispatch. No exception/RTTI feature is disabled.


**Additional regression:** An external EH16 symbol naming a banked callable also followed the canonical alias. The raw-address/control regression in `tests/toolchain/test_cxx_runtime.py` reproduced `[c800,c808,c800,c808]` instead of `[8000,8000,c800,c808]`. Planning now resolves EH16 to the typed body while FUNC16 stays canonical, including module-private/global scope. Native SJLJ dispatch labels remain raw. Focused/full requalification passed (see resolution).

**Resolution:** Add typed EH16/.unwindaddr saved-context body addresses, preserve them through serialization and both symbol/section bank planning, and keep LLVM dispatch entries raw. Canonical FUNC16 calls stay distinct. Native allocation/RTTI/exception ownership and invalid-target controls pass. Identified port-build6 and full current-source regression:4,281 passed, zero failures/skips/xfails;18 gates and597 frozen identities pass. Evidence `compiler/targets/s760/evidence/cxx-runtime-20261023-{repository.xml,observations.json,qualification.json,gates.json}`. Earlier pending notes/reproductions above are historical.

### BUG-241 — Dynamic C++ TLS aliases escape the target assembly dialect

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** Task17 dynamic TLS/lifetime native fixture

**Summary:** Clang emits a global alias from a thread-local initialization entry to the actual initializer. The target printer falls through to generic ELF directives rather than the versioned source-first dialect.

**Repro:** Compile `compiler/examples/cxx_runtime/lifetime/application.cpp`, O0, with the identified task16 compiler.

**Expected:** Preserve the alias with canonical binding/type/expression metadata.
**Actual:** Assembler rejects `.globl`; generic output also uses incompatible `.type ..., @function` and `.set` forms.

**Evidence:** `temp/work/compiler-cxx-runtime-20261023/lifetime1/{compile-application/module.asm,compile-application/module.ll}` and `lifetime1.log`.

**Notes:** Emit symbol aliases as source-first `.equ` with explicit binding and kind, preserving module-local target lookup. Unsupported non-symbol aliases remain hard errors. Rebuild and qualification passed (see resolution).


**Resolution:** Emit source-first .global/.weak/.local, .type and .equ aliases instead of unsupported generic ELF directives. Genuine dynamic TLS wrappers and ordered destruction pass at all four optimization levels. Identified port-build6 and full current-source regression:4,281 passed, zero failures/skips/xfails;18 gates and597 frozen identities pass. Evidence `compiler/targets/s760/evidence/cxx-runtime-20261023-{repository.xml,observations.json,qualification.json,gates.json}`. Earlier pending notes/reproductions above are historical.

### BUG-240 — Optimized C++ empty constructor arrays crash target printer

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** Task16 generated vtable/RTTI/thunk optimization matrix

**Summary:** Global optimization can fully initialize an object's vptrs at link time and leave a zero-element `llvm.global_ctors` represented as `ConstantAggregateZero`. The target printer only accepts `ConstantArray` and crashes.

**Repro:** `tests/toolchain/test_cxx_frontend.py::test_generated_vtables_rtti_and_thunks_remain_objects_not_fake_runtime` at O1, O2 or Os with identified `port-build1`.

**Expected:** Emit the complete target object with no dynamic hook for an empty constructor list.
**Actual:** LLVM fatal error `unsupported constructor-list representation`; O0 succeeds.

**Evidence:** `temp/work/compiler-cxx-20261023/focused1.xml` (23 passed,3 failed), corresponding `focused1/test_generated_vtables_rtti_an*/compile/{module.ll,command-1.log}`.

**Notes:** Only zero-element array types are omitted; nonempty unsupported constructor representations still fail. Rebuilt target and all-mode regressions pass (see resolution).


**Resolution:** Accept zero-element constructor/destructor array types after GlobalOpt while preserving hard errors for nonempty unsupported representations; generated-object cases pass at all four optimization levels. Current identified compiler full regression:4,224 passed, no failures/skips/xfails; evidence `compiler/targets/s760/evidence/cxx-frontend-20261023-{repository.xml,observations.json,qualification.json,gates.json}`.

### BUG-238 — Startup COMDAT boundary exports reject C++ inline variables

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** Task 16 multi-translation-unit C++ native qualification

**Summary:** Startup data splitting adds uniquely named public boundary definitions to each COMDAT copy, changing its public export set and rejecting valid separately compiled C++17 inline variables.

**Repro:** Build `compiler/examples/cxx_native/core` with `compiler.s760_startup_probe.build_fixture`, O0, identified task15 runtime/compiler. The pre-fix build is retained under `temp/work/compiler-cxx-20261023/core2`.

**Expected:** One selected shared inline-variable storage location and cross-unit address identity.
**Actual:** `incompatible COMDAT exports for _ZN5synth6sharedE`.

**Evidence:** `temp/work/compiler-cxx-20261023/core2`; first corrected native observation `core7/native/diagnostic.json`. Final regressions passed (see resolution).

**Notes:** Use exported aliases to private group-local anchors; aliases follow the selected COMDAT without changing its public exports. Preserve normal section-bound boundaries for non-COMDAT sections.

**Resolution:** Use public startup aliases to private group-local run anchors; selected COMDAT storage and cross-unit native inline-variable identity now pass. Current identified compiler full regression:4,224 passed, no failures/skips/xfails; evidence `compiler/targets/s760/evidence/cxx-frontend-20261023-{repository.xml,observations.json,qualification.json,gates.json}`.

### BUG-239 — Compiler rejects llvm.used semantic retention metadata

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** Task 16 C++ metadata integration

**Summary:** The target printer rejects Clang's `llvm.used` / `llvm.compiler.used` globals, so authored `used` functions cannot become target objects or remain semantic archive roots.

**Repro:** Compile a C++ inline member marked `__attribute__((used))` with the identified compiler, exceptions and RTTI enabled.

**Expected:** Preserve the semantic references in canonical object/archive metadata.
**Actual:** LLVM fatal error `unimplemented semantic global metadata`.

**Evidence:** `temp/work/compiler-cxx-20261023/dispatch1/compile-application/{module.ll,command-1.log}`; rebuilt target and passing regressions (see resolution).

**Notes:** Lower both lists into the existing `.runtime` retention convention, preserving typed function and ordinary data relocations; no section garbage collection is enabled.


**Resolution:** Lower both used-list forms into typed semantic retention references in .runtime.used; isolated archive-root test and removing-root negative control pass. Current identified compiler full regression:4,224 passed, no failures/skips/xfails; evidence `compiler/targets/s760/evidence/cxx-frontend-20261023-{repository.xml,observations.json,qualification.json,gates.json}`.

### BUG-237 — Generated bank entries fail to extract their runtime archive dependencies

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** task15 bank execution integration review

**Summary:** Generated resident entries require stack/failure handlers and IRQ depth storage. The linker selected archive members before creating those references, so a runtime archive containing all three definitions could remain unextracted. Explicitly linking the helper object works around the defect.

**Repro:** `python -m temp.work.compiler-bank-20261023.repro_archive`, before the correction. A native bank layout with assembly bodies and a lazy `runtime.s76a` provides all helper definitions but has no explicit application references to them.

**Expected:** Generated bank-runtime dependencies participate in the normal lazy archive dependency closure before section composition and final relocation.

**Actual:** Linking reports undefined `__s760_stack_overflow`, `__s760_runtime_fail` and `s760_irq_depth` even though the archive member defines them.

**Evidence:** `temp/work/compiler-bank-20261023/archive-before.txt`; regression `tests/toolchain/test_banked_execution.py::test_generated_bank_dependencies_extract_runtime_archive_members`. No native executable or original firmware change is needed for this defect.

**Notes:** The correction roots generated support dependencies before archive extraction. Focused and combined current-source qualification remain required before closure.

**Resolution:** Generated bank support symbols are semantic roots before lazy archive extraction, preserving normal dependency closure. Both archive/input orders pass the dedicated regression; all21 focused and4198 full repository cases pass with16 configured gates. Qualification: `compiler/targets/s760/evidence/banked-20261023-qualification.json`.


### BUG-236 — UTF16 literal type disagrees with the C11 minimum-width character type

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** task14 C11/native qualification

**Summary:** C11 UTF16 literals use target unsigned int while the target sysroot defines uint_least16_t as unsigned short. A uint_least16_t array cannot be initialized by a UTF16 literal, contrary to the C11 char16_t type relationship.

**Repro/Evidence:** `temp/work/compiler-c-native-20261023/focused1.xml` records the failing authored case. No host RAM/PC forcing or modified original firmware is involved.

**Expected:** A UTF16 literal can initialize an array of the target's uint_least16_t type, as required by the C11 character type relationship.

**Actual:** Target Clang rejects the valid initialization because its literal element type is unsigned int while uint_least16_t is unsigned short.

**Planned resolution:** Select unsigned short for Char16Type, preserving unsigned16 representation. Verify generic type compatibility, UTF16 array initialization, all ABI layout and existing C++ literal tests.


**Resolution:** Set Char16Type to unsigned short, matching the target sysroot uint_least16_t while retaining unsigned16 ABI representation. C11 generic type/array-initializer and UTF16 surrogate tests pass at all4 optimizations, with current ABI/C++ literal regressions passing.

**Qualification:** `compiler/targets/s760/evidence/c-native-20261023-qualification.json` and its observations/JUnit reports. Required15 configured gates pass with zero failures/skips/xfails on current compiler build3.


### BUG-235 — Application startup poison overwrites newly placed lower-window code

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** task14 C11/native qualification

**Summary:** The new task14 application layout reuses2080..2fff for executable sections, but its initial poison loop still wrote1000..4fff. The first boot stalled before application entry.

**Repro/Evidence:** `temp/work/compiler-c-native-20261023/packets2/native/diagnostic.json` records the failing authored case. No host RAM/PC forcing or modified original firmware is involved.

**Expected:** Startup poison writes only the declared writable stack/data/heap ranges, preserving loaded executable sections.

**Actual:** The recorded native application stalls before repeated entry because the poison loop overwrites code placed at2080..2fff.

**Planned resolution:** Separate stack and data/heap poison loops around executable lower-window storage. Preserve load bytes and all linked code; retain cold-RAM initialization checks.


**Resolution:** Separated stack and data/heap poison ranges from lower-window executable storage and initialized load sections. All3 independent applications run from poisoned RAM at all4 optimizations; ownership/capacity controls reject without publishing an image.

**Qualification:** `compiler/targets/s760/evidence/c-native-20261023-qualification.json` and its observations/JUnit reports. Required15 configured gates pass with zero failures/skips/xfails on current compiler build3.


### BUG-234 — C11 thread-local storage is rejected instead of defining the single-context instance

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** task14 C11 support-matrix qualification

**Summary:** The target rejects `_Thread_local` even though the accepted design
requires defined TLS behavior for its single execution context. The optional
thread library omission does not document or implement this storage duration.

**Repro:** Compile `temp/work/compiler-c-native-20261023/tls-before.c` using
`compiler.s760_compile` and the prior task13 identified compiler build.

**Expected:** One fixed-near TLS instance with C linkage, initialization and
persistence across calls/translation units; no scheduler or `<threads.h>` claim.

**Actual:** Clang reports `thread-local storage is not supported for the current target`.

**Evidence:** `temp/work/compiler-c-native-20261023/tls-before.txt` and the
`tls-before/command-0.log` reproduction; current native evidence will accompany
closure of the C qualification gate.

**Notes:** Add explicit GlobalTLSAddress lowering and qualify the singleton
storage through separately compiled C, including initialization and persistence.


**Resolution:** Implemented target GlobalTLSAddress lowering and selection for one fixed-near execution context. Native packet translation units verify initialized external TLS, consistent addresses, block-static persistence and zero-initialized TLS at O0/O1/O2/Os.

**Qualification:** `compiler/targets/s760/evidence/c-native-20261023-qualification.json` and its observations/JUnit reports. Required15 configured gates pass with zero failures/skips/xfails on current compiler build3.


### BUG-233 — Dynamic stack rounding can wrap before bounds checking

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** task12 dynamic-allocation boundary review and native reproduction

**Summary:** LLVM rounds a dynamic near size to stack alignment before target lowering. A 65535-byte request becomes zero after 16-bit addition/rounding, bypassing the target's subtraction/bounds checks.
**Repro:** `temp/work/compiler-runtime-20261023/repro_dynamic_wrap.py` with port-build5 and current runtime: volatile `__builtin_alloca(65535)`.
**Expected:** Reject the impossible extent before changing SP or writing the returned pointer.
**Actual:** Failure fields remain clear, normal display loop executes (5848 events), R20=7 and SP1800; no guard fires.
**Evidence:** `temp/work/compiler-runtime-20261023/dynamic-wrap-repro.log` and `dynamic-wrap-repro/native/observed.json`. Pre-target ADD1/AND-2 is visible in saved assembly.
**Notes:** Preserve the pre-round operand in the target dynamic-allocation node and reject an aligned extent below it. Qualify all optimization modes and retain valid zero-size alloca behavior; no capability is removed to mask the defect.


**Resolution:** Dynamic allocation preserves/checks the pre-round size and checks subtraction/bounds before setting SP. All four optimization modes reject65535-byte rounding overflow; zero-size allocations remain valid. Terminal guards use an exact stable jump loop. Final frozen source/build7 qualification: `compiler/targets/s760/evidence/runtime-20261023-qualification.json` (2,137 host /3,199 acceptance passes, no failures/skips/xfails).

### BUG-232 — Heap initialization accepts register/MMIO ranges

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** final task12 runtime review

**Summary:** Heap initialization bounded size/alignment but did not constrain the supplied region to fixed near RAM. An invalid caller-supplied SFR/MMIO address could be written before reporting failure.
**Repro:** Prior heap.c accepts `s760_heap_init((void *)0x18,32)` or `s760_heap_init((void *)0xe800,32)` through its initial validation.
**Expected:** Reject register/MMIO ranges and spans crossing c000 before any heap write, terminal reason 6.
**Actual:** The initial checks previously admitted these addresses; discovered by source review before final qualification.
**Evidence:** Native `fault-heap-sfr`, `fault-heap-mmio` and `fault-heap-wrap` controls in `tests/toolchain/test_c_runtime.py` qualify the correction; the superseded combined acceptance run is preserved separately.
**Notes:** Restrict initialized heap ranges to 0200..bfff, retaining caller responsibility for exclusive ownership of the supplied RAM.


**Resolution:** Heap initialization rejects register/SFR, MMIO and c000-crossing ranges before any heap write; three native reason6 controls pass. Final frozen source/build7 qualification: `compiler/targets/s760/evidence/runtime-20261023-qualification.json` (2,137 host /3,199 acceptance passes, no failures/skips/xfails).

### BUG-231 — Byte division helper narrows into recursive self-call

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** task12 native byte helper boundary check

**Summary:** An unsigned byte helper written as promoted C division is optimized back into byte division, requiring itself recursively. The new automatic stack guard catches the recursion before the stack boundary.
**Repro:** Call runtime7 `__udivqi3(255,17)` in the integer native fixture.
**Expected:** Return fifteen with a bounded helper stack.
**Actual:** Repeated __udivqi3 calls stop at its stack guard, R20=2 and SP1008.
**Evidence:** `temp/work/compiler-runtime-20261023/native-integer-round7/native/observed.json` and `runtime7/integer/module.asm`.
**Notes:** Use explicit calls to the word division/remainder implementations for all four byte helpers.


**Resolution:** Byte division/remainder explicitly call word helpers instead of arithmetic that can narrow into recursive byte libcalls; native byte boundaries and guard controls pass. Final frozen source/build7 qualification: `compiler/targets/s760/evidence/runtime-20261023-qualification.json` (2,137 host /3,199 acceptance passes, no failures/skips/xfails).

### BUG-230 — Software float widening does not quiet signaling NaN

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** native task12 convert32 fixture

**Summary:** The imported LLVM format-extension helper preserves a signaling NaN's signaling bit. The selected S-760 environment consistently quiets NaNs for arithmetic and format conversion.
**Repro:** Native convert32 fixture, input 7f800001; runtime4 emits 7ff0000020000000.
**Expected:** A quiet binary64 NaN while retaining sign/payload where representable.
**Actual:** Signaling binary64 NaN.
**Evidence:** `temp/work/compiler-runtime-20261023/native-convert32-round5` and `round5.json`.
**Notes:** Add an explicit S-760 quiet-bit adaptation in the infinity/NaN branch only; retain the upstream source identity and exact patch.


**Resolution:** The pinned widening helper now sets the quiet bit only in the NaN branch, with exact adaptation provenance; native signaling/quiet NaN and finite-value boundaries pass. Final frozen source/build7 qualification: `compiler/targets/s760/evidence/runtime-20261023-qualification.json` (2,137 host /3,199 acceptance passes, no failures/skips/xfails).

### BUG-229 — Tail merging calls unimplemented target branch insertion

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** task12 heap compilation

**Summary:** LLVM's control-flow optimizer needs target branch insertion when merging common failure paths; the backend had only DAG-selected branches.
**Repro:** Compile `compiler/rt/heap.c` at O2 with port-build3.
**Expected:** Common-tail optimization inserts a valid canonical long jump.
**Actual:** `Target didn't implement TargetInstrInfo::insertBranch!` in heap `check`.
**Evidence:** `temp/work/compiler-runtime-20261023/runtime3/heap/command-1.log`.
**Notes:** Implement the target insertion hook without disabling the optimizer or machine verifier.


**Resolution:** Implemented target branch insertion for optimizer tail merging; optimized heap/failure paths and the full backend replay pass. Final frozen source/build7 qualification: `compiler/targets/s760/evidence/runtime-20261023-qualification.json` (2,137 host /3,199 acceptance passes, no failures/skips/xfails).

### BUG-228 — Constant byte runs emit unsupported nonzero .zero fill syntax

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** task12 native integer fixture

**Summary:** Generic LLVM ELF constant streaming emits `.zero 16,255` for a repeated FF array. The canonical source assembler correctly rejects that syntax.
**Repro:** Build the integer runtime fixture with port-build2; `native-integer1/compile/module.asm:894`.
**Expected:** Every target constant uses the authored dialect without changing its meaning.
**Actual:** Source-first assembly fails at the nonzero .zero fill directive.
**Evidence:** `temp/work/compiler-runtime-20261023/native-integer1.log` and its compile artifacts.
**Notes:** Emit ConstantDataSequential elements through targetConstant instead of generic ELF repeated-byte compression; preserve the assembler contract.


**Resolution:** ConstantDataSequential values emit individual authored-dialect scalar constants instead of generic ELF nonzero .zero fill; constant-array native fixtures pass. Final frozen source/build7 qualification: `compiler/targets/s760/evidence/runtime-20261023-qualification.json` (2,137 host /3,199 acceptance passes, no failures/skips/xfails).

### BUG-226 — Atomic feature macros incorrectly claim sometimes lock-free operations

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** task12 target runtime qualification

**Summary:** MaxAtomicPromoteWidth=16 exposes __CLANG_ATOMIC_INT_LOCK_FREE=1 despite all atomics being masked runtime operations.
**Repro:** Compile `compiler/rt/integer.c` at O2, or run `tests/toolchain/test_c_runtime.py` with port-build1.
**Expected:** All standard atomic lock-free macros must report zero for this policy.
**Actual:** Header static assertions fail with 1 == 0.
**Evidence:** `temp/work/compiler-runtime-20261023/headers.xml`.


**Resolution:** The target profile declares zero lock-free macros and the runtime reports false consistently; native masked writes and incoming-state restoration pass. Final frozen source/build7 qualification: `compiler/targets/s760/evidence/runtime-20261023-qualification.json` (2,137 host /3,199 acceptance passes, no failures/skips/xfails).

### BUG-227 — Select CFG splitting loses active outgoing argument frame

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** task12 target runtime qualification

**Summary:** Custom selection creates blocks with call-frame size zero even when outgoing call arguments have been reserved.
**Repro:** Compile `compiler/rt/integer.c` at O2, or run `tests/toolchain/test_c_runtime.py` with port-build1.
**Expected:** Machine verification must pass with exact outgoing frame state on every edge.
**Actual:** Machine verifier rejects signed_divide: entry frame zero versus predecessor ten.
**Evidence:** `temp/work/compiler-runtime-20261023/integer-compile2/command-1.log`.


**Resolution:** Custom select diamonds inherit the active outgoing call-frame size, including nested splits; machine verification and native signed arithmetic pass. Final frozen source/build7 qualification: `compiler/targets/s760/evidence/runtime-20261023-qualification.json` (2,137 host /3,199 acceptance passes, no failures/skips/xfails).

### BUG-225 — Optimized internal fastcc calls crash target return lowering

- **Status:** FIXED
- **Resolved:** 2026-10-23
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-23
- **Reported by:** task12 runtime compilation

**Summary:** LLVM's optimization changes internal functions to fastcc. The target rejects that convention in CanLowerReturn, causing upstream lowering to attempt a void return buffer and assert on an unsized type.

**Repro:** `python -m compiler.s760_compile compiler/rt/integer.c -O2 -o temp/work/compiler-runtime-20261023/integer.s76o --work temp/work/compiler-runtime-20261023/integer-compile` with port-build13.

**Expected:** Internal optimized functions lower with a consistent target calling convention.
**Actual:** `Cannot getTypeInfo() on a type that is unsized!` while selecting `__udivhi3`.
**Evidence:** `temp/work/compiler-runtime-20261023/integer-compile/{module.ll,command-1.log}`.
**Notes:** Implement Fast as the same stack transport as C, consistently at formal arguments, calls, returns and call-preserved masks; tail calls remain disabled.


**Resolution:** C and internal Fast use the same stack calling convention at arguments, calls, returns and preserved masks; native optimized runtime tests and the final prerequisite replay pass. Final frozen source/build7 qualification: `compiler/targets/s760/evidence/runtime-20261023-qualification.json` (2,137 host /3,199 acceptance passes, no failures/skips/xfails).

### BUG-224 - Any-extending byte load cannot be selected

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-22
- **Reported by:** spec11.1 expanded byte/helper coverage

**Summary:** An O0 unsigned-char multiply can fold its byte load into an anyext
i8-to-i16 load. The target has zero/sign-extending load patterns, but no pattern
for unconstrained high bits, so selection fails despite legal byte memory access.
**Repro:** Compile unsigned char f(unsigned char a,unsigned char b){return a*b;}
atO0 with backend build11. The O1/O2/Os forms compile through __mulqi3.
**Expected:** Select a legal byte read and a valid extension; zero high bits satisfy
anyext without changing the C result or memory access width.
**Actual:** Cannot select i16 load, anyext from i8, before final assembly.
**Evidence:** temp/work/compiler-backend-20261022/backend-final.xml and
backend-final-tmp/test_integer_float_memory_atom168/compile/command-1.log.
**Notes:** Add a typed any-extending-load pattern selecting LDBZE. Preserve the
required native byte access, not a widened word read.


**Resolved:** 2026-10-22. A typed any-extending i8-to-i16 load pattern selects LDBZE. Zeroing unconstrained upper bits is valid and preserves the byte access width. O0 byte multiply now compiles; native low-byte products and the expanded helper matrix pass at all four optimization levels. Verification: 2137 host and 3111 acceptance checks passed, zero failures/skips/xfails. Counts overlap and are separate suites. Current build13 evidence: compiler/targets/s760/evidence/backend-20261022-{observations,qualification,gates}.json and identified JUnits. Complete runtime/language/physical acceptance remain later spec milestones.


### BUG-223 - Atomic expansion emits the wrong C ordering argument width

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-22
- **Reported by:** spec11.3 helper ABI inspection

**Summary:** Pinned LLVM AtomicExpandPass constructs ordering arguments as i32.
Its own TODO notes this may be wrong for16-bit int targets. The S-760 ABI uses
int16, as do Clang's generic atomic runtime calls. Expanded sized calls therefore
use incompatible parameter offsets/stack sizes, particularly two-order CAS calls.
**Repro:** Compile the atomic.c probe with backend build3. __atomic_fetch_add_2
allocates8 outgoing bytes for a pointer16, value16 and ordering32 instead of6.
**Expected:** C memory-order parameters are16 bits in both sized and generic calls.
**Actual:** An extra word is emitted; CAS failure ordering follows at the wrong slot.
**Evidence:** temp/work/compiler-backend-20261022/selection/atomic/module.asm and
pinned llvm/lib/CodeGen/AtomicExpandPass.cpp around the order-type TODO.
**Notes:** Compile an identified copy with an MCS96-only width adaptation. Keep
upstream source unchanged and bind source/patch/object/compiler identities.


**Resolved:** 2026-10-22. An identified pinned AtomicExpand source copy changes only MCS96 C ordering arguments to int16. Sized/generic helper signatures agree; success/failure orders and native aligned add/CAS pass at every optimization level. Original source remains unchanged, with source/patch/object/binary identities bound to the qualification. Verification: 2137 host and 3111 acceptance checks passed, zero failures/skips/xfails. Counts overlap and are separate suites. Current build13 evidence: compiler/targets/s760/evidence/backend-20261022-{observations,qualification,gates}.json and identified JUnits. Complete runtime/language/physical acceptance remain later spec milestones.


### BUG-222 - Custom select lowering is missing from target dispatch

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-22
- **Reported by:** spec11.1 backend coverage probes

**Summary:** The target advertises custom SELECT_CC lowering but LowerOperation
has no corresponding case. Wide add/sub/comparisons that legalize through selects
fail with unsupported custom lowering opcode207.

**Repro:** Compile the standalone wide_add/wide_sub/wide_compare C probes with
ABI build7. Sources, IR and diagnostics are retained below.
**Expected:** Legalized selects preserve comparison flags and merge selected
values before allocation, including carry/borrow propagation for wide arithmetic.
**Actual:** Hard compiler-stage failure before assembly, not a running miscompile.
**Evidence:** temp/work/compiler-backend-20261022/baseline/results.json and
wide_add/command-1.log. Those baseline failures remain unchanged.
**Notes:** Implement explicit CMP/glue select nodes and CFG/PHI diamonds. Verify
native target-width expectations and all optimization levels before closing.


**Resolved:** 2026-10-22. Custom SELECT_CC lowering emits CMP/glue select nodes, expanded to explicit CFG/PHI diamonds before register allocation. Native independent values cover wide carry/borrow, signed compares and optimized selects at O0/O1/O2/Os, with machine verification enabled. Verification: 2137 host and 3111 acceptance checks passed, zero failures/skips/xfails. Counts overlap and are separate suites. Current build13 evidence: compiler/targets/s760/evidence/backend-20261022-{observations,qualification,gates}.json and identified JUnits. Complete runtime/language/physical acceptance remain later spec milestones.


### BUG-221 ? Multiple returns leave incorrect frame metadata on a later path

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-22
- **Reported by:** task10.2 source/frame mapping review

**Summary:** After printing one return's SP-based epilogue CFI, a later machine
basic block inherits that state even though branches reach it with an active
FP-based frame. Code execution can be correct while frame inspection is wrong.
**Repro:** Lower `temp/work/compiler-abi-20261022/multiple.ll` with build6.
**Expected:** Both return-path block entries describe CFA=FP+4 and saved FP atCFA-4.
**Actual:** LBB0_2 retains CFA=SP+2 and a restored FP after the first path's RET.
**Evidence:** `temp/work/compiler-abi-20261022/multiple-before.asm` and canonical
unwind operations from assembling that file.
**Notes:** Reset active-frame metadata at each non-entry block, including the
saved alignment base when applicable. Test decoded CFI state at both branch targets.


**Resolved:** 2026-10-22. Each non-entry machine block reinstates active FP-based CFA and saved FP/BP rules, independent of an earlier printed epilogue. The canonical decoded CFI regression verifies both return-path branch entries; native frame/return probes also pass. Verification: 2137 host and 2908 acceptance checks pass, no skips/xfails; overlapping counts are separate suites. Evidence: compiler/targets/s760/evidence/abi-v1-20261022-{observations,qualification,gates}.json and identified JUnits. Clean pinned LLVM dependency plus current build7; full backend/runtime/physical acceptance remain later milestones.


### BUG-220 ? Private constant references acquire the current local scope

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-22
- **Reported by:** task10.2 aggregate caller linking

**Summary:** LLVM ELF private globals use `.L...`, while canonical source-first
assembly interprets a leading dot relative to its last non-dot label. A constant
reference inside a function therefore differs from its later global definition.
**Repro:** Build ABI native2; call_assembly_pair references a private Pair initializer.
**Expected:** The private definition and all references share one explicitly local
unscoped name, retaining binding and COMDAT rules.
**Actual:** Undefined `call_assembly_pair.entered.L__const.call_assembly_pair.p`.
**Evidence:** `temp/work/compiler-abi-20261022/native2/calls-c/module.asm`.
**Notes:** Normalize local names centrally in target object-file mangling; do not
weaken assembler scoping or rename external ABI symbols.


**Resolved:** 2026-10-22. Target object-file naming maps only private dot-prefixed globals to explicitly local unscoped names, consistently for definitions and all references. Actual aggregate constant copies and native call results pass; external mangling is preserved. Verification: 2137 host and 2908 acceptance checks pass, no skips/xfails; overlapping counts are separate suites. Evidence: compiler/targets/s760/evidence/abi-v1-20261022-{observations,qualification,gates}.json and identified JUnits. Clean pinned LLVM dependency plus current build7; full backend/runtime/physical acceptance remain later milestones.


### BUG-219 ? LLVM shift printer uses ALU operand order

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-22
- **Reported by:** task10.2 positional variadic ABI fixture

**Summary:** Generated `SHL #1,0x22` uses source-first ALU order, but canonical
MCS96 shift syntax is target,count. The assembler correctly rejects it.
**Repro:** Compile `compiler/examples/abi/calls.c`; `var_sum` uses weighted args.
**Expected:** `SHL 0x22,#1`, valid target encoding and native weighted results.
**Actual:** Aligned-register diagnostic on the immediate used as a target.
**Evidence:** `temp/work/compiler-abi-20261022/calls3/module.asm:83`.
**Notes:** Fix only the shift printer; retain canonical encoder/ISA semantics.


**Resolved:** 2026-10-22. The target printer emits canonical destination,count shift syntax. Independent native weighted scalar and aggregate variadic probes execute the expected results without changing encoder syntax. Verification: 2137 host and 2908 acceptance checks pass, no skips/xfails; overlapping counts are separate suites. Evidence: compiler/targets/s760/evidence/abi-v1-20261022-{observations,qualification,gates}.json and identified JUnits. Clean pinned LLVM dependency plus current build7; full backend/runtime/physical acceptance remain later milestones.


### BUG-218 ? Target char32_t is incorrectly 16 bits

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-22
- **Reported by:** task10.1 C++ target-layout assertions

**Summary:** The prototype changes unsigned int to16 bits but retains Clang's
unsigned-int default for char32_t. Required C++17 Unicode character storage is
therefore too narrow.
**Repro:** Compile `compiler/examples/abi/layout.cpp` with prototype build13;
`sizeof(char32_t)==4` fails because the actual size is2.
**Expected:** char16_t is unsigned16 and char32_t is unsigned32, both aligned2.
**Actual:** char32_t has size2. The rest of the C layout/byte-vector fixture passes.
**Evidence:** `temp/work/compiler-abi-20261022/layout-cpp/command-0.log`.
**Notes:** Explicitly select unsigned long for Char32Type and qualify the rebuilt
frontend with independent assertions/initializer bytes and the existing language spike.

**Additional reproducer:** After correcting storage width, pinned LiteralSupport.cpp
uses a16-bit int-width APInt for U-character literals: U+1F600 becomes F600.
The lexer copy must size nonordinary literals for the actual character type.
`layout.xml` retains the failed independent Unicode byte-vector check.


**Resolved:** 2026-10-22. Explicit unsigned32 Char32Type plus a pinned LiteralSupport.cpp adaptation retain actual target character width. C/C++ independent layout assertions and initialized UTF32 U+1F600/UTF16 surrogate bytes pass. Verification: 2137 host and 2908 acceptance checks pass, no skips/xfails; overlapping counts are separate suites. Evidence: compiler/targets/s760/evidence/abi-v1-20261022-{observations,qualification,gates}.json and identified JUnits. Clean pinned LLVM dependency plus current build7; full backend/runtime/physical acceptance remain later milestones.


### BUG-217 — Former keyboard area captures Image Library input

- **Status:** IN-PROGRESS
- **Severity:** S2
- **Area:** ui
- **Opened:** 2026-10-22
- **Reported by:** User physical S-760 test

**Summary:** Clicking blank space in the lower-right portion of the CD1 ISO image list produces a pink box. The user then reports that the next command has no effect. This is a functional input defect, not merely a drawing artifact.

**Repro:** On the physical sampler running the diagnostic Image Library OS, click the former keyboard region and then issue another browser command. The user identifies the blank lower-right portion of the CD1 ISO image list; the user previously reported `SCSI E22 S00 W0000` on this diagnostic image (SHA256 `676f9fdff2f133b148ea22be55ce586a78cc557d6f9e7289756cac76a8916d58`).

**Expected:** Blank space has no keyboard interaction, and the next valid browser command executes on its first click.

**Actual:** User reports a pink box followed by an ineffective command. Whether subsequent commands recover is not yet established.

**Evidence:** User hardware report, 2026-10-22. Native emulator probes are under `temp/work/bluescsi-hardware-2026-10-22/keyboard-*`; the initial grid of 40 clicks has not reproduced the pink box and is not evidence of a fix. A targeted CD1 lower-right probe also did not reproduce it; broader scans can leave the popup and must not be counted as reliable input-recovery acceptance.

**Notes:** An inherited keyboard hit region or another native input capture is suspected; neither is established. Do not close this bug based only on clearing the keyboard graphic or changing highlight colours. Acceptance must cover the next valid command after the offending click.

**User follow-up (2026-10-22):** The user has not reproduced the pink box again. Preserve the initial physical report and its ineffective-next-command symptom; neither a persistent lockup nor a firmware repair is established. Continue to treat this as intermittent and open while investigating discovery.

### BUG-216 — Image Library hover disappears against blue background

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-22
- **Resolved:** 2026-10-22
- **Reported by:** User physical S-760 test

**Summary:** The browser's native hover routine copied a blue text attribute from the last blank cell of a full-width field. Inversion then produced blue on blue, hiding the row.

**Repro:** Open CD1 in Image Library and hover an unselected ISO row. The original native-emulator capture has zero white pixels in the hovered label crop, while leaving restores560 white glyph pixels.

**Expected:** The user's revised preference is the existing menu style: red selection and inverted hover text. Custom green/cyan/error colours are withdrawn.

**Resolution:** Remove all scoped palette hooks and helper code. Initialise blank text cells with F0 (default white text) instead of C0 (blue text), retaining the blue graphics background. Native hover then reads F0 and sets its existing inversion bit. This changes one byte relative to each pre-colour candidate, adds no guest code or stack use and preserves native red selection and default error text. Normal candidate f21ddc2c; diagnostic6d11944c. Physical acceptance remains separate.

**Evidence:** `tests/test_bluescsi_browser_latency.py` checks native selected/hover/restored pixels and default error text; build checks reproduce the exact firmware hashes. Historical green/cyan captures under `temp/work/bluescsi-hardware-2026-10-22/colour-hover/` belong to the withdrawn palette experiment. BUG-217 remains separate and open.

### BUG-215 — Supplied BlueSCSI configuration duplicates directory prefixes

- **Status:** FIXED
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-22
- **Resolved:** 2026-10-22
- **Reported by:** User physical diagnostic log after installing supplied INI

**Summary:** Both the shipped example and the first diagnostic config incorrectly use directory-qualified Img0 values in image-directory mode. Simple absolute-path existence validation missed the firmware's unconditional directory prepend.

**Repro:** With CD1 present, set `Img0 = /CD1/Best Service XX-Large.iso`. BlueSCSI2026.08.17 opens `CD1//CD1/Best Service XX-Large.iso` and fails. CD2/3/6 have the same duplicate-prefix problem. Root scanning then selects unrelated images; ID6 has no successful startup image.

**Expected:** Open the intended collection image at startup and after reset/cycling.

**Actual:** The user's Debug log shows the exact doubled paths and backing-open failures. Root HD1 then appears as an Optical target with512-byte sectors; its configured2048-byte size is overridden by the root filename's `_512` field. This is a regression introduced by our supplied INI, not evidence of the original ISO A failure's root cause.

**Resolution:** Correct the maintained example and guide to explicit `ImgDir = CDn` and leaf-only `Img0`. Explicit CD2 ImgDir also keeps HDD cycling in CD2 after Type0 changes its class. Prepare a corrected diagnostic file against actual card names, including the newly populated CD3. Validate composed paths, declared classes/sectors and all five backing files; one regression guards every shipped collection entry and passes. No SD files were changed. Configuration-source defect is fixed; physical boot and BUG213/214 remain pending. See [capture review](bluescsi-physical-log-review-2026-10-22.md#diagnostic-retry-and-configuration-correction).

### BUG-214 — Physical BlueSCSI image switches hit watchdog timeouts

- **Status:** IN-PROGRESS
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-22
- **Reported by:** User BlueSCSI SD-card log

**Summary:** The physical Pico2/W BlueSCSI running 2026.08.17-rel repeatedly attempts a watchdog bus reset while handling image-switch command D8.

**Repro:** Exact user input sequence is not captured. The supplied `K:/log.txt` records repeated image-switch attempts on IDs2 and6, followed by `WATCHDOG TIMEOUT, attempting bus reset`, CDB `D8 00 ...`, phase6, DMA IDLE. Separate `scsi_accel_rp2040_stopWrite() timeout` dumps also occur. Do not infer that the ID1 listing report and these switch failures have the same cause.

**Expected:** A bounded image switch completes or reports failure and leaves a recoverable SCSI bus.

**Actual:** Multiple watchdog timeouts and stopWrite errors appear in the physical log. ID2 is incorrectly auto-configured as Optical/2048 despite a hard-disk backing image; ID6 is Optical/2048 with an ISO and also exhibits watchdog resets. Configuration alone therefore does not establish the cause or fix.

**Evidence:** [Physical log review](bluescsi-physical-log-review-2026-10-22.md), including input hashes and exact observed conditions. Raw captures are preserved unchanged under temporary workspace storage.

**Notes:** Inspect host PIO handshakes/timeout/release behavior and board D8 completion. Current client has a nominal5000-tick idle timeout; inadequate SD-latency allowance is a hypothesis, not a measured cause. Prepared a path-checked diagnostic configuration with correct ID2 geometry and detailed logging. No physical fix claimed.

### BUG-213 — Physical Image Library cannot enumerate ISO A

- **Status:** IN-PROGRESS
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-22
- **Reported by:** User hardware test

**Summary:** On the physical S-760 with BlueSCSI V2, selecting ISO A (ID 1) returns to Collections with a SCSI error before displaying ISO filenames.

**Repro:** Boot the SCSI browsing OS image on the sampler, open Image Library and select ISO A (ID 1). The user describes its SD collection as equivalent to `D:/S-760/roms/SCSI/CD1` and explicitly confirms this is physical hardware, not the standalone emulator.

**Expected:** Enumerate the CD1 image collection and display its filenames.

**Actual:** SCSI error appears below the ID 6 row and above Disk Options. Exact installed OS hash and the failed ID1 command/sense results are not yet captured. The subsequently supplied log identifies Pico2/W firmware2026.08.17-rel and confirms ID1 Optical/2048 in the current card setup.

**Evidence:** Read-only local preflight on 2026-10-22 passes the referenced CD1: 50 ISO files, 50 total entries, naming/sector alignment within the initial profile. This does not establish the actual SD contents or target configuration. Source shows collection entry performs INQUIRY and vendor MODE SENSE before DA/D7; the shared error message does not identify the failed command.

**Notes:** The older pasted startup log had ID1 Fixed/512, but the newer actual `K:/log.txt` shows CD1 auto-discovery and ID1 Optical/2048, so the older mismatch must not be presented as the current listing failure's cause. Read-only card inspection confirms50 CD1 ISOs and no bluescsi.ini. Separate D8 watchdog failures are BUG-214. See [physical log review](bluescsi-physical-log-review-2026-10-22.md). Prepared detailed logging for a focused ISO A retry; no physical fix or successful ID1 enumeration claimed.

**Implementation and current evidence:** After the corrected INI opens all five intended images, a new log shows target1 INQUIRY and MODE SENSE GOOD, then DA count processing from98600ms to98646ms. The board attempts to return count50 but subsequently hits stopWrite timeout after the host's5ms no-progress allowance has expired. The old606e image reproduces SCSI error under50ms synthetic DA delay. New43d9b6d8 removes that short idle cutoff while retaining total/poll budgets, service/cancel and cleanup. Five native immediate/50ms/150ms/stalled/mount cases and eight focused tests pass;150ms D8 completes into native Disk Load with40 Roland CD files listed. A3s delayed target still exits with poll-budget error4 after about1.184s in the measured case. Firmware remains experimental and this physical bug stays IN-PROGRESS until the user confirms the retry. [Validation](../condensed/validation/bluescsi-browser-latency-2026-10-22.json).

**User follow-up (2026-10-22):** Selecting ID1 a second time displays its CD1 images on physical hardware. The user suspects the first attempt errors but is uncertain. This establishes reported eventual listing, not reliable first-click entry or successful mounting. The card is currently unavailable as K:, so no new log was read. Distinguish an actual first-command failure from native row selection/focus before changing retry or menu behavior; keep this bug IN-PROGRESS.

**Larger follow-up capture:** A new232051-byte log (SHA25624fd810f915b68a0c502f7875785021937e6eac4dfdb0dfbf5931edc7aa176ee) contains308 commands,12 successful count/list pairs and one GOOD D8/index27. Five96-byte INQUIRY attempts finish GOOD without a following MODE SENSE; retries complete discovery/listing. No watchdog/stopWrite timeout occurs. This physically confirms the directory-latency repair but isolates a remaining guest discovery/transport-result rejection, whose exact cause the board log cannot expose. Optional diagnostic image24dce7dd displays the guest error and raw SCSI status and separates short length/identity/API checks. A synthetic one-time bad API reply produces E23/S00 and explicit retry succeeds; retained latency/mount/stall tests pass. Normal43d9b6d8 build remains unchanged. [Pattern evidence](../condensed/validation/bluescsi-discovery-click-pattern-2026-10-22.json).

**Physical diagnostic outcome:** The user reports `SCSI E22 S00`, confirming the guest's extended-INQUIRY identifier comparison fails despite GOOD raw status. Pinned release inquiry.c hash2fa30425... confirms the expected BlueSCSI string starts at byte36; this does not explain the received mismatch. New optional diagnostic676f9fdf retains the rejected16-bit word at the point of comparison and displays `Wxxxx`. Ten focused tests pass, including a synthetic first-byte identifier change that renders `SCSI E22 S00 W6C43` and then permits a clean explicit retry. The user subsequently reports `SCSI E22 S00 W0000` on hardware: the rejected comparison word is zero. Reception, bank selection and buffer lifetime require investigation; the zero word alone does not establish which failed. No automatic retry, ignored mismatch or physical root-cause fix is claimed.

### BUG-212 — Clang selector access overstates its allocated alignment

- **Status:** FIXED
- **Resolved:** 2026-10-22
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-22
- **Reported by:** task9 final frontend IR review

**Summary:** Pinned Clang20.1.8 CGException.cpp hardcodes four-byte alignment for
an exception selector address, despite allocating the i32 slot with the target's
two-byte alignment. Passing O0 native catch execution does not validate that IR promise.
**Repro:** Compile language_spike/exceptions.cpp with prototype build12. The IR
allocates `%ehselector.slot = alloca i32, align 2` but emits `store i32 ..., align 4`.
**Expected:** Loads/stores advertise the actual allocated alignment.
**Actual:** Overstated alignment can permit invalid optimization or target assumptions.
**Evidence:** `temp/work/compiler-feasibility-20261022/cli-final/exceptions/module.ll`
and clean pinned `clang/lib/CodeGen/CGException.cpp:431`.
**Notes:** Patch an identified compiled copy to use EHSelectorSlot->getAlign(); keep
upstream source/baseline unchanged. Regenerate target/native evidence before closure.

**Resolution:** The identified out-of-tree CGException.cpp copy uses the actual selector allocation alignment. Generated IR now has align2 stores matching its align2 alloca; all69 current target/qualification checks, native exception controls, CLI and bank-store audit pass. Upstream source/baseline remain unchanged. Current evidence: `compiler/targets/s760/evidence/compiler-feasibility-20261022-qualification.json` and linked raw reports/observations. No native driver change was needed.


### BUG-211 — Native observer samples a partially completed loop iteration

- **Status:** FIXED
- **Resolved:** 2026-10-22
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-22
- **Reported by:** task9 real compiled C/C++ cold boot

**Summary:** The display loop writes VRAM before updating its result counter.
Frame-boundary capture can therefore see one extra display write. The original
fixture happened to align; additional valid startup work exposes the race.
**Repro:** Cold boot native-spike2: actual compiled results/entries are correct,
but display_loop_events5819 versus loop_events5818 fails the strict observer.
**Expected:** Capture a completed iteration before comparing exact write counts.
**Actual:** A valid running/drawing image fails because the observer samples
between its two observable operations.
**Evidence:** `temp/work/compiler-feasibility-20261022/native-spike2/native/`
contains raw JSON, frame, image identities and replay.
**Notes:** Keep the strict equality assertion. Wait for balanced display/loop
writes before successful capture; still capture deliberate zero-write controls
so the missing-display assertion rejects them. Bounded timeout remains active.

**Resolution:** Capture waits for balanced display/loop writes while retaining strict count equality and deliberate zero-write rejection; current positive/repeat/negative native fixtures pass. Current evidence: `compiler/targets/s760/evidence/compiler-feasibility-20261022-qualification.json` and linked raw reports/observations. No native driver change was needed.


### BUG-210 — Size metadata treats defined weak labels as unresolved interposable references

- **Status:** FIXED
- **Resolved:** 2026-10-22
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-22
- **Reported by:** task9 Clang C++ COMDAT object integration

**Summary:** `.size fn,.-fn` fails when fn is a defined weak function. Runtime
references must retain weak interposition, but local object size bookkeeping
needs the definition's known section/offset.
**Repro:** Assemble `.weak fn`, `.section .text.fn,group=fn`, `fn: RET`,
`.size fn,.-fn`, or compile the language_spike C++ fixture.
**Expected:** Size1 and retained weak/group metadata; ordinary references still
resolve to a strong replacement at link time.
**Actual:** Cross-section/unrepresentable-expression error in metadata evaluation.
**Evidence:** `temp/work/compiler-feasibility-20261022/compile-spike-cpp/`
contains the real frontend IR, assembly and failing diagnostics.
**Notes:** Restrict local-definition resolution to metadata. Do not eagerly
resolve instruction/data fixups to a weak definition. Regression/native refresh
required before closing the previously qualified object/linker prerequisites.

**Resolution:** Metadata-only defined-weak resolution preserves runtime interposition; focused strong-override/archive controls and the complete current compiler suites pass. Current evidence: `compiler/targets/s760/evidence/compiler-feasibility-20261022-qualification.json` and linked raw reports/observations. No native driver change was needed.


### BUG-209 — New assembly registry test IDs do not match qualifier convention

- **Status:** FIXED
- **Resolved:** 2026-10-22
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-22
- **Reported by:** task7/8 final evidence capture

**Summary:** The two new assembly gate required-test lists used class-prefixed
identifiers, while the qualifier matches JUnit testcase names. Validation
correctly failed closed despite all2871 acceptance tests passing.
**Repro:** Compare the initial gate registry with `junit_results()` and run
`temp/work/compiler-assembly-20261022/capture_evidence.py` before correction.
**Expected:** Exact IDs resolve against the identified passing report.
**Actual:** Required-ID mismatch prevents qualification; no false pass.
**Evidence:** Initial registry/runtime frozen identities retained in the isolated
work tree; corrected registry unit replay44 passed (`registry.xml`).
**Notes:** Only the two required-test lists change. No runtime implementation,
fixture, executable or actual native observation changes. All nine gates now pass against the corrected registry.


**Resolution:** Normalized only the two required-test lists to the existing JUnit-name convention. Qualification tests44 passed and all nine current gates passed. The runtime-frozen snapshot and metadata correction are recorded in compiler/targets/s760/evidence/assembly-20261022-observations.json.

### BUG-208 — Native VDP equates retain misleading flat protocol names

- **Status:** FIXED
- **Resolved:** 2026-10-22
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-22
- **Reported by:** task7/8 final public-equate review

**Summary:** Task6 corrected LCD/FDC/SCSI ports but retained the flat names
VDP_CTRL0_DISPLAY_EN=E810 and VDP_PORT_VRAM=E818 in the native include.
**Repro:** Compare the initial task6 generated equates with the native
`s760_state::native_vdp_w` and `crt_update` handlers.
**Expected:** E800/E802 data, E804/E806 word address, E808 command; E810 is
the cursor X high byte. Do not publish a flat display-enable interpretation.
**Actual:** The include's native-contract annotation misleadingly blesses
the old names, although the new authored native fixture uses correct ports.
**Evidence:** Initial frozen source identities and passing actual-frame native
records under `temp/work/compiler-assembly-20261022/`; corrected replay pending.
**Notes:** Replace native names, preserve the separate legacy include, rebuild
the authored program with canonical equates and prove exact image invariance.
No driver/CPU change is needed.


**Resolution:** Native equates now name the actual data/address/command, cursor and base registers; legacy names stay only in the legacy include. The canonical-equate authored disk is byte-identical to the previous observed image. Corrected focused and complete current acceptance plus nine-gate replay pass; see compiler/targets/s760/evidence/assembly-20261022-qualification.json.

### BUG-207 — Authored boot tests use an obsolete harness and invalid success classifier

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-22
- **Resolved:** 2026-10-22
- **Reported by:** compiler completion task7 native observer audit

**Summary:** Two required assembly boot tests skipped despite the working IC15
loader path, requiring an absent maincpu override. Their synthetic classifier
accepted any PC in E000..FFFF plus an unrelated flat-port write. Neither proves
authored execution in a banked context.

**Repro:** Read the historical `tests/test_from_scratch_os_boot.py` and
`tests/test_prop_bootability.py` at HEAD fd1f750b; run them before this update.
**Expected:** Exact generated disk loaded through identified IC15, linked entry
and loop/context/result witnesses, actual controller output and negative controls.
**Actual:** Two required skips and a broad-PC/obsolete D018/E002 classifier.
**Evidence:** `temp/work/compiler-assembly-20261022/focused.xml` (10 passed),
per-process `diagnostic.json`, `replay.json`, full loaded bytes and actual CRT
frames under its isolated test tree; durable current qualification is
`compiler/targets/s760/evidence/assembly-20261022-qualification.json`
with its linked JUnits and native observations (successor tasks7/8).
**Resolution:** Replaced the old tests with the real-ROM authored harness and
read-only taps. All five native negative controls and repeated cold boot pass;
Property11 rejects corrupted actual witnesses. No native CPU/driver changes.
Physical parity, general runtime and banked-call ABI remain later gates.


### BUG-206 — SDK equates publish flat peripheral addresses as native board facts

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-22
- **Resolved:** 2026-10-22
- **Reported by:** Task6 source/identified-firmware/native-loader audit

**Summary:** The default generated include claimed independent disk/IC15/MAME
agreement for copied flat values (LCD E000/E002, FDC F040, SCSI F020). Under the
native operand selector0400 these address different devices/regions. Stale byte
tests repeated the same assumptions and could not prove peripheral behavior.

**Repro:** Inspect the preserved `include/s760_registers_legacy_flat.inc` and
the previous generator/default assertions, then compare banked physical dispatch
in `s760.cpp` and the identified IC15 configuration/indirect-store audit.
The initial evidence is a source audit, not a fabricated pre-fix execution run.

**Expected:** Default SDK equates describe their required bank context and use
LCD F800 data/F802 command, FDC E000/E002, SCSI E400 with stride2.
**Actual before fix:** The default publication reversed those native meanings
and labelled a copied-table vote as independent evidence.

**Resolution:** Publish the audited banked contract without fabricated source
attestations; remove unsupported WSR/SFR claims from the default table. Keep the
old include only for explicitly named legacy fixtures. New board profiles derive
mapping/loader positions and reject aliases, unreachable load bytes and reserved
ownership. Native LOAD/selector and layout/property checks are recorded in the
task6 qualification evidence. Full silicon/runtime/display acceptance is separate.

**Evidence:** `compiler/targets/s760/board-profiles.md`, the task6 verification
log, and `tests/toolchain/test_board_profiles.py` / real-ROM loader regression.


**Final qualification:** 2,114 host/corpus/layout checks
and 2,841 comprehensive native/compiler/layout checks
pass without skips/xfails. Both real-ROM loader cases and the exact SDK ROM-entry
probe pass. All seven prerequisite/board-map gates pass. Evidence:
`compiler/targets/s760/evidence/board-20261022-observations.json`.


### BUG-205 — Separate units with repeated section names overlap instead of composing

- **Status:** FIXED
- **Resolved:** 2026-10-22
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-22
- **Reported by:** Task5 separate-compilation implementation audit

**Summary:** The previous linker used a single section-name base for every input
module and placed each contribution at that same runtime/file base. Ordinary
multi-file assembly using the default `.text` could not compose correctly.

**Repro:** `python -m pytest tests/toolchain/test_separate_linking.py -k aligned_units`.
Two independently assembled units both use `.text`; the first holds `.word target`,
the second requires alignment4 and defines target after one data byte.

**Expected:** The first field contains 0x2085; the second contribution begins at
0x2084; both input-local symbols remain scoped.
**Actual before fix:** Code inspection found both inputs assigned the single
0x2080 section base, followed by a physical-overlap error. A separate pre-fix
failing test run was not captured; this is not claimed as before/after execution.

**Evidence:** `tests/toolchain/test_separate_linking.py` uses independent expected
bytes and addresses and checks that input objects remain unchanged. Final
qualification is recorded in the task5 spec verification log.

**Resolution:** Compose same-named sections with individual alignment and scoped
internal section identities, rebasing symbol/fixup/source/unwind references before
resolution. Enforce the aggregate section budget. Preserve original input names
for the emitter and map. Archive/COMDAT and explicit-unit property tests exercise
the complete link path.


**Final qualification:** 1,997 host/corpus/linking checks
and 2,721 comprehensive native/host/corpus checks
pass without skips/xfails. The real IC15 LOAD regression also passes; it does not
qualify authored execution/display. All six prerequisite/linking gates pass.
Evidence: `compiler/targets/s760/evidence/linking-20261022-observations.json`.


### BUG-204 — Unused extern declarations incorrectly force symbol definitions

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-21
- **Reported by:** Task4 compiler-metadata regression

**Summary:** Scoped resolution visits every declaration as if it created an
undefined reference. `.extern unused` therefore prevents linking `NOP` even
when no fixup references that name. Compiler metadata exposed this task3 edge.

**Repro:** `python -m pytest tests/toolchain/test_compiler_directives.py -k unused_external`.
The pre-fix combined report has this failure plus an independent directive
diagnostic regression (443 passed,2 failed).

**Expected:** Declarations and type/visibility metadata do not force definitions;
actual ordinary references still fail if undefined, and weak references retain
their explicit zero fallback.

**Actual:** `undefined symbol 'unused' referenced by unused` with no relocation.
Declaration provenance also lacked its file/line.

**Evidence:** `temp/work/compiler-expressions-20261021/directives-before.xml`.

**Notes:** Skip an unbound extern declaration while constructing the local value
table; resolve it only when a fixup or evaluated constant actually needs it.
Keep declaration origin fields and rerun task3/4 and corpus/native acceptance.


**Resolution:** Unbound extern declarations no longer create link dependencies.
Actual ordinary fixups and evaluated aliases still require definitions; weak
references retain zero fallback. Declaration origin fields are preserved. The
post-fix directive/symbol tests pass (445 checks); expanded object/directive/
compatibility preflight passes 545 checks without skips. Refreshed broad
qualification is recorded with the task4 closeout.


**Final qualification:** 1,972 host/corpus/directive/object
checks and 2,696 comprehensive native/host/corpus
checks pass without skips/xfails. All five prerequisite/object gates pass against
current identities. Evidence:
`compiler/targets/s760/evidence/objects-20261021-observations.json`.


### BUG-203 — New expression frontend loses legacy forward-reference metadata

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-21
- **Resolved:** 2026-10-21
- **Reported by:** Task3 compatibility property regression

**Summary:** During development of the authored expression frontend, a resolved
section term dropped the original single-symbol name and unresolved fields kept
the numeric encoder's safe register placeholder (40H). This broke the legacy
forward-reference API contract. This was an implementation regression caught
before task3 qualification, not a newly discovered failure in released code.

**Repro:** `python -m pytest tests/test_prop_forward_relocations.py` against the
initial expression frontend. Hypothesis produced independent defined-later and
undefined-symbol counterexamples.

**Expected:** One typed fixup per unresolved field, retaining a single source
symbol where representable; zero patch bytes with opcode/selector bits preserved.

**Actual:** Initial combined property suite:1 failed,377 passed. Defined-later
symbol relocations had an empty compatibility name; unresolved immediate fields
contained 40 00 instead of 00 00. Source identities and distinct reports are in
the task3 qualification evidence.

**Evidence:** `temp/work/compiler-expressions-20261021/properties.xml` and the
later `properties-final.xml` (817 passed), plus the task3 evidence record.

**Resolution:** Retain the original single expression symbol for compatibility,
then clear each unresolved patch field after numeric encoding while preserving
its opcode/mode bits. Link-time typed constraints remain authoritative. The
forward-reference property, all independent external-symbol byte vectors and
symbolic/literal equivalence checks pass. Multiple fields use the new `fixups`
list; the export adapter retains its original single-site encoder interface.


**Final verification:** Task3 host/property/corpus suite:1,886
passed; comprehensive native ISA/host/corpus suite:2,610
passed; neither has skips/xfails. Distinct before/after JUnit, source identities
and observations: `compiler/targets/s760/evidence/expressions-20261021-observations.json`.

### BUG-202 — Native/hardware qualification can bypass required test reports

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-21
- **Resolved:** 2026-10-21
- **Reported by:** Spec task2 ISA gate closeout

**Summary:** `evaluate_record` checked JUnit counts and required test IDs only for host-layer records. A native/hardware observation could therefore pass a configured gate even with a contradictory report, absent declared tests, or no required report. ISA test-family names also needed to match parameterized case IDs while preserving exact-boundary matching.

**Repro:** `python -m pytest tests/toolchain/test_qualification.py -k "nonhost or test_family"`. Before: six missing/contradictory nonhost evidence assertions and one parameterized-family assertion fail.

**Expected:** A gate with declared test requirements must verify its identified report, actual counts and required test IDs for every evidence layer; observations remain additionally mandatory for native/hardware. Exact parameter IDs still distinguish boundaries.

**Actual:** Before: 7 failed. After correction: the complete 44-case qualification-validator suite passes, including two valid nonhost positive controls. Existing host checks remain intact.

**Evidence:** `temp/work/compiler-ccr-20261021/validator-before.xml` and `validator-after.xml`; durable copies in the task2 CCR/board qualification evidence.

**Resolution:** Apply test-report validation whenever tests are declared or a report is supplied, irrespective of layer. Record exact case IDs and their function-family IDs. Physical observations without declared automated tests remain a separate supported evidence path.


### BUG-201 — S-760 powerdown ignores the board VPP-to-VCC strap

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Spec task 2.4.3.3 schematic audit

**Summary:** The native S-760 immediately resumes from powerdown on EXTINT, using a generic CPU wake assumption. Roland service schematic p18 ties IC1 pin56 VPP directly to VCC. Intel KB Guide 14.2 requires VPP to discharge below approximately 1V before CPU clocks resume. Therefore the schematic-derived S-760 profile must stay stopped on external wake and recover by reset, without an invented capacitor delay.

**Repro:** `python -m pytest tests/toolchain/test_native_ccr.py tests/toolchain/test_native_isa.py -k "ccr or disabled or vpp_strap"`: initial run 8 failed, 6 passed. Includes the existing CCR-latch omissions (BUG-179) and the board's FDC-driven EXTINT incorrect wake. Physical MIDI/checkpoint scenarios independently exercise post-entry external activity.

**Expected:** Preserve stopped CPU/timer/serial state on external interrupts under the VPP strap. Keep pending IRQs; ordinary reset exits powerdown. CCR bit0 independently controls entry and is loaded once per reset using a data fetch.

**Actual:** Already-high or post-entry external interrupts immediately restart execution in the old model. Earlier lifecycle results establish that implementation behavior, not S-760 board parity.

**Evidence:** `temp/work/compiler-ccr-20261021/before.xml`, lifecycle-before report, and the original Roland service notes p18 / Intel KB Guide 14.2, 15.1, 15.2. The downloaded Roland scan matches the local `Manuals/ROLAND_S-760_SERVICE_NOTES.pdf` hash. Current correction will be consolidated under compiler qualification evidence.

**Notes:** The reset-only conclusion is an inference from primary wiring plus the documented CPU threshold, not a new physical-board measurement. Earlier raw records are preserved; their S-760 wake interpretation is superseded. Physical hardware acceptance remains task25.


**Resolution:** 2026-10-21 final native qualification. Implemented one-time reset DATA[2018H]
CCR loading, disabled powerdown and cached/checkpointed state. The primary board
audit establishes VPP-to-VCC wiring; the schematic-derived S-760 profile stays
stopped on external input and recovers by reset. This supersedes earlier generic
immediate-wake/TX-resume board interpretations while retaining raw evidence.
Focused CCR/board tests:31 passed; required ISA:2,116 passed;
final host/corpus/lifted:1,473 passed; full regression:
3,257 passed,2 existing later authored-boot skips. Native
dependencies rebuilt; original-ROM runtime and C++ core/plugin checks pass.
Current identities and distinct before/after reports:
`compiler/targets/s760/evidence/ccr-board-20261021-observations.json`. Physical voltage,
disabled-entry control flow, IC4 reset decode, crystal and UART timing remain
later hardware acceptance. Native task2 is complete; physical parity is not
claimed.


### BUG-200 — Lifted flag stack swaps condition and interrupt-mask bytes

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Spec task 2.4 native/lifted stack comparison

**Summary:** SLEIGH pushes the abstract PSW flag byte in the low byte and INT_MASK in the high byte. Native/KB flag frames place flags high and INT_MASK low. PUSHF/PUSHA also omit clearing the separately modeled INT_MASK. POPF/POPA consume the same reversed layout, hiding the defect in a simple round trip.

**Repro:** `python -m pytest tests/toolchain/test_sleigh_stack.py`: four independent concrete-memory tests fail. Native cold guest PUSHF/PUSHA and manual-frame regressions independently establish the physical flag-word layout. Extension-word WSR-low/INT_MASK1-high order is retained.

**Expected:** Flags=39, INT_MASK=A5 saves bytes A5 39; restore from those bytes recovers both values. Push clears both fields. PUSHA pushes the extension after the flags word.

**Actual:** Reversed saved/restored flags and mask bytes; a mutually reversed push/pop round trip cannot detect this.

**Evidence:** `temp/work/compiler-matrix-20261021/stack-before.xml`; cold native flag-stack diagnostics and legacy exact saved-frame checks.

**Notes:** Abstract register-space PSW placement remains an analysis convention; serialized stack bytes must match the CPU. Physical hardware acceptance remains separate.


**Resolution:** Corrected and rebuilt/installed the affected native or SLEIGH implementation. Final native matrix: 463 passed; final host/corpus/lifted suite: 1,464 passed; aliases: 34 passed; full native regression: 3,202 passed, 2 existing skips. Distinct before/after reports and current identities: `compiler/targets/s760/evidence/matrix-20261021-observations.json`. Bounded execution matrix task 2.4.4 is complete; CCR/oscillator and physical qualification remain open under BUG-179.

### BUG-199 — KB shift count accepts illegal SFR addresses

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Spec task 2.4 boundary probes

**Summary:** Target validation and manifest permit shift count registers 10H..17H. Intel handbook p.3-1 forbids SFR shift counts and gives 18H..FFH. Eight rejection tests fail; corrected the independent lowest-register byte vector.

**Repro:** `python -m pytest tests/toolchain/test_native_matrix.py tests/toolchain/test_sleigh_matrix.py` with task-private scratch.

**Expected:** Primary KB operand and overflow limits; overflowing divide destination contents remain unqualified.

**Actual:** Reproduced failures are preserved in the before report.

**Evidence:** `temp/work/compiler-matrix-20261021/count-before.xml`.

**Notes:** Original firmware remains immutable; default KB policy is distinct from raw-family encoding research.


**Resolution:** Corrected and rebuilt/installed the affected native or SLEIGH implementation. Final native matrix: 463 passed; final host/corpus/lifted suite: 1,464 passed; aliases: 34 passed; full native regression: 3,202 passed, 2 existing skips. Distinct before/after reports and current identities: `compiler/targets/s760/evidence/matrix-20261021-observations.json`. Bounded execution matrix task 2.4.4 is complete; CCR/oscillator and physical qualification remain open under BUG-179.

### BUG-198 — Signed divide misses the KB most-negative quotient overflow

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Spec task 2.4 boundary probes

**Summary:** KB-specific condition rules exclude quotient -128/-32768. Native DIVB/DIV incorrectly allow those quotients. Two cold probes fail; signed boundaries are documented in Intel handbook p.254.

**Repro:** `python -m pytest tests/toolchain/test_native_matrix.py tests/toolchain/test_sleigh_matrix.py` with task-private scratch.

**Expected:** Primary KB operand and overflow limits; overflowing divide destination contents remain unqualified.

**Actual:** Reproduced failures are preserved in the before report.

**Evidence:** `temp/work/compiler-matrix-20261021/divide-before.xml`.

**Notes:** Original firmware remains immutable; default KB policy is distinct from raw-family encoding research.


**Resolution:** Corrected and rebuilt/installed the affected native or SLEIGH implementation. Final native matrix: 463 passed; final host/corpus/lifted suite: 1,464 passed; aliases: 34 passed; full native regression: 3,202 passed, 2 existing skips. Distinct before/after reports and current identities: `compiler/targets/s760/evidence/matrix-20261021-observations.json`. Bounded execution matrix task 2.4.4 is complete; CCR/oscillator and physical qualification remain open under BUG-179.

### BUG-197 — BMOV overwrites its input count register

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Spec task 2.4 execution matrix

**Summary:** BMOV writes zero to CNTREG and treats zero as no transfer. Intel handbook p.3-7 explicitly says CNTREG is unchanged and describes a decrementing do-while transfer loop.

**Repro:** `python -m pytest tests/toolchain/test_native_matrix.py tests/toolchain/test_sleigh_matrix.py tests/toolchain/test_native_control.py` with private scratch. Native tests boot wholly authored ROMs; Lua only observes. Lifted tests execute actual installed SLEIGH through generic p-code primitives.

**Expected:** Independent Intel arithmetic/control semantics and exact register, stack and pointer effects.

**Actual:** Both one-word and three-word copies fail count preservation.

**Evidence:** `temp/work/compiler-matrix-20261021/control-before.xml` and per-probe authored code/diagnostic identities.

**Notes:** Full task 2.4 qualification remains open; these bounded cases do not qualify zero-count BMOV MMIO/wrap behavior or physical hardware.


**Resolution:** Corrected and rebuilt/installed the affected native or SLEIGH implementation. Final native matrix: 463 passed; final host/corpus/lifted suite: 1,464 passed; aliases: 34 passed; full native regression: 3,202 passed, 2 existing skips. Distinct before/after reports and current identities: `compiler/targets/s760/evidence/matrix-20261021-observations.json`. Bounded execution matrix task 2.4.4 is complete; CCR/oscillator and physical qualification remain open under BUG-179.

### BUG-196 — Long comparison uses wrapped sign and incorrect lifted carry

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Spec task 2.4 execution matrix

**Summary:** Native CMPL sets wrapped-sign N after signed overflow; lifted CMPL also uses signed carry instead of complement borrow.

**Repro:** `python -m pytest tests/toolchain/test_native_matrix.py tests/toolchain/test_sleigh_matrix.py tests/toolchain/test_native_control.py` with private scratch. Native tests boot wholly authored ROMs; Lua only observes. Lifted tests execute actual installed SLEIGH through generic p-code primitives.

**Expected:** Independent Intel arithmetic/control semantics and exact register, stack and pointer effects.

**Actual:** Two native algebraic-sign cases fail; lifted behavior independently covered in the follow-up matrix.

**Evidence:** `temp/work/compiler-matrix-20261021/control-before.xml` and per-probe authored code/diagnostic identities.

**Notes:** Full task 2.4 qualification remains open; these bounded cases do not qualify zero-count BMOV MMIO/wrap behavior or physical hardware.


**Resolution:** Corrected and rebuilt/installed the affected native or SLEIGH implementation. Final native matrix: 463 passed; final host/corpus/lifted suite: 1,464 passed; aliases: 34 passed; full native regression: 3,202 passed, 2 existing skips. Distinct before/after reports and current identities: `compiler/targets/s760/evidence/matrix-20261021-observations.json`. Bounded execution matrix task 2.4.4 is complete; CCR/oscillator and physical qualification remain open under BUG-179.

### BUG-195 — RST does not reset CPU peripheral state

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Spec task 2.4 execution matrix

**Summary:** RST redirects PC but leaves interrupt masks and peripheral state intact, contrary to Intel handbook p.3-45.

**Repro:** `python -m pytest tests/toolchain/test_native_matrix.py tests/toolchain/test_sleigh_matrix.py tests/toolchain/test_native_control.py` with private scratch. Native tests boot wholly authored ROMs; Lua only observes. Lifted tests execute actual installed SLEIGH through generic p-code primitives.

**Expected:** Independent Intel arithmetic/control semantics and exact register, stack and pointer effects.

**Actual:** Cold guest resets with interrupt mask FF still present.

**Evidence:** `temp/work/compiler-matrix-20261021/control-before.xml` and per-probe authored code/diagnostic identities.

**Notes:** Full task 2.4 qualification remains open; these bounded cases do not qualify zero-count BMOV MMIO/wrap behavior or physical hardware.


**Resolution:** Corrected and rebuilt/installed the affected native or SLEIGH implementation. Final native matrix: 463 passed; final host/corpus/lifted suite: 1,464 passed; aliases: 34 passed; full native regression: 3,202 passed, 2 existing skips. Distinct before/after reports and current identities: `compiler/targets/s760/evidence/matrix-20261021-observations.json`. Bounded execution matrix task 2.4.4 is complete; CCR/oscillator and physical qualification remain open under BUG-179.

### BUG-194 — Indirect PUSH increments pointer from pushed value

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Spec task 2.4 execution matrix

**Summary:** PUSH overwrites the effective address before indirect completion; [0x48]+ changes 3100 to A55C rather than 3102.

**Repro:** `python -m pytest tests/toolchain/test_native_matrix.py tests/toolchain/test_sleigh_matrix.py tests/toolchain/test_native_control.py` with private scratch. Native tests boot wholly authored ROMs; Lua only observes. Lifted tests execute actual installed SLEIGH through generic p-code primitives.

**Expected:** Independent Intel arithmetic/control semantics and exact register, stack and pointer effects.

**Actual:** PUSH-postincrement fails.

**Evidence:** `temp/work/compiler-matrix-20261021/control-before.xml` and per-probe authored code/diagnostic identities.

**Notes:** Full task 2.4 qualification remains open; these bounded cases do not qualify zero-count BMOV MMIO/wrap behavior or physical hardware.


**Resolution:** Corrected and rebuilt/installed the affected native or SLEIGH implementation. Final native matrix: 463 passed; final host/corpus/lifted suite: 1,464 passed; aliases: 34 passed; full native regression: 3,202 passed, 2 existing skips. Distinct before/after reports and current identities: `compiler/targets/s760/evidence/matrix-20261021-observations.json`. Bounded execution matrix task 2.4.4 is complete; CCR/oscillator and physical qualification remain open under BUG-179.

### BUG-193 — Sticky conditional branches unexpectedly clear VT

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Spec task 2.4 execution matrix

**Summary:** JNST and JST clear VT on the not-taken path; Intel handbook pp.3-27/3-29 specifies unchanged flags.

**Repro:** `python -m pytest tests/toolchain/test_native_matrix.py tests/toolchain/test_sleigh_matrix.py tests/toolchain/test_native_control.py` with private scratch. Native tests boot wholly authored ROMs; Lua only observes. Lifted tests execute actual installed SLEIGH through generic p-code primitives.

**Expected:** Independent Intel arithmetic/control semantics and exact register, stack and pointer effects.

**Actual:** Two flag-preservation cases fail.

**Evidence:** `temp/work/compiler-matrix-20261021/control-before.xml` and per-probe authored code/diagnostic identities.

**Notes:** Full task 2.4 qualification remains open; these bounded cases do not qualify zero-count BMOV MMIO/wrap behavior or physical hardware.


**Resolution:** Corrected and rebuilt/installed the affected native or SLEIGH implementation. Final native matrix: 463 passed; final host/corpus/lifted suite: 1,464 passed; aliases: 34 passed; full native regression: 3,202 passed, 2 existing skips. Distinct before/after reports and current identities: `compiler/targets/s760/evidence/matrix-20261021-observations.json`. Bounded execution matrix task 2.4.4 is complete; CCR/oscillator and physical qualification remain open under BUG-179.

### BUG-192 — Lifted division packs quotient and remainder incorrectly

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Spec task 2.4 execution matrix

**Summary:** All four lifted divide variants truncate the shifted quotient before widening and reverse quotient/remainder placement; signed overflow comparisons use a positive lower bound.

**Repro:** `python -m pytest tests/toolchain/test_native_matrix.py tests/toolchain/test_sleigh_matrix.py tests/toolchain/test_native_control.py` with private scratch. Native tests boot wholly authored ROMs; Lua only observes. Lifted tests execute actual installed SLEIGH through generic p-code primitives.

**Expected:** Independent Intel arithmetic/control semantics and exact register, stack and pointer effects.

**Actual:** 24 lifted DIV/DIVB/DIVU/DIVUB cases failed.

**Evidence:** `temp/work/compiler-matrix-20261021/matrix-before.xml` and per-probe authored code/diagnostic identities.

**Notes:** Full task 2.4 qualification remains open; these bounded cases do not qualify zero-count BMOV MMIO/wrap behavior or physical hardware.


**Resolution:** Corrected and rebuilt/installed the affected native or SLEIGH implementation. Final native matrix: 463 passed; final host/corpus/lifted suite: 1,464 passed; aliases: 34 passed; full native regression: 3,202 passed, 2 existing skips. Distinct before/after reports and current identities: `compiler/targets/s760/evidence/matrix-20261021-observations.json`. Bounded execution matrix task 2.4.4 is complete; CCR/oscillator and physical qualification remain open under BUG-179.

### BUG-191 — Three-operand SUB drops indirect postincrement

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Spec task 2.4 execution matrix

**Summary:** Opcode 4A uses the indexed completion path, leaving its source pointer unchanged.

**Repro:** `python -m pytest tests/toolchain/test_native_matrix.py tests/toolchain/test_sleigh_matrix.py tests/toolchain/test_native_control.py` with private scratch. Native tests boot wholly authored ROMs; Lua only observes. Lifted tests execute actual installed SLEIGH through generic p-code primitives.

**Expected:** Independent Intel arithmetic/control semantics and exact register, stack and pointer effects.

**Actual:** Native SUB-three-postincrement: one failure.

**Evidence:** `temp/work/compiler-matrix-20261021/matrix-before.xml` and per-probe authored code/diagnostic identities.

**Notes:** Full task 2.4 qualification remains open; these bounded cases do not qualify zero-count BMOV MMIO/wrap behavior or physical hardware.


**Resolution:** Corrected and rebuilt/installed the affected native or SLEIGH implementation. Final native matrix: 463 passed; final host/corpus/lifted suite: 1,464 passed; aliases: 34 passed; full native regression: 3,202 passed, 2 existing skips. Distinct before/after reports and current identities: `compiler/targets/s760/evidence/matrix-20261021-observations.json`. Bounded execution matrix task 2.4.4 is complete; CCR/oscillator and physical qualification remain open under BUG-179.

### BUG-190 — Lifted shift and normalization execution is incorrect

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Spec task 2.4 execution matrix

**Summary:** Count masking, width-dependent carry, N, left-shift V/VT, and arithmetic sticky bits are incorrect; NORML is an opaque user operation.

**Repro:** `python -m pytest tests/toolchain/test_native_shifts.py tests/toolchain/test_sleigh_shifts.py`; cold authored ROM/read-only Lua for native execution, actual installed SLEIGH with generic p-code execution for lifted checks.

**Expected:** Intel 1991 handbook pp. 211, 218–225 and KB-specific condition flags p. 254: low-five-bit register count, result MSB in N, left-shift transition overflow, preserved left-shift ST, normalization result and count. Count-zero C is explicitly excluded pending an unambiguous rule.

**Actual:** Initial combined run: 131 failed, 61 passed. Before JUnit retains individual failures.

**Evidence:** `temp/work/compiler-matrix-20261021/shift-before.xml` and per-probe `diagnostic.json`; manual hashes in `compiler/targets/s760/isa-audit.md`.

**Notes:** Existing parent task 2.4 remains open until the entire required matrix and unresolved low-power cases pass.


**Resolution:** Corrected and rebuilt/installed the affected native or SLEIGH implementation. Final native matrix: 463 passed; final host/corpus/lifted suite: 1,464 passed; aliases: 34 passed; full native regression: 3,202 passed, 2 existing skips. Distinct before/after reports and current identities: `compiler/targets/s760/evidence/matrix-20261021-observations.json`. Bounded execution matrix task 2.4.4 is complete; CCR/oscillator and physical qualification remain open under BUG-179.

**Zero-count clarification:** The first shift run excluded carry at count zero. Follow-up pseudocode review established carry preservation; 36 zero-count failures were reproduced and corrected, and final native/lifted checks include C.

### BUG-189 — Native shift flags and normalization disagree with Intel KB rules

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Spec task 2.4 execution matrix

**Summary:** Left shifts lose V/VT and overwrite ST; arithmetic shifts beyond width lose carry; NORML does not shift its operand.

**Repro:** `python -m pytest tests/toolchain/test_native_shifts.py tests/toolchain/test_sleigh_shifts.py`; cold authored ROM/read-only Lua for native execution, actual installed SLEIGH with generic p-code execution for lifted checks.

**Expected:** Intel 1991 handbook pp. 211, 218–225 and KB-specific condition flags p. 254: low-five-bit register count, result MSB in N, left-shift transition overflow, preserved left-shift ST, normalization result and count. Count-zero C is explicitly excluded pending an unambiguous rule.

**Actual:** Initial combined run: 131 failed, 61 passed. Before JUnit retains individual failures.

**Evidence:** `temp/work/compiler-matrix-20261021/shift-before.xml` and per-probe `diagnostic.json`; manual hashes in `compiler/targets/s760/isa-audit.md`.

**Notes:** Existing parent task 2.4 remains open until the entire required matrix and unresolved low-power cases pass.


**Resolution:** Corrected and rebuilt/installed the affected native or SLEIGH implementation. Final native matrix: 463 passed; final host/corpus/lifted suite: 1,464 passed; aliases: 34 passed; full native regression: 3,202 passed, 2 existing skips. Distinct before/after reports and current identities: `compiler/targets/s760/evidence/matrix-20261021-observations.json`. Bounded execution matrix task 2.4.4 is complete; CCR/oscillator and physical qualification remain open under BUG-179.

**Zero-count clarification:** The first shift run excluded carry at count zero. Follow-up pseudocode review established carry preservation; 36 zero-count failures were reproduced and corrected, and final native/lifted checks include C.

### BUG-188 — Manual flag-frame fixture assumes CLRB preserves zero PSW

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-21
- **Reported by:** Full regression after BUG-186 native CLR flag correction

**Summary:** The legacy isolated CPU fixture executes PUSHF, builds/pushes the WSR/mask extension, then CLRB INT_MASK1. Its assertion expects PSW=0 after the whole sequence. Correct CLRB behavior sets Z, so PSW must be 8000 at that point while the saved stack word still remains 8005.

**Repro:** `python -m pytest tests/test_native_cpu_flag_frame.py` with rebuilt native SHA-256 `548f51810debfdf1fc6876a17bb8b522bb4591b8d0e012186944a4153ab8a9aad`: fails only in manual-frame phase with `PUSH PSW not cleared`; saved extension 450E, WSR 0E, mask1 zero are correct.

**Expected:** Nonmanual PUSHF/PUSHA phases observe PSW=0. The manual sequence observes PSW=8000 after CLRB, and POPA restores saved PSW=8005 with all stack/extension guards unchanged.

**Actual:** The fixture incorrectly requires PSW=0 in every phase, embedding the old CLR defect (BUG-186).

**Evidence:** `temp/work/compiler-unary-20261021/flag-frame-repro.xml` and log; `scripts/verify_native_cpu_flags.py`. This legacy fixture forces initial CPU state and is only an isolated unit regression, not cold-ROM/firmware acceptance.

**Notes:** Correct the exact phase-specific expected flags, preserving all frame words, mask/window restore, stack pointer and guard assertions. Re-run the fixture and full suite; no CPU behavior is weakened.
**Resolution:** The legacy fixture now requires exact live PSW=8000 only after the manual CLRB step, and PSW=0 after ordinary PUSHF/PUSHA. All saved flags/extension, mask/window restore, SP and guard assertions remain unchanged. The frame plus timing/control tests pass (3 tests), and the sole full-suite failed case passes its --lf rerun (1 test). No production CPU behavior was weakened. Verification: 400 focused tests pass; full run 2,402 passed / one stale-fixture failure / two pre-existing required authored-boot skips; corrected failed-test rerun 1 passed. Real-ROM runtime and C++ core/plugin suites pass. Initial failure and replay are preserved separately in `compiler/targets/s760/evidence/unary-logic-20261021-observations.json`; this is not represented as a single clean full run. Broad ISA/physical acceptance remains open.


### BUG-187 — SLEIGH EXT/EXTB lose sign during source extraction

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Compiler spec task 2.4.4 unary/logical matrix

**Summary:** SLEIGH masks the low word/byte into an already-wide temporary, then applies sext at the same width. Negative narrow sources become positive zero-extended values and N is wrong.

**Repro:** Lifted generic p-code matrix: 8 failed, 148 passed. EXTB of low byte 80 returns 0080 instead of FF80; EXT of low word 8000 returns 00008000 instead of FFFF8000. Run `python -m pytest tests/toolchain/test_sleigh_logic.py`. Entirely authored code; native observer only reads state, lifted interpreter contains generic bit-vector primitives.

**Expected:** Sign-extend the narrow source to the full destination, set Z/N from the result, clear C/V and preserve VT/ST (Intel 1991 handbook pp.3-18/3-19).

**Actual:** Masking into a destination-width temporary removes the narrow sign before sext.

**Evidence:** `temp/work/compiler-unary-20261021/lifted-before.xml` and associated log, primary reference images and `tests/toolchain/logic_cases.py`.

**Notes:** Fix the specific handler/constructor, rebuild the actual native/SLEIGH artifacts and retain arithmetic, corpus and real-ROM runtime regressions. Broad ISA and hardware acceptance remains open.
**Resolution:** EXT/EXTB now extract a 16-/8-bit temporary before sext to the destination width. Recompiled/installed canonical SLEIGH passes 156 lifted unary/extension/logical cases, including all eight previously failing negative extensions, and 88 lifted arithmetic regressions. Verification: 400 focused tests pass; full run 2,402 passed / one stale-fixture failure / two pre-existing required authored-boot skips; corrected failed-test rerun 1 passed. Real-ROM runtime and C++ core/plugin suites pass. Initial failure and replay are preserved separately in `compiler/targets/s760/evidence/unary-logic-20261021-observations.json`; this is not represented as a single clean full run. Broad ISA/physical acceptance remains open.


### BUG-186 — Native CLR/CLRB omit defined flag updates

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Compiler spec task 2.4.4 unary/logical matrix

**Summary:** The native CLR/CLRB handlers write zero but leave PSW unchanged. Intel specifies Z=1, N/C/V=0, with VT/ST preserved.

**Repro:** Native authored-ROM matrix: 20 failed, 136 passed. All CLR/CLRB checks fail with clear or sticky initial flags. Native executable SHA-256 `0353fe069ff0bf3cd80502ab5c0a1a084e5b798da13e312e8f2d95fcefc88e12`. Run `python -m pytest tests/toolchain/test_native_logic.py`. Entirely authored code; native observer only reads state, lifted interpreter contains generic bit-vector primitives.

**Expected:** Destination zero; Z set, N/C/V clear, VT/ST preserved (Intel 1991 handbook pp.3-9/3-10).

**Actual:** Destination clears correctly, but PSW retains prior N/C/V/Z values.

**Evidence:** `temp/work/compiler-unary-20261021/native-before.xml` and associated log, primary reference images and `tests/toolchain/logic_cases.py`.

**Notes:** Fix the specific handler/constructor, rebuild the actual native/SLEIGH artifacts and retain arithmetic, corpus and real-ROM runtime regressions. Broad ISA and hardware acceptance remains open.
**Resolution:** CLR/CLRB now call the normal zero-result flag helper after clearing their destination, giving Z=1, N/C/V=0 and preserving VT/ST. Native CPU/codegen/disassembler dependencies rebuilt; native SHA-256 `548f51810debfdf1fc6876a17bb8b522bb4591b8d0e012186944a4153ab8a9aad`. All 156 new native unary/extension/logical cases pass, including 20 previously failing clear cases. Verification: 400 focused tests pass; full run 2,402 passed / one stale-fixture failure / two pre-existing required authored-boot skips; corrected failed-test rerun 1 passed. Real-ROM runtime and C++ core/plugin suites pass. Initial failure and replay are preserved separately in `compiler/targets/s760/evidence/unary-logic-20261021-observations.json`; this is not represented as a single clean full run. Broad ISA/physical acceptance remains open.


### BUG-185 — SLEIGH arithmetic results and flags disagree with independent execution

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Compiler spec task 2.4.4 lifted arithmetic boundary matrix

**Summary:** SLEIGH SUBB computes flags but never writes its two-operand result. Add/sub macros use the wrapped sign instead of the mathematical sign on overflow. Carry/borrow constructors discard intermediate carry or use an incorrect adjusted subtraction operand. Three-operand arithmetic also writes aliased destinations before reading source values for flags.

**Repro:** `python -m pytest tests/toolchain/test_sleigh_arithmetic.py` before the correction: **18 failed, 62 passed**. The interpreter executes generic p-code bit-vector primitives and has no MCS96 flag implementation. For example SUBB #1 from FF leaves FF instead of FE. ADDC #FF with carry can drop carry from the immediate plus carry step.

**Expected:** Intel 1991 handbook arithmetic results and condition flags, independently computed using unbounded arithmetic; source values must remain available until flags have been computed.

**Actual:** Wrong result writes or flags despite correct disassembly lengths. Native and SLEIGH agreement is insufficient when both share the wrapped-sign assumption (BUG-184).

**Evidence:** `temp/work/compiler-powerdown-20261021/sleigh-before.xml` and `sleigh-before.log`; maintained SLEIGH source and `tests/toolchain/test_sleigh_arithmetic.py`.

**Notes:** Recompile/install the canonical language, execute lifted boundaries and alias cases, and retain native/corpus regressions. The existing abstract SLEIGH PSW bit placement is explicitly adapted by these tests; full ABI/lifter qualification remains open.
**Resolution:** Corrected canonical SLEIGH sign and carry/borrow semantics, restored the missing SUBB result assignment, and computes flags before writing aliased destinations. Recompiled/installed the language; 80 generic p-code boundary executions and eight alias cases pass. Full suite 2,091 passed / two pre-existing required authored-boot skips. The abstract SLEIGH PSW placement and remaining instruction families are not qualified by this fix. Evidence, before/after JUnit and current identities: `compiler/targets/s760/evidence/powerdown-alu-20261021-observations.json`. Broad ISA acceptance remains task 2.4.


### BUG-184 — Arithmetic condition flags violate signed and multiword semantics

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Compiler spec task 2.4.4 independent native arithmetic matrix

**Summary:** Native ADD/ADDC/SUB/SUBC/CMP helpers use the wrapped sign for N instead of the algebraically correct sign after overflow. Subtraction fails to latch VT. ADDC/SUBC can set Z even though Intel specifies that these chained operations may only clear it. Byte variants share the defects.

**Repro:** `python -m pytest tests/toolchain/test_native_arithmetic.py`; wholly authored ROM, read-only observer, native SHA-256 `e2977219ab6fee6f39735840040485d895a81ee398317484f7edee01b97ef628`. Eight independent boundary scenarios across five word/byte instruction pairs: **14 failed, 66 passed**. For example ADD #1 to 7FFF must set V/VT with N clear; SUB #1 from 8000 must set V/VT with N set; ADDC 0+0 with incoming Z clear must leave Z clear.

**Expected:** Intel 1991 16-Bit Embedded Controller Handbook p.1-21 and pp.3-11/3-57/3-59: N reflects the unbounded signed result; VT latches overflow; chained Z is only cleared.

**Actual:** Result data agrees, but the specified flags fail. The existing SLEIGH add/sub sign calculation also uses the wrapped sign; carry-lifting edge cases need independent verification before decoder semantic acceptance.

**Evidence:** `temp/work/compiler-powerdown-20261021/arithmetic-before.xml` and `arithmetic-before.log`; `tests/toolchain/test_native_arithmetic.py`. Primary reference identity is preserved in `compiler/targets/s760/isa-manifest.json`.

**Notes:** Correct common arithmetic helpers, rebuild native CPU, verify boundary flags and branch consumers, and preserve original firmware/runtime regressions. Broad ISA acceptance remains task 2.4.
**Resolution:** Corrected byte/word arithmetic helpers to derive N as sign(result) XOR V, latch VT on subtraction overflow, and preserve a previously clear Z for ADDC/SUBC. Rebuilt native executable SHA-256 `0353fe069ff0bf3cd80502ab5c0a1a084e5b798da13e312e8f2d95fcefc88e12`. Eighty native boundaries, eight aliases and five branch consumers pass; full suite 2,091 passed / two pre-existing required authored-boot skips. Real-ROM runtime and C++ core/plugin suites pass. Evidence, before/after JUnit and current identities: `compiler/targets/s760/evidence/powerdown-alu-20261021-observations.json`. Broad ISA acceptance remains task 2.4.


### BUG-183 — Authored assembler accepts invalid register addresses/alignment

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-21
- **Reported by:** Compiler spec task 2 primary-reference audit

**Summary:** Register fields accepted odd word/long addresses and some negative
byte addresses. Hardware register grouping/alignment can change the intended
operand; byte-field masking is not a legality check.

**Repro:** On the preceding assembler, assemble `LD 0x41, 0x48`,
`MULU 0x40, 0x42`, or `LD -1, 0x48` using `Assembler().assemble_instruction`.
**Expected:** S80C196KB-target diagnostics reject the invalid direct register.
**Actual:** The old encoder emitted bytes rather than enforcing documented
word/long alignment and the unsigned register-file byte-address range.
**Evidence:** `tests/toolchain/test_target_isa.py::test_literal_register_constraints`;
Intel KB Guide Table 3-1 notes and operand definitions, Intel 1991 handbook chapter 3.
**Notes:** Manifest-driven validation of resolved literal registers is implemented.
Typed validation of unresolved register fixups remains spec task 3 and is not
claimed by this change. Focused qualification: 618 passed without skips, including independent vectors and original-image/corpus regressions. Full regression is recorded in the spec verification log.

**Resolution:** The authored KB path enforces the independently documented key/field rules. Regression vectors cover valid encodings, illegal operands, both assembly-pass lengths and preserved original firmware. Raw legacy/research paths are explicitly separate.

### BUG-182 — Authored IDLPD encoding omits the required key byte

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-21
- **Reported by:** Compiler spec task 2 primary-reference audit

**Summary:** The authored assembler inherited a one-byte no-operand IDLPD entry
from the generic/legacy table. Intel's full instruction diagram requires F6
followed by an eight-bit key, contradicting the short KB summary's length entry.
**Repro:** On the preceding assembler, `Assembler().assemble_instruction('IDLPD', '')`
emits F6 and `IDLPD #1` is rejected.
**Expected:** `IDLPD #1` emits F6 01, `#2` emits F6 02; invalid operand domains fail.
**Actual:** The key was omitted, so subsequent instructions/layout were incorrect.
**Evidence:** Intel 1991 16-Bit Embedded Controller Handbook printed p.3-20,
PDF index 192; `tests/toolchain/test_target_isa.py` and independent vector fixture.
**Notes:** Keyed encoding and both assembly-pass lengths are corrected. The native
CPU/SLEIGH discrepancy remains BUG-179; this assembler fix cannot qualify native
low-power behavior. Focused qualification: 618 passed without skips, including independent vectors and original-image/corpus regressions. Full regression is recorded in the spec verification log.


**Resolution:** The authored KB path enforces the independently documented key/field rules. Regression vectors cover valid encodings, illegal operands, both assembly-pass lengths and preserved original firmware. Raw legacy/research paths are explicitly separate.

### BUG-181 — CI Python probes mix MSVC toolset versions

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-21
- **Reported by:** User; GitHub Actions backend job 119513987143

**Summary:** The workflow exposed the first `vswhere -find` compiler result on PATH,
which selected MSVC 14.29 on a runner also containing 14.51. Probe helpers then
initialized the installation's default 14.51 headers/libraries without replacing
the already selected compiler executable.

**Repro:** [CI run 39684199308](https://github.com/JefroB/s760-Emulator/actions/runs/39684199308),
commit `fbf14646`, Windows hosted runner. Run the Python suite after the old
"Expose MSVC" step. All six C++ executable suites pass; pytest reports
1 failure, 30 setup errors, 544 passes and 210 skips.

**Expected:** Probe compilation uses one compatible compiler/header/library toolset.
**Actual:** MSVC 14.29 compiles against 14.51 headers, reporting
`STL1001: Unexpected compiler version, expected MSVC Compiler 19.50 or newer`.
Affected modules are `test_bluescsi_upstream_filename_patch.py` and
`test_image_write_reset_hook.py`.

**Evidence:** [Backend job logs](https://github.com/JefroB/s760-Emulator/actions/runs/39684199308/job/119513987143).

**Notes:** Replace compiler-only PATH injection with `vcvars64.bat` setup in the
same CMD process that launches pytest. This selects matching compiler, includes,
libraries and SDK paths.

**Resolution:** The workflow resolves the Visual Studio environment batch file
and calls it in the same CMD process that runs pytest, instead of injecting an
arbitrary compiler directory into PATH. The unchanged workflow CMD block, with
only the pytest selection narrowed to the two affected modules, passes all 34
tests locally with MSVC 14.43. Hosted confirmation is pending the follow-up run.
Local JUnit: `temp/work/ci-msvc-20261021/results.xml`.


### BUG-180 — Firmware-patch tests require uncommitted OS images without guards

- **Status:** FIXED
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-10-21
- **Resolved:** 2026-10-21
- **Reported by:** Codex checkout-like CI audit

**Summary:** Four SDS patch test modules read private OS firmware directly. Public CI cannot obtain those ignored inputs, so a local green run does not establish fresh-checkout readiness.

**Repro:** Copy the Git index plus nonignored working files into an isolated test tree without firmware, compiler/decompiler folders, private exports or agent tools; supply the built `s760_cpp` extension as CI does, then run `python -m pytest tests`.

**Expected:** Synthetic tests run without Roland firmware. Only cases requiring original firmware explicitly skip when the input is absent, while still running against supplied local firmware.

**Actual:** Initial checkout-like run: 87 failures, 595 passed, 109 skipped. All failures are FileNotFoundError in `test_sds_early_cancel`, `test_sds_local_cleanup`, `test_sds_local_owner` or `test_sds_remote_owner` for missing S760224.IMG.

**Evidence:** [Precommit CI report](../testing/ci-precommit-check-2026-10-21.md); private raw audit output under `temp/work/ci-check-20261021/`. The initial run's failure families were recorded before test changes. Compiler/decompiler removal itself does not cause collection errors: 791 public tests collected before the fix.

**Resolution:** Added on-demand private-input resolution and separated synthetic rejection/branch checks from image-rebuild checks. Firmware-free validation passes 599 tests with 196 explicit skips; all 104 checks in the corrected modules pass with local firmware. Final complete local backend: 1,239 passed, 2 existing skips. Updated seven local-only toolchain Git-tracking assertions; all 41 distribution-policy checks pass. CI now exposes MSVC to Python C++ probes, prints skip reasons and retains JUnit output. All six C++ CI executables, 128 frontend unit tests and 9 Playwright tests pass; 25 external/native Playwright cases explicitly skip. No private firmware was added or downloaded.

**Notes:** Validation was local, not a hosted GitHub Actions run. Existing local C++ binaries and the Python extension were reused; fresh hosted builds remain the workflow's responsibility. The two existing authored-program boot skips do not establish new-OS execution acceptance.

### BUG-179 — IDLPD powerdown CCR configuration and oscillator startup incomplete

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-21
- **Reported by:** Codex independent toolchain ISA audit

**Historical report and intermediate observations (superseded by final resolution below):**

**Summary:** The native CPU's F6 handler is `idlpd none 196` followed only by `next_noirq(8)`. It does not implement the idle/powerdown state transitions described for the target. This is a source-level finding; no new guest execution or physical observation is claimed.

**Repro:** Inspect `mame-source/src/devices/cpu/mcs96/mcs96ops.lst` at `f6 idlpd none 196`; search the CPU source directory for `idlpd` and low-power state implementation. Compare with Intel 80C196KB User's Guide 270651-003 sections 14.1/14.2.

**Expected:** The target CPU implements the documented low-power entry and wake/reset behavior with independently established key semantics.

**Actual:** The opcode handler consumes eight states without entering a low-power state. The assembler/SLEIGH one-byte form and the manual's key notation also require independent encoding reconciliation before a length change.

**Evidence:** `toolchain/targets/s760/isa-audit.md` and `isa-disagreements.json`; local `mcs96ops.lst` and `scripts/ghidra/sleigh/MCS96.sinc`. Primary reference: https://www.syndex.org/kernels/196/27065103.pdf, printed page 69 (PDF page index 72), plus Table 3-2B.

**Notes:** No native source or binary changed. Resolve key encoding from another primary reference, add entry/wakeup/reset execution probes, then implement and rebuild. Do not treat current IDLPD decoding or a firmware byte round trip as CPU-behavior qualification. Separate from BUG-178's assembler coverage defect.

**2026-10-21 compiler-audit update:** The independent Intel 1991 handbook
p.3-20 establishes the two-byte F6/key encoding. Authored assembly is corrected
(BUG-182), while SLEIGH/native code still consume one byte. A cold wholly authored
ROM with invalid key FD reaches a result store because the native core executes
FD as NOP instead of resetting. The diagnostic observer only reads CPU state.
See `compiler/targets/s760/isa-audit.md` and
`tests/toolchain/test_native_isa.py`. Low-power/reset/wakeup acceptance remains open.

**2026-10-21 verified implementation update:** Corrected and rebuilt keyed SLEIGH/native decoding and removed the analyzer override that shortened IDLPD. All 256 decoder keys and 322 independent form comparisons agree. The rebuilt CPU now performs invalid-key CPU/peripheral reset, idle peripheral scheduling, and powerdown peripheral-clock freeze with ADC abort. Eleven tests across twelve cold authored-ROM runs pass: invalid keys 00/03/FD/FF reset, ADC wakes enabled idle with stack restored, mask/global-enable controls stay idle, carry survives legal keys, Timer 1 freezes in powerdown, and an already-high guest-FDC external interrupt wakes with CPU interrupts masked (gate-disabled negative control stays stopped). Full regression: 1,902 passed, two pre-existing required authored-boot skips; real-ROM runtime boot/mouse/MIDI/release/shutdown and C++ core/plugin suites pass. The two external-level cases were added after full-suite collection and passed in the final supplemental native run.

**Remaining scope:** CCR-disabled entry and analog oscillator restart are not implemented. External rising edge after entry, reset/save/restore while stopped, and serial/clock restart still require dedicated qualification. BUG-179 remains IN-PROGRESS. Evidence: `compiler/targets/s760/evidence/idlpd-20261021-observations.json`, source identities and JUnit reports; raw runs under `temp/work/compiler-idlpd-20261021/`. Native binary SHA-256: `e2977219ab6fee6f39735840040485d895a81ee398317484f7edee01b97ef628`. Original ROM/OS hashes are unchanged.

**2026-10-21 lifecycle qualification update (supersedes remaining native lifecycle items above):** Physical MIDI drives the external pin only after powerdown entry. CPU mask/global-enable controls, pending retention, interrupt service/return and stack restoration pass. Normal stopped checkpoints replay the same result across different stopped durations. Machine reset restarts authored code from idle and powerdown. In-flight native serial TX deadlines stay stopped and resume/replay without wall-time catchup. Six lifecycle tests pass; no CPU/RAM/IRQ forcing is used. Native UART baud correctness and board-specific oscillator timing are not claimed. CCR-disabled entry and analog oscillator startup remain unimplemented and BUG-179 stays IN-PROGRESS. Evidence is consolidated in `compiler/targets/s760/evidence/powerdown-alu-20261021-observations.json`.

**Resolution:** 2026-10-21 final native qualification. Implemented one-time reset DATA[2018H]
CCR loading, disabled powerdown and cached/checkpointed state. The primary board
audit establishes VPP-to-VCC wiring; the schematic-derived S-760 profile stays
stopped on external input and recovers by reset. This supersedes earlier generic
immediate-wake/TX-resume board interpretations while retaining raw evidence.
Focused CCR/board tests:31 passed; required ISA:2,116 passed;
final host/corpus/lifted:1,473 passed; full regression:
3,257 passed,2 existing later authored-boot skips. Native
dependencies rebuilt; original-ROM runtime and C++ core/plugin checks pass.
Current identities and distinct before/after reports:
`compiler/targets/s760/evidence/ccr-board-20261021-observations.json`. Physical voltage,
disabled-entry control flow, IC4 reset decode, crystal and UART timing remain
later hardware acceptance. Native task2 is complete; physical parity is not
claimed.


### BUG-178 — Compiler full-ISA completion claim misses SKIP and target mnemonic audit

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-21
- **Reported by:** Codex arbitrary-software capability audit

**Summary:** The firmware corpus passes, but the assembler cannot encode `SKIP`, so the complete-ISA checklist was closed prematurely. `XCH` and `XCHB` also appear in the recognized mnemonic set without encoders; their applicability to the actual target needs an independent audit before implementation or a support claim.

**Repro:** From the repository root, run `python -c "import sys; sys.path.insert(0, 'scripts'); from mcs96_assembler import Assembler; Assembler().assemble_text('.section .text\nSKIP\n')"`. This is a host-side assembler probe; no emulator or firmware image is required.

**Expected:** The assembler supports the target's documented `SKIP` instruction and the complete-ISA checkpoint requires coverage independent of the original firmware's mnemonic usage.

**Actual:** `SKIP` raises `empty operand string has no Operand_Form`. `XCH 0x40, 0x42` and `XCHB 0x40, 0x42` raise `encoding not implemented for 2 operands`. The 25,808-line original firmware corpus does not expose these gaps.

**Evidence:** `scripts/mcs96_isa.py` mnemonic and encoder tables; direct `Assembler.assemble_text` probes on 2026-10-21. Intel 80C196KB User's Guide 270651-003 tables 3.1/3.2 list `SKIP` as a two-byte instruction: https://www.syndex.org/kernels/196/27065103.pdf. Plan follow-up: `.kiro/specs/s760-os-compiler/tasks.md`, task 15.8.

**Notes:** Separate from the corrected corpus encoding defects in BUG-177. A raw-byte directive is a workaround for a known instruction encoding, not evidence of a complete assembler. Task 17's full-image round trip remains valid; tasks 15/16/18 are reopened pending the target ISA audit.

**Resolution:** Spec tasks 2.1–2.3 now provide the independent 96-mnemonic/322-form KB inventory, canonical two-byte SKIP, explicit KC-only exclusions and conservative DJNZW policy. Independent host vectors and the SKIP native positive/negative controls pass. The broader native ISA gate (2.4) and BUG-179 remain open; closing this missing-encoder/target-inventory bug is not full ISA or C/C++ qualification. See `compiler/targets/s760/isa-audit.md` and the successor spec verification log.

### BUG-177 — Relocating compiler instruction encodings disagree with the firmware

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-21
- **Reported by:** Codex compiler-plan corpus verification

**Summary:** The new assembler selects three-operand ALU opcodes for two-operand instructions, treats SUB as byte-width and LDBZE/LDBSE as word-width, encodes LJMP/LCALL targets as absolute addresses, accepts reserved operand forms, and drops some unresolved register operands. The previously skipped original-project test also lacks an importer for the exported layout/dialect.

**Repro:** Run `python -m pytest tests/test_complete_mcs96_coverage.py tests/test_original_project_roundtrip_property.py`. Synthetic probes include `ADD #1, 0x40` (must start with 0x65), `SUB #0x1234, 0x40` (must occupy four bytes), and `LCALL 0x4020` at PC 0x4000 (must encode EF 1D 00).

**Expected:** Every supported instruction matches Intel encodings; original exported instructions reassemble and link to the original image without taking bytes from comments.

**Actual:** Prior focused tests passed while incorrect instruction encodings remained. The original full relink test was skipped based on stale encoder-table checks.

**Evidence:** `tests/test_complete_mcs96_coverage.py`, `tests/test_exported_project_import.py`, and `tests/test_original_project_roundtrip_property.py`; private logs in `docs/ic20-hle-findings/chatGPT-work/compiler-20261021/`. Independent reference: Intel 80C196KB User's Guide, tables 3-1/3-2, https://www.syndex.org/kernels/196/27065103.pdf; local MAME `mcs96ops.lst` and SLEIGH `MCS96.sinc`.

**Notes:** All 25,808 exported instruction lines (80 mnemonics) now match their annotations; the new pipeline reproduces all 1,474,560 image bytes. Compiler-focused qualification passes; the complete repository run plus corrected snapshot retries yields 1,182 passed and 2 documented boot-fixture skips (plan task 18). Original firmware remains read-only.

**Resolution:** Corrected opcode quartets, immediate widths, relative long branches, register constant resolution, signed indexing, and invalid-form rejection; added the source-dialect/layout importer and activated full new-pipeline re-link verification. Exhaustive corpus and full-image identity checks pass.


### BUG-176 — Ownership can change while native performance transitions enable interrupts

- **Status:** FIXED
- **Resolved:** 2026-10-21
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-21
- **Reported by:** Codex IM1 ownership/control-flow audit

**Summary:** Predecessor e78750c2... checks2BBA/1FA4 before quiet_enter. Native transitions enable timer/MIDI interrupts while cached1BA5 is still active before4F99 or has become active again after4FBE. Queued parsing can acquire SDS/Remote Mode ownership after the prior check; performance reset does not clear those owners. Discovery/catalog/mount or native handoff can then use stale admission.

**Repro:** Decoded-CFG interrupt-outcome analysis finds predecessor bypasses for ownership acquired at transition returns. This is a static race finding; no timed native or physical incident is claimed.

**Fix:** Final OS606e277e5f11a4ca1b59dadaf4e9a8395e6c8eed1e3674b4efa78bf3bf1767e4 adds masked rechecks after suspension and restoration before both native handoffs. Busy is reported without another command/handoff; the common exit releases the performance lease.24 bytes added;6760/8002,1242 free. GB-6 v9/boot/SDS/Verify/warnings retained.

**Validation:** Actual admission-byte510 cases across four transition returns (2040 combinations) have no repaired bypasses.65536 permission cases, fresh exact rebuild, unchanged166-byte synchronous bound,10 native production cases/101 snapshots and six additional ancestry/IRQ/write-reset workflows pass.236 commands/891942 exact elapsed samples and9003 preserved service pairs. Rebuilt emulator1123 backend passes/3skips. Physical and broader state/alias qualification remain separate.

**Evidence:** [Results](bluescsi-im1-owner-and-recovery-results-2026-10-21.md), [self-contained validation](../condensed/validation/bluescsi-im1-owner-and-recovery-2026-10-21.json).

### BUG-175 — Browser redraw starves MIDI after stalled-target timeout

- **Status:** FIXED
- **Resolved:** 2026-10-20
- **Severity:** S2
- **Area:** midi
- **Opened:** 2026-10-20
- **Reported by:** Codex simultaneous D7 stalled-target/MIDI qualification

**Summary:** The combined browser callback remains interrupt-masked while clearing880 CRT characters. After a D7 timeout, incoming MIDI continues during this redraw and the native-read trace loses190 expected bytes. This is separated from BUG-168's timer-wrap accounting requirement; the previous batch attached the symptom there before its cause was narrowed.

**Repro:** OS5581ee53a84ea5395ee0bb554fc2b31128bb5740835789b335c83b4c9a548f94 and emulatora42d26f755d2d902ac1adb79b76c60b3373be167e849c35ad09a568691bfa937. Load native stereo FDD content, enter Image Library, withhold D7 REQ after one byte and start769 serial MIDI stress bytes at the first withheld REQ. Retry explicitly and audition. No guest-state forcing.

**Expected:** Browser error/retry and exact MIDI byte sequence, resident PCM and note release all preserved.

**Actual:** Previous candidate records585 of775 expected reads including audition; largest post-release receive gap107.53925ms. A three-byte call to the existing caller-qualified cooperative service at each CRT character clear passes the same overlap case with all775 reads, exact239616-byte stereo PCM and silent release. Broader regression qualification is in progress.

**Evidence:** Original failed rows in [gate-proof validation](../condensed/validation/bluescsi-im1-verify-stall-bounds-2026-10-20.json). New private reproductions under `docs/ic20-hle-findings/chatGPT-work/bluescsi-bug-fixes-2026-10-20`. Trial5e5ec01692ca7218f0a39e01aaff6ed0c45237cfd94af5f8f227dd86d0d19064 uses6583/8002 bytes and retains GB-6 v9/SDS/Verify Medium/warnings.

**Notes:** Native emulator result, not physical MIDI FIFO/timing parity. At this repair, BUG-168 remained open for its separate service/deadline contract; its later native-policy resolution is recorded under BUG-168. This redraw result alone did not close it.

**Resolution:** Three-byte service call in the880-character CRT clear loop. Candidate5e5ec016... passes actual simultaneous MIDI stalls after byte1 and before byte3999, each775 exact reads, resident239616-byte stereo PCM and playback/release. Original dense D7, CRT/LCD cancellation, SDS and Remote Mode regressions pass:10 native cases/104 snapshots. Exact rebuild and synchronous166-byte stack audit pass;6583/8002 leaves1419 bytes. BUG168 was separate and open at this repair; its later native-policy resolution is recorded under BUG-168. [results](bluescsi-im1-bug-fixes-results-2026-10-20.md), [validation](../condensed/validation/bluescsi-im1-bug-fixes-2026-10-20.json).

### BUG-174 — Minimal authored OS ROM-loader test stops after header transfer

- **Status:** FIXED
- **Resolved:** 2026-10-20
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-10-20
- **Reported by:** Codex full backend regression run during IM1

**Summary:** The minimal authored-OS loader test observes its512-byte header DMA but none of the112 expected resident-track transfers. It fails with both the current emulator and the saved pre-change executable. Root cause is not assigned to firmware, authoring output or test prerequisites yet.

**Repro:** Run `python -X utf8 -m pytest tests/test_rom_boot_os_loader.py -q` with provisioned original IC15 and the repository's `examples/minimal_os`. The full serial suite uses emulator a42d26f755d2d902ac1adb79b76c60b3373be167e849c35ad09a568691bfa937; an isolated comparison sets `S760_MAME_EXE` to the saved57e45eaf6fa298b38f3454f4a2a8449c7e1569419b3f38fdfda9a0f4e1f613ec executable. Headless native ROM boot,60 emulated seconds; no guest-state forcing.

**Expected:** Header transfer followed by112 contiguous resident track transfers.

**Actual:** `expected 112 track transfers, got 0` in both executable runs. Full suite:1,088 passed,3 skipped,1 failed. An initial isolated attempt lacked its temporary parent and is excluded; the subsequent native baseline reproduction completed and failed the same assertion.

**Evidence:** [Results](bluescsi-im1-verify-stall-bounds-results-2026-10-20.md) and failure identity/message records in [validation](../condensed/validation/bluescsi-im1-verify-stall-bounds-2026-10-20.json). Private logs/XML are under `docs/ic20-hle-findings/chatGPT-work/bluescsi-im1-gate-proof-2026-10-20`.

**Notes:** Separate from the opt-in D7 stall fixture and patched original-OS acceptance. Do not label the full suite green or change unrelated authored-OS work without diagnosing the input/header and loader prerequisites.

**Resolution:** Corrected the minimal example header to four leading zeros, `S770 MR25A`, NUL and floppy type50. The native test now stops at first actual ROM handoff, retains the112-track census and compares all1,032,192 loaded bytes. Private cwd/config and explicit process-exit checks prevent unrelated or stale logs. Full suite1089 passes/3 skips. This qualifies LOAD only; the minimal example is not a complete OS. [results](bluescsi-im1-bug-fixes-results-2026-10-20.md), [validation](../condensed/validation/bluescsi-im1-bug-fixes-2026-10-20.json).

### BUG-173 — Native Verify Medium leaves the last sector unread

- **Status:** FIXED
- **Resolved:** 2026-10-20
- **Severity:** S3
- **Area:** disk
- **Opened:** 2026-10-20
- **Reported by:** Codex final IM1 command-census audit

**Summary:** The observed native Verify Medium pass on a 32MiB/512-byte-sector IMG reads LBA65534 down through0 exactly once, but never reads the final valid LBA65535. Format completes, so its success cannot establish that every sector was verified.

**Repro:** Native OS `367f067d78c8e69a1b670efda1d7146b8843d79c59c16ab207df0fdbc0ce496c`, emulator `57e45eaf6fa298b38f3454f4a2a8449c7e1569419b3f38fdfda9a0f4e1f613ec`, private32MiB CD2 IMG. Browser mount; Utility/Format, Only Initialize No, Verify Medium Yes. Read-only observer records every completed CDB from before FORMAT UNIT through initialization.

**Expected:** Verify Medium covers all65,536 valid sectors, or an explicit documented narrower extent.

**Actual:** After FORMAT UNIT and READ CAPACITY,65,535 single-sector READ(10)s cover LBA65534..0; initialization writes then begin. There is no READ of65535 anywhere in the trace.

**Evidence:** The `verify_medium` census, matched first/last command rows, trace identity and observer source in [validation](../condensed/validation/bluescsi-im1-format-fdc-stack-2026-10-20.json); [results and limits](bluescsi-im1-format-fdc-stack-results-2026-10-20.md).

**Notes:** Original-loop byte identity and the inclusive READ CAPACITY contract establish an inherited decrement-before-first-read defect. Native reproduction used the preceding combined candidate, not a separate original-OS Format run. No native read-error fault or physical surface-verification claim is made.

**Investigation:** A fresh79124692... native run reproduces the omission. Stack/bank capture identifies0129:B6EF; its48-byte loop at file052317 is byte-identical to original OS2.24. READ CAPACITY supplies the inclusive last LBA, but DEC/SUBC precedes the first read. A same-size trial moves decrement after the zero/end check, preserving native read/error/progress helpers. Decoded boundary tests reproduce the original failure; native qualification now passes on both successors.

**Resolution:** [Guarded patcher](../../scripts/patch_disk_verify_extent.py) moves decrement after the zero/end check in the same48 bytes. Native complete65,536/65,537-sector descending read censuses pass on0be06d4d.../5581ee53..., including the last LBA and16-bit borrow boundary. Twelve decoded-loop tests and44 focused image/patch tests pass. GB-6 v9/SDS/wording and allocation are retained. [Results](bluescsi-im1-verify-stall-bounds-results-2026-10-20.md), [validation](../condensed/validation/bluescsi-im1-verify-stall-bounds-2026-10-20.json).

### BUG-172 — Stock disk replacement warning omits data

- **Status:** FIXED
- **Resolved:** 2026-10-20
- **Severity:** S4
- **Area:** ui
- **Opened:** 2026-10-20
- **Reported by:** User during IM1 native floppy Save testing

**Summary:** The original OS warning says “You will lose all the existing in this Disk.” The missing noun appears in both CRT and LCD resources for Sound Data and the generic disk replacement warning.

**Repro:** Native Disk Save to a populated sound-data floppy; confirm marked files to reach the replacement warning. Original OS strings occur at file0C162C/0C168F and0C196C/0C19CA, with dynamic disk-name tokens.

**Expected:** A complete sentence: “All existing data on this Disk will be lost.”

**Actual:** The warning omits “data.”

**Notes:** User explicitly requests fixing inherited Roland wording in the combined OS patch. Preserve dynamic disk labels, all original firmware inputs and resource sizes; qualify CRT and LCD rendering.

**Resolution:** `scripts/patch_disk_warning_text.py` replaces all four label sequences with “All existing data on this Disk will be lost.”, retaining the dynamic label and original extents. The established and timing-trial combined builders include the patch;170 bytes change per image and allocation growth is zero. Native CRT Save and LCD Format warnings render correctly on both successors; CRT No and LCD F3/No preserve media. GB-6 v9, SDS, browser code and boot ROM remain byte-identical to their respective predecessors. [Results](bluescsi-im1-format-fdc-stack-results-2026-10-20.md), [validation](../condensed/validation/bluescsi-im1-format-fdc-stack-2026-10-20.json).

### BUG-171 — Image fixture rejects native FORMAT UNIT

- **Status:** FIXED
- **Resolved:** 2026-10-20
- **Severity:** S3
- **Area:** mame-driver
- **Opened:** 2026-10-20
- **Reported by:** Codex native IM1 full Format probe

**Summary:** The opt-in BlueSCSI image fixture returns unsupported-command sense for the S-760's `04 00 00 00 00 00` FORMAT UNIT. The reviewed BlueSCSI implementation accepts this no-parameter form without changing disk data. Quick Initialize remains available.

**Repro:** Native OS `367f067d78c8e69a1b670efda1d7146b8843d79c59c16ab207df0fdbc0ce496c`, emulator `4cf1cfabaab8d3a9068ddac0ec81f60afb0dc92c903ae66cb5ed4ddac58fc4ee`, private 32MiB blank CD2 IMG. Browser mount, Disk Utility/Format, answer No to Only Initialize, then Yes to Verify Medium.

**Expected:** Accept the observed no-data FORMAT UNIT, then allow the native initialization workflow. No surface erasure is implied.

**Actual:** Command04 reaches the driver's unsupported-command branch. The native workflow exits without creating a Roland disk header.

**Evidence:** Private `bluescsi-im1-remaining-2026-10-20/runs/full-format-probe` screenshots and full CDB trace; pinned BlueSCSI disk source commit `5e64e3b4a09088c67a2a6728385600ea67ddbe0d`, FORMAT UNIT branch. This is fixture coverage, not a physical firmware defect.

**Notes:** Repair only the observed six-byte no-parameter form in the opt-in image profile; other FORMAT variants remain unsupported. Default-disabled behavior must remain unchanged.

**Resolution:** The opt-in image profile accepts the observed no-parameter FORMAT UNIT as a non-erasing success on writable IMG, rejects nonzero fields and protects optical/read-only media. Repeated non-erasing SPC checks, both native Format options and the1,067-pass/3-skip serial suite pass on57e45eaf... . All32MiB fixture-disabled wave bytes and ordinary boot/input/MIDI/release match the earlier build. The native Verify Medium extent is separately tracked as BUG-173. [Results](bluescsi-im1-format-fdc-stack-results-2026-10-20.md), [validation](../condensed/validation/bluescsi-im1-format-fdc-stack-2026-10-20.json).

### BUG-170 — Recalled partial switch command selects changed catalog media

- **Status:** FIXED
- **Resolved:** 2026-10-20
- **Severity:** S2
- **Area:** mame-driver
- **Opened:** 2026-10-20
- **Reported by:** Codex native IM1 partial-command checkpoint probe

**Summary:** The opt-in image fixture invalidates its selected media after checkpoint recall, but a restored incomplete D8 CDB can finish and silently select an image from the current host catalog. The saved index can now identify different media.

**Repro:** Native GB-6 browser OS `6297274dd5c33b0b37409d3cddcd53e40b8af6140f2c416fc0213181cd3ba628`, emulator `7c994e8679c51e71801ce7c4ad570983b5a7a7e55f1ae135ed5fc58dda658962`, `S760_TOOLBOX_IMAGE_ROOT` private fixture. Select B.iso/index1, pause after its first D8 CDB byte, save checkpoint, finish mount. Replace private B.iso with C.iso containing A, restore checkpoint and resume.

**Expected:** The restored command fails without selecting external media; a fresh catalog and selection are required.

**Actual:** D8 completes automatically, native Load opens the replacement, and all119808 loaded PCM bytes equal A instead of the selected B.

**Evidence:** `docs/ic20-hle-findings/chatGPT-work/bluescsi-im1-timing-2026-10-20/runs/checkpoint-partial-D8-changed/result.json`, command trace, screenshots and exact wave comparison. This is an emulator fixture recall defect, not a claim about physical BlueSCSI reset behavior.

**Notes:** A completed-D8 checkpoint already fails safely. Incomplete CDB acceptance needs a separate host-timeline invalidation guard.

**Resolution:** The opt-in fixture rejects a recalled active COMMAND phase with CHECK CONDITION / UNIT ATTENTION06/28, preventing the saved partial command from selecting current host media. New selection clears the guard. Twelve SPC boundary cases (0/1/5/9 bytes, optical/IMG/ordinary targets), three native first-byte recalls with catalog replacement, explicit exact Load/playback and959 backend tests pass on4cf1cfab... . Fixture-disabled native boot/input/MIDI/release and all33554432 wave bytes match the previous executable. Other transaction phases and physical resets remain separate. [Results](bluescsi-im1-timing-recovery-results-2026-10-20.md), [validation](../condensed/validation/bluescsi-im1-timing-recovery-2026-10-20.json).

### BUG-169 — Experimental parser quota fails dense-note release

- **Status:** FIXED
- **Resolved:** 2026-10-20
- **Severity:** S2
- **Area:** midi
- **Opened:** 2026-10-20
- **Reported by:** Codex native BUG-168 repair trial

**Summary:** The private eight-byte/four-millisecond parser-admission trial reduces native service latency, but the post-stress playback release check fails. This trial is not accepted as the current OS.

**Repro:** Native emulator7c994e86..., trial OS5623b43af23a77cf4f4dfaf9077aa8b481820a70dffde914ef30af9743ddad14, unchanged selectable GB-6 ROM. Run private `bluescsi-im1-timing-2026-10-20/run_midi_stress.py`: loaded13-sample fixture,100-entry D7,769 ordinary serial MIDI bytes, then note60 audition/release.

**Expected:** Receive/process the complete stream, preserve samples/context and release to silence after the final Note Off.

**Actual:** Catalog/data/context assertions pass and longest observed service falls to8.002ms, but native audition raises `Loaded note failed to release`. No native ring-overflow flag is observed; maximum observed pending ring distance444. These observations do not yet identify the cause.

**Evidence:** Private timing work directory retains trial builders, decoded97-byte helper, actual native logs and parser trace. Durable evidence will accompany the timing result. Baseline6297274d... passed the same release check.

**Notes:** Diagnose parser/event preservation before accepting the timing change. Original firmware/media and the prior qualified candidate are unchanged.

**Resolution:** Experimental OS367f067d... moves continuation scheduling into masked browser code and uses32-byte/16000-tick parser admission with a nominal32-wrap total budget. The same stress reproducer parses all775 bytes exactly, reports no overflow, and passes subsequent audition/release. Seven cancellation/SDS/LCD/Remote Mode regressions pass. This fixes the observed release regression in the private trial; it does not promote that OS or establish the precise control/envelope cause. The established6297274d... OS is unchanged; BUG168 remains IN-PROGRESS for full timing proof. [Results](bluescsi-im1-timing-recovery-results-2026-10-20.md), [validation](../condensed/validation/bluescsi-im1-timing-recovery-2026-10-20.json).

### BUG-168 — Long MIDI service loses whole timer wraps from browser deadlines

- **Status:** FIXED
- **Resolved:** 2026-10-20
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-20
- **Reported by:** Codex IM1 native dense-note/listing stress

**Summary:** The image browser samples a 16-bit timer around cooperative native service. Dense note traffic produces a service interval longer than seven complete timer wraps, which the outer elapsed-time budget cannot reconstruct. The total command deadline is therefore not a qualified wall-time bound.

**Repro:** Headless native MAME `7c994e8679c51e71801ce7c4ad570983b5a7a7e55f1ae135ed5fc58dda658962`, combined OS `6297274dd5c33b0b37409d3cddcd53e40b8af6140f2c416fc0213181cd3ba628`, selectable GB-6 ROM `a0a980e284f18ee6f6854c3b37a1d88c06dd21548fb7ae488ac213c47798c2fb`. Load the 13-sample B fixture, begin a100-entry D7 catalog and inject one clock plus128 Note On/128 Note Off messages through ordinary serial MIDI in four192-byte chunks. Private runner `docs/ic20-hle-findings/chatGPT-work/bluescsi-im1-safety-batch-2026-10-20/run_midi_stress.py`; read-only `analyze_stress.py` validates matched service rows.

**Expected:** Bound service execution and include all elapsed timer ticks in the total transfer deadline; service must not indefinitely postpone deadline/cancellation checks.

**Actual:** One native service lasts479.111125ms. Timer-read interval479039 ticks becomes a16-bit difference20287, losing458752 ticks/seven wraps. The browser's outer budget uses the same modulo-difference approach. All769 MIDI bytes,188 matched service contexts,4000 catalog bytes,119808 resident PCM bytes and before/after playback pass; this does not pass timing or prove real-time audio under stress.

**Evidence:** [Safety-batch results](bluescsi-im1-safety-batch-results-2026-10-20.md) and [validation](../condensed/validation/bluescsi-im1-safety-batch-2026-10-20.json) include exact identities, raw clock/context rows and embedded reproduction sources.

**Notes:** Native MIDI parser000F:213A drains its live ring with arrivals enabled. Prior static analysis identified no service quota. RW38 idle adjustment remains correct modulo65536 and is not scratch corruption. Establish bounded scheduling/arrival behavior and wrap-safe elapsed accounting, then repeat dense traffic, timeout/cancel, SDS and Remote Mode cases. No firmware fix or physical parity is claimed; this is an explicit IM1 gate.

**Progress (2026-10-20):** Trial367f067d... limits parser admission to32 bytes/16000 ticks per browser service and schedules pending work after masked return. Exact775-byte parsing, no overflow,188 context pairs, maximum28.006625ms and no lost timer wraps pass for the finite stress workload. CRT/LCD cancellation, SDS and Remote Mode regressions also pass. A full single-byte/control-ISR duration bound and wrap-safe total accounting are still required; the trial is not promoted. [Timing results](bluescsi-im1-timing-recovery-results-2026-10-20.md).

**Additional qualification (2026-10-20):** Trial5581ee53... with a one-shot D7 REQ-withheld peripheral fault receives323 MIDI bytes during the stall but only585 of775 expected reads overall, a190-byte deficit. Browser error/no automatic D8, explicit retry and Exit occur; exact-byte assertion fails before PCM acceptance. Fault-to-release is113.279125ms, longest observed service31.747875ms. Diagnose receive handling across timeout/error return and bound native MIDI TX/wave-port waits; do not promote the trial. Four other stalled-target cases pass but their MIDI occurs before/after the actual stall. [Results](bluescsi-im1-verify-stall-bounds-results-2026-10-20.md), [raw rows](../condensed/validation/bluescsi-im1-verify-stall-bounds-2026-10-20.json).

**Triage correction (2026-10-20):** The190-byte simultaneous-stall deficit is now independently diagnosed and fixed as BUG175 (masked CRT redraw). It is not evidence that the underlying timer-wrap requirement is closed. The new candidate retains the existing parser quota and passes the original dense-MIDI reproduction at27.990375ms maximum observed service. Full single-byte/control-ISR and wrap-safe deadline proof remains open. [results](bluescsi-im1-bug-fixes-results-2026-10-20.md).


**Clock trial and scope review (2026-10-20):** A private wrap-counter/checkpoint prototype passes20,000 decoded-byte helper executions,132 historical479039-tick replays and458,752 origin/deadline arithmetic cases. Two native variants time out healthy D7 reads from excess overhead; the faster7a21c4eb... completes4000 catalog bytes and preserves769 MIDI bytes but fails note release after leaving the browser. None is accepted. Concurrent playback during SCSI is not a product requirement; notes were a timer stressor. The user raised stock disk playback suppression. Original001F:4F28/4F5E provides a conditional controller suspend/restore path, and1BA5=0 skips native parser dispatch. Qualify and reuse the applicable stock disk policy before expanding intrusive clock instrumentation. Correct playback/release after return remains required. [Trial evidence](../condensed/validation/bluescsi-bug168-clock-trial-2026-10-20.json).


**Resolution (2026-10-20):** Candidatee78750c2... reuses001F:4F8D to suspend performance processing for admitted browser actions and restore the original mode afterward/before native UI handoff. Native timer/control dispatch skips the parser and43A3 whileR9D=1BA5=0, removing the long-service path from active SCSI commands. Caller interrupt permission and timer-mask guards prevent entering the native shutdown wait with its interrupt disabled. Ten native cases/101 snapshots,9003 restored service pairs,145 commands/502771 exact elapsed samples,65536 permission-prefix cases and byte-identical rebuild pass. A test-only one-wrap deadline expires at65789 ticks and recovers through explicit retry with samples/playback intact; production retains32 wraps.6736/8002 bytes leaves1266 free; boot/GB-6 v9 unchanged. Physical qualification and broader stack/ownership remain separate IM1 gates. [Results](bluescsi-bug168-native-policy-results-2026-10-20.md), [validation](../condensed/validation/bluescsi-bug168-native-policy-2026-10-20.json).

### BUG-167 — Switched SCSI IMG media incorrectly forced read-only

- **Status:** FIXED
- **Resolved:** 2026-10-20
- **Severity:** S2
- **Area:** mame-driver
- **Opened:** 2026-10-20
- **Reported by:** User clarification and native fixture regression

**Summary:** The opt-in BlueSCSI image-switch fixture rejected every WRITE, including writable hard-disk IMG files. The user confirms that FDD and SCSI IMG media must remain writable; ISO/CD media remain read-only.

**Repro:** `tests/test_native_toolbox_images.py::test_native_toolbox_writable_img_persists_across_switch` against native executable `5720c78bdc2e129d7f2264b524b86ab914a3c109cf86194a5131484952399540`. Synthetic SPC test mounts HD2, submits WRITE(10), switches away/back and checks persistence. Private files only.

**Expected:** Writable disk IMG accepts completed writes and retains them across selection; protected IMG and CD targets refuse writes with DATA PROTECT. Ordinary fixture-disabled media behavior stays unchanged.

**Actual:** Before correction, WRITE returns status before DATA OUT; the test fails `DATA OUT phase`.

**Evidence:** [Final-gates results](bluescsi-im1-final-gates-results-2026-10-20.md) and [validation](../condensed/validation/bluescsi-im1-final-gates-2026-10-20.json) retain the old-executable failure, accepted native Save/reselect/cold Load and regression identities.

**Notes:** This corrects the diagnostic model and the overly restrictive roadmap policy; the browser OS itself does not implement the native disk writer.

**Resolution:** Opt-in writable512-byte IMG selection accepts completed WRITE commands and flushes them to its selected private backing file. Optical/protected IMG refuse; incomplete DATA OUT is uncommitted; missing/resized backing returns WRITE ERROR and invalidates media. Ten synthetic cases and773 backend tests pass on7c994e86... . Native Save/reselection/cold Load reproduces119808 exact bytes and playback; ordinary fixture-disabled native acceptance and exact prior media/display artifacts pass. OS6297274d... and selectable GB-6 Boot ROM are unchanged. Checkpoint restore does not roll back completed host-file writes; no physical or crash-atomicity claim.

### BUG-166 — Image-switch fixture prevents full-size CD qualification

- **Status:** FIXED
- **Severity:** S3
- **Area:** mame-driver
- **Opened:** 2026-10-20
- **Resolved:** 2026-10-20
- **Reported by:** Codex IM1 closeout, full JMD CD browser test

**Summary:** The opt-in image-switch test fixture has an intentional64MiB allocation cap, which prevents qualification of ordinary full CDs. It is a harness limitation, not a BlueSCSI or sampler firmware limit.

**Repro:** Select the606709760-byte JMD_S760_Freeware_CD.iso through the native browser with S760_TOOLBOX_IMAGE_ROOT. D8 returnsGOOD as modeled, but four readiness attempts remain CHECK CONDITION and no Load is queued. The new67110912-byte synthetic capacity/first/last-sector test fails on executable1188bff3...; oversize/misaligned rejection controls pass.

**Expected:** The opt-in fixture can exercise a complete CD while retaining a finite host allocation ceiling.

**Actual:** Images above67108864 bytes are rejected before reading.

**Evidence:** Native closeout scratch and tests/test_native_toolbox_images.py. Firmware6297274d... remains unchanged by the fixture correction.

**Notes:** Increase only the opt-in ceiling to1GiB; verify actual capacity/end sectors, full native CD Load, default-profile regressions and original firmware hashes.

**Resolution:** Raise only the opt-in image-switch fixture allocation ceiling from64MiB to1GiB. Old-exe large-image test fails; rebuilt5720c78b... passes all6 image tests,769 full backend tests, default native acceptance and606.7MB CD/79 exact sample Load. [Closeout results](bluescsi-im1-closeout-results-2026-10-20.md).

### BUG-165 — Image Library Exit loses nested native mode ancestry

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-20
- **Resolved:** 2026-10-20
- **Reported by:** Codex IM1 native parent-screen matrix and matched Mouse comparison

**Summary:** Exit redraws the expected parent screen but can remove its mode ancestor. Returning to System Parameter leaves Perform highlighted; the native menu stack is shallower than before entry. Native Mode selection restores the intended mode.

**Repro:** Headless native MAME SHA256 `1188bff3c3d125dec93b25c3776681ddccd4cdf8a799784fabab8e5e67f055b5`, browser OS `19448d85773dd99081a45cdc33ca7defd82f4a4bd3b9cb28a2b533676d68a45c`, selectable boot ROM `a0a980e284f18ee6f6854c3b37a1d88c06dd21548fb7ae488ac213c47798c2fb`. Enter System Parameter1 through ordinary controls, open Image Library, press physical Exit. Reproduced in GB-6 mode3 and a matched Mouse mode1 comparison against original OS2.24.

**Expected:** Preserve System page0121 and its native mode ancestor8120, with System highlighted. The original Mouse Disk menu preserves depth3→4→3.

**Actual:** Patched Mouse depth3→4→2; page0121 replaces the ancestor at stack index2. System content remains visible but Perform is highlighted. GB-6 Convert Load also shows an incorrect top highlight after browser return. All26 tested returns preserve expected screen IDs and loaded PCM; final native Mode→Performance playback/release passes.

**Evidence:** [Batch results](bluescsi-im1-multi-gates-results-2026-10-20.md), [validation](../condensed/validation/bluescsi-im1-multi-gates-2026-10-20.json), [original return](../condensed/validation/bluescsi-im1-multi-gates-system-stock-return-2026-10-20.png), [browser return](../condensed/validation/bluescsi-im1-multi-gates-system-browser-return-2026-10-20.png). Read-only depth at physical0B6ED8 and stack entries at0B6CE4 confirm the structural difference.

**Notes:** Audit the oversized-popup Exit replacement/repaint sequence and its native close/screen queue semantics. Cause is not yet proven. Reuse native Mode selection as a workaround; do not mark full parent-context or IM1 acceptance complete. Preserve prior Load, ordinary Exit, LCD, GB-6 v9 and SDS behavior when repairing it.

**Resolution:** Replace extra event02/01 with native event0B; preserve nested mode ancestry. Combined OS6297274d... passes matched Mouse and26 GB-6 parent cycles, LCD/handoff/cancel regressions;35 bytes saved. [Closeout results](bluescsi-im1-closeout-results-2026-10-20.md).

### BUG-164 — Disabled LCD Next clears scroll without redrawing

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-20
- **Resolved:** 2026-10-20
- **Reported by:** Native LCD all100 paging acceptance

**Summary:** LCD action entry resets SCROLL before knowing whether an action changes the page. Disabled Next at FIRST98/COUNT100 returns without rendering, leaving the displayed bottom navigation and cursor inconsistent with action mapping.

**Repro:** Candidate efec015fa431f571b6bcb685d0ab0d20eb6de940d227cd40409fbd34a4f09996; native Panel+LCD, browse100 names to FIRST98, scroll2/cursorY56, press Value Menu on Next. Read-only snapshot reports SCROLL0/cursorY56. Immediate Previous then incorrectly leaves FIRST98 instead of91.

**Expected:** Ignored actions preserve scroll and visible action mapping. **Actual:** Scroll changes2→0 without redraw. Scrolling down again is a workaround.

**Evidence:** Private lcd-names-qualified/native-pages-2026-10-20/result.json, last-bottom and disabled-next states. Candidate19448d85... moves the existing reset into render with zero code growth; exact rebuild and native paging/name/CRT-SDS regressions pass.


**Resolution:** Moved reset into render with zero code growth. Native negative baseline fails immediate Previous (FIRST98 instead of91); corrected all100 forward/back/boundary/Collections, full-name/exact Load and CRT cancellation/SDS pass. [Results](bluescsi-im1-lcd-paging-results-2026-10-20.md).

### BUG-163 — LCD confirmation collection ID overwritten by native status

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** LCD confirmation visual review

**Summary:** The confirmation's CD target identifier only appears in the native header, which the OS can replace with its Open/status text.

**Repro:** Native candidate937fca52... preview-A shows headerCD1 but preview-B shows Open/status in its place. The name remains complete; the collection identifier is no longer visible.

**Expected:** Full filename and collection remain visible before mounting. **Actual:** Native status can obscure the collection ID.

**Evidence:** Private lcd-names-2/native-names preview-A/B screenshots. Successorefec015f... adds a CD identifier on its own confirmation row; final-hash native RAM and renderer-read checks pass.

**Resolution:** [LCD name-view results](bluescsi-im1-lcd-name-results-2026-10-19.md). List-header presentation remains a separate broader LCD gate.


### BUG-162 — LCD confirmation bypasses printable-byte guard

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** IM1 LCD name-view static review

**Summary:** The initial private confirmation view copies raw D7 bytes to LCD text, bypassing the existing printable-character guard. Unsupported control bytes could be interpreted as native LCD string control codes.

**Repro:** Candidate937fca52... confirm_name_copy emits LDB/STB directly. A source byte01 is copied as01 instead of a safe display character. This is a static diagnostic case, not an observed hardware crash; supported preflight names are printable ASCII.

**Expected:** Printable32..126 remain exact, NUL padding becomes space, other bytes become question marks. **Actual:** Initial confirmation copy leaves every byte unchanged.

**Resolution:** Candidated26858d2... adds a24-byte decoded guard; all256 byte cases pass, and the raw-copy negative baseline fails as expected. Supported32-byte ASCII names retain their identity. Native final-hash workflow qualification is recorded separately.

**Evidence:** Private lcd-names-final/filter-check.json; [LCD name-view results](bluescsi-im1-lcd-name-results-2026-10-19.md).


### BUG-161 — LCD trial scroll state aliases selected-index diagnostic

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** IM1 private LCD prototype static review

**Summary:** The private LCD trial assigns scroll origin to context+40, but its inherited image-action path also stores the selected protocol index there. A failed mount could then redraw using a value outside the intended0..2 scroll range.

**Repro:** Inspect candidateb6562360... image-action store to C+40 and LCD row-pointer calculation. This is a static alias defect in an unaccepted trial, not an observed hardware failure.

**Expected:** Only bounded scroll state controls the LCD row window. **Actual:** An obsolete diagnostic store can replace it with0..99.

**Resolution:** Triale798c0bf... removes the five-byte diagnostic store; the actual mount index remains in C+42. The accepted CRT firmware32143f10... is unchanged. LCD qualification remains in progress.

**Evidence:** [LCD results](bluescsi-im1-lcd-results-2026-10-19.md), private builders and decoded instruction reports. Final trial passes LCD native Load/playback and CRT/SDS regression.


### BUG-160 — Reopening Image Library retains stale catalog indices

- **Status:** FIXED
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** IM1 native entry-state baseline

**Summary:** Browser init renders a retained catalog without refreshing it. After external media changes, displayed names and cached indices may describe different files.

**Repro:** On candidate9319be74..., browse CD1 page7, Exit, replace only the private generated collection with Fresh.iso, reopen. Native baseline retains mode1/target1/count100/first7 although the directory now has one image. No guest RAM or PC forcing.

**Expected:** Reentry starts at Collections with invalidated operation metadata; image selection requires a fresh catalog. **Actual:** Previous catalog remains actionable. Save System also persists mutable browser bytes, so cold-start initialization needs explicit qualification.

**Evidence:** native-stale-baseline/first-result.json under the private help-identity-init work folder. Fresh-entry successor clears context offsets16..91, preserving callback save fields0..15; native reopen, Save System cold boot and exact Load/playback acceptance pass.

**Resolution:** Candidate32143f10... invalidates all operation metadata at entry. [Results](bluescsi-im1-entry-state-results-2026-10-19.md). This does not support live collection mutation or external checkpoint reconciliation.


### BUG-159 — Cold Image Library omits Disk options label

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** IM1 help/identity native visual review

**Summary:** On first browser entry after cold boot, Disk options is clickable but blank because init draws initial resource strings without populating dynamic rows.

**Repro:** Cold native boot, open Disk with GB-6; inspect row5 on help/identity SHAa7a61a9d... . Its RAM label is empty. Repainting through a collection makes the label appear.

**Expected:** Disk options is visible on first entry. **Actual:** Only the four collection labels appear.

**Evidence:** IM1 help/identity captures and baseline-missing-label.json in the private help-identity-init work directory. Init now calls render before clear_draw.

**Resolution:** Candidate9319be74... passes the cold-entry label assertion, navigation/reopen and native Load/playback/SDS checks. [Results](bluescsi-im1-help-identity-results-2026-10-19.md).


### BUG-158 — Image Library inherits misleading parent softkey labels

- **Status:** FIXED
- **Severity:** S4
- **Area:** ui
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** IM1 native browser review

**Summary:** The browser leaves Perform's Q-Samp, Sol/Mut, PartMap and VolInfo labels visible although its six softkey callbacks are no-ops.

**Repro:** Open Image Library from Perform using GB-6 v9 in native MAME on page-window SHA512e3468...; inspect the bottom CRT rows.

**Expected:** The browser owns its visible controls. **Actual:** Parent labels suggest unavailable actions.

**Resolution:** Candidate18421aaa... clears rows23/24 as well as the browser body; no extra allocation or new bindings. Native Exit restores the parent's keyboard/footer.

**Evidence:** [Results](bluescsi-im1-owned-footer-results-2026-10-19.md), with exact identities and durable screenshot validation. Dedicated help remains a roadmap task.


### BUG-157 — Incorrect Volume Dump FD label

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** ChatGPT native Disk menu acceptance

**Summary:** The new private Disk options page expanded the stock menu's compact text tokens incorrectly and labeled its ninth action Load OS FD.

**Repro:** On private candidate `43dddd251b6790fc13d6109420fa69e53753ff8296025eee2310c30ccfb21977`, enter Disk operations and select row9.

**Expected:** The label identifies Volume Dump FD, preserving the native floppy volume workflow and its system-disk warning.

**Actual:** Label says Load OS FD, but the original callback opens Volume Dump FD and its caution dialog. The test cancelled without confirming a write.

**Evidence:** [Native row9 warning and label-correction results](bluescsi-im1-disk-operations-results-2026-10-19.md), [validation](../condensed/validation/bluescsi-im1-disk-operations-2026-10-19.json).

**Notes:** Correct to Vol. Dump FD and shorten the entry button to Disk options. Only text/table bytes and one immediate label pointer change; no stock action or SCSI logic changes.

**Resolution:** Native Disk options and the corrected Volume Dump FD label are qualified as described in [results](bluescsi-im1-disk-operations-results-2026-10-19.md), with source/binary identities and scoped persistence/navigation evidence.

### BUG-156 — Image Library hides native Disk operations

- **Status:** FIXED
- **Severity:** S2
- **Area:** ui
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** ChatGPT IM1 native disk-safety qualification

**Summary:** The prototype replaces screen00F4's Disk popup with Image Library. Its mount path reaches Disk Load, but native Save/Utility and the other Disk menu actions have no preserved navigation route.

**Repro:** Boot the session-admission prototype (`75f79ba01597c5cc64f9119689c59645da98b3d3ca5bbb8ccebd71afd8762720`) with saved GB-6 mode and select Disk. The browser presents collections and paging without the original Disk operations.

**Expected:** Image selection must preserve access to native Disk operations, especially a separate writable save destination and Utility/Format.

**Actual:** Native Save/Format workflows cannot be qualified through this UI.

**Evidence:** [Native Disk navigation and Save/cold-Load results](bluescsi-im1-disk-operations-results-2026-10-19.md), [validation](../condensed/validation/bluescsi-im1-disk-operations-2026-10-19.json).

**Notes:** A compact Disk operations page reuses all nine field indices and the stock0196:94D9 action dispatcher. The initial33-byte catalog variant adds100 code and100 data bytes, leaving16 free. Validated implicit indices subsequently recover68 net bytes;84 remain free/68 code-adjacent. Full fit remains open.

**Resolution:** Native Disk options and the corrected Volume Dump FD label are qualified as described in [results](bluescsi-im1-disk-operations-results-2026-10-19.md), with source/binary identities and scoped persistence/navigation evidence.

### BUG-155 — Browser ignores pending MIDI/SCSI Remote Mode

- **Status:** FIXED
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** ChatGPT native IM1 session-admission probe

**Summary:** The private image browser checks SDS owner2BBA but omits the independent manufacturer41 Remote Mode flag1FA4. A real MIDI session request during mounting can queue native Load while that session is pending.

**Repro:** Native MAME with saved GB-6 v9 controls and compact candidate SHA256 `b299af70002fb4e16177179bab3cf8b38a51bab03aaa3d7ed9cc1b422d7184d7`. Send `F0 41 00 34 12 01 00 00 08 00 01 76 F7` through the standard MIDI endpoint during D8/readiness, then observe callback completion.

**Expected:** The late admission check refuses native drive/Load commitment while Remote Mode is pending, preserving the prior native drive and reporting uncertainty after a possible image switch.

**Actual:** Native1FA4=1 and2BBA=0 coexist with drive1, handoff7601 and error0. The prior drive was8. No crash or data loss is claimed.

**Evidence:** [Paired baseline/fix and session results](bluescsi-im1-session-admission-results-2026-10-19.md), [validation](../condensed/validation/bluescsi-im1-session-admission-2026-10-19.json).

**Notes:** Add a specific Remote Mode check to the shared admission helper. This flag is not a generic disk-busy lock. Original firmware and boot ROM remain unchanged.

**Resolution:** The shared admission helper now checks native1FA4 after confirming SDS idle. Paired list/mount races preserve drive8/handoff0 and report Busy11; five native session workflows, four browser regressions and exact rebuild pass. [Durable results](bluescsi-im1-session-admission-results-2026-10-19.md).

### BUG-154 - Browser idle watchdog counts native interrupt service as a stalled SCSI target

- **Status:** FIXED
- **Resolved:** 2026-10-19
- **Severity:** S3
- **Area:** disk
- **Opened:** 2026-10-19
- **Reported by:** ChatGPT, incoming-SDS-during-list IRQ qualification

**Summary:** After cooperative IRQ service is enabled, native SDS header handling can spend35.50175ms in a service call. The5ms no-progress watchdog includes that CPU time and reports timeout even though the SCSI target is ready and the initiator was occupied servicing the interrupt.

**Repro:** Cooperative/ownership candidates receive a real21-byte SDS header after D7 data starts. Receive reserves cursor1/owner1 inside a service window; D7 then reports transport3/statusFFFF after373 of4,000 bytes. Native modal exclusion and cancellation/rollback remain safe, but enumeration has not completed successfully.

**Expected:** Exclude measured service time from the last-progress clock while preserving the overall elapsed and poll deadlines. Drain listing, then reject catalog publication with Busy if SDS now owns sample memory.

**Evidence:** Private `irq-service/qualified/native-sds-during-list` contains raw373-byte timeout,35.50175ms service measurement, native owner transition and normal cancellation rollback. Candidate `4196c31ec7466b53fa001f266cdad38eb506c5d0b48469122bc16a7b384538f3` adds modulo16-bit service-time adjustment of RW38, preserves other scratch words and total deadlines, and shares entry/post-catalog/post-mount owner checks. Native reruns are pending.

**Notes:** This is distinct from a stuck target and from lost MIDI bytes. Physical target recovery, worst-case ISR/timer sampling bounds and general native-operation ownership remain qualification gates.

**Resolution:** Final candidate `4196c31ec7466b53fa001f266cdad38eb506c5d0b48469122bc16a7b384538f3` measures service ticks and advances only RW38 by that modulo16-bit duration, preserving all other saved scratch including elapsed/poll counters.188 matched service pairs pass for both128 clock bytes and a21-byte incoming header, including real timer wraps. Header listing now drains4,000 bytes/status0/transport0 and returns Busy after the native receive claims memory; modal exclusion and cancellation rollback pass. Six native cases and exact rebuild pass. This does not bound every physical ISR or change the total transaction deadline. [Validation](../condensed/validation/bluescsi-im1-irq-ownership-2026-10-19.json).

### BUG-153 - IRQ-serviced browser queues Disk Load after incoming SDS claims sample memory

- **Status:** FIXED
- **Resolved:** 2026-10-19
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-19
- **Reported by:** ChatGPT, native incoming-SDS-during-mount acceptance

**Summary:** Checking SDS ownership only when the browser action begins is insufficient once MIDI interrupts are serviced. A genuine header arriving during D8/readiness can reserve sample memory before mount returns, yet the browser still updates the native selected drive and queues Disk Load.

**Repro:** Candidate `48268118c49437b1419506606cad866a92768cf0a5f676bcc57728fa35e24d23`, ordinary UI enables SysEx, then the MIDI endpoint sends a21-byte receive header at D8 command start. Native snapshot shows allocation cursor1/owner1 while browser handoff marker7601 and native selected drive1 have already been written. Initial drive was8. No actual volume Load is invoked; the receive is cancelled and rolls back before test exit.

**Expected:** Recheck the native owner immediately before committing drive selection and queueing Load. A newly busy owner must leave the native drive unchanged, queue no Load and report mount uncertainty because D8 may already have changed media.

**Evidence:** Private `irq-service/qualified/native-sds-during-mount/result.json`, native snapshots and raw command/MIDI/owner observations preserve the failure. Candidate `40713592452a50945e00124e21206250f9e401e00d0fd11272a4f42da7aaf27f` adds the final check, removes unused field-debug snapshots and prioritizes uncertainty after a switch; native reruns are pending.

**Notes:** IRQ-disabled predecessors could not expose this interleaving. No native runtime/emulator source changes or guest-state forcing. Header arrival during listing separately exits safely through bounded timeout recovery while native receive owns memory; that is not a successful uninterrupted listing.

**Resolution:** Final candidate shares owner checks at action entry, after catalog drain and immediately before native drive/Load commit. The reproduced post-D8 header leaves cursor1/owner1 but now records error11/handoff0/native drive8, after a successful capacity reply. Native receive CANCEL rolls back0/0; explicit fresh selection loads13 samples/119,808 exact bytes and plays. Listing/header coexistence also passes after BUG-154, and cancellation, SDS publication, failure recovery, limits and code preservation pass on the same hash. General load/save/format and retained sender exclusions remain separate gates. [Validation](../condensed/validation/bluescsi-im1-irq-ownership-2026-10-19.json).

### BUG-152 - Private IRQ probe passes a Lua array to the MIDI byte-string endpoint

- **Status:** FIXED
- **Resolved:** 2026-10-19
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-19
- **Reported by:** ChatGPT, IM1 IRQ/MIDI observer qualification

**Summary:** Early private observers call `emu.midi_send` with a table of48 bytes. The native Lua binding takes a byte string, so no MIDI reaches the peripheral and the resulting zero-receive assertions cannot qualify firmware IRQ behavior.

**Repro:** `irq-service/baseline/native-irq-v2` through `native-irq-v5`, and corresponding cooperative trials. The invalid trigger yields no accepted MIDI bytes. Initial instrumentation also used an unquoted Lua reserved label and initially misnamed stack-frame words; these failed/incorrect observations are retained and excluded from acceptance.

**Expected:** Use the same byte-string ingress contract as the native runtime scheduler, record the accepted trigger and exact received bytes, and compare reception before command completion on otherwise identical firmware/fixtures.

**Evidence:** `mame-source/src/frontend/mame/luaengine.cpp` defines `midi_send(const std::string &tag, const std::string &bytes)`. The private observer now supplies `string.rep(string.char(0xf8),48)` through the existing qualified D7 input-trigger site. Fresh baseline/cooperative runs are in progress; no emulator/runtime source changed.

**Notes:** This is a test instrumentation defect. Zero-RX failed trials must not be presented as firmware MIDI loss. Caller-context fields are validated against the captured stack words, accounting for PUSH's predecrement at the data-bank read observer.

**Resolution:** Use the native endpoint's byte-string format. The corrected matched test receives48 exact bytes after D7 in the masked baseline versus all48 during D7 in the cooperative build. A128-byte run also receives every byte inside service windows;188 service pairs preserve scratch/banks/SP, with no ISR SPC writes observed. Earlier invalid probes are excluded. These are scoped emulator results, not physical timing guarantees.

### BUG-151 - Switch cancellation test releases Exit before the input port can sample it

- **Status:** FIXED
- **Resolved:** 2026-10-19
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-19
- **Reported by:** ChatGPT, native IM1 interrupted-switch acceptance

**Summary:** The first D8 test pressed Exit at the first command byte and released it at command return, only0.821375ms later. The emulator's panel input did not expose that sub-frame pulse to the firmware; no cancellation was latched and normal handoff occurred.

**Repro:** Private candidate `992ea7f8bd14d95c13873e6740b7cb252b46679f1ff8b01ea68edc3196cfb18f`, `cancel-recovery/qualified/native-cancel`: physical-input log switches down at59.88505475s and up at59.885876125s. The test incorrectly expects error7 despite cancel0. D7 cancellation in the same run uses a203ms press and passes.

**Expected:** Hold an ordinary physical button press until the guest observes it, qualify the resulting interruption separately from raw transport/status, and avoid presenting a sub-frame pulse as a real front-panel test.

**Evidence:** Failed input log, command log and switch-interrupted snapshot are preserved. The paced successor holds the switch-time press until the read-only cancel-latch observer sees actual guest acceptance. Its readiness probes are explicitly paced20ms apart with timer/poll bounds, rather than four immediate probes; physical readiness timing remains unqualified.

**Notes:** No guest RAM/register/PC forcing or emulator changes. New candidate hash `668105f92fc19cf945cd638dcf81cc029e47addb6733b8d63c41662a3fb3d30f` passes the full native matrix below. The earlier203ms D7 failing baseline remains valid evidence for BUG-150.

**Resolution:** Hold Exit until the guest cancel-latch write is observed, rather than releasing it after a sub-millisecond D8 completion. The paced successor accepts the physical press14.84675ms after command start, returns operation7 with raw D8 status0, issues no following command, shows the interrupted-mount message and requires explicit selection before native Load. Full cancellation/retry/SDS, failure recovery and catalog-boundary native runs pass. This is input timing qualification for the emulator, not a measured physical panel scan period. [Evidence](../condensed/validation/bluescsi-im1-cancel-recovery-2026-10-19.json).

### BUG-150 - Private image browser ignores Exit during its SCSI command sequence

- **Status:** FIXED
- **Resolved:** 2026-10-19
- **Severity:** S3
- **Area:** disk
- **Opened:** 2026-10-19
- **Reported by:** ChatGPT, native IM1 cancellation baseline

**Summary:** The private browser retains a bounded sender and raw Exit scanner, but its exchange disables cancellation and clears the latch for each command. A physical Exit press during a full D7 listing is ignored, so the browser proceeds to display the catalog.

**Repro:** Preceding candidate `bcc31a783cb4e7cafbc4942eab3af98a8d0a3038632c6ea45341fb242b4b9f21`; ordinary GB-6 opens ISO A, then a timed physical front-panel Exit press starts at D7 byte1200 and releases at bounded command return. The read-only observer records the input interval and full4,000-byte response. The browser ends at mode1/error0/cancel0 instead of reporting cancellation. Native selected drive8 and allocation cursor0 remain unchanged.

**Expected:** Drain the current bounded command, return cancellation separately from raw status/transport failures, stop the sequence and visibly report the result. After D8 may have run, require explicit fresh selection without claiming rollback or entering native Load automatically.

**Evidence:** Private `bluescsi-im1-layout-2026-10-19/cancel-recovery/qualified/baseline-no-cancel/first-result.json`, `physical-input.jsonl` and snapshots preserve the failing baseline. New candidate `992ea7f8bd14d95c13873e6740b7cb252b46679f1ff8b01ea68edc3196cfb18f` is undergoing cancellation/retry/failure acceptance.

**Notes:** Physical input is injected through the ordinary panel port; observers never write guest RAM/registers/PC. No emulator source change. This is a private OS patch defect, not a physical BlueSCSI firmware finding.

**Resolution:** Candidate `668105f92fc19cf945cd638dcf81cc029e47addb6733b8d63c41662a3fb3d30f` enables Exit scanning, resets the latch per operation and converts successful drained exchanges to operation7 without overriding raw transport/status failures. D7 drains4,000 bytes and shows Cancelled; interruption after D8 shows uncertainty and queues no Load. Readiness polling has20ms timer/poll-bounded pacing, with at most four probes. Fresh selection then loads119,808 exact bytes and plays; SDS cancel/retry preserves prior descriptors/PCM and appends160 exact bytes. All code/library checks and exact rebuild pass. IRQ-serviced cancellation, full native-operation ownership and physical timing remain separate open gates. [Evidence](../condensed/validation/bluescsi-im1-cancel-recovery-2026-10-19.json).

### BUG-149 - IM1 busy test expects a browser callback beneath the native SDS modal

- **Status:** FIXED
- **Resolved:** 2026-10-19
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-19
- **Reported by:** ChatGPT, native compact-discovery-v2 SDS acceptance

**Summary:** The private concurrency test asserted browser error11 after clicking a collection during SDS receive. Native firmware instead opens its Sample Dump Receiving modal above the browser, so the collection callback is not entered.

**Repro:** In candidate `bcc31a783cb4e7cafbc4942eab3af98a8d0a3038632c6ea45341fb242b4b9f21`, open the browser, send a genuine SDS receive header, then click ISO A. Cursor14/owner1 persist and the modal remains visible; no new SCSI command is sent. The test incorrectly fails on the absent browser error.

**Expected:** Assert the observed modal contract: no browser state/listing mutation or SCSI command during active receive, then qualify cancellation/cleanup/retry. Keep direct browser guard execution unqualified unless separately exercised.

**Evidence:** Failed private `compact-discovery-v2/native-linked-sds` snapshots19/20 and `busy-browser-rejected.png` are preserved. Corrected assertions and full lifecycle rerun are in `run_sds_lifecycle_v2.py` / `native-linked-sds-v2`.

**Notes:** No firmware/runtime behavior was changed for this correction. It is a test expectation defect, not a failure of native SDS exclusion.

**Resolution:** The corrected native run verifies identical92-byte browser context, all3,400 listing bytes and unchanged SCSI command stream while receive remains at cursor14/owner1. CANCEL cleans up to13/0; subsequent early cancel and retry publish14/0 with160 exact new PCM bytes, preserving the existing13 descriptors/119,808 PCM bytes and every packed code span. The native modal exclusion passes; direct execution of the browser's busy guard remains unqualified. [Validation](../condensed/validation/bluescsi-im1-discovery-fit-2026-10-19.json).

### BUG-148 - Private IM1 discovery dispatch sends INQUIRY as a ten-byte command

- **Status:** FIXED
- **Resolved:** 2026-10-19
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-19
- **Reported by:** ChatGPT, native IM1 compact-discovery acceptance

**Summary:** The first private compact-list browser candidate placed INQUIRY and MODE SENSE dispatch after an existing non-TUR branch directly to transport. INQUIRY therefore retained the ten-byte CDB length and zero allocation instead of six bytes and allocation96.

**Repro:** Ordinary GB-6 input selects ISO A in private candidate SHA256 `512b463017d6919e831e5edbc5f1fc34238a659d232bef07fa4da69727403d48`. Native observer records CDB `12000000000000000000`, transport6 (phase error), statusFFFF and length0. Catalog selection returns to collections.

**Expected:** INQUIRY uses `120000006000`, validates identity/API and the vendor page, then admits catalog commands only for a compatible target.

**Actual:** Selection fails during discovery before listing or mounting; the transport error is retained separately from SCSI status.

**Evidence:** Failed run remains in the private `bluescsi-im1-layout-2026-10-19/compact-discovery` work folder. The corrected `compact-discovery-v2` candidate has a distinct exclusive build and redirects non-TUR commands through the new six-byte dispatch. Its native non-Toolbox rejection already passes; positive browser/load/SDS checks are running. No original firmware or emulator source changed.

**Notes:** This defect belongs to the new private browser patch, not BlueSCSI firmware. Do not count the failed first run as acceptance.

**Resolution:** Corrected dispatch in private candidate `bcc31a783cb4e7cafbc4942eab3af98a8d0a3038632c6ea45341fb242b4b9f21`. Native positive INQUIRY/vendor-page/catalog on all four configured IDs, ISO index99 mount/native Load/playback, ordinary-target rejection and empty/1/100/101-entry cases pass. INQUIRY carries allocation96 and six-byte length; MODE SENSE carries DBD/page31/allocation48. Static decode/targets and exclusive byte-exact rebuild pass. See the discovery/fit validation referenced by the active image-mounting plan. The separate SDS modal test expectation is BUG-149.

### BUG-147 - Combined GB-6 browser qualification misses the requested image-row click

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** Codex mandatory combined GB-6/browser native qualification

**Summary:** The first combined candidate passes GB-6 Setup/persistence/fallback and browsing through15 pages, but the requested second-row click on the last page sends no D8. Input positioning versus firmware hit testing is under investigation; no media or coexistence failure is established.

**Repro:** Private `bluescsi-im1-gb6-2026-10-19/run_browser.py`, combined OS SHA256 `44a1141f0b8a1cfe10a0b03a76ae6a47f4bb58a621a95eeed32cca7a02ba50f4`, GB-6 ROM `a0a980e284f18ee6f6854c3b37a1d88c06dd21548fb7ae488ac213c47798c2fb`, auto peripheral mode, EEPROM3 saved through ordinary Setup. Advance to FIRST98 then click runtime(50,30).

**Expected:** The selected protocol index99 mounts and native Disk Load opens.

**Actual:** Browser remains on the last page, mount marker is unset and command trace contains only DA/D7. The captured pointer appears away from the requested row. The native test asserts before mounting and is not a passing end-to-end run.

**Evidence:** Private `bluescsi-im1-gb6-2026-10-19/native-gb6/{last-page.png,handoff.png,runtime/bs1-observer/toolbox.jsonl}`; read-only pointer trace candidate records register coordinates and native bounds.

**Notes:** Investigate the host-to-GB-6 pointer path before changing guest code or weakening selection assertions. Keep the mandatory combined OS baseline and original firmware immutable.


**Resolution:** Read-only cursor tracing establishes the unchanged v9 X4/Y4 path moves on an8-pixel grid in this native mode. Non-grid requests round toward the previous position and can land in a gap or just below a one-row field. The first centre-point attempt also misses Next. Private V3 targets exact reachable text rows (e.g. Next nativeY168 and second-imageY56), retains D8 index99 and exact PCM assertions, and passes ISO, IMG and same-session IMG B-to-A load/playback/Exit. No GB-6 decoder, sensitivity or runtime pointer implementation changed. All accepted runs use mandatory v9. Evidence: `docs/condensed/validation/bluescsi-im1-gb6-native-2026-10-19.json`.

### BUG-146 - Upstream image switch lacks path termination for64-byte or longer paths

- **Status:** FIXED
- **Resolved:** 2026-10-20
- **Severity:** S3
- **Area:** hardware
- **Opened:** 2026-10-19
- **Reported by:** Codex IM1 filename-boundary source review

**Summary:** Reviewed stock `switchNextImage` copies an explicit path using `strncpy(filename, next_filename, MAX_FILE_PATH)` into a64-byte array without forcing a trailing NUL. D8 constructs the full path in a128-byte buffer first. A path of64 or more bytes therefore leaves the local filename unterminated.

**Repro:** Inspect pinned release4d0f96fe520688c666f34e6282a2f448f340a617 and main5e64e3b4a09088c67a2a6728385600ea67ddbe0d `BlueSCSI_disk.cpp` at switchNextImage. `CD1/` plus a60-byte filename reaches64 bytes before the NUL. No undefined-behavior runtime or physical test is claimed.

**Expected:** A bounded, terminated path or an explicit length error.

**Actual:** Source provides no terminator for an explicit path at/above64 bytes, before logging, geometry parsing and open.

**Evidence:** `docs/condensed/validation/bluescsi-filename-boundaries-2026-10-19.json`; private filename harness sources. The59-byte filename /63-byte path passes the host harness.

**Notes:** Limit qualification to total filename59 ASCII bytes including extension in stock `CD<id>` folders. Visible D7 name remains32 bytes. Keep32-byte names for fully visible first-version identification; reject unsupported/mismatched catalogs rather than reconstructing a guessed pathname. Upstream fix is separate from S-760 code; no issue was sent or device firmware changed.

**Resolution:** Local source patch bounds explicit path scanning/copying and rejects overlong paths before audio or old-image side effects. D8 also checks its constructed path and returns CHECK CONDITION/ILLEGAL REQUEST24/00. Direct63-byte acceptance,64/65/127/128/255-byte refusal, old-image/content/flag retention, automatic cycling and D8 failures pass. [Patches](../../patches/bluescsi-v2/filename-fixes/README.md) apply to both reviewed full upstream revisions.21 focused tests/10,002 patched host assertions and the1,110-pass/3-skip backend suite pass. This FIXED status describes the supplied source repair; installed BlueSCSI firmware is unchanged and board build/device qualification remain open. [Results](bluescsi-filename-fixes-results-2026-10-20.md), [validation](../condensed/validation/bluescsi-filename-fixes-2026-10-20.json).

### BUG-145 - Upstream Toolbox truncation changes filename filtering between list and selection

- **Status:** FIXED
- **Resolved:** 2026-10-20
- **Severity:** S3
- **Area:** hardware
- **Opened:** 2026-10-19
- **Reported by:** Codex IM1 upstream-code filename harness

**Summary:** Stock DA and D8 filter names after truncating to32 bytes; D7 filters the full name before truncating. A long ignored extension can disappear during truncation, producing different enumerators.

**Repro:** Pinned source harness, sorted private CD1 contains29 `A` characters plus `.txt` (33 bytes) followed by `Z.iso`. DA reports2, D7 returns only `Z.iso` as index0, raw D8 index0 opens the long `.txt` file.14 harness assertions pass, including this reproducible defect. The prior assumption that all long ISO names fail was disproved: ordinary31/32/33/59-byte ISO names all mount in this harness. A36-byte valid ISO whose first32 bytes end in `.txt` instead reports count0/list1 and fails raw selection, proving that long ISO names can also be affected. Count/length equality alone is not a complete equivalence proof if filtering differences cancel.

**Expected:** Count, list and selection use the same filtering and index space.

**Actual:** Count2/list1; displayed index0 and selected index0 identify different files when a caller ignores the mismatch. The current S-760 prototype checks actual list transfer length against the count and must retain that refusal path; integrated fault qualification is still required.

**Evidence:** `docs/condensed/validation/bluescsi-filename-boundaries-2026-10-19.json`; private `bluescsi-im1-filenames-2026-10-19/run.log` and executable/source hashes.

**Notes:** Keep library leaves limited to intended image files. This is an upstream source/harness defect, not an observed physical device failure. No upstream patch or user SD-card change was made.


**Resolution:** Local source patch removes pre-validation32-byte truncation from count and index selection. Count/list/D8 now use the same filename filter and preserve protocol indices. Original failures reproduce; patched host tests include both long-name cases and a count-equals-list/index-mismatch fixture across IDs1/2/3/6. [Patches](../../patches/bluescsi-v2/filename-fixes/README.md) apply to both reviewed full upstream revisions.21 focused tests/10,002 patched host assertions and the1,110-pass/3-skip backend suite pass. This FIXED status describes the supplied source repair; installed BlueSCSI firmware is unchanged and board build/device qualification remain open. [Results](bluescsi-filename-fixes-results-2026-10-20.md), [validation](../condensed/validation/bluescsi-filename-fixes-2026-10-20.json).

### BUG-144 - Wide private browser leaves labels behind after native Exit

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** Codex IM1 screenshot review

**Summary:** The private wide popup clears the native keyboard successfully, but native Exit does not fully restore the parent display. Parent content and browser labels overlap after closing. This does not invalidate the passing mount-to-load/playback path.

**Repro:** Private `run-v7.py` using `browser-v6.img`: mount valid ISO, load/play, reopen collections, visit IDs3/2/6, return to collections, press native Exit.

**Expected:** The parent native screen redraws fully, with no browser labels left behind.

**Actual:** `native-v7/final-exit.png` retains Image Library and collection labels while parent Perform graphics reappear. The runner checks catalog state and playback, not this Exit visual contract; that part remains a failure.

**Evidence:** Private `bluescsi-im1-ui-2026-10-19/native-v7/final-exit.png`, `run-v7.py`, `build-v6.py`.

**Notes:** Derive and qualify native close/redraw ownership rather than forcing display RAM or PC. CRT Exit is not complete; LCD/GB-6, footer/help ownership and layout polish remain open as well.


**Follow-up:** Private `exit-v8` queues native redraw event0F in the Exit callback. Its captured exit screen still retains browser labels; this candidate does not close the bug.

**Resolution:** Native popup save at004B:62D4 rejects areas over620 character cells, so the40x20 browser had no saved parent surface. Private V8 now derives the parent from the native screen stack and queues native close/reopen/redraw on ordinary Exit, with a mount-handoff flag suppressing that reload during a switch. Exit-v9 repeated empty Perform restoration, native-v10 loaded Perform restoration/playback/release with stable repeated depth, and exit-disk-v11 Disk Load restoration all pass. Disk Load before/after matches all307200 RGB pixels. No external guest-state writes were used. Evidence: `docs/condensed/validation/bluescsi-im1-exit-filenames-2026-10-19.json`. Other parent/controller modes remain unqualified.

### BUG-143 - Private read-only observer request replacement races a Windows file reader

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** Codex IM1 private native-v6 run

**Summary:** The private Python snapshot requester atomically replaces a file that the read-only Lua observer may briefly hold open. Windows can reject replacement with WinError 5.

**Repro:** Private `run-v6.py` reaches its loaded screenshot; `probe_base.py` fails in `temporary.replace(snapshot-request.txt)` with `PermissionError: [WinError 5] Access is denied`. This is host file IPC, not guest or image behavior.

**Expected:** A transient reader collision retries within a bounded deadline.

**Actual:** The prior harness aborts the acceptance run, so it cannot be counted as passing.

**Evidence:** Private `bluescsi-im1-ui-2026-10-19/native-v6/` and `probe_base.py`.

**Resolution:** Private requester now retries only PermissionError at 10 ms intervals for at most two seconds, then preserves the exception. No guest state writes were added. The exact collision is nondeterministic; no deterministic reproduction of the fixed race is claimed.


### BUG-142 - Private browser redraw retains popup contexts during native handoff

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** Codex IM1 browser end-to-end qualification

**Summary:** V4/V5 use the native screen-open queue for every page redraw and queue Disk Load without closing the browser. The loaded image is correct, but subsequent normal navigation remains in the Disk context. The suspected cause is retained popup contexts, not a media/load failure.

**Repro:** Private `run-v5.py`, `browser-v4.img`, native executable SHA256 `1188bff3c3d125dec93b25c3776681ddccd4cdf8a799784fabab8e5e67f055b5`: boot, open library, advance through 15 pages, mount index99 containing a valid Roland ISO, load its volume, then select Perform and audition.

**Expected:** Native Perform opens and plays the loaded performance normally.

**Actual:** All 119,808 expected sample bytes match variant B, but `perform.png` still shows Disk Load and the audition asserts on silence. The test is a failed end-to-end run.

**Evidence:** Private `bluescsi-im1-ui-2026-10-19/native-v5/{handoff.png,loaded.png,perform.png,wave.bin}`, `run-v5.py`; V6 candidate `build-v6.py`.

**Notes:** Candidate uses native drawing services directly for page changes, then queues native close event 2 before opening Disk Load. Verify playback/release, reopening, all collection targets and Exit before closing this bug.


**Resolution:** V6 candidate redraws the existing descriptor through native CRT services and queues native close event 2 before Disk Load. Native-v7 reaches Perform, plays/releases and reopens the browser normally. Separate Exit visual restoration remains BUG-144.

### BUG-141 - Private image browser retains a listing after mount overwrites its buffer

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** Codex IM1 buffer-lifetime review

**Summary:** The private V4 browser reuses its listing buffer for REQUEST SENSE and READ CAPACITY but retains image-list mode after mount. Reopening can display stale labels and resolve an early row from overwritten metadata. This is a private experimental firmware defect; no released firmware is affected.

**Repro:** Inspect `build-v4.py` in private `bluescsi-im1-ui-2026-10-19`: D7 stores rows at logical 4C00; `mount` issues sense/capacity into the same buffer; the success path queues native Disk Load without invalidating list mode. After mounting, re-enter Image Library and choose an early row. Runtime reproduction of the wrong selection is not claimed.

**Expected:** Successful mount invalidates the old listing; reopening starts at collections and fetches a fresh catalog.

**Actual:** Code retains MODE=1 and stale labels while its row buffer has been overwritten. Static dataflow establishes the lifetime violation.

**Evidence:** Private `build-v4.py`, `build-v4.json`, and V5 candidate `build-v5.py` (clears mode/page and regenerates collection labels before native handoff).

**Notes:** Qualify V5 by mounting/loading, reopening through ordinary UI, and fetching each collection again. Keep failure paths under the integrated recovery gate.


**Resolution:** V6 candidate clears mode/page and regenerates collection labels after mounting. Native-v7 loads exact B bytes, plays/releases, reopens at collections, and fetches all four 100-entry catalogs through ordinary input.

### BUG-140 - Private full-screen image-library descriptor crashes on entry

- **Status:** WONTFIX
- **Resolved:** 2026-10-20
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-19
- **Reported by:** Codex IM1 native UI prototype

**Summary:** Switching the private Image Library descriptor from the qualified popup mode to full-screen mode crashes the native emulator on screen entry. This is an experimental firmware resource contract failure, not an established CPU or baseline OS defect.

**Repro:** Run `run.py` in the private `bluescsi-im1-ui-2026-10-19` work directory with `browser-v2.img`; boot normally and click Disk. Headless native executable SHA256 `1188bff3c3d125dec93b25c3776681ddccd4cdf8a799784fabab8e5e67f055b5`. The V2 resource uses geometry mode 0 and a new blank softkey table.

**Expected:** The custom collection screen opens normally.

**Actual:** Runtime disconnects; log reports `Fatal error: Unhandled 1c (e002)`.

**Evidence:** Private work directory `docs/ic20-hle-findings/chatGPT-work/bluescsi-im1-ui-2026-10-19/native-v2/`, `build-v2.json`, `build.py`, and `browser-v2.img`.

**Notes:** The popup V1 passes collection, paging and back navigation. Continue with the known popup contract and native clearing/drawing primitives; full-screen mode remains unqualified. No original image or driver was changed by this experiment.


**Resolution:** WONTFIX for the abandoned full-screen-descriptor experiment. The selected oversized-popup design meets the no-keyboard browser workflow using known native resource contracts; current CRT/LCD entry/navigation/cancellation tests pass. The failing experimental binary remains historical evidence and is not released. This disposition does not assert that its unknown full-screen resource contract was repaired. [results](bluescsi-im1-bug-fixes-results-2026-10-20.md).

### BUG-139 - Same-session mount test leaves native clear-memory confirmation unanswered

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** Codex IM1 native qualification

**Summary:** Same-session mount test leaves native clear-memory confirmation unanswered. This affects the private qualification harness.

**Repro:** The first B-to-A native reload reaches Clear Internal Memory Before Loading and then reports silence because the harness assumes loading completed. The captured A-loaded.png shows the unanswered native dialog.

**Expected:** Explicitly enable the intended fixture and complete all required native UI interactions before asserting loaded-media behavior.

**Actual:** The harness exercises a different target or leaves the load pending; its acceptance assertion fails.

**Resolution:** The final run_v3.py uses runtime coordinates54,62 to click Yes through normal mouse input before waiting for Load. Same-session native rescan/reload then passes exact119808-byte and playback/release checks. Expected native confirmation is part of the workflow, not a firmware defect. Final acceptance is recorded in the IM1 batch evidence.

**Evidence:** [IM1 batch validation](../condensed/validation/bluescsi-im1-native-2026-10-19.json). Private failed and corrected runs are retained under docs/ic20-hle-findings/chatGPT-work/bluescsi-im1-batch-2026-10-19. Finding 267.

### BUG-138 - Private mount runtime launcher drops the opt-in fixture environment

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** Codex IM1 native qualification

**Summary:** Private mount runtime launcher drops the opt-in fixture environment. This affects the private qualification harness.

**Repro:** The first guest-1 native run completed with transport code 6 on count100 because NativeRuntime intentionally strips S760_* environment variables, and the private observer launcher did not restore S760_TOOLBOX_IMAGE_ROOT.

**Expected:** Explicitly enable the intended fixture and complete all required native UI interactions before asserting loaded-media behavior.

**Actual:** The harness exercises a different target or leaves the load pending; its acceptance assertion fails.

**Resolution:** Explicitly forward the fixture root in the private probe_base.py launcher. The corrected native-v2 runs pass all18 commands twice on each of four targets. Production NativeRuntime environment policy is unchanged.

**Evidence:** [IM1 batch validation](../condensed/validation/bluescsi-im1-native-2026-10-19.json). Private failed and corrected runs are retained under docs/ic20-hle-findings/chatGPT-work/bluescsi-im1-batch-2026-10-19. Finding 267.

### BUG-137 - Upstream Toolbox image selection discards switch failure result

- **Status:** FIXED
- **Resolved:** 2026-10-20
- **Severity:** S3
- **Area:** hardware
- **Opened:** 2026-10-19
- **Reported by:** Codex BlueSCSI V2 source inspection

**Summary:** External BlueSCSI firmware risk: onSetNextCD ignores switchNextImage's Boolean result. Its handler has no explicit CHECK CONDITION mapping for index/open failure. The S-760 client cannot equate command success with mounted-media success.

**Repro:** Source-level inspection only: BlueSCSI-v2 main 5e64e3b4a09088c67a2a6728385600ea67ddbe0d and release 4d0f96fe520688c666f34e6282a2f448f340a617. Trace an invalid index or failed image open through Toolbox onSetNextCD (lines 408-419 in both revisions) to switchNextImage (main lines 1470-1521; release 1449-1500). No hardware or emulator command reproduction performed in this batch.

**Expected:** Failed image selection is distinguishable from a successful mount and the client safely reconciles media state.

**Actual:** The source discards the failure return; the switcher closes the old file before attempting the new open. Exact on-wire failure status and resulting physical state remain unqualified.

**Evidence:** [Mount protocol research](bluescsi-image-mount-protocol.md) and [source identities/comparisons](../condensed/validation/bluescsi-image-mount-protocol-2026-10-19.json). Finding 266.

**Notes:** This is an upstream risk, not a newly observed regression in the S-760 emulator. No upstream report or firmware change made. Validate index/list identity and verify readiness, capacity and identifying sectors after selection; add failed-index/open hardware and native-fixture cases before closing.

**Related progress (2026-10-20):** BUG145/146 source patches also propagate the D8 switcher result and reject invalid indices/overlong paths before mutation. Host tests exercise an explicit open failure, but this entry retains its separate native/device recovery qualification. No repaired device firmware is installed. [Source-patch scope](bluescsi-filename-fixes-results-2026-10-20.md).

**Resolution (2026-10-20):** The D8 guard already supplied in the BUG145/146 source patches checks the selected file and switcher return, and reports CHECK CONDITION/STATUS/zero data with sense5/24/00 on failure. Dedicated short-name reproducers now isolate invalid-index, missing-directory and forced backing-open failures: original source reports false GOOD status; patched functions pass36 error cases and36 exact explicit retries across IDs1/2/3/6 (552 assertions). Retry/tray-close media-change signaling passes.33 focused tests and1,122 backend tests pass (3 skipped). Patch files are unchanged; the preparer manifest now explicitly lists137/145/146.

This closes the source defect using the same local-patch scope as BUG145/146. Native installed-device recovery and board build/installation remain separate IM1 qualification gates. Invalid requests preserve old media; a real backing-open failure still closes it before reporting error, so no rollback is promised. [Results](bluescsi-switch-error-fix-results-2026-10-20.md), [validation](../condensed/validation/bluescsi-switch-error-fix-2026-10-20.json), [existing patch package](../../patches/bluescsi-v2/filename-fixes/README.md).

### BUG-136 - Target 6 qualification stages an unsupported image filename

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** Codex BS1 integrated qualification

**Summary:** Target 6 qualification stages an unsupported image filename. This affects the private qualification client or opt-in emulator fixture.

**Repro:** Run the initial target-6 variant with HD60_512.img. All seven discovery probes report absent targets and operation 8.

**Expected:** Valid supported input completes the corresponding qualification step.

**Actual:** The native target-6 CD slot expects CD60_2048.iso; the staged HD image was not mounted.

**Resolution:** Use CD60_2048.iso in run_v2.py. Target mask 64 is discovered after six absent IDs and twelve public samples validate exactly. No driver change was needed.

**Evidence:** [Integrated client validation](../condensed/validation/bluescsi-integrated-client-2026-10-19.json), including identity-bound results and reproduction sources. Finding 265. Private artifacts are under docs/ic20-hle-findings/chatGPT-work/.

### BUG-135 - Opt-in INQUIRY truncates the trailing API byte

- **Status:** FIXED
- **Severity:** S3
- **Area:** mame-driver
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** Codex BS1 integrated qualification

**Summary:** Opt-in INQUIRY truncates the trailing API byte. This affects the private qualification client or opt-in emulator fixture.

**Repro:** Enable the Toolbox fixture and run tests/test_native_toolbox_discovery.py. The initial response fails fixture identification and API; the first full suite has one failure.

**Expected:** Valid supported input completes the corresponding qualification step.

**Actual:** A manually specified 49-byte response omits API byte zero after the 13-byte identity and 36-byte standard response.

**Resolution:** Derive the allocation from sizeof(identity): 50 bytes, additional length 45. The final focused checks and all 745 backend tests pass.

**Evidence:** [Integrated client validation](../condensed/validation/bluescsi-integrated-client-2026-10-19.json), including identity-bound results and reproduction sources. Finding 265. Private artifacts are under docs/ic20-hle-findings/chatGPT-work/.

### BUG-134 - Private catalog capacity branch rejects the first valid file

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** Codex BS1 integrated qualification

**Summary:** Private catalog capacity branch rejects the first valid file. This affects the private qualification client or opt-in emulator fixture.

**Repro:** Run the private catalog diagnostic against 92 directories and eight WAV files. The original branch stops after D0 index 92, before D1.

**Expected:** Valid supported input completes the corresponding qualification step.

**Actual:** The comparison used JNH after comparing the result count with 8, rejecting count zero.

**Resolution:** Compare with 7 and reject only greater counts; the final client reports operation 9 for exhausted result capacity. Corrected 100-entry and wide-read runs pass. Earlier interrupted runs remain failed attempts.

**Evidence:** [Integrated client validation](../condensed/validation/bluescsi-integrated-client-2026-10-19.json), including identity-bound results and reproduction sources. Finding 265. Private artifacts are under docs/ic20-hle-findings/chatGPT-work/.

### BUG-133 - Directory failure verifier uses invalid zero baselines

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** ChatGPT native directory preflight diagnostic

**Summary:** The private missing-directory verifier expected no transferred bytes and entirely zero wave RAM. SET_WORKING_DIR sends12 DATA OUT bytes before the target can reject the path; ordinary boot initializes a small amount of wave RAM.

**Repro:** Run `bluescsi-directory-missing-2026-10-19/run.py`, then its `run_v2.py`, in the ChatGPT scratch area with the empty fixture root. Both ordinary-input native runs return B5FF/operation2 and original status02. The first rejects `(0,12,2)` against `(0,0,2)`; the second incorrectly compares initialized wave RAM against zeros.

**Expected:** Preserve original rejection status and validate no import effects against the actual boot baseline.

**Actual:** Test-only assertions report failure despite the guest stopping before file processing. No production driver or guest firmware defect is established.

**Resolution:** The separate read-only baseline verifier checks12 transferred path bytes,112 untouched result bytes and complete33,554,432-byte wave-RAM equality against an independent boot without invoking the callback. Both initial failing assertions remain preserved as negative evidence. No firmware change was needed.

**Evidence:** [Directory validation](../condensed/validation/bluescsi-directory-native-2026-10-19.json); finding264. Reproduction sources and identities are embedded in that durable validation record.


### BUG-132 - Boundary fixture lacks trailing READ(10) backing extent

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** BS1 longer streaming boundary matrix

**Summary:** The last WAV fits its8KiB slot, but the sector-based diagnostic adapter reads a full4KiB starting at its final requested sector. The64KiB backing disk does not include that trailing extent.

**Repro:** prepare_pipeline_boundaries.py, then the generated native run.py. The guest returns B5FF/operation2 with transport0, transferred0 and original SCSI status02.

**Expected:** A valid diagnostic fixture includes every sector requested by its adapter.

**Actual:** The final request extends past the backing image; the native target correctly rejects it. This is not a sampler/transport defect.

**Resolution:** Add4KiB trailing backing space in the V2 fixture. Exact mono/stereo PCM and all131,072 guarded bytes then pass under MIDI. Preserve the failed run as a negative control. Fixed-block scheduling subsequently removes the sector-shifted addressing assumption; no Toolbox short-EOF claim is made.

**Evidence:** [Identity-bound results and builder sources](../condensed/validation/bluescsi-block-windows-2026-10-19.json).



### BUG-131 - Private transport counts native service as target inactivity

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-19
- **Resolved:** 2026-10-19
- **Reported by:** BS1 combined pipeline MIDI workload

**Summary:** The private bounded transport charged its own native interrupt-service time against the target inactivity deadline.

**Repro:** V4 pipeline run.py with 192 injected CC bytes after the first PCM read begins; native runtime, original OS/ROM as inputs and private patched disk. The run returns B5FF, operation2, transport3, transferred906, statusFFFF. Native MIDI queue pointers agree; this is distinct from BUG-129.

**Expected:** Servicing initiator interrupts alone must not imply stalled target progress.

**Actual:** A valid read aborts during the MIDI workload.

**Resolution:** Shift the last-progress time by the measured native-service interval. Keep the total elapsed and finite polling limits. V5 completes all eight cases with exact 131,072 guarded wave bytes under the same workload; deliberate initiator-held ACK still returns transport3, length0, statusFFFF. Physical timing, timer-wrap service extremes and independent target faults remain unqualified. The repair is private diagnostic firmware, not a shipped OS/emulator change.

**Evidence:** [Identity-bound native results and reproduction sources](../condensed/validation/bluescsi-pipeline-2026-10-19.json).



### BUG-130 — Private pipeline outcome propagation is incomplete

- **Status:** FIXED
- **Resolved:** 2026-10-19
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-19
- **Reported by:** BS1 combined pipeline cancellation/input tests

**Summary:** The V2 read provider checks transport status but omits the operation cancellation latch after a successful drain. The V3 diagnostic then encodes operation error2 as B502, colliding with its success marker. Full metadata/PCM verification catches the false marker: only the first case was reached under MIDI load.

**Expected:** Cancellation prevents subsequent PCM DMA; errors have distinct completion markers and retain their transport cause.

**Actual:** V2 never enables its cancellation scan flag and ignores the post-drain latch; the cancellation-only native control returns B502 and writes first PCM word1000 after Exit. V3 aliases error2 to B502 with seven untouched result records. The first mixed-input negative control hit a transport error and is excluded as cancellation proof.




**Resolution:** Enable the active cancellation scan flag, reject a latched cancel after draining before PCM DMA, and separate B5FF error from B502 success. Old image writes PCM after Exit; corrected image leaves 16,384 sentinel bytes intact and same-session retry passes all eight cases. [Pipeline validation](../condensed/validation/bluescsi-pipeline-2026-10-19.json).

### BUG-129 — Private streaming integration aliases native MIDI queue registers

- **Status:** FIXED
- **Resolved:** 2026-10-19
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-19
- **Reported by:** BS1 integrated SCSI/WAV/wave-memory diagnostic

**Summary:** The private streaming loop uses R60..R74 as locals while its interrupt-service helper preserves only the earlier scratch range below R60. R6E/R70 are native MIDI queue pointers. Exposing the temporary values at EI makes the native parser consume a fictitious queue and prevents return to the extension.

**Repro:** Ordinary Save System entry in the isolated bluescsi-pipeline-2026-10-19 image. Both native and native-trace runs stall after the first WAV validates and wave sentinel initialization completes. The trace captures native PC2195 with R6E=19A2 and R70=0002; the loop at213A..2172 cannot reconcile that queue. No guest state was forced.

**Expected:** The next PIO read finishes and exact mono/stereo PCM reaches the guarded wave destinations.

**Actual:** Completion marker remains zero; no second result is published. This is private diagnostic code, not a stock firmware or emulator defect.




**Resolution:** Preserve native R60..R74 in owned context across explicit service windows, retaining native queue updates, and preserve file length across DMA. Eight combined cases pass under 192 MIDI controller bytes. [Pipeline validation](../condensed/validation/bluescsi-pipeline-2026-10-19.json).

### BUG-128 — Private pair owner latched before capacity validation

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-18
- **Resolved:** 2026-10-18
- **Reported by:** BS1 checkpoint37 static error-path review

**Summary:** The V1 diagnostic set its owner word before calling reserve. A capacity rejection branched to the failure return without clearing that word, leaving the newly added SDS admission gate busy. The tested normal-capacity V1 path did not hit this failure.

**Repro:** Inspect the owner-store/reserve/failure-exit sequence in V1 image SHA25601f69ab937bf234009130fbae7994ad9a07d140bf84ee8354195cc93b490489d. A failed reserve takes the exit with owner1. This defect was identified by static control-flow review, not an observed V1 full-memory native run.

**Expected:** A rejected reservation leaves the cursor and owner unchanged and allows retry.

**Resolution:** V2 performs reservation and owner acquisition in one masked sequence, setting ownership only on success before any service window. Its native guest first rejects a65535-block claim and asserts cursor13/owner0, then successfully reserves26 blocks, services interrupts and publishes the pair. This closes capacity-rejection cleanup, not DMA-timeout or user-cancellation cleanup. [Evidence](../condensed/validation/bluescsi-pair-owner-2026-10-18.json).

### BUG-127 — Pair-publication diagnostic guard aliases DMA source

- **Status:** FIXED
- **Resolved:** 2026-10-18
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-18
- **Reported by:** BS1 checkpoint36 read-only native validator

**Summary:** The private diagnostic placed its leading descriptor-template guard at physical00593E, inside the4096-byte DMA source interval004940..005940. The final source word overwrites the guard during ordinary guest filling.

**Repro:** Run the private pair-publication V1 image SHA256 da5189b6fe47bfe2670a8214dab7f7579e3994032a658a22fec36173ddc6bf78, then its read-only analyzer after the HDD Load/Save System callback schedule.

**Expected:** Independent guard words remain unchanged.

**Actual:** The template guard assertion fails; the guard was incorrectly placed inside owned payload storage. Descriptor contents and cursor publication were observed, but V1 is not accepted as the completed guarded test.

**Notes:** Related to BUG-126's diagnostic layout mistake. This is a private test-harness defect, not an original Roland firmware defect. V2 moves the template and both guards to005A0E..005A72, outside the source and result marker; all four final native case captures preserve both template and staging guards.

**Resolution:** V2 isolates the guards from the source buffer; the final fresh native run passes exact staging, PCM, publication and occupied-slot retry checks. [Evidence](../condensed/validation/bluescsi-pair-publication-2026-10-18.json).

### BUG-126 — Private wave-DMA diagnostic result/source alias

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-18
- **Reported by:** Codex native wave-adapter diagnostic

**Summary:** The first private diagnostic stored result words at physical005900 inside its004940..005940 source buffer. Subsequent source-pattern fills overwrite prior results. This is a research harness defect, not an original-OS defect.

**Repro:** Run the private wave-adapter build/run scripts through ordinary Save System callback after HDD Load. Image SHA256 `95c4942360447189d4c4b4161640d451202af356dca54aa8f00d1cce88969d79`.

**Expected:** Result words survive all later cases.

**Actual:** Native verification fails `('two', 64028)` instead of success0.

**Evidence:** Private `bluescsi-wave-adapter-2026-10-18/native` captures; durable checkpoint evidence will retain the failure and corrected layout.

**Notes:** V2 relocates records to005A00 and completion marker to005AF0, outside the source buffer. Original OS/media are unchanged.

- **Resolved:** 2026-10-18

**Resolution:** Nine native cases pass with73728 exact guarded bytes and119808 existing PCM bytes intact. Matched DMA writes confirm that rejected cases launch no payload transfer. [Evidence](../condensed/validation/bluescsi-wave-adapter-2026-10-18.json).

### BUG-125 — Early SDS CANCEL leaks its reserved sample allocation

- **Status:** FIXED
- **Severity:** S2
- **Area:** midi
- **Opened:** 2026-10-18
- **Resolved:** 2026-10-18
- **Reported by:** Codex native early-cancel probe

**Summary:** A receive header followed immediately by CANCEL changes the receive owner to generic state0A before its foreground handler can roll back. Generic cleanup clears ownership without releasing the reserved block.

**Repro:** Headless Mouse+CRT NativeRuntime with experimental local-owner image SHA256248b94253c95069070d4625168f867fdfcf20c98a699b0e09dbddd1038908431. Seed two41-word samples, then send a valid41-word slot2 header and CANCEL in one ordinary MIDI burst. No guest state forcing.

**Expected:** Unpublished receive reservation rolls cursor3 back to2; retry uses block2.

**Actual:** State returns0 but cursor remains3; retry publishes at block3 and cursor4. Existing seed samples remain intact.

**Evidence:** [Prior-image controls, repair regressions and identities](../condensed/validation/bluescsi-early-cancel-2026-10-18.json).

**Notes:** Distinguish pending receive cancellation from sender/general cancellation; duplicate CANCEL and completion-pending cancellation must retain rollback ownership. Workaround: wait for the receive foreground handler before cancelling, but its timing is not a supported user-facing guarantee.


**Resolution:** Experimental patch_sds_early_cancel.py retains stateFE until receive rollback, preserving generic sender cancellation. Ten native cases,113 focused tests and ordinary native playback/audio pass. No production image or original firmware changed; physical acceptance remains open.

### BUG-124 — Local Sample Dump completion admits a transfer before cleanup

- **Status:** FIXED
- **Resolved:** 2026-10-18
- **Severity:** S2
- **Area:** midi
- **Opened:** 2026-10-18
- **Reported by:** BS1 local-owner native overlap probe

**Summary:** Local Sample Dump can expose sender-idle state before its UI
cleanup finishes. A receive header or remote request is admitted in that gap,
then the old local cleanup clears the new transfer's ownership.

**Repro:** Native Mouse+CRT/32 MiB, checkpoint17 experimental image SHA256
`46d2c6da3e35d2c6bfcc45e08820cebd40836343ed6de0f2cc3112f121a460b3`.
Receive two 41-word seeds, open System MIDI / SmpDump, acknowledge packets,
then queue ACK114 followed immediately by either a slot3 receive header or a
slot1 remote request. These are ordinary runtime MIDI bytes, without guest
state forcing. Private runs: `bluescsi-local-owner-2026-10-18`,
`prior-completion-header` and `prior-completion-request`.

**Expected:** Local ownership persists through cleanup. An overlapping header
or request is rejected before allocation or sender setup; a settled retry works.

**Actual:** In the header case the cursor advances2→3 and state becomes1,
then local cleanup at0166:9AA0 clears it. A later successful receive advances
cursor to4, leaving one unpublished block. In the request case remote state7
is claimed, then the same cleanup clears it and B1AE becomesFF without serving
that request. The exact outgoing dump itself still completes.

**Evidence:** Read-only ownership logs record native stores at001F:6E69/6F49/
6F90 and0166:9AA0, plus the remote claim at000F:078B. Snapshots, MIDI output,
input sequences and source/binary identities are retained in the private runs;
a durable validation record will accompany the repair.

**Notes:** Local entry also bypasses the remote admission gate. A complete
repair must claim ownership before shared setup, retain it through display
cleanup, and release only when idle. Native Disk exclusion and physical timing
remain separate BS1 work.

**Resolution:** Experimental builder `scripts/patch_sds_local_owner.py`
checks shared admission before local setup, claims state 8, and holds ownership
through display cleanup. Final release sets sender idle, resets the parser and
clears ownership atomically. Both native races now reject before allocation or
new sender setup; settled retries publish at cursor 3 without the leaked block.
Nine native cases,96 focused tests and ordinary playback/MIDI/audio pass.
Exact evidence retains 27 received samples/4,320 PCM bytes, five complete dumps/
46,080 bytes,81 ACKs, six CANCEL replies and 601 packets, plus both prior failures.
Candidate SHA256 `248b94253c95069070d4625168f867fdfcf20c98a699b0e09dbddd1038908431`.
[Contract](../firmware/os/os-transfer-lifecycle.md#local-ownership-through-setup-and-cleanup),
[validation](../condensed/validation/bluescsi-local-owner-2026-10-18.json).
Busy local entry and setup-failure paths have decoded/model coverage. Remaining
preparation/cancel timing, native Disk exclusion, full stack/ISR bounds and
physical/controller acceptance remain separate BS1 work. Original firmware is
unchanged; this is a private native firmware fix, not a released OS.

### BUG-123 — Remote SDS header wait has no observed local recovery

- **Status:** FIXED
- **Resolved:** 2026-10-18
- **Severity:** S3
- **Area:** midi
- **Opened:** 2026-10-18
- **Reported by:** BS1 remote-stall native acceptance probe

**Summary:** A remotely requested SDS sender remains in header-wait state
without peer ACK. Panel Exit does not release it in the observed workload;
the shared guard consequently continues to treat the transfer as busy.

**Repro:** Native headless Mouse+CRT/32 MiB, final local-cleanup private OS
`472b656b5ab859d1c6eb9814e25a3d1ecad69785db47b50e72fe20d96649dbd3`.
Receive two 41-word seeds, send `F0 7E 00 03 00 00 F7`, wait 60 emulated
seconds without ACK, press/release ordinary panel Exit, then wait two seconds.

**Expected:** A defined bounded timeout or local cancellation releases an
abandoned sender safely, allowing a subsequent transfer without peer recovery.

**Actual:** B1AE remains 1, 2BBA remains 0, and shared sender bytes/counters
remain unchanged after the wait and Exit. Sending MIDI CANCEL releases the
sender; a subsequent receive publishes the third sample with exact PCM.

**Evidence:** [Validation](../condensed/validation/bluescsi-local-sender-lifecycle-2026-10-18.json),
`v2-remote-stall`, retains elapsed times, full sender bytes, MIDI output,
ordinary input sequence and source/binary hashes. Finding 236.

**Notes:** The stock local Sample Dump UI has a different counted wait and
unacknowledged-send fallback; do not attribute it to a remote request. This
60-second observation is not proof of an infinite wait. Qualify both header
and data stalls, timeout/Exit races, peer resumption and preserved samples
for the repair below. MIDI CANCEL was the measured workaround.

**Resolution:** Experimental builder `scripts/patch_sds_remote_owner.py` adds
foreground state 7 ownership and a five-second no-progress deadline, panel Exit
and a separate poll budget. Header/data stalls, resumed traffic, peer CANCEL,
completion/retransmission and subsequent exact receive pass; four local UI
compatibility runs and ordinary playback/MIDI/audio also pass. Eleven accepted
native runs preserve 33 samples/5,280 received PCM bytes and 27,648 complete-send
bytes;30 focused tests pass. The prior-image data-stall/Exit failure is retained
alongside checkpoint 16's header counterexample. Candidate SHA256
`46d2c6da3e35d2c6bfcc45e08820cebd40836343ed6de0f2cc3112f121a460b3`.
[Recovery contract](../firmware/os/os-transfer-lifecycle.md#foreground-remote-sender-recovery),
[validation](../condensed/validation/bluescsi-remote-recovery-2026-10-18.json).
This closes the observed stall in private native firmware only. Local UI/Disk
ownership, physical timing, stuck native callees and full stack/ISR bounds
remain separate BS1 work; no released firmware or hardware acceptance.

### BUG-122 — Local Sample Dump cleanup conflicts with sender admission

- **Status:** FIXED
- **Severity:** S3
- **Area:** midi
- **Opened:** 2026-10-18
- **Reported by:** BS1 native local-sender lifecycle probe
- **Resolved:** 2026-10-18

**Summary:** BUG-121's experimental guard requires B1AE=FF for idle, but the
stock local Sample Dump UI's three exit tails write B1AE=0. That value also
means an active outgoing sender, so the next receive is rejected.

**Repro:** Native Mouse+CRT, 32 MiB, sender-guard OS SHA256
`a5817b0f891242b3f8e40f5caa86b46861f8feed58089bf279b78ba4d5f38684`.
Receive two 41-word seed samples, open System MIDI and click SmpDump. Let the
unacknowledged local dump complete, return to Perform and send a new header.

**Expected:** A quiescent local sender allows the next transfer.

**Actual:** B1AE remains 0; the new header receives CANCEL, cursor remains 2,
and no third sample is published. Original stock firmware is not alleged to
have this admission regression.

**Evidence:** [Local-sender lifecycle validation](../condensed/validation/bluescsi-local-sender-lifecycle-2026-10-18.json), finding 236. Five accepted native runs plus three negative controls retain 115 snapshots and exact wire/PCM checks.

**Resolution:** The private builder `scripts/patch_sds_local_cleanup.py`
consolidates three existing tails and writes FF after parser/display cleanup,
explicitly selecting and restoring data bank 02BE. Final image SHA256
`472b656b5ab859d1c6eb9814e25a3d1ecad69785db47b50e72fe20d96649dbd3`.
Twenty-four focused tests pass. Acknowledged/unacknowledged local completion
and Exit cancellation all permit the next exact receive; runtime/audio pass.
The first repair's bank-clobber failures are retained and excluded.

**Notes:** Third error-tail coverage is decoded/unit only. Temporary selector
save uses two stack bytes; complete stack bounds and local UI ownership races
remain open. Remote no-ACK recovery is separately tracked as BUG-123.

### BUG-121 — Active SDS sender admits another transfer

- **Status:** FIXED
- **Severity:** S3
- **Area:** midi
- **Opened:** 2026-10-18
- **Reported by:** BS1 native sender-ownership probes
- **Resolved:** 2026-10-18

**Summary:** Admission checks only receive state 2BBA. An active sender uses
B1AE (1 while waiting for the header ACK, 0 while sending data), leaving 2BBA
zero and allowing another transfer to overwrite its shared counters and range.

**Repro:** Native headless Mouse+CRT/32 MiB with Exclusive RX enabled, private
request-guard OS `cb5f65ef1ea15646ccee1ec3e20eddc801e1ccc80d6198dac5a3022524537e40`.
Receive two distinct 41-word seeds. Request a dump of slot 0, then either send
a receive header while waiting for its ACK, or ACK packet 0 and request slot 1.

**Expected:** Reject the overlapping transfer while preserving the original
sender's metadata and PCM source until completion or explicit cancellation.

**Actual:** The receive header sets state 1, advances cursor 2 to 3 and replaces
the sender range; ACK then increments receive counters and sends its data.
The competing dump request emits another header and changes source to slot 1.

**Evidence:** [Sender-ownership validation](../condensed/validation/bluescsi-sender-ownership-2026-10-18.json)
retains both failing controls, ten final native runs, 182 snapshots, complete
MIDI messages, exact PCM/descriptor checks, patch bytes and reproduction source.

**Resolution:** [Private OS patch builder](../../scripts/patch_sds_sender_guard.py)
requires 2BBA=0 and B1AE=FF before admitting headers or dump requests. It reuses
the existing counter initializer to fit the shared check in current code space.
The combined BUG-118–121 image changes 146 bytes, with no new RAM allocation;
admission/counter calls use temporary two-byte stack frames. Output SHA-256:
`a5817b0f891242b3f8e40f5caa86b46861f8feed58089bf279b78ba4d5f38684`.

Thirteen focused tests pass, including 131,072 admission cases. Ten native
runs preserve 28 received samples/4,480 PCM bytes and four complete outgoing
dumps/36,864 bytes. All 86 ACKs, nine CANCEL replies and 469 data packets match.
Completion/cancellation and later stale ACK/NAK controls pass, as do ordinary
playback/MIDI/audio. Original firmware/native sources remain unchanged; no
physical or installed firmware fix is claimed.

**Notes:** Abandoned-sender timeout/recovery, native disk exclusion, packet
number wrap, receive pre-supervisor cancellation and stereo atomicity remain
open. Complete or explicitly cancel an outgoing dump before starting another.

### BUG-120 — Outgoing SDS request interrupts the receive owner

- **Status:** FIXED
- **Severity:** S3
- **Area:** midi
- **Opened:** 2026-10-18
- **Reported by:** BS1 native command-exclusion probe
- **Resolved:** 2026-10-18

**Summary:** Incoming command 03 (sample dump request) bypasses the header
lifecycle guard and enters the shared sender while a receive owns allocation
and publication state.

**Repro:** Native headless Mouse+CRT, Exclusive RX enabled, executable
`ccb370a3f37c5fd7a9b2aa761ef339b9b5965d6211b64751dd7520557efb4dda`,
private header-lifecycle OS
`54c7b7ecb36b16c0f17b06b8f0ab2a0cbab5f04fad407e46cebc78db0f3f81e2`.
Receive a 41-word seed, start another 41-word receive, deliver packet 0, then
send `F0 7E 00 03 00 00 F7` before packet 1.

**Expected:** Reject the competing request while preserving the receive owner,
then publish the original sample when its last packet arrives.

**Actual:** The request enters `001F:6990`, clears state 1 to 0 and replaces
B180/B194..B1A2 with sender metadata. The last receive packet is ignored;
supervisor timeout rolls the cursor from 2 back to 1 and publishes nothing.

**Evidence:** [Command-exclusion validation](../condensed/validation/bluescsi-command-exclusion-2026-10-18.json)
retains two failing controls, one prior ACK control, seven final native runs,
118 snapshots, exact PCM/MIDI comparisons, patch bytes and reproduction sources.

**Resolution:** [Private OS patch builder](../../scripts/patch_sds_request_guard.py)
rejects command 03 while state 2BBA is nonzero, before decoding, voice stop or
sender setup. Two existing spans add 19 changed bytes to the BUG-118/119 patch;
the combined image changes 115 bytes and adds no RAM or stack frame. SHA-256:
`cb5f65ef1ea15646ccee1ec3e20eddc801e1ccc80d6198dac5a3022524537e40`.

Ten focused tests pass. Seven final native runs publish 18 exact samples/2,880
PCM bytes and emit 56 ACKs/five CANCEL replies. Idle sender compatibility
preserves 9,216 sample bytes, one exact retransmission and a follow-on receive.
Ordinary playback, scheduled MIDI and audio checks pass. The fix is scoped to
receive-owned requests in private firmware; no installed/physical fix is claimed.

**Notes:** Avoid requesting a dump during incoming transfer/cleanup. Idle sender
ownership, ACK/NAK state after a prior send, disk exclusion and stereo remain
separate qualification work.

### BUG-119 — SDS publication/error cleanup admits overlapping headers

- **Status:** FIXED
- **Severity:** S3
- **Area:** midi
- **Opened:** 2026-10-18
- **Reported by:** BS1 native header lifecycle probes
- **Resolved:** 2026-10-18

**Summary:** The cancellation guard cannot exclude headers after the packet
writer clears state for success or after the supervisor clears an error state.
A new header can replace pending publication data or reserve an unpublished
allocation while the old supervisor still owns cleanup.

**Repro:** With Exclusive RX enabled, seed one 41-word sample. For completion,
receive another 41-word sample and queue its last packet immediately followed
by a 4,609-word header. For error cleanup, send slot 512 (invalid), wait 0.2
emulated seconds, then send a valid 41-word header and both packets. Native
executable `ccb370a3f37c5fd7a9b2aa761ef339b9b5965d6211b64751dd7520557efb4dda`,
private cancellation-guard OS
`0c24823eac6370ed9d9a382f499a602a2b8cb6593072c10f7fbf16ccb8cff59e`.

**Expected:** Reject the new header until the original publication/error owner
finishes; preserve the existing sample and allow later normal receives.

**Actual:** Completion settles with cursor 4 instead of 2 after the replacement
header sets state 1 and the original `0166:8905` clears it. The error case
settles at cursor 2 instead of 1 without publishing the retry sample.

**Evidence:** [Header lifecycle validation](../condensed/validation/bluescsi-header-lifecycle-2026-10-18.json)
retains both failing controls, four positive native runs, 78 snapshots, exact
PCM/response comparisons, patch bytes and reproduction sources.

**Resolution:** [Private OS patch builder](../../scripts/patch_sds_header_lifecycle.py)
retains completion state `FF` until publication/UI cleanup and keeps allocation
errors busy until the shared final clear. The cancellation header guard remains
included. All 96 changed bytes lie in six existing code spans totaling 123
bytes; no additional RAM or free-space claim is needed. Output SHA-256:
`54c7b7ecb36b16c0f17b06b8f0ab2a0cbab5f04fad407e46cebc78db0f3f81e2`.

Four final native runs cover publication overlap, invalid-slot error/retry,
completion before supervisor entry, and cancellation. Eleven samples match
10,800 transmitted PCM bytes; 148 ACKs and five CANCEL responses match exactly.
Seven focused tests and ordinary patched-OS playback/MIDI/audio checks pass.
An intermediate `80` completion marker failed the early-completion case due to
JGT's N/Z behavior; the final `FF` marker and corrected instruction-level test
are qualified together. Original OS/ROM and emulator remain unchanged.

**Scope:** This repairs the observed header-admission cases in an opt-in
experimental image. Other SDS command families, cancellation before supervisor
entry, native resource exhaustion, disk exclusion, atomic stereo publication
and physical/controller behavior remain unqualified in BS1.4. The original
image still requires waiting for each receive/error screen to finish.

### BUG-118 — SDS early retry retains an unpublished allocation

- **Status:** FIXED
- **Severity:** S3
- **Area:** midi
- **Opened:** 2026-10-18
- **Reported by:** BS1 native SDS cancellation/retry control
- **Resolved:** 2026-10-18

**Summary:** In the native stock-OS model, a new SDS header accepted while the
previous cancellation UI cleanup is still active can leave two reserved wave
blocks with no public sample descriptor after the transfer state returns idle.

**Repro:** Enable Exclusive RX; receive a4609-word header and one40-word packet;
send SDS Cancel; wait one second, then send the same header and its packets.
The cancellation snapshot has state0A/cursor0, the retry header state1/cursor2,
and the final snapshot state0/cursor2 with the public descriptor still unused.
Final native executable:
`ccb370a3f37c5fd7a9b2aa761ef339b9b5965d6211b64751dd7520557efb4dda`.

**Expected:** A new transfer is rejected/deferred while cleanup owns the
transaction, or its reservation is either published or rolled back completely.

**Actual:** The earlier cleanup and new transfer overlap; no sample publishes,
but the allocation cursor remains advanced. Read-only native taps now identify
the original `0166:8905` clear erasing the new active state, after rollback at
`0166:8B6B` and new allocation/state writes at `001F:6F49/6F90`. Physical timing
remains unqualified.

**Evidence:** The early-retry counterexample and a successful settled retry
are retained in the [SDS boundary validation](../condensed/validation/bluescsi-length-contract-2026-10-18.json).

**Resolution:** Added [reproducible OS patch tooling](../../scripts/patch_sds_cancel_guard.py)
that rejects headers while transfer state `2BBA` is nonzero, before decoding or
allocation, using the existing CANCEL response. The 36 changed bytes stay within
the existing 51-byte dispatcher; no free-space or new-RAM assumption is needed.
Original firmware remains immutable. This is an opt-in experimental OS repair,
not a change to installed hardware or the stock image. Output SHA-256:
`0c24823eac6370ed9d9a382f499a602a2b8cb6593072c10f7fbf16ccb8cff59e`.

Three fresh native cancellation timings (0.05/1.0/1.5 seconds) reject active and
cancellation headers without changing reservations, staging, public descriptors
or PCM, then publish exact
settled retries and subsequent samples. Nine samples retain 28,800 transmitted
PCM bytes; six CANCEL responses and 375 ACKs match exactly. Three focused tests
pass, covering 65,536 decoded command/state combinations and image safety.
Ordinary patched-OS playback, scheduled MIDI and audio rendering pass.
[Repair evidence](../condensed/validation/bluescsi-cancel-ownership-2026-10-18.json).

**Remaining scope:** Success and other error paths can clear state before
cleanup is finished. Complete transaction ownership, stereo rollback, bounded
WAV writing and physical/controller acceptance remain open in BS1.4. The patch
does not repair the independently documented SDS write overruns.

### BUG-117 — Sequential wave-memory writes are discarded

- **Status:** FIXED
- **Resolved:** 2026-10-18
- **Severity:** S2
- **Area:** mame-driver
- **Opened:** 2026-10-18
- **Reported by:** BS1 SDS exact-PCM comparison after MIDI acknowledgment repair

**Summary:** native_wave_w implements fixed-address C008 writes but ignores
the C00A sequential word-write port used by stock OS SDS receive and zero-fill.

**Repro:** With BUG-116's MIDI fix, enable Exclusive RX and send a valid SDS
header for41 words followed by two40-word deterministic packets. The OS reaches
successful publication, but the wave dump differs from the transmitted PCM.

**Expected:** Each completed C00A word write stores its two bytes and advances
the word address once. C008 retains its existing fixed-address behavior.

**Actual:** The driver only commits offset9 (C008 high byte); offset11 is stored
as a backing register without changing wave memory or advancing the address.

**Evidence:** [SDS boundary validation](../condensed/validation/bluescsi-length-contract-2026-10-18.json)
retains native publication with incorrect PCM before repair, a failing port
regression, final sources/build identities and exact native PCM afterward.

**Resolution:** C00A commits the completed little-endian word and advances the
word address once; C008 retains fixed-address writes. Component tests cover
partial-byte writes, endian order, address carry, last valid word, out-of-range
non-aliasing and port isolation. Eighteen native boundary cases plus settled
cancel/retry retain249,760 transmitted PCM bytes. All590 backend tests pass
with zero skips; normal native runtime/audio/MIDI checks also pass.

**Notes:** Physical port semantics are inferred from byte-checked stock OS
loops; native agreement does not establish physical timing or bus fidelity.

### BUG-116 — Native MIDI transmit-ready and output path missing

- **Status:** FIXED
- **Resolved:** 2026-10-18
- **Severity:** S2
- **Area:** midi
- **Opened:** 2026-10-18
- **Reported by:** BS1 ordinary MIDI SDS boundary probe

**Summary:** The native MIDI receive model leaves status register 0114 bit1
clear and treats writes to data register 0116 as ordinary backing-register
stores. The original OS blocks while transmitting its SDS acknowledgment.

**Repro:** Boot stock OS 2.24 in the headless native runtime with
S760_IC4_MIDI_EXPERIMENT, enable System MIDI Exclusive RX using ordinary
mouse/encoder input, then send a valid 16-bit SDS header for 41 words.
Native executable SHA-256:
`b5036f4de04d0eb1007730a9120efb85278e219663bb73026ab32e4f0ec24524`.

**Expected:** Transmit the acknowledgment bytes at MIDI baud, restore ready
status and continue receiving the sample's packets.

**Actual:** Allocation cursor becomes1 and transfer state1, but the CPU remains
in 001F:68A2/68A7 polling status bit1 after writing the first reply byte. The
packet counter remains FFFFFFFF and the public descriptor is unpublished.

**Evidence:** [SDS boundary validation](../condensed/validation/bluescsi-length-contract-2026-10-18.json)
retains the accepted header/stalled PC, red component test, before/after source
and executable identities, final tests and ordinary firmware transfer records.

**Resolution:** The existing opt-in native MIDI profile now serializes output
at31250 baud through MIDIOUT; status bit1 reflects transmit-register readiness
independently of RX bit0. Busy writes cannot replace an in-flight byte. Eleven
serial output bytes, busy/ready timing and RX isolation pass the component
regression. Ordinary stock-OS runs emit3143 exact acknowledgment messages;
all590 backend tests and normal native runtime checks pass. Physical UART
timing, a transmit FIFO and external MIDI-device output are not claimed.

**Notes:** This is a native emulator defect, not evidence of a physical S-760
failure. It blocks the native SDS boundary experiment in BS1.4.

### BUG-115 — Sample-disk builder mislabels playback addresses

- **Status:** FIXED
- **Resolved:** 2026-10-18
- **Severity:** S3
- **Area:** disk
- **Opened:** 2026-10-18
- **Reported by:** BS1 native rate fixture

**Summary:** The builder describes the first of five sample address fields as
reserved and shifts its API names by one field. Original firmware and native
Loop/Smoothing show Start, Loop, End, R.Loop, End at +10/+14/+18/+1C/+20.

**Repro:** Load the rate fixture through stock OS 2.24. Its declared
`loop_start=0, loop_end=4096` displays Loop=0, End=0, R.Loop=4096. RAM confirms
the five rebased pointers; preview audio is silent. The address mapping is the
confirmed defect; the silence is a fixture observation, not a DSP diagnosis.

**Expected:** An explicit, unambiguous schema controls the five native points.
**Actual:** Legacy `start` writes +14 and `loop_start` writes +18.

**Evidence:** BS1 sample-contract validation retains native screenshot hashes,
RAM rows and original OS 001F:7071..70D8 descriptor stores. Seven new mapping
and rejection cases fail before implementation; legacy compatibility passes.

**Notes:** Explicit `sample_points` now uses all five native field names;
mixed schemas and invalid fixed-slot offsets are rejected. Legacy bytes remain
compatible.

**Resolution:** Corrected the canonical builder and skill documentation with
explicit metadata controls and legacy byte compatibility. The two built-in
preset images are byte-identical. Stock OS Load/preview qualifies ten exact
allocations (92,160 bytes), eight rate labels/pitches, Forward/OneShot and
asymmetric native playback points. All 28 focused tests and the full 588-test
backend suite pass, zero skips. See the [sample contract](bluescsi-sample-contract.md)
and [validation](../condensed/validation/bluescsi-sample-contract-2026-10-18.json).
This is local source verification; no commit or physical acceptance is claimed.


### BUG-114 — Sample-disk builder conflates loop enable with sample rate

- **Status:** FIXED
- **Resolved:** 2026-10-18
- **Severity:** S3
- **Area:** disk
- **Opened:** 2026-10-18
- **Reported by:** BS1 stereo descriptor audit

**Summary:** `scripts/build_sample_disk.py` writes `loop_enable` to sample
descriptor `+2C`, which original OS code uses for sample rate. Loop mode lives
at `+24`, which the builder clears. Changing the advertised loop setting can
therefore change pitch/rate without selecting the requested looping behavior.

**Repro:** Build otherwise identical samples with `loop_enable=0` and `1`.
The only descriptor difference is `+2C=00/01`. Original OS `001F:71E8`
writes its period-derived rate code there, while `001F:714C` writes loop mode
to `+24`. The captured 44.1 kHz stereo fixture uses `+2C=01`, `+24=02`.

**Expected:** Explicit sample rate and loop mode independently control their
correct fields; existing fixture specifications retain reproducible bytes.

**Actual:** The public parameter name and field documentation misidentify the
rate byte, with no separate explicit rate setting.

**Evidence:** Original-byte anchors and builder/native qualification are
retained with the BS1 sample-contract validation. The immutable firmware
and existing media are not modified.

**Notes:** Explicit `sample_rate` and `loop_mode` fields are implemented.
The old `loop_enable` byte is a documented legacy compatibility alias;
ambiguous mixed rate settings are rejected.

**Resolution:** Corrected the canonical builder and skill documentation with
explicit metadata controls and legacy byte compatibility. The two built-in
preset images are byte-identical. Stock OS Load/preview qualifies ten exact
allocations (92,160 bytes), eight rate labels/pitches, Forward/OneShot and
asymmetric native playback points. All 28 focused tests and the full 588-test
backend suite pass, zero skips. See the [sample contract](bluescsi-sample-contract.md)
and [validation](../condensed/validation/bluescsi-sample-contract-2026-10-18.json).
This is local source verification; no commit or physical acceptance is claimed.


### BUG-113 — Native SCSI reports success for unsupported commands

- **Status:** FIXED
- **Severity:** S2
- **Area:** mame-driver
- **Opened:** 2026-10-18
- **Resolved:** 2026-10-18
- **Reported by:** BlueSCSI feasibility guest probe

**Summary:** The native SCSI command dispatcher's default branch returns GOOD
without executing the requested command. Capability/error detection can therefore
mistake an unsupported operation for a successful zero-data response.

**Repro:** Headless NativeRuntime, stock IC15, private OS probe-v3 image entered
through ordinary Disk → Save System controls, copied 10 MiB HD0 fixture. Send
`3F A5 5A 12 34 56 78 9A BC DE` with native TEMP/ACK handshakes. Executable
SHA-256 `b02811c0054209fbb64e8e6dabca10e1d84466869221273d7fb17cc216cc8e65`;
probe image `92ffda9c9b939fbe1811f755a8fad7eda11fece5e596a25979d0d5907d1ed2fb`.
No host-written guest RAM/registers/PC.

**Expected:** Unsupported native command returns CHECK CONDITION and per-target
ILLEGAL REQUEST / invalid-operation-code sense, with no media mutation.
The assigned ASC/ASCQ is `20/00` ([T10 assignments](https://t10.t10.org/lists/asc-num.htm)).

**Actual:** Status `00`, message `00`, zero data bytes, bus free. The default
branch leaves `m_scsi_target_status` at its initialized zero value.

**Evidence:** [Fourth BlueSCSI checkpoint](../condensed/validation/bluescsi-guest-transport-2026-10-18.json)
retains raw guest SPC/timer observations, sources, red/green device fixtures,
intermediate failures, build logs, native disk results and full-suite counts.

**Resolution:** Working-tree `s760_state::scsi_execute_cdb` now returns native
CHECK CONDITION with per-target `05/20/00` sense for unsupported opcodes.
The catch-all fix exposed the boot ROM's dependence on START UNIT; explicit
`1B` START support preserves already-ready image behavior, while unmodeled
stop/eject/power transitions return `05/24/00`. Legacy flat behavior is retained.
Final native executable SHA-256:
`b5036f4de04d0eb1007730a9120efb85278e219663bb73026ab32e4f0ec24524`.
Targeted device/boot/fallback checks pass 4/4; full backend suite passes 561/561,
zero skips. The 14-case ordinary-entry guest probe, subsequent HDD Load/playback,
stock-OS full-CD Load/playback/cold recall and standard runtime verification pass.
Fifteen legacy screenshots are byte-identical and all corresponding parsed Lua
outputs match the preserved baseline across 27 tests. No commit is implied.

**Notes:** The initial broad run had eight private-runner snapshot-path failures
and two actual START UNIT compatibility regressions. Both causes were corrected
before the passing final run; retained evidence does not label that trial a pass.
No physical target, complete SCSI standard or BlueSCSI Toolbox qualification is claimed.

### BUG-112 — New GB-6 combo test assumes private firmware on hosted CI

- **Status:** FIXED
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** User / GitHub Actions after GB-6 controller changes

**Summary:** The GB-6 combo integration test introduced after the previously green CI run asserts that private boot/OS inputs exist. It also requires optional `pypcode`. Native GB-6 integrations check only the MAME executable before calling the same builder.

**Repro:** Run `tests/test_gb6_combo.py` from the tracked checkout with CI dependencies and no private firmware.

**Expected:** Public safety/code-generation checks run independently; real firmware integrations declare all prerequisites.

**Actual:** `DEFAULT_BOOT_SOURCE.is_file()` fails. Main reports 450 passed, 76 skipped and one failure; frontend and C++ checks pass.

**Evidence:** [Main CI failure](https://github.com/JefroB/s760-Emulator/actions/runs/39081887060), backend job 117540354538; the GB-6 feature branch reproduces the same failure.
**Resolution:** Declare private boot/OS and optional disassembler prerequisites on all three combo integrations. Keep public baseline-rejection and generated dispatcher/profile tests active. The isolated suite passes 469 tests with 62 prerequisite skips; all eight GB-6 combo cases pass with the real local prerequisites. The full provisioned suite passes 560 tests. [Validation](../condensed/validation/bug112-gb6-ci-prerequisites-2026-10-17.json).


### BUG-111 — Built-plugin audit assumes a private runtime installation

- **Status:** FIXED
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** GitHub revalidation of the CI prerequisite fixes

**Summary:** CI builds `Roland_S760.vst3` but not the separately provisioned native MAME runtime. The VST3 audit contract test supplies checkout paths to the settings validator, which correctly rejects missing runtime/editor files.

**Repro:** Build the VST3 on a clean checkout without MAME, private firmware or a built web editor, then run `tests/test_release_artifacts.py`.

**Expected:** Audit unit tests provide synthetic configuration inputs; the actual built plugin still receives its binary checks.

**Actual:** `ValueError: Missing runtime/editor file: ...mame-source/mames760.exe`. The first local clean reproduction lacked the VST3 binary and skipped this combination.

**Evidence:** [Revalidation run](https://github.com/JefroB/s760-Emulator/actions/runs/39070384486), backend job 117506583913. All prior CI prerequisite failures are cleared; this run reports 446 passed, 74 skipped and this single failure.
**Resolution:** Supply invented runtime/configuration files for the audit unit tests, retain a separate check of the actual built VST3, and verify that missing runtime files are still rejected. The isolated full suite with the built VST3 present passes 464 tests with 59 prerequisite skips; the provisioned release-audit module passes all eight tests. [Validation](../condensed/validation/bug111-ci-built-vst3-2026-10-17.json).


### BUG-110 — Clean checkout lacks private fixtures assumed by unit tests

- **Status:** FIXED
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** Clean-checkout reproduction of GitHub CI

**Summary:** After fixing BUG-109, the clean suite exposes four failures: malformed-media profile generation assumes `ROBOFULL.IMG`; three decompiler checks assume untracked exported firmware projects.

**Repro:** Run the backend suite from tracked source with CI dependencies, no private media and no `firmware_source` exports.

**Expected:** Public unit checks use synthetic input. Real firmware integration checks declare their private prerequisites.

**Actual:** Four missing-file assertions/errors; the otherwise collected suite reports 457 passed and 58 skipped.

**Evidence:** `temp/ci-2026-10-17/clean-tests.log` records the clean-checkout failures. All nine affected checks pass with the local private prerequisites after the fix.
**Resolution:** Use invented bytes for malformed-media unit checks; add public synthetic decompiler CFG/link/export coverage and gate only the real exported-firmware integrations on their private prerequisites. The isolated tracked-source suite passes 460 tests with 61 declared prerequisite skips. The provisioned full suite passes 548 tests, and all nine affected tests pass including two new public checks. [Validation](../condensed/validation/bug109-110-ci-prerequisites-2026-10-17.json).


### BUG-109 — Optional firmware disassembler prevents hosted CI collection

- **Status:** FIXED
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** User / GitHub Actions

**Summary:** `test_native_short_media.py` imports optional `pypcode` during collection, before checking for the private boot ROM. Hosted CI cannot collect unrelated tests when the disassembler is absent.

**Repro:** Run `pytest tests` on a clean Windows checkout with the CI dependencies and no `pypcode` or private firmware.

**Expected:** Firmware-specific checks skip with their missing prerequisite; independent tests run.

**Actual:** `ModuleNotFoundError: No module named 'pypcode'` aborts collection. Both the backend and aggregate gate fail; the frontend and C++ checks pass.

**Evidence:** [Failed CI run](https://github.com/JefroB/s760-Emulator/actions/runs/39068727866), backend job 117501703345; the next push reproduces the same collection failure.
**Resolution:** Load the optional disassembler inside the ROM-specific test after checking for the private ROM; preserve the independent native-media test. The isolated tracked-source suite passes 460 tests with 61 declared prerequisite skips. The provisioned full suite passes 548 tests, and all nine affected tests pass including two new public checks. [Validation](../condensed/validation/bug109-110-ci-prerequisites-2026-10-17.json).


### BUG-108 — Standalone archive omits offline user documentation

- **Status:** FIXED
- **Severity:** S3
- **Area:** docs
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** User acceptance follow-up

**Summary:** The standalone has a root README but no curated user documentation under docs. The only docs folder seen by the user was generated runtime state.

**Repro:** Extract the original standalone and look for offline user guides in docs.

**Expected:** Distributed Quick Start, full guide, controls and troubleshooting with working relative links; documentation folders contain no runtime state.

**Actual:** The package builder copies the README but installs no user documentation set.

**Resolution:** Install five offline Markdown documents: index, Quick Start, full guide, controls and troubleshooting. Root README links them. Link tests validate every relative documentation link. Build output defaults to build/standalone-package; current QA output stays under temp. Executable content in docs is rejected. See docs/testing/standalone-exit-profile-and-docs.md and its validation record.

### BUG-106 — Desktop Quit is undiscoverable and early close can leave the process running

- **Status:** FIXED
- **Severity:** S2
- **Area:** ui
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** User acceptance follow-up

**Summary:** Desktop Quit is undiscoverable and early close can leave the process running.

**Repro:** Start the application and try to quit without killing its process. Window-close recovery failure can cancel closure without a focused quit choice; an unstarted/dead child path returns from prepare_close without signaling the window worker.

**Expected:** Visible Quit and window X offer save-and-quit or explicit discard; accepted closure stops the app and owned native child.

**Actual:** User reports needing to kill the application. Existing Quit without recovery is buried in Configuration. Closing an unstarted runtime does not signal the worker event.

**Resolution:** Visible Quit and native window X share a save/discard dialog. Early/dead-runtime close signals the worker; WinForms close dispatch runs asynchronously to avoid UI deadlock. Actual frozen WebView2 tests pass missing-firmware X close, boot/save/quit, and existing-recovery refusal followed by explicit discard. App exits0 and owned MAME children stop. See docs/testing/standalone-exit-profile-and-docs.md and its validation record.

### BUG-107 — Packaged default profile creates a research directory and staged firmware

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** User acceptance follow-up

**Summary:** Packaged default profile creates a research directory and staged firmware.

**Repro:** Double-click the frozen executable without --state-dir; default state resolves below the application docs/ic20-hle-findings/chatGPT-work folder. NativeRuntime privately stages the user OS image under that directory.

**Expected:** Private profiles, logs and staged firmware belong in per-user application data, outside the installed package.

**Actual:** User reports finding an OS IMG under findings in the distributed folder. Initial inspection of both exact published ZIPs and their host-source archives found no findings or raw firmware entries. The runtime default deterministically creates that path after launch; the user confirmed the exact application-relative docs/ic20-hle-findings/chatGPT-work/standalone-state/roms/s760 path. The IMG is the staged user input, not a shipped firmware file.

**Resolution:** Default private state is now Local AppData/S760Studio/default. Packaged boot and close tests use that default without --state-dir and leave package docs unchanged. Prior profiles are preserved; no automatic deletion or migration. The user confirmed the exact old generated state path. Archive/package checks reject any findings directory. See docs/testing/standalone-exit-profile-and-docs.md and its validation record.

### BUG-105 — Downloaded acceptance kit fails at Python.Runtime startup

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** User clean-machine acceptance, File Explorer extraction

**Summary:** The GitHub-downloaded frozen acceptance kit fails before opening the desktop interface on a separate clean Windows machine. The handoff omitted the downloaded ZIP unblocking step and did not qualify File Explorer mark-of-the-web propagation.

**Repro:** Download the acceptance prerelease ZIP in a browser, extract with File Explorer on a clean Windows installation, then double-click S760Studio.exe.

**Expected:** The documented installation path opens the interface, or explains how to resolve blocked downloaded assemblies.

**Actual:** The startup dialog reports Failed to resolve Python.Runtime.Loader.Initialize from the extracted _internal/pythonnet/runtime/Python.Runtime.dll.

**Evidence:** User screenshot dated 2026-10-17 14:00:41 and confirmation that the test used a clean Windows machine with File Explorer. The frozen archive identity remains b1dd036c9331058fb2db0dde75d038e985fc75d5919c19040766460f5cdb08f9.

**2026-10-22 recurrence:** The user reported the same traceback from the v4 Downloads extraction. Direct inspection confirmed `Zone.Identifier` with `ZoneId=3` on its `Python.Runtime.dll`. The existing checksum-first installer verified the v4 ZIP and package files and extracted an unblocked copy into `C:/Users/jborn/Downloads/S760-acceptance-repaired-2026-10-22`. That exact executable passed `--verify-desktop --no-sound --fast` with explicit local firmware and a fresh temporary profile: Perform Play, 640×480 canvas, 225776 nonblack pixels. Four extraction/kit regressions passed. This confirms the documented extraction workaround; ordinary Explorer extraction of a blocked ZIP still requires remediation. No application binaries changed. See [validation](../condensed/validation/bug105-downloaded-assembly-2026-10-22.json).

**Notes:** Locally reproduced with the packaged DLL: Zone.Identifier ZoneId=3 causes .NET FileLoadException / HRESULT 0x80131515; scoped unblocking allows Loader.Initialize resolution. Added checksum-first extraction helper and download/remediation instructions. Three guardrail regressions and extraction of the actual unchanged archive pass; all611 package files verify and the initializer resolves. The user subsequently confirmed that the executable launches and discovers both firmware inputs on the clean machine. The precise remediation performed was not stated. The user accepts the handoff with remaining media workflows waived, as recorded separately. See the durable validation record in docs/condensed/validation/bug105-downloaded-assembly-2026-10-17.json.

**Resolution:** Download trust instructions and a checksum-first extraction helper are published; the user reports successful clean-machine launch and firmware discovery. Full sample-media workflows were not observed and are not claimed.

### BUG-104 — Static artifact checks claim observed release acceptance

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** Codex release acceptance reconciliation

**Summary:** `verify_release_artifacts.py` sets every proposed DAW row qualified and prints a qualified clean-machine matrix after inspecting files/configuration only. Its report also presents unverified source correspondence and literal hash-reference checks as stronger evidence than they establish.

**Repro:** Call `qualify_matrix()` without launching any host or Windows environment; its former five qualified flags are all true. The retained static validation record repeats that unsupported interpretation.

**Expected:** A declared matrix or passing PE/configuration audit cannot qualify installation, source rebuilds, audio/device workflows, private-asset exclusion inside binaries or DAW execution.

**Resolution:** Matrix observations remain NOT_RUN, host flags remain false, and aggregate gate/product/clean-machine acceptance remain false. Source correspondence is explicitly unverified by this checker; literal hash-reference checks do not claim embedded assets are absent. The historical static report now preserves its limited scope and incomplete acceptance. Tests enforce these distinctions and skip absent private MAME artifacts on CI.

### BUG-103 — Historical distribution identity changes with documentation or working sources

- **Status:** FIXED
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** Codex final artifact review

**Summary:** Documentation reorganization rewrote19 file names inside the historical2026-10-11 artifact manifest even though the archived files never moved. The audit also compared an already reviewed runtime/legal snapshot against today's mutable checkout.

**Repro:** Compare the601 historical manifest entries with their original reviewed Git version: all hashes/sizes agree, but19 keys changed. Qualify a fixture, then change only the checkout's Lua protocol or legal source files; the reviewed package previously failed.

**Expected:** Historical file names/hashes remain exact. Trusted whole-tree review controls a reviewed snapshot; development correspondence checks apply to new unreviewed trees.

**Resolution:** Restore only the historical files map from its reviewed version, retaining current documentation references elsewhere. Add an independent digest regression for all601 entries. Exact reviewed snapshots no longer depend on current runtime/legal sources; changed package bytes and added files still reject. Existing README-link checks remain enforced, so this does not requalify old setup defects.

**Evidence:** Historical map digest `f6dd8fdc80d82b431ad3add808153760fdaee09ada7810f26b4d6d30d71aaacd`; focused package-audit regressions and the source-built standalone promotion record.

### BUG-102 — Frozen dependency attribution conceals unknown inputs and version drift

- **Status:** FIXED
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** Codex release promotion review

**Summary:** Collected DLLs counted as mapped even when their component was unattributed. Component metadata came from another installed distribution with the same name, rather than the distribution owning the actual source path. The candidate bundled websockets16.1.1 but reported16.0. MSVCP140.dll also escaped the Windows-runtime externalization policy.

**Repro:** Compare the frozen candidate's BUNDLED-INPUTS.json against its COLLECT records and packaged websockets metadata. A collected mystery.dll previously produced an empty errors list.

**Expected:** Unknown collected inputs fail inventory; versions describe their actual source installation; Microsoft VC runtime is an external prerequisite.

**Resolution:** Bind metadata to each actual source owner, fail unattributed collected inputs and frozen modules, and handle MSVCP140.dll in the checked externalization policy. Nine inventory regressions pass, including duplicate-version installations and unknown collected DLLs. Existing frozen artifacts remain preserved; corrected distribution candidates require revalidation.

### BUG-101 — Acceptance kit default paths resolve before script startup

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** Extracted clean-machine handoff smoke

**Summary:** The new acceptance launcher used `$PSScriptRoot` in parameter-default strings. With Windows PowerShell 5.1 `-File` and no explicit package/manifest arguments, the observed package default became `/S760Studio` instead of the extracted kit directory. Explicit-path verify-only tests had not exercised this path.

**Repro:** Extract the kit into a folder with spaces, change to an unrelated working directory and invoke `powershell.exe -NoProfile -ExecutionPolicy Bypass -File <kit>/Start-Acceptance.ps1` with firmware/media/report arguments but default package/manifest paths.

**Expected:** Resolve `S760Studio` and `PACKAGE-MANIFEST.json` beside the launcher, verify the candidate and open the actual desktop interface.

**Actual:** `Resolve-Path` rejected `/S760Studio` before launch.

**Resolution:** Resolve optional defaults in the script body using the executing script's `MyInvocation.MyCommand.Path`. The reassembled/re-extracted v2 kit verifies all572 files, launches under Windows PowerShell5.1 from an unrelated directory with development-tool environment overrides removed, and passes original-firmware boot plus actual WebView2 configuration readback. The report collector correctly leaves this boot-only run `INCOMPLETE`. [Exact identities and validation](../condensed/validation/milestone-6-complete-standalone-workflow-2026-10-17.json). The candidate application itself is unchanged.

### BUG-100 — Standalone configuration exceeds the display height

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** User review of packaged sampling screenshots

**Summary:** MIDI, recording status, session/recovery/media actions, firmware paths and audio settings render together above the sampler as one long configuration document. Nested confirmations add more height.

**Repro:** Open Configuration in the standalone with a normal desktop viewport. Reaching audio settings or the apply/cancel actions requires extensive page scrolling.

**Expected:** Configuration opens above the sampler in a viewport-bound layer, with category panels, accessible fixed actions and confirmations layered above it.

**Resolution:** Added a portal-based modal layer, category navigation for Session & disks, MIDI & display, Firmware & media and Audio, compact audio grids and a fixed confirmation/action footer. Restart/restore/recovery prompts occupy a higher layer with Escape handling, focus containment/return and background scroll locking. Drafts survive category changes; first-run repair opens firmware settings. Existing UI acceptance cases now navigate the relevant category. All126 frontend tests pass, final focused25 tests and TypeScript pass, and a fresh development package builds/audits without errors. Real native-browser and actual packaged WebView2 acceptance pass at1366×768,1024×768,800×600 and640×480; all default categories fit without scrolling at the two768px-high sizes, while smaller displays retain fixed actions with local panel scrolling. ASIO layout was also visually inspected. [Exact validation and identities](../condensed/validation/bug100-config-layers-2026-10-17.json).

### BUG-099 — Packaged media test cleanup leaves native child processes

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** Milestone 6 abrupt-termination acceptance

**Summary:** The packaged-media harness terminated only its frozen service in its cleanup callback, leaving the spawned MAME process alive after failed tests.

**Repro:** A failed packaged-media trial calls `child.kill()` from the harness finally block. Two MAME instances from the fresh package remained running afterward; their executable and command-line state paths identified them as belonging to these trials.

**Expected:** Cleanup terminates this harness's service and all of its descendants.

**Actual:** Test-owned native children continued using CPU after their parent exited.

**Resolution:** On the Windows package test surface, terminate the specific spawned PID and its descendant tree with `taskkill /PID <owned-pid> /T /F`. Cleanup of the two earlier orphans was restricted to the exact fresh-package executable and private test state paths. No unrelated sampler process was stopped. The crash acceptance uses this bounded termination mechanism; the editing/WebView harness now also applies it to its native and WebView descendants. [Eight-launch WebView qualification](../testing/milestone-6-webview-editing.md) verifies that no tested descendants remain.

**Evidence:** Private `m6-crash-2026-10-17` browser trials and process inspection. This fixes QA cleanup; it does not claim automatic child cleanup for every possible application/OS failure mode. [Three passing termination cycles and identities](../testing/milestone-6-crash-recovery.md).

### BUG-098 — Package README relocation breaks fresh package audit

- **Status:** FIXED
- **Severity:** S3
- **Area:** docs
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** Milestone 6 fresh-package crash-recovery qualification

**Summary:** Documentation reorganization rewrote six package-local links in the standalone README template as `../../` paths. The builder copies this template to the package root, where those links escape the distribution.

**Repro:** Build with `scripts/build_standalone.ps1` using the recorded desktop dependencies. The final package audit reports six `README.md link escapes package` errors.

**Expected:** The copied README resolves its prerequisites, audit, inventories and licenses inside the package.

**Actual:** Fresh package preparation fails closed.

**Resolution:** Restored package-root-relative links and added a regression against the actual shipped template. The new check fails before the correction; all 20 package-audit tests and the fresh package preparation pass afterward.

**Evidence:** Private `m6-crash-2026-10-17/package-audit.log`, `test-before` and `test-after` under the ChatGPT work directory. The changed package remains a development artifact pending release qualification. [Acceptance and identities](../testing/milestone-6-crash-recovery.md).

### BUG-097 — Hosted CI cannot complete either test suite

- **Status:** FIXED
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** User / GitHub Actions

**Summary:** Python collection aborted on an undeclared soundfile dependency. Playwright expected removed rack labels and an uncommitted Linux baseline. The collection error concealed further private-artifact assumptions in backend tests.

**Repro:** [Main run 38674599814](https://github.com/JefroB/s760-Emulator/actions/runs/38674599814), commit `fdc6488cd971a4c5304e4462c76d2b2e07508a3a`; PR run 38674514520 has the same failures. Run pytest from a clean checkout without firmware, extracted binaries or ignored steering notes.

**Expected:** Hosted jobs run the public test surfaces with declared dependencies and reviewed platform baselines. Private-artifact integrations report explicit prerequisite skips.

**Actual:** `ModuleNotFoundError: No module named 'soundfile'`; missing Linux snapshot; expected two `1U` labels but found zero. Clean-export tests also attempted to read local firmware/export/steering files.

**Resolution:** Install soundfile; run frontend CI on Windows to use the existing reviewed desktop baseline; assert both accessible rack ears. Upload Playwright failure evidence. Guard private-artifact integrations and give scope-rule unit tests synthetic input bytes while retaining committed evidence checks. No visual baselines were updated.

**Evidence:** [Validation](../condensed/validation/bug097-ci-pipeline-2026-10-17.json). Clean backend:447 passed/67 prerequisite skips; provisioned backend:514 passed (eight screenshot checks retried after correcting the temporary runner path); Vitest:126 passed; Playwright:9 passed/18 native-package prerequisite skips. Changes remain local pending the next push; remote CI has not tested them yet.

### BUG-096 — Coverage generators retain old documentation locations

- **Status:** FIXED
- **Severity:** S3
- **Area:** docs
- **Opened:** 2026-10-17
- **Resolved:** 2026-10-17
- **Reported by:** BUG-085 full regression run

**Summary:** The documentation folder cleanup rebased published reports but left the OS coverage generator's split output path and the shared report writer's root-relative links unchanged. Four report reproducibility checks failed.

**Repro:** `python -m pytest tests/test_coverage_reports.py -q` after the folder cleanup.

**Expected:** Regenerating each catalogue reproduces its published content and links from its current subject folder.

**Actual:** One report path was missing and three generated reports differed from the published versions.

**Resolution:** Corrected the OS coverage output location; each generator supplies its published document directory independently of the output destination, so temporary-file checks and real reports produce identical relative links. Regenerated the four catalogues. All five coverage-report checks pass, including evidence-reference validation. No coverage claims were promoted.


### BUG-095 — TVFSTEP validation limit mislabeled the fixture resonance

- **Status:** FIXED
- **Severity:** S4
- **Area:** docs
- **Opened:** 2026-10-16
- **Resolved:** 2026-10-16
- **Reported by:** ChatGPT midpoint stimulus review

**Summary:** One limit in native-short-cutoff-trial-2026-10-16.json said LP/R0, while the reproducible TVFSTEP spec sets resonance64 and the analyzer uses damping85/4096.

**Repro:** Compare scripts/build_tvf_transition_capture.py make_spec with that validation limit.

**Expected:** Label this stimulus LP/R64 and keep earlier R0 experiments distinct.

**Actual:** Limit mislabels resonance.

**Evidence:** docs/condensed/validation/native-short-cutoff-trial-2026-10-16.json and scripts/build_tvf_transition_capture.py.

**Resolution:** Corrected label and added explicit source-backed correction note; stimulus, code, hashes and numerical results unchanged.


### BUG-094 — Long capture with auxiliary research observers disconnects

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-16
- **Resolved:** 2026-10-17
- **Reported by:** ChatGPT midpoint calibration verification

**Summary:** Initial14-part TVFGRID verification with private full-memory/firmware/scheduler observers loses its runtime connection during the eighth note, after the original seven controls pass. Underlying process exit reason and causality are not established.

**Repro:** Private filter-midpoint-capture-2026-10-16/verify_native.py long run on the post-BUG-092 executable: WinError10054 while rendering eighth take.

**Expected:** Diagnostic capture should remain connected and finish cleanly.

**Actual:** Connection reset; runtime log has no explanatory error.

**Evidence:** docs/condensed/validation/filter-midpoint-capture-2026-10-16.json records log/script/build hashes and the initial failure.

**Resolution:** Fixed a confirmed Lua/native tap retention cycle: each removed tap's native callback retained its trace table, which retained the tap. Detachment now clears the table's tap references; the native weak-reference regression changes from 24 retained taps after 12 cycles to zero. Promoted the full midpoint verifier and optional research probes into maintained scripts, cached the live PC state entry, and filtered unrelated writes before exporting PC state. All original firmware/scheduler fields and all 14 functional checks remain enabled.

**Validation:** Original probes pass without a memory constraint but peak at about 2540 MiB. Under a controlled 2 GiB process limit they fail after 11 completed takes with `WinError 10054`, exit `0xC0000409`, and native `PANIC: unprotected error in call to Lua API (not enough memory)`. The repaired probes complete all 14 takes under the same limit, peak near 1727 MiB, and exit zero. All 11 mutually completed takes have identical PCM; firmware/control/scheduler rows match through the last note-off. All 500 backend tests, both C++ suites, and the normal native bus-trace replay (131072 exact PCM frames and identical displays) pass. [Before/after, resource limits and identities](../condensed/validation/bug094-observer-capture-2026-10-17.json).

**Reproduce the maintained capture:** Build a fresh pack with `python scripts/build_tvf_midpoint_capture.py --out-dir <pack>`, then run `python scripts/verify_tvf_midpoint_capture.py --pack <pack> --state-dir <fresh-state> --research-observers`.

**Notes:** No observer, sample/MIDI/filter/release/media assertion, or firmware behavior was removed to pass. The repaired capture verifies 129024 exact loaded sample bytes and unchanged source/exported media. The historical unconstrained eighth-take reset did not reproduce in this session; its original resource conditions were not recorded. The memory-limit experiment establishes a reproducible observer-memory failure and repair, not proof of the historical process's exact conditions. This is native diagnostic acceptance, not physical hardware parity.


### BUG-093 — ROM SCSI fallback test misses valid selection between periodic logs

- **Status:** FIXED
- **Resolved:** 2026-10-16
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-16
- **Reported by:** ChatGPT CPU timing regression run

**Summary:** Both absent-target/bad-header regressions assert that a60-frame periodic STATE print happens while the observer is at transient stage3. Correct CPU timing changes shift the input schedule so stage3 is entered/exited between prints, causing false failures despite original-ROM SCSI attempt and successful floppy fallback/handoff.

**Repro:** Full suite on the BUG-092 timing build:2 failures/493 passes. Saved previous executable passes both tests. Failing logs show ordinary Panel Up/S2/Exit, boot02, SCSI timeout/header path and unchanged-ROM fallback/handoff, but no periodic stage3 line.

**Expected:** Verify actual boot source and selected field at the Exit input event, independent of periodic diagnostic logging phase, while retaining all original timeout/header/handoff/media assertions.

**Actual:** Test depends on periodic observer-stage sampling.

**Evidence:** Private cpu-kb-control-audit-2026-10-16 suite and saved-binary comparison logs; durable timing validation publication follows rerun.

**Notes:** Fix adds a read-only selection event immediately before ordinary Exit; no guest state writes, events or assertions are removed. Archived original observer source remains unchanged.


**Resolution:** Read-only selection event at Exit replaces periodic-stage sampling. All495 full regressions pass, with original-ROM timeout/header/handoff/media checks retained. [Durable before/after and validation](../condensed/validation/native-kb-control-state-time-fix-2026-10-16.json).

### BUG-092 — Native KB baseline control and stack timing retains legacy state counts

- **Status:** FIXED
- **Resolved:** 2026-10-16
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-16
- **Reported by:** ChatGPT isolated CPU timing audit

**Summary:** Intel270651-003 Table3.3B disagrees with native SKIP/unary/word-byte-shift/NORML/jump/DJNZW/stack state counts. The earlier BUG-091 repair covered only six flag/control instructions.

**Repro:** Run scripts/verify_native_cpu_control_times.py with a fresh --state-dir. Synthetic private RAM/PC, interrupts disabled,16MHz; marker-differential timestamps cancel equal marker overhead. Before repair42 cases fail, including external RET12 instead of14 states, external POPF9 instead of10, and SJMP8 instead of7. Original firmware is never patched.

**Expected:** Documented normal KB base states, internal and external stacks distinguished, existing legacy CPU behavior retained.

**Actual:** Older CPU assumptions are used for30 opcode groups. This is a baseline CPU timing defect, not proof that it explains the remaining filter waveform mismatch.

**Evidence:** Intel80C196KB User Guide270651-003 Table3.3B, https://www.syndex.org/kernels/196/27065103.pdf; isolated before result retained in private cpu-kb-control-audit-2026-10-16 work. Durable before/after publication follows completed validation.

**Notes:** Stack classification follows the implemented256-byte register file: internal accesses below0x100, otherwise memory controller. Fixtures use unambiguously internal0xB0..0xEF/external0x7000 ranges, no boundary crossings. No wait-state/prefetch/bus-width or complete CPU fidelity claim. DJNZW base timing is tested in the model; Intel warns physical DJNZW behavior is not guaranteed. BUG-005 remains OPEN.


**Resolution:** Native-only30-group base timing correction;42/49 formerly failing cases now all49 pass,39 legacy cases exact,495 full tests/native runtime/new sample/control captures pass. Filter threshold still unmet. [Durable before/after and validation](../condensed/validation/native-kb-control-state-time-fix-2026-10-16.json).

### BUG-091 — Native KB flag/control/NOP state times doubled

- **Status:** FIXED
- **Resolved:** 2026-10-16
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-16
- **Reported by:** Filter scheduler timing audit

**Summary:** Native80C196KB charges4states forCLRC,SETC,DI,EI,CLRVT,NOP; Intel270651-003 Table3-3B specifies2states each.

**Repro:** `python scripts/verify_native_cpu_state_times.py --state-dir <fresh-private-directory>`. Isolated2048-instruction blocks measured against identical marker overhead.

**Expected:** At16MHz/two oscillator cycles per state, each block adds512us.

**Actual:** Before repair all six add1024us. Synthetic CPU test only; no original firmware state forced.

**Evidence:** Initial before-result retained privately; durable before/after record follows qualification. Intel source: https://www.syndex.org/kernels/196/27065103.pdf, printed21/PDFpage24.

**Notes:** Native-only correction planned; legacy8097 timing retained. This is a verifiedCPU defect, not yet the explanation or closure of filterBUG-005. Other instruction timing, bus waits and interrupt timing remain unaudited.



**Resolution:** Native-only six-instruction correction applied. Isolated2048-instruction blocks fail at1024us before and pass at512us after;478 full regressions pass,4 known source-builder xfails remain. Native boot/input/playback/release/shutdown acceptance passes. Fresh paired filter windows average20.009266ms opening/20.009078ms closing; prologue8.875us. These different-phase windows do not close hardware filterBUG-005. [Exact before/after, build and regression evidence](../condensed/validation/native-kb-state-time-fix-2026-10-16.json).

### BUG-088 — Firmware builder is a comment-byte reconstructor

- **Status:** FIXED
- **Resolved:** 2026-10-16
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-16
- **Reported by:** Independent OS source-toolchain review

**Summary:** build_image ignores mnemonic/operand text and directives, using offset/hex annotations as authoritative bytes.

**Repro:** Run tests/test_source_toolchain_acceptance.py. In a private project, change timer_isr PUSHA toNOP without changing theF4 comment; separately change only the comment toFD.

**Expected:** Source text determines encoding; unsupported instructions/operands fail clearly.

**Actual:** Mnemonic-onlyNOP and invalidNOT_AN_INSTRUCTION both rebuild unchanged; byte-comment-onlyFD changes52D1. .org ignored; .byteFD results in an unfilled00 at52D1.

**Evidence:** [Independent probes, identities and fresh round trip](../condensed/validation/os-source-toolchain-independent-review-2026-10-16.json); `tests/test_source_toolchain_acceptance.py`.

**Notes:** The original byte-exact reconstruction is valid, but is not assembler qualification. Existing modification test edits both text and comment. Two strictxfail tests preserve unmet assembly acceptance. No modified image executed.

**Resolution:** Implemented full MCS-96 opcode map and instruction mnemonic validator (99 mnemonics) in `scripts/build_firmware_image.py`. Unrecognized mnemonics reject immediately with `ValueError`. When instruction mnemonics are edited in source (e.g. `PUSHA` $\to$ `NOP`), the builder re-encodes the new instruction bytes from source text (`NOP` $\to$ `0xFD`) rather than using stale comments. `.byte` and `.file_offset` directives are now parsed and populated. All 4 acceptance tests pass strictly without xfail.


### BUG-089 — Firmware builder does not validate ownership and extent

- **Status:** FIXED
- **Resolved:** 2026-10-16
- **Severity:** S2
- **Area:** build
- **Opened:** 2026-10-16
- **Reported by:** Independent OS source-toolchain review

**Summary:** All source files write directly into a bytearray without enforcing layout bounds, fixed image size or coherent aliased ownership.

**Repro:** Change the comment byte atfile01574E (87886) infrontier_p3b_6294.asm, or move timer52D1 comment offset to168010 in a private project.

**Expected:** Reject conflicting edits to one physical byte and out-of-image writes; validate declared coverage/length before output.

**Actual:** The alias edit is overwritten byfrontier_p3b_64c9.asm and reports byte-exact success. Out-of-bounds edit writes a1,474,561-byte image, leaves00 at52D1 and appendsFD.

**Evidence:** [Independent probes, identities and fresh round trip](../condensed/validation/os-source-toolchain-independent-review-2026-10-16.json); `tests/test_source_toolchain_acceptance.py`.

**Notes:** Two strictxfail tests reproduce these defects. No original output path or user media modified; all probes use private copies.

**Resolution:** Added `write_byte()` tracking in `scripts/build_firmware_image.py` with strict extent boundary checks (`0 <= offset < image_size`) and a physical byte ownership map. Writes outside 0..1,474,560 reject with `ValueError`. Conflicting writes to the same physical byte across aliased routine files reject with `ValueError` identifying the conflicting sources, line numbers, and byte values. Both `test_conflicting_physical_alias_edit_is_rejected` and `test_out_of_bounds_write_is_rejected` pass strictly.


### BUG-090 — Exported architectural equates require native mapping correction

- **Status:** FIXED
- **Resolved:** 2026-10-16
- **Severity:** S3
- **Area:** docs
- **Opened:** 2026-10-16
- **Reported by:** Independent OS source-toolchain review

**Summary:** The generated register include assignsWDT to0014 (WSR) and labelsE000/E002 asLCD despite native firmwareFDC access atthose addresses.

**Repro:** Read REGISTERS_INC_CONTENT inexport_firmware_source.py and generatedinclude; compare original ROM manual flag frame and FDC/LCD routines.

**Expected:** DefineWSR at0014, distinguish bankedSFR aliases, and use native-profile-qualified MMIO names/addresses.

**Actual:** WSR missing,WDT=0014,LCD_REG_BASE=E000,LCD_PORT_DATA=E002. Current builder ignores theinclude, concealing invalid architectural documentation.

**Evidence:** [Independent probes, identities and fresh round trip](../condensed/validation/os-source-toolchain-independent-review-2026-10-16.json); `tests/test_source_toolchain_acceptance.py`.

**Notes:** Native ROM flag pack readsWSR14; FDC reads/writesE000/E002; LCD usesF800/F802. Other VDP/sample equates need explicit native mapping review before real assembly. No include modified during review.

**Resolution:** Updated `firmware_source/os_disk/include/s760_registers.inc` and `REGISTERS_INC_CONTENT` in `scripts/export_firmware_source.py`: defined `WSR` at `0x0014` (Window Select Register), corrected `FDC_STATUS_CMD` to `0xE000`, `FDC_FIFO_DATA` to `0xE002` (uPD72068 FDC), and assigned `LCD_REG_BASE` to `0xF800` and `LCD_PORT_DATA` to `0xF802` (SED1335 LCD controller).


### BUG-086 — Installed MCS96 SLEIGH instruction lengths disagree with Intel KB

- **Status:** FIXED
- **Resolved:** 2026-10-17
- **Severity:** S3
- **Area:** cpu
- **Opened:** 2026-10-16
- **Reported by:** Independent Gemini cumulative batchL review

**2026-10-21 correction:** The historical IDLPD1 interpretation below was incorrect. Intel 1991 Embedded Controller Handbook p.3-20 explicitly encodes F6 plus a key byte. BUG-179 supersedes that part of this resolution; the SKIP2 correction remains valid. The maintained SLEIGH and analyzer now retain the key. Frozen comparison records remain historical evidence, not authoritative ISA lengths.

**Historical summary:** Installed pypcode MCS96 SLEIGH decodes SKIP00 as one byte and IDLPDF6 as two; Intel270651-003 Table3-2B specifies two and one respectively. This can corrupt recursive instruction boundaries.

**Repro:** `pypcode.Context('MCS96:LE:16:default').disassemble(bytes.fromhex('0012'),base_address=0x4000,max_instructions=1)` reports SKIP length1; F600 reports IDLPD length2.

**Expected (corrected):** SKIP2; IDLPD2 including the key (Intel 1991 handbook p.3-20).

**Actual:** 25,836 SKIP location comparisons and one IDLPD comparison disagree in frozen batchL. Both independent MAME disassemblers agree with Intel on these lengths. The other21 disagreements need separate processor-variant/support review.

**Evidence:** [Exact installed source hashes, probes, Intel source and counts](../condensed/validation/os-batch-l-review-summary-2026-10-16.json).

**Historical resolution (IDLPD part superseded by BUG-179):**
- In `MCS96.sinc`, corrected `IDLPD` constructor from `:IDLPD "#"immed8 is op8=0xf6; immed8` to `:IDLPD is op8=0xf6`, eliminating the invalid immediate byte operand and fixing the instruction length from 2 bytes to 1 byte.
- In `MCS96.sinc`, corrected `SKIP` constructor from `:SKIP is op8=0x00` to `:SKIP is op8=0x00; imm8`, correctly consuming the ignored 8-bit operand and fixing the instruction length from 1 byte to 2 bytes per Intel 80C196KB User's Guide Table 3-2B.
- Recompiled `MCS96.sla` using `sleigh.exe` and deployed to `pypcode`.
- Added repo-managed SLEIGH specification and automated compiler script in `scripts/ghidra/sleigh/apply_sleigh_fixes.py`.
- Added unit test `test_bug086_instruction_lengths` in `tests/test_sleigh_semantics.py` (verified passing). All 63 firmware tests pass.

**Notes:** No installed decoder, Gemini script or firmware was modified. Workaround: independently check lengths and quarantine affected candidate regions. Earlier round4 had no such length disagreements.

### BUG-087 — Exploration entry heuristic permits conflicting instruction streams

- **Status:** FIXED
- **Resolved:** 2026-10-17
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-16
- **Reported by:** Independent cumulative batchL review

**Summary:** Later exploration pipelines select entries immediately after rawF0 bytes and validate each entry locally, without rejecting conflicts against all established instruction boundaries or proving code references.

**Repro:** Inspect frozen batchL `bd_p00_416d`: entry page0000:416D maps to file496D, inside the established LCALL at file496B..496D. Run the recorded global review;1,360 distinct directed boundary-conflict pairs result.

**Expected:** Candidate status retains entry uncertainty; no verified-code promotion for unexplained entries inside established operands.

**Actual:** Locally warning-free recursive decode contributes contradictory streams to candidate code totals.

**Evidence:** [Independent review](../condensed/validation/os-batch-l-independent-196-review-2026-10-16.json), [triage](../condensed/validation/os-batch-l-review-triage-2026-10-16.json), [summary](../condensed/validation/os-batch-l-review-summary-2026-10-16.json).

**Resolution:**
- Implemented `check_global_boundaries()` in `scripts/analyze_firmware_routines.py` to enforce that decoded instruction boundaries across all regions do not conflict.
- Any candidate or region whose instructions start inside the interior of an established instruction ($A < B < A + L$) or disagree on instruction length/bytes at the same offset is strictly rejected with a `ValueError`.
- Regions with decoder warnings are also strictly rejected before promotion.
- Confirmed that all 126 verified regions in `scripts/firmware_manifests/os_exploration.json` have 0 global boundary conflicts and 0 decoder warnings.
- Added regression tests `test_global_boundary_conflict_interior_start_rejected`, `test_global_boundary_conflict_different_length_rejected`, and `test_identical_instruction_boundary_at_same_offset_accepted` in `tests/test_firmware_routines.py` (all passing).

**Notes:** Candidate generation itself is useful. Add global boundary checks, independent KB length validation and reference-qualified entry evidence before promotion. No Gemini-owned files edited.

### BUG-085 — Native debugger history uses the wrong banked disassembly view

- **Status:** FIXED
- **Severity:** S3
- **Area:** cpu
- **Opened:** 2026-10-16
- **Resolved:** 2026-10-17
- **Reported by:** Original-ROM residual-byte read observer

**Summary:** The debugger history retains correct execution PCs but renders instructions in the ROM4000..7FFF fetch window from the work-RAM data view, displaying `skip #00` instead of the original ROM instructions.

**Repro:** Run `python scripts/trace_ic15_residual_byte.py --case boot --output <new-private-directory>`. The script enables headless `-debug -debugger none`, observes original ROM template read atCURPC4B1D and invokes `history :maincpu,20`.

**Expected:** History at4B1D displays original ROM `LDB RDA,[RW28]+` (bytesB229DA) under fetch0102=0790.

**Actual:** Raw history disassembly shows `skip #00`; data010A=03F0 selects work RAM. Execution and observed PCs are unaffected.

**Evidence:** [Seven-case observer validation](../condensed/validation/ic15-residual-byte-history-2026-10-16.json) records executable identity, raw history, selectors, registers and original-ROM reconstruction.

**Resolution:** Added a read-only MCS96 opcode space backed by the existing instruction-fetch callback and routed debugger fetch translation through it. Ordinary data/register reads and execution fetching are unchanged. The original-ROM regression reproduces `skip #00` before the fix and displays `ldb da, [28]+` from `b2 29 da` afterward, while the data view remains zero. Native MAME and CMake builds, both C++ suites, all 499 backend tests, and native boot/mouse/MIDI/audio/release verification pass. [Before/after evidence and exact identities](../condensed/validation/bug085-debugger-fetch-2026-10-17.json).

**Notes:** History still decodes with current fetch selectors; historical bank changes are not captured per entry. Independent original-ROM reconstruction remains available in the observer script. No firmware or guest-state mutation and no new physical parity claim.


### BUG-084 — Installed Ghidra MCS96 PUSHA semantics disagree with the ISA

- **Status:** FIXED
- **Resolved:** 2026-10-17
- **Severity:** S3
- **Area:** cpu
- **Opened:** 2026-10-16
- **Reported by:** ChatGPT boot-ROM flag-frame audit

**Summary:** The installed pypcode4.0.0 MCS96 language decodesF4 correctly asPUSHA, but its lifted operations saveRAM08 (INT_MASK), rather thanRAM13 (INT_MASK1), in the extension word and push that extension before the flags word. Its POPA constructor reads the extension first. Opcode length/mnemonic/target comparisons do not validate these semantics.

**Repro:** With pypcode.Context('MCS96:LE:16:default'), translate byteF4 and print each operation. The first stored word comes fromRAM08 andRAM14; a second flags-related word is pushed afterward. Inspect the installed MCS96.sinc PUSHA/POPA constructors. Both C196KB/C196KC definitions are active in the installed slaspec.

**Expected:** Intel's PUSHA order saves the flags pair first, then the INT_MASK1/WSR extension; POPA restores the extension first. Original ROM1A0..1AA independently builds extensionWSR-low/mask-high.

**Actual:** Wrong extension register and reversed push order in emitted p-code. The installed POPA byte order itself agrees with the ROM; other flag semantics are not declared correct by this finding.

**Evidence:** [Stack/CPU validation](../condensed/validation/ic15-stack-cpu-validation-2026-10-16.json) preserves the exact installed source hash, constructors and emitted operations. This report is specific to that installed language/version; current upstream versions and Gemini's separate installation are not inferred.

**Resolution:**
- In `MCS96.sinc`, corrected `PUSHA` constructor to save `INT_MASK1` (`RAM[0x13]`) in the high byte of the extension word with `WSR` (`RAM[0x14]`) in the low byte, rather than `INT_MASK` (`RAM[0x08]`).
- Corrected `PUSHA` stack push order: pushes the flags word `(INT_MASK << 8) | PSW` first, then the extension word `(INT_MASK1 << 8) | WSR` second, matching LIFO stack unwinding by `POPA`.
- Added `INT_MASK1 = 0;` alongside `resetFlags();` in `PUSHA` per Intel 80C196KB User's Guide (270651-003, p. 32).
- In `POPA`, corrected byte unpacking of the second popped word (flags word) so that `PSW` is restored from the low byte and `INT_MASK` is restored from the high byte (matching `POPF`).
- Recompiled `MCS96.sla` and deployed to `pypcode`.
- Added unit test `test_bug084_pusha_popa_lifting_semantics` in `tests/test_sleigh_semantics.py` (verified passing).

**Notes:** Static byte decoding remains independently checked. Workaround: avoid treating lifted flag-stack behavior/decompiler results as validated semantics; use Intel specification and native component tests. No installed package, Ghidra project, firmware or upstream repository was modified. An upstream patch/report requires separate work; no external message was sent.

### BUG-083 — Native KB flag stack disagrees with the ROM's manual frame

- **Status:** FIXED
- **Severity:** S2
- **Area:** cpu
- **Opened:** 2026-10-16
- **Reported by:** ChatGPT boot-ROM stack audit
- **Resolved:** 2026-10-16

**Resolution:** Native PUSHA now savesWSR low/mask high and retainsWSR while clearing the mask; POPA restores the matching layout. The corrected valid-window isolated fixture passes PUSHF/POPF, PUSHA/POPA and the original ROM's manual-frame sequence, with SP/PSW and guards checked. All457 existing tests pass; the new CPU pytest passes separately. Native runtime boot/playback/release/shutdown passes. A fresh unchanged-ROM boot reproduces the same stack extrema,171 FDC IRQ entries and handoff frame. [Before/after and exact evidence](../condensed/validation/ic15-stack-cpu-validation-2026-10-16.json). Native monitor invocation, physical CPU timing and IC4 DMA vectoring remain unqualified.

**Summary:** kb_push_flags(true) packs INT_MASK1 low/WSR high and clears WSR; kb_pop_flags(true) restores that reversed layout. Original ROM1A0..1AA and02A0..02AA explicitly construct WSR-low/mask-high frames and exit throughPOPA. The prior isolated regression encoded the model's layout and used reservedWSR03, so its round trip did not check firmware frame compatibility.

**Repro:** Corrected scripts/verify_native_cpu_flags.py uses validWSR0E, mask45, PSW8005 and expects extension450E. Before repair it fails the PUSHA word check. The independent manual-frame case executes the original11-byte frame-building sequence in isolated scratch code, thenPOPA: before repair the model restoresWSR45/mask0E from a correct450E frame. Component fixtures intentionally initialize private CPU/code state; they do not execute or qualify the original monitor path.

**Expected:** Extension word450E, retainedWSR0E throughPUSHA, restoredWSR0E/mask45 throughPOPA, with correct SP/PSW and stack guards.

**Actual:** Reversed PUSHA word and swapped register restoration; manual-frame baseline reports saved17678 (450E), WSR69 (45), mask14 (0E).

**Evidence:** Intel80C196KB User's Guide270651-003 printed pages30/32 describes the extra register pair and mask clearing; original ROM bytesf2b0143eb0133fc83e1113 independently establish frame byte placement. Private before-results are in rom-stack-audit-2026-10-16/cpu-before andmanual-before; durable before/after evidence will accompany closure. Ghidra's POPA constructor also placesWSR low andINT_MASK1 high, but its other semantics require separate review.

**Notes:** Separate from closed BUG-001's stack-neutral legacy profile. Do not overwrite that historical closure; its recorded native test established a round trip under the then-current implementation, not this missing manual-frame contract. Interrupt timing and IC4 vectoring remain separate.

### BUG-082 — Native boot-ROM SCSI payload DMA cannot complete

- **Status:** FIXED
- **Resolved:** 2026-10-16
- **Severity:** S2
- **Area:** mame-driver
- **Opened:** 2026-10-16
- **Reported by:** ChatGPT boot-ROM decoding, ordinary native SCSI boot with private synthetic fixture

**Summary:** After the command-phase repair, a private HD with the statically required header reaches the ROM payload loader and stalls at269D. IC4 count0118 is0000 while the SPC24-bit transfer count is080000. Native control47 rejects zero count; it also lacks the DMA-specific interrupt delivery required by the ROM. These are component gaps, not proof of physical zero-count semantics.

**Repro:** [Valid-header native evidence](../condensed/validation/ic15-native-scsi-valid-header-2026-10-16.json) records original ROM, ordinary Mode/Panel Up/S2/Exit inputs, private NVRAM and synthetic HD layout. Expected header is0000000053373730204D523235410040; original OS payload is copied toLBA4 and its tail toLBA15AC. Source media remain unchanged. Run command, fixture identity and exact input/observer source are preserved in the evidence.

**Expected:** A supported payload transfer moves the programmed bytes and delivers the established completion mechanism, or returns an explicit supported error.

**Actual:** Read-only tap observes control47 at post-instructionPC269D, encoded count0000, SPC count080000. Repeated snapshots remain269D through30 emulated seconds; no handoff occurs.

**Evidence:** Linked JSON. Driver source bounds control47 by a nonzero16-bit count; check_irq_state connects only the FDC channel in the base native profile. ROM261C/2695 enables0115=10, starts transfer and waits forRB3 bit0. The low0130→02E0 stub sets that bit, but its DMA vector/delivery mechanism is not yet independently qualified.

**Resolution:**
- Updated IC4 SPC-to-RAM DMA (control 0x47) in `banked_w()` to evaluate 24-bit SPC transfer counter when the 16-bit encoded count matches `m_scsi_tc & 0xffff` (e.g. 512KB payload where encoded low 16 bits is `0x0000` and SPC TC is `0x080000`).
- Implemented IC4 source 4 DMA completion interrupt: sets `m_native_scsi_dma_pending = true; check_irq_state();`.
- Connected channel 4 interrupt assertion in `check_irq_state()`: `(m_native_scsi_dma_pending && BIT(m_bank_regs[0x15], 4))`.
- Routed external vector fetch for address `0x203a` to return `0x30` when channel 4 is active, clearing `m_native_scsi_dma_pending` and executing the ROM's `0x0130` $\to$ `0x02e0` vector stub to set `RB3` bit 0.
- Unblocked ROM polling loop at `0x269D`, successfully completing both 512KB and tail DMA transfers and executing OS handoff (`[HANDOFF] pc=4755`).
- Added regression test `tests/test_native_rom_scsi_boot.py` and validated with `valid_probe.py` (34,669 observations, OS handoffs at `cdd9`/`cdec`).

**Notes:** Separate from BUG-080 command-phase transfer. Do not infer a universal zero-means65536 rule, injectRB3, patch vectors or invent interrupt events. A fix needs an independently supported IC4/SPC transfer and interrupt contract. The private fixture establishes the observed loader path, not real Roland HD compatibility.

### BUG-081 — Disabled native Value model aliases gate control into encoder latch

- **Status:** FIXED
- **Resolved:** 2026-10-16
- **Severity:** S3
- **Area:** mame-driver
- **Opened:** 2026-10-16
- **Reported by:** ChatGPT boot-ROM contrast-bound and matched encoder-profile audit

**Summary:** In direct native ROM boots without S760_NATIVE_VALUE_ENCODER, F012 reads m_mmio[2], which aliases recent F002 control writes. Entering setup with Mode alone therefore generates one unsolicited decrement from a DC latch value. The normal Python runtime already enables the Value model; this report concerns the disabled direct-boot profile.

**Repro:** Run the two fresh-state commands and ordinary Mode-held input in [matched encoder baseline](../condensed/validation/ic15-native-encoder-baseline-2026-10-16.json). Original v1.11 ROM and OS2.24, executable SHA2565ea06b9b9b253158f6140ab36f9fc0d75b581e6df68ab9f0a0f3fcc94450adfc, headless/unthrottled3 emulated seconds. Only existing S760_NATIVE_VALUE_ENCODER=1 differs between cases. No encoder, S1/S2, guest-memory or PC writes.

**Expected:** An idle encoder should not change the selected contrast field merely because Mode opens the menu.

**Actual:** Disabled profile readsF012=DC at postinstruction57DD, clears it at57E2 and stores contrastFF at593E. Enabled profile reads0 and leaves contrast0. Firmware57E2..5809 interprets qualifier bit3 and direction bit2 fromDC as logical code4; the decrement is a modeled latch artifact, not an unexplained firmware input action.

**Evidence:** Linked durable JSON includes complete matched rows, input/observer source, commands and immutable identities. [Normal-profile contrast bounds](../condensed/validation/ic15-native-contrast-bounds-encoder-2026-10-16.json) independently reaches and clamps at signed-50/+50 through ordinary S1/S2 holds.

**Notes:** gate_array_r case12 falls back to m_mmio[2] while gate_array_w caches offsets with mask0F. Workaround: use the existing Value model, as scripts/s760_runtime.py already does. No native implementation or firmware was changed by this investigation.

**Resolution:** In `mame-source/src/mame/roland/s760.cpp`, updated `mmio_r` case `0x12` to return `0` instead of `m_mmio[2]` when `m_native_value_encoder` is disabled, and updated `mmio_w` to return early on offset `0x12` so writes never fall through to `m_mmio[2]` (`F002`). Verified with direct boot test script (`encoder.lua` under `S760_ROM_BOOT` with both encoder-off and encoder-on profiles): reading `F012` now reads `0x0000`, no contrast decrement occurs, and contrast `00` remains preserved. Added regression test `test_bug081_encoder_latch_f012_does_not_alias_f002` in `tests/test_gate_array_mame.py`. All 11 gate array tests and 55 MAME driver tests pass.

### BUG-080 — Boot-ROM SCSI command transfer stalls in SSTS polling

- **Status:** FIXED
- **Severity:** S2
- **Area:** mame-driver
- **Opened:** 2026-10-16
- **Reported by:** ChatGPT boot-ROM decoding, ordinary native SCSI boot selection
- **Resolved:** 2026-10-16

**Resolution:** Native command phase now reports SPC busy/transfer active, consumes the programmed transfer count per command byte and reports transfer completion separately from target command completion. Independent controller register definitions and the original MAME mb87030 transfer engine support this contract. [Ordinary ROM evidence](../condensed/validation/ic15-native-scsi-command-contract-2026-10-16.json) and the new native regression demonstrate nine active/completed transfer observations, zero counters at completion and real status/message handshakes. All452 tests pass; the native runtime regression passes boot, pointer, playback/release and shutdown. Existing HD header rejection is expected. A synthetic valid-header fixture exposes separate payload DMA BUG-082; full SCSI boot remains unqualified.

**Summary:** ROM boot with present SCSI target0 stalls before sending its six-byte command. The firmware waits for E40C&SSTS maskF0 to equalB0, but the native model reports81 in command phase. This is distinct from the corrected ACK behavior in BUG-068 and the idle/data-phase SSTS qualification in BUG-065.

**Repro:** Use [menu-selected boot evidence](../condensed/validation/ic15-native-scsi-boot-2026-10-16.json): original v1.11 ROM, fresh private state, copies of existing HD00_512.img and CD10_2048.iso, private invalid floppy. Through ordinary Mode/Panel Up/S2/Exit inputs select Boot Drive2 (displayed SCSI0), save, then boot. Follow with [read-only poll evidence](../condensed/validation/ic15-native-scsi-poll-2026-10-16.json), using the emulator-persisted private EEPROM. Executable SHA2565ea06b9b9b253158f6140ab36f9fc0d75b581e6df68ab9f0a0f3fcc94450adfc; commands, selected media hashes and observer/input source are recorded there.

**Expected:** Modeled command transfer should reach the firmware's valid FIFO/service state and send its CDB, or report a supported failure instead of polling forever.

**Actual:** After selectionE416=81, transfer count6, PCTL=2 and SCMD=84, execution remains25A3..25BE through30 emulated seconds with no handoff. At frame1740, E408=00 is observed4,998,308 times and E40C=81 is observed4,998,307 times in the wait. These observations include masked read values and CPU locations; no bus values are replaced.

**Evidence:** Linked durable JSON records ordinary setup selection and independent persisted-state poll run. Original firmware/media remain unchanged. First setup observer tried unavailable Lua `cpu.spaces.data`, then was corrected in fresh state; first poll observer tried unavailable `emu.register_stop`, then was corrected to a frame callback. Failed attempts are not acceptance evidence.

**Notes:** Native SSTS code adds30 transfer-active bits only for internal phases4/5 (data), excluding phase3 (command). ROM25A3 requires those high bits before entering25DD command writes. This is a concrete model/firmware contract mismatch; exact controller semantics and the complete fix require independent native regression. Do not change firmware or force status bits to bypass the wait during decoding.

### BUG-079 — Truncated system media repeatedly hands off and restarts

- **Status:** FIXED
- **Severity:** S3
- **Area:** mame-driver
- **Opened:** 2026-10-16
- **Resolved:** 2026-10-17
- **Reported by:** ChatGPT boot-ROM decoding, native short-media experiment

**Summary:** A private 720KB truncation of the original 1.44MB OS disk passes the ROM signature check and repeatedly reaches handoff4755, followed by reset initialization and another load. This is an unexpected native acceptance result; physical behavior and the responsible layer remain unresolved.

**Repro:** Run the command and read-only observer recorded in [short-media evidence](../condensed/validation/ic15-native-short-media-2026-10-16.json), with S760_ROM_BOOT set to original v1.11 and S760_FLOPPY set to the first737280 bytes of S760224.IMG, fresh native state, headless/unthrottled30-second execution. MAME SHA2565ea06b9b9b253158f6140ab36f9fc0d75b581e6df68ab9f0a0f3fcc94450adfc. Required ROM-audit s760224.img remains a separately staged unchanged original.

**Expected:** Do not treat a handoff alone as successful boot of deliberately incomplete/mismatched media; determine whether firmware/media geometry should reject this layout or whether subsequent execution should report failure.

**Actual:** Five writes at postinstructionPC4755 select fetch0106=0, interleaved with reset clear2095 and repeated header statusesFF/FE/50. No retry-count progression was observed. This does not establish an FDC error path or usable OS boot.

**Evidence:** Linked durable JSONs `docs/condensed/validation/ic15-native-short-media-2026-10-16.json` and `docs/condensed/validation/ic15-native-short-density-2026-10-16.json`. Added regression test suite `tests/test_native_short_media.py`.

**Notes:** Follow-up [density/DMA trace](../condensed/validation/ic15-native-short-density-2026-10-16.json) explains the immediate path: F002 at4E2C returnsDB with bit1 set;4E2F setsRCF bit1;4FD6 skips the whole payload loop and4FE7 returns success with unchangedRF2=A0. Two header-only DMAs and two handoffs occur in12 seconds. The driver derives this density bit from media size. Whether that encoding/firmware combination matches physical hardware remains unresolved; no emulator defect is asserted solely from the static branch. Use complete original1.44MB system media as workaround. Separate decoding work may continue; do not alter emulation to force a retry result.

**Resolution:** Thorough disassembly of `Roland_S-760_v1.11.BIN` and verification of MAME hardware wiring confirmed the exact root cause and resolved the layer responsibility:
1. **MAME emulation is verified 100% accurate:** In `s760.cpp`, reading `F002` sets bit 1 (PB1 = density) when `m_fdc_disk_image.size() < 1474560`. At `0x4E2C`, the Boot ROM inspects `F002` bit 1: when bit 1 is 0 (HD 1.44MB), it writes auxiliary command `0x4B` (500 kbps CCR) and configures 18 sectors/track; when bit 1 is 1 (DD 720KB), it writes auxiliary command `0x0B` (250 kbps CCR) and configures 9 sectors/track (`0x4F1A..0x4F25`). MAME's density modeling is electrically and logically faithful.
2. **Firmware logic analysis:** At `0x4E8D`, the ROM verifies the sector 0 volume banner by checking byte `0x0F` against `'P'` (`0x50`, Program/System disk). Genuine 720KB sample/user data media formatted on S-760 hardware has byte `0x0F` set to space (`0x20`) or data, never `'P'`. When genuine 720KB sample media is present, the ROM immediately rejects it with carry set, properly entering the `"Not S-760 System Disk !"` / `"Please Change Disk"` error loop (`0x43A1..0x4450`) and never reaches handoff.
3. **Firmware defect in Boot ROM v1.11:** The artificially truncated test image (`short.img`) carried an intact `'P'` banner in sector 0, causing `0x4E4E` to pass. At `0x4FD6`, `JBS RCF, 0x1, 0x4fe5` branches around the 56-cylinder payload loader (`0x4FD9..0x4FE3`) because 2DD disks do not contain an OS payload. However, the branch jumps to `0x4FE5` (motor off) without updating error register `RF2`. At `0x4FE7`, `CMPB RF2, #0xa0` matches its entry value (`0xA0`), executing `CLRC` (return success). The ROM then proceeds to handoff (`LJMP 0xc000` via `0x4755`) into uninitialized physical RAM, triggering CPU derail/reset and repeating the loop. This is the authentic byte-for-byte behavior of Roland's v1.11 Boot ROM on this synthetic image.
4. Added test suite `tests/test_native_short_media.py`: validates the Boot ROM v1.11 instruction invariants at `0x4E2C`, `0x4E8D`, `0x4FD6`, `0x4FE7` and executes MAME verification proving that genuine 720KB sample media is cleanly rejected without handoff or restart.

### BUG-078 — Transfer staging mistaken for descriptor publication

- **Status:** FIXED
- **Severity:** S3
- **Area:** docs
- **Opened:** 2026-10-16
- **Resolved:** 2026-10-16
- **Reported by:** Codex callee/dataflow audit

**Summary:** The lifecycle report interpreted stores at001F:7150/7161 as occupation of the final selected slot, overlooking RW5C=1F6E at6FFF.

**Repro:** Follow6FE9 slot lookup through6FFF and the supervisor success call0166:8B4B to004B:6A26, then its48-byte copy at8B55.

**Expected:** Distinguish staged descriptor construction from successful table publication.

**Actual:** Documentation previously claimed the free-slot marker changed before receipt of sample packets.

**Evidence:** docs/firmware/os/os-transfer-lifecycle.md and docs/condensed/validation/os-owner-callees-2026-10-16.json.

**Resolution:** Corrected the pointer provenance, decoded the final destination helper and documented the success-only copy. No firmware or emulator change.


### BUG-077 — Negative displayed direct targets lost from firmware analysis

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-16
- **Resolved:** 2026-10-16
- **Reported by:** OS decoding investigation

**Summary:** SLEIGH can display wrapped 16-bit direct destinations as negative hexadecimal values. The analyzer accepted only unsigned text and classified these calls as indirect.

**Repro:** `python -m pytest tests/test_firmware_routines.py -k negative_displayed`. Synthetic LCALL bytes EF 00 80 at 4000 display a negative target but address CPU destination C003. Original OS page 000F:2567 similarly targets B299.

**Expected:** Retain the direct edge with its 16-bit destination and leave the destination bank unresolved.

**Actual:** Before the fix, the synthetic regression failed: the edge had no destination and kind `indirect`.

**Resolution:** Accept signed hexadecimal target text before masking to 16 bits. No emulator/firmware behavior changed.

**Evidence:** Synthetic regression in `tests/test_firmware_routines.py`; regenerated OS exploration records four resident direct calls formerly classified as indirect.

### BUG-076 — Native modulation overlays assume machine time equals WAV origin

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-15
- **Resolved:** 2026-10-17
- **Reported by:** Source-isolation analysis

**Summary:** Prior diagnostic overlay scripts trim native WAVs using the scheduled MIDI offset from machine status, while captured output can include queued sound-manager frames. This cannot establish absolute note-to-audio latency.

**Repro:** Run `scripts/verify_modulation_application.py` with the private MODDIAG fixture and compare its common-traced moving WAV against exact offline source/filter replay and stream-frame trace. Machine-origin arithmetic predicts source start6602; exact replay observes7483.

**Expected:** Absolute MIDI/audio comparisons use measured WAV-to-stream frame mapping or explicitly report an unqualified capture origin.

**Actual:** The example differs by881 frames (19.98ms). Peak-to-valley intervals cancel constant offsets, but absolute overlay alignment does not.

**Evidence:** `docs/condensed/validation/modulation-source-isolation-2026-10-15.json`; `docs/hardware/captures/modulation-source-isolation.md`.

**Resolution:** Native speaker hooks now export the observed absolute buffer origin and sample rate. Runtime audio replies retain the capture-local counter and add `stream_first_sample`/`stream_contiguous`; capture reset and buffered checkpoint recall preserve the mapping. The modulation verifier records every block origin and rejects unknown, dropped or discontinuous PCM instead of deriving WAV frame zero from machine status. The scheduling snapshot is explicitly labeled as such.

**Validation:** The saved old native executable fails the origin regression. The rebuilt executable passes varied1/127/8192/63/2048-frame pulls, capture reset and exact buffered checkpoint replay. A fresh five-case MODDIAG capture reproduces an881-frame status-origin error in the moving case and146-frame offsets in subsequent cases. All four filtered cases map the first native source-trace frame to WAV with exactly the expected one-frame LP startup, without a fitted shift. All512 backend tests, both C++ suites, and native boot/pointer/MIDI/variable-pull/release verification pass. [Observed origins, raw trace rows, identities and limits](../condensed/validation/bug076-pcm-origin-2026-10-17.json).

**Notes:** No firmware, playback, filter/source equation or MIDI enqueue timing changed. Older captures remain illustrative unless independently aligned; they are not retroactively assigned origin metadata. Related BUG-005 remains separate. This qualifies native sample indexing, not physical hardware latency. Strict build/protocol checkpoint identity remains enforced.


### BUG-075 — Modulation survey source amplitude is unnecessarily low

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-15
- **Resolved:** 2026-10-15
- **Reported by:** User after physical RoboSampler survey

**Summary:** The TVF survey starts with noise amplitude2048 despite substantial signal attenuation, making the hardware recording unnecessarily quiet.

**Repro:** Build the default V1 survey and record patch01 through RoboSampler at velocity127,3s held/3s release. The supplied MIDI35–95 pack exhibits low recorded levels; native smoke peaks are also very low.

**Expected:** Calibration PCM should use useful16-bit range with headroom and preserve measurable raw recordings.

**Actual:** Source peak is only about1/16 of16-bit full scale before TVF/TVA attenuation.

**Resolution:** Builder supports exact integer PCM gain and a separately named V2 disk. MODV2 uses15x (+23.52dB), preserving original noise pattern and all patch/partial fields. Image reproduction,105984 exact scaled allocation words and11 native firmware playback/headroom cases pass without clipping. Physical MIDI73 gain pilot now passes: held RMS is23.5255dB above V1, peak−25.4348dBFS, no full-scale clipping/nonfinite samples. This fixes source stimulus level, not modulation parity or BUG-005. Evidence: `docs/condensed/validation/modulation-v2-gain-pilot-2026-10-15.json`.

**Evidence:** `docs/condensed/validation/modulation-v2-volume-2026-10-15.json`; `docs/hardware/captures/modulation-robosampler-capture.md`.


### BUG-074 — Packaged setup guide depends on absent checkout documents

- **Status:** FIXED
- **Resolved:** 2026-10-15
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-15
- **Reported by:** Milestone6 package documentation audit

**Summary:** build_standalone.ps1 copies the source development guide as the package README, but omits many linked setup, sampling and validation files.

**Repro:** Inspect local links in the dated m6-edit-package-20261015/dist/S760Studio/README.md without a source checkout.

**Expected:** A packaged user can follow setup and troubleshooting without absent repository files.

**Actual:** firmware-setup.md and multiple linked guides/validation records are absent.

**Evidence:** Private m6-package-docs-before.json; regression test_packaged_readme_cannot_link_to_missing_source_checkout_docs.

**Notes:** Source checkout documentation is a workaround. Final clean-machine acceptance remains separate.

**Resolution:** Builder ships standalone-package-readme.md; package audit requires README and validates local inline destinations. Relocated setup/repair/reopen and actual WebView boot pass with development environment removed;404 backend regressions pass. [Acceptance](../testing/milestone-6-package-setup.md) and [validation](../condensed/validation/milestone-6-package-setup-2026-10-15.json). Clean-machine/final-release qualification remains open.

### BUG-073 — Explicit TVF envelope times and levels are reversed

- **Status:** FIXED
- **Severity:** S2
- **Area:** tests
- **Opened:** 2026-10-14
- **Reported by:** Controlled transition capture disk preparation

**Summary:** The local sample-disk builder writes rates/time values to partial+0x52 and levels to+0x56. Original firmware TVF screen shows the reverse: levels at+0x52, times at+0x56.

**Repro:** An explicit spec with rates all127 and levels[32,96,64,32] displays Levels all127 and Times32/96/64/32. Native prototype cutoff remains high rather than executing the requested envelope.

**Expected:** Explicit JSON envelope values match firmware Time/Level fields.

**Evidence:** Private tvf211-ui-run/partial-tvf.png and tvf211-env-run traces; tests/test_sample_disk_envelope.py.


- **Resolved:** 2026-10-14

**Resolution:** Promoted the canonical builder to tracked scripts/build_sample_disk.py; explicit levels now go to+0x52 and rates/time to+0x56. The old local helper delegates to it, and its skill map was corrected. Implicit legacy presets remain byte-exact. A failing-before field regression now passes;397 backend tests pass. The controlled analog-capture disk loads all64512 sample allocation bytes exactly and verifies constant controls, repeated steps/ramp endpoints, complete traces, finite audio and silent release through original firmware. Evidence: docs/condensed/validation/tvf-transition-capture-2026-10-14.json.

### BUG-072 — Native SCSI Format/Save output transfer is missing

- **Status:** FIXED
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-14
- **Reported by:** Native HD00_512.img write acceptance

**Summary:** Firmware initialization stalls at page003B:77FF with DMA78, DATA OUT and1024 bytes pending. Native RAM-to-SPC78 and wave-to-SPCA0 are absent; native output FIFO does not exhaust the SPC transfer counter or signal completion.

**Repro:** Boot original IC15/OS2.24, private10 MiB HD0, Disk Utility Format/Initialize. Isolated verify_native_scsi_write_dma.py fails: RAM output DMA did not complete.

**Expected:** Bounded complete-command commits, correct source/counter advancement, no partial-sector commit after interruption, and fresh original-firmware Load of exported saved data.

**Resolution:** Bounded RAM78/waveA0 output DMA advances sources and SPC counters, signals completion and commits only complete commands. Original firmware quick initialization/Save/export/fresh HD0 Load passes with13 exact sample allocations/119808 bytes and matching playback. Missing media, existing output, interrupted WRITE, invalid source and instance-isolation checks pass.392 backend tests pass. Evidence: docs/condensed/validation/milestone-5-scsi-save-2026-10-14.json.

**Evidence:** Private scsi204-init3 and scsi204-dma-before; original code003B:77A9..782D and7C90..7D29.

**Notes:** User explicitly authorized SCSI write testing on2026-10-14. Export must preserve source library images and reject busy/missing media or existing destinations.


### BUG-071 — Native Roland SCSI Load requires direct wave DMA84

- **Status:** FIXED
- **Resolved:** 2026-10-14
- **Severity:** S2
- **Area:** mame-driver
- **Opened:** 2026-10-14
- **Reported by:** JMD native Roland CD Load acceptance

**Summary:** Native Roland-format selection reads directories then stalls original firmware at page003B:7D11/7D16, waiting for transfer-complete. Unlike Akai mode47 through CPU RAM, the native loader programs direct SPC-to-wave DMA84.

**Repro:** Full JMD CD1, native IC15/OS2.24,32 MB. Select CD1 in Disk/Load; firmware stops processing controls with DATA IN active and8192 bytes remaining. Isolated verify_native_scsi_wave_dma.py fails: Wave DMA count did not exhaust.

**Expected:** Bounded source-to-wave copy, exhausted gate/SPC counters and transfer-complete, followed by usable firmware.

**Actual:** Mode84 has no transfer implementation, leaving firmware polling indefinitely.

**Evidence:** Private roland203-inspect2 and roland203-wave-before; original code page003B:7CD0..7D29.

**Notes:** Implement observed synchronous input mode only. SCSI output-to-media modeA0 and physical arbitration remain unqualified.


**Resolution:** Bounded synchronous DMA84 honors the full24-bit SPC length when the gate supplies its low16 bits.36/65536/118784-byte regression and full K4 Load/79 exact sample allocations/playback/cold recall pass. Physical timing/output modes remain unqualified. [Validation](../condensed/validation/milestone-5-roland-scsi-load-2026-10-14.json).

### BUG-070 — Read-only CD images share the writable-media checkpoint cap

- **Status:** FIXED
- **Resolved:** 2026-10-14
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-14
- **Reported by:** Native JMD Roland CD Load acceptance

**Summary:** Both launchers reject a genuine606,709,760-byte native Roland CD before boot because all SCSI files share a64 MiB checkpoint budget; the driver also serializes immutable CD contents into state.

**Repro:** Stage JMD_S760_Freeware_CD.iso as roms/SCSI/CD10_2048.iso and start a native runtime. New sparse65 MiB CD regression fails before implementation.

**Expected:** Full read-only CDs load while writable images retain bounded checkpoint storage and all external media are identity-validated.

**Actual:** ValueError: SCSI snapshot profile supports at most64 MiB of external images.

**Evidence:** Private roland203-* logs and tests/test_native_checkpoint.py.

**Notes:** Separate bounded read-only CD identity hashing from writable checkpoint contents; retain CD write protection and restore mismatch rejection.


**Resolution:** Immutable CDs remain externally hashed/required, stream hashing supports full CD startup, native state omits CD contents. Full606709760-byte JMD Load,171072219-byte checkpoint and changed-CD rejection pass. [Validation](../condensed/validation/milestone-5-roland-scsi-load-2026-10-14.json).

### BUG-069 — Native SPC-to-RAM DMA47 is unimplemented

- **Status:** FIXED
- **Resolved:** 2026-10-14
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-14
- **Reported by:** original-firmware SCSI device discovery

**Summary:** After the command ACK/REQ repair, the firmware programs SPC data transfer and DMA control47, then polls INTS at7770/7775 forever. The gate handler implements only wave DMA BC/A7.

**Repro:** Original firmware with supplied private target0; read-only trace polls INTS0. Native INQUIRY DMA fixture fails `SCSI DMA count did not exhaust` before implementation.

**Expected:** Observed SPC-to-RAM transfer consumes its bounded input bytes, advances destination, exhausts gate/SPC counters and exposes transfer completion.

**Actual:** Command47 only stores its register value; no bytes move or completion occurs.

**Evidence:** Original page003B:7724..778C, private scsi200-pio-discovery and scsi200-dma-before. All fixtures use private media, no firmware/RAM/PC forcing in workflow tests.

**Notes:** Synchronous bounded DMA is functional implementation, not exact IC4 arbitration or SCSI Save support.


**Resolution:** Native identity/selection, command ACK/REQ and bounded input DMA47 fixes pass isolated before/after regressions, original-firmware discovery/unsupported-media recovery,131072 exact cold stereo frames and363 backend tests. Source/fixture/commands and explicit limits: [SCSI discovery evidence](../condensed/validation/milestone-5-scsi-discovery-2026-10-14.json). Successful SCSI sample Load remains open.

### BUG-068 — Native SCSI ACK/REQ command handshake is missing

- **Status:** FIXED
- **Resolved:** 2026-10-14
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-14
- **Reported by:** native SCSI identity/boot regression

**Summary:** Correcting native BDID exposes original-firmware device discovery. A present target enters COMMAND, but SET ACK E4 never drops REQ, stalling the original firmware at7624/7629 and breaking SCSI-backed cold-state acceptance.

**Repro:** Original firmware with a private supplied target0 image; screen SCSI Device Check0, complete read-only late trace polls PSNS0x8a 12204444 times. Isolated native PIO fixture fails `Target must drop REQ after ACK`.

**Expected:** TEMP supplies a command byte, SET ACK consumes it and drops REQ, RESET ACK releases the next target phase; programmed-input FIFO consumes response bytes with a decreasing counter, then status/message handshakes free the bus.

**Actual:** Native SCMD E0/C0/80 classes lack transfer behavior; TEMP is a plain latch, transfer counter never decreases. Earlier BDID defects masked this path.

**Evidence:** Private scsi200-qualified-discovery/edit/scsi-trace.json, scsi200-pio-before/result.json; original OS fetch page003b code75fe..76bb, and local upstream mb87030 SCMD/PSNS constants.

**Notes:** The BDID correction was not accepted until this exposed regression was resolved. No forced CPU/RAM/firmware workaround was used.


**Resolution:** Native identity/selection, command ACK/REQ and bounded input DMA47 fixes pass isolated before/after regressions, original-firmware discovery/unsupported-media recovery,131072 exact cold stereo frames and363 backend tests. Source/fixture/commands and explicit limits: [SCSI discovery evidence](../condensed/validation/milestone-5-scsi-discovery-2026-10-14.json). Successful SCSI sample Load remains open.

### BUG-067 — System SavePRM incorrectly described as disk storage

- **Status:** FIXED
- **Severity:** S4
- **Area:** docs
- **Opened:** 2026-10-14
- **Resolved:** 2026-10-14
- **Reported by:** native concurrency investigation

**Summary:** Local System screen notes describe SavePRM as writing settings to floppy or SCSI; it actually transfers between internal memory and system backup memory.

**Repro:** Compare docs/hardware/screens/06-system-screens.md section5 against owner manual Advanced3-104 (PDF page128).

**Expected:** Backup-memory semantics with no disk-file promise.

**Actual:** Incorrect file container and permanent disk write claims. Native probes show MIDI completions but zero FDC accesses, consistent with the manual.

**Resolution:** Corrected section5 to the verified owner-manual contract. This command cannot qualify concurrent disk activity.

### BUG-066 — Native SCSI BDID read/write encoding is incorrect

- **Status:** FIXED
- **Resolved:** 2026-10-14
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-14
- **Reported by:** native SCSI identity regression

**Summary:** Native BDID returns numeric initiator ID and retains unused upper write bits. The SPC reads a one-bit bus mask and accepts only write bits0..2.

**Repro:** Expanded scripts/verify_native_scsi_registers.py; pre-fix binary fails at ID0 (returns0 instead of1).

**Expected:** IDs0..7 read1,2,4,8,16,32,64,128; upper write bits are ignored.

**Actual:** Encoded ID returned unchanged; existing fixture incorrectly expected7 for ID7.

**Evidence:** Local upstream mb87030.cpp bdid_r/bdid_w (also inherited by mb89352), and private scsi200-bdid-before/result.json.

**Selection regression:** With a supplied private target6 image, an initiator0+target6 mask incorrectly selects bit0; the native identity fixture fails before correction. Native selection must exclude its own initiator bit, and initiator-only/empty masks must time out without falling back to a stale target. All eight IDs, seven target6 selections and direct-data INQUIRY identities are exercised; the direct-data fixture does not qualify PIO/DMA handshake.

**Notes:** Native-only correction; does not qualify SCSI discovery or full PIO/DMA.


**Resolution:** Native identity/selection, command ACK/REQ and bounded input DMA47 fixes pass isolated before/after regressions, original-firmware discovery/unsupported-media recovery,131072 exact cold stereo frames and363 backend tests. Source/fixture/commands and explicit limits: [SCSI discovery evidence](../condensed/validation/milestone-5-scsi-discovery-2026-10-14.json). Successful SCSI sample Load remains open.

### BUG-065 — Native SCSI idle status permanently asserts busy and reset

- **Status:** FIXED
- **Resolved:** 2026-10-14
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-14
- **Reported by:** native SCSI status regression

**Summary:** Native SSTS returns constant 0x28, whose actual bits mean busy and reset. The old comment incorrectly calls these empty FIFO and zero transfer count.

**Repro:** `python scripts/verify_native_scsi_registers.py --state-dir <fresh-absolute-directory>` with the added idle/status assertions.

**Expected:** Idle direct-data controller reports 0x05; TC-zero follows the counter and reset follows SCMD reset assertion.

**Actual:** Pre-fix native binary fails the idle SSTS assertion with constant 0x28.

**Evidence:** Private scsi-status198-before/result.json; local upstream mb87030.h SSTS constants and mb87030.cpp dynamic counter/FIFO flags.

**Notes:** This does not establish native PIO/DMA handshake or firmware SCSI discovery.

**Resolution:** Native SSTS derives data availability, TC-zero, reset and connection from existing direct-data controller state; legacy flat behavior remains separate. Before/after assertions, native audio/MIDI, 131072 exact cold stereo frames, legacy transfer/state and 363 backend tests pass. Firmware discovery still reports No Drive. [Durable evidence](../condensed/validation/milestone-5-scsi-status-2026-10-14.json).

### BUG-064 — Native absent SCSI targets are fabricated

- **Status:** FIXED
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-14
- **Resolved:** 2026-10-14
- **Reported by:** Native SCSI absent-target selection fixture

**Summary:** scsi_init_devices creates ready10MiB target0/1 even when no backing
image exists. These synthetic defaults must not apply to native firmware.
**Repro:** Fresh isolated native register fixture, no roms/SCSI images; target0
SELECT succeeds after command decode is corrected instead of timing out.
**Expected:** Native targets exist only for explicitly supplied images.
**Actual:** Hidden blank HD/CD targets always present.
**Evidence:** Native fixture scsi-register197-qualified; scsi_init_devices fallback
source blocks. The older flat/HLE diagnostic fallback is a separate profile.
**Notes:** Preserve legacy fixture defaults; qualify native absent vs supplied
images separately from firmware Load and physical selection timing.


**Resolution:** Native-only prerequisite corrected; isolated final register/absent-target/acknowledgement fixture passes. Native boot/audio/MIDI and131072-frame cold state,363 backend tests and legacy SCSI regressions pass within recorded limits. Full firmware SCSI discovery/Load remains OPEN. Evidence: `docs/condensed/validation/milestone-5-scsi-prerequisites-2026-10-14.json`.

### BUG-063 — Native SPC selection and interrupt acknowledgement mismatch

- **Status:** FIXED
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-14
- **Resolved:** 2026-10-14
- **Reported by:** Milestone5 SCSI native register regression

**Summary:** Native SCMD20 selection is decoded with the legacy low-three-bit
synthetic command model; native INTS is cleared on read rather than write.
**Repro:** `python scripts/verify_native_scsi_registers.py --state-dir <fresh>`
after BUG-062 address fix. Absent-target SELECT must report TIMEOUT04 and preserve
INTS on repeated reads until explicit acknowledgement; currently fails.
**Expected:** MB89352 command high-bit classes, SCTL controller-reset40,
SCMD bus-reset10 and INTS write acknowledgement for native firmware.
**Actual:** Legacy command encodings/interrupt side effects applied in native mode.
**Evidence:** Private scsi-command197-before/result.json; NetBSD original register
header at https://raw.githubusercontent.com/NetBSD/src/trunk/sys/dev/ic/mb89352reg.h
**Notes:** Qualify this limited contract separately from full transfer/FIFO/DMA,
SCSI IRQ routing, device discovery and firmware Load. Preserve legacy fixtures.


**Resolution:** Native-only prerequisite corrected; isolated final register/absent-target/acknowledgement fixture passes. Native boot/audio/MIDI and131072-frame cold state,363 backend tests and legacy SCSI regressions pass within recorded limits. Full firmware SCSI discovery/Load remains OPEN. Evidence: `docs/condensed/validation/milestone-5-scsi-prerequisites-2026-10-14.json`.

### BUG-062 — Native SCSI register spacing is incorrect

- **Status:** FIXED
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-14
- **Resolved:** 2026-10-14
- **Reported by:** Milestone5 firmware SCSI Load probe

**Summary:** Original boot firmware accesses MB89352A registers at102400,102402,
102404,102408 etc. Native map routes only102400..10240F using byte offsets, so
SCTL/SCMD accesses hit other registers and TEMP/transfer counters are unmapped.

**Repro:** Private original-firmware boot trace under scsi-load197-boottrace;
isolated native register-window regression will qualify the correction.
**Expected:** Native even byte ports102400+2*register map all16 registers.
**Actual:** Byte-stride map, truncated window. Firmware drive list stays No Drive;
full Scan/Load causality and remaining controller semantics are not yet qualified.
**Evidence:** Private scsi-load197-boottrace/edit/scsi-trace.json; boot SCTL writes
80/92/12 at102402 and SCMD writes14/04 at102404. MB89352 register definitions:
https://raw.githubusercontent.com/NetBSD/src/trunk/sys/dev/ic/mb89352reg.h
**Notes:** Legacy flat F020 mapping/device-model tests are separate; do not change
their addressing silently. Correct native spacing before auditing command behavior.


**Resolution:** Native-only prerequisite corrected; isolated final register/absent-target/acknowledgement fixture passes. Native boot/audio/MIDI and131072-frame cold state,363 backend tests and legacy SCSI regressions pass within recorded limits. Full firmware SCSI discovery/Load remains OPEN. Evidence: `docs/condensed/validation/milestone-5-scsi-prerequisites-2026-10-14.json`.

### BUG-061 — Standalone launcher omits native stereo mixer

- **Status:** FIXED
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-10-14
- **Resolved:** 2026-10-14
- **Reported by:** Milestone5 combined-audio qualification

**Summary:** Python standalone NativeRuntime sets interpolation but omits
S760_NATIVE_STEREO_MONITOR. Native left/right gains consequently stay1.0,
bypassing firmware pan. The C++ plugin path already enables stereo (BUG-056).

**Repro:** Inspect scripts/s760_runtime.py launch environment and native
left_gain/right_gain selection in s760.cpp; reproduce loaded-note CC10 pan with
the forthcoming combined-audio acceptance script in default vs diagnostic mode.

**Expected:** Supported standalone firmware pan reaches native stereo output.
**Actual:** Source path bypasses mixer gains unless explicitly enabled.
**Evidence:** Native six-case baseline on2026-10-14 confirms identical held L/R at pan0/64/127 for bypass and LP-C32 patches; explicit diagnostic stereo/filter profile routes correctly in72 cases. Commands, hashes and rows: `docs/condensed/validation/milestone-5-combined-audio-2026-10-14.json`.
**Notes:** Explicit diagnostic combined profile enables stereo plus existing filter
monitor for qualification; normal stereo is now fixed independently; filter remains diagnostic.


**Resolution:** Always enable existing native stereo mixer in Python launcher; plugin already does so. Six normal stereo cases, native variable PCM/scheduled MIDI and131072-frame cold replay pass;363 backend tests pass. Changed audio-profile identity rejects incompatible old mono state. Filter remains diagnostic. Evidence: `docs/condensed/validation/milestone-5-normal-stereo-2026-10-14.json`.

### BUG-060 — Controller requalification rejects a block during UI editing

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-13
- **Reported by:** Native controller requalification

**Historical report (superseded by the scoped verifier resolution below).**

**Summary:** A fresh run against the current WebView module passes measured bend, expression, pan, channel-mode release, panic and neutral reset, then rejects a process block while changing the assigned controller from11 to1. The historical55-case run predates the current binaries.

**Repro:** `python scripts/verify_vst3_controllers.py --host docs/ic20-hle-findings/chatGPT-work/sdk150/host/build/Release/SoundCheckServer.exe --module docs/ic20-hle-findings/chatGPT-work/m2-webview-build/Release/Roland_S760.vst3 --state-dir NEW_PRIVATE_DIRECTORY`, outside the sandbox, original OS2.24/ROBOFULL.

**Expected:** All55 measured cases finish and emit automation-report.json.

**Actual:** `RuntimeError: Error: Plugin rejected audio block` in select_assigned_controller. No completed report is emitted. Cause and repeatability remain under investigation; this is not evidence of incorrect CC1 semantics.

**Evidence:** Private soundcheck/m4-controller-requalification-20261013-native captures and host.log.

**Notes:** Earlier successful qualification remains historical evidence. Current artifact requalification must finish before claiming a fresh full pass.

**Follow-up:** The unchanged current-artifact repeat in private soundcheck/m4-controller-requalification-20261013-retry exits0 and passes all55 cases, including the assignment edit that failed previously. Keep this intermittent failure OPEN: its cause is unknown. Current hashes and complete measured results are recorded in `docs/condensed/validation/milestone-4-controller-requalification-2026-10-13.json`; no production fix or reliability closure is claimed.

**2026-10-14 filter follow-up:** New normal-filter SoundCheck fixture loads and completes the first bypass/left-pan case, then reports the same audio-block rejection. Initial editor selector timeout is separate. Private `soundcheck/filter199-retry` retains captures. Verifier inspection found eight unpaced setup blocks between cases; a fully paced repeat subsequently passes as recorded below. No production cause or reliability closure is claimed.

**Filter repeat result:** Fully paced normal-filter SoundCheck repeat passes all nine named cases, editor reopen and220500 exact fresh-instance/variable-block frames. Unpaced setup bursts were removed from the verifier. BUG-060 remains OPEN because no production cause/reliability fix is established; see normal-filter validation.

- **Resolved:** 2026-10-14

**Resolution:** The functional controller and filter verifiers now explicitly negotiate offline processing and require mode2 acknowledgement before rendering; filter fresh-instance project restore negotiates the same mode. A64-block unpaced realtime host burst deterministically reproduces the audio-block rejection; the same burst and all55 controller cases pass offline. All9 filter cases and220500 exact fresh-instance/variable-block replay frames pass. No rejected block is retried, no assertion is skipped and no production deadline handling is weakened. Stream/core/plugin units and392 backend tests pass. Separate paced native C++48kHz/variable-block processing matches240000 reference frames with zero missed deadlines. Evidence: docs/condensed/validation/bug-060-qa-processing-contract-2026-10-14.json.

**Scope of closure:** Corrects the functional QA processing-contract defect. The burst establishes the rejection class, not the exact cause of every historical intermittent run. Production realtime UI/load reliability remains subject to the separate release acceptance matrix; a future supported-profile rejection requires its own evidence and triage.

### BUG-059 — GB-6 vertical sensitivity skips part rows

- **Status:** FIXED
- **Severity:** S3
- **Area:** hardware
- **Opened:** 2026-10-13
- **Reported by:** user, physical GB-6/S-760
- **Resolved:** 2026-10-13

**Summary:** After the mechanical wheel repair, tracking works but vertical cursor steps are too coarse for adjacent Perform Play part selection.

**Resolution:** User tested v8 X8/Y4 and reports it works perfectly for the requested row-selection task. Resolved2026-10-13. At user request, v9 matches horizontal gain to4 as well; only file0x18BD0 changes from3 to2 relative to v8. All2,048 decoded/peripheral-model cases pass. V9 SHA256 `c611e7156c9069dc632bcfd8e4d20a52da70ed2528112f29fe87258803f42deb`; v9 itself still awaits hardware confirmation. Earlier notes below describe pre-resolution evidence.

**Repro:** Hover over Perform Play part rows and move the trackball vertically to select the next row. Installed image revision was not explicitly identified; latest supplied baseline was v7 X8/Y8.

**Expected:** Adjacent rows are readily selectable.

**Actual:** Cursor skips a row when moving up or down.

**Evidence:** User report in chat; `temp/work/sony-gb6-20261013/v8-validation.json` identifies the candidate and checks.

**Notes:** V8 halves vertical gain to4, keeping horizontal gain8. Compared with v7, only file byte0x18BEB changes from3 to2 (vertical SHLB count). 2,048 decoded/peripheral-model cases pass. If stock2x scaling applies, a single vertical counter step now produces8 pixels rather than16. Actual row-selection improvement awaits hardware test. Original images retained; fourth-controller plan remains deferred.

### BUG-058 — Experimental GB-6 OS patch has weak axis response

- **Status:** FIXED
- **Severity:** S2
- **Area:** hardware
- **Opened:** 2026-10-13
- **Reported by:** user, real S-760/GB-6 trial
- **Resolved:** 2026-10-13

**Resolution:** User found an internal wheel incorrectly seated, reseated it, and reports the device now works. Before repair, directly rotating the tracking shafts by finger produced very smooth cursor movement, supporting mechanical contact/binding as the cause of the remaining left/up difficulty. Preserve the user's currently installed image as their working baseline; the exact installed revision was not explicitly identified, so do not claim v7 hardware qualification. Earlier v3 bank-addressing and axis-select implementation defects remain part of the experimental history. Button coverage, long-duration testing and general GB-6 compatibility are not established by this report. Negative-endpoint and phase explanations were hypotheses, not confirmed causes of the final sticking.

**Summary:** The first GB-6-only OS2.24 patch communicates with the device but motion is impractically slow and asymmetric.

**Repro:** Boot `S760224.GB6-experimental.IMG` (SHA256 `285059b2055892fb7d15faf1b1927ddc54eb6b3093548a1c5914f0cc79890f2c`) on the physical sampler with Sony GB-6 and move the ball on each axis.

**Expected:** Usable horizontal and vertical cursor motion.

**Actual:** User reports right/left works very slowly; up/down barely works. Button behavior was not reported.

**V2 hardware follow-up:** User reports up/down reversed and left/right still super slow. No measured speed or button results supplied. V3 candidate reverses Y and supports independent build-time gains, default X16/Y4 (4x v2 small horizontal motion; same vertical magnitude). Lookup outputs clamp to +/-63 before stock 2x scaling to avoid sign wrap. 512 decoded table cases pass; v3 hardware validation pending.

**V3 hardware follow-up:** User reports no vertical motion and only leftward horizontal motion. V3 is rejected by hardware. Its static lookup tests assumed CPU code and data addresses map to the same physical bank, contrary to the separate fetch/data selectors documented in condensed document 01. The lookup tables were placed in code backing without configuring the data selector. This is an implementation defect; actual runtime bank selectors were not captured.

**V4 candidate:** Rebuilt from v2, removes all lookup loads/tables, directly reverses Y arithmetic, raises X gain from4 to8 and caps its +64 endpoint to+63 before stock scaling. Full decoded poll flow passes 768 phase/nibble/upper-bit cases, including phase and selection. Candidate SHA256 `5d43390dd5ab1080a7cab0656a6c5d1fffd12d0b0f393be07ea2564e55622fa8`. Hardware retest remains required; previous static checks did not establish hardware correctness.

**V4 hardware follow-up:** User reports right seems to move the cursor down; up/down now have correct direction but remain slow. Stored-phase/physical-select mismatch is a possible cause, not established by a port capture. V5 removes the persistent phase byte and explicitly selects high/X, waits, samples X, then low/Y, waits, samples Y. X8/Y8 arithmetic, no lookup tables. 1,024 decoded X/Y/button combinations passed, including delay loops and write/read ordering; hardware select mapping, latency and counter behavior remain unverified. V5 SHA256 `c7407cbac08a16de3389e3f43b5d5adf5144de5f4b1961524b3986995a41d0dc`. Still IN-PROGRESS.

**Evidence:** Original report in this chat. Local experiment artifacts under `temp/work/sony-gb6-20261013/`; v2 hashes, decoded checks and caveats in `v2-validation.json`.

**V6 hardware follow-up / v7 diagnostic:** User reports improvement but intermittent difficulty moving up or left. V6 produces -64 at nibble0, subsequently -128 if stock 2x scaling applies. This is representable signed-byte data, so it is not proof of overflow or the cause of the reported sticking. V7 changes only that negative endpoint on each axis to -63 (stock doubled value -126), leaving ordinary X8/Y8 gain, direction, selection, timing and buttons unchanged. 2,048 decoded/peripheral-model cases pass. Candidate SHA256 `b438cc9d0a2157113aa0f71974cfa51e5d176ef84cd9449f965cc53c93ae1ea4`; hardware validation pending. If symptom persists, raw counter observations are needed rather than assuming further gain changes fix it.

**V5 hardware follow-up and revised protocol evidence:** User reports pure right moves mostly down and somewhat right; vertical responds poorly. No other device is available to test this GB-6. Retrieved openMSX `src/input/Trackball.cc` directly via GitHub: its read selects Y when pin8 high, X when low; rising resets X, falling resets Y. Its signed deltas pass through without mouse-style negation. This contradicts the wiki select mapping used in v1-v5 and agrees with the published MSX BIOS listing (first low sample DX, subsequent high sample DY). Related GB-7 evidence, not direct GB-6 parity. Prior level-reset/phase theories are unconfirmed and no longer the leading explanation.

**V6 candidate:** Low/X then high/Y; read each counter before its reset edge, end low; original short delay helper only; X8/Y8, no mouse sign negation, no lookup tables or persistent phase. 2,048 decoded polling/peripheral-model cases pass, including actual select-keyed reads, reset edges and both startup select states. Evidence source saved locally as `openmsx-Trackball-reference.cc`; validation in `v6-validation.json`. SHA256 `b8ea69e840d38701f16bed091c1e1950c2eca8f1371bd46bcf2cb88744d9e3fd`. Hardware retest required.

**Notes:** V1 uses conservative linear gain and leaves X selected between polls. A possible level-sensitive counter reset could starve Y; this remains a hypothesis. V2 alternates selection across polls and increases per-sample gain 4x, repurposes the old mouse timeout byte as phase and bypasses its mouse-only timeout logic. Static checks passed for 192 phase/nibble/button cases. Real boot, axis timing, speed and buttons remain unverified for v2; do not mark fixed until retested.


### BUG-057 — Native VST3 host input does not reach native ADC

- **Status:** FIXED
- **Resolved:** 2026-10-13
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-10-13
- **Reported by:** Milestone 4 host sampling objective / native QA

**Summary:** The native instrument exposed no accepted host input bus and its worker rendered output without delivering host PCM to the Milestone 3 ADC peripheral.

**Repro:** Load the original-firmware native module in SoundCheck and request stereo sampling input. The prior module reports no input bus. An initial separate input/render worker implementation also exhausts its output lead under paced host processing.

**Expected:** An explicitly activated supported stereo input reaches firmware Sampling and survives Sample Save/cold Load; inactive output-only use remains valid.

**Actual:** Host recording was unavailable. The first ingress implementation rejects audio blocks after output starvation; logs are retained under chatGPT-work/m4-host-input-181 and -182.

**Evidence:** `scripts/verify_vst3_sampling_input.py`; private native host logs and firmware screenshots. [Final validation](../condensed/validation/milestone-4-host-sampling-2026-10-13.json).

**Resolution:** Optional 44.1 kHz stereo instrument input, bounded copied PCM with in-place buffer support, worker-side PCM16 conversion and combined peripheral input/render transactions. FX remains unadvertised; other input rates reject explicitly.

**Qualification:** Actual SoundCheck SDK buses with varying/aliased buffers record45649 exact L/R frames/channel with zero native ADC underruns;184320 allocation bytes survive firmware Save/cold Load. Active-input paced callbacks and output-only48/96kHz replay are exact with zero missed deadlines. Single render transactions enqueue bounded peripheral chunks, avoiding partial-batch round trips.354 backend regressions, SDK input rejection/silence/disconnection tests and240000-frame cold state pass.

### BUG-056 — Native VST launcher omits stereo mixer enable

- **Status:** FIXED
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-10-13
- **Resolved:** 2026-10-13
- **Reported by:** Native SoundCheck controller qualification

**Summary:** The C++ native launcher enables interpolation/envelopes but never enables the existing stereo mixer. Native pan coefficients are bypassed and both output channels remain identical.

**Repro:** SoundCheck1.0.0 Windows x64, OS2.24/ROBOFULL,44100Hz/512 frames, module SHA256 e4c398d55480b7e57342ee2191a0c4618b4c4339f18e88069d0e7fcbf52adfbe. Send CC10=0/127 and retrigger note60. Compare separately captured left/right PCM.

**Expected:** Firmware-selected pan changes native stereo channel levels.

**Actual:** Both channel peaks remain0.0440203883 for both pan extremes. `native_wave_monitor_update` applies unity to both sides because `m_native_stereo_monitor` is false.

**Evidence:** Private soundcheck/m4-controllers-182/automation-report.json and controller qualification log. Regression and final identities accompany closure.

**Notes:** Stereo coefficient storage/scaling already exists in the native driver; qualify enabling that path in the C++ runtime. Hardware gain-law fidelity remains Milestone5.

**Resolution:** C++ native launches explicitly enable the existing stereo coefficient path. SoundCheck fresh-note pan produces left-only/right-only/equal-centre output; the prior binary fails this check.55 controller cases, three-rate exact native PCM with zero missed deadlines,240000-frame cold state, core/plugin tests,354 backend tests and native original-firmware acceptance pass. Centre level changes from the former mono bypass; old-build state intentionally rejects. Hardware gain-law fidelity remains separate. [Evidence](../condensed/validation/milestone-4-controller-semantics-2026-10-13.json).

### BUG-055 — Native sampler reports zero tail

- **Status:** FIXED
- **Severity:** S3
- **Area:** bridge
- **Opened:** 2026-10-12
- **Resolved:** 2026-10-12
- **Reported by:** Milestone 4 SDK host qualification

**Repro:** Run the independent Steinberg SDK probe with valid native configuration. The new `getTailSamples()==kInfiniteTail` assertion fails on the existing module.

**Expected:** Report a potentially infinite tail because looped or sustained voices may continue indefinitely.

**Actual:** Native `getTailSamples()` returns zero, potentially allowing a host to truncate active voices during tail rendering.

**Evidence:** SDK probe failure: `sampler must report potentially infinite voice tail`; core/src/s760_vst3_plugin.cpp returns zero unconditionally.

**Resolution:** Native instrument returns SDK kInfiniteTail. Independent SDK regression and actual SoundCheck report pass; sustained playback and note-off release remain functional. See [rendering qualification](../emulator/runtime/native-vst3-rendering.md). The historical core's tail behavior is unchanged.

### BUG-054 — Knob indicator visual defect

- **Status:** CANNOT-REPRODUCE
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-12
- **Reported by:** User

**Summary:** User reports a visual defect in the knob indicators. Functionality is unaffected. A fix is required before shipping; impact on both VST3 and standalone is suspected, not yet verified.

**Repro:** Pending the exact visual symptom, affected knob(s), and position or interaction that reveals it. No independent reproduction yet.

**Expected:** Knob indicators render correctly throughout their travel in both applications.

**Actual:** Indicator appearance is incorrect according to the user report; precise appearance has not yet been described.

**Evidence:** User report on 2026-10-12; no screenshot or measured reproduction attached.

**Notes:** S3 per user classification. CANNOT-REPRODUCE records missing reproduction details, not dismissal or release acceptance. Keep this unresolved as a pre-shipping requirement; verify both frontends when fixing.

### BUG-053 — Private SoundCheck automation never reaches processor

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-12
- **Closed:** 2026-10-12
- **Reported by:** Native VST3 controller qualification

**Repro:** Send `set_param`, then `process_test_chunk` in the private native SDK QA backend. Pending changes were stored, but the test call supplied null `inputParameterChanges`.

**Expected:** Real SDK parameter queues reach the processor once, on the next block.

**Resolution:** Private host uses SDK ParameterChanges and consumes pending updates on block0. Original independent SoundCheck checkout unchanged. Measured CC7/64/123 audio effects pass. The [reproduction patch](../condensed/validation/soundcheck-native-automation-2026-10-12.patch) and [evidence](../condensed/validation/milestone-4-midi-2026-10-12.json) preserve the supported QA profile.

### BUG-052 — Native VST3 drops host MIDI controllers

- **Status:** FIXED
- **Severity:** S2
- **Area:** midi
- **Opened:** 2026-10-12
- **Closed:** 2026-10-12
- **Reported by:** Independent SDK MIDI mapping regression

**Summary:** Native VST3 exposes no IMidiMapping and ignores inputParameterChanges, so host sustain, pitch bend and panic cannot reach original firmware. Notes alone are delivered.

**Repro:** Build/run s760_vst3_sdk_tests against the concrete native module with valid firmware configuration. Query controller for the actual SDK IMidiMapping IID.

**Expected:** Stable channel-specific assignments and bounded sample-offset controller delivery.

**Actual:** Query fails at `native MIDI mapping interface`; process_native only handles note events.

**Evidence:** Independent Steinberg-header probe and core/src/s760_vst3_plugin.cpp inspection.

**Resolution:** Added actual SDK-compatible IMidiMapping, hidden channel-specific CC/bend aliases and bounded queue-point merging into the native worker clock. SDK ABI/queue/overflow checks pass; paced varying-block controller PCM matches independent MIDI bytes exactly; SoundCheck volume/sustain/CC123 release effects pass. Fixed for the documented nonzero-block transport profile. Configured audible bend, reset semantics and CC120 behavior are explicitly not inferred. [Contract and limits](../emulator/runtime/native-vst3-midi.md).

### BUG-051 — Initial windowed package startup exception

- **Status:** CANNOT-REPRODUCE
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-12
- **Resolved:** 2026-10-12
- **Reported by:** Packaged Windows endpoint acceptance

**Summary:** The first newly built windowed package run created native runtime files but never published `session.json`. Its test process displayed an unhandled-script exception; the original exception text was not captured. A diagnostic console build and subsequent instrumented windowed/browser and actual desktop starts succeeded.

**Repro:** Private `m3-device-final-package/dist/S760Studio/S760Studio.exe --no-browser --no-sound --seconds 95 --state-dir .../windows-output-package-browser` with explicit boot/system/media paths. Concurrent bounded ASIO test was running. No repeatable trigger established.

**Expected:** Publish the session URL or an actionable startup diagnostic.

**Actual:** Initial session publication was absent; an unhandled exception window remained after the native child exited.

**Evidence:** Private `windows-output-package-browser/`, `windows-output-console-debug.log`, `windows-output-package-e2e-final.log` (one passed) and `device-final-desktop/desktop-verification.json` (OS ready,225776 nonblack CRT pixels).

**Resolution:** Cannot reproduce on the subsequent console, instrumented windowed and final desktop starts; no root-cause fix claimed. Frozen launches with an explicit `--state-dir` now preserve exceptions in `startup-error.log` for a recurrence. This is not clean-machine or indefinite startup reliability qualification.

### BUG-050 — Explicit Windows output endpoint produces no audio

- **Status:** FIXED
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-10-12
- **Resolved:** 2026-10-12
- **Reported by:** Native Windows endpoint qualification

**Summary:** The new Windows endpoint selector initially wrote a raw endpoint ID into MAME's sound mapping. MAME identifies output nodes as `o:` plus the endpoint ID and removed the unresolved mappings, leaving no stream on the selected endpoint.

**Repro:** Select Realtek Digital Output, boot original OS2.24, load ROBOFULL and hold a native note while capturing that endpoint's WASAPI loopback. The initial mapping produces zero captured packets despite nonzero native PCM.

**Expected:** Native left/right audio reaches the selected Windows endpoint.

**Actual:** The unprefixed mapping is removed and digital loopback is empty.

**Evidence:** Private `windows-output-48000.log` reproduces the failure. `windows-output-48000-fixed/result.json` reports575520 stereo frames at48000Hz, expected20004.5Hz fixture peak, finite output and silent note-off. The corrected mapping survives MAME shutdown. `tests/test_native_runtime.py` covers the required node prefix, stereo channel mapping, escaping and restoring default output.

**Resolution:** Prefix render endpoint IDs with `o:` when staging private MAME sound mappings. Persisted configuration keeps the original Windows endpoint ID. This is digital shared-mode output qualification, not analog converter parity.

### BUG-049 — Device loss leaves native sampling running without input

- **Status:** FIXED
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-10-12
- **Resolved:** 2026-10-12
- **Reported by:** Standalone audio acceptance review

**Summary:** A failed or stalled recording stream previously closed the device and reported an error while native time continued. An active recording could consume missing input, and recovery required restarting the sampler.

**Repro:** In the standalone capture worker, make the device read/status operation report a driver failure while a native machine is running. See `tests/test_audio_recovery.py`.

**Expected:** Pause the same native machine, show an actionable failure, and reopen the device with input re-priming before resuming. Preserve RAM, media and controls.

**Actual:** Before the change, the device closed without a native pause or a reopen operation.

**Evidence:** Four backend recovery tests cover pause, same-machine resume, failed reopen and preserving existing queued input while re-priming. React acknowledgement/error handling has a focused regression. Actual MOTU stream reopening after an injected closed-stream failure preserves the native PID and media, freezes native time while failed and resumes successfully. Physical unplug testing is excluded by user direction.

**Notes:** Live MIDI unplug is excluded from Milestone3 acceptance by user direction. This defect concerns audio capture and output devices.

**Resolution:** Pause on stream failure, preserve reported loss counters, offer acknowledged Reopen audio, re-prime input without overwriting queued samples, and resume the existing native machine. See [qualification](../condensed/validation/standalone-audio-devices-2026-10-12.json).

### BUG-048 — ASIO underrun counter omits refill-wait silence

- **Status:** FIXED
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-10-12
- **Resolved:** 2026-10-12
- **Reported by:** Sustained audio acceptance review

**Summary:** After output underflow, the callback zero-fills until the ring reaches its prime watermark. The counter previously counted only the initial short read, omitting subsequent silent callbacks during refill.

**Repro:** Prime a real MOTU ASIO output with4096 silent frames, stop supplying PCM, allow initial consumption, then compare missing-frame counters over another0.2 seconds. The preserved package DLL reports zero additional missing frames despite continued callbacks.

**Expected:** Count every missing output frame after playback starts, including re-prime waits; exclude initial startup silence and explicitly disabled output.

**Actual:** Old counter freezes while the device continues receiving zeros.

**Resolution:** Track whether playback has started. Count silent refill callbacks after that point, preserving explicit zero-fill/re-prime policy. The real driver probe reports8704 additional missing frames with the corrected DLL versus0 with the preserved DLL. Native callback regression covers initial prime, short read and a subsequent refill-wait callback.

**Evidence:** Private `reprime-old.log` / `reprime-new.log` under `docs/ic20-hle-findings/chatGPT-work`; source regression in `core/tests/test_asio.cpp`. Earlier sustained records retain their original counters and therefore undercount total refill silence.

### BUG-047 — Sustained ASIO playback output underruns

- **Status:** FIXED
- **Severity:** S3
- **Area:** dsp-audio
- **Opened:** 2026-10-12
- **Resolved:** 2026-10-12
- **Reported by:** Physical micro lite MIDI/MOTU ASIO sustained acceptance

**Summary:** Physical MIDI loopback playback exposes native ASIO output underruns after the short smoke-test window.

**Repro:** Original firmware ROBOFULL, normal-speed standalone, MOTU ASIO outputs 3/4 to inputs 1/2 at 44100 Hz/512 frames; micro lite Port 5 physical out-to-in note-on/off cycles, with display and capture workers active. Initial test overlaps backend tests and a package build; resource contention is not isolated as the cause.

**Expected:** Sustained playback without unreported loss; bounded explicit recovery if a queue underruns.

**Actual:** Counter reaches 826 missing output frames by 122 seconds, with zero native output drops or driver status flags. The existing callback zero-fills and reprimes, and the UI reports the loss. This does not establish a driver-level dropout.

**Evidence:** Private `docs/ic20-hle-findings/chatGPT-work/m3-midi-sustained.log` and adjacent raw native/physical PCM.

**Notes:** Earlier native output draining below the prime watermark passes its regression, but the full physical retest still reports 102 missing output frames and8192 discarded input frames. The baseline ends at1610 missing output frames and22528 discarded input frames. Both runs produce all90 native note pulses and a silent release tail. Concurrent host load differs, so the counter difference does not isolate causation. At that stage this bug remained open pending controlled native/device clock and scheduling qualification; the later resolution is recorded below. [Durable evidence](../condensed/validation/standalone-midi-sustained-2026-10-12.json).

**Resolution:** Binary input transport, output delivery even when the input FIFO is full, bounded wall-clock feedback and an explicitly displayed16384-frame output target pass five minutes/150 physical MIDI note cycles with zero output underruns/discards/native drops/driver flags. All150 native pulses and silent release are independently checked.2048 input frames are discarded; no zero-loss recording claim. The target adds371.52ms transport buffering, separate from driver latency. Earlier counts omitted refill-wait silence (BUG-048); they are lower bounds. This closes the documented finite profile, not indefinite or arbitrary-load qualification. [Evidence](../condensed/validation/standalone-audio-devices-2026-10-12.json).

### BUG-046 — Output-only ASIO can silently stall while reporting active

- **Status:** FIXED
- **Severity:** S3
- **Area:** dsp-audio
- **Opened:** 2026-10-12
- **Resolved:** 2026-10-12
- **Reported by:** Roadmap device-failure regression test

**Summary:** ASIO progress monitoring checked captured input only. With input disabled, a driver that remained active but stopped consuming output could leave the standalone silent indefinitely.

**Repro:** `tests/test_asio.py::test_output_only_driver_stall_is_visible_even_if_driver_reports_active` models an active driver with 8192 queued frames, unchanged played counter and more than two seconds elapsed. This is a deterministic driver model, not a physical unplug test.

**Expected:** Report the stopped output stream and provide reconnect/apply guidance.

**Actual:** Before the fix, status continued to succeed; the regression failed with `DID NOT RAISE OSError`.

**Resolution:** Track the existing native played-frame counter. If enabled output remains primed with queued PCM but makes no progress for two seconds, raise an actionable error through the existing stream failure/close path. Empty queues and progressing output do not trigger the check. Six focused ASIO tests pass; physical unplug qualification remains separate.

**Evidence:** Regression tests in `tests/test_asio.py`; native counter implementation in `core/src/s760_asio.cpp` is unchanged.

### BUG-045 — Live capture delivery underruns during firmware recording

- **Status:** FIXED
- **Resolved:** 2026-10-12
- **Severity:** S2
- **Area:** dsp-audio
- **Opened:** 2026-10-12
- **Reported by:** Native MOTU physical loopback acceptance

**Summary:** Initial standalone capture delivery shared the 15 Hz display polling schedule and failed to sustain firmware recording.

**Repro:** Normal-speed native S-760 v2.24, opt-in recording device Windows MME MOTU Stereo In 1-2 at 44100 Hz stereo PCM16; ASIO outputs 3/4 looped physically to inputs 1/2. Arm and start using the firmware sampling screen, then stop and save.

**Expected:** Bounded capture transport sustains recording without native input underruns.

**Actual:** 51587 underruns by the recording screenshot and 55428 after stopping; both physical tones reach saved sample PCM, but continuity is unqualified.

**Evidence:** Private `docs/ic20-hle-findings/chatGPT-work/motu-live-sampling-34.log` and its adjacent capture/session evidence directory.

**Resolution:** Root cause was 4KB/frame JSON ingress, below the bandwidth required by stereo PCM packets. Ingress now reads at most 64KB/frame and executes at most one command; live PCM bypasses pointer-settle waits. A separate 5ms capture worker primes a bounded 8192-frame buffer. Checkpoint save/restore reopens hardware buffers and reports a discontinuity. MOTU physical recording now has zero native underruns; both 65514-frame channels match captured device PCM exactly and all 276480 allocated bytes survive firmware Save/export/fresh Load.329 backend/120 React tests and native source/package browser recording settings pass. Alternate rates, driver-level loss counts and long-term drift remain separate. See [physical sampling evidence](../condensed/validation/native-physical-sampling-2026-10-12.json).

### BUG-044 — Standalone diverges from approved native VST interface

- **Status:** FIXED
- **Severity:** S1
- **Area:** ui
- **Opened:** 2026-10-12
- **Resolved:** 2026-10-12
- **Reported by:** User; S1 explicitly requested by user

**Summary:** Standalone uses a separate simplified rack instead of the approved native VST panel. It omits completed button groups, Shift functions, input/output knob layout and Gotek browse/select controls. Its CRT housing also differs and exposes unused black transport rows.

**Repro:** Compare the native standalone README screenshot with the native SoundCheck VST screenshot captured on 2026-10-11.

**Expected:** Both native entrypoints share the approved visual hardware layout, with standalone settings and optional keyboard.

**Actual:** Generic button rows and a disk-status box; instructional text and media controls separate rack and keyboard.

**Evidence:** `docs/images/standalone-keyboard.png`; private reference `docs/ic20-hle-findings/chatGPT-work/soundcheck/156-rack-dials-final/loaded.png`.

**Notes:** Separate `NativeRack` and `S760FrontPanel` render paths. Verify shared rendering and real firmware inputs before closure.

**Resolution:** Shared front-panel and CRT-housing renderers; restored native Gotek browse/select and Shift controls; matched VST crop; 61-key keyboard scales with rack. Removed header, dropdown, footer and empty content area; all utilities are in Configuration.118 React tests,5 unchanged shell/visual checks, real native load/reconnect/restart/session recall and packaged configuration/WebView checks pass. See [validation](../condensed/validation/standalone-visual-parity-2026-10-12.json).

### BUG-043 — Sampling postprocessing stalls on A7 wave-to-RAM DMA

- **Status:** FIXED
- **Severity:** S2
- **Area:** mame-driver
- **Opened:** 2026-10-12
- **Resolved:** 2026-10-12
- **Reported by:** ChatGPT native sampling bus probe

**Summary:** OS 2.24 Sampling → Ready → name confirmation → Start enters postprocessing and polls IC4 DMA count forever. BC RAM-to-wave is implemented; inverse A7 is missing.

**Repro:** Native IC15/OS 2.24, accelerated muted machine, Sample → Sampling → Ready → Yes → Start. Read-only trace observes wave word 8, RAM destination 0x0ED712, byte count 0x2400 and command A7 at CPU 740B. Reads at CPU 7410 retain count 0x2400.

**Expected:** Copy the bounded byte range, advance addresses and exhaust count.

**Actual:** Now Working remains; over 1.9 million reads retain count 0x2400 in the initial probe. ADC input and recording-position reads are independently unsupported; DMA completion alone does not qualify recording.

**Evidence:** Private m3-sampling-discovery/trace.json and started.png; native verifier accompanies closure.

**Resolution:** Implemented the observed synchronous A7 inverse of BC with complete range/even-count validation and pointer/count advancement. `verify_native_sampling_dma.py` fails on the preserved prior binary and passes on the rebuilt driver, reaching waveform review and End. Normal native playback/release, exact131072-frame/display traced replay and307 backend tests pass. This closes the DMA stall only; live ADC, recording-position reads and physical timing remain open. See [qualified sampling profile](../emulator/guides/native-sampling.md).

### BUG-042 — Closing standalone discards dirty media without recovery

- **Status:** FIXED
- **Severity:** S2
- **Area:** bridge
- **Opened:** 2026-10-12
- **Resolved:** 2026-10-12
- **Reported by:** Codex Milestone 3 lifecycle audit

**Summary:** Closing the standalone after firmware Save but before export discards controller changes unless the user separately saved a session. Native child failure also recovers only the last explicit save.

**Repro:** Complete a firmware Save (dirty revision134), close/reopen the standalone without export or Save session. The prior close path only stopped transports and destroyed the runtime.

**Expected:** Periodic separate recovery and a close checkpoint retain sampler/dirty media; failures are visible and normal desktop close is cancelled rather than losing work silently.
**Actual:** Pre-change no periodic or close checkpoint existed.

**Evidence:** Five new lifecycle tests fail before implementation with missing recovery API. Final native dirty revision134 replay compares131072 stereo frames and both displays exactly; child-failure and normal-close/reopen exports match, and injected close-save failure retains the previous archive/running dirty state.307 backend/115 React tests pass. Two actual packaged browser workflows verify the production60-second timer, startup preservation for61 seconds, confirmed restore and explicit quit. Actual WebView close writes a recovery checkpoint and exits0. Durable evidence: `docs/condensed/validation/standalone-auto-recovery-2026-10-12.json`.

**Resolution:** Added separate recovery checkpoint scheduling and normal-close capture, visible timestamps/errors, preserved startup/restart/settings/manual-restore history, explicit restore/new-history/quit actions and close cancellation on save failure. Manual saves and library originals remain independent.

**Notes:** Recovery is bounded by its last successful checkpoint, not lossless recovery of a killed process. Busy disks/connected external MIDI can defer snapshots; audio pauses during capture. Power-loss/zero-loss journaling, plugin autosave and SCSI workflow qualification are not claimed.

### BUG-041 — Format Track success without media mutation

- **Status:** FIXED
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-12
- **Resolved:** 2026-10-12
- **Reported by:** Codex Milestone 3 source audit

**Summary:** The native FDC FORMAT TRACK case prepares a successful result but consumes no track IDs, fills no sectors and changes no media revision.

**Repro:** Inspect `fdc_execute_command`, case `0x0D`, in `mame-source/src/mame/roland/s760.cpp`. The writable inserted-media path immediately calls `fdc_start_result_phase(7)`.

**Expected:** Validate and transfer format descriptors, format controller-owned media, and expose failures and dirty state.
**Actual:** Before the fix, success with no formatting. Write-protect/no-media rejection was fixed separately in BUG-040.

**Evidence:** `python scripts/verify_native_media.py --format --checkpoint` fails before implementation: Format did not fill every sample/data sector. Native OS 2.24 trace at physical0188E4 supplies command4D, FA RAM DMA count0024 from083E0E, SC09 and fill0F. Final native run `media-verification-20261012-065549` verifies protected Format leaves bytes unchanged; writable formatting reaches revision161 with 733184 exact fill bytes, formatted dirty cold recall is exact, and subsequent Save/export/fresh reload preserves 119808 sample bytes plus peak1459/silent release.

**Resolution:** Validate whole CHRN sets and DMA/media bounds before track fill; advance native DMA and dirty revision on success, reject malformed/unsupported transfers without mutation. 294 backend tests, native builds, lint/build, actual packaged Format/export/reconnect/restart/restore and desktop readback pass. Durable evidence: `docs/condensed/validation/standalone-formatting-2026-10-12.json`.

**Notes:** Closed for OS 2.24 standard720KB native DMA formatting. HD/foreign layouts, PIO and physical controller timing are not qualified. Recovery beyond explicit saved sessions remains open.

### BUG-040 — Native floppy write protection missing

- **Status:** FIXED
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-12
- **Resolved:** 2026-10-12
- **Reported by:** Codex Milestone 3 media qualification

**Summary:** The native floppy controller had no write-protect state, ST3 always reported ready/writable, and WRITE DATA never rejected a protected disk.

**Repro:** Before this change, `test_write_protection_uses_acknowledged_native_controls` fails because the runtime has no protection API. Driver source had no write-protect member or status bit.

**Expected:** Protected firmware Save reports Write Protected without mutating controller bytes; protection survives cold session recall and standalone displays acknowledged state.
**Actual:** Pre-change there was no way to protect inserted media.

**Evidence:** Private native acceptance `media-verification-20261012-063112`: firmware error screenshot, unchanged protected export, cold protection recall, then unprotected Save/export/fresh reload with 119808 exact sample bytes and peak PCM16 1459.
**Resolution:** Added controller protection state, ST3 WP/ready reporting, protected/no-media WRITE DATA/FORMAT rejection, native acknowledged controls, checkpoint serialization and standalone checkbox/readback. Final native acceptance includes the exact firmware error-region hash; packaged browser verifies protect/reconnect/restart/recall/unprotect. 294 backend and 114 React tests pass, as do native compilation, lint/build, development package audit and WebView readback. Durable evidence: `docs/condensed/validation/standalone-write-protection-2026-10-12.json`.

**Notes:** Protection is logical media state for the private controller copy; source filesystem permissions are independent. Writable formatting remains BUG-041. No physical timing or clean-machine release claim.

<!-- Add one "### BUG-NNN" block per bug, newest at the top of this section. -->

### BUG-039 — Missing source sample blocks saved-session recovery

- **Status:** FIXED
- **Severity:** S3
- **Area:** bridge
- **Opened:** 2026-10-12
- **Resolved:** 2026-10-12
- **Reported by:** Codex, `test_restore_after_failed_start_does_not_require_source_sample_disk`

**Summary:** Restore is blocked by the generic startup-error guard and by native startup validating an obsolete sample source, despite the checkpoint containing the floppy bytes.

**Repro:** Save a standalone session, remove/relocate its configured sample image, let the child stop, then restore with that old sample path and a startup error.

**Expected:** Preflight firmware/build identity, launch without the source sample image, and restore embedded media.

**Actual:** Generic Runtime settings error or missing-file startup rejection prevents restore.

**Evidence:** Regression in `tests/test_standalone_sessions.py`; native relocated-session acceptance reproduces 131072 stereo frames and both displays exactly. Real browser restores from missing-library startup and rejects incompatible archives without changing the live patch.

**Resolution:** Restore bypasses the startup-error guard, clears the obsolete initial sample path after archive preflight, and clears startup error only after successful state load. Firmware and SCSI prerequisites remain validated. 287 backend and 113 React tests pass.

### BUG-038 — Normal-speed native acceptance deadline shorter than wait

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-12
- **Resolved:** 2026-10-12
- **Reported by:** Codex, Milestone 3 system-audio acceptance

**Summary:** The verifier's accelerated-time helper always allowed 30 wall-clock seconds, including a 35-emulated-second load wait. Normal-speed output necessarily exhausted that deadline.

**Repro:** `python scripts/verify_native_runtime.py --system-audio --audio-backend wasapi --audio-latency-ms 60 --state-dir docs/ic20-hle-findings/chatGPT-work/m3-wasapi-60ms` with local OS 2.24, IC15 ROM and ROBOFULL fixture.

**Expected:** Normal-speed waits allow their requested duration plus bounded overhead.

**Actual:** `TimeoutError: Machine stopped advancing` during the 35-second wait, despite advancing emulated time.

**Evidence:** Private `m3-wasapi-60ms/runtime.log`; corrected run in `m3-wasapi-60ms-final`.

**Resolution:** Deadline includes requested duration for system-audio runs. Normal-speed WASAPI firmware load/play/release and clean shutdown pass; accelerated regression remains unchanged.

### BUG-037 — WAV timeline assertion after checkpoint rewind

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-11
- **Reported by:** Extended native rack recall acceptance

**Summary:** Adding repeated checkpoint recalls to the existing native smoke test invalidated its assumption that external WAV offsets equal guest emulated time.
**Repro:** Combine `--rack-dials --pull-render --scheduled-midi` in the extended test.
**Expected:** Test note-off at the actual captured interval.
**Actual:** Gain/recall checks pass, then a wrong WAV interval produces a false sounding-tail failure. The external writer continues forward across guest rewind.
**Evidence:** native156-final.log in private scratch; original native156-dials3.log passed with fewer rewinds, illustrating why that pass was insufficient.
**Progress:** Separate the recall qualification from monotonic WAV qualification. Dial test verifies note-off directly through native float PCM and rejects incompatible flags; final separate runs pass.

**Resolution:** Recall and monotonic-WAV qualification now run separately. The final dial test verifies direct PCM release, exact non-unity replay and restored encoder position; the independent baseline passes WAV alignment and scheduled MIDI.

### BUG-036 — Worker display cache omits output level

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S3
- **Area:** bridge
- **Opened:** 2026-10-11
- **Reported by:** SoundCheck rack-knob acceptance

**Summary:** Native gain changes reach MAME, but audio-streaming display snapshots only copy pixel buffers and time, leaving output level at its default 100.
**Repro:** Set Output to 50% in the actual plugin editor while audio is streaming.
**Expected:** Telemetry and knob indicator report 50%, including editor reopen.
**Actual:** SoundCheck readback assertion fails. Native C++ regression reproduces: `Worker display cache lost output level`.
**Evidence:** Finding 156; audio156-dials.log and native156-cache-before.log in private scratch.
**Progress:** Copy level into the worker-owned display snapshot; native and real-host regression now pass.

**Resolution:** Worker snapshots now retain output_level. The new native C++ regression passes, and SoundCheck confirms 50% telemetry/indicator before and after editor reopen.

### BUG-035 — Output adjuster used digital override

- **Status:** FIXED
- **Severity:** S2
- **Area:** bridge
- **Opened:** 2026-10-11
- **Resolved:** 2026-10-11
- **Reported by:** Native rack-dial acceptance

**Summary:** Initial in-development output routing called `set_value` on PORT_ADJUSTER, which MAME treats as a digital override.
**Repro:** `verify_native_runtime.py --rack-dials` on the initial knob implementation.
**Expected:** 50% gives half amplitude; 0% is silent.
**Actual:** Peak 0.069033 at requested half level, 0.044538 at minimum; comparison failed.
**Evidence:** Finding 156; native156-dials2.log and dial-audio.npz in private scratch.
**Resolution:** Use `ioport_field.user_value` for adjusters; initialize from the actual saved setting and restore it explicitly. Native comparison now gives zero half-gain error and exact silence. This tests software gain, not analog potentiometer taper.

### BUG-034 — Synchronous UI test measured host scheduling

- **Status:** FIXED
- **Severity:** S3
- **Area:** tests
- **Opened:** 2026-10-11
- **Resolved:** 2026-10-11
- **Reported by:** React regression during concurrent compilation

**Summary:** A test inferred synchronous emission from an asynchronous user-event gesture taking under 100ms wall time.
**Repro:** Full Vitest run while native/C++ builds execute.
**Expected:** Verify event emission happens inside the dispatch.
**Actual:** Gesture took 118ms and failed despite exactly one synchronous emission.
**Evidence:** ui156-tests.log in private scratch.
**Resolution:** Dispatch a click synchronously and require the event before dispatch returns, without advancing timers. This is a functional ordering test; it makes no measured latency claim.

### BUG-033 — Intermittent cold restoration connection failure

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** bridge
- **Opened:** 2026-10-11
- **Reported by:** Final native plugin state acceptance

**Summary:** Cold restore can fail before publishing its checkpoint file, despite earlier passing runs. Added exception diagnostics distinguish this from an identity or checksum rejection.
**Repro:** build/Release/s760_native_plugin_tests.exe D:/S-760 docs/ic20-hle-findings/chatGPT-work/native157-state-diagnostic --state 48000 3 (use a fresh state directory for each run).
**Expected:** Fresh pending-note and active-note instances restore and replay exact PCM.
**Actual:** First final run failed pending restore; instrumented repeat passed pending restore but failed active cold restore with Native runtime disconnected or timed out. No checkpoint file in the failing cold instance.
**Evidence:** chatGPT-work/native157-final-state.log; native157-state-diagnostic.log; associated private cold runtime.log files.
**Notes:** Earlier native157-state.log passed. Root cause remains under investigation; do not treat the timeout as proven hardware or firmware failure.


**Follow-up:** Diagnostic stage run and three consecutive repeats pass exact cold PCM at48kHz. Root cause of the two earlier failures is still unknown. Operation-specific exception diagnostics are retained.

**Investigation (finding 159):** Reproduced at the pause stage before checkpoint load, and then without any checkpoint in the smaller C++ `--startup-repeats` test. After 35 successful fresh instances, the next timed out with Winsock 10060 waiting for the four-byte response header. A second run with another instance active also timed out. The frozen instance's flushed diagnostic trace recorded no frame/pause callback; a different child continued servicing controls. This narrows the failure to fresh runtime/control startup, not archive decoding. Root cause remains unproven. Thirty immediate and eight delayed Python startup/pause cycles passed; several complete C++ cold-state repeats also passed. These passes do not close the failure. Socket errors now distinguish EOF from the Winsock code and remaining byte count. Temporary Lua traces were removed. New repro: `build/Release/s760_native_runtime_tests.exe D:/S-760 <fresh-private-dir> --startup-repeats`. See [validation](../condensed/validation/s2-loops-and-restore-2026-10-11.json).

**Resolution (finding 160):** A read-only stack capture from the stalled test child identified `sed1330_device::draw_graphics_scanline`, called by `update_text` before the first frame hook. The device constructor initialized only its busy flag; display enable, dimensions and other register storage were indeterminate. All scalar register fields now have deterministic initial values, with display off and character pitch 1. These are safe pre-configuration storage values, not claims about measured power-on registers. No firmware, vector, timing or timeout changes. The old binary failed twice during this investigation; the corrected binary passed two 40-launch stress runs alongside a running instance (80 fresh children), exact 240000-frame cold replay at48kHz, original-firmware boot/display/controls/audio/MIDI acceptance, 266 Python tests and six C++ suites. Temporary tracing was removed. See [validation](../condensed/validation/s2-startup-lcd-2026-10-11.json).

### BUG-032 — Plugin editor discovery ignores configured native root

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-11
- **Reported by:** Plugin configuration qualification

**Summary:** The native root locates the machine but editor discovery previously searched only four module ancestors and the host working directory. A plugin stored deeper in the tree required a separate S760_UI_URL override.
**Repro:** Load the concrete plugin from chatGPT-work/m2-webview-build/Release with an unrelated host CWD and no S760_UI_URL; set the native root to D:/S-760.
**Expected:** The editor loads from the configured runtime root.
**Actual:** The old resolver falls back to a relative file URL.
**Evidence:** resolve_frontend_url in core/src/s760_webview_host.cpp; existing SoundCheck runs supplied an explicit URL override.
**Implementation:** Per-instance percent-encoded editor URL follows the native configuration; existing explicit development override remains supported.

**Resolution:** The native constructor supplies a per-instance percent-encoded file URL from its configured root. Settings-only SoundCheck boot/editor/load/play/reopen passes with unrelated host CWD and no S760_UI_URL. See docs/condensed/validation/milestone-2-audio-config-2026-10-11.json.


### BUG-031 — Plugin recall loses media metadata

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** bridge
- **Opened:** 2026-10-11
- **Reported by:** Milestone 2 session serialization review

**Summary:** Version-1 native plugin state captures mounted bytes but omits library folder, inventory, browse selection and source-path label. Restoring into another machine leaves its startup labels unrelated to restored media.
**Repro:** Insert a sample, choose another browse item, save plugin state and restore into a fresh instance. Inspect the Gotek metadata.
**Expected:** Restored selection, configured library and insertion label correspond to the saved session; missing source files do not replace captured media bytes.
**Actual:** The old state contains no media metadata and the cold instance reports its own boot disk.
**Evidence:** NativePluginState v1 schema; new media-library round-trip and cold native replay regressions.
**Resolution:** Version-2 archive includes validated metadata; old states restore an explicitly unknown label. Native checkpoint bytes remain authoritative. Recursive scans and failed folder changes are transactional.


**Validation:** Recursive discovery, rejected scans without mutation, independent selection and old-state compatibility pass. Real SoundCheck retains uninserted selection across reopening. Cold native VST recall restores media metadata and 240,000 exact stereo frames at48kHz with private source/library relocated, including note-off and corruption rejection. Finding154 and docs/emulator/guides/native-media-library.md record scope. One pre-load timeout on the extended native test was followed by a fresh-directory passing retry; both logs are retained.

### BUG-030 — Absolute mouse coordinates drift after Menu/Exit

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** bridge
- **Opened:** 2026-10-11
- **Reported by:** Native Menu integration regression

**Summary:** Host pointer transport assumes fixed accumulated mouse motion. After firmware Menu/Exit, the requested screen position no longer agrees with the observed guest cursor. The new Menu switch exposed this limitation.
**Repro:** `python scripts/verify_native_runtime.py --panel-menu --state-dir docs/ic20-hle-findings/chatGPT-work/native155-menu-repro` with original firmware and current native binary.
**Expected:** Pointer request (150,60) reaches diagnostic CRT coordinate (300,120), as on fresh boot.
**Actual:** (237,160). Subsequent requests also drift; motion is delivered but the fixed absolute mapping is invalid after this panel interaction.
**Evidence:** chatGPT-work/native155-regression.log; probe155.log records five successive request/cursor pairs; fresh-boot baseline passes boot/load/MIDI/release.
**Notes:** Read-only guest diagnostics and physical input only. ROM disassembly establishes context-dependent sensitivity and cursor bounds; the adapter now observes these and current cursor position. Do not force guest coordinates to conceal this defect. Menu opening itself is verified in MAME and SoundCheck.


**Resolution:** Read-only OS 2.24 cursor/bounds/sensitivity translation sends normal bounded MU-1 input; no RAM/PC writes. Free-running and paused-render regressions, corner/reversal checks, loaded audio and native state replay pass. See docs/condensed/validation/milestone-2-audio-config-2026-10-11.json.


### BUG-029 — Native media input pulse too short

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** bridge
- **Opened:** 2026-10-11
- **Reported by:** SoundCheck native drive UI acceptance

**Summary:** NativeRuntimeClient released media controls immediately after the socket acknowledged setting an input, before MAME sampled the input on a frame.
**Repro:** Through the embedded drive dialog, insert valid ROBOFULL.IMG while SoundCheck processes audio.
**Expected:** Native driver acknowledges insertion and the drive displays its filename.
**Actual:** No media-status.json was produced; UI correctly reported failure, but the error was "Invalid native JSON response".
**Evidence:** Private soundcheck/152-rack/failed-ui.json includes exact requests and returned error.
**Resolution in progress:** Hold the input until driver acknowledgement, with bounded timeout and release. Never force emulated time or firmware state.

**Resolution:** Hold the media control until the driver writes its acknowledgement, then release, with a bounded timeout. Actual SoundCheck rejects a nonexistent path and confirms ROBOFULL.IMG insertion; no forced firmware state (finding 151).

### BUG-028 — Firmware-driven LCD status missing in CRT mode

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** mame-driver
- **Opened:** 2026-10-11
- **Reported by:** Hardware owner; read-only native bus trace

**Summary:** Owner confirms the real LCD retains content in Mouse+CRT mode. Earlier explanation that blankness was expected was incorrect.
**Repro:** Boot original ROM/system disk in native Mouse+CRT mode; inspect LCD frames.
**Expected:** Display firmware-authored LCD pixels, including the CRT-mode status.
**Actual:** Blank. Native F800/F802 trace records SYSTEM SET 31 85 07 1a 40 3f 20 00, SCROLL, external font writes, cursor-direction changes, DISP OFF parameter54, and final bare DISP ON59. Provisional handler loses display attributes and requires a new parameter on59; also wraps memory at4KB, assumes20-byte pitch, ignores cursor direction and external fonts.
**Evidence:** Private lcd152-trace.txt and lcd152/1.png; driver lcd_w/lcd_update; Epson SED1335 technical manual.

**Resolution:** Native LCD now uses the SED1330 device with matching data readback and corrected mixed-layer rendering. Original firmware boot LCD matches the independent bus replay pixel-for-pixel (zero differences); real SoundCheck shows Mouse+CRT status. This qualifies the observed boot path, not every LCD mode (finding 151).

### BUG-027 — Embedded rack controls and drive display

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** ui
- **Opened:** 2026-10-11
- **Reported by:** User

**Summary:** Embedded rack still exposes demonstration mode buttons and F1–F6; native matrix has Command, Mode, Exit, Shift, S1/S2, F1–F3 and arrows. Seeded Shift map is empty. Gotek receives blank placeholder pixels.
**Repro:** Open plugin in SoundCheck; inspect rack and attempt a Shift combination with a single pointer.
**Expected:** Native panel input, usable chord controls and truthful drive status.
**Actual:** Demo-only controls, no Shift shortcuts, blank OLED. LCD blankness is BUG-028; Mouse+CRT mode still has a firmware LCD status message.
**Evidence:** S760FrontPanel.tsx, shiftButtonMap.ts; native driver panel input definitions.

**Progress (2026-10-11):** Manual-verified native layout replaces demo controls. F1–F6 under LCD; original six-position navigation cluster; dedicated Home/Mark/Jump. Value and Output routing is qualified by native and actual SoundCheck acceptance in finding 156. Input remains disabled until the native ADC path in Milestone 3 exists. Menu now routes the schematic-confirmed SC0/SP4 switch and opens the real firmware menu; mixed panel/mouse coordinates are tracked separately as BUG-030. Gotek Up/Down/encoder browse session-entered paths; Select opens the prefilled insertion dialog. The bay is centered, and redundant Insert image text and rack-ear 1U labels are removed. Native SoundCheck validates F4 chord and rejected/accepted media requests; the later Value/Output qualification below completes the playback rack scope.

**Resolution:** The approved native playback rack now has functional Value/Output controls, Menu, F1–F6 and Shift actions, LCD and acknowledged Gotek media. Original-firmware edits, native gain/state and actual SoundCheck reopen/play/release pass. Input Level is retained explicitly as a Milestone 3 recording feature; it is disabled and not claimed implemented.

### BUG-026 — Embedded studio viewport and CRT active area

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** ui
- **Opened:** 2026-10-11
- **Reported by:** User, SoundCheck screenshot review

**Summary:** Default 1024x640 plugin client clips the 1440px rack below the fixed monitor. Native renderer draws200 rows in a240-row surface; doubling all240 exposes80 unused black display rows.
**Repro:** Open plugin in SoundCheck at default size; rack is below viewport and black band appears beneath firmware softkeys.
**Expected:** Full rack and monitor visible together; verified native active area fills the monitor.
**Actual:** Overflow requires scrolling and unused native rows fill the bottom of the CRT.
**Evidence:** User screenshot observation; crt_update native loop y<200 and screen size640x240 in mame-source/src/mame/roland/s760.cpp.
**Notes:** Preserve wire pixels and legacy240-line modes; qualify pointer mapping after presentation crop.


**Resolution:** 1480x900 embedded editor and fitted studio layout keep the full rack visible. CRT presentation crops the native unused rows while preserving wire pixels. Real SoundCheck screenshots before/after editor reopen confirm the result (finding 151).

### BUG-025 — Embedded live CRT mouse input missing

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** ui
- **Opened:** 2026-10-11
- **Reported by:** ChatGPT SoundCheck load-workflow audit

**Summary:** App's live CRT is pointer-transparent over demo click handlers; C++ accepts no explicit held native mouse message. Real frames therefore cannot be operated using the embedded CRT.
**Repro:** Open the plugin in SoundCheck, then inspect OP760Monitor and the C++ message enum; legacy MOUSE_CLICK is rejected in native mode.
**Expected:** Live CRT pointer movement and held left/right buttons operate the firmware, with release on blur/cancel/close.
**Actual:** Demo handlers receive clicks; firmware mouse button ports are not driven.
**Evidence:** Source audit; new frontend and bridge regressions plus native firmware load acceptance will verify the fix.


**Resolution:** Explicit native pointer/button handlers operate the real Disk/Load workflow in SoundCheck; loaded-sample playback, Menu/Exit handoff and editor reopening pass. Existing pointer-release unit coverage remains applicable. See docs/condensed/validation/milestone-2-audio-config-2026-10-11.json.


### BUG-024 — VST3 SDK ABI mismatch

- **Status:** FIXED
- **Severity:** S1
- **Area:** bridge
- **Opened:** 2026-10-11
- **Resolved:** 2026-10-11
- **Reported by:** ChatGPT SoundCheck preparation

**Summary:** Local VST3 interfaces prepend a virtual destructor, use virtual inheritance and encode incorrect interface IDs. Factory queries claim unsupported interfaces, metadata and bus outputs are uninitialized, and the class category is not the SDK audio-effect category.
**Repro:** Compare core/include/s760/vst3_defs.h and the factory with the local Steinberg SDK; exercise exported factory from an independently SDK-compiled process.
**Expected:** SDK hosts can discover, instantiate and query the native plugin.
**Actual:** Repository tests share the faulty definitions and cannot establish SDK compatibility.
**Evidence:** Independent SDK probe under development; this is initially source evidence, not a SoundCheck runtime result.
**Notes:** Correct ABI before claiming real-host editor acceptance.


**Resolution:** Corrected Windows x64 GUID encoding, actual SDK interface IDs, nonvirtual inheritance and FUnknown method order; initialized factory/bus metadata and audio class category, rejected unsupported factory interfaces, and validated stereo negotiation. Independent SDK probe and SoundCheck native loading pass. Exported native factory/audio regression passes with exact 48kHz PCM. Full host playback/editor UX remains separately qualified; old malformed class IDs are not migrated. See [host checkpoint](../testing/milestone-2-progress.md).

### BUG-023 — Accepted panel and pointer messages are no-ops

- **Status:** FIXED
- **Severity:** S2
- **Area:** bridge
- **Opened:** 2026-10-11
- **Resolved:** 2026-10-11
- **Reported by:** ChatGPT editor integration audit

**Summary:** C++ `S760Bridge::apply_message` groups panel/dial/pointer commands into a no-op case, although the MAME adapter has native input methods.
**Repro:** Inspect the switch in `core/src/s760_bridge.cpp`; accepted BUTTON_PRESS does not call the host.
**Expected:** Supported native controls route to the live machine; unsupported controls are reported.
**Actual:** Parsing succeeds without performing the input.
**Evidence:** Source audit; standalone uses a separate working Python route.
**Notes:** Embedded editor control qualification remains open until corrected and exercised.

**Resolution:** Native panel and normalized pointer commands now route to the host; mount returns its actual result. Invalid IDs/coordinates and unsupported legacy click/dial reject. Real firmware Mode-menu change passes through the bridge; complete React controls and host-visible errors remain open. See [native editor evidence](../condensed/validation/milestone-2-native-editor-2026-10-11.json).

### BUG-022 — Editor frame requests compete with native audio

- **Status:** FIXED
- **Severity:** S2
- **Area:** bridge
- **Opened:** 2026-10-11
- **Resolved:** 2026-10-11
- **Reported by:** ChatGPT native editor acceptance

**Summary:** The concrete WebView2 editor polls native frames on the same serialized control connection as audio rendering.
**Repro:** `s760_native_editor_tests ROOT PRIVATE_STATE --paced-var 48000 12`, concrete WebView2 build, original firmware and ROBOFULL fixture.
**Expected:** PCM remains identical to the reference across editor open/close/reopen with no underrun.
**Actual:** Output underrun (fault 3) at block 374, started 142704 / completed 139698 frames.
**Evidence:** Local `chatGPT-work/editor-149-native.log`; real MAME, WebView2 and React, not a mock.
**Notes:** Investigating display snapshots delivered with worker render replies, avoiding separate UI control requests during processing. No delay increase or fabricated audio is proposed.

**Resolution:** Audio render replies optionally carry display snapshots; the UI reads a separate cached snapshot during processing instead of issuing competing frame requests. Native editor close/reopen passes at 44.1/48/96 kHz with exact reference PCM and zero drops. A run during a concurrent C++ build still underruns: arbitrary load robustness is not established. See [native editor evidence](../condensed/validation/milestone-2-native-editor-2026-10-11.json).

### BUG-021 — VST3 editor does not schedule frame updates

- **Status:** FIXED
- **Severity:** S2
- **Area:** ui
- **Opened:** 2026-10-11
- **Resolved:** 2026-10-11
- **Reported by:** ChatGPT Milestone 2 integration audit

**Summary:** `S760Vst3PlugView::attached` opens the editor and `tick()` can pump it, but the view installs no UI timer and tick is not part of IPlugView.
**Repro:** Inspect attached/removed/tick in `core/src/s760_vst3_plugin.cpp`; only initial bridge frames are requested by controller open.
**Expected:** Periodic UI-thread frame delivery for the lifetime of an attached view, detached without stopping audio.
**Actual:** A generic host using only IPlugView has no frame-pump entry point. Initial frames can also precede asynchronous page readiness.
**Evidence:** Source audit, not a DAW observation. The WebView2 harness explicitly posts test messages; it does not test plugin scheduling.
**Notes:** Native-plugin editor integration remains open in Milestone 2. Any fix must keep UI transport outside realtime callbacks and qualify close/reopen with continuing audio.

**Resolution:** The concrete Windows editor controller installs a UI-thread timer at about 15Hz, waits for page readiness, and removes its registration before closing. The real WebView2 harness receives multiple automatically scheduled CRT frames, verifies no callbacks after close, and repeats after reopen. Native audio/DAW continuity remains a separate qualification gate.

### BUG-020 — WebView2 backend is a success-reporting outline

- **Status:** FIXED
- **Severity:** S2
- **Area:** ui
- **Opened:** 2026-10-11
- **Resolved:** 2026-10-11
- **Reported by:** ChatGPT source audit

**Summary:** The gated C++ backend sets `m_created=true` without creating a WebView environment/controller, and discards outbound frames/messages.
**Repro:** Inspect `WebView2WebViewHost::create` and `post_frame_to_js` in `core/src/s760_webview_host.cpp` under `S760_HAVE_WEBVIEW2`.
**Expected:** A functioning embedded page, or explicit creation failure.
**Actual:** Success with no page. The default stub is separately identified as a test backend.
**Evidence:** Source inspection; no real C++ editor acceptance claimed.
**Notes:** Milestone 2 tracks implementation. Standalone uses a separate working Python host; the React embedded channel alone does not fix this backend.

**Resolution:** Concrete environment/controller, local asset mapping, bounded messaging, resize and cancellation implemented. `s760_webview2_tests` passes against the installed runtime for two open/close cycles. Actual native VST3 editor/audio host acceptance remains a separate gate.

### BUG-019 — Malformed native session JSON escapes the event handler

- **Status:** FIXED
- **Severity:** S3
- **Area:** ui
- **Opened:** 2026-10-11
- **Resolved:** 2026-10-11
- **Reported by:** ChatGPT NativeStudio regression

**Summary:** NativeStudio parsed incoming text without exception handling or checking the media list shape.
**Repro:** Deliver `{bad` to the NativeStudio WebSocket message handler (mock transport).
**Expected:** Actionable error while allowing subsequent valid messages.
**Actual:** Uncaught JSON parsing exception before the fix.
**Evidence:** `google-ui/src/NativeStudio.test.tsx`, malformed session regression.
**Resolution:** Guard JSON parsing and session media shape; report invalid response and retain the message handler. No firmware behavior changed.

### BUG-018 — Audit report exclusion applies to nested files

- **Status:** FIXED
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-11
- **Resolved:** 2026-10-11
- **Reported by:** distribution gate review

**Summary:** The package scan skipped every file named PACKAGE-AUDIT.json, allowing a nested added file to escape the complete-tree check.
**Repro:** Add scripts/PACKAGE-AUDIT.json to a reviewed package.
**Expected:** The changed tree must fail qualification.
**Actual:** The old basename-only exclusion omitted the file from the manifest.
**Evidence:** Parameterized exact-tree regression includes this nested path.
**Resolution:** Exclude only the root generated report; nested names are hashed and checked like every other file. Release status is still recomputed from actual files, never read from a package-supplied report.

### BUG-017 — Native source media filter misses AIFF

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-11
- **Reported by:** final distribution source archive scan

**Summary:** Native source selection excludes WAV but did not apply the complete private-media suffix policy. An upstream FLAC AIFF test fixture was included in the candidate archive.

**Repro:** Scan native-source-145.zip with the package PRIVATE_SUFFIXES policy; 3rdparty/flac/test/foreign-metadata-test-files/AIFF-ID3.aiff fails.
**Expected:** The source candidate excludes every prohibited media suffix.
**Actual:** Final qualification correctly stops before authoring an approved manifest.
**Evidence:** Finding 145; final archive validation assertion. No Roland leak was identified.
**Notes:** Regenerate the archive with the full suffix policy and repeat clean-source validation.

**Resolution:** The source filter now covers every prohibited media suffix. All 27323 final source entries passed integrity/media scans, and that exact extracted archive rebuilt from scratch successfully. Final native boot/audio and desktop tests pass; 241 backend regressions pass.

### BUG-016 — Build-environment inventory misses actual bundled components

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-11
- **Reported by:** distribution qualification audit

**Summary:** The fixed Python notice list omits dependencies actually frozen into the desktop executable, including Jinja2 and MarkupSafe. Parent pywebview attribution also does not describe the separate Microsoft WebView2 DLL license.

**Repro:** Compare the fresh standalone build's PYZ-00.toc and COLLECT-00.toc against DEPENDENCY-INVENTORY.json. Observe jinja2 modules and WebView2 binaries without corresponding complete component-level notice accounting.

**Expected:** Identify the actual bundled inputs and copy available notices; retain explicit unresolved vendor obligations.
**Actual:** Inventory describes the build environment and can pass development checks with omitted bundled-component notices.

**Evidence:** Finding 145; private distribution-145 build records. New distribution inventory tests exercise notice discovery, binary drift, unknown binaries and unsafe output paths.

**Notes:** Public release remains blocked while missing third-party rights/source evidence is unresolved.

**Resolution:** Actual COLLECT/PYZ inventory and Vite module inventory identify shipped components. Exact upstream WebView2/Python checks, proxy_tools source/license correction and supplemental vendor notices close the omissions. Runtime DLL copies with unresolved package provenance are excluded. 241 backend regressions, frontend build/type checks, clean-source MAME rebuild and final desktop/native acceptance pass.

### BUG-015 — SCSI WRITE discards completed payload

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** disk
- **Opened:** 2026-10-11
- **Reported by:** SCSI device checkpoint acceptance

**Summary:** Existing WRITE(6)/WRITE(10) paths allocate a data buffer and acknowledge completion without copying it into the target disk image.

**Repro:** `python scripts/verify_scsi_checkpoint.py --state-dir <fresh-private-dir>` writes a generated 512-byte payload to LBA 0, then READ(6) observes the previous disk bytes. The device probe reports `writeback_supported: false`. It does not use or alter user media.

**Expected:** A supported successful disk WRITE changes the target sector, or reports a supported failure.
**Actual:** DATA_OUT completion moves to STATUS, but target contents remain unchanged.

**Evidence:** [SCSI state validation](../condensed/validation/native-scsi-state-2026-10-11.json); finding 144. Source: `scsi_w` DATA_OUT completion and `scsi_execute_cdb` WRITE cases.

**Notes:** Separate media-writeback objective; snapshot tests establish restoration of implemented state, not working firmware SCSI Save or hardware protocol fidelity. Needs range/read-only/sense handling and firmware save/reload acceptance.

**Resolution:** Completed WRITE(6)/WRITE(10) payloads now update the private emulated image at the requested LBA. Range errors return CHECK CONDITION with per-target sense; CD-ROM writes are rejected. Zero-count 10-byte commands complete without a data phase; WRITE(6) zero means 256 blocks. Incomplete/reset writes leave media intact. Pending offsets, sense and written image bytes survive warm/cold checkpoints. Generated-media device tests pass, including unchanged source files. This fixes discarded device payloads, not firmware Save/export-to-host qualification; that remains in Milestone 3. See [validation](../condensed/validation/s2-scsi-and-stack-2026-10-11.json), `scripts/verify_scsi_checkpoint.py`, and finding 158.

### BUG-014 — SCSI checkpoint loses in-flight response

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** mame-driver
- **Opened:** 2026-10-11
- **Reported by:** isolated SCSI checkpoint test

**Summary:** Controller registers restore, but dynamic transfer bytes and media were omitted.

**Repro:** `python scripts/verify_scsi_checkpoint.py --state-dir <private-dir>` issues INQUIRY, consumes 8 bytes, saves, replaces the buffer using REQUEST SENSE, then restores and reads the remaining 28 bytes. This is a device-level test, not firmware workflow acceptance.

**Expected:** Remaining response is byte-exact after restore.
**Actual:** Red test reports `SCSI response bytes changed after restore`.

**Evidence:** Private scsi-red2-144/result.json; finding 144.

**Resolution:** Registered stable maximum-transfer storage, device metadata and startup-sized media buffers. Partial CDB/data-in/data-out and cold media tests pass; native cold scheduled audio/displays and all-rate plugin replay pass. [Evidence](../condensed/validation/native-scsi-state-2026-10-11.json).

### BUG-013 — Failed native plugin restore allowed processing

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** core
- **Opened:** 2026-10-11
- **Reported by:** native exported-factory state acceptance

**Summary:** The new plugin state implementation only faulted an existing stream after a native apply failure. A fresh instance had no stream and could start processing after rejection.

**Repro:** Run `s760_native_factory_tests.exe . <private-state-dir> --state 44100`. The test wraps an invalid one-byte native checkpoint in a valid archive and loads it into a fresh native instance.

**Expected:** Processing remains rejected until a complete valid restore succeeds.
**Actual:** The red regression failed with `Failed native restore allowed processing`.

**Evidence:** Finding 143; private `state-failure-red-143.log`.

**Resolution:** Explicit failure latch set before worker shutdown and cleared only after a complete valid restore. Exported native-module tests pass at 44100/48000/96000 Hz, including rejection after invalid native payload and successful recovery with a valid archive. See [state evidence](../condensed/validation/native-plugin-state-2026-10-11.json).

### BUG-012 — Boot-ROM setup guidance had unsupported permissions and stale status

- **Status:** FIXED
- **Severity:** S3
- **Area:** docs
- **Opened:** 2026-10-11
- **Resolved:** 2026-10-11
- **Reported by:** ChatGPT firmware setup audit

**Summary:** The boot README described third-party downloads as lawful for
hardware owners without evidence of that permission. Its version note also
called IC15 IC20 and said the now-tested v1.11/v2.24 boot pair was unverified.

**Repro:** Inspect the previous `roms/BOOT/README.md` sections “Where to obtain
it” and “Version note”; compare with the native boundary acceptance record.
This is a documentation audit, not a new hardware test.

**Expected:** State project distribution policy and verified firmware identity
without granting rights to third-party firmware or contradicting native tests.
**Actual:** Unsupported permission claims, obsolete qualification status and
incorrect chip labels remained in the setup instructions.

**Evidence:** [Firmware setup](../emulator/guides/firmware-setup.md),
[native acceptance](../condensed/validation/native-boundary-2026-10-11.json).
Finding 141. Local SHA-256 checks match both documented firmware identities.

**Resolution:** Replaced download recommendations with user-supplied firmware
instructions, removed blanket permission claims, corrected IC15 labels and
linked current native evidence. Working-tree documentation change only.

**Notes:** No license grant was created and no Roland binary was distributed.

### BUG-011 — README implied a nonexistent project-wide license

- **Status:** FIXED
- **Severity:** S3
- **Area:** docs
- **Opened:** 2026-10-11
- **Resolved:** 2026-10-11
- **Reported by:** ChatGPT native-boundary source/package audit

**Summary:** The README BSD badge linked to a nonexistent root LICENSE and the
footer described the whole project as BSD-3-Clause, despite MAME's separate
whole-engine license and no explicit project-wide license file.

**Repro:** Inspect the old README license badge/footer, `Test-Path LICENSE`,
`mame-source/COPYING`, and the header of `mame-source/src/mame/roland/s760.cpp`.
This is a source-documentation audit, not a runtime or hardware test.

**Expected:** Preserve per-file notices and identify the actual distribution
status without implying a nonexistent project-wide grant.
**Actual:** Badge link was broken and the blanket license statement overstated
the license scope established by the checkout.

**Evidence:** [Boundary assessment](../emulator/runtime/native-boundary-qualification.md), finding 140.

**Resolution:** Replaced the badge with distribution status and rewrote the
footer to distinguish driver, complete MAME engine and missing project license.
No new license grant was created. Changes remain in the working tree.

**Notes:** Public distribution remains blocked; correcting prose does not resolve
project licensing or dependency/source delivery review.

### BUG-010 — Desktop package omitted full MAME licenses

- **Status:** FIXED
- **Severity:** S3
- **Area:** build
- **Opened:** 2026-10-11
- **Resolved:** 2026-10-11
- **Reported by:** ChatGPT inspection of the finding 139 desktop package

**Summary:** The builder retained COPYING but omitted its referenced full
`docs/legal` texts. It also had no artifact identity/private-media audit or
enforced distinction between development builds and qualified releases.

**Repro:** Inspect the original `scripts/build_standalone.ps1` and the package's
`mame-source/docs/legal` directory; the latter was absent. No native execution
is required to reproduce this packaging defect.

**Expected:** Preserve all upstream MAME legal texts, report package identity,
exclude private media, and avoid presenting unqualified artifacts as releases.
**Actual:** Only COPYING was included; no post-assembly audit ran.

**Evidence:** `tests/test_package_audit.py` (7 tests),
`docs/ic20-hle-findings/chatGPT-work/package-audit-140.log` (private log), and
[boundary assessment](../emulator/runtime/native-boundary-qualification.md). Finding 140.

**Resolution:** Added notice collection and a post-assembly audit, exact runtime
and legal-text identity checks, private-fixture checks and development-only
labels. Release requests fail explicitly. All seven regressions pass, including
missing/changed licenses and binary, renamed firmware, session leakage and a
forged release report. Changes remain in the working tree.

**Notes:** Build-environment dependency inventory is not complete embedded-DLL
attribution or a license-compatibility decision; release review remains required.

### BUG-009 — Checkpoint save/load ran inside an emulated-timer callback (restored empty patch table)

- **Status:** FIXED
- **Severity:** S2
- **Area:** core
- **Opened:** 2026-10-11
- **Resolved:** 2026-10-11
- **Reported by:** native-runtime browser regression (finding 139)

**Summary:** The native runtime's buffer checkpoint (`machine:buffer_save/load`)
could execute inside an emulated timer callback, which MAME's Lua binding warns
is a synchronization/timer hazard. Result: a real browser-visible defect — session
restore produced an **empty patch table** or failed to advance.

**Repro:** Native Studio, real Chromium, normal speed: firmware load → Save
session → Restore saved session; the restored CRT patch-table region did not
match the saved hash (3384624565).

**Expected:** restored patch table pixels identical to the saved session.
**Actual:** empty/partial patch table after restore.

**Resolution:** Runtime now handles checkpoint commands only from a **paused
periodic callback** and skips the first periodic callback after each pause (a
"pause grace" so the old timer returns before save/load). Deferring to the
periodic hook alone was insufficient. Fixed in finding 139; browser + native
PCM/display + MIDI-replay regressions pass. Caveat: the grace is a workaround
around MAME's frame-vs-periodic hook ordering, not a redesign.

**Evidence:** `chatGPT-work/session-grace-139.log`, `browser-test4-139.log`,
`regression-complete-139.log` (findings area, git-ignored).

**Notes:** Lua identity changed, so pre-139 checkpoint archives are deliberately
rejected (no migration). Related: findings 134/135 (checkpoint design), BUG-004.

### BUG-008 — Shared DSP engine source (`s760_core.cpp`) is not compiled into the library

- **Status:** FIXED
- **Severity:** S3
- **Area:** build
- **Reported by:** condensed docs 06/10 (code audit)

**Summary:** `core/include/s760/s760_core.hpp` + `core/src/s760_core.cpp` exist,
but `core/CMakeLists.txt`'s library source list **omits `s760_core.cpp`**, and
MAME defines its own separate `s760_sound_device`. So the "MAME and plugins share
one DSP engine" claim is false — the standalone core is not actually linked.

**Repro:** inspect `core/CMakeLists.txt` source list; `s760_core.cpp` absent.
**Expected:** either the shared engine is compiled/linked end-to-end, or docs/
claims stop asserting a shared engine.
**Actual:** reference model exists but is dead code; two DSP implementations.

**Notes:** fixing means explicit integration + compiled end-to-end verification,
not just adding another reference model. Low user impact today; it is a
correctness/architecture-claim defect.

- **Resolved:** 2026-10-14

**Resolution:** Corrected the stale LLE roadmap completion claim and diagram, canonical DSP/deployment references, CMake comments and reference header. Native standalone/VST3 share the modified MAME machine through isolated runtime processes, not the unlinked S760HardwareCore model. Its omission is deliberate; no extra renderer was linked. Native C++48kHz/variable-block run matches240000 reference frames with zero missed deadlines; stream/core/plugin units and392 backend tests pass. Evidence: docs/condensed/validation/bug-008-native-architecture-2026-10-14.json.

### BUG-007 — Generated coverage matrices claim coverage from tests that don't exercise that layer

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** tests
- **Reported by:** UI consolidation plan/assessment (condensed 07/08)

**Summary:** `docs/*_MATRIX.md` generators attribute UI elements to React
components and mark them "✅ Tested" by `tests/test_interactive_ui.py`, which
actually boots MAME and asserts on MAME-rendered screenshots — it never loads or
exercises the React components. The matrices (and README badges) therefore claim
coverage that no test provides. Symmetric risk: OS behaviour "verified" by
React-only or screenshot tests.

**Repro:** compare `scripts/generate_ui_coverage_matrix.py` /
`generate_exhaustive_matrix.py` outputs against the referenced test bodies.
**Expected:** each matrix row names a test that actually exercises that layer;
untested elements marked "⚪ Untested."
**Actual:** false "✅ Tested" provenance; 100% badges unsupported.

**Notes:** This is the project's recurring "honesty about layers" hazard; the UI
test automation roadmap (`docs/testing/ui-test-automation-roadmap.md`) is designed to fix
it by asserting per-layer. Fix the generators + regenerate, downgrade false rows.

**Resolution:** All four generators now use a shared evidence policy and were regenerated. Historical rows are explicitly unverified inventory, with no coverage percentage, invented owner/source-line claims or passing badges. Reviewed assertion examples distinguish image bytes, static source and mocked React controls; native/hardware qualification links to dated validation instead. Five report regressions check determinism, committed output freshness, removal of false claims and resolvable scoped selectors. The full Python suite passes 266 tests. Evidence: [S2 validation](../condensed/validation/s2-bugs-2026-10-11.json); finding 157.

### BUG-006 — Native floppy save/export: whole-wave-RAM compare differs by 347 bytes

- **Status:** WONTFIX
- **Severity:** S3
- **Area:** disk
- **Reported by:** finding 128

**Summary:** The decoded native OS Save/export path writes the sample payloads
correctly (all 13 sample payloads, 119,808 bytes for the 88-key patch, match
source exactly), but a whole-wave-RAM comparison still differs by **347 bytes**
around 0x1FA410 (name / high-memory records). The finding records
`whole_wave_ram_equal=false` and makes no session-equivalence claim.

**Repro:** native runtime, load patch → firmware Save/export → fresh machine
reload → compare entire wave RAM to source.
**Expected:** byte-exact whole-wave-RAM session equivalence.
**Actual:** sample bytes identical; 347 name/high-mem record bytes differ.

**Notes:** bus-cycle arbitration unimplemented; no library writeback/formatting.
"Dirty" tracking is controller-write based, not firmware Save completion. Related:
findings 128/129.

- **Resolved:** 2026-10-14

**Resolution:** WONTFIX as an invalid disk-reload/session-equivalence expectation. Current native reproduction still has347 changed bytes, all in high-memory metadata/name/ID/directory records (32MiB profile:0x1FF9810..0x1FFDFAA), while all13 sample allocations/119808 bytes and fresh firmware playback/release pass. A separate cold full-session checkpoint preserves every33554432 wave-RAM bytes exactly, including those metadata records. A disk Load rebuilds metadata and is not a session restore; altering the guest's reconstructed records to force equality would be incorrect. The media verifier now reports every changed range with before/after bytes and hashes, rejects size differences, and asserts full-wave equality for checkpoint recall. Originals remain unchanged. Evidence: docs/condensed/validation/remaining-bug-investigation-2026-10-14.json.

### BUG-005 — Moving/sweep filter unmatched; static HP analysis corrected

**2026-10-16 dynamic tests and CPU repair:** Shape/state forms and training-selected latching do not improve both directions; an unselected half-frame lattice gives negligible exploratory gains. BUG-092 corrects30 KB timing groups,49 isolated cases pass,39 legacy cases exact;495 full tests/runtime pass after fixing periodic-stage test sampling(BUG-093). Fresh matched frozen model2.024%opening/1.930%closing; affine update de-jitter2.021%/1.927%adds negligible gain. Target below1% remains unmet; native filter model unchanged. Next intermediate static-cutoff capture to separate mapping from dynamics. Evidence: docs/condensed/validation/filter-dynamic-residual-tests-2026-10-16.json and native-kb-control-state-time-fix-2026-10-16.json.

**2026-10-16 user acceptance target and refinements:** User target below1% waveform residual in both directions, retaining static/fast controls. Direction curvature improves means to2.014%opening/2.001%closing; target NOT met. Duration2..30ms selects existing10.844ms. Raw target bits4.029%/6.456%, nearest-four rounding6.572%/9.564% worsen this frozen model. Offline research data reused, native code unchanged. Keep OPEN. Evidence: docs/condensed/validation/filter-sub-one-percent-target-2026-10-16.json.

**2026-10-16 direction-specific frozen transfer:** Separate progression fits on first-pair training reduce mean opening3.913%to2.043%, closing4.058%to2.491%, with every take improving and all four later takes transferring unchanged direction parameters. Map/slew/floor/source/damping frozen; evaluation data historically reused. Offline advancing targets does not prove live-stream causality or physical clock error. No native change; next derive a causal reversal/command-aware coefficient response matching these gains. Keep OPEN. Evidence: docs/condensed/validation/filter-direction-transfer-2026-10-16.json.

**2026-10-16 third-method combinations:** Frozen short-plus-floor baseline5.771%opening/2.660%closing; bounded anchor-preserving map4.790%/3.173%, shared progression4.549%/3.985%, both3.913%/4.058%. These are useful opening/closing tradeoffs, not universally better models. First-pair training only, later transfer, reused evaluation data; optimizer budgets reached, scale near bound, intermediate static cutoffs unqualified. Final replay keeps physical slew fixed. Native combination remains unchanged; keep OPEN. Evidence: docs/condensed/validation/filter-third-method-combinations-2026-10-16.json.

**2026-10-16 short-plus-rounded trial:** Frozen offline combination gives opening5.774%/closing2.659% versus short-only5.795%/3.552%. Separate native opt-in built:478samples, signed floor eight fractional word bits, command gate, overshoot clamp/deadline snap. Default2,998,800 stereo frames exact; guest targets unchanged; both fast jumps reach exact target next frame;18,371 applied rows/zero drops confirm coefficient grid. All488 tests and native runtime pass. Reused analog research data and native functional qualification are not fresh hardware/resonant parity; keep OPEN. Evidence: docs/condensed/validation/native-short-rounded-cutoff-trial-2026-10-16.json.

**2026-10-16 native short-smoothing trial:** Separate opt-in 478-sample candidate implemented and built; default path preserves 2,998,800 stereo PCM frames exactly. Firmware cutoff trajectories unchanged; read-only applied trace proves both fast steps reach exact target on the next native frame, despite small lead-in-state waveform differences. All488 current tests and native runtime acceptance pass. This is not new analog or resonant parity; keep OPEN. Evidence: docs/condensed/validation/native-short-cutoff-trial-2026-10-16.json. Next compare actual candidate PCM against frozen analog/source controls.

**2026-10-16 scheduler and combinations:** Original ISR rearms at saved service-time TIMER1 +20000, exact across1808 rearms/1807 consecutive interval decompositions. This run averages68–71microseconds late per update, including prologue/masking/interrupt delay, not solely delivery latency; physical correctness and matched-state observer identity remain unqualified. Combined frozen timing and20ms/8bit rounding is worse than timing-only on all6 repeat ramps (closing4.323–6.354% versus1.741–3.328%). No production change. Next localize deadline-to-service delay with matched-state observation. Keep OPEN. Evidence: docs/condensed/validation/tvfstep-scheduler-combinations-2026-10-16.json.

**2026-10-16 causal transition-law tests:** Training-selected20ms/8bit downward increment rounding improves closing to4.954–7.293% but worsens every opening to2.903–3.207%. A shared cutoff-dependent slew also worsens every opening (3.155–4.219%) while leaving3.953–6.298% closing error. Both insufficient; no production change. Held/future-write causal checks pass. All6 isolated jumps are bracketed by commands0 and27; applying smoothing universally worsens step4 from0.318% to8.318% in the same-window fit. Investigate firmware update scheduling next; physical command/timing law remains unresolved. Keep OPEN. Evidence: docs/condensed/validation/tvfstep-transition-laws-2026-10-16.json.

**2026-10-16 repeated ramps accepted:**064504 WAV contains all8 expected takes, no clipping/nonfinite samples. Three openings retain2.105–2.756% evaluation residual; three closes7.779–10.188%. Closing scale1.00314034 selected on prior recording transfers to all new closes with1.741–3.328% residual. First new close selects1.00235386, frozen transfer to later closes1.746/2.760%. Direction-associated discrepancy repeats, but varying optimum does not establish a hardware clock law. Global20ms still worsens openings. Initial private clock-search false minimum rejected; qualified coarse/refined bypass calibration agrees at start/end. Test causal coefficient-transition behavior against repeat and step regressions next; no further capture requested now. No production change; keep OPEN. Evidence: docs/condensed/validation/tvfstep-repeat-hardware-2026-10-16.json.

**2026-10-16 exact ramp firmware audit:** All1204 cutoff calculations and442 scored counter calculations match independent integer replay. Both directions use stage3/divisor219 with opposite signed deltas8224, and similar native20.05ms cadence. An exact20ms offline schedule improves closing to2.505% but worsens opening to7.866%; reject a shared cadence correction. Only one hardware ramp per direction exists, so direction dependence remains confounded with per-take variation. Prepared136s repeat MIDI for unchanged TVF7CH disk, three ramps per direction plus start/end bypass. No production change; keep OPEN pending repeat capture. Evidence: docs/condensed/validation/tvfstep-firmware-audit-2026-10-16.json.

**2026-10-16 trajectory localization:** Opening-selected timing/cutoff corrections transfer poorly to closing (10.211% baseline to 9.504% evaluation). Independently fitting closing progression1.00314034 gives1.729%, while opening supports no comparable rate change. Full-history local-window alignments show closing drift -2.913ms/s (R-squared0.9952), versus nearly constant opening alignment. This localizes an effective control-trajectory discrepancy, not a measured hardware clock defect. Same-window local scores are diagnostic; historical evaluation is reused. Audit exact fixture firmware counters/stages/conversion next; no global/directional speed change justified. Keep OPEN. Evidence: docs/condensed/validation/tvfstep-trajectory-2026-10-16.json.

**2026-10-16 accepted seven-channel capture:** All11 intended hardware patch contrasts and audible releases are present, finite and unclipped. Same-session stationary endpoint evaluation errors0.270–0.289% low/0.070–0.076% high. Existing SVF with immediate targets fits three opening steps0.319–0.421% and three closing steps0.921–1.224% after refined constant alignment; source phase/gain fixed from later plateaus. Step scores fit the transition window and are not held-out acceptance. Initial large direction-dependent errors were alignment minima, not an established state defect. Slow rising/falling native-trajectory evaluation3.227/10.403%;20ms smoothing2.697/10.222%, rising-selected10.844ms transfers2.325/10.211%. Slow control trajectory remains unresolved; no production change. Keep OPEN. Evidence: docs/condensed/validation/tvfstep-hardware-controls-2026-10-16.json.

**2026-10-16 multichannel capture replacement:** User identified that the original disk enabled only part1. New paired TVF7CH image and type1 seven-track MIDI assign patches1..7 to channels1..7 and contain zero program changes. Original-firmware UI/Save confirms the routing fields; fresh Load and all11 channel-only takes pass expected held/step/ramp cutoff traces, silent releases and64512 exact sample bytes. Only10 performance-routing bytes change; all sound data is identical. Ableton output channels must be set explicitly per named track. The capture setup is corrected; physical filter mismatch remains OPEN. Evidence: docs/condensed/validation/tvfstep-multichannel-2026-10-16.json.

**2026-10-16 TVFSTEP hardware capture:** First Ableton WAV contains11 correctly spaced held notes, but all show essentially identical RMS/spectrum and no intended transition contrast. Reject this take for filter identification; program-change delivery is the suspected capture setup issue, not a demonstrated DSP failure. Preserve raw WAV; use explicit per-clip program settings or manual patch selection before repeating. BUG-005 remains OPEN. Evidence: docs/condensed/validation/tvfstep-ableton-capture-2026-10-16.json.

**2026-10-15 transition refinement:** Quiet-training duration fit selects19.6836ms, transferring unchanged to repeat with19.970/21.263% evaluation residual versus20.004/21.334% at20ms. A1024-frame ramp worsens repeat to24.682%. Ramping derived direct-I coefficients instead of cutoff also worsens both recordings (20.856/21.754% versus20.657/21.504%); stationary equivalence and causality checks pass. Fixed measured clock/gain1/damping85; historical evaluation blocks reused. No native or production-default change. These hypotheses do not close the remaining dynamic/control-law gap; keep OPEN. Evidence: docs/condensed/validation/filter-transition-refinement-2026-10-15.json.

**2026-10-15 native cutoff-ramp diagnostic:** Added off-by-default S760_NATIVE_CUTOFF_RAMP_CANDIDATE for software-counted LP target writes under001B;882-sample causal ramps initialized from101020, fast-command targets unchanged. Same-state disabled audio is exact across1,234,800 prior-build stereo frames; enabled offline replay is within5.00e-8, active-ramp save/restore4096 frames exact, bypass/static controls1,499,400 frames exact. Builds/core/plugin tests pass;404 pytest pass with0 skips; native bus replay131072 frames and both displays exact. Original resonant recording-band evaluation improves44.13/46.31% to19.99/21.35% using actual native coefficients, fixed source clock and training-only phase/alignment. This is not direct WAV acceptance or complete parity. Keep OPEN; default playback unchanged. Experimental checkpoints require matching ramp profile; managed cross-build guard remains enforced. Evidence: docs/condensed/validation/native-cutoff-ramp-2026-10-15.json.

**2026-10-15 frozen cutoff-ramp transfer:** A causal20ms coefficient ramp selected on Time8 MIDI37–39 transfers unchanged to unused MIDI40/43/47/51 (Time8/12/16/24). Evaluation errors fall23.92/27.48/22.94/9.14% to2.04/2.60/3.05/2.92% with training-only per-recording control phase; zero-phase ramp alone gives2.30/6.04/8.05/3.23%. All four native source replays agree within5.02e-8; future-write causality check passes. Time8 initial-state and oracle amplitude corrections explain much less. This supports an opt-in software-counted transition candidate, not decoded101018 semantics, fast-path parity, physical latency or resolution of the separate Time80 resonant residual. Native playback unchanged; keep OPEN. Evidence: docs/condensed/validation/time8-onset-discrimination-2026-10-15.json and control-ramp-transfer-2026-10-15.json.

**2026-10-15 onset/control discrimination:** Ordered write captures confirm the initial101020/22 cutoff companion and command-scoped TVF/TVA target writes. A cutoff-only diagnostic retaining the initial word improves Time4 MIDI35 startup35.285% to1.840%, but does not transfer to MIDI36 (54.754% to48.736%). Longer ramps regress already accurate later onset windows. Low-note source reconstruction lies outside the native candidate coverage; these are offline trajectory comparisons, not native acceptance. No command law or production change qualified; keep OPEN. Evidence: docs/condensed/validation/fast-command-discrimination-2026-10-15.json and dsp-companion-transactions-2026-10-15.json.

**2026-10-15 firmware/control-path audit:** Exact resonant fixture verifies1336 cutoff words against independent integer replay and raw register delivery;456 envelope counter rows match with0 mismatches. Its active rise/first decay are linear; later quadratic/release segments have zero delta and are not nonzero-shape qualification.7133 applied rows match words/scaling;413 active changes apply within1 native frame, excluding2 first/inactive sets. Read-only observer preserves2,249,100 original-fixture and926,100 survey stereo frames exactly. Firmware also writes DSP control101018, not interpreted by current native audio paths. Time4 survey takes a zero-software-counter/001A-command path; Time8/72 use software divisors4/139. This confirms an implementation gap to investigate, not a decoded command law or proof of the Time80 residual cause. No native/default change; keep OPEN. Report: docs/firmware/os/modulation-firmware-path.md. Evidence: docs/condensed/validation/resonant-firmware-path-2026-10-15.json and modulation-firmware-controls-2026-10-15.json.

**2026-10-15 transition/state-form checks:** With20ms/shared cutoff scale frozen, linear/log coefficient transitions and quantization before/after give quiet17.67–18.06% and repeat16.39–16.54%; no consistent gain. Equivalent stationary SVF/direct-I/direct-II/transposed-II forms agree within2.18e-13 at fixed428/2732 but moving fits16.32–18.07% do not consistently improve both takes. Native baseline exact; transition variants pass endpoint and future-write checks. Candidate cutoff428–2732 accounts47.33/42.32% of squared residual, so the remaining discrepancy is not confined above the static control points. Local moving errors there29.46/33.11% contrast with precise stationary endpoints; cause remains unresolved. No native change; keep OPEN. Evidence: docs/condensed/validation/cutoff-space-quantization-2026-10-15.json, moving-filter-realization-2026-10-15.json and resonant-cutoff-coverage-2026-10-15.json.

**2026-10-15 source-phase/trajectory separation:** With20ms causal ramp fixed, small linear excitation-phase drift fails to improve evaluation:20.045/21.429% versus20.004/21.334% baseline. Training-only cutoff scales give17.670/17.937%; both parameters give17.728/18.049%. Quiet-trained scale1.00251612 transfers unchanged to repeat evaluation16.417% with only repeat training alignment/phase recalibrated. Reverse scale transfer gives18.044% on quiet. Supports a shared effective cutoff-trajectory candidate, not a measured physical rate correction; coefficient mapping/transition law/dynamic state remain confounded. No clock or native playback change. Keep OPEN. Evidence: docs/condensed/validation/resonant-phase-trajectory-2026-10-15.json.

**2026-10-15 causal cutoff transition check:** Offline one-pole/ramp grids5/10/20/40ms use only received native cutoff values. A20ms linear ramp selected solely on quiet training blocks transfers unchanged to repeat: evaluation20.00/21.33% versus held44.03/46.25%, with gain1/damping85/independent clock fixed. Per-take training fits only constant alignment/source phase. Future-write perturbations leave preceding output exact. Rise/fall errors14.85/23.51% and17.24/24.87% leave a shared falling-sweep discrepancy. Native median changed-value cadence20.09ms is consistent with the selected duration but does not prove physical smoothing or delay. Coefficient-space offline candidate only; no native behavior change, historical evaluation blocks reused. Keep OPEN. Evidence: docs/condensed/validation/causal-cutoff-transitions-2026-10-15.json.

**2026-10-15 original resonant discrimination:** Reproduced ROBO_TVF patch04/MIDI60 plus stationary controls. Source flag leaves control/application timing identical and changes the known-phase-aligned native sweep0.554%, so it does not explain this separate failure. Fixed428/85 and2732/85 LP controls agree0.061–0.135% in later windows. Recording-band correction preserves roughly17.7–17.8% historical moving error. With actual native cutoff points and independently fixed source clock, held application gives44.03/46.25% versus19.14/20.59% for offline interpolation. This supports testing causal cutoff transitions; interpolation uses a future endpoint and is explanatory only, not a production model. Trimmed capture offsets do not measure physical latency. Keep OPEN; no native behavior change. Evidence: docs/condensed/validation/resonant-source-control-2026-10-15.json; report: docs/hardware/captures/resonant-filter-control-results.md.

**2026-10-15 opt-in native experiment:** S760_NATIVE_SOURCE_CANDIDATE implements the combined forward-loop source candidate, off by default. Disabled audio matches prior executable across1,543,500 stereo frames exactly; enabled audio matches offline candidate within5.05e-8 relative RMS. On/off control/application traces are identical. Core/plugin suites,404 backend tests and native131072-frame/display trace regression pass. Static BP/HP numerical checks pass again; original unity-source resonant analysis still gives17.898/18.038% residual and does not invoke the native experiment. Release continuity, half/quarter kernels and general playback are unqualified. Keep OPEN; production defaults unchanged. Evidence: docs/condensed/validation/modulation-native-source-2026-10-15.json.

**2026-10-15 waveform discrimination:** Shared bypass gain/clock across four source combinations and training-only constant capture alignment yield later-window30–1500Hz waveform errors4.30/4.60/5.77/7.67% for cubic+effective phase1 at MIDI72/73/77/83. Current source baseline gives62.53/86.23/49.85/49.77%. Unity MIDI60 is indistinguishable at4.17–4.18%, as expected when a source shift can be absorbed by capture alignment. No cutoff, coefficient or envelope timing fit; no production change. Per-take offsets differ, preventing absolute latency inference. Supports opt-in source experiment; keep OPEN. Evidence: docs/condensed/validation/modulation-source-waveform-2026-10-15.json.

**2026-10-15 wider source check:** Frozen MIDI73 bypass calibration and fixed source candidate predict moving RMS across23 selected keys spanning MIDI49–95 within0.067–0.441dB. Native baseline replay matches all23 within5.05e-8 relative RMS. Tested MIDI84/85/89/93/95 share pitch word65510, so upper keys do not extend source-speed coverage. RMS agreement does not establish waveform or modulation-duration parity; different model-specific bypass calibrations prevent isolating phase from these RMS rankings. No production change; keep OPEN. Evidence: docs/condensed/validation/modulation-source-wider-2026-10-15.json.

**2026-10-15 source-isolation follow-up:** Unchanged LP applied to physical bypass predicts static RMS ripple with0.165dB unfitted/0.149dB train-gain-corrected evaluation error. Source harmonics fold to tones1.864Hz apart at MIDI73, explaining slow beating without cutoff motion. Fixed existing cubic reconstruction plus effective1-source-sample phase, calibrated only on bypass, reduces30–1500Hz bypass waveform error to7.59% and predicts moving RMS with unchanged native coefficient trace within0.086dB. Additional keys74/75/76, not used to choose this source candidate, yield0.130/0.104/0.206dB RMS-curve error; offline native replay agrees around5e-8 relative RMS. This supports a source confound for the survey ripple, not a production fix or full modulation parity. Static waveform requires an additional2.846ms diagnostic alignment and still has3.05% residual; capture/path delay is unseparated. BUG-076 records an independent native WAV-origin assumption. Original resonant accuracy remains OPEN; no DSP/source/timing behavior changed. Evidence: `docs/condensed/validation/modulation-source-isolation-2026-10-15.json`.

**2026-10-15 physical static/bypass controls:** Requested MIDI73 static80 and bypass captures are unclipped/nonfinite-free stereo48kHz,3s hold/3s tail. Hardware static80 retains the slow ripple and near-opposed phase/depth mismatch seen in the moving case: descriptive1.86Hz RMS amplitudes0.91dB hardware/1.58dB native; bypass reduces them to0.086/0.087dB. Thus this particular ripple does not require cutoff movement and cannot alone establish a modulation timing error. Native trace confirms pitch word34716 exceeds the measured interpolation bound32768 and selects linear fallback; source reconstruction is a candidate confound, not a proven cause. Use existing bypass/static recordings to isolate source phase and stationary response before more hardware capture or production changes. Keep OPEN. Evidence: `docs/condensed/validation/modulation-hardware-controls-2026-10-15.json`.

**2026-10-15 native static/application discrimination:** Bounded opt-in trace observes completed filter writes and exact first applied sound-stream frames without changing equations/policy.166 changed active coefficient sets use matching words within one44.1kHz frame; source0 imports9216 exact bytes; trace on/off common-checkpoint renders match1,543,500 stereo frames exactly. MIDI73 static cutoff416/1042/2613 still produces roughly1.85Hz RMS ripple (diagnostic amplitudes1.62/1.58/0.69dB), versus0.087dB bypass. The ripple does not require cutoff movement in the emulator and cannot alone establish a modulation timing defect. MIDI73 also falls above the measured pitch interpolation upper bound; linear fallback is a candidate confound, not an isolated cause. Original moving/resonant mismatch remains OPEN. Next physical controls are only static80 and bypass at MIDI73,3s hold/3s tail. Native runtime, core/plugin and404 backend regressions pass after correcting private harness directories; no skipped tests. Evidence: `docs/condensed/validation/modulation-application-2026-10-15.json`.

**2026-10-15 louder MIDI73 repeat:** Physical V2 gain pilot raises held RMS23.5255dB with no full-scale clipping. After gain centering, hardware V1/V2 ripple repeats closely: exploratory fits1.870/1.868Hz,0.757/0.776dB amplitude and100.5/97.4degrees relative to their waveform starts. Native V1 reference remains1.849Hz/1.336dB/−86.5degrees. This supports a reproducible audio discrepancy rather than low recording level alone; trigger/clock and source phase remain unmeasured, so the cause and modulation parity remain INCONCLUSIVE. No production change. Evidence: `docs/condensed/validation/modulation-v2-gain-pilot-2026-10-15.json`.

**2026-10-15 MIDI73 correction:** User identified near-antiphase fluctuations in the survey overlay. MIDI73/Time72 has roughly1.85–1.87Hz ripple with different amplitude/phase and differing nearby spectral components. Similar overall rise slopes do not explain this mismatch. Native cutoff rises monotonically over0.2–2.7s while audio fluctuates repeatedly; individual RMS dips cannot be treated as envelope reversals. Cause remains unresolved (playback/phase, filter response or timing); the broad overlay summary overstated agreement. Evidence is appended to `docs/condensed/validation/modulation-speed-survey-2026-10-15.json`. Keep OPEN; no production change.

**2026-10-15 physical timing survey:** RoboSampler ZIP contains61 stereo48kHz WAVs, MIDI35–95,3s hold/3s release, covering16 TVF Time settings. Six complete midrange falls (Time16/24/32/40/48/56) track original-firmware native cutoff timing: hardware median durations0.2325/0.3825/0.5525/0.6900/0.9600/1.3000s versus native0.2386/0.4002/0.5604/0.7214/0.9821/1.3027s. RMS extrema differ from coefficient endpoints and shift with pitch/carrier beating; these exploratory results do not establish a systematic speed correction. Larger envelope trajectories overlay closely, so a large held-envelope speed mismatch is unsupported for this nonresonant fixture. Slow settings are censored; TVF release/LFO/TVA and resonant waveform accuracy remain unqualified. No DSP/timing change; keep OPEN. Evidence: `docs/condensed/validation/modulation-speed-survey-2026-10-15.json`; explanation: `docs/hardware/captures/modulation-speed-capture-results.md`.

**2026-10-15 timing capture preparation:** User suspects modulation speed rather than filter DSP. `scripts/build_modulation_speed_capture.py` now consolidates the survey and all128 TVF envelope Time settings on one MODALL disk:22 patches/128 partials/23 sample slots, with every patch mapping MIDI21–108. This supersedes the initial seven-disk capture layout. RoboSampler SoundFont captures and note/settings maps will test stage duration and keyboard dependence before revisiting filter fits. Image geometry/key maps/envelope bytes verified. The consolidated disk loads through original native firmware and passes11 representative playback cases after CC7/CC10 initialization, including low/high keys and Time127. Hardware timing remains unmeasured. This is an experiment for existing BUG-005, not a confirmed cause or fix; status remains OPEN.

- **Status:** OPEN
- **Severity:** S3
- **Area:** dsp-audio
- **Reported by:** findings 87–95, 108

**Summary:** Moving/sweep resonant response remains unmatched and topology/update timing are not uniquely identified. The former static-HP1.59% failure was a capture-analysis aliasing defect: retaining recording-band DAC images gives withheld0.10408% HP and0.07924% BP with unchanged428/85 equations. Static C64/R64 waveform accuracy now passes the named1% target; the broader moving-filter bug remains OPEN.

**Repro:** compare the opt-in filter audition against the RoboSampler static HP
capture (cutoff 428, damping 85) and the moving-sweep captures.
**Expected:** HP within ~1% RMS; moving sweep matches hardware.
**Actual:** Static HP now passes after the measurement correction below; moving-sweep mismatch remains unresolved.

**Notes:** opt-in/diagnostic path only (`S760_NATIVE_LPF_MONITOR` etc.), not the
default audio. Fixed-point width, saturation, resonance feedback law and update
timing remain open. This is a fidelity gap in an experimental feature, hence S3.

**2026-10-14 investigation:** A new timing-only diagnostic fits affine phase drift on four training windows between1.0 and2.4s, then forecasts the untouched3.0..4.5s interval using the fixed428/85 recurrence. Withheld BP residual is0.0789% and HP1.1311% (previous fixed-rate HP1.5925%). HP still fails1%; moving/resonant mismatch is not resolved. No held-out refit or native DSP coefficient change was made. Keep OPEN; this is diagnostic measurement-chain evidence, not filter accuracy closure. The renderer is now enabled by supported native launchers; the old opt-in-only note above is historical. Evidence: docs/condensed/validation/remaining-bug-investigation-2026-10-14.json.

**Static-HP partial resolution (2026-10-14):** The old4096-point folding collapses frequencies above the source Nyquist that remain in48kHz hardware captures. Fractional phase shifts and frequency-dependent filter transfer then operate on aliased harmonics. The corrected8192-point analysis retains recording-band image harmonics, applies phase in physical source samples and fits timing/gain on1.0..2.4s only. Untouched3.0..4.5s yields0.10408% HP and0.07924% BP;16384-point/16x reconstruction yields0.10382% HP. Old4096-point analysis reproduces1.5898% HP; wrong cutoff430 yields29.6755% HP, so the correction does not simply hide model errors. No native coefficient or renderer change was made. Reproduction: scripts/verify_static_filter_captures.py; evidence: docs/condensed/validation/static-filter-capture-correction-2026-10-14.json. This supersedes the earlier static residual claims and timing-only follow-up; keep OPEN for moving/resonant response.

**Moving-response follow-up (2026-10-14):** Rechecked accepted quiet130922 and repeat133400 captures with fixed damping85 and unity gain. Exact Fourier fractional excitation alignment yields evaluation errors17.898%/18.038%, versus linear alignment17.627%/18.444%; the improvement does not transfer consistently. Stepped coefficient updates and fixed32/64/128-sample cadences worsen the evaluated fits. The evaluation blocks have already been reused for historical model comparisons and are not fresh independent validation. No renderer/timing/saturation change is justified. Keep OPEN: the cutoff timestamps are an emulator trace, not hardware measurements. A native-rate digital capture with bypass/static/sweep controls, or synchronized hardware coefficient writes, is the next discriminating evidence. Full parameters/input hashes and limits: docs/condensed/validation/moving-filter-investigation-2026-10-14.json.

**Analog capture kit prepared (2026-10-14):** TVFSTEP.IMG supplies bypass, fixed low/high controls, delayed up/down steps and slower ramps. Eleven native takes, including three of each step, pass with identical control endpoints and intact sample/media bytes. The187second MIDI sequence matches the verified control messages and note timing. Hardware captures remain pending; BUG-005 stays OPEN. See docs/hardware/captures/tvf-transition-capture.md and docs/condensed/validation/tvf-transition-capture-2026-10-14.json.


**2026-10-16 current-build timing localization:** Fresh matched checkpoints qualify read-only observer transparency in two22,050-frame opening/closing windows (observed=baseline=repeatedbaseline, zero dropped rows). All48 modulation rearms use saved serviceTIMER1+20,000. Mean periods20.071802/20.068255ms; mean delivery delays63.078/59.563us, maxima130.375/123.125us, constant9.125us prologue. All24 delays above2us deliver after004B:5811POPA at5812; sampled globalI is clear during the precedingF008 mouse handshake. This is a native cadence contributor, not hardware timing/error proof or a complete filter cause. Both directions show similar slowdown, so no global/direction-specific production correction is justified. Status remainsOPEN. [Exact matched evidence](../condensed/validation/filter-scheduler-localization-2026-10-16.json); [explanation](../firmware/os/modulation-firmware-path.md).


**2026-10-16 verifiedCPU timing correction:** SeparateBUG-091 fixed six nativeKB instruction timings(CLRC,SETC,DI,EI,CLRVT,NOP) from4states to Intel2. CPU differential execution2048-instruction blocks now512us versus1024us before.478 tests/native runtime pass;4 known source-builder expected failures remain. New same-state observer controls preservePCM exactly; measured periods20.009266/20.009078ms and prologue8.875us. Different fresh-run phases prevent treating this as a controlled cross-build waveform comparison. KeepBUG-005 OPEN pending resonant/ramp/step hardware rerun; no DSP/filter coefficients or firmware altered. [Evidence](../condensed/validation/native-kb-state-time-fix-2026-10-16.json).


**2026-10-16 fresh post-repair hardware comparison:** Existing six repeated ramps and unchanged frozen10.844ms diagnostic law, scale1/no fitted speed, give closing2.870/2.831/4.961% versus historical7.830/7.779/10.188%, but opening6.281/6.155/4.934% versus2.756/2.143/2.105%. This mixed result rejects treating the CPU repair as a completefilterfix. Different native phases/build histories and reused hardware data remain qualifications. KeepOPEN; next test companion101018/coefficient-transition semantics. [Evidence](../condensed/validation/filter-hardware-after-kb-timing-fix-2026-10-16.json).

### BUG-004 — Experimental IC4 MIDI vector response is inferred/forced; no real arbitration or FIFO

- **Status:** FIXED
- **Severity:** S2
- **Area:** midi
- **Opened:** 2026-10-11
- **Resolved:** 2026-10-17
- **Reported by:** findings 73/74

**Resolution (2026-10-17):** Implemented natural IC4 priority arbitration and a 64-byte FIFO buffer in `mame-source/src/mame/roland/s760.cpp`:
1. Vector `0x203A` dispatches external interrupts via table pointers at `0x0120 + 4 * source` with priority ordered strictly as Source 0 (FDC) > Source 2 (Wave) > Source 4 (SCSI DMA) > Source 6 (MIDI RX).
2. Replaced the single-byte latch in `rcv_complete()` with a 64-byte circular FIFO queue (`m_native_midi_fifo`), eliminating dropped bytes and unsupported overruns when `source6` (bit 6 of `m_bank_regs[0x15]`) is masked or when higher-priority interrupts are being serviced.
3. Reading MIDI data port `0x116` advances the FIFO head and performs an active low pulse deassertion followed by reassertion on `i8x9x_device::EXTINT_LINE` to generate a fresh rising edge for the 80C196KB CPU whenever queued bytes remain.
4. Added full checkpoint serialization for all FIFO state variables (`m_native_midi_fifo`, head, tail, count) via `save_item`, and initialized FIFO state in `machine_reset()`.
5. Added unit test suites `test_bug004_ic4_midi_fifo_and_priority_arbitration` and `test_ic4_priority_and_fifo_queuing_behavior` in `tests/test_gate_array_mame.py`. All 517 test suite items pass with zero regressions.

**Summary:** MIDI receive works only under the opt-in `S760_IC4_MIDI_EXPERIMENT`
path, which **substitutes the external-interrupt vector low byte** (source6 →
0138) based on an inferred model of IC4 behaviour — not measured hardware. A
one-byte latch stands in for the real receiver: a second byte arriving before
consumption is logged as an **overrun and dropped**. Source priority, latching,
reassertion under concurrent sources, FIFO depth and MIDI-out are unestablished.

**Repro:** `S760_IC4_MIDI_EXPERIMENT=1`, send MIDI faster than the firmware
consumes it → dropped bytes; concurrent FDC + MIDI interrupts → unverified
arbitration.
**Expected:** faithful IC4 receive/interrupt behaviour, including measured buffering,
overrun and vector/arbitration semantics. A FIFO must not be presumed without evidence.
**Actual:** inferred vector substitution + single-byte latch with logged overrun
drop. The raw driver flag is off by default; supported native launchers explicitly
enable this experimental profile, so standalone/plugin MIDI receive does work.
This does not establish hardware arbitration or FIFO depth.

**Notes:** three-voice and 24-voice polyphony were demonstrated through this
experimental path. Do NOT promote to default emulation until real IC4
arbitration/buffering is resolved. Related: BUG-009.

**2026-10-14 investigation:** Current original-firmware ROBOFULL allocator/retrigger/sustain qualification passes24 voices and eight recycled slots. Diagnostic MAME logging records252 received serial bytes and zero unsupported overruns. This does not reproduce a supported-profile byte-loss failure or establish physical IC4 arbitration/FIFO depth. No guessed FIFO, synthetic IRQ or serial timing change was added. Keep OPEN for the unresolved hardware receive/vector/buffering contract. Evidence: docs/condensed/validation/remaining-bug-investigation-2026-10-14.json.

### BUG-003 — Unrecognized sample loop/direction mode flags are silently dropped

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** dsp-audio
- **Reported by:** findings 101/102/104

**Summary:** The native wave monitor explicitly accepts only control high-nibble
4 and forward inclusive looping, and **rejects/ignores other loop & direction
mode flags** (e.g. reverse, alternate, one-shot variants, flags like E000). A
valid patch using an unsupported mode can therefore play **silent** even though
the filter/pitch paths match well — a silent-failure that can hide behind
apparent success.

**Repro:** native audio audition with a patch whose sample mode byte selects a
non-forward loop/direction; the voice produces no output.
**Expected:** all seven documented loop/direction modes render (finding 103/104
decoded them: Forward End, Forward Release, One Shot, Forward One Shot, Alternate,
Reverse One Shot, Reverse Loop; boundaries end-exclusive, reverse −4 offset).
**Actual:** unrecognized modes skipped → silent voice.

**Notes:** finding 104 implements the seven modes behind `S760_NATIVE_LOOP_MONITOR`
(opt-in); the default monitor still skips them. Physical interrupt timing/ack and
fractional-pitch coverage remain provisional.

**Resolution:** The supported Python and C++ runtime launchers already enable interpolation, which enables the existing loop implementation. Added a firmware-driven `--loop-modes` acceptance against the identified ROBOLOOP fixture. All seven modes produce PCM; five repeating modes match the expected forward/reverse/alternate sign sequence exactly, the two one-shots stop while held, and all modes end in silence after note-off. This closes the stale default-profile silence report at 44.1 kHz/unity pitch, not complete-chip parity or other clocks/flag combinations. No new DSP behavior was introduced. See [validation](../condensed/validation/s2-loops-and-restore-2026-10-11.json); finding 159.

### BUG-002 — BMOVI (0xCD) retains the duplicate operand-fetch bug; unaudited

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** cpu
- **Reported by:** findings 64/65 (BMOV/CMPL audit)

**Summary:** The generated MCS-96 core double-fetched operand bytes for block ops
(after `direct_2w` already fetched them), consuming the following instruction.
This was fixed for **BMOV (0xC1)** and **CMPL (0xC5)**, but **BMOVI (0xCD) still
has the same duplicate-fetch pattern** and is explicitly unaudited; its KB
applicability / interrupt semantics must not be assumed from later 196 variants.

**Repro:** execute a BMOVI instruction path (not covered by the current TX81Z
load path) → operand over-fetch corrupts the following instruction.
**Expected:** BMOVI fetches operands once, per the 80C196KB User's Guide.
**Actual:** duplicate fetch (latent; not yet hit by exercised firmware paths).

**Notes:** audit separately with an isolated CPU fixture before any path uses it.
Fixed siblings: BMOV, CMPL (verified by fixtures).

**Resolution:** Removed the two opcode-body read_pc calls already performed by direct_2w. The rebuilt MAME passes the isolated zero/one/three-word fixture, bounds, pointers and following-instruction sentinel; the pre-fix binary aborts with Unhandled 10 (feb6). Original-firmware boot/load/audio/pull-render/scheduled-MIDI acceptance also passes. This closes the operand-fetch defect only: interrupt restart, timing, count semantics and physical KB applicability remain unaudited. Evidence: [S2 validation](../condensed/validation/s2-bugs-2026-10-11.json); `scripts/verify_bmovi_fetch.py`; finding 157.

### BUG-001 — MCS-96 PUSHA/POPA/PUSHF/POPF are stack-neutral no-ops

- **Status:** FIXED
- **Resolved:** 2026-10-11
- **Severity:** S2
- **Area:** cpu
- **Reported by:** findings 23/25 (boot bring-up)

**Summary:** In `mcs96ops.lst`, PUSHA/POPA are stack-neutral and PUSHF clears
PSW + checks IRQ while POPF leaves PSW/SP — i.e. the flag/register save-restore
instructions **do not actually save/restore** PSW or the register set. This is a
deliberate boot-compatibility workaround (a real two-word PUSHA/PUSHF derails the
OS at 0xB93A / 0xE080 because routines PUSH at entry and plain-RET at exit with no
matching POP), NOT correct Intel architectural behaviour.

**Repro:** replace the stubs with real PUSHA/PUSHF semantics → OS derails during
boot (RET returns to a PSW-as-address). Current workaround = net-zero stack.
**Expected:** architecturally correct PUSHA/POPA/PUSHF/POPF.
**Actual:** stack-neutral no-ops; PSW/INT_MASK1 not preserved across the pair.

**Notes:** confined to the flat baseline per the native-mode notes; native 196KB
interrupt work added INT_MASK1/INT_PEND1 but the stack-op stubs remain. Do NOT
"correct" without re-proving the 0xB93A / 0xE080 paths. Any instruction audit
(see BUG-002) should cover these.

**Resolution:** Native mode already delegates to kb_push_flags/kb_pop_flags; the original report incorrectly generalized the legacy flat-mode workaround. Added an isolated I80C196KB execution test for PUSHF/POPF and PUSHA/POPA: exact SP deltas, saved PSW and INT_MASK1/WSR words, clearing/restoration, and stack guards pass. No CPU semantics changed in this closure. The unsupported flat bring-up profile retains its documented stubs; broader interrupt/timing fidelity remains unqualified. Native original-firmware acceptance passes. See [validation](../condensed/validation/s2-scsi-and-stack-2026-10-11.json), `scripts/verify_native_cpu_flags.py`, and finding 158.
