# Physical wave-memory program overlay qualification

S760OV7 passed on the user's physical S-760 on 2026-10-25. Task **25.2.8** is complete for the small storage and copy-back experiment. The returned disk contains a valid completed Pass that agrees with both display photographs. This qualifies storing this routine in wave RAM, retrieving it into CPU RAM and calling that copy; it does not qualify executing directly from wave RAM or a large memory partition.

## Setup and identity

The reported setup is the same S-760, GB-6-selectable patched IC15, Gotek, and S-video-to-HDMI converter used in the preceding runs. The physical ROM bytes were not independently read. One completed physical run is available. The package and its stock/GB-6 native checks are described in the [V7 procedure](../testing/s760-wave-overlay-ras-2026-10-25.md).

- Pristine `S760OV7.IMG`: SHA256 `7c520f61f911d34db2430bfc7656f75e83d9ad59fceb66307770d841b6876f81`.
- Returned `K:/S760OV7.IMG`: SHA256 `7e6984e58b12904056b868f47e8e21799ea8f161d93ce6d1a268004291726341`.
- Build ID: `ba552459c9f24e0b6a3be14996f63bbc`.
- Each image is 1,474,560 bytes. The source on K: was read without modification; a byte-identical copy and original photos were preserved privately.

The [compact evidence record](../condensed/validation/s760-wave-overlay-v7-physical-pass-2026-10-25.json) retains the hashes, photo identities, validation results and limitations. Raw captured wave words remain private.

## Verified results

| Check | Physical result and PC validation |
| --- | --- |
| Journal | One run1/test110/attempt1 Start and completed Pass; descriptor, record CRCs and build identity valid |
| Wave envelope | 128 bytes at word addresses `0x0FF0..0x102F`, including a 64-byte code slot and 32-byte guard on each side |
| Compiled routine | All 46 bytes match the independently read packaged `overlay-payload.bin` |
| Complete readback | All 128 bytes match the PC-reconstructed expected snapshot, including padding and unchanged adjacent guards |
| Execution | Four calls from CPU RAM at `0x39A6`, after copying the retrieved bytes there |
| Return values | Inputs `0000,1234,FFFF,7601` produce `8835,7669,9C32,1234`, matching `(input XOR 7601) + 1234` modulo 65536 |
| Restoration | Target full-envelope comparison passes; initial/restored rolling checksums both `0200` |
| RAS_CNT context | Logged F000 values `D9 -> D1 -> D9`, checked caller-state error0 |
| Disk preservation | Only reserved log sectors2053 and2054 differ; every other disk byte is unchanged |
| Screens | IMG_0741 and IMG_0742 agree: error0000, calls0004, restored0001, failed stage0000, IDXFFFF/N0000 |

The restoration claim is based on the target's full comparison through the now-working PIO path; the log carries its result and checksums, not a separate complete post-restoration snapshot. There was no independent physical RAM probe. Native qualification separately observes actual copied-code entry, bus transactions and memory restoration; a physical instruction trace was not captured.

## What changed

V3 through V6 failed before executing the routine. V7 retains V6's word transaction helper and the 680-write initialization sequence, and adds the [audited original caller's RAS_CNT acquisition and restoration](../firmware/os/wave-host-memory-contract.md#memory-test-caller-and-external-row-address-control). This is the first physical pass of that corrected combination. It supports treating the missing caller context as the repair for BUG-275 in this bounded path. It does not separately establish each earlier initialization/mapping step's necessity or the signal's complete electrical behavior.

BUG-275 is resolved for this diagnostic. The subsequent [S760OV8 physical API test](sdk-wave-physical-qualification-2026-10-25.md) qualifies ordinary BSP ownership and closes BUG-276. BUG-277 remains in progress for the permissive native model. The native skip-ras control still returns correct memory bytes; the independent contract oracle rejects it. A model pass alone remains insufficient.

## Remaining work

Tasks 25.3.5.1/25.3.5.2 have since promoted this sequence into the public SDK API and qualified ordinary C/C++ clients on hardware. Initialization and per-transfer control no longer require copied diagnostic assembly. Parent 25.3.5 remains open for controller, display and optimization defaults. Generic wave DMA/shared-media recovery, playback concurrency and interrupt latency remain open.

The next memory-scale experiment would need installed-capacity and alias checks, address-boundary round trips and preservation across the proposed partition. This low-address test does not establish a 16MiB program/16MiB sample split or direct instruction fetch from wave memory. See the [program-storage review](sample-ram-program-storage.md) and [promotion ledger](../testing/s760-toolchain-hardware-promotion-ledger.md).

To reproduce extraction, run `python -m compiler.s760_overlay_probe --extract PATH/TO/RETURNED/S760OV7.IMG`. Confirm the pristine hash above, compare all sectors, reconstruct the middle 64 bytes from the packaged routine and padding `0x55AA XOR (index * 257)`, and check the surrounding 32-byte guards against the initial snapshot. Do not modify either image.
