# Physical qualification of the public wave-memory API

S760OV8 passed on the user's physical S-760 on 2026-10-25. Task **25.3.5.2**
is complete for this bounded public-API test. Ordinary C and C++ clients now
use `s760_wave_transfer` with BSP-owned initialization and per-transfer
RAS_CNT acquisition/restoration, without copied application MMIO or assembly.

The reported setup is the same S-760, GB-6-selectable patched IC15, Gotek and
S-video-to-HDMI converter as the earlier runs. The physical ROM bytes were
not independently read. One completed physical run is available.

## Identity and verification

- Pristine `S760OV8.IMG`: SHA256
  `1da91f8a2fb8e0f62ef4b6197ed2080fd1eb194ac8fad1c19805d004781d5294`.
- Returned `K:/S760OV8.IMG`: SHA256
  `f76195341d7b8eab9e198e9674e62a7301271bdf3a1dd75563f298e030f98d49`.
- Build ID: `13d62f6ece82fe5c39be515980f92a40`.
- Both images contain 1,474,560 bytes. The return and original photos were
  preserved privately, byte for byte. K: and the pristine package were not modified.

The [compact evidence](../condensed/validation/s760-sdk-wave-physical-pass-2026-10-25.json)
records input, photo and analysis-tool hashes. The
[native qualification](../testing/s760-sdk-wave-promotion-2026-10-25.md)
identifies the installed SDK build and its independent protocol checks.

| Check | Physical result and PC validation |
| --- | --- |
| Journal | Valid build identity, checksums, run 1 / test 110 / attempt 1, Start and completed Pass; 444-byte result |
| Ordinary clients | Three C transfers, two C++ transfers; twenty invalid requests return expected errors; caller-state error zero |
| Content | All 128 bytes at wave words `0x0FF0..0x102F` match the PC-reconstructed expectation |
| Program | All 46 compiled bytes match the packaged payload; 64-byte slot includes deterministic padding |
| Adjacent guards | The 32 bytes on either side match their initial snapshots |
| Execution | Four reported calls from CPU RAM `0x39BC` return `8835,7669,9C32,1234` for inputs `0000,1234,FFFF,7601` |
| Restoration | Target full-envelope comparison passes; both rolling checksums are `0000` |
| Context | Final transfer logs F000 `D9 -> D1 -> D9`; accumulated gate and caller-state errors are zero |
| Disk preservation | Only reserved journal sectors 2053 and 2054 change; every other byte matches the pristine image |
| Photos | IMG_0743 and IMG_0744 agree with error 0000, calls 0004, restored 0001, failed stage 0000, IDX FFFF / N 0000 |

The initial RAM content differs from the V7 run. Recomputing its rolling
checksum produces `0000`; this is a valid checksum, not an absent measurement.
The target checks the complete restored envelope, rather than accepting the
checksum alone. The journal does not carry a separate complete restoration
snapshot, and no independent physical RAM probe or instruction trace was used.

The exact program was built from the public C/C++ clients and BSP sources
identified by the package. Native checks separately observe 680 initialization
writes once, five gate acquisition/restoration pairs, and no hardware writes
during rejected requests. The physical log confirms the resulting behavior
and saved telemetry; it is not a physical bus trace of those operations.

## Scope and remaining work

This completes the public wave-API portion of requirement 16.15 and resolves
BUG-276's missing initialization for this supported path. BUG-277 remains open
for the permissive native RAS_CNT model; its BSP ownership portion is now
physically qualified. The parent task 25.3.5 remains open for controller,
display and optimization defaults.

The result qualifies the small tested storage/copy-back operation. Capacity,
high-address aliasing, a 16 MiB program/sample partition, direct instruction
fetch from wave RAM, playback concurrency and physical IRQ latency remain
unqualified. Physical stock-ROM, repeated reopen and forced timeout runs
were not performed. Generic wave DMA and its device recovery remain separate
open bugs. No individual initialization register's necessity is inferred.

To reproduce, run
`python -m compiler.s760_overlay_probe --extract PATH/TO/RETURNED/S760OV8.IMG`.
Compare the complete images, reconstruct the middle 64 bytes from the packaged
46-byte payload and padding `0x55AA XOR (index * 257)`, and compare the outer
32-byte regions against the initial snapshot. Check return values against
`(input XOR 0x7601) + 0x1234` modulo 65536, and the SDK counters against
3 C / 2 C++ / 20 rejected / 0 state error. Preserve the delivered and returned bytes.
