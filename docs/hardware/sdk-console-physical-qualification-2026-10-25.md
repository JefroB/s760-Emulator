# Physical qualification of the public controller/display API

S760UI1 passed on the user's physical S-760 on 2026-10-25. Task **25.3.5.4**
is complete for the tested GB-6 + CRT profile, including front-panel controls.
The user also confirmed, “Yes, startup was clean,” after being asked specifically
about the text-over-Roland-logo glitch. **BUG-274 is fixed** for this path.

Ordinary C and C++ clients inherit boot-controller selection, display clearing
and bounded CRT batching through the public SDK console. Applications do not
need to copy the diagnostic display/input MMIO or assembly. The checked drawing
override also passed. Application navigation and confirmation remain explicit.

## Identity and verification

- Pristine `S760UI1.IMG`: SHA256
  `abe951b1b242770b5d9812255f64ebd32bf0d10af540d175d20d767b580af027`.
- Returned `K:/S760UI1.IMG`: SHA256
  `6e3855cfaced3bc41264e2421fade7853591e54eb441a37a577acea5fb4d333a`.
- Build ID: `4f30d3655d3a49e9237142f9870df966`.
- Both images contain 1,474,560 bytes. The returned image was copied unchanged
  into private evidence storage; source hashes before/after and copy agree.

The [compact evidence](../condensed/validation/s760-sdk-console-physical-pass-2026-10-25.json)
contains the raw journal, decoded fields, checksums, source identities and
operator confirmation. The [native qualification](../testing/s760-sdk-console-promotion-2026-10-25.md)
pins the installed SDK build and independent protocol checks. The original
native record retains its then-pending physical status as historical evidence.

| Check | Physical result and PC validation |
| --- | --- |
| Identity | Descriptor, immutable program hash and packaged build ID match the exact delivered disk |
| Journal | Valid Start/completion pair: run 1, test 120, attempt 1; automatic Pass and operator Pass |
| Boot selection | Controller value 1 / GB-6; CRT present |
| GB-6 input | Left, right, up, down and both buttons completed; no pointer skip |
| Front panel | Value movement followed by F1 completed; first observation dialog used front-panel input |
| Default display | Operator Pass for startup and text; zero retries; clean startup separately confirmed |
| Checked C++ display | Operator Pass for matching text and erased short-row tail; zero retries |
| API checks | Eight expected results: invalid policy, unsupported RC100, write before open, busy duplicate open, invalid row, characters, length and null input outputs |
| Disk preservation | Only reserved journal sectors 2053 and 2054 changed; every other byte matches pristine |

The PC review independently checked descriptor/record CRC32, record sequence,
pairing, status, padding and all 24 payload bytes, in addition to running the
standard extractor. Current implementation source hashes and package inputs
match the native-qualified build. Protected firmware and native executable
hashes are unchanged.

## Scope

This is one completed run on the reported GB-6-selectable IC15, Gotek and
S-video-to-HDMI setup. The physical ROM bytes were not independently read.
Display quality is an operator observation; no photographs, physical framebuffer
capture or bus trace were supplied for this return. The returned image has the
same hash as the deterministic native GB-6 Pass: that establishes equal content,
not provenance. Physical attribution comes from the user's returned disk and
direct observation.

Front-panel operation is qualified within this GB-6 + CRT profile. Separate
panel-only boot, mouse and absent-CRT profiles remain native-only; RC100 remains
unsupported. Forced timeouts, error/cancel/retry controls, interrupt latency and
per-word protocol traces were not measured physically in this run. No new speed
figure or video resolution is established.

The controller/display portion of requirement 16.15 is now qualified for this
profile. Parent task 25.3.5 remains open for other entries in the
[promotion ledger](../testing/s760-toolchain-hardware-promotion-ledger.md),
including compiler optimization policy and DMA/device handoff. Emulator timing
and RAS_CNT model fidelity remain separate open bugs.

To reproduce the extraction, run
`python -m compiler.s760_diagnostic_disk USED.IMG --json result.json`.
Compare every sector against the pristine identity above, check the single
test-120 completion payload is nineteen `01` bytes followed by five `00` bytes,
and retain the separate cold-boot observation. That payload is specific to this
complete GB-6/CRT run, not a universal expected result for other configurations.
