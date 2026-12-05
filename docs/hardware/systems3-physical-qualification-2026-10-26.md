# S760SYS3 physical systems pass — 2026-10-26

The returned S760SYS3 image passes all 21 bounded cases on the declared
GB-6/CRT/Gotek/32 MiB/BlueSCSI configuration. This completes **25.4.2** and
**25.4.2.2**. One verdict records the expected absence of ID 0; it does not
qualify a device at that address. Full task 25 remains open.

The [independent audit and raw records](../condensed/validation/s760-systems3-physical-pass-2026-10-26.json)
retain the image identities, 42 ordered start/completion records, actual card
observations and independent BlueSCSI command review. All record CRCs and build
identities verify. Only journal sectors 2053–2094 changed, totaling 2,859 bytes.
Program, descriptor, unused journal and all 32 floppy scratch sectors match the
pristine image. All 462 frozen release checksums verify. Thirteen checksum-correct
record mutations and four contradictory target-log controls are rejected.

## Physical observations

The five core and three IRQ cases satisfy all 233 numeric-word checks and
preserve caller state. Six GB-6 checks, operator display/cable confirmation and
exact MIDI loopback pass. Panel input records all 14 switch identities and both
encoder directions. The floppy test completes 64 pattern comparisons across
32 sectors with restoration. The RAM test verifies 26 addresses across the
declared 32 MiB and restores all original words; it is not an all-cell or DMA test.

All six attached SCSI targets return valid INQUIRY and READ CAPACITY responses.
Each sector-zero pair matches, and its recorded CRC and 64-byte prefix match an
independent read of the corresponding image on the returned SD card.

| ID | Type | Block bytes | Blocks | Sector-zero CRC32 |
| --- | --- | ---: | ---: | --- |
| 0 | Absent | — | — | No device qualification |
| 1 | CD | 2,048 | 359,699 | `da79f5ee` |
| 2 | HDD | 512 | 1,228,896 | `985b712a` |
| 3 | CD | 2,048 | 264,706 | `6c168ad4` |
| 4 | HDD | 512 | 1,228,896 | `985b712a` |
| 5 | HDD | 512 | 1,228,896 | `985b712a` |
| 6 | CD | 2,048 | 195,975 | `dd6c6d61` |

## Scratch preservation and target completion

After the explicit disposable-disk confirmation, ID 5 completes four
save/write/read/restore/read cycles with zero operation or restoration errors.

| LBA | Independently calculated and observed pattern CRC32 | Restored CRC32 |
| ---: | --- | --- |
| 8 | `a5f26694` | `b2aa7578` |
| 31 | `b595fc75` | `b2aa7578` |
| 32 | `e9405aa7` | `b2aa7578` |
| 1,228,895 | `7d06de4a` | `b2aa7578` |

The BlueSCSI log contains exactly 44 matching commands. Every command transfers
the expected byte count and reaches GOOD status, MESSAGE IN and BUS FREE. The
only eight writes are the pattern/restore pairs at those four ID 5 LBAs. No bus
reset occurs during these commands; two earlier resets precede the diagnostic
command sequence. No watchdog is logged.

Both complete scratch files, `HD40_512 600MB.hda` and `HD50_512 600MB.hda`, have
629,194,752 bytes and SHA256
`04b88a995691af20008060067ce64885a6292f95f1f2aa34a858cb7491e1da91`, matching
their preserved pre-test baseline. This independently confirms whole-image
restoration, beyond the device-side CRCs.

The unchanged BlueSCSI configuration still produces **seven unsolicited button
2 events**. Four CD reopen operations take 49, 49, 49 and 50 ms; their commands
now complete after reopening, without the premature reset seen in SYS2. This
physically supports the shared BSP target-processing deadline correction.
It does not explain or fix the button events: **BUG-285 remains open**. The
physical part of BUG-282 is qualified for this setup; its native asynchronous
model gap remains open. ID 4's hardware pass does not fix native attachment
BUG-281.

## Native comparison and limits

Core values, nested IRQ results and caller state agree with the exact-image
native references. The timing intervals below satisfy the original bounds;
they include setup/measurement overhead and are not calibrated IRQ latency.

| Timer interval | Physical ticks | GB-6 native ticks | Difference |
| --- | ---: | ---: | ---: |
| 8,000-tick arm | 8,564 | 8,453 | +111 |
| 16,000-tick arm | 16,565 | 16,463 | +102 |
| 24,000-tick arm | 24,597 | 24,452 | +145 |
| Masked 16,000-tick arm | 16,944 | 16,761 | +183 |

The record also retains the stock-mouse native comparison. Physical storage
uses the user's actual media, whereas native tests use authored fixtures.
This is raw block IO acceptance, not Roland/Akai filesystem or sample loading.
Wave DMA, analog playback/capture, concurrency, all-cell RAM integrity and other
supported hardware profiles remain outside this pass. No new photos or physical
bus-analyzer trace were supplied; display readability is the logged operator
observation. The installed IC15 identity is the previously declared GB-6 patch,
not a new hardware ROM dump.

During PC review L: initially reported an unknown filesystem and zero bytes.
The user reseated the card, after which its files were readable. No formatting,
repair, configuration change or card-image write was performed. That transient
access failure does not establish filesystem corruption.

## Identities and reproduction

- Fresh image SHA256: `725e190a62b09c2edd9aa0875025859afd6ba0c58f685daaf6eaec6ac3c72327`.
- Returned image SHA256: `968ff4a081feb379314ea519d4d5573011a21466e9087bf64b43778897e9a69e`.
- Build ID: `605ec3fe25720cafcc174ef214a3ca76`.
- BlueSCSI log SHA256: `e0894d2a66ffacbc724439346b847f91ba1e729f19ed58e2c8a2a9448f83b472`.
- Configuration SHA256: `eae93f210ae6add951e4a72d18742c7b1d67053b123a1b192a52f4b1eeaddd71`.

The original files and independent audit scripts are preserved under
`temp/work/systems3-physical-20261026/`; the compact record linked above retains
the raw journal payloads and command observations. The frozen candidate stays
unchanged in `compiler/dist/s760-systems3-20261026/`.

```powershell
python -m compiler.s760_integrated_probe extract temp/work/systems3-physical-20261026/S760SYS3-returned.IMG --systems --build-id 605ec3fe25720cafcc174ef214a3ca76
python temp/work/systems3-physical-20261026/verify_return.py
python temp/work/systems3-physical-20261026/verify_target.py
```
