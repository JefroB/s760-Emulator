# GB-6 + SCSI hardware-test candidate

**Hardware testing pending. IM1 is incomplete.** This is the 2026-10-22 candidate
with the BUG-213 target-latency repair and retained BUG-176 ownership rechecks.
It retains selectable GB-6 v9 (X4/Y4), adds
the BlueSCSI Image Library, and includes the SDS lifecycle, Verify Medium and
warning-text repairs. It is an experimental hardware-test image.

The preceding606e277e candidate passed16 native emulator workflows. The current
43d9b6d8 candidate additionally passes five native directory-delay/mount/stall
cases, with eight focused tests including rebuild/config checks. The old image
reproduces the hardware error with a50ms synthetic target delay; the repaired
image admits50/150ms count/list delays and150ms switch completion. All delayed
cases are synthetic peripheral tests, not physical acceptance. See the
[physical log and timeout results](../../docs/project/bluescsi-physical-log-review-2026-10-22.md).
The current defaultf21ddc2c and diagnostic6d11944c use the native menu colour
scheme: red selection and inverted text on hover. The experimental green/cyan
palette was withdrawn at the user's request. Blank text cells now use the
default white text attribute so native inversion remains readable on blue.
This one-byte repair adds no guest code or stack use. The user has not reproduced the
pink box again; BUG-217 remains open as an intermittent physical input report.
Hardware E22/S00/W0000 discovery rejection remains unresolved.

Full stack/alias proofs,
physical media/configuration acceptance, and hardware timing remain unfinished.
See the [recorded results](../../docs/project/bluescsi-im1-owner-and-recovery-results-2026-10-21.md)
and follow the [hardware test guide](../../docs/project/bluescsi-hardware-test-guide.md).

## Build

Run from the repository root with Python and `pypcode` installed:

```powershell
python patches/gb6-scsi/build.py --boot-input roms/BOOT/Roland_S-760_v1.11.BIN --os-input S760224.IMG --out-dir temp/work/patches/gb6-scsi
```

Supply the unmodified IC15 v1.11 Boot ROM (32,768 bytes) and OS 2.24 system disk
(1,474,560 bytes). The builder checks both original hashes, checks disassembly and
patch collisions, and requires the generated files to match the hashes below.
The output directory must be new; choose another directory for a second build.

| Output | SHA-256 |
| --- | --- |
| `S760224-BS-IM1.IMG` | `f21ddc2c0e2de16d445b699eb3cc946953ae45e7c56c687b3ce67415f9c41b36` |
| `Roland_S-760_v1.11.GB6.BIN` | `a0a980e284f18ee6f6854c3b37a1d88c06dd21548fb7ae488ac213c47798c2fb` |

The output includes a manifest, checksums, an example BlueSCSI configuration and
intermediate build/disassembly reports. Keep all generated firmware local.
Use the same GB-6 Boot ROM as the [GB-6-only bundle](../gb6/README.md); if already
installed, keep it and change only the OS disk. Preserve the original EPROM and
system disk for recovery.

For the physical first-click discovery failure, append `--diagnostics` and use a
fresh output directory. This produces `S760224-BS-DIAG.IMG`, SHA256
`6d11944c930df3149b94875fae8e5f43682ad990e0d65dee885457a9ec486b1f`,
with the same native menu colours as the default candidate. The error row reports guest
outcome `Ehh` and raw SCSI status `Shh`: E21 short INQUIRY reply, E22 identity
mismatch, E23 API mismatch, E09 other reply/status rejection, E03 elapsed budget,
E04 poll budget (cleanup may add80). This is diagnostic instrumentation, not a
discovery retry/fix. Keep the same corrected INI and boot ROM. Report the exact
row after the first ISO A activation, before clicking again.
The current diagnostic appends `Wxxxx`, the received16-bit word saved at the
failed identity comparison (meaningful for E22). Ten focused tests pass,
including corrupted-identity and corrupted-API rejection with explicit retry.

## Sources

`build.py` runs `build_browser.py` and `build_full.py` in fresh processes. The
browser uses `asmkit.py`, `relax.py` and `parser_quota.py`; the combined builder
links the GB-6 implementation and the `patch_sds_*.py` and `patch_disk_*.py`
components in this folder. Individual SDS files retain earlier repair stages
for reproducibility; use `build.py` for the complete candidate.

[source-provenance.json](source-provenance.json) records the restored candidate
source identities. These builders no longer depend on the deleted research
archive or private validation JSON files. The included configuration is an
example to merge with the device's existing configuration, as explained in the
hardware test guide.
