# Configured image collections - candidate

This opt-in BlueSCSI extension makes Toolbox count (DA), list (D7) and select
(D8) use the same per-target `ImgDir`. It includes the existing filename/index
and open-error fixes. Do not stack it over the separate filename patch.

Generate from an unmodified pinned checkout:

```powershell
python scripts/patch_bluescsi_collections.py PATH_TO_BLUESCSI NEW_OUTPUT_DIRECTORY
```

Only reviewed source hashes are accepted. The generator leaves input unchanged.
Generated changes to upstream source retain GPL-3.0-or-later licensing.
`main.patch` and `manifest.json` identify candidate 2 against the reviewed main.

## Configuration contract

Enable `ToolBoxUseImgDir = Yes` under `[SCSI]`. Explicitly configure target1 as
fixed disk with 512-byte blocks and `ImgDir = HD10`. Configure targets2-6 as
optical with 2048-byte blocks and directories CD20/CD30/CD40/CD50/CD60.
No card or configuration is rewritten automatically. Initial-image and cycling
behavior continue to follow BlueSCSI rules; `Img0` can override cycling.

Disabled or empty ImgDir retains legacy CD<id> selection. Names of 31 bytes or
more reject instead of disagreeing with the startup directory buffer. An invalid
index or failed open reports failure. An actual open failure can close the old
backing file: callers must recover/reopen, never assume rollback.

## Private identification and SDK

The eight-byte D9 subcommand1 response must have API0 in byte0, capability0x08
in byte1, ASCII `S7CD` in bytes2-5, version1 in byte6 and revision0 in byte7.
These are private candidate fields, not an upstream allocation. Disabled mode
leaves bytes2-7 zero. Unknown versions must not be treated as compatible.
The SDK `s760_scsi_collections_probe` checks this exact contract without selecting
media. Transport errors remain errors; a successful identity check does not
prove directories, current image identity or readiness.

## Verification and remaining gates

Candidate2 built successfully for `pico2_w` / `Pico_2_DaynaPORT` with ARM
GCC14.3.1 and Pico SDK commit172e68dc3893eab515b08751d2a701c58d7cadb0.
The SDK pin follows the repository's flake (rel3), rather than BUILDING.md's
older rel2 example. No firmware was flashed and no SD content was migrated.

Host C++ dispatcher tests: 35 passed. SDK/protocol tests: 10 passed, including
C/C++ target compilation, native rejection of a short vendor response, continued
block reads and unchanged exported disk bytes. These counts are separate suites.
Host tests substitute filesystem/SCSI services and do not qualify SD timing.

SDK listing/selection, failed-switch recovery and stale handles now pass a host
integration harness connecting the production SDK code to the actual patched
Toolbox dispatcher/switcher. All six folders and both images per folder are
checked, with independent unchanged-byte comparisons. Hardware transport,
standard SCSI commands and filesystem services are substituted in that harness;
native positive-path now passes separately; physical six-collection acceptance remains open.
The default SDK map is HD10 then CD20-CD60, with custom-map validation.
See [SDK integration evidence](../../../docs/condensed/validation/bluescsi-sdk-dispatch-integration-2026-10-31.json).
The UF2 is a build candidate, not a
hardware-qualified release. Binary hashes, source identities and test limitations
are in [build evidence](../../../docs/condensed/validation/bluescsi-collections-board-sdk-2026-10-31.json).

Finite closure cases and isolated fixture preparation: [acceptance checklist](../../../docs/project/bluescsi-collections-acceptance.md).
