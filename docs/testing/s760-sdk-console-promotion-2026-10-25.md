# Public SDK controller and display defaults

Task 25.3.5.3 is complete: the qualified LCD/CRT protocol is now a public console API.
The exact public API hardware gate 25.3.5.4 is also complete for the tested
GB-6 + CRT profile: see the [physical report](../hardware/sdk-console-physical-qualification-2026-10-25.md).
Other promotion work and untested hardware profiles remain open.

Ordinary C and C++ clients now call `s760_console_open`, `s760_console_line` and
`s760_console_input`. They contain no controller/display MMIO or assembly.
The BSP reads the validated IC15 boot configuration, selecting mouse, patched
GB-6 or panel mode. An unknown boot profile fails; RC100 is explicitly unsupported.
An explicit controller override and a checked drawing policy remain available.
Panel mode and an absent CRT board use the LCD and front panel.

The default CRT path batches up to 128 words under one saved mapping. Every word
still checks readiness, and both time and iteration limits bound polling. The
library clears its graphics and text planes before publishing new text, preserves
the inherited font and timing, and owns its devices until close. Eight mirrored
rows support 26 uppercase letters/digits/spaces each; shorter strings erase their
tail. The low-level experimental bitmap API remains available with its prior
native-only contract. The project's compiler optimization default remains O0.

## Acceptance evidence

The [compact record](../condensed/validation/s760-sdk-console-native-2026-10-25.json)
identifies the sources, compiler/runtime, SDK archive, native executable, ROMs,
disk, observers and results. Native tests use real IC15 cold boot and persisted
EEPROM input. Observation reads memory and bus activity; interaction uses external
panel, encoder and pointing-device inputs. No guest PC, register or RAM forcing
is used.

Checks cover saved mouse and GB-6 choices, panel-only mode and an absent CRT board;
invalid policy/controller/text requests; real pointer directions/buttons and
Value/F1 input; repeated close/open; default and checked C/C++ text; font and
graphics preservation; exact text attributes, shortened LCD pixels, mapped-block
restoration and clear-before-text ordering. Deliberate busy, font-address,
attribute, boot-selection, restore and early-text faults must be rejected.

The observation flow reuses the existing pure dialog state machine. It starts
at Not tested and then Cancel, requires new button presses, and keeps automatic
results separate from operator answers. The first observation uses the front
panel. Only a completed six-step pointer check enables pointer dialog control.
Fail, Not tested, Retry and cancel-before-confirm are exercised through real
inputs. Retry redraws the pattern and its count is saved. The final 24-byte payload
contains two observations, six pointer checks, the panel result, controller/CRT
configuration, eight invalid-request checks, one reserved byte and two little-endian
16-bit retry counts. Test ID is 120. Only reserved journal sectors 2053/2054 change.

The final installed SDK is verified and its C/C++ libraries rebuilt in isolation.
The example is copied outside the SDK and built with `python -I -S`. The exact
delivery disk is booted with both stock and patched GB-6 ROMs. Native UI answers
are test inputs, not physical operator observations. The native executable and
original firmware remain unchanged. Native elapsed times do not establish
physical speed or interrupt latency.

All 33 focused tests passed: 13 console cases, 16 legacy BSP cases and four
SDK packaging cases, with no skips. The installed archive verifies 571 files.
The final exact-image stock and GB-6 runs additionally pass; the suite's first
positive fixture predates only a first-dialog instruction clarification from
ball-or-Value to Value-only. The library is unchanged between those fixtures.
The exact-image runs observe 383 restored block mappings, zero protocol/restore/
early-text errors and no video timing writes. Invalid injected font writes and
wrong attributes can pass guest execution, but fail the independent host oracles.

Reproduce using `tests/toolchain/test_console_sdk.py`,
`tests/toolchain/test_bsp_basic.py` and `tests/toolchain/test_sdk_package.py`.
For an installed build use `compiler/sdk/build_libraries.py` followed by
`compiler/sdk/run_example.py console-sdk` with explicit source, work, runtime,
C++ runtime, MAME, IC15 ROM and optional persisted EEPROM paths. The packaged
contract is `compiler/targets/s760/console.md`.

## Physical test

Use a fresh writable copy of
`compiler/dist/s760-sdk-console-20261025/S760UI1.IMG` on the same Gotek and
GB-6-selectable boot ROM, with **GB-6 + CRT selected**. No MIDI/audio connection
is needed. Watch the entire transition from the Roland boot screen: the new
text must appear only after clearing, without overwriting the old logo. Verify
`BOOT CONTROL GB6`, complete all four directions and both buttons, and compare
the default and checked text on both screens. The checked clear is deliberately
slower. The shortened row should show only `OK`, with its old tail erased.

On each pattern, press/release front-panel F1 to answer. Turn Value to the desired
observation and press/release F1. Then turn Value from Cancel to **Confirm** and
press/release F1 again. F2 returns without committing. After pointer qualification,
ball movement and its buttons can operate the second dialog as well. Follow the
Value-knob/front-panel test, wait for `SDK TEST PASSED LOG SAVED` and for Gotek
activity to stop, photograph both screens, power off and return the used image.
Return failures or partial results too. A retry of the first pattern does not
repeat cold boot; report the original transition separately.

Extract with `python -m compiler.s760_diagnostic_disk USED.IMG --json result.json`.

- Image SHA256: `abe951b1b242770b5d9812255f64ebd32bf0d10af540d175d20d767b580af027`.
- Build ID: `4f30d3655d3a49e9237142f9870df966`.

A pass qualifies only the tested configuration. The returned S760UI1 contains
a valid automatic/operator Pass, all six pointer checks, front-panel success,
eight expected API results and zero retries. Only sectors 2053/2054 changed.
The user separately confirmed the watched startup was clean, resolving BUG-274.
The [physical record](../condensed/validation/s760-sdk-console-physical-pass-2026-10-25.json)
supersedes the physical-pending status in the historical native record.
RC100, video timing, higher resolution, generic wave DMA,
playback concurrency, large sample-memory partitions and optimization policy
are not qualified by this disk.
